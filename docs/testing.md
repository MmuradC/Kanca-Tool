# Tests

Run all available suites:

```bash
./tests/smoke.sh
```

Run the quick check that does not require Blender:

```bash
./tests/smoke.sh --quick
```

Individual examples:

```bash
python3 tests/protocol/test_roundtrip.py
python3 tests/blender/smoke.py
python3 tests/integration/run_live_smoke.py
python3 tests/bake/check_bake.py
python3 -m unittest tests/test_release.py -v
```

Blender and GDScript conformance tests:

```bash
blender -b --factory-startup -P tests/blender/smoke.py
godot --headless --path tests/godot_project --script res://protocol_conformance.gd -- --golden protocol/golden/vectors.json
```

The release test checks that the package version matches both add-on versions,
that two builds of the same source produce byte-identical archives, and that the
archives contain the expected files.

Test logs are written to `/tmp/kanca-*.log`. `tests/smoke.sh` should end with a
line containing `passed=N skipped=N failed=0`.
