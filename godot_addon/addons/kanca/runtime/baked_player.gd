extends Node
class_name KancaBakedPlayer
## Plays the shot list of a baked cutscene.
##
## ``bake_post_import.gd`` attaches this node to the imported glTF scene and
## stores the ``cutscene.json`` payload in the root's ``kanca_cutscene`` meta.
## It is the persistent-path counterpart of the live runtime's director: the
## same shot semantics, applied to a standard glTF asset.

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


func _ready() -> void:
	var data := _sidecar()
	if data.is_empty():
		set_process(false)
		return
	fps = maxf(float(data.get("fps", 24.0)), 1.0)
	frame_start = int(data.get("frame_start", 1))
	frame_end = int(data.get("frame_end", 250))
	_shots = data.get("shots", [])
	_shots.sort_custom(func(a, b): return float(a.get("time_s", 0.0)) < float(b.get("time_s", 0.0)))

	var parent := get_parent()
	for entry in data.get("nodes", []):
		var entry_name := str(entry.get("name", ""))
		if entry_name.is_empty():
			continue
		var node := parent.find_child(entry_name, true, false)
		if node != null:
			_id_to_node[int(entry.get("node_id", 0))] = node

	time = float(frame_start) / fps
	if autoplay:
		play()


func play() -> void:
	playing = true
	set_process(true)


func pause() -> void:
	playing = false


func seek(seconds: float) -> void:
	time = clampf(seconds, float(frame_start) / fps, float(frame_end) / fps)
	_apply_shot()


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
	_apply_shot()


func _apply_shot() -> void:
	var index := _shot_index_at(time)
	if index == _index:
		return
	_index = index
	var shot: Dictionary = _shots[index]
	var node = _id_to_node.get(int(shot.get("camera_id", 0)))
	if node is Camera3D:
		node.current = true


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


func _sidecar() -> Dictionary:
	var node: Node = get_parent()
	while node != null:
		if node.has_meta("kanca_cutscene"):
			var data = node.get_meta("kanca_cutscene")
			return data if data is Dictionary else {}
		node = node.get_parent()
	return {}
