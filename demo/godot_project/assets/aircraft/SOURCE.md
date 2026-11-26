# F-16 modeli — kaynak ve lisans

| Alan | Değer |
|---|---|
| Model | F-16 Fighting Falcon |
| Yazar | idan kuzi (Sketchfab) — **doğrulanmalı** |
| Lisans | CC BY 4.0 (atıf zorunlu, ticari kullanım serbest) |
| Sayfa | https://sketchfab.com/3d-models/f-16-fighting-falcon-29a221830f434c0282bd1e2d972da99c |
| İndirilen dosya | `f-16-fighting-falcon.snapshot.5.zip` (İndirilenler, 26 Kas 2026) |
| Orijinal format | `F16.IGS` (IGES/CAD) + `F16.SLDPRT` (SolidWorks) + render JPG'ler |
| Dönüşüm zinciri | IGES → VTK/pyiges ile üçgenleme (4 456 530 üçgen) → Blender Decimate → GLB |

> **Uyarı:** Sketchfab indirme paketinde lisans/künye dosyası yok; yazar adı ve
> sayfa URL'si modelin Sketchfab sayfasından **teyit edilmeli**. Atıf, CC BY 4.0
> gereği zorunlu.

## Türetilmiş varlıklar (repoya girmiyor, `.gitignore`'da)

| Dosya | Üçgen | Boyut | Amaç |
|---|---|---|---|
| `/tmp/f16/F16_bake.glb` | 311 957 | 24.6 MiB | bake izi kaynağı |
| `/tmp/f16/F16_live.glb` | 80 217 | 6.4 MiB | canlı iz kaynağı |
| `demo/blender/kanca_aircraft_bake.blend` | 311 957 | 11.8 MiB | bake sahnesi (3 kesme, 3 kamera) |
| `demo/blender/kanca_aircraft_live.blend` | 80 217 | 3.1 MiB | canlı sahne |
| `demo/godot_project/bake/aircraft/KancaModel.glb` | 311 957 | 25.2 MiB | Godot'un içe aktardığı bake çıktısı |

## Yeniden üretim

```bash
# 1) IGES -> OBJ (izole venv; sistem python'una dokunmaz)
unzip -o ~/Downloads/f-16-fighting-falcon.snapshot.5.zip F16.IGS -d /tmp/f16
python3 -m venv /tmp/igesenv && /tmp/igesenv/bin/pip install "pyiges[full]" vtk

# 2) OBJ -> iki GLB (decimate oranları: bake 0.07, canlı 0.018)
blender -b --factory-startup -P /tmp/f16/to_glb.py -- 0.07  /tmp/f16/F16_bake.glb
blender -b --factory-startup -P /tmp/f16/to_glb.py -- 0.018 /tmp/f16/F16_live.glb

# 3) Kanca sahneleri + bake
blender -b --factory-startup -P demo/blender/import_model.py -- \
  --model /tmp/f16/F16_bake.glb --out demo/blender/kanca_aircraft_bake.blend
blender -b --factory-startup -P demo/blender/import_model.py -- \
  --model /tmp/f16/F16_live.glb --out demo/blender/kanca_aircraft_live.blend
blender -b demo/blender/kanca_aircraft_bake.blend -P demo/blender/bake_demo.py -- \
  --out demo/godot_project/bake/aircraft
```

## Bilinen sınırlar

- CAD kaynağı **UV ve materyal taşımıyor**: uçak düz gri görünür. Doku istiyorsanız
  Sketchfab'dan **glTF** (autoconverted) indirip `import_model.py --model` ile kurun;
  hat aynı, sadece dosya değişir.
- Kanca'nın demo smoke ölçütleri (`lod1+lod2 > 0`, `clips > 0`) bu sahnede **fail**
  verir: tek mesh ekranda büyük olduğu için LOD0'da kalır ve sahnede animasyon klibi
  yoktur. Bu bir hata değil, sahnenin doğası.
