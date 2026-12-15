@tool
extends Node
## Kanca live-sync client.
##
## Add this script as an autoload named ``KancaRuntime``.  It opens one TCP
## connection to the Blender add-on, materializes the scene under ``KancaScene``
## and drives camera cuts from the shot list.  The editor dock writes
## ``user://kanca.cfg``; the same file is read here on start.
##
## Networking runs on the main thread with ``StreamPeerTCP``: the volume is
## loopback-sized, and keeping everything on the main thread means no Godot API
## is ever touched from a worker thread.

signal connection_state_changed(state: int)
signal stats_updated(stats: Dictionary)
signal log_line(message: String)
signal scene_ready(generation: int)

enum State { DISCONNECTED, CONNECTING, HANDSHAKE, READY }

const CONFIG_PATH := "user://kanca.cfg"
const DEFAULT_HOST := "127.0.0.1"
const DEFAULT_PORT := 7777
const ACK_INTERVAL := 0.05
const PING_INTERVAL := 1.0
const STATS_INTERVAL := 0.25
const RECV_BUDGET := 16 * 1024 * 1024
const BACKOFF_MIN := 0.25
const BACKOFF_MAX := 4.0
const CAP_LOD := 1

var host: String = DEFAULT_HOST
var port: int = DEFAULT_PORT
var auto_connect: bool = false
var auto_reconnect: bool = true
## Set by the editor plugin before the node enters the tree: sync into the
## edited scene.  In the editor nothing else may connect (the autoload is
## instantiated there too and must stay idle).
var editor_container: bool = false

var registry: KancaRegistry
var director: KancaDirector
var lod: KancaLodManager

var state: int = State.DISCONNECTED
var generation: int = 0
var scene_fps: float = 24.0
var scene_name: String = ""

var _peer: StreamPeerTCP
var _decoder: KancaProtocol.FrameDecoder
var _container: Node3D
var _seq: int = 0
var _last_server_seq: int = 0
var _pending_acks: Dictionary = {}
var _last_ack: float = 0.0
var _last_ping: float = 0.0
var _last_stats: float = 0.0
var _last_recv: float = 0.0
var _rtt: float = 0.0
var _client_uuid: String = ""
var _user_disconnected: bool = true
var _next_reconnect: float = 0.0
var _backoff: float = BACKOFF_MIN
var _bytes_sent: int = 0
var _bytes_received: int = 0
var _frames_received: int = 0
var _frames_sent: int = 0
var _last_error: String = ""
var _connected_once: bool = false
var _mesh_revs: Dictionary = {}
# MESH_REPLACE that arrived before its NODE_UPSERT.  The server preserves
# order, but a dropped control frame or a future priority scheme could reorder
# them; holding the payload keeps geometry from being lost without an ACK.
var _pending_mesh: Dictionary = {}
# CLIP that arrived before its NODE_UPSERT; applied once the node exists.
var _pending_clip: Dictionary = {}
# TRANSFORM / LIGHT / CAMERA / MATERIAL that arrived before their NODE_UPSERT,
# as node_id -> {opcode: fields}.  One entry per kind (latest wins) keeps the
# table bounded, and the ACK is only sent once the message was really applied:
# ACKing an unapplied revision would make the server consider it delivered and
# never resend it, leaving the node on its default pose/light/material.
var _pending_state: Dictionary = {}
# node_id -> true for nodes whose pose comes from a local AnimationPlayer.
var _clip_nodes: Dictionary = {}
## ``--kanca-lod-level`` is parsed before the LOD manager exists.
var _cli_lod_force: int = -1


func _ready() -> void:
	if Engine.is_editor_hint() and not editor_container:
		set_process(false)
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	_load_config()
	_apply_cli_args()
	_load_client_uuid()

	_container = Node3D.new()
	_container.name = "KancaScene"
	add_child(_container)

	registry = KancaRegistry.new()
	registry.setup(_container)

	director = KancaDirector.new()
	director.cut_applied.connect(_on_cut)

	lod = KancaLodManager.new()
	lod.request_variant.connect(_on_lod_request)
	if "--kanca-lod-off" in OS.get_cmdline_user_args():
		lod.enabled = false
	lod.force_level = _cli_lod_force
	if editor_container:
		# Distances to the editor camera say nothing about the shot cameras.
		lod.enabled = false

	if auto_connect:
		_connect_deferred.call_deferred()


