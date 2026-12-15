#!/usr/bin/env bash
# Kanca smoke suite: protocol conformance (both languages), Blender headless
# paths, and the live server/client round trip.
#
#   ./tests/smoke.sh            # everything available in PATH
#   ./tests/smoke.sh --quick    # codec + live only (no Blender)
#
# Exits 0 only if every available suite passes.  Missing Blender or Godot is
# reported as a skip, so a clean checkout on a machine without Blender still
# verifies the protocol and runtime.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BLENDER="${BLENDER:-blender}"
GODOT="${GODOT:-godot}"
QUICK=0
[[ "${1:-}" == "--quick" ]] && QUICK=1

PASS=0
SKIP=0
FAIL=0
declare -a SUMMARY

record() {
  local status="$1" name="$2" detail="${3:-}"
  if [[ "$status" == "pass" ]]; then PASS=$((PASS + 1)); else SKIP=$((SKIP + 1)); fi
  SUMMARY+=("$(printf '%-5s %-22s %s' "$status" "$name" "$detail")")
}

fail() {
  FAIL=$((FAIL + 1))
  SUMMARY+=("$(printf '%-5s %-22s %s' "FAIL" "$1" "${2:-}")")
  echo "FAIL: $1 ${2:-}" >&2
}

echo "== Kanca smoke =="
echo "root: $ROOT"

# 1. Python codec -----------------------------------------------------------
if python3 tests/protocol/test_roundtrip.py >/tmp/kanca-py.log 2>&1; then
  record pass "python-codec" "$(grep -c '^ok' /tmp/kanca-py.log || true) checks"
else
  fail "python-codec" "see /tmp/kanca-py.log"
  tail -20 /tmp/kanca-py.log >&2 || true
fi

# 2. GDScript codec conformance --------------------------------------------
if command -v "$GODOT" >/dev/null 2>&1; then
  # The runtime uses global class names, which Godot registers during an
  # import pass; a fresh checkout has no .godot/ cache yet.
  "$GODOT" --headless --path tests/godot_project --import >/tmp/kanca-gd-import.log 2>&1 || true
  if "$GODOT" --headless --path tests/godot_project --script res://protocol_conformance.gd \
      -- --golden "$ROOT/protocol/golden/vectors.json" >/tmp/kanca-gd.log 2>&1; then
    record pass "gdscript-codec" "$(grep -c '^ok' /tmp/kanca-gd.log || true) vectors"
  else
    fail "gdscript-codec" "see /tmp/kanca-gd.log"
    tail -20 /tmp/kanca-gd.log >&2 || true
  fi
  if "$GODOT" --headless --path tests/godot_project --script res://applier_conformance.gd \
      >/tmp/kanca-gd-applier.log 2>&1; then
    record pass "gdscript-applier" "$(grep -o 'camera=.*' /tmp/kanca-gd-applier.log | tail -1)"
  else
    fail "gdscript-applier" "see /tmp/kanca-gd-applier.log"
    grep -E "FAIL|ERROR|Parse" /tmp/kanca-gd-applier.log | tail -10 >&2 || true
  fi
  if "$GODOT" --headless --path tests/godot_project --script res://lod_conformance.gd \
      >/tmp/kanca-gd-lod.log 2>&1; then
    record pass "gdscript-lod" "$(grep -o 'levels=.*' /tmp/kanca-gd-lod.log | tail -1)"
  else
    fail "gdscript-lod" "see /tmp/kanca-gd-lod.log"
    grep -E "FAIL|ERROR|Parse" /tmp/kanca-gd-lod.log | tail -10 >&2 || true
  fi
else
  SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "gdscript-codec" "godot not in PATH")")
  SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "gdscript-applier" "godot not in PATH")")
  SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "gdscript-lod" "godot not in PATH")")
fi

