@tool
extends EditorPlugin
## Registers the Kanca dock and the ``KancaRuntime`` autoload.
##
## The runtime is only instantiated when the project runs; the dock writes the
## connection settings that the game reads on start.

const AUTOLOAD_NAME := "KancaRuntime"
const AUTOLOAD_PATH := "res://addons/kanca/runtime/kanca_runtime.gd"
const DOCK_SCRIPT := preload("res://addons/kanca/dock.gd")

var _dock: Control


func _enter_tree() -> void:
	_dock = VBoxContainer.new()
	_dock.set_script(DOCK_SCRIPT)
	_dock.name = "Kanca"
	add_control_to_dock(DOCK_SLOT_RIGHT_BL, _dock)

	if not ProjectSettings.has_setting("autoload/" + AUTOLOAD_NAME):
		add_autoload_singleton(AUTOLOAD_NAME, AUTOLOAD_PATH)


func _exit_tree() -> void:
	if _dock != null:
		remove_control_from_docks(_dock)
		_dock.queue_free()
		_dock = null
	if ProjectSettings.has_setting("autoload/" + AUTOLOAD_NAME):
		remove_autoload_singleton(AUTOLOAD_NAME)
