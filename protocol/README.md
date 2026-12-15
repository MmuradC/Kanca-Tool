# Kanca Protocol

This folder holds the single source of the wire protocol between Blender and Godot.

- `schema.json` - opcodes, message fields and version information.
- `golden/` - byte vectors that two languages ​​(Python/GDScript) should encode and decode in the same way.

Draft specification: [`../docs/protocol.md`](../docs/protocol.md).

## Rule

Any changes made to the protocol:
1. Increases version `schema.json`,
2. Updates `docs/protocol.md`,
3. adds new golden vector,
4. leaves both Python and GDScript tests green.