func _connect_deferred() -> void:
	# The demo main scene may have connected already; do not tear that down.
	if _user_disconnected and state == State.DISCONNECTED:
		connect_to_server(host, port)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


func connect_to_server(new_host: String = "", new_port: int = -1) -> void:
	if not new_host.is_empty():
		host = new_host
	if new_port > 0:
		port = new_port
	_user_disconnected = false
	_backoff = BACKOFF_MIN
	_open_socket()


func disconnect_from_server() -> void:
	_user_disconnected = true
	_teardown("disconnected by user")
	_set_state(State.DISCONNECTED)


func set_lod_enabled(value: bool) -> void:
	lod.set_enabled(value)


func is_lod_enabled() -> bool:
	return lod != null and lod.enabled


## -1: automatic (distance based); 0..2: pin every mesh to that LOD level.
func set_lod_force_level(level: int) -> void:
	lod.set_force_level(level)


func is_ready() -> bool:
	return state == State.READY


## Worst gap between a locally played clip and the director clock, in seconds.
## Handy for the dock and for asserting that clips actually follow time sync.
func clip_drift() -> float:
	var worst := 0.0
	if director == null:
		return worst
	for node_id in _clip_nodes:
		var node := registry.get_node3d(int(node_id))
		if node == null:
			continue
		var player := node.get_node_or_null("KancaAnimationPlayer") as AnimationPlayer
		if player == null:
			continue
		var offset := float(node.get_meta("kanca_clip_offset", 0.0))
		# A finished clip holds its last key; only the reachable span counts.
		var expected := clampf(
			director.playback_time - offset, 0.0, player.current_animation_length
		)
		worst = maxf(worst, absf(player.current_animation_position - expected))
	return worst


func stats() -> Dictionary:
	var levels := lod.level_counts() if lod != null else {}
	return {
		"state": _state_name(),
		"ready": state == State.READY,
		"scene": scene_name,
		"generation": generation,
		"nodes": registry.size() if registry != null else 0,
		"shots": director.shots.size() if director != null else 0,
		"shot": director.current_shot_name() if director != null else "-",
		"playback": director.playback_time if director != null else 0.0,
		"lod0": int(levels.get(0, 0)),
		"lod1": int(levels.get(1, 0)),
		"lod2": int(levels.get(2, 0)),
		"lod_enabled": lod.enabled if lod != null else false,
		"lod_force": lod.force_level if lod != null else -1,
		"meshes": registry.mesh_ids().size() if registry != null else 0,
		"clips": _clip_nodes.size(),
		"pending": _pending_state.size(),
		"clip_drift": clip_drift(),
		"camera_current": director.current_camera() != null if director != null else false,
		"viewport_h": _viewport_height(),
		"rtt_ms": _rtt * 1000.0,
		"bytes_sent": _bytes_sent,
		"bytes_received": _bytes_received,
		"frames_sent": _frames_sent,
		"frames_received": _frames_received,
		"fps": Engine.get_frames_per_second(),
		"error": _last_error,
	}


# ---------------------------------------------------------------------------
# Socket lifecycle
# ---------------------------------------------------------------------------


func _open_socket() -> void:
	_teardown("")
	_peer = StreamPeerTCP.new()
	var err := _peer.connect_to_host(host, port)
	if err != OK:
		_last_error = "connect_to_host failed: %d" % err
		_log(_last_error)
		_peer = null
		_schedule_reconnect()
		return
	_decoder = KancaProtocol.FrameDecoder.new()
	_set_state(State.CONNECTING)
	_log("connecting to %s:%d" % [host, port])


func _teardown(reason: String) -> void:
	if _peer != null:
		_peer.disconnect_from_host()
		_peer = null
	_decoder = null
	_pending_acks.clear()
	_pending_mesh.clear()
	_pending_clip.clear()
	_pending_state.clear()
	if not reason.is_empty():
		_log(reason)


func _handle_socket_lost(reason: String) -> void:
	_last_error = reason
	_teardown(reason)
	_set_state(State.DISCONNECTED)
	_schedule_reconnect()


