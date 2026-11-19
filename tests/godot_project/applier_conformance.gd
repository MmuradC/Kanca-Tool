extends SceneTree
## Orientation conformance for the applier.
##
## The wire carries Blender node rotations conjugated into Godot's axes (that
## is what makes mesh vertices, which arrive converted, line up).  A camera or
## light is different: its local -Z is its view axis, and that axis is *not*
## converted with the geometry.  Applied raw, the conjugation turns an authored
## view direction into the node's local +Y — a camera aimed at the scene shows
## the sky.  ``KancaApplier.apply_transform`` corrects this with one quarter
## turn about local X; this test pins both conventions so that changing either
## side breaks it.
##
## The golden numbers come from Blender, for CAM_Wide in
## demo/blender/build_demo_scene.py: location (7.5, -7.5, 4.5) looking at
## (0, 0, 1).  Converted to Godot axes that is position (7.5, 4.5, 7.5) and the
## quaternion below, as (x, y, z, w).  The expected view vector points from the
## camera to the look-at target, (-0.671, -0.313, -0.671).
##
## Usage:
##   godot --headless --path tests/godot_project --script res://applier_conformance.gd

const Applier = preload("res://addons/kanca/runtime/applier.gd")

const CAM_POSITION := Vector3(7.5, 4.5, 7.5)
const CAM_QUATERNION := Vector4(0.541332, 0.310111, -0.224227, 0.748674)
const EXPECTED_VIEW := Vector3(-0.671, -0.313, -0.671)
## Raw conjugation applied to local -Z: correct for meshes, wrong for cameras.
const MESH_FORWARD := Vector3(-0.222, 0.95, -0.222)
const TOLERANCE := 0.01

var _failures: int = 0


func _init() -> void:
	var fields := {
		"position": PackedFloat32Array([CAM_POSITION.x, CAM_POSITION.y, CAM_POSITION.z]),
		"rotation": PackedFloat32Array([
			CAM_QUATERNION.x, CAM_QUATERNION.y, CAM_QUATERNION.z, CAM_QUATERNION.w
		]),
	}

	var camera := Camera3D.new()
	Applier.apply_transform(camera, fields)
	var view: Vector3 = -camera.transform.basis.z
	_check("camera view", view, EXPECTED_VIEW)
	if camera.position.distance_to(CAM_POSITION) > TOLERANCE:
		_fail("camera position", camera.position, CAM_POSITION)

	var mesh_node := Node3D.new()
	Applier.apply_transform(mesh_node, fields)
	var mesh_forward: Vector3 = -mesh_node.transform.basis.z
	_check("mesh forward (unchanged)", mesh_forward, MESH_FORWARD)

	camera.free()
	mesh_node.free()

	if _failures == 0:
		print("ok applier camera=%s mesh=%s" % [view, mesh_forward])
		quit(0)
	else:
		quit(1)


func _check(label: String, actual: Vector3, expected: Vector3) -> void:
	if actual.distance_to(expected) > TOLERANCE:
		_fail(label, actual, expected)


func _fail(label: String, actual: Variant, expected: Variant) -> void:
	_failures += 1
	printerr("FAIL %s: got %s, expected %s" % [label, actual, expected])
