@tool
extends EditorPlugin
## E6 endpoint: reports when an edit made in Blender is present in a Godot node.
##
## Blender writes ``request.json``; every path is judged by the same test, a
## property read from a ``Node3D`` inside this editor process.

const RUNTIME := "res://addons/kanca/runtime/kanca_runtime.gd"

var _dir := OS.get_environment("KANCA_E6_DIR")
var _runtime: Node
var _pending: Dictionary = {}
var _bytes_before := 0
var _busy := false


func _enter_tree() -> void:
	EditorInterface.get_editor_settings().set_setting(
		"filesystem/import/blender/blender_path", OS.get_environment("KANCA_E6_BLENDER")
	)


func _process(_delta: float) -> void:
	OS.low_processor_usage_mode = false  # polling must not be throttled
	if _busy or EditorInterface.get_resource_filesystem().is_scanning():
		return
	if _runtime == null:
		_runtime = load(RUNTIME).new()
		_runtime.editor_container = true
		add_child(_runtime)
		_runtime.connect_to_server("127.0.0.1", int(OS.get_environment("KANCA_E6_PORT")))
		return
	if _pending.is_empty():
		_take_request()
	if _pending.is_empty():
		return
	if _pending["path"] == "live":
		_check_live()
	else:
		_check_file()


func _take_request() -> void:
	var path := _dir.path_join("request.json")
	if not FileAccess.file_exists(path):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	DirAccess.remove_absolute(path)
	_pending = parsed
	_bytes_before = int(_runtime.stats()["bytes_received"])


func _value(node: Node, kind: String) -> float:
	if kind == "transform":
		return (node as Node3D).position.x
	return (node as MeshInstance3D).get_aabb().end.y


func _matches(node: Node) -> bool:
	return node != null and absf(_value(node, _pending["kind"]) - float(_pending["expect"])) < 0.001


func _check_live() -> void:
	if not _runtime.is_ready():
		return
	var node: Node = _runtime._container.find_child(_pending["node"], true, false)
	if _matches(node):
		var stats: Dictionary = _runtime.stats()
		_reply(true, int(stats["bytes_received"]) - _bytes_before, int(stats["shots"]), int(stats["clips"]))


func _check_file() -> void:
	_busy = true
	var res: String = _pending["file"]
	var fs := EditorInterface.get_resource_filesystem()
	fs.update_file(res)
	fs.reimport_files(PackedStringArray([res]))
	var packed := ResourceLoader.load(res, "PackedScene", ResourceLoader.CACHE_MODE_REPLACE) as PackedScene
	var ok := false
	var shots := 0
	var clips := 0
	if packed != null:
		var scene := packed.instantiate()
		ok = _matches(scene.find_child(_pending["node"], true, false))
		if scene.has_meta("kanca_cutscene"):
			shots = (scene.get_meta("kanca_cutscene")["shots"] as Array).size()
		for player in scene.find_children("*", "AnimationPlayer", true, false):
			clips += (player as AnimationPlayer).get_animation_list().size()
		scene.free()
	_busy = false
	_reply(ok, FileAccess.get_file_as_bytes(res).size(), shots, clips)


func _reply(ok: bool, size: int, shots: int, clips: int) -> void:
	var out := {
		"id": _pending["id"], "t1": Time.get_unix_time_from_system(),
		"ok": ok, "bytes": size, "shots": shots, "clips": clips,
	}
	var tmp := _dir.path_join("response.tmp")
	var file := FileAccess.open(tmp, FileAccess.WRITE)
	file.store_string(JSON.stringify(out))
	file.close()
	DirAccess.rename_absolute(tmp, _dir.path_join("response.json"))
	_pending = {}
