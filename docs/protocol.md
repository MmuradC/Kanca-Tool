# Kanca Wire Protocol - v0.1 (draft)

> Status: draft. This specification defines the binary protocol between Blender (server) and Godot (client). Each change in the protocol increments the `protocol/schema.json` version and updates the golden vectors.

## 1. Scope and assumptions

- Single client, single server, **loopback** connection (MVP).
- Transport: TCP, `TCP_NODELAY`, little-endian.
- Purpose: incremental and time-accurate transfer of cutscene data (transform, camera, lighting, mesh, animation clips, cut list).
- Authentication/encryption is out of scope of MVP; The remote machine scenario is the future work.

## 2nd Frame

Each message is a single TCP frame:

```
+--------+--------+--------+------------------+
| u32 len| u16 op | u32 seq|     payload      |
+--------+--------+--------+------------------+
  4 byte   2 byte   4 byte   len - 6 byte
```

- `len`: `op` + `seq` + `payload` total number of bytes (i.e. 6 + payload).
- `seq`: monotonic increasing sequence number of the sending side (u32, encapsulated).
- Maximum payload: 16 MiB. Larger meshes are fragmented (`MESH_REPLACE` + `chunk_index`).
- The receiver does not process the message until `4 + len` bytes accumulate in its buffer.
- Optional CRC32 appended to payload in debug mode (default off).

## 3. Handshake

### 3.1 `HELLO` (client → server)
| Area | Type | Note |
|---|---|---|
| magic | 4 bytes | `"KNC1"` |
| proto_min | u16 | minimum version supported by the client |
| proto_max | u16 | highest version |
| uuid_len | u8 | |
| client_uuid | uuid_len byte | UTF-8, stable client ID |
| last_generation | u32 | the generation of the scene the client last saw; 0 = none |
| caps | u16 | bitmask (bit 0: LOD, bit 1: mesh region delta, bit 2: JSON codec) |

### 3.2 `HELLO_ACK` (server → client)
| Area | Type | Note |
|---|---|---|
| version | u16 | selected version (major<<8 \| minor) |
| generation | u32 | stage generation of the presenter |
| fps | f32 | Blender stage FPS |
| scene_len | u8 | |
| scene_name | scene_len bytes | UTF-8 |
| object_count | u32 | |

In case of a version mismatch, the server sends `ERROR{code=PROTO_MAJOR}` and closes the connection.

### 3.3 `WELCOME` / `SCENE_RESET`
- If `last_generation == generation`, the server sends delta only from revisions that have not been ACKed.
- If not, `SCENE_RESET{generation}` will be sent; client clears the registry, followed by `SHOTS`, `CLIP` and full status messages.
- `WELCOME{generation, shot_count, clip_count}` is the signal indicating that the full status flow has started.

## 4. Messages

| Opcode | Name | Direction | Purpose |
|---:|---|---|---|
| 1 | `HELLO` | C→S | Handshake |
| 2 | `HELLO_ACK` | S→C | Version/generation/FPS |
| 3 | `WELCOME` | S→C | Full state start |
| 4 | `SCENE_RESET` | S→C | Reset registry |
| 10 | `NODE_UPSERT` | S→C | Create/update node (type, name, parent, kanca_id) |
| 11 | `NODE_REMOVE` | S→C | Remove node |
| 12 | `TRANSFORM` | S→C | Position/rotation/scale delta |
| 13 | `MESH_REPLACE` | S→C | Full mesh (vertex/index) |
| 14 | `LIGHT` | S→C | Light parameters |
| 15 | `CAMERA` | S→C | Camera internal parameters |
| 16 | `SHOTS` | S→C | Cut list |
| 17 | `CLIP` | S→C | Animation clip (sampled TRS) |
| 18 | `TIME_SYNC` | S→C | Time authority |
| 19 | `PLAYSTATE` | S→C | Playback status |
| 20 | `LOD_REQUEST` | C→S | Level request |
| 21 | `LOD_VARIANT` | S→C | LOD mesh variant |
| 22 | `MATERIAL` | S→C | Principled BSDF surface properties |
| 30 | `ACK` | C→S | Revisions received |
| 31 | `ERROR` | Two directions | Error code + message |
| 32 | `PING` | C→S | RTT measurement |
| 33 | `PONG` | S→C | RTT response |
| 99 | `BYE` | Two directions | Clean closing |

