@tool
extends VBoxContainer
## Editor dock: connection settings and a short usage checklist.
##
## Godot has no built-in control channel to a running game, so the dock writes
## ``user://kanca.cfg`` and the ``KancaRuntime`` autoload reads it when the game
## starts.  The in-game HUD (see ``demo/godot_project``) shows live counters.

const CONFIG_PATH := "user://kanca.cfg"

var _host: LineEdit
var _port: SpinBox
var _auto_connect: CheckBox
var _status: Label
var _config_label: Label


func _ready() -> void:
	add_theme_constant_override("separation", 6)

	var title := Label.new()
	title.text = "Kanca Live Sync"
	title.add_theme_font_size_override("font_size", 15)
	add_child(title)

	var info := Label.new()
	info.text = "Blender: View3D > Sidebar > Kanca > Start Live.\nGodot: open res://live.tscn to sync inside the editor, or run the project (F5)."
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_theme_color_override("font_color", Color(0.7, 0.72, 0.78))
	add_child(info)

	add_child(HSeparator.new())

	var host_row := HBoxContainer.new()
	var host_label := Label.new()
	host_label.text = "Host"
	host_label.custom_minimum_size.x = 60
	_host = LineEdit.new()
	_host.text = "127.0.0.1"
	_host.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	host_row.add_child(host_label)
	host_row.add_child(_host)
	add_child(host_row)

	var port_row := HBoxContainer.new()
	var port_label := Label.new()
	port_label.text = "Port"
	port_label.custom_minimum_size.x = 60
	_port = SpinBox.new()
	_port.min_value = 1
	_port.max_value = 65535
	_port.value = 7777
	_port.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	port_row.add_child(port_label)
	port_row.add_child(_port)
	add_child(port_row)

	_auto_connect = CheckBox.new()
	_auto_connect.text = "Connect automatically when the game starts"
	_auto_connect.button_pressed = true
	add_child(_auto_connect)

	var buttons := HBoxContainer.new()
	var save := Button.new()
	save.text = "Save settings"
	save.pressed.connect(_save)
	buttons.add_child(save)

	var open := Button.new()
	open.text = "Open user folder"
	open.pressed.connect(_open_user_folder)
	buttons.add_child(open)
	add_child(buttons)

	_status = Label.new()
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(_status)

	_config_label = Label.new()
	_config_label.text = "Config: " + ProjectSettings.globalize_path(CONFIG_PATH)
	_config_label.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	_config_label.add_theme_color_override("font_color", Color(0.6, 0.62, 0.68))
	add_child(_config_label)

	add_child(HSeparator.new())

	var bake := Label.new()
	bake.text = "Bake: Blender > Kanca > Bake writes <scene>.glb + cutscene.json. Import the .glb with the post-import script addons/kanca/import/bake_post_import.gd to get a self-playing cutscene."
	bake.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bake.add_theme_color_override("font_color", Color(0.7, 0.72, 0.78))
	add_child(bake)

	_load()


func _save() -> void:
	var config := ConfigFile.new()
	config.set_value("connection", "host", _host.text.strip_edges())
	config.set_value("connection", "port", int(_port.value))
	config.set_value("connection", "auto_connect", _auto_connect.button_pressed)
	var err := config.save(CONFIG_PATH)
	if err == OK:
		_status.text = "Saved. Start the game with F5; the HUD connects to %s:%d." % [_host.text, int(_port.value)]
	else:
		_status.text = "Could not save: error %d" % err


func _open_user_folder() -> void:
	OS.shell_open(ProjectSettings.globalize_path("user://"))


func _load() -> void:
	var config := ConfigFile.new()
	if config.load(CONFIG_PATH) != OK:
		return
	_host.text = str(config.get_value("connection", "host", _host.text))
	_port.value = int(config.get_value("connection", "port", int(_port.value)))
	_auto_connect.button_pressed = bool(config.get_value("connection", "auto_connect", true))
	_status.text = "Loaded existing settings."
