@tool
extends RefCounted
class_name KancaProtocol
## Kanca wire protocol — GDScript codec (Godot side).
##
## Mirrors ``blender_addon/kanca/protocol.py`` byte-for-byte.  Golden vectors in
## ``protocol/golden/vectors.json`` are decoded and re-encoded by
## ``tests/godot/protocol_conformance.gd``.
##
## Frame: u32 length | u16 opcode | u32 seq | payload (little-endian).
## ``length`` counts opcode + seq + payload (6 + payload size).

const VERSION_MAJOR := 0
const VERSION_MINOR := 1
const VERSION_PATCH := 0
const MAX_PAYLOAD := 16 * 1024 * 1024
const MAGIC := "KNC1"

enum Op {
	HELLO = 1,
	HELLO_ACK = 2,
	WELCOME = 3,
	SCENE_RESET = 4,
	NODE_UPSERT = 10,
	NODE_REMOVE = 11,
	TRANSFORM = 12,
	MESH_REPLACE = 13,
	LIGHT = 14,
	CAMERA = 15,
	SHOTS = 16,
	CLIP = 17,
	TIME_SYNC = 18,
	PLAYSTATE = 19,
	LOD_REQUEST = 20,
	LOD_VARIANT = 21,
	MATERIAL = 22,
	ACK = 30,
	ERROR = 31,
	PING = 32,
	PONG = 33,
	BYE = 99,
}

enum NodeType {
	EMPTY = 1,
	MESH = 2,
	CAMERA = 3,
	LIGHT = 4,
	ARMATURE = 5,
}

enum LightType {
	POINT = 1,
	SUN = 2,
	SPOT = 3,
	AREA = 4,
}

enum ErrorCode {
	PROTO_MAJOR = 1,
	BAD_FRAME = 2,
	UNKNOWN_NODE = 3,
	INTERNAL = 4,
}

enum AckKind {
	NODE = 0,
	TRANSFORM = 1,
	MESH = 2,
	LIGHT = 3,
	CAMERA = 4,
	MATERIAL = 5,
}


# ---------------------------------------------------------------------------
# Primitive writer / reader
# ---------------------------------------------------------------------------


class Writer:
	var data := PackedByteArray()

	func raw(bytes: PackedByteArray) -> Writer:
		data.append_array(bytes)
		return self

	func u8(value: int) -> Writer:
		var at := data.size()
		data.resize(at + 1)
		data.encode_u8(at, value & 0xFF)
		return self

	func u16(value: int) -> Writer:
		var at := data.size()
		data.resize(at + 2)
		data.encode_u16(at, value & 0xFFFF)
		return self

	func u32(value: int) -> Writer:
		var at := data.size()
		data.resize(at + 4)
		data.encode_u32(at, value & 0xFFFFFFFF)
		return self

	func i32(value: int) -> Writer:
		var at := data.size()
		data.resize(at + 4)
		data.encode_s32(at, value)
		return self

	func u64(value: int) -> Writer:
		var at := data.size()
		data.resize(at + 8)
		data.encode_u64(at, value)
		return self

	func f32(value: float) -> Writer:
		var at := data.size()
		data.resize(at + 4)
		data.encode_float(at, value)
		return self

	func f64(value: float) -> Writer:
		var at := data.size()
		data.resize(at + 8)
		data.encode_double(at, value)
		return self

	func f32_array(values) -> Writer:
		var at := data.size()
		data.resize(at + values.size() * 4)
		var i := 0
		for value in values:
			data.encode_float(at + i * 4, float(value))
			i += 1
		return self

	func u32_array(values) -> Writer:
		var at := data.size()
		data.resize(at + values.size() * 4)
		var i := 0
		for value in values:
			data.encode_u32(at + i * 4, int(value) & 0xFFFFFFFF)
			i += 1
		return self

	func str8(text: String) -> Writer:
		var bytes := text.to_utf8_buffer()
		u8(bytes.size())
		return raw(bytes)

	func str16(text: String) -> Writer:
		var bytes := text.to_utf8_buffer()
		u16(bytes.size())
		return raw(bytes)


