@tool
extends EditorScenePostImport
## Reads the ``cutscene.json`` written by Blender's Bake next to the ``.glb``
## and attaches a :class:`KancaBakedPlayer` to the imported scene.
##
## Assign this script in the Import dock (or as an import default) for the
## baked ``.glb``.  Without a sidecar the scene imports unchanged.

const PLAYER_SCRIPT := "res://addons/kanca/runtime/baked_player.gd"


func _post_import(scene: Node) -> Object:
	var source := get_source_file()
	if source.is_empty():
		return scene
	var sidecar_path := source.get_base_dir().path_join("cutscene.json")
	if not FileAccess.file_exists(sidecar_path):
		return scene

	var text := FileAccess.get_file_as_string(sidecar_path)
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_warning("Kanca: could not parse %s" % sidecar_path)
		return scene

	scene.set_meta("kanca_cutscene", parsed)
	var player := Node.new()
	player.name = "KancaBakedPlayer"
	player.set_script(load(PLAYER_SCRIPT))
	scene.add_child(player)
	player.owner = scene
	return scene