### 4.1 `NODE_UPSERT`
| Area | Type | Note |
|---|---|---|
| node_id | u32 | stable id (digest of Blender object UUID) |
| parent_id | u32 | 0 = root |
| node_type | u8 | 1=empty, 2=mesh, 3=camera, 4=light, 5=armature |
| name_len | u8 | |
| name | name_len byte | UTF-8 |
| revision u32 | content revision |

### 4.2 `TRANSFORM`
| Area | Type | Note |
|---|---|---|
| node_id | u32 | |
| base_rev | u32 | ACKed revision on which delta is based; 0 = full |
| new_rev | u32 | |
| changed_mask | u8 | bit0 position, bit1 rotation, bit2 scale |
| values ​​| f32[] | components exposed only in mask (3/4/3) |

The rotation quaternion is sent to Godo in the order (x, y, z, w). of Blender
mathutils order (w, x, y, z) becomes (x, z, −y, w) with axis transformation.

**Orientation (camera and light).** Quaternion with the same axis transformation as geometry
(conjugate) is sent; This is true for mesh nodes because the vertices are also the same
It is moved to the Godot axes by transformation. Local −Z view of camera and lights
axis and that axis does not rotate with the geometry: when applied raw the camera
It looks at its local +Y, i.e. 90° up. So the client camera/light
applies an additional −90° rotation to its nodes around local X
(`applier.gd: VIEW_NODE_FIX`). `tests/godot_project/applier_conformance.gd` each
anchors the two conventions with golden values from Blender.

### 4.3 `MESH_REPLACE`
| Area | Type | Note |
|---|---|---|
| node_id | u32 | |
| base_rev | u32 | |
| new_rev | u32 | |
| topology_hash | u32 | vertex/index structure summary |
| flags | u8 | bit0 = including normals |
| vertex_count | u32 | |
| index_count | u32 | |
| positions | f32[3×vertex_count] | |
| normal | f32[3×vertex_count] | only if `flags` bit0 is on |
| indices | u32[index_count] | |

Complete change in MVP. Zone delta (`MESH_REGION`) is stretch and will be added as a separate opcode.

The triangle winding is sent **clockwise** according to Godot's rule. of Blender
its evaluated mesh is counterclockwise; transformation is a special rotation
The direction for is preserved and the index order is flipped during transmission.

**Normals (shading).** `mesh.vertices[i].normal` *centered* corner
is normal; a flat shaded cube thus arrives at Godot with diagonal normals and
faces are drawn with gradient + triangle stitches. That's why the server is in the corner (loop)
uses normals and merges vertices that share the same position + same normal
distinguishes others (`blender_api.mesh_payload`). Result with Blender viewport
It's exactly the same: a smooth face stays flat, a smooth face stays smooth. In smooth meshes
Since sharing is preserved, the number of vertices does not increase.

### 4.4 `LIGHT`
| Area | Type |
|---|---|
| node_id | u32 |
| revision u32 |
| light_type | u8 (point/sun/spot/area) |
| energy | f32 |
| color | f32[3] |
| spot_size | f32 |
| spot_blend | f32 |
| shadow_soft_size | f32 |

### 4.5 `CAMERA`
| Area | Type |
|---|---|
| node_id | u32 |
| revision u32 |
| lens | f32 |
| sensor_width | f32 |
| shift_x | f32 |
| shift_y | f32 |
| clip_start | f32 |
| clip_end | f32 |
| active | u8 |

### 4.6 `SHOTS`
| Area | Type | Note |
|---|---|---|
| count | u16 | |
| shots | record array | each record: `frame u32`, `time_s f64`, `camera_id u32`, `name_len u8`, `name` |

Cutting limits are in line with `time_s`. Godot side selects the active camera with binary search.

### 4.7 `CLIP`
| Area | Type | Note |
|---|---|---|
| node_id | u32 | |
| clip_name_len | u8 | |
| clip_name | UTF-8 | |
| action_hash | u32 | If the content has not changed, it will not be sent again |
| fps | f32 | |
| frame_start | i32 | |
| frame_end | i32 | |
| sample_count | u32 | number of sample frames |
| samples | f32[10×sample_count] | `pos3, quat4, scale3` per frame; quaternion (x, y, z, w) |

In MVP, clips are sampled at `fps`; Plays locally with Godot `AnimationPlayer`. Large clips may fall apart.

