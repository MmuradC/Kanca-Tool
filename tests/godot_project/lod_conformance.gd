extends SceneTree
## Three-level LOD policy of KancaLodManager.
##
## Pins the parts that are easy to break and hard to see in a live session:
## the hysteresis band of each boundary, the direct LOD0 -> LOD2 jump (only the
## needed level is requested), the "unavailable" answer capping higher levels,
## the forced-level mode, and that switching LOD off restores the full mesh.
##
## Usage:
##   godot --headless --path tests/godot_project --script res://lod_conformance.gd

const LodManager = preload("res://addons/kanca/runtime/lod_manager.gd")
const Registry = preload("res://addons/kanca/runtime/registry.gd")

const NODE_ID := 7
const VIEWPORT_H := 1080.0


class FakeRegistry extends "res://addons/kanca/runtime/registry.gd":
	var node: MeshInstance3D

	func mesh_ids() -> Array:
		return [NODE_ID]

	func get_node3d(node_id: int) -> Node3D:
		return node if node_id == NODE_ID else null


var _failures: int = 0
var _requests: Array = []


func _initialize() -> void:
	_check_thresholds()
	await _check_flow()
	if _failures == 0:
		print("KANCA_LOD ok levels=3 thresholds=200/80 hysteresis=0.85")
		quit(0)
	else:
		print("KANCA_LOD fail failures=%d" % _failures)
		quit(1)


func _expect(condition: bool, message: String) -> void:
	if not condition:
		_failures += 1
		print("FAIL: " + message)


func _check_thresholds() -> void:
	var cases := [
		# [pixels, current level, expected level]
		[300.0, 0, 0],
		[180.0, 0, 0],   # inside the 170..230 band: stay
		[169.0, 0, 1],
		[225.0, 1, 1],   # inside the band from the other side: stay
		[231.0, 1, 0],
		[60.0, 0, 2],    # far cut: straight to LOD2
		[85.0, 2, 2],    # inside the 68..92 band: stay
		[95.0, 2, 1],
		[240.0, 2, 0],   # close cut: straight back to LOD0
	]
	for case in cases:
		var got := LodManager.level_for_pixels(float(case[0]), int(case[1]))
		_expect(got == int(case[2]), "level_for_pixels(%s, %d) = %d, want %d" % [case[0], case[1], got, case[2]])


func _variant(level: int) -> Dictionary:
	return {
		"level": level,
		"vertices": [Vector3(0, 0, 0), Vector3(1, 0, 0), Vector3(0, 1, 0)],
		"indices": PackedInt32Array([0, 1, 2]),
		"normals": null,
	}


func _check_flow() -> void:
	var node := MeshInstance3D.new()
	var base := BoxMesh.new()
	base.size = Vector3(2, 2, 2)   # radius ~1.73 -> ~1217 px / distance at fov 75
	node.mesh = base
	root.add_child(node)
	var camera := Camera3D.new()
	camera.fov = 75.0
	root.add_child(camera)
	# Children added during _initialize enter the tree on the next frame, and
	# global transforms are only defined inside the tree.
	await process_frame

	var registry := FakeRegistry.new()
	registry.node = node
	var lod := LodManager.new()
	lod.request_variant.connect(func(id: int, level: int) -> void: _requests.append([id, level]))

	lod.note_base(NODE_ID, node)
	camera.position = Vector3(0, 0, 100)   # ~12 px: LOD2 territory

	lod.update(0.5, camera, VIEWPORT_H, registry)
	_expect(_requests.is_empty(), "requested inside the rebuild delay: %s" % [_requests])

	lod.update(0.6, camera, VIEWPORT_H, registry)
	_expect(_requests == [[NODE_ID, 2]], "far camera should request only LOD2, got %s" % [_requests])
	_expect(lod.current_level(NODE_ID) == 0, "LOD2 not here yet; full mesh must stay")

	lod.on_variant(NODE_ID, node, _variant(2))
	_expect(lod.current_level(NODE_ID) == 2, "LOD2 arrived but is not shown")
	_expect(node.mesh != base, "node still draws the full mesh at LOD2")
	_expect(int(lod.level_counts()[2]) == 1, "level_counts misses the LOD2 node")

	camera.position = Vector3(0, 0, 3)     # ~400 px
	lod.update(0.2, camera, VIEWPORT_H, registry)
	_expect(lod.current_level(NODE_ID) == 0, "close camera should return to LOD0")
	_expect(node.mesh == base, "full mesh not restored at LOD0")

	# Forced LOD1, which the server cannot build: falls back and caps LOD2.
	_requests.clear()
	lod.set_force_level(1)
	lod.update(0.05, camera, VIEWPORT_H, registry)
	_expect(_requests == [[NODE_ID, 1]], "forced LOD1 should be requested, got %s" % [_requests])
	lod.on_variant(NODE_ID, node, {"level": 1, "vertices": []})
	_expect(lod.current_level(NODE_ID) == 0, "unavailable LOD1 must fall back to LOD0")
	_requests.clear()
	lod.set_force_level(2)
	lod.update(0.05, camera, VIEWPORT_H, registry)
	_expect(_requests.is_empty(), "LOD2 requested although LOD1 is unavailable: %s" % [_requests])
	_expect(lod.current_level(NODE_ID) == 0, "capped node left LOD0")

	# A new full mesh clears the cache; LOD off restores the full mesh.
	var base2 := BoxMesh.new()
	base2.size = Vector3(2, 2, 2)
	node.mesh = base2
	lod.note_base(NODE_ID, node)
	lod.set_force_level(-1)
	camera.position = Vector3(0, 0, 100)
	lod.update(1.1, camera, VIEWPORT_H, registry)
	lod.on_variant(NODE_ID, node, _variant(2))
	_expect(lod.current_level(NODE_ID) == 2, "LOD2 after a mesh edit not shown")
	lod.set_enabled(false)
	_expect(node.mesh == base2 and lod.current_level(NODE_ID) == 0, "LOD off did not restore the full mesh")

	node.queue_free()
	camera.queue_free()
