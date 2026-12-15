extends RefCounted
class_name KancaClothBridge
## Interface only — future work.
##
## The thesis scopes cloth to an architectural proposal: a post-sync,
## non-destructive simulation overlay that consumes the synced pose as pinned
## constraints and never writes back into the animation data.  No solver is
## implemented in this prototype, so no simulation claim is made.

var attached: bool = false


func attach(_pinned_bone_ids: PackedInt32Array, _snapshot_pose: Array) -> void:
	push_warning("KancaClothBridge.attach: cloth simulation is future work")
	attached = false


func detach() -> void:
	attached = false
