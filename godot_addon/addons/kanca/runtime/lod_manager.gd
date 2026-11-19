extends RefCounted
class_name KancaLodManager
## Client-pulled mesh LOD.
##
## Screen-space radius:
##   r_px = r_world * viewport_h / (2 * tan(vfov/2) * distance)
## The prototype has one reduced level (LOD1).  The switch to LOD1 happens below
## 200 px * 0.85 and back to LOD0 above 200 px * 1.15 with a 150 ms dwell, which
## prevents flapping when the camera hovers around the boundary.

signal request_variant(node_id: int, level: int)

const THRESHOLD_PX := 200.0
const HYSTERESIS := 0.85
const MIN_DWELL := 0.15
const REQUEST_TIMEOUT := 3.0

var enabled: bool = true

var _entries: Dictionary = {}
var _now: float = 0.0


func reset() -> void:
	_entries.clear()
	_now = 0.0


## Turning the switch off must also undo what it already did: physics LOD is
## applied by swapping the mesh, so every switched node has to get its full
## resolution mesh back or it stays reduced for the rest of the session.
func set_enabled(value: bool) -> void:
	if enabled == value:
		return
	enabled = value
	if enabled:
		return
	for entry in _entries.values():
		var node: MeshInstance3D = entry.get("node")
		if node == null or not is_instance_valid(node):
			continue
		if entry.get("base") != null:
			node.mesh = entry["base"]
		entry["level"] = 0
		entry["pending"] = false


func _entry(node_id: int) -> Dictionary:
	if not _entries.has(node_id):
		_entries[node_id] = {
			"level": 0,
			"changed": 0.0,
			"base": null,
			"variant": null,
			"node": null,
			"pending": false,
			"pending_at": 0.0,
			"unavailable": false,
		}
	return _entries[node_id]


## Records the full-resolution mesh.  Called on MESH_REPLACE.
func note_base(node_id: int, node: MeshInstance3D) -> void:
	if node == null:
		return
	var entry := _entry(node_id)
	entry["node"] = node
	entry["base"] = node.mesh
	if int(entry["level"]) == 0:
		node.mesh = entry["base"]


## Called on LOD_VARIANT.  An empty variant means the server will not build a
## reduced level for this mesh (it is already low-poly); the node then stays at
## LOD0 and is never asked again.
func on_variant(node_id: int, node: MeshInstance3D, fields: Dictionary) -> void:
	var entry := _entry(node_id)
	entry["pending"] = false
	if node != null:
		entry["node"] = node
	var vertices: Array = fields.get("vertices", [])
	if vertices.is_empty():
		entry["unavailable"] = true
		entry["level"] = 0
		if node != null and entry["base"] != null:
			node.mesh = entry["base"]
		return
	entry["variant"] = KancaApplier.mesh_from_fields(fields)
	if int(entry["level"]) == 1 and node != null:
		node.mesh = entry["variant"]


func forget(node_id: int) -> void:
	_entries.erase(node_id)


func update(delta: float, camera: Camera3D, viewport_height: float, registry: KancaRegistry) -> void:
	if not enabled or camera == null or registry == null or viewport_height <= 1.0:
		return
	_now += delta
	var half_fov := deg_to_rad(camera.fov) * 0.5
	var tan_half := maxf(tan(half_fov), 0.0001)

	for node_id in registry.mesh_ids():
		var node := registry.get_node3d(node_id) as MeshInstance3D
		if node == null or node.mesh == null:
			continue
		var entry := _entry(node_id)
		entry["node"] = node
		if bool(entry.get("unavailable", false)):
			continue
		if entry["base"] == null:
			entry["base"] = node.mesh

		var aabb := node.mesh.get_aabb()
		var center := node.global_transform * aabb.get_center()
		var distance := maxf(camera.global_position.distance_to(center), 0.01)
		var radius := aabb.size.length() * 0.5
		var pixels := radius * viewport_height / (2.0 * tan_half * distance)

		if bool(entry["pending"]) and _now - float(entry["pending_at"]) > REQUEST_TIMEOUT:
			# Server could not build the variant; stay at full resolution.
			entry["pending"] = false
			entry["level"] = 0
			entry["changed"] = _now
			node.mesh = entry["base"]
			continue

		var level := int(entry["level"])
		var desired := level
		if level == 0 and pixels < THRESHOLD_PX * HYSTERESIS:
			desired = 1
		elif level == 1 and pixels > THRESHOLD_PX * (2.0 - HYSTERESIS):
			desired = 0
		if desired == level:
			continue
		if _now - float(entry["changed"]) < MIN_DWELL:
			continue

		entry["changed"] = _now
		entry["level"] = desired
		if desired == 0:
			node.mesh = entry["base"]
			continue
		if entry["variant"] != null:
			node.mesh = entry["variant"]
		elif not bool(entry["pending"]):
			entry["pending"] = true
			entry["pending_at"] = _now
			request_variant.emit(node_id, 1)


func level_counts() -> Dictionary:
	var counts := {0: 0, 1: 0}
	for entry in _entries.values():
		var level := int(entry.get("level", 0))
		# A level 1 entry whose variant has not arrived is a *pending
		# request*, not an applied reduction.  Counting it made the HUD and
		# the demo's own smoke assertion report LOD that never happened.
		if level == 1 and entry.get("variant") == null:
			level = 0
		counts[level] = int(counts.get(level, 0)) + 1
	return counts


func current_level(node_id: int) -> int:
	return int(_entries.get(node_id, {}).get("level", 0))
