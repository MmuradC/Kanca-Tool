@tool
extends RefCounted
class_name KancaApplier
## Turns decoded wire messages into Godot scene state.
##
## All coordinates arriving from Blender are already in Godot's Y-up space
## (see ``blender_addon/kanca/blender_api.py``), so no conversion happens here.
## Lighting is approximated: Blender's photometric watts are not the same unit
## as Godot's light energy.  The scales below are calibrated for the demo scene
## and are documented as a limitation; a proper light bridge is future work.


const LIGHT_ENERGY_SUN := 1.0 / 3.0
const LIGHT_ENERGY_POINT := 1.0 / 500.0
const LIGHT_ENERGY_AREA := 1.0 / 500.0
const AREA_LIGHT_RANGE := 12.0

static var _neutral: StandardMaterial3D


# ---------------------------------------------------------------------------
# Transform
# ---------------------------------------------------------------------------


## Blender cameras and lights look along their local -Z, like Godot's.  Their
## rotation, though, arrives as the conjugated transform used for geometry:
## vertices are converted into Godot's axes, so a node's local frame is
## converted too.  That frame is right for meshes but rotates a view node's
## local -Z onto Blender's local +Y, i.e. 90 degrees into the sky.  One quarter
## turn about local X restores the authored direction (see docs/protocol.md
## §4.2 "Orientation").  Verified against Blender: a camera aimed at the origin
## arrives pointing straight up without this.
const VIEW_NODE_FIX := Quaternion(-0.70710678, 0.0, 0.0, 0.70710678)


static func apply_transform(node: Node3D, fields: Dictionary) -> void:
	if fields.has("position"):
		var p: PackedFloat32Array = fields["position"]
		node.position = Vector3(p[0], p[1], p[2])
	if fields.has("rotation"):
		var q: PackedFloat32Array = fields["rotation"]
		var rotation := Quaternion(q[0], q[1], q[2], q[3])
		if node is Camera3D or node is Light3D:
			rotation = rotation * VIEW_NODE_FIX
		node.quaternion = rotation
	if fields.has("scale"):
		var s: PackedFloat32Array = fields["scale"]
		node.scale = Vector3(s[0], s[1], s[2])


# ---------------------------------------------------------------------------
# Mesh
# ---------------------------------------------------------------------------


static func mesh_from_fields(fields: Dictionary) -> ArrayMesh:
	var vertices = fields.get("vertices", [])
	var indices: PackedInt32Array = fields.get("indices", PackedInt32Array())
	var normals = fields.get("normals", null)

	if normals == null:
		return _mesh_with_generated_normals(vertices, indices)

	var verts := PackedVector3Array()
	verts.resize(vertices.size())
	for i in vertices.size():
		var v: Vector3 = vertices[i]
		verts[i] = v

	var norms := PackedVector3Array()
	norms.resize(normals.size())
	for i in normals.size():
		var n: Vector3 = normals[i]
		norms[i] = n

	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func _mesh_with_generated_normals(vertices: Array, indices: PackedInt32Array) -> ArrayMesh:
	# SurfaceTool needs an unwelded stream to generate normals.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	if indices.is_empty():
		for v in vertices:
			st.add_vertex(v)
	else:
		for index in indices:
			st.add_vertex(vertices[index])
	st.generate_normals()
	return st.commit()


static func apply_mesh(node: MeshInstance3D, fields: Dictionary) -> ArrayMesh:
	var mesh := mesh_from_fields(fields)
	node.mesh = mesh
	if node.material_override == null:
		node.material_override = neutral_material()
	return mesh


# ---------------------------------------------------------------------------
# Material
# ---------------------------------------------------------------------------


