@tool
extends RefCounted
class_name KancaRegistry
## Stable ``node_id`` -> ``Node3D`` map.
##
## Nodes are created once and updated in place so game code that holds a
## reference keeps it across syncs.  Parents are created before children by the
## server; the waiting list only covers out-of-order edge cases.

signal node_created(node_id: int, node: Node3D)

var root: Node3D

var _nodes: Dictionary = {}      # node_id -> Node3D
var _types: Dictionary = {}      # node_id -> NodeType
var _names: Dictionary = {}      # node_id -> String
var _waiting: Dictionary = {}    # parent_id -> Array[node_id]
var _active_camera_id: int = 0


func setup(container: Node3D) -> void:
	root = container


func clear() -> void:
	for node in _nodes.values():
		if is_instance_valid(node):
			node.queue_free()
	_nodes.clear()
	_types.clear()
	_names.clear()
	_waiting.clear()
	_active_camera_id = 0


func size() -> int:
	return _nodes.size()


func ids() -> Array:
	return _nodes.keys()


func mesh_ids() -> Array:
	var out: Array = []
	for node_id in _nodes:
		if _nodes[node_id] is MeshInstance3D:
			out.append(node_id)
	return out


func get_node3d(node_id: int) -> Node3D:
	var node = _nodes.get(node_id)
	return node if is_instance_valid(node) else null


func get_type(node_id: int) -> int:
	return int(_types.get(node_id, 0))


func active_camera_id() -> int:
	return _active_camera_id


func set_active_camera(node_id: int) -> void:
	_active_camera_id = node_id


# ---------------------------------------------------------------------------
# Create / update
# ---------------------------------------------------------------------------


func upsert(fields: Dictionary) -> Node3D:
	var node_id := int(fields.get("node_id", 0))
	var parent_id := int(fields.get("parent_id", 0))
	var node_type := int(fields.get("node_type", KancaProtocol.NodeType.EMPTY))
	var node_name := _sanitize(str(fields.get("name", "Node")))
	if node_id == 0:
		return null

	var existing := get_node3d(node_id)
	if existing != null:
		if get_type(node_id) != node_type:
			return _rebuild(node_id, node_type, node_name, parent_id)
		if String(existing.name) != node_name:
			existing.name = node_name
		_names[node_id] = node_name
		_attach(existing, parent_id)
		return existing

	var node := make_node(node_type)
	node.name = node_name
	node.set_meta("kanca_id", node_id)
	_nodes[node_id] = node
	_types[node_id] = node_type
	_names[node_id] = node_name
	_attach(node, parent_id)
	_adopt_waiting(node_id, node)
	node_created.emit(node_id, node)
	return node


func make_node(node_type: int) -> Node3D:
	match node_type:
		KancaProtocol.NodeType.MESH:
			return MeshInstance3D.new()
		KancaProtocol.NodeType.CAMERA:
			return Camera3D.new()
		KancaProtocol.NodeType.LIGHT:
			# LIGHT messages replace this with the concrete light class.
			return OmniLight3D.new()
		_:
			return Node3D.new()


func _rebuild(node_id: int, node_type: int, node_name: String, parent_id: int) -> Node3D:
	var old := get_node3d(node_id)
	var transform := Transform3D.IDENTITY
	if old != null:
		transform = old.transform
		old.queue_free()
	var node := make_node(node_type)
	node.name = node_name
	node.transform = transform
	node.set_meta("kanca_id", node_id)
	_nodes[node_id] = node
	_types[node_id] = node_type
	_names[node_id] = node_name
	_attach(node, parent_id)
	node_created.emit(node_id, node)
	return node


## Replaces a light when Blender changes its type (point <-> sun <-> spot).
func replace_light(node_id: int, light_type: int) -> Node3D:
	var old := get_node3d(node_id)
	if old == null:
		return null
	if KancaApplier.light_matches(old, light_type):
		return old

	var node := KancaApplier.make_light(light_type)
	node.name = _names.get(node_id, "Light")
	node.transform = old.transform
	node.set_meta("kanca_id", node_id)
	var parent := old.get_parent()
	if parent == null:
		parent = root
	parent.add_child(node)
	parent.remove_child(old)
	old.queue_free()
	_nodes[node_id] = node
	_types[node_id] = KancaProtocol.NodeType.LIGHT
	node_created.emit(node_id, node)
	return node


func _attach(node: Node3D, parent_id: int) -> void:
	var parent := get_node3d(parent_id) if parent_id != 0 else null
	if parent == null:
		if node.get_parent() != root:
			if node.get_parent() != null:
				node.get_parent().remove_child(node)
			root.add_child(node)
		if parent_id != 0:
			if not _waiting.has(parent_id):
				_waiting[parent_id] = []
			if not _waiting[parent_id].has(int(node.get_meta("kanca_id"))):
				_waiting[parent_id].append(int(node.get_meta("kanca_id")))
		return
	if node.get_parent() != parent:
		if node.get_parent() != null:
			node.get_parent().remove_child(node)
		parent.add_child(node)
	if _waiting.has(parent_id):
		_waiting[parent_id].erase(int(node.get_meta("kanca_id")))


func _adopt_waiting(parent_id: int, parent: Node3D) -> void:
	var waiting: Array = _waiting.get(parent_id, [])
	_waiting.erase(parent_id)
	for child_id in waiting:
		var child := get_node3d(int(child_id))
		if child != null and child.get_parent() != parent:
			if child.get_parent() != null:
				child.get_parent().remove_child(child)
			parent.add_child(child)


# ---------------------------------------------------------------------------
# Remove
# ---------------------------------------------------------------------------


func remove(node_id: int) -> void:
	var node := get_node3d(node_id)
	if node == null:
		_drop(node_id)
		return

	# Drop descendants from the map; they are freed together with the parent.
	for other_id in _nodes.keys():
		var other: Node3D = _nodes[other_id]
		if other == node:
			continue
		if is_instance_valid(other) and node.is_ancestor_of(other):
			_drop(int(other_id))

	_drop(node_id)
	node.queue_free()


func _drop(node_id: int) -> void:
	_nodes.erase(node_id)
	_types.erase(node_id)
	_names.erase(node_id)
	_waiting.erase(node_id)
	if _active_camera_id == node_id:
		_active_camera_id = 0


# ---------------------------------------------------------------------------


static func _sanitize(value: String) -> String:
	var out := value.strip_edges()
	for ch in [".", ":", "@", "/", "\"", "%"]:
		out = out.replace(ch, "_")
	return out if not out.is_empty() else "Node"