func _schedule_reconnect() -> void:
	if _user_disconnected or not auto_reconnect:
		return
	var now := Time.get_ticks_msec() / 1000.0
	var jitter := randf_range(0.8, 1.2)
	_next_reconnect = now + _backoff * jitter
	_backoff = minf(BACKOFF_MAX, _backoff * 2.0)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------


func _process(delta: float) -> void:
	var now := Time.get_ticks_msec() / 1000.0

	if _peer != null:
		_peer.poll()
		match _peer.get_status():
			StreamPeerTCP.STATUS_CONNECTED:
				if state == State.CONNECTING:
					_begin_handshake()
				if state >= State.HANDSHAKE:
					_pump(now)
					_flush_acks(now)
					_send_ping(now)
			StreamPeerTCP.STATUS_ERROR, StreamPeerTCP.STATUS_NONE:
				_handle_socket_lost("socket closed")
			_:
				pass
	elif not _user_disconnected and auto_reconnect and now >= _next_reconnect:
		_open_socket()

	if state == State.READY:
		director.advance(delta)
		director.apply_cut(registry)
		_seek_clips()
		# The viewport camera, not the director's: a host game may show the scene
		# through its own camera (the demo's review/orbit mode does), and LOD must
		# follow what the player actually sees.
		var camera := get_viewport().get_camera_3d()
		if camera == null:
			camera = director.current_camera()
		lod.update(delta, camera, _viewport_height(), registry)

	if now - _last_stats >= STATS_INTERVAL:
		_last_stats = now
		stats_updated.emit(stats())


func _begin_handshake() -> void:
	# TCP_NODELAY can only be set once the socket is open.
	_peer.set_no_delay(true)
	_decoder = KancaProtocol.FrameDecoder.new()
	_set_state(State.HANDSHAKE)
	var payload := KancaProtocol.encode_hello({
		"client_uuid": _client_uuid,
		# 0 forces SCENE_RESET: the client starts from an empty registry, so a
		# resumed delta would be meaningless in the MVP.
		"last_generation": 0,
		"caps": CAP_LOD,
	})
	if not _send(KancaProtocol.Op.HELLO, payload):
		_handle_socket_lost("could not send HELLO")
		return
	_log("HELLO sent (%s)" % _client_uuid)


func _pump(now: float) -> void:
	var budget := RECV_BUDGET
	while budget > 0 and _peer != null:
		var available := _peer.get_available_bytes()
		if available <= 0:
			return
		var take := mini(available, budget)
		var result := _peer.get_partial_data(take)
		if int(result[0]) != OK:
			_handle_socket_lost("read error %d" % int(result[0]))
			return
		var data: PackedByteArray = result[1]
		if data.is_empty():
			return
		budget -= data.size()
		_bytes_received += data.size()
		_last_recv = now
		var frames: Array = _decoder.feed(data)
		if _decoder.error:
			_handle_socket_lost("frame decoder error")
			return
		for frame in frames:
			_frames_received += 1
			_last_server_seq = int(frame["seq"])
			_handle_frame(int(frame["opcode"]), frame["payload"])
			if _peer == null:
				return


# ---------------------------------------------------------------------------
# Message dispatch
# ---------------------------------------------------------------------------