class Reader:
	var data: PackedByteArray
	var pos: int = 0
	var error: bool = false

	func _init(bytes: PackedByteArray) -> void:
		data = bytes

	func _need(count: int) -> void:
		if pos + count > data.size():
			error = true

	func raw(count: int) -> PackedByteArray:
		_need(count)
		if error:
			return PackedByteArray()
		var out := data.slice(pos, pos + count)
		pos += count
		return out

	func u8() -> int:
		_need(1)
		if error:
			return 0
		var value := data.decode_u8(pos)
		pos += 1
		return value

	func u16() -> int:
		_need(2)
		if error:
			return 0
		var value := data.decode_u16(pos)
		pos += 2
		return value

	func u32() -> int:
		_need(4)
		if error:
			return 0
		var value := data.decode_u32(pos)
		pos += 4
		return value

	func i32() -> int:
		_need(4)
		if error:
			return 0
		var value := data.decode_s32(pos)
		pos += 4
		return value

	func u64() -> int:
		_need(8)
		if error:
			return 0
		var value := data.decode_u64(pos)
		pos += 8
		return value

	func f32() -> float:
		_need(4)
		if error:
			return 0.0
		var value := data.decode_float(pos)
		pos += 4
		return value

	func f64() -> float:
		_need(8)
		if error:
			return 0.0
		var value := data.decode_double(pos)
		pos += 8
		return value

	# Bulk reinterpretation: a per-element loop costs ~90 ms on an 80k mesh.
	func f32_array(count: int) -> PackedFloat32Array:
		return raw(count * 4).to_float32_array()

	func u32_array(count: int) -> PackedInt32Array:
		return raw(count * 4).to_int32_array()

	func vec3_array(count: int) -> PackedVector3Array:
		var bytes := raw(count * 12)
		if error:
			return PackedVector3Array()
		# The engine's own serialized form of a PackedVector3Array is a type tag,
		# a count and the same little-endian float triples as the wire.
		var head := PackedByteArray()
		head.resize(8)
		head.encode_u32(0, TYPE_PACKED_VECTOR3_ARRAY)
		head.encode_u32(4, count)
		head.append_array(bytes)
		return bytes_to_var(head)

	func str8() -> String:
		var count := u8()
		return raw(count).get_string_from_utf8()

	func str16() -> String:
		var count := u16()
		return raw(count).get_string_from_utf8()

	func end() -> void:
		if pos != data.size():
			error = true


# ---------------------------------------------------------------------------
# Frame layer
# ---------------------------------------------------------------------------


class FrameDecoder:
	var _buf := PackedByteArray()
	var error: bool = false

	func feed(bytes: PackedByteArray) -> Array:
		_buf.append_array(bytes)
		var frames: Array = []
		while _buf.size() >= 4:
			var length := _buf.decode_u32(0)
			if length < 6 or length > MAX_PAYLOAD + 6:
				error = true
				_buf.clear()
				return frames
			if _buf.size() < 4 + length:
				break
			var opcode := _buf.decode_u16(4)
			var seq := _buf.decode_u32(6)
			var payload := _buf.slice(10, 4 + length)
			_buf = _buf.slice(4 + length)
			frames.append({"opcode": opcode, "seq": seq, "payload": payload})
		return frames


static func encode_frame(opcode: int, seq: int, payload: PackedByteArray) -> PackedByteArray:
	var w := Writer.new()
	w.u32(6 + payload.size())
	w.u16(opcode)
	w.u32(seq)
	w.raw(payload)
	return w.data


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


static func _flatten_vec3(values) -> Array:
	var out: Array = []
	if values == null:
		return out
	for v in values:
		if v is Vector3:
			out.append(v.x)
			out.append(v.y)
			out.append(v.z)
		else:
			out.append(float(v[0]))
			out.append(float(v[1]))
			out.append(float(v[2]))
	return out


static func _flatten_samples(samples) -> Array:
	var out: Array = []
	if samples == null:
		return out
	for sample in samples:
		for value in sample:
			out.append(float(value))
	return out


static func _has_normals(value) -> bool:
	if value == null:
		return false
	if value is Array:
		return not value.is_empty()
	if value is PackedVector3Array:
		return not value.is_empty()
	return true


static func _sample_list(flat: PackedFloat32Array) -> Array:
	var out: Array = []
	var i := 0
	while i + 9 < flat.size():
		out.append(flat.slice(i, i + 10))
		i += 10
	return out


