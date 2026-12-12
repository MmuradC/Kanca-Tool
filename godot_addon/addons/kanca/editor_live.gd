@tool
extends VBoxContainer
## Live sync inside the editor, without running the game.
##
## Opening a scene whose root carries the ``kanca_live`` meta starts a
## :class:`KancaRuntime` under that root: the synced nodes show up in the 3D
## viewport and this bottom panel shows what the current shot camera sees.  The
## synced nodes have no owner, so saving the scene never writes them to disk.

const LIVE_META := "kanca_live"
const RUNTIME := preload("res://addons/kanca/runtime/kanca_runtime.gd")

var _runtime: Node
var _scene_root: Node
var _status: Label
var _viewport: SubViewport
var _camera: Camera3D


func _init() -> void:
	custom_minimum_size = Vector2(0, 320)
	_status = Label.new()
	add_child(_status)
	var aspect := AspectRatioContainer.new()
	aspect.ratio = 16.0 / 9.0
	aspect.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(aspect)
	var frame := SubViewportContainer.new()
	frame.stretch = true
	aspect.add_child(frame)
	_viewport = SubViewport.new()
	frame.add_child(_viewport)
	_camera = Camera3D.new()
	_viewport.add_child(_camera)
	_show_idle()


static func is_live_scene(root: Node) -> bool:
	return root != null and root.has_meta(LIVE_META)


## Follow the edited scene: connect in a live scene, disconnect anywhere else.
func follow(root: Node) -> void:
	if root == _scene_root and is_instance_valid(_runtime):
		return
	stop()
	if not is_live_scene(root):
		return
	_scene_root = root
	_runtime = RUNTIME.new()
	_runtime.name = "KancaLive"
	_runtime.editor_container = true
	root.add_child(_runtime)  # no owner: never saved with the scene
	_viewport.world_3d = root.get_viewport().find_world_3d()
	_runtime.connect_to_server()


func stop() -> void:
	if is_instance_valid(_runtime):
		_runtime.disconnect_from_server()
		_runtime.queue_free()
	_runtime = null
	_scene_root = null
	_show_idle()


func _show_idle() -> void:
	_status.text = "Open res://live.tscn to see the Blender scene here."


func _process(_delta: float) -> void:
	if not is_instance_valid(_runtime):
		return
	var stats: Dictionary = _runtime.stats()
	_status.text = "%s:%d  ·  %s  ·  %s  ·  shot %s  ·  %.2f s" % [
		_runtime.host, _runtime.port, str(stats["state"]),
		str(stats["scene"]), str(stats["shot"]), float(stats["playback"]),
	]
	var source: Camera3D = _runtime.director.current_camera() if _runtime.director != null else null
	if source == null or not source.is_inside_tree():
		return
	_camera.global_transform = source.global_transform
	_camera.fov = source.fov
	_camera.near = source.near
	_camera.far = source.far
	_camera.keep_aspect = source.keep_aspect
	_camera.current = true
