extends SceneTree
## GDScript codec conformance test.
##
## Decodes every golden vector, re-encodes it, and compares the bytes.  Also
## feeds each frame through the incremental decoder in awkward chunk sizes.
##
## Usage:
##   godot --headless --path tests/godot_project \
##     --script res://protocol_conformance.gd \
##     -- --golden /abs/path/protocol/golden/vectors.json

const Protocol = preload("res://addons/kanca/runtime/protocol.gd")

var _failures: Array[String] = []


func _init() -> void:
	var golden_path := ""
	var args := OS.get_cmdline_user_args()
	for i in args.size():
		if args[i] == "--golden" and i + 1 < args.size():
			golden_path = args[i + 1]
	if golden_path.is_empty():
		push_error("missing --golden <path>")
		quit(2)
		return

	var file := FileAccess.open(golden_path, FileAccess.READ)
	if file == null:
		push_error("cannot open %s" % golden_path)
		quit(2)
		return
	var document = JSON.parse_string(file.get_as_text())
	if document == null or not (document is Dictionary) or not document.has("vectors"):
		push_error("invalid golden vectors file")
		quit(2)
		return

	var vectors: Array = document["vectors"]
	print("loaded %d golden vectors" % vectors.size())
	for vector in vectors:
		_check_vector(vector)

	if _failures.is_empty():
		print("all GDScript codec tests passed")
		quit(0)
	else:
		for failure in _failures:
			printerr("FAIL ", failure)
		printerr("%d failure(s)" % _failures.size())
		quit(1)


func _check_vector(vector: Dictionary) -> void:
	var name := str(vector.get("name", "?"))
	var opcode := int(vector.get("opcode", 0))
	var seq := int(vector.get("seq", 0))
	var payload := _hex_to_bytes(str(vector.get("payload_hex", "")))
	var expected_frame := str(vector.get("frame_hex", ""))

	var frame := Protocol.encode_frame(opcode, seq, payload)
	if frame.hex_encode() != expected_frame:
		_failures.append("frame/%s: %s != %s" % [name, frame.hex_encode(), expected_frame])
		return

	for chunk_size in [1, 2, 3, 5, 7, 11, 64, 4096]:
		var decoder := Protocol.FrameDecoder.new()
		var frames: Array = []
		var offset := 0
		while offset < frame.size():
			var end := mini(offset + chunk_size, frame.size())
			frames.append_array(decoder.feed(frame.slice(offset, end)))
			offset = end
		if decoder.error:
			_failures.append("chunk/%s/%d: decoder error" % [name, chunk_size])
			return
		if frames.size() != 1:
			_failures.append("chunk/%s/%d: got %d frames" % [name, chunk_size, frames.size()])
			return
		var got: Dictionary = frames[0]
		if int(got["opcode"]) != opcode or int(got["seq"]) != seq:
			_failures.append("chunk/%s/%d: header mismatch" % [name, chunk_size])
			return
		if got["payload"] != payload:
			_failures.append("chunk/%s/%d: payload mismatch" % [name, chunk_size])
			return

	var decoded: Dictionary = Protocol.decode_message(opcode, payload)
	if decoded.is_empty() and not payload.is_empty():
		_failures.append("decode/%s: empty result (decode error)" % name)
		return
	var reencoded := Protocol.encode_message(opcode, decoded)
	if reencoded.hex_encode() != str(vector.get("payload_hex", "")):
		_failures.append(
			"encode/%s: %s != %s" % [name, reencoded.hex_encode(), vector.get("payload_hex", "")]
		)
		return

	print("ok   %s" % name)


func _hex_to_bytes(hex: String) -> PackedByteArray:
	var out := PackedByteArray()
	if hex.length() % 2 != 0:
		return out
	out.resize(hex.length() / 2)
	for i in out.size():
		out[i] = hex.substr(i * 2, 2).hex_to_int()
	return out