## Bridges the Principled BSDF surface: base colour, metallic, roughness and
## emission.  One material per node, so a multi-slot Blender mesh keeps its
## first slot.  Textures, alpha modes and node graphs beyond Principled are
## future work (docs/protocol.md §4.8).
static func apply_material(node: MeshInstance3D, fields: Dictionary) -> StandardMaterial3D:
	var material := node.material_override as StandardMaterial3D
	if material == null or material == _neutral:
		# Never mutate the shared neutral material: the first MATERIAL message
		# would then recolour every mesh that never received one.
		material = StandardMaterial3D.new()
	var color: PackedFloat32Array = fields.get("base_color", PackedFloat32Array([1.0, 1.0, 1.0, 1.0]))
	# Blender sends linear colours, Godot's colour properties are sRGB (the glTF
	# importer converts the same way, so live and bake match).
	material.albedo_color = Color(color[0], color[1], color[2], color[3]).linear_to_srgb()
	material.metallic = clampf(float(fields.get("metallic", 0.0)), 0.0, 1.0)
	material.roughness = clampf(float(fields.get("roughness", 0.5)), 0.0, 1.0)

	var emission: PackedFloat32Array = fields.get("emission_color", PackedFloat32Array([0.0, 0.0, 0.0]))
	var strength := maxf(float(fields.get("emission_strength", 0.0)), 0.0)
	material.emission_enabled = strength > 0.0 and (emission[0] + emission[1] + emission[2]) > 0.0
	material.emission = Color(emission[0], emission[1], emission[2]).linear_to_srgb()
	material.emission_energy_multiplier = strength

	material.transparency = (
		BaseMaterial3D.TRANSPARENCY_ALPHA if color[3] < 0.999
		else BaseMaterial3D.TRANSPARENCY_DISABLED
	)
	material.cull_mode = BaseMaterial3D.CULL_BACK
	node.material_override = material
	return material


# ---------------------------------------------------------------------------
# Light
# ---------------------------------------------------------------------------


static func make_light(light_type: int) -> Node3D:
	match light_type:
		KancaProtocol.LightType.SUN:
			return DirectionalLight3D.new()
		KancaProtocol.LightType.SPOT:
			return SpotLight3D.new()
		_:
			# POINT and AREA; Godot has no area light, an omni stand-in is used.
			return OmniLight3D.new()


static func light_matches(node: Node3D, light_type: int) -> bool:
	match light_type:
		KancaProtocol.LightType.SUN:
			return node is DirectionalLight3D
		KancaProtocol.LightType.SPOT:
			return node is SpotLight3D
		_:
			return node is OmniLight3D


static func apply_light(node: Node3D, fields: Dictionary) -> void:
	var light := node as Light3D
	if light == null:
		return
	var light_type := int(fields.get("light_type", KancaProtocol.LightType.POINT))
	var energy := float(fields.get("energy", 1.0))
	var color: PackedFloat32Array = fields["color"]
	light.light_color = Color(color[0], color[1], color[2]).linear_to_srgb()
	light.shadow_enabled = true

	match light_type:
		KancaProtocol.LightType.SUN:
			light.light_energy = clampf(energy * LIGHT_ENERGY_SUN, 0.02, 8.0)
		KancaProtocol.LightType.SPOT:
			light.light_energy = clampf(energy * LIGHT_ENERGY_POINT, 0.02, 8.0)
			var spot := node as SpotLight3D
			var cone := float(fields.get("spot_size", 0.785398))
			spot.spot_angle = clampf(rad_to_deg(cone * 0.5), 1.0, 90.0)
			spot.spot_range = maxf(1.0, float(fields.get("shadow_soft_size", 0.1)) * 40.0)
		KancaProtocol.LightType.AREA:
			light.light_energy = clampf(energy * LIGHT_ENERGY_AREA, 0.02, 8.0)
			var omni := node as OmniLight3D
			omni.omni_range = AREA_LIGHT_RANGE
		_:
			light.light_energy = clampf(energy * LIGHT_ENERGY_POINT, 0.02, 8.0)
			var omni := node as OmniLight3D
			omni.omni_range = maxf(1.0, float(fields.get("shadow_soft_size", 0.1)) * 20.0)


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------


static func apply_camera(node: Node3D, fields: Dictionary, aspect: float) -> void:
	var camera := node as Camera3D
	if camera == null:
		return
	var lens := maxf(float(fields.get("lens", 50.0)), 0.001)
	var sensor := maxf(float(fields.get("sensor_width", 36.0)), 0.001)
	var aspect_ratio := aspect if aspect > 0.0 else 16.0 / 9.0

	# Blender AUTO sensor fit uses the larger dimension; for landscape renders
	# that is the sensor width, which gives a horizontal FOV.
	var hfov := 2.0 * atan(sensor * 0.5 / lens)
	var vfov := 2.0 * atan(tan(hfov * 0.5) / aspect_ratio)
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = rad_to_deg(vfov)
	camera.near = maxf(float(fields.get("clip_start", 0.1)), 0.01)
	camera.far = maxf(float(fields.get("clip_end", 1000.0)), camera.near + 0.1)
	camera.set_meta("kanca_lens", lens)
	camera.set_meta("kanca_sensor_width", sensor)
	camera.set_meta("kanca_shift", Vector2(float(fields.get("shift_x", 0.0)), float(fields.get("shift_y", 0.0))))


# ---------------------------------------------------------------------------
# Animation clips
# ---------------------------------------------------------------------------