func _handle_frame(opcode: int, payload: PackedByteArray) -> void:
	var fields := KancaProtocol.decode_message(opcode, payload)
	if fields.is_empty():
		if opcode != KancaProtocol.Op.BYE:
			_log("could not decode opcode %d" % opcode)
		return

	match opcode:
		KancaProtocol.Op.HELLO_ACK:
			_on_hello_ack(fields)
		KancaProtocol.Op.SCENE_RESET:
			_on_scene_reset(fields)
		KancaProtocol.Op.WELCOME:
			_on_welcome(fields)
		KancaProtocol.Op.NODE_UPSERT:
			registry.upsert(fields)
			var upserted_id := int(fields["node_id"])
			if _pending_mesh.has(upserted_id):
				var held: Dictionary = _pending_mesh[upserted_id]
				_pending_mesh.erase(upserted_id)
				_on_mesh(held)
			if _pending_clip.has(upserted_id):
				var held_clip: Dictionary = _pending_clip[upserted_id]
				_pending_clip.erase(upserted_id)
				_on_clip(held_clip)
			if _pending_state.has(upserted_id):
				var held_state: Dictionary = _pending_state[upserted_id]
				_pending_state.erase(upserted_id)
				for held_opcode in held_state:
					_apply_state(int(held_opcode), held_state[held_opcode])
			_queue_ack(upserted_id, int(fields["revision"]), KancaProtocol.AckKind.NODE)
		KancaProtocol.Op.NODE_REMOVE:
			var node_id := int(fields["node_id"])
			lod.forget(node_id)
			_mesh_revs.erase(node_id)
			_pending_clip.erase(node_id)
			_pending_state.erase(node_id)
			_clip_nodes.erase(node_id)
			registry.remove(node_id)
		KancaProtocol.Op.TRANSFORM:
			_on_transform(fields)
		KancaProtocol.Op.MESH_REPLACE:
			_on_mesh(fields)
		KancaProtocol.Op.LIGHT:
			_on_light(fields)
		KancaProtocol.Op.CAMERA:
			_on_camera(fields)
		KancaProtocol.Op.MATERIAL:
			_on_material(fields)
		KancaProtocol.Op.SHOTS:
			director.set_shots(fields.get("shots", []))
			_log("shots: %d" % director.shots.size())
		KancaProtocol.Op.CLIP:
			_on_clip(fields)
		KancaProtocol.Op.TIME_SYNC:
			director.on_time_sync(fields, Time.get_ticks_msec() / 1000.0, _rtt)
		KancaProtocol.Op.PLAYSTATE:
			director.on_playstate(fields)
		KancaProtocol.Op.LOD_VARIANT:
			_on_lod_variant(fields)
		KancaProtocol.Op.PONG:
			_on_pong(fields)
		KancaProtocol.Op.ERROR:
			_on_error(fields)
		KancaProtocol.Op.BYE:
			_handle_socket_lost("server closed the connection")


## Hold a node-scoped message whose NODE_UPSERT has not arrived yet.
func _hold_state(opcode: int, fields: Dictionary) -> void:
	var node_id := int(fields.get("node_id", 0))
	if node_id == 0:
		return
	var held: Dictionary = _pending_state.get(node_id, {})
	var first := not held.has(opcode)
	held[opcode] = fields
	_pending_state[node_id] = held
	if first:
		_log("op %d for node %d has no NODE_UPSERT yet; holding it" % [opcode, node_id])


## Replay the messages that were waiting for this node, in arrival order.
func _apply_state(opcode: int, fields: Dictionary) -> void:
	match opcode:
		KancaProtocol.Op.TRANSFORM:
			_on_transform(fields)
		KancaProtocol.Op.LIGHT:
			_on_light(fields)
		KancaProtocol.Op.CAMERA:
			_on_camera(fields)
		KancaProtocol.Op.MATERIAL:
			_on_material(fields)


func _on_hello_ack(fields: Dictionary) -> void:
	var version := int(fields.get("version", 0))
	if (version >> 8) != KancaProtocol.VERSION_MAJOR:
		_last_error = "protocol major mismatch: server %d, client %d" % [
			version >> 8, KancaProtocol.VERSION_MAJOR
		]
		_log(_last_error)
		disconnect_from_server()
		return
	generation = int(fields.get("generation", 0))
	scene_fps = float(fields.get("fps", 24.0))
	scene_name = str(fields.get("scene_name", ""))
	_log("handshake accepted: %s, generation %d, %d objects" % [
		scene_name, generation, int(fields.get("object_count", 0))
	])


func _on_scene_reset(fields: Dictionary) -> void:
	generation = int(fields.get("generation", 0))
	registry.clear()
	director.reset()
	lod.reset()
	_mesh_revs.clear()
	_pending_mesh.clear()
	_pending_clip.clear()
	_pending_state.clear()
	_clip_nodes.clear()
	_log("scene reset (generation %d)" % generation)


func _on_welcome(fields: Dictionary) -> void:
	_connected_once = true
	_backoff = BACKOFF_MIN
	_set_state(State.READY)
	scene_ready.emit(int(fields.get("generation", generation)))
	_log("welcome: %d shots, %d clips" % [
		int(fields.get("shot_count", 0)), int(fields.get("clip_count", 0))
	])