- **Time mapping:** client finds in-clip local time with `t_local = clamp(t_scene − frame_start / fps, 0, length)`; `length = (sample_count − 1) / fps`. `TIME_SYNC` updates `t_scene` every 10 Hz; the client applies hard `seek` if the difference is greater than 40 ms, `pause` + `seek` if playback has stopped. When the clip exceeds its duration, it is kept at the last frame.
- **Ownership:** if there is an active clip on a node, the server **does not send a live `TRANSFORM` delta for that node**; The local TRS of the node belongs to the clip. Once in the full state flow (after `WELCOME`) the full transform is again sent; This way, even if the clip falls off, the knot stays in the correct position. If the clip content has not changed (same `action_hash`) it will not be resent.
- **Cancel:** If the action of a node with a clip is deleted in Blender, a `CLIP` is sent, which is `sample_count = 0`; the client removes `AnimationPlayer` and the live `TRANSFORM` stream becomes valid again.
- **Static channels:** clips carry the entire pos/quat/scale; Channels without f-curve are sampled with their current constant values. When these constants change (e.g. moving a rotation-only object), the server resamples the clip and sends it with the new `action_hash`.
- **NLA (MVP):** a single active clip is moved on a node; If there is no action, the NLA stripe covering the current frame (or the first stripe) is sampled. Multiple lane crossings are the future work.

### 4.8 `MATERIAL`
| Area | Type | Note |
|---|---|---|
| node_id | u32 | |
| revision u32 | |
| base_color | f32[4] | Principled BSDF "Base Color", linear RGBA |
| metallic | f32 | |
| roughness | f32 | |
| emission_color | f32[3] | |
| emission_strength | f32 | |

Only Principled BSDF is bridged; If there are no values, the viewport color of the material
(`diffuse_color`) is deducted. There is only one material per node: a multi-slot
The first slot of the Blender mesh is sent. Material change node
Increases `revision` (at the same rate limit as mesh detection, default 10 Hz),
so the ACK/retransmission logic is the same as mesh. Texture, alpha modes and
Non-principle node graphs are the future work; client in that case straight
Uses color `StandardMaterial3D`.

### 4.9 `TIME_SYNC`
| Area | Type | Note |
|---|---|---|
| time_s | f64 | Blender scene time (seconds) |
| frame | i32 | frame number |
| speed | f32 | playback speed |
| playing | u8 | 0/1 |

**Time authority.** In an interactive Blender session, the `time_s` scene comes from the timeline (`frame_current / fps`) and only advances while the performer is playing. In `blender -b` (headless) mode there is no display and therefore no playback; The server then uses a clock that **derives the time from the wall clock** (`blender_api.HeadlessClock`) and reports `playing=1`. Otherwise, a single frozen moment is sent, the director does not advance, and the preview remains at the first cut. Instead of driving frames, the clock only produces the reported time: the pose of the animated nodes already comes from the `CLIP` samples and plays natively in Godot; so that the depsgraph is not re-evaluated at each frame and the current frame of `.blend` is not changed.

### 4.10 `ACK`
| Area | Type | Note |
|---|---|---|
| acked_seq | u32 | server sequence last processed by client |
| count | u16 | |
| entries | record array | `(node_id u32, revision u32, kind u8)`; kind: 0=node, 1=transform, 2=mesh, 3=light, 4=camera, 5=material |

The server keeps the last ACKed revision for each `(node_id, kind)` pair and generates the delta accordingly. Separate type revisions prevent a mesh message from accidentally advancing the transform ACK.

### 4.11 `ERROR`
| Area | Type | Note |
|---|---|---|
| code | u16 | 1=PROTO_MAJOR, 2=BAD_FRAME, 3=UNKNOWN_NODE, 4=INTERNAL |
| msg_len | u16 | |
| message | UTF-8 | can be shown to the user |

## 5. Delta and revision model

- The `revision` value of each node increases as the context changes; `TRANSFORM`, `MESH_REPLACE`, `LIGHT` and `CAMERA` carry their own ACK `kind`.
- The server generates delta based on the **last ACKed `(node_id, kind)` revision** (not the last sent one). Thus:
  - packet loss or queue overflow is compensated in the next delta,
  - no need for full snapshot on reconnection,
  - the client does not have to process each message sequentially.
- If it is `base_rev == 0`, the full status is sent.
- If the client sees unknown `base_rev`, it requests the full state instead of `ERROR{UNKNOWN_NODE}` (`RESYNC_REQUEST` in the future; `SCENE_RESET` in MVP).

## 6. Time synchronization

- Client sends `PING{client_us}` at 10 Hz; The server returns `PONG{client_us, server_us}`.
- Offset: `offset ≈ server_us − (client_us + rtt/2)`; EWMA (α=0.2).
- `TIME_SYNC` ships at 10 Hz and Blender frame shifting (limited to 30 Hz).
- Godot director: the incoming value `TIME_SYNC` is anchored with `rtt/2` and extrapolated locally; If the difference between the prediction and the new sync is greater than 40 ms, hard correction (`HARD_SNAP`), otherwise soft correction by 20% of the error (`SOFT_CORRECTION = 0.2`). A phase-locked (PLL) rate correction is future work.
- Canonical time **seconds (f64)**; The frame number is also carried over for clipping comparison.

