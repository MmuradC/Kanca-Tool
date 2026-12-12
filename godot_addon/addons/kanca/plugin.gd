@tool
extends EditorPlugin
## Registers the Kanca dock, the live panel and the ``KancaRuntime`` autoload.
##
## The autoload only connects when the project runs.  Inside the editor the
## live panel runs its own runtime for scenes marked ``kanca_live``.

const AUTOLOAD_NAME := "KancaRuntime"
const AUTOLOAD_PATH := "res://addons/kanca/runtime/kanca_runtime.gd"
const DOCK_SCRIPT := preload("res://addons/kanca/dock.gd")
const EDITOR_LIVE := preload("res://addons/kanca/editor_live.gd")
const LIVE_SCENE := "res://live.tscn"

var _dock: Control
var _live: VBoxContainer


func _enter_tree() -> void:
	_dock = VBoxContainer.new()
	_dock.set_script(DOCK_SCRIPT)
	_dock.name = "Kanca"
	add_control_to_dock(DOCK_SLOT_RIGHT_BL, _dock)

	if not ProjectSettings.has_setting("autoload/" + AUTOLOAD_NAME):
		add_autoload_singleton(AUTOLOAD_NAME, AUTOLOAD_PATH)

	_live = EDITOR_LIVE.new()
	add_control_to_bottom_panel(_live, "Kanca Canlı")
	scene_changed.connect(_on_scene_changed)
	scene_closed.connect(_on_scene_closed)
	_open_initial_scene.call_deferred()


## The editor restores the last scenes after plugins load, so wait before
## deciding that nothing is open.
func _open_initial_scene() -> void:
	await get_tree().create_timer(1.5).timeout
	var root := EditorInterface.get_edited_scene_root()
	# A project opened for the first time shows the main (game) scene.
	var main_scene := str(ProjectSettings.get_setting("application/run/main_scene", ""))
	var default_view := root == null or root.scene_file_path == main_scene
	if default_view and ResourceLoader.exists(LIVE_SCENE):
		EditorInterface.open_scene_from_path(LIVE_SCENE)
	else:
		_on_scene_changed(root)


func _on_scene_changed(root: Node) -> void:
	_live.follow(root)
	if _live.is_live_scene(root):
		make_bottom_panel_item_visible(_live)


func _on_scene_closed(_path: String) -> void:
	_live.follow(EditorInterface.get_edited_scene_root())


func _exit_tree() -> void:
	if _live != null:
		_live.stop()
		remove_control_from_bottom_panel(_live)
		_live.queue_free()
		_live = null
	if _dock != null:
		remove_control_from_docks(_dock)
		_dock.queue_free()
		_dock = null


## Only when the plugin is switched off.  Doing this in ``_exit_tree`` would also
## run on every editor quit, while the scene tree is busy.
func _disable_plugin() -> void:
	if ProjectSettings.has_setting("autoload/" + AUTOLOAD_NAME):
		remove_autoload_singleton(AUTOLOAD_NAME)
