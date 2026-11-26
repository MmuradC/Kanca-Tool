extends RefCounted
class_name KancaLodManager
## Client-pulled mesh LOD with three levels.
##
## Screen-space radius:
##   r_px = r_world * viewport_h / (2 * tan(vfov/2) * distance)
##
## Levels: LOD0 = the full mesh, LOD1 and LOD2 = server-built Decimate
## variants.  ``THRESHOLDS_PX[i]`` is the boundary between level i and i+1.
## Every boundary has the same hysteresis band: going coarser happens below
## ``t * 0.85``, going finer above ``t * 1.15``, and a node waits 150 ms between
## switches.  That keeps a camera hovering at a boundary from flapping.
##
## A node may jump straight from LOD0 to LOD2 when the camera cuts far away;
## only the level that is actually needed is requested from the server.
##
## ``force_level`` (-1 = automatic) pins every mesh to one level, for checking
## what each variant looks like.

signal request_variant(node_id: int, level: int)

const MAX_LEVEL := 2
## LOD0|LOD1 boundary, LOD1|LOD2 boundary (pixels of on-screen radius).
const THRESHOLDS_PX := [200.0, 80.0]
const HYSTERESIS := 0.85
const MIN_DWELL := 0.15
const REQUEST_TIMEOUT := 3.0
## After the full mesh changes (an edit in Blender) its variants are stale.
## Wait this long before asking for new ones so an object being edited does
## not trigger a Decimate on the server for every intermediate state.
const REBUILD_DELAY := 1.0

var enabled: bool = true
## -1: automatic (distance based).  0..MAX_LEVEL: pin every mesh to that level.
var force_level: int = -1

var _entries: Dictionary = {}
var _now: float = 0.0


func reset() -> void:
	_entries.clear()
	_now = 0.0


## Turning the switch off must also undo what it already did: LOD is applied by
## swapping the mesh, so every switched node has to get its full resolution
## mesh back or it stays reduced for the rest of the session.
func set_enabled(value: bool) -> void:
	if enabled == value:
		return
	enabled = value
	if enabled:
		return
	for entry in _entries.values():
		entry["level"] = 0
		entry["pending"].clear()
		_show(entry, 0)


## -1 returns to automatic selection; the next update() re-evaluates distance.
func set_force_level(level: int) -> void:
	force_level = clampi(level, -1, MAX_LEVEL)
	for entry in _entries.values():
		entry["changed"] = -INF


func _entry(node_id: int) -> Dictionary:
	if not _entries.has(node_id):
		_entries[node_id] = {
			"level": 0,          # level the policy wants
			"shown": 0,          # level whose mesh is on screen right now
			"changed": -INF,
			"hold_until": 0.0,
			"base": null,
			"variants": {},      # level -> Mesh
			"pending": {},       # level -> request time
			"unavailable": {},   # level -> true (server said "cannot build")
			"node": null,
		}
	return _entries[node_id]


## Puts the mesh for ``level`` on the node, or the closest finer one that is
## already here (LOD1 while LOD2 is still in flight, LOD0 before anything).
func _show(entry: Dictionary, level: int) -> void:
	var node: MeshInstance3D = entry.get("node")
	if node == null or not is_instance_valid(node):
		return
	var variants: Dictionary = entry["variants"]
	var target := level
	while target > 0 and not variants.has(target):
		target -= 1
	var mesh: Mesh = entry["base"] if target == 0 else variants[target]
	if mesh != null and node.mesh != mesh:
		node.mesh = mesh
	entry["shown"] = target


## Highest level this node can reach: a level the server could not build caps
## everything above it (it is built from the same geometry).
func _max_level(entry: Dictionary) -> int:
	var unavailable: Dictionary = entry["unavailable"]
	for level in range(1, MAX_LEVEL + 1):
		if unavailable.has(level):
			return level - 1
	return MAX_LEVEL


## Records the full-resolution mesh.  Called on MESH_REPLACE: the geometry
## changed, so every cached variant (and every "unavailable" answer) is stale.
func note_base(node_id: int, node: MeshInstance3D) -> void:
	if node == null:
		return
	var entry := _entry(node_id)
	entry["node"] = node
	entry["base"] = node.mesh
	entry["variants"].clear()
	entry["pending"].clear()
	entry["unavailable"].clear()
	entry["level"] = 0
	entry["shown"] = 0
	entry["hold_until"] = _now + REBUILD_DELAY


