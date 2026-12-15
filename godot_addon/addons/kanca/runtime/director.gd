@tool
extends RefCounted
class_name KancaDirector
## Cutscene clock and camera-cut director.
##
## ``TIME_SYNC`` carries timeline seconds, not a wall-clock timestamp.  The
## client anchors that value at the moment it arrives (plus ``rtt/2``) and
## extrapolates locally, re-anchoring on every sync.  A drift above 40 ms snaps
## hard, which is the same rule used for animation players.

signal cut_applied(camera_id: int, shot_name: String)

const HARD_SNAP := 0.040
const SOFT_CORRECTION := 0.2

var shots: Array = []
var playing: bool = false
var speed: float = 1.0
var playback_time: float = 0.0
var rtt: float = 0.0
var has_sync: bool = false
var frame_start: int = 0
var frame_end: int = 0

var _base_time: float = 0.0
var _sync_mono: float = 0.0
var _active_index: int = -1
##: True when the last applied shot was the scene's opening shot rather than a
##: cut during playback.  A client that connects mid-scene applies its first
##: shot late (the shot list arrives after the full state), which is a cold
##: start, not a timing error of the cut logic.
var last_cut_was_initial: bool = false
var _active_camera_id: int = 0
var _active_camera: Camera3D = null


func reset() -> void:
	shots.clear()
	playing = false
	speed = 1.0
	playback_time = 0.0
	has_sync = false
	_base_time = 0.0
	_sync_mono = 0.0
	_active_index = -1
	_active_camera_id = 0
	_active_camera = null
	last_cut_was_initial = false
	frame_start = 0
	frame_end = 0


func set_shots(value: Array) -> void:
	shots = value.duplicate(true)
	shots.sort_custom(func(a, b): return float(a.get("time_s", 0.0)) < float(b.get("time_s", 0.0)))
	_active_index = -1


func set_rtt(value: float) -> void:
	# EWMA keeps a single noisy PONG from moving the cut boundary.
	rtt = value if rtt <= 0.0 else lerpf(rtt, value, 0.2)


func on_time_sync(fields: Dictionary, recv_mono: float, rtt_now: float) -> void:
	var authoritative := float(fields.get("time_s", 0.0))
	var new_speed := float(fields.get("speed", 1.0))
	var predicted := authoritative + rtt_now * 0.5 * new_speed

	if not has_sync:
		_base_time = predicted
	elif absf(speed - new_speed) > 0.0001:
		_base_time = predicted
	else:
		var expected := _base_time + (recv_mono - _sync_mono) * speed
		var error := predicted - expected
		if absf(error) > HARD_SNAP:
			_base_time = predicted
		else:
			_base_time = expected + error * SOFT_CORRECTION

	_sync_mono = recv_mono
	speed = new_speed
	playing = bool(fields.get("playing", false))
	has_sync = true
	_recompute(recv_mono)


func on_playstate(fields: Dictionary) -> void:
	playing = bool(fields.get("playing", false))
	frame_start = int(fields.get("frame_start", frame_start))
	frame_end = int(fields.get("frame_end", frame_end))


func advance(delta: float) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if has_sync:
		_recompute(now)
	elif playing:
		playback_time += delta * speed


func _recompute(now_mono: float) -> void:
	playback_time = _base_time + ((now_mono - _sync_mono) * speed if playing else 0.0)


# ---------------------------------------------------------------------------
# Cuts
# ---------------------------------------------------------------------------


## Binary search: the last shot whose start time is <= ``t``.
func shot_index_at(t: float) -> int:
	if shots.is_empty():
		return -1
	var lo := 0
	var hi := shots.size() - 1
	var result := 0
	while lo <= hi:
		@warning_ignore("integer_division")
		var mid := (lo + hi) / 2
		if float(shots[mid].get("time_s", 0.0)) <= t:
			result = mid
			lo = mid + 1
		else:
			hi = mid - 1
	return result


func apply_cut(registry: KancaRegistry) -> void:
	if shots.is_empty() or registry == null:
		return
	var index := shot_index_at(playback_time)
	if index == _active_index:
		return
	last_cut_was_initial = _active_index == -1
	_active_index = index
	var shot: Dictionary = shots[index]
	var camera := registry.get_node3d(int(shot.get("camera_id", 0))) as Camera3D
	if camera == null:
		return
	if _active_camera != null and is_instance_valid(_active_camera) and _active_camera != camera:
		_active_camera.current = false
	camera.current = true
	_active_camera = camera
	_active_camera_id = int(shot.get("camera_id", 0))
	registry.set_active_camera(_active_camera_id)
	cut_applied.emit(_active_camera_id, str(shot.get("name", "")))


## Used while no cut list exists: make the camera Blender marked active current.
func apply_default_camera(registry: KancaRegistry, camera_id: int) -> void:
	if registry == null or camera_id == 0 or not shots.is_empty():
		return
	if camera_id == _active_camera_id:
		return
	var camera := registry.get_node3d(camera_id) as Camera3D
	if camera == null:
		return
	if _active_camera != null and is_instance_valid(_active_camera):
		_active_camera.current = false
	camera.current = true
	_active_camera = camera
	_active_camera_id = camera_id
	registry.set_active_camera(camera_id)
	cut_applied.emit(camera_id, "default")


func current_camera() -> Camera3D:
	return _active_camera if _active_camera != null and is_instance_valid(_active_camera) else null


func current_shot_name() -> String:
	if _active_index < 0 or _active_index >= shots.size():
		return "-"
	return str(shots[_active_index].get("name", "-"))


func clip_offset_for(node_frame_start: int, fps: float) -> float:
	return float(node_frame_start) / maxf(fps, 1.0)
