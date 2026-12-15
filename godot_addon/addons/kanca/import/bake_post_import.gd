@tool
extends EditorScenePostImport
## Reads the ``cutscene.json`` written by Blender's Bake next to the ``.glb``,
## merges the glTF animations into one clip and attaches a
## :class:`KancaBakedPlayer` to the imported scene.
##
## Assign this script in the Import dock for the baked ``.glb``, or make it the
## default for the scene importer (Project Settings > Import Defaults) so every
## bake is playable without a manual step.  Without a sidecar the scene imports
## unchanged, which is what makes a project-wide default safe.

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
	_merge_animations(scene)

	var player := Node.new()
	player.name = "KancaBakedPlayer"
	player.set_script(load(PLAYER_SCRIPT))
	scene.add_child(player)
	player.owner = scene
	return scene


## Blender exports one animation per animated object (named after the object),
## and an AnimationPlayer plays one animation at a time.  Merging every track
## into a single clip is what lets a baked cutscene advance all animated nodes
## from the one scene clock the live path also uses.
##
## The importer also pads each animation with single-key tracks for the nodes it
## does not animate (so blending between animations does not carry a pose over).
## Copying blindly would therefore write several tracks for the same property,
## and the last one — a constant — silently wins over the real animation.  Only
## the richest track per (path, type) is kept.
func _merge_animations(scene: Node) -> void:
	var players := scene.find_children("*", "AnimationPlayer", true, false)
	if players.is_empty():
		return
	var anim_player := players[0] as AnimationPlayer
	if anim_player == null:
		return

	# (path, type) -> [key_count, source animation, track index]
	var richest: Dictionary = {}
	for library_name in anim_player.get_animation_library_list():
		var library := anim_player.get_animation_library(library_name)
		if library == null:
			continue
		for anim_name in library.get_animation_list():
			var anim := library.get_animation(anim_name)
			if anim == null:
				continue
			for track in anim.get_track_count():
				var key := "%s|%d" % [str(anim.track_get_path(track)), anim.track_get_type(track)]
				var keys := anim.track_get_key_count(track)
				var current: Array = richest.get(key, [-1, null, -1])
				if keys > int(current[0]):
					richest[key] = [keys, anim, track]
	if richest.is_empty():
		return

	var merged := Animation.new()
	var merged_name := str(load(PLAYER_SCRIPT).MERGED_ANIMATION)
	var length := 0.0
	for entry in richest.values():
		var anim: Animation = entry[1]
		var track := int(entry[2])
		var keys := anim.track_get_key_count(track)
		if keys > 0:
			length = maxf(length, anim.track_get_key_time(track, keys - 1))
		anim.copy_track(track, merged)
	merged.length = maxf(length, 0.001)

	var single := AnimationLibrary.new()
	single.add_animation(merged_name, merged)
	for library_name in anim_player.get_animation_library_list():
		anim_player.remove_animation_library(library_name)
	anim_player.add_animation_library("", single)
