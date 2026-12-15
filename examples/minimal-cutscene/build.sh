#!/usr/bin/env bash
# Build a self-contained, asset-free Kanca example.
#
#   ./examples/minimal-cutscene/build.sh [OUTPUT_DIR]
#
# Requires Blender in PATH. Godot is optional and is used only for a headless
# import smoke check.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$HERE/out}"
BLENDER="${BLENDER:-blender}"
GODOT="${GODOT:-godot}"
PROJECT="$OUT/godot_project"

if ! command -v "$BLENDER" >/dev/null 2>&1; then
  echo "Blender not found: $BLENDER" >&2
  exit 1
fi

mkdir -p "$OUT"
rm -f "$OUT/minimal.blend"
rm -rf "$PROJECT"

echo "[1/4] Building procedural Blender scene"
"$BLENDER" -b --factory-startup -P "$ROOT/demo/blender/build_demo_scene.py" -- \
  --out "$OUT/minimal.blend"

echo "[2/4] Preparing Godot demo project"
cp -aL "$ROOT/demo/godot_project" "$PROJECT"
rm -rf "$PROJECT/.godot" "$PROJECT/bake" "$PROJECT/cinematic.tscn"

echo "[3/4] Baking GLB and cutscene sidecar"
"$BLENDER" -b "$OUT/minimal.blend" -P "$ROOT/demo/blender/bake_demo.py" -- \
  --out "$PROJECT/bake"

cat > "$PROJECT/minimal_cutscene.tscn" <<'TSCN'
[gd_scene load_steps=2 format=3]

[ext_resource type="PackedScene" path="res://bake/KancaDemo.glb" id="1"]

[node name="MinimalCutscene" type="Node3D"]

[node name="KancaDemo" parent="." instance=ExtResource("1")]
TSCN

if command -v "$GODOT" >/dev/null 2>&1; then
  echo "[4/4] Importing the generated project with Godot"
  "$GODOT" --headless --path "$PROJECT" --import >/tmp/kanca-minimal-godot-import.log 2>&1 || {
    echo "Godot import failed; log: /tmp/kanca-minimal-godot-import.log" >&2
    tail -20 /tmp/kanca-minimal-godot-import.log >&2
    exit 1
  }
else
  echo "[4/4] Godot not found; skipping headless import"
fi

echo
echo "Example generated in: $OUT"
echo "Open this project in Godot 4.7: $PROJECT"
echo "Open minimal_cutscene.tscn and press F6 to play the baked cutscene."