static func apply_clip(node: Node3D, fields: Dictionary) -> void:
	var clip_name := str(fields.get("clip_name", "KancaClip"))
	var fps := maxf(float(fields.get("fps", 24.0)), 1.0)
	var samples: Array = fields.get("samples", [])
	var player := node.get_node_or_null("KancaAnimationPlayer") as AnimationPlayer

	# An empty CLIP is the server saying "this action is gone": drop the player
	# so live TRANSFORM messages become authoritative again.
	if clip_name.is_empty() or samples.is_empty():
		node.remove_meta("kanca_clip_offset")
		node.remove_meta("kanca_clip_name")
		if player != null:
			player.stop()
			node.remove_child(player)
			player.queue_free()
		return

	if player == null:
		player = AnimationPlayer.new()
		player.name = "KancaAnimationPlayer"
		node.add_child(player)
	player.root_node = NodePath("..")

	# Clip-local time 0 maps to scene frame ``frame_start``.
	node.set_meta("kanca_clip_offset", float(fields.get("frame_start", 0)) / fps)
	node.set_meta("kanca_clip_name", clip_name)

	# AnimationPlayer.add_animation was removed in Godot 4.7; clips live in the
	# default (unnamed) animation library.
	if not player.has_animation_library(""):
		player.add_animation_library("", AnimationLibrary.new())
	var library := player.get_animation_library("")
	if library == null:
		return

	var anim := Animation.new()
	anim.length = maxf(0.001, float(samples.size() - 1) / fps)
	# Animated cameras and lights need the same quarter turn as their live
	# transforms; their rotation samples arrive in the mesh convention.
	var view_fix := node is Camera3D or node is Light3D
	var position_track := anim.add_track(Animation.TYPE_POSITION_3D)
	var rotation_track := anim.add_track(Animation.TYPE_ROTATION_3D)
	var scale_track := anim.add_track(Animation.TYPE_SCALE_3D)
	for track in [position_track, rotation_track, scale_track]:
		anim.track_set_path(track, NodePath("."))

	for i in samples.size():
		var sample: PackedFloat32Array = samples[i]
		var time := float(i) / fps
		var rotation := Quaternion(sample[3], sample[4], sample[5], sample[6])
		if view_fix:
			rotation = rotation * VIEW_NODE_FIX
		anim.position_track_insert_key(
			position_track, time, Vector3(sample[0], sample[1], sample[2])
		)
		anim.rotation_track_insert_key(rotation_track, time, rotation)
		anim.scale_track_insert_key(
			scale_track, time, Vector3(sample[7], sample[8], sample[9])
		)

	# Only one clip is live per node; drop stale animations so retargeting a
	# node does not leak Animation resources.
	for existing in library.get_animation_list():
		if existing != clip_name:
			library.remove_animation(existing)
	if library.has_animation(clip_name):
		library.remove_animation(clip_name)
	library.add_animation(clip_name, anim)
	player.play(clip_name)


## Align a clip with the director clock. Scene time is converted to clip-local
## time through ``frame_start``; a paused timeline pauses the player at the
## same pose instead of letting it coast.
static func seek_clip(node: Node3D, scene_time: float, playing: bool = true) -> void:
	var player := node.get_node_or_null("KancaAnimationPlayer") as AnimationPlayer
	if player == null:
		return
	if player.current_animation.is_empty():
		# A finished non-looping animation clears ``current_animation`` and
		# parks the pose on its last key.  Every later seek would then be a
		# no-op, so the node stayed frozen at the end of the clip while the
		# scene clock kept running (unmissable as soon as the timeline wraps).
		# Re-arm the animation we built; the seek below then puts it back in
		# sync with the scene clock.
		var finished := str(node.get_meta("kanca_clip_name", ""))
		if finished.is_empty() or not player.has_animation(finished):
			return
		player.play(finished)
	var offset := float(node.get_meta("kanca_clip_offset", 0.0))
	var local := clampf(scene_time - offset, 0.0, player.current_animation_length)
	if not playing:
		if player.is_playing():
			player.pause()
		player.seek(local, true)
		return
	if not player.is_playing():
		player.play()
	if absf(player.current_animation_position - local) > 0.04:
		player.seek(local, true)


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------


static func neutral_material() -> StandardMaterial3D:
	if _neutral == null:
		_neutral = StandardMaterial3D.new()
		_neutral.albedo_color = Color(0.78, 0.79, 0.82)
		_neutral.roughness = 0.75
		_neutral.metallic = 0.0
		_neutral.cull_mode = BaseMaterial3D.CULL_BACK
	return _neutral
