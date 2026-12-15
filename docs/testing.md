# Testler

Tüm kullanılabilir süitleri çalıştırmak için:

```bash
./tests/smoke.sh
```

Blender gerektirmeyen hızlı kontrol:

```bash
./tests/smoke.sh --quick
```

Tek tek çalıştırma örnekleri:

```bash
python3 tests/protocol/test_roundtrip.py
python3 tests/blender/smoke.py
python3 tests/integration/run_live_smoke.py
python3 tests/bake/check_bake.py
python3 -m unittest tests/test_release.py -v
```

Blender/GDScript testleri:

```bash
blender -b --factory-startup -P tests/blender/smoke.py
godot --headless --path tests/godot_project --script res://protocol_conformance.gd -- --golden protocol/golden/vectors.json
```

Paketleme testi, sürüm dosyası ile eklenti sürümlerinin uyumunu, iki kez üretilen arşivlerin bayt-bayt aynı olduğunu ve arşiv içeriğini doğrular.

Test çıktıları `/tmp/kanca-*.log` dosyalarına yazılır. `tests/smoke.sh` sonunda `passed=N skipped=N failed=0` satırı görünmelidir.