# ---------------------------------------------------------------------------
# Message encoders (Dictionary -> payload)
# ---------------------------------------------------------------------------


static func encode_hello(f: Dictionary) -> PackedByteArray:
	var version := (VERSION_MAJOR << 8) | VERSION_MINOR
	var w := Writer.new()
	w.raw(MAGIC.to_utf8_buffer())
	w.u16(version)
	w.u16(version)
	w.str8(str(f.get("client_uuid", "")))
	w.u32(int(f.get("last_generation", 0)))
	w.u16(int(f.get("caps", 0)))
	return w.data


static func encode_hello_ack(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u16(int(f.get("version", (VERSION_MAJOR << 8) | VERSION_MINOR)))
	w.u32(int(f.get("generation", 0)))
	w.f32(float(f.get("fps", 24.0)))
	w.str8(str(f.get("scene_name", "")))
	w.u32(int(f.get("object_count", 0)))
	return w.data


static func encode_welcome(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("generation", 0)))
	w.u16(int(f.get("shot_count", 0)))
	w.u16(int(f.get("clip_count", 0)))
	return w.data


static func encode_scene_reset(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("generation", 0)))
	return w.data


static func encode_node_upsert(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u32(int(f.get("parent_id", 0)))
	w.u8(int(f.get("node_type", NodeType.EMPTY)))
	w.str8(str(f.get("name", "")))
	w.u32(int(f.get("revision", 0)))
	return w.data


static func encode_node_remove(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	return w.data


static func encode_transform(f: Dictionary) -> PackedByteArray:
	var mask := 0
	var values: Array = []
	if f.has("position"):
		mask |= 1
		for value in f["position"]:
			values.append(float(value))
	if f.has("rotation"):
		mask |= 2
		for value in f["rotation"]:
			values.append(float(value))
	if f.has("scale"):
		mask |= 4
		for value in f["scale"]:
			values.append(float(value))
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u32(int(f.get("base_rev", 0)))
	w.u32(int(f.get("new_rev", 0)))
	w.u8(mask)
	if not values.is_empty():
		w.f32_array(values)
	return w.data


static func encode_mesh_replace(f: Dictionary) -> PackedByteArray:
	var vertices: Array = _flatten_vec3(f.get("vertices", []))
	var normals_value = f.get("normals", null)
	var with_normals := _has_normals(normals_value)
	var normals: Array = _flatten_vec3(normals_value) if with_normals else []
	var indices: Array = f.get("indices", [])
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u32(int(f.get("base_rev", 0)))
	w.u32(int(f.get("new_rev", 0)))
	w.u32(int(f.get("topology_hash", 0)))
	w.u8(1 if with_normals else 0)
	w.u32(vertices.size() / 3)
	w.u32(indices.size())
	w.f32_array(vertices)
	if with_normals:
		w.f32_array(normals)
	w.u32_array(indices)
	return w.data


static func encode_light(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u32(int(f.get("revision", 0)))
	w.u8(int(f.get("light_type", LightType.POINT)))
	w.f32(float(f.get("energy", 1.0)))
	w.f32_array(f.get("color", [1.0, 1.0, 1.0]))
	w.f32(float(f.get("spot_size", 0.785398)))
	w.f32(float(f.get("spot_blend", 0.0)))
	w.f32(float(f.get("shadow_soft_size", 0.0)))
	return w.data


static func encode_camera(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u32(int(f.get("revision", 0)))
	w.f32(float(f.get("lens", 50.0)))
	w.f32(float(f.get("sensor_width", 36.0)))
	w.f32(float(f.get("shift_x", 0.0)))
	w.f32(float(f.get("shift_y", 0.0)))
	w.f32(float(f.get("clip_start", 0.1)))
	w.f32(float(f.get("clip_end", 1000.0)))
	w.u8(1 if bool(f.get("active", false)) else 0)
	return w.data


static func encode_material(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u32(int(f.get("revision", 0)))
	w.f32_array(f.get("base_color", [1.0, 1.0, 1.0, 1.0]))
	w.f32(float(f.get("metallic", 0.0)))
	w.f32(float(f.get("roughness", 0.5)))
	w.f32_array(f.get("emission_color", [0.0, 0.0, 0.0]))
	w.f32(float(f.get("emission_strength", 0.0)))
	return w.data


static func encode_shots(f: Dictionary) -> PackedByteArray:
	var shots: Array = f.get("shots", [])
	var w := Writer.new()
	w.u16(shots.size())
	for shot in shots:
		w.u32(int(shot.get("frame", 0)))
		w.f64(float(shot.get("time_s", 0.0)))
		w.u32(int(shot.get("camera_id", 0)))
		w.str8(str(shot.get("name", "")))
	return w.data


static func encode_clip(f: Dictionary) -> PackedByteArray:
	var samples: Array = _flatten_samples(f.get("samples", []))
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.str8(str(f.get("clip_name", "")))
	w.u32(int(f.get("action_hash", 0)))
	w.f32(float(f.get("fps", 24.0)))
	w.i32(int(f.get("frame_start", 0)))
	w.i32(int(f.get("frame_end", 0)))
	w.u32(samples.size() / 10)
	w.f32_array(samples)
	return w.data


static func encode_time_sync(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.f64(float(f.get("time_s", 0.0)))
	w.i32(int(f.get("frame", 0)))
	w.f32(float(f.get("speed", 1.0)))
	w.u8(1 if bool(f.get("playing", false)) else 0)
	return w.data


static func encode_playstate(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u8(1 if bool(f.get("playing", false)) else 0)
	w.i32(int(f.get("frame_start", 0)))
	w.i32(int(f.get("frame_end", 0)))
	return w.data


static func encode_lod_request(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u8(int(f.get("level", 0)))
	return w.data


static func encode_lod_variant(f: Dictionary) -> PackedByteArray:
	var vertices: Array = _flatten_vec3(f.get("vertices", []))
	var normals_value = f.get("normals", null)
	var with_normals := _has_normals(normals_value)
	var normals: Array = _flatten_vec3(normals_value) if with_normals else []
	var indices: Array = f.get("indices", [])
	var w := Writer.new()
	w.u32(int(f.get("node_id", 0)))
	w.u8(int(f.get("level", 0)))
	w.u32(int(f.get("base_rev", 0)))
	w.u32(int(f.get("topology_hash", 0)))
	w.u8(1 if with_normals else 0)
	w.u32(vertices.size() / 3)
	w.u32(indices.size())
	w.f32_array(vertices)
	if with_normals:
		w.f32_array(normals)
	w.u32_array(indices)
	return w.data


static func encode_ack(f: Dictionary) -> PackedByteArray:
	var entries: Array = f.get("entries", [])
	var w := Writer.new()
	w.u32(int(f.get("acked_seq", 0)))
	w.u16(entries.size())
	for entry in entries:
		w.u32(int(entry[0]))
		w.u32(int(entry[1]))
		w.u8(int(entry[2]) if entry.size() >= 3 else AckKind.NODE)
	return w.data


static func encode_error(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u16(int(f.get("code", ErrorCode.INTERNAL)))
	w.str16(str(f.get("message", "")))
	return w.data


static func encode_ping(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u64(int(f.get("client_us", 0)))
	return w.data


static func encode_pong(f: Dictionary) -> PackedByteArray:
	var w := Writer.new()
	w.u64(int(f.get("client_us", 0)))
	w.u64(int(f.get("server_us", 0)))
	return w.data


static func encode_bye(_f: Dictionary) -> PackedByteArray:
	return PackedByteArray()


# ---------------------------------------------------------------------------
# Message decoders (payload -> Dictionary)
# ---------------------------------------------------------------------------


static func decode_hello(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var magic := r.raw(4)
	if magic != MAGIC.to_utf8_buffer():
		r.error = true
	var out := {}
	out["proto_min"] = r.u16()
	out["proto_max"] = r.u16()
	out["client_uuid"] = r.str8()
	out["last_generation"] = r.u32()
	out["caps"] = r.u16()
	r.end()
	return {} if r.error else out


static func decode_hello_ack(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["version"] = r.u16()
	out["generation"] = r.u32()
	out["fps"] = r.f32()
	out["scene_name"] = r.str8()
	out["object_count"] = r.u32()
	r.end()
	return {} if r.error else out


static func decode_welcome(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["generation"] = r.u32()
	out["shot_count"] = r.u16()
	out["clip_count"] = r.u16()
	r.end()
	return {} if r.error else out


static func decode_scene_reset(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["generation"] = r.u32()
	r.end()
	return {} if r.error else out


static func decode_node_upsert(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["parent_id"] = r.u32()
	out["node_type"] = r.u8()
	out["name"] = r.str8()
	out["revision"] = r.u32()
	r.end()
	return {} if r.error else out


static func decode_node_remove(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	r.end()
	return {} if r.error else out


static func decode_transform(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["base_rev"] = r.u32()
	out["new_rev"] = r.u32()
	var mask := r.u8()
	out["changed_mask"] = mask
	if mask & 1:
		out["position"] = r.f32_array(3)
	if mask & 2:
		out["rotation"] = r.f32_array(4)
	if mask & 4:
		out["scale"] = r.f32_array(3)
	r.end()
	return {} if r.error else out


static func decode_mesh_replace(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["base_rev"] = r.u32()
	out["new_rev"] = r.u32()
	out["topology_hash"] = r.u32()
	var flags := r.u8()
	var vertex_count := r.u32()
	var index_count := r.u32()
	out["vertices"] = r.vec3_array(vertex_count)
	if flags & 1:
		out["normals"] = r.vec3_array(vertex_count)
	else:
		out["normals"] = null
	out["indices"] = r.u32_array(index_count)
	r.end()
	return {} if r.error else out


static func decode_light(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["revision"] = r.u32()
	out["light_type"] = r.u8()
	out["energy"] = r.f32()
	out["color"] = r.f32_array(3)
	out["spot_size"] = r.f32()
	out["spot_blend"] = r.f32()
	out["shadow_soft_size"] = r.f32()
	r.end()
	return {} if r.error else out


static func decode_camera(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["revision"] = r.u32()
	out["lens"] = r.f32()
	out["sensor_width"] = r.f32()
	out["shift_x"] = r.f32()
	out["shift_y"] = r.f32()
	out["clip_start"] = r.f32()
	out["clip_end"] = r.f32()
	out["active"] = r.u8() != 0
	r.end()
	return {} if r.error else out


static func decode_material(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["revision"] = r.u32()
	out["base_color"] = r.f32_array(4)
	out["metallic"] = r.f32()
	out["roughness"] = r.f32()
	out["emission_color"] = r.f32_array(3)
	out["emission_strength"] = r.f32()
	r.end()
	return {} if r.error else out


static func decode_shots(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var count := r.u16()
	var shots: Array = []
	for i in count:
		var shot := {}
		shot["frame"] = r.u32()
		shot["time_s"] = r.f64()
		shot["camera_id"] = r.u32()
		shot["name"] = r.str8()
		shots.append(shot)
	r.end()
	return {} if r.error else {"shots": shots}


static func decode_clip(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["clip_name"] = r.str8()
	out["action_hash"] = r.u32()
	out["fps"] = r.f32()
	out["frame_start"] = r.i32()
	out["frame_end"] = r.i32()
	var count := r.u32()
	out["samples"] = _sample_list(r.f32_array(count * 10))
	r.end()
	return {} if r.error else out


static func decode_time_sync(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["time_s"] = r.f64()
	out["frame"] = r.i32()
	out["speed"] = r.f32()
	out["playing"] = r.u8() != 0
	r.end()
	return {} if r.error else out


static func decode_playstate(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["playing"] = r.u8() != 0
	out["frame_start"] = r.i32()
	out["frame_end"] = r.i32()
	r.end()
	return {} if r.error else out


static func decode_lod_request(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["level"] = r.u8()
	r.end()
	return {} if r.error else out


static func decode_lod_variant(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["node_id"] = r.u32()
	out["level"] = r.u8()
	out["base_rev"] = r.u32()
	out["topology_hash"] = r.u32()
	var flags := r.u8()
	var vertex_count := r.u32()
	var index_count := r.u32()
	out["vertices"] = r.vec3_array(vertex_count)
	if flags & 1:
		out["normals"] = r.vec3_array(vertex_count)
	else:
		out["normals"] = null
	out["indices"] = r.u32_array(index_count)
	r.end()
	return {} if r.error else out


static func decode_ack(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["acked_seq"] = r.u32()
	var count := r.u16()
	var entries: Array = []
	for i in count:
		entries.append([r.u32(), r.u32(), r.u8()])
	out["entries"] = entries
	r.end()
	return {} if r.error else out


static func decode_error(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["code"] = r.u16()
	out["message"] = r.str16()
	r.end()
	return {} if r.error else out


static func decode_ping(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["client_us"] = r.u64()
	r.end()
	return {} if r.error else out


static func decode_pong(payload: PackedByteArray) -> Dictionary:
	var r := Reader.new(payload)
	var out := {}
	out["client_us"] = r.u64()
	out["server_us"] = r.u64()
	r.end()
	return {} if r.error else out


static func decode_bye(payload: PackedByteArray) -> Dictionary:
	if not payload.is_empty():
		return {}
	return {}


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------


static func has_opcode(opcode: int) -> bool:
	return opcode in [
		Op.HELLO, Op.HELLO_ACK, Op.WELCOME, Op.SCENE_RESET,
		Op.NODE_UPSERT, Op.NODE_REMOVE, Op.TRANSFORM, Op.MESH_REPLACE,
		Op.LIGHT, Op.CAMERA, Op.MATERIAL, Op.SHOTS, Op.CLIP, Op.TIME_SYNC, Op.PLAYSTATE,
		Op.LOD_REQUEST, Op.LOD_VARIANT, Op.ACK, Op.ERROR, Op.PING, Op.PONG, Op.BYE,
	]


static func encode_message(opcode: int, fields: Dictionary) -> PackedByteArray:
	match opcode:
		Op.HELLO: return encode_hello(fields)
		Op.HELLO_ACK: return encode_hello_ack(fields)
		Op.WELCOME: return encode_welcome(fields)
		Op.SCENE_RESET: return encode_scene_reset(fields)
		Op.NODE_UPSERT: return encode_node_upsert(fields)
		Op.NODE_REMOVE: return encode_node_remove(fields)
		Op.TRANSFORM: return encode_transform(fields)
		Op.MESH_REPLACE: return encode_mesh_replace(fields)
		Op.LIGHT: return encode_light(fields)
		Op.CAMERA: return encode_camera(fields)
		Op.MATERIAL: return encode_material(fields)
		Op.SHOTS: return encode_shots(fields)
		Op.CLIP: return encode_clip(fields)
		Op.TIME_SYNC: return encode_time_sync(fields)
		Op.PLAYSTATE: return encode_playstate(fields)
		Op.LOD_REQUEST: return encode_lod_request(fields)
		Op.LOD_VARIANT: return encode_lod_variant(fields)
		Op.ACK: return encode_ack(fields)
		Op.ERROR: return encode_error(fields)
		Op.PING: return encode_ping(fields)
		Op.PONG: return encode_pong(fields)
		Op.BYE: return encode_bye(fields)
		_:
			push_error("KancaProtocol: no encoder for opcode %d" % opcode)
			return PackedByteArray()


static func decode_message(opcode: int, payload: PackedByteArray) -> Dictionary:
	match opcode:
		Op.HELLO: return decode_hello(payload)
		Op.HELLO_ACK: return decode_hello_ack(payload)
		Op.WELCOME: return decode_welcome(payload)
		Op.SCENE_RESET: return decode_scene_reset(payload)
		Op.NODE_UPSERT: return decode_node_upsert(payload)
		Op.NODE_REMOVE: return decode_node_remove(payload)
		Op.TRANSFORM: return decode_transform(payload)
		Op.MESH_REPLACE: return decode_mesh_replace(payload)
		Op.LIGHT: return decode_light(payload)
		Op.CAMERA: return decode_camera(payload)
		Op.MATERIAL: return decode_material(payload)
		Op.SHOTS: return decode_shots(payload)
		Op.CLIP: return decode_clip(payload)
		Op.TIME_SYNC: return decode_time_sync(payload)
		Op.PLAYSTATE: return decode_playstate(payload)
		Op.LOD_REQUEST: return decode_lod_request(payload)
		Op.LOD_VARIANT: return decode_lod_variant(payload)
		Op.ACK: return decode_ack(payload)
		Op.ERROR: return decode_error(payload)
		Op.PING: return decode_ping(payload)
		Op.PONG: return decode_pong(payload)
		Op.BYE: return decode_bye(payload)
		_:
			push_error("KancaProtocol: no decoder for opcode %d" % opcode)
			return {}
