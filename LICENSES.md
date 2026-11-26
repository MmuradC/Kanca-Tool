# Üçüncü Taraf Lisansları

Kanca'nın kendi kodu MIT lisansı altındadır (bkz. `LICENSE`). Aşağıdaki bileşenler ve varlıklar kendi lisanslarına tabidir.

## Planlanan / değerlendirilen bileşenler

| Bileşen | Lisans | Durum | Not |
|---|---|---|---|
| alien-life / GPU Cloth Simulation | MIT | Gelecek çalışma | Godot 4.5+, Vulkan compute; entegre edilirse `third_party/gpu_cloth/` altında, lisans metniyle birlikte |
| Kenney / Quaternius varlıkları | CC0 | Demo | Commit edilebilir; kaynak ve sürüm `demo/ASSETS.md` içinde |
| Mixamo animasyonları | Adobe koşulları | Yalnızca yerel demo videosu | Yeniden dağıtılmaz, repoya commit edilmez |

## Kural

- Yeni bir üçüncü taraf bileşen eklenmeden önce lisansı bu dosyaya işlenir.
- MIT/BSD/Apache-2.0 uyumlu lisanslar tercih edilir.
- Lisansı belirsiz varlıklar repoya eklenmez.

## Demo varlıkları

- **F-16 Fighting Falcon** — Sketchfab, yazar *idan kuzi* (doğrulanmalı) — **CC BY 4.0**
  https://sketchfab.com/3d-models/f-16-fighting-falcon-29a221830f434c0282bd1e2d972da99c
  IGES/CAD kaynağından üçgenlenip Decimate ile iki iz için türetildi; ayrıntı:
  `demo/godot_project/assets/aircraft/SOURCE.md`
