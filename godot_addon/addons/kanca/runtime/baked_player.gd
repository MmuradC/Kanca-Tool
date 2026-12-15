extends Node
class_name KancaBakedPlayer
## Plays a baked cutscene: the shot list plus the scene animation.
##
## ``bake_post_import.gd`` attaches this node to the imported glTF scene, stores
## the ``cutscene.json`` payload in the root's ``kanca_cutscene`` meta and merges
## the per-object glTF animations into one ``MERGED_ANIMATION`` clip.
##
## It is the persistent-path counterpart of the live runtime's director: the same
## shot semantics and the same single scene clock, applied to a standard glTF
## asset.  Identity comes from the ``kanca_id`` glTF extras (Godot exposes them
## as node metadata), so a node keeps its mapping even when Godot renames
## duplicates during import (``Cube`` -> ``Cube2``).

## Name of the single merged animation the post-import script builds.  It is
## read from here so the two sides cannot drift apart.
const MERGED_ANIMATION := "KancaBaked"
## Same tolerance as the live path: a larger error snaps the clip.
const HARD_SNAP := 0.04

@export var autoplay: bool = true
@export var loop: bool = true

var fps: float = 24.0
var frame_start: int = 1
var frame_end: int = 250
var playing: bool = false
var time: float = 0.0

var _shots: Array = []
var _id_to_node: Dictionary = {}
var _index: int = -1
var _anim_player: AnimationPlayer = null
var _anim_name: String = ""
var _configured: bool = false
var _active_camera: Camera3D = null


func _ready() -> void:
	if ensure_configured() and autoplay:
		play()


## Read the sidecar and resolve the nodes.  Runs from ``_ready`` in a game; it
## is public and idempotent so a host (or a test) can drive the player without
## waiting for the node to enter the tree.  Returns whether a cutscene was found.
func ensure_configured() -> bool:
	if _configured:
		return true
	var data := _sidecar()
	if data.is_empty():
		set_process(false)
		return false
	_configured = true
	fps = maxf(float(data.get("fps", 24.0)), 1.0)
	frame_start = int(data.get("frame_start", 1))
	frame_end = int(data.get("frame_end", 250))
	_shots = data.get("shots", [])
	_shots.sort_custom(func(a, b): return float(a.get("time_s", 0.0)) < float(b.get("time_s", 0.0)))

	_map_nodes(data)
	_find_animation()

	time = float(frame_start) / fps
	_sync()
	return true


## Wall-clock seconds since ``frame_start``, or the raw scene seconds.
func scene_time() -> float:
	return time


func play() -> void:
	playing = true
	set_process(true)


func pause() -> void:
	playing = false
	_sync()


func seek(seconds: float) -> void:
	time = clampf(seconds, float(frame_start) / fps, float(frame_end) / fps)
	_sync()


## Animation position and the length the clip reports, for the dock and tests.
func animation_state() -> Dictionary:
	if _anim_player == null or _anim_name.is_empty():
		return {"name": "", "position": 0.0, "length": 0.0}
	var anim := _anim_player.get_animation(_anim_name)
	return {
		"name": _anim_name,
		"position": _anim_player.current_animation_position,
		"length": anim.length if anim != null else 0.0,
	}


func active_shot_index() -> int:
	return _index


func shot_count() -> int:
	return _shots.size()


## How many sidecar nodes were resolved to nodes in the imported scene.
func mapped_node_count() -> int:
	return _id_to_node.size()


func _process(delta: float) -> void:
	if not playing or _shots.is_empty():
		return
	time += delta
	var end_time := float(frame_end) / fps
	if time > end_time:
		if loop:
			time = float(frame_start) / fps
		else:
			time = end_time
			playing = false
	_sync()


## Bring the camera cut and the scene animation onto the same clock.
func _sync() -> void:
	_apply_shot()
	_sync_animation()


func _apply_shot() -> void:
	var index := _shot_index_at(time)
	if index == _index:
		return
	_index = index
	var shot: Dictionary = _shots[index]
	var node = _id_to_node.get(int(shot.get("camera_id", 0)) & 0xFFFFFFFF)
	if not node is Camera3D:
		return
	# Clear the previous camera explicitly: outside a viewport Godot does not do
	# it for us, and two "current" cameras make the active one undefined.
	if _active_camera != null and is_instance_valid(_active_camera) and _active_camera != node:
		_active_camera.current = false
	node.current = true
	_active_camera = node


func _sync_animation() -> void:
	if _anim_player == null or _anim_name.is_empty():
		return
	if not _anim_player.has_animation(_anim_name):
		return
	# glTF animation times are scene seconds (frame / fps), so the director clock
	# maps onto them without an offset.
	var length := _anim_player.get_animation(_anim_name).length
	var local := clampf(time, 0.0, maxf(length, 0.0))
	if _anim_player.current_animation != _anim_name:
		# A finished animation clears ``current_animation``, and ``seek`` is a
		# no-op while no animation is assigned: re-arm it first.
		_anim_player.play(_anim_name)
	if playing:
		if absf(_anim_player.current_animation_position - local) > HARD_SNAP:
			_anim_player.seek(local, true)
	else:
		if _anim_player.is_playing():
			_anim_player.pause()
		_anim_player.seek(local, true)


func _shot_index_at(t: float) -> int:
	if _shots.is_empty():
		return -1
	var lo := 0
	var hi := _shots.size() - 1
	var result := 0
	while lo <= hi:
		@warning_ignore("integer_division")
		var mid := (lo + hi) / 2
		if float(_shots[mid].get("time_s", 0.0)) <= t:
			result = mid
			lo = mid + 1
		else:
			hi = mid - 1
	return result


## ``node_id`` -> imported node, by stable id first and by name as a fallback.
func _map_nodes(data: Dictionary) -> void:
	var root := get_parent()
	if root == null:
		return
	var by_id: Dictionary = {}
	for node in root.find_children("*", "", true, false):
		var kid := int(node.get_meta("kanca_id", 0)) & 0xFFFFFFFF
		if kid != 0:
			by_id[kid] = node
	for entry in data.get("nodes", []):
		var node_id := int(entry.get("node_id", 0)) & 0xFFFFFFFF
		var node: Node = by_id.get(node_id)
		if node == null:
			var entry_name := str(entry.get("name", ""))
			if entry_name.is_empty():
				continue
			node = root.find_child(entry_name, true, false)
		if node != null:
			_id_to_node[node_id] = node


func _find_animation() -> void:
	var root := get_parent()
	if root == null:
		return
	var players := root.find_children("*", "AnimationPlayer", true, false)
	if players.is_empty():
		return
	_anim_player = players[0] as AnimationPlayer
	if _anim_player == null:
		return
	if _anim_player.has_animation(MERGED_ANIMATION):
		_anim_name = MERGED_ANIMATION
		return
	# Unmerged import (the post-import script was not assigned): play the first
	# animation and say so instead of silently showing a frozen pose.
	var list := _anim_player.get_animation_list()
	if not list.is_empty():
		_anim_name = str(list[0])
		push_warning(
			"Kanca: '%s' was imported without the merged clip; using '%s' only. "
			% [root.name, _anim_name]
			+ "Assign addons/kanca/import/bake_post_import.gd in the Import dock."
		)


func _sidecar() -> Dictionary:
	var node: Node = get_parent()
	while node != null:
		if node.has_meta("kanca_cutscene"):
			var data = node.get_meta("kanca_cutscene")
			return data if data is Dictionary else {}
		node = node.get_parent()
	return {}