func _on_transform(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var node := registry.get_node3d(node_id)
	if node == null:
		_hold_state(KancaProtocol.Op.TRANSFORM, fields)
		return
	KancaApplier.apply_transform(node, fields)
	_queue_ack(node_id, int(fields["new_rev"]), KancaProtocol.AckKind.TRANSFORM)


func _on_mesh(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var mesh_node := registry.get_node3d(node_id) as MeshInstance3D
	if mesh_node != null:
		KancaApplier.apply_mesh(mesh_node, fields)
		lod.note_base(node_id, mesh_node)
	else:
		# Do not ACK geometry we could not attach: the server would otherwise
		# consider this revision delivered and never resend it.
		_pending_mesh[node_id] = fields
		_log("mesh for node %d arrived before its NODE_UPSERT; holding it" % node_id)
		return
	_mesh_revs[node_id] = int(fields["new_rev"])
	_queue_ack(node_id, int(fields["new_rev"]), KancaProtocol.AckKind.MESH)


func _on_clip(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var node := registry.get_node3d(node_id)
	if node == null:
		_pending_clip[node_id] = fields
		_log("clip for node %d arrived before its NODE_UPSERT; holding it" % node_id)
		return
	KancaApplier.apply_clip(node, fields)
	if (fields.get("samples", []) as Array).is_empty():
		_clip_nodes.erase(node_id)
	else:
		_clip_nodes[node_id] = true


func _seek_clips() -> void:
	if _clip_nodes.is_empty() or director == null:
		return
	var scene_time := director.playback_time
	for node_id in _clip_nodes:
		var node := registry.get_node3d(int(node_id))
		if node != null:
			KancaApplier.seek_clip(node, scene_time, director.playing)


func _on_light(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var node := registry.get_node3d(node_id)
	if node == null:
		_hold_state(KancaProtocol.Op.LIGHT, fields)
		return
	var light_type := int(fields.get("light_type", KancaProtocol.LightType.POINT))
	if not KancaApplier.light_matches(node, light_type):
		node = registry.replace_light(node_id, light_type)
	if node == null:
		_hold_state(KancaProtocol.Op.LIGHT, fields)
		return
	KancaApplier.apply_light(node, fields)
	_queue_ack(node_id, int(fields["revision"]), KancaProtocol.AckKind.LIGHT)


func _on_material(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var node := registry.get_node3d(node_id) as MeshInstance3D
	if node == null:
		_hold_state(KancaProtocol.Op.MATERIAL, fields)
		return
	KancaApplier.apply_material(node, fields)
	_queue_ack(node_id, int(fields["revision"]), KancaProtocol.AckKind.MATERIAL)


func _on_camera(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var camera := registry.get_node3d(node_id) as Camera3D
	if camera == null:
		_hold_state(KancaProtocol.Op.CAMERA, fields)
		return
	KancaApplier.apply_camera(camera, fields, _aspect())
	if bool(fields.get("active", false)):
		registry.set_active_camera(node_id)
		director.apply_default_camera(registry, node_id)
	_queue_ack(node_id, int(fields["revision"]), KancaProtocol.AckKind.CAMERA)


func _on_lod_variant(fields: Dictionary) -> void:
	var node_id := int(fields["node_id"])
	var base_rev := int(fields.get("base_rev", 0))
	if base_rev != int(_mesh_revs.get(node_id, -1)):
		# A stale variant raced a newer MESH_REPLACE; ask again next update.
		return
	var node := registry.get_node3d(node_id) as MeshInstance3D
	if node != null:
		lod.on_variant(node_id, node, fields)


func _on_pong(fields: Dictionary) -> void:
	var sent_us := int(fields.get("client_us", 0))
	if sent_us > 0:
		var rtt := float(Time.get_ticks_usec() - sent_us) / 1_000_000.0
		if rtt >= 0.0 and rtt < 5.0:
			_rtt = rtt
			director.set_rtt(rtt)


func _on_error(fields: Dictionary) -> void:
	_last_error = "%d: %s" % [int(fields.get("code", 0)), str(fields.get("message", ""))]
	_log("server error " + _last_error)
	if int(fields.get("code", 0)) == KancaProtocol.ErrorCode.PROTO_MAJOR:
		disconnect_from_server()


func _on_cut(camera_id: int, shot_name: String) -> void:
	_log("cut -> %s (node %d)" % [shot_name, camera_id])


# ---------------------------------------------------------------------------
# Outbound
# ---------------------------------------------------------------------------


func _send(opcode: int, payload: PackedByteArray) -> bool:
	if _peer == null or _peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return false
	_seq = (_seq + 1) & 0xFFFFFFFF
	var frame := KancaProtocol.encode_frame(opcode, _seq, payload)
	if _peer.put_data(frame) != OK:
		return false
	_bytes_sent += frame.size()
	_frames_sent += 1
	return true


func _queue_ack(node_id: int, revision: int, kind: int) -> void:
	if revision <= 0:
		return
	var key := "%d:%d" % [node_id, kind]
	var previous: Array = _pending_acks.get(key, [])
	if previous.is_empty() or int(previous[1]) < revision:
		_pending_acks[key] = [node_id, revision, kind]


func _flush_acks(now: float) -> void:
	if _pending_acks.is_empty() or now - _last_ack < ACK_INTERVAL:
		return
	var entries: Array = _pending_acks.values()
	var payload := KancaProtocol.encode_ack({
		"acked_seq": _last_server_seq,
		"entries": entries,
	})
	if _send(KancaProtocol.Op.ACK, payload):
		_last_ack = now
		_pending_acks.clear()


func _send_ping(now: float) -> void:
	if now - _last_ping < PING_INTERVAL:
		return
	_last_ping = now
	_send(KancaProtocol.Op.PING, KancaProtocol.encode_ping({
		"client_us": Time.get_ticks_usec(),
	}))


func _on_lod_request(node_id: int, level: int) -> void:
	_send(KancaProtocol.Op.LOD_REQUEST, KancaProtocol.encode_lod_request({
		"node_id": node_id,
		"level": level,
	}))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


func _set_state(value: int) -> void:
	if state == value:
		return
	state = value
	connection_state_changed.emit(value)


func _state_name() -> String:
	match state:
		State.CONNECTING: return "connecting"
		State.HANDSHAKE: return "handshake"
		State.READY: return "ready"
		_: return "disconnected"


func _aspect() -> float:
	if editor_container:
		return 16.0 / 9.0
	var size := get_viewport().get_visible_rect().size
	return size.x / maxf(size.y, 1.0)


func _viewport_height() -> float:
	var height := get_viewport().get_visible_rect().size.y
	if height > 1.0:
		return height
	# Headless/off-screen runs report an empty viewport; fall back to the
	# configured window height so the LOD metric stays meaningful.
	return float(ProjectSettings.get_setting("display/window/size/viewport_height", 720))


func _log(message: String) -> void:
	print("[Kanca] ", message)
	log_line.emit(message)


func _load_client_uuid() -> void:
	var config := ConfigFile.new()
	if config.load("user://kanca_client.cfg") == OK:
		_client_uuid = str(config.get_value("client", "uuid", ""))
	if _client_uuid.is_empty():
		var crypto := Crypto.new()
		_client_uuid = crypto.generate_random_bytes(16).hex_encode()
		var out := ConfigFile.new()
		out.set_value("client", "uuid", _client_uuid)
		out.save("user://kanca_client.cfg")


func _load_config() -> void:
	var config := ConfigFile.new()
	if config.load(CONFIG_PATH) != OK:
		return
	host = str(config.get_value("connection", "host", host))
	port = int(config.get_value("connection", "port", port))
	auto_connect = bool(config.get_value("connection", "auto_connect", auto_connect))


func _apply_cli_args() -> void:
	var args := OS.get_cmdline_user_args()
	var i := 0
	while i < args.size():
		match args[i]:
			"--kanca-host":
				if i + 1 < args.size():
					host = str(args[i + 1])
					i += 1
			"--kanca-port":
				if i + 1 < args.size():
					port = int(args[i + 1])
					i += 1
			"--kanca-connect":
				auto_connect = true
			"--kanca-no-autoconnect":
				auto_connect = false
			"--kanca-lod-off":
				if lod != null:
					lod.enabled = false
			"--kanca-lod-level":
				# Pin every mesh to one level (0, 1, 2); "auto" or -1 restores
				# distance-based selection.
				if i + 1 < args.size():
					var value := str(args[i + 1])
					_cli_lod_force = -1 if value == "auto" else clampi(int(value), -1, 2)
					i += 1
		i += 1