## 7. Back pressure and priority

| Class | Messages | Politics |
|---|---|---|
| High | `TIME_SYNC`, `PLAYSTATE`, `CAMERA`, `SHOTS`, `TRANSFORM` | It is never dropped; gains value last |
| Medium | `LIGHT`, `NODE_UPSERT/REMOVE` | It is held in the tail; is combined |
| Low | `MESH_REPLACE`, `CLIP`, `LOD_VARIANT` | Limited queue; last wins; Regenerates based on ACK |

- Print queue is limited (e.g. 3 messages per class). If the queue becomes full, lower priority messages are merged or skipped; high priority messages always get through.
- Even though the control and bulk queues are separate, the printer maintains the **global queue order**: a bulk frame cannot overtake the control frame that entered the queue before it. So a node's `NODE_UPSERT` always goes before its `MESH_REPLACE`.
- If the client receives a `MESH_REPLACE` whose node has not yet been created, it waits for the payload, applies it when the `NODE_UPSERT` arrives, and only then sends the ACK. Otherwise, the server would consider a revision that was never applied as delivered.
- There is no credit-based flow in MVP; It can be added as stretch.

## 8. LOD stream

1. The client calculates the screen-space pixel radius:
   `r_px = r_world * viewport_h / (2 * tan(fov/2) * distance)`
2. There are three levels: `LOD0` full mesh, `LOD1` and `LOD2` Decimate variants of the server (ratios to full mesh `0.35` and `0.12` can be changed in Blender plugin preferences). There are two thresholds: `200` px for `LOD0|LOD1`, `80` px for `LOD1|LOD2`. Hysteresis at each threshold `0.85`: coarsening below `t*0.85` (`170` / `68` px), thinning above `t*1.15` (`230` / `92` px); waiting at least 150 ms after each pass. When the camera cuts away, the client can land from `LOD0` directly to `LOD2`; only the required level is requested, while waiting the nearest available fine level is shown.
   When the full mesh changes (`MESH_REPLACE`) the client discards the cached variants and waits 1 s before requesting new ones; An edited object does not require the server to Decimate in every intermediate case.
3. If the required level is not in the cache, `LOD_REQUEST{node_id, level}` is sent.
4. Server returns `LOD_VARIANT{node_id, level, base_rev, topology_hash, flags, vertex_count, index_count, positions, normals, indices}`.
5. For background actors, the update rate is reduced to 10-15 Hz. This is a **client policy**: In MVP `NODE_UPSERT` carries no such field, the rate limit is in the server's `mesh_hz`/`lod` preferences and the client's LOD manager.
6. If the server cannot produce a level (`vertex_count=0`, `index_count=0`, `flags=0`) an **empty** `LOD_VARIANT` is returned. This means "that level does not exist for this node": the client closes the request, stays one level lower, and does not request that level (and higher) again. In MVP, Decimate does not produce meaningful results on meshes under `MIN_TRIANGLES = 256` (a cube with 12 triangles reduces to 4 triangles and turns into a pointed triangle). Sending an empty response prevents the client from hitting the 3 s timeout.

## 9. Reconnect

- The client reconnects with 250 ms → 4 s exponential backoff (jitter ±20%).
- If `HELLO.last_generation` is the same, the server continues from revisions that have not been ACKed.
- `SCENE_RESET` + exact status if different.
- Heartbeat: 1 s `PING`; If there is no response for 3 s, the connection is considered broken.
- Resume stretch in MVP; `SCENE_RESET` is sufficient.

## 10. Versioning

- `version: "MAJOR.MINOR.PATCH"` in `schema.json`.
- In case of major conflict `HELLO`/`HELLO_ACK` the connection is closed; In minor mismatch, unknown opcodes are ignored.
- Golden vectors (`protocol/golden/`) must produce the same bytes in both languages.

## 11. Future expansions

- `MESH_REGION` (vertex region delta) and 16-bit position quantization.
- Textured and multi-slot materials (`MATERIAL` carries only plain values ​​of Principled BSDF).
- `CLOTH_SNAPSHOT` (simulation layer that does not corrupt the animation data).
- Token/TLS and version negotiation for remote machine.
- Full node-based status with `RESYNC_REQUEST`.