## Called on LOD_VARIANT.  An empty variant means the server will not build
## that level for this mesh (it is already low-poly); the node then stays at
## the level below and never asks for it again.
func on_variant(node_id: int, node: MeshInstance3D, fields: Dictionary) -> void:
	var entry := _entry(node_id)
	var level := clampi(int(fields.get("level", 1)), 1, MAX_LEVEL)
	entry["pending"].erase(level)
	if node != null:
		entry["node"] = node
	var vertices: Array = fields.get("vertices", [])
	if vertices.is_empty():
		entry["unavailable"][level] = true
		if int(entry["level"]) >= level:
			entry["level"] = level - 1
		_show(entry, int(entry["level"]))
		return
	entry["variants"][level] = KancaApplier.mesh_from_fields(fields)
	if enabled:
		_show(entry, int(entry["level"]))


func forget(node_id: int) -> void:
	_entries.erase(node_id)


## Level the distance asks for, starting from ``level`` so the hysteresis band
## of the boundary being crossed applies.
static func level_for_pixels(pixels: float, level: int) -> int:
	var desired := level
	while desired < MAX_LEVEL and pixels < float(THRESHOLDS_PX[desired]) * HYSTERESIS:
		desired += 1
	while desired > 0 and pixels > float(THRESHOLDS_PX[desired - 1]) * (2.0 - HYSTERESIS):
		desired -= 1
	return desired


func update(delta: float, camera: Camera3D, viewport_height: float, registry: KancaRegistry) -> void:
	if not enabled or registry == null:
		return
	if force_level < 0 and (camera == null or viewport_height <= 1.0):
		return
	_now += delta
	var tan_half := 1.0
	if camera != null:
		tan_half = maxf(tan(deg_to_rad(camera.fov) * 0.5), 0.0001)

	for node_id in registry.mesh_ids():
		var node := registry.get_node3d(node_id) as MeshInstance3D
		if node == null or node.mesh == null:
			continue
		var entry := _entry(node_id)
		entry["node"] = node
		if entry["base"] == null:
			entry["base"] = node.mesh

		# Requests the server never answered: drop them and show what we have.
		var pending: Dictionary = entry["pending"]
		for level in pending.keys():
			if _now - float(pending[level]) > REQUEST_TIMEOUT:
				pending.erase(level)
				if int(entry["level"]) >= int(level):
					entry["level"] = int(level) - 1
					entry["changed"] = _now
					_show(entry, int(entry["level"]))

		var level := int(entry["level"])
		var desired: int
		if force_level >= 0:
			desired = force_level
		else:
			var aabb: AABB = (entry["base"] as Mesh).get_aabb()
			var center := node.global_transform * aabb.get_center()
			var distance := maxf(camera.global_position.distance_to(center), 0.01)
			var scale := node.global_transform.basis.get_scale()
			var radius := aabb.size.length() * 0.5 * maxf(scale.x, maxf(scale.y, scale.z))
			var pixels := radius * viewport_height / (2.0 * tan_half * distance)
			desired = level_for_pixels(pixels, level)
		desired = mini(desired, _max_level(entry))

		if desired == level:
			continue
		if force_level < 0 and _now - float(entry["changed"]) < MIN_DWELL:
			continue
		if desired > 0 and _now < float(entry["hold_until"]):
			continue

		entry["changed"] = _now
		entry["level"] = desired
		if desired > 0 and not entry["variants"].has(desired) and not pending.has(desired):
			pending[desired] = _now
			request_variant.emit(node_id, desired)
		_show(entry, desired)


## Count of meshes per level *as shown*.  A node that wants LOD2 while its
## variant is still in flight is drawn with a finer mesh and counted there:
## counting the request made the HUD and the smoke test report LOD that never
## happened.
func level_counts() -> Dictionary:
	var counts := {}
	for level in range(MAX_LEVEL + 1):
		counts[level] = 0
	for entry in _entries.values():
		var shown := int(entry.get("shown", 0))
		counts[shown] = int(counts.get(shown, 0)) + 1
	return counts


func current_level(node_id: int) -> int:
	return int(_entries.get(node_id, {}).get("shown", 0))