# 3. Blender: snapshot, winding, LOD, bake --------------------------------
if [[ "$QUICK" -eq 0 ]]; then
  if command -v "$BLENDER" >/dev/null 2>&1; then
    if "$BLENDER" -b --factory-startup -P tests/blender/smoke.py >/tmp/kanca-bl.log 2>&1; then
      record pass "blender-pipeline" "$(grep -o 'nodes=.*glb=[0-9]*' /tmp/kanca-bl.log | tail -1)"
    else
      fail "blender-pipeline" "see /tmp/kanca-bl.log"
      grep -E "KANCA_BLENDER_SMOKE|Error|Traceback" /tmp/kanca-bl.log | tail -10 >&2 || true
    fi
    if "$BLENDER" -b --factory-startup -P tests/blender/live_server.py >/tmp/kanca-bl-live.log 2>&1; then
      record pass "blender-server" "$(grep -o 'shots=.*hero_transforms=[0-9]*' /tmp/kanca-bl-live.log | tail -1)"
    else
      fail "blender-server" "see /tmp/kanca-bl-live.log"
      grep -E "KANCA_BLENDER_LIVE|Error in bpy|Traceback" /tmp/kanca-bl-live.log | tail -10 >&2 || true
    fi
  else
    SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "blender-pipeline" "blender not in PATH")")
    SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "blender-server" "blender not in PATH")")
  fi
fi

# 4. Live server <-> Godot runtime ----------------------------------------
if command -v "$GODOT" >/dev/null 2>&1; then
  if python3 tests/integration/run_live_smoke.py >/tmp/kanca-live.log 2>&1; then
    record pass "live-roundtrip" "$(grep -o 'nodes=.*lod2=[0-9]*' /tmp/kanca-live.log | tail -1)"
  else
    fail "live-roundtrip" "see /tmp/kanca-live.log"
    grep -E "FAKE_SERVER|KANCA_SMOKE|engine errors|ERROR" /tmp/kanca-live.log | tail -10 >&2 || true
  fi
else
  SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "live-roundtrip" "godot not in PATH")")
fi

# 5. Kanca Studio control panel (starts/stops the headless server) ----------
if python3 -c 'import PySide6' >/dev/null 2>&1 && command -v "$BLENDER" >/dev/null 2>&1; then
  STUDIO_SCENE_OK=1
  if [ ! -f "$ROOT/demo/blender/kanca_demo.blend" ]; then
    if ! "$BLENDER" -b --factory-startup -P demo/blender/build_demo_scene.py -- \
        --out "$ROOT/demo/blender/kanca_demo.blend" >/tmp/kanca-demo-build.log 2>&1; then
      fail "studio-app" "demo scene could not be built; see /tmp/kanca-demo-build.log"
      STUDIO_SCENE_OK=0
    fi
  fi
  if [ "$STUDIO_SCENE_OK" -eq 1 ]; then
    # Isolated XDG_CONFIG_HOME: do not overwrite the user's saved port (QSettings) during the test.
    STUDIO_CFG="$(mktemp -d)"
    if QT_QPA_PLATFORM=offscreen XDG_CONFIG_HOME="$STUDIO_CFG" \
        python3 tests/app/studio_smoke.py >/tmp/kanca-studio.log 2>&1; then
      rm -rf "$STUDIO_CFG"
      record pass "studio-app" "$(grep -o 'port=[0-9]*.*stopped=True' /tmp/kanca-studio.log | tail -1)"
    else
      fail "studio-app" "see /tmp/kanca-studio.log"
      grep -E "STUDIO_SMOKE|Traceback|Error" /tmp/kanca-studio.log | tail -10 >&2 || true
    fi
  fi
else
  SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "studio-app" "PySide6 or blender missing")")
fi

# 6. Bake -> Godot import -> baked player ----------------------------------
if command -v "$BLENDER" >/dev/null 2>&1 && command -v "$GODOT" >/dev/null 2>&1; then
  BAKE_STATUS=0
  python3 tests/bake/check_bake.py >/tmp/kanca-bake.log 2>&1 || BAKE_STATUS=$?
  if [[ "$BAKE_STATUS" -eq 0 ]]; then
    record pass "bake-roundtrip" "$(grep -o 'nodes=.*checks=[0-9]*' /tmp/kanca-bake.log | tail -1)"
  elif [[ "$BAKE_STATUS" -eq 3 ]]; then
    SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "bake-roundtrip" "blender/godot missing")")
  else
    fail "bake-roundtrip" "see /tmp/kanca-bake.log"
    tail -15 /tmp/kanca-bake.log >&2 || true
  fi
else
  SKIP=$((SKIP + 1)); SUMMARY+=("$(printf '%-5s %-22s %s' "skip" "bake-roundtrip" "blender or godot missing")")
fi

echo
printf '%s\n' "${SUMMARY[@]}"
echo
echo "passed=$PASS skipped=$SKIP failed=$FAIL"
[[ "$FAIL" -eq 0 ]]
