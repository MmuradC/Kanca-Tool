extends SceneTree
## Baked-path conformance.
##
## Imports the baked GLB the same way a game would and checks that the
## persistent path carries what a cutscene needs: node identity through the
## ``kanca_id`` extras, one merged animation instead of one per object, and the
## shot list driving ``Camera3D.current`` off the same scene clock as the live
## path.
##
## Usage:
##   godot --headless --path tests/godot_project --script res://bake_conformance.gd

const GLB := "res://baked/KancaDemo.glb"
const PLAYER := "KancaBakedPlayer"
## (scene seconds, expected shot index, expected camera name)
const CUTS := [
	[0.05, 0, "CAM_Wide"],
	[1.50, 1, "CAM_Close"],
	[2.50, 2, "CAM_Orbit"],
	[3.50, 3, "CAM_Wide"],
]

var _failures: Array[String] = []
var _checks: int = 0


## ``_initialize`` rather than ``_init``: the imported scene has to enter the
## tree for ``KancaBakedPlayer._ready`` to run, and during ``_init`` the root
## window is not ready for children yet.
func _initialize() -> void:
	if not ResourceLoader.exists(GLB):
		push_error("missing %s - run tests/bake/check_bake.py first" % GLB)
		quit(2)
		return

	var packed := load(GLB) as PackedScene
	_check(packed != null, "glb imports as a PackedScene")
	if packed == null:
		_finish()
		return
	var scene := packed.instantiate()
	var player := scene.find_child(PLAYER, true, false)
	_check(player != null, "post-import attached %s" % PLAYER)
	if player == null:
		_finish()
		return

	var baked := player as KancaBakedPlayer
	_check(baked != null, "player has the KancaBakedPlayer script")
	if baked == null:
		_finish()
		return
	baked.autoplay = false
	# Not added to the tree: entering it would start wall-clock playback, and the
	# checks below are deterministic seeks.  ``ensure_configured`` is the same
	# entry point ``_ready`` uses.
	_check(baked.ensure_configured(), "sidecar parsed and nodes resolved")

	_check(absf(float(player.fps) - 24.0) < 0.001, "fps from sidecar: %s" % player.fps)
	_check(baked.shot_count() == 4, "shot count: %d" % baked.shot_count())
	_check(player.mapped_node_count() == 18, "mapped nodes: %d/18" % player.mapped_node_count())

	var state: Dictionary = baked.animation_state()
	_check(str(state["name"]) == "KancaBaked", "merged clip name: '%s'" % state["name"])
	_check(float(state["length"]) > 3.9, "merged clip length: %.3f" % float(state["length"]))
	var merged := _animation(scene)
	_check(merged != null, "merged animation is in the player's library")
	if merged != null:
		# At least one track per animated object; the importer writes one track
		# per animated property, so the exact count is not interesting.
		_check(merged.get_track_count() >= 3,
			"merged tracks: %d for Hero, HeroRing and Moon" % merged.get_track_count())


	# Every cut boundary must select the camera the sidecar names.
	for entry in CUTS:
		var t := float(entry[0])
		var want_index := int(entry[1])
		var want_camera := str(entry[2])
		baked.seek(t)
		_check(baked.active_shot_index() == want_index,
			"t=%.2fs -> shot %d (got %d)" % [t, want_index, baked.active_shot_index()])
		var camera := _current_camera(scene)
		_check(camera != null and camera.name == want_camera,
			"t=%.2fs -> camera %s" % [t, want_camera])

	# The scene animation must follow the same clock, not just the cuts: compare
	# the node's pose with the clip's own key at that time.
	var hero := scene.find_child("Hero", true, false)
	_check(hero != null, "hero node resolved")
	var hero_track := _translation_track(merged, "Hero")
	_check(hero_track >= 0, "hero has a translation track")
	if hero != null and hero_track >= 0:
		var keys := merged.track_get_key_count(hero_track)
		var low := INF
		var high := -INF
		for k in keys:
			var value: Vector3 = merged.track_get_key_value(hero_track, k)
			low = minf(low, value.y)
			high = maxf(high, value.y)
		_check(high - low > 0.2, "hero clip carries the bob (y %.3f..%.3f)" % [low, high])

		var probe := keys / 2
		var want: Vector3 = merged.track_get_key_value(hero_track, probe)
		var when := merged.track_get_key_time(hero_track, probe)
		baked.seek(when)
		_check(hero.position.distance_to(want) < 0.002,
			"hero pose matches the clip at t=%.2fs (%.3f vs %.3f)" % [when, hero.position.y, want.y])
		var anim_state: Dictionary = baked.animation_state()
		_check(absf(float(anim_state["position"]) - when) < 0.06,
			"clip position follows the clock: %.3f" % float(anim_state["position"]))

	_finish()


## Index of the translation track that drives ``path``, or -1.
func _translation_track(anim: Animation, path: String) -> int:
	if anim == null:
		return -1
	for track in anim.get_track_count():
		if anim.track_get_type(track) != Animation.TYPE_POSITION_3D:
			continue
		if str(anim.track_get_path(track)) == path:
			return track
	return -1


func _animation(scene: Node) -> Animation:
	for node in scene.find_children("*", "AnimationPlayer", true, false):
		var player := node as AnimationPlayer
		if player != null and player.has_animation("KancaBaked"):
			return player.get_animation("KancaBaked")
	return null


func _current_camera(scene: Node) -> Camera3D:
	for node in scene.find_children("*", "Camera3D", true, false):
		var camera := node as Camera3D
		if camera != null and camera.current:
			return camera
	return null


func _check(ok: bool, message: String) -> void:
	if ok:
		_checks += 1
		print("ok   ", message)
	else:
		_failures.append(message)
		print("FAIL ", message)


func _finish() -> void:
	if _failures.is_empty():
		print("KANCA_BAKE_CONFORMANCE ok checks=%d" % _checks)
		quit(0)
	else:
		print("KANCA_BAKE_CONFORMANCE fail failures=%d" % _failures.size())
		for failure in _failures:
			print("  - ", failure)
		quit(2)
