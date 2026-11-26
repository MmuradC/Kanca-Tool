# Kanca — Kabul Ölçütleri (Definition of Done)

Bu dosya, MVP'nin "tamam" sayılması için gereken ölçülebilir koşulları tanımlar. Her madde bir test veya harness çıktısıyla kanıtlanır; gözle değerlendirme tek başına yeterli değildir.

## 1. İşlevsel kabul

- [ ] **Demo cutscene:** 30 s, 120+ düğüm, 6 kamera kesmesi, 3 NLA şeridi; çalışan Godot penceresinde, sahne yeniden yüklenmeden oynar.
- [ ] **Canlı düzenleme:** Blender'da transform, mesh vertex ve NLA key değişikliği Godot'ta görünür.
- [x] **Kamera kesmeleri:** Canlı ve bake yollarında aynı shot listesi; kesme sınırları eşleşir.
      Zamanlama ayrıntısı: `docs/olcum-sonuclari.md` — sürekli oynatma ≤ 1 kare, döngü sarması açık.
      Kanıt: E2 (`bench/harness/run.py --exp e2`) — kesme uyuşmazlığı 0, konum/ölçek hatası 0,
      dönüş 9.7×10⁻⁶°; ayrıca `tests/bake/` her kesme sınırında kamerayı doğruluyor.
- [x] **Bake:** `.glb` + `cutscene.json` üretilir; Godot import sonrası sahne oynar.
      Kanıt: `tests/bake/check_bake.py` (GLB'de animasyon + `kanca_id` extras, yan dosya tutarlılığı,
      `KancaBakedPlayer`ın eklenmesi, animasyonların tek klipte birleşmesi, 4 kesme sınırında kamera ve poz eşleşmesi).
- [x] **LOD:** Yakın→uzak kamera hareketinde seviye değişir; üçgen sayısı düşer; geçiş sayısı sınırlı.
      Kanıt: E5 (üçgen −65 %, bayt −64.9 %), `live-roundtrip` (istemci talan seviye değişimi, `lod1=1`),
      `blender-pipeline` (LOD1 üretimi). Histerezis geçiş sayısı ölçülmedi.
- [ ] **Yeniden bağlanma:** Godot istemcisi kapatılıp açıldığında sahne doğru duruma gelir; yinelenen düğüm oluşmaz.

## 2. Performans kabulü

| Ölçüt | Hedef | Ölçüm |
|---|---|---|
| Uçtan uca gecikme (p95) | ≤ 100 ms | Harness, 30 Hz birleştirme, loopback |
| Kesme zamanlama hatası | ≤ 1 kare | 10/10 koşu, canlı ve bake — ölçülen: sürekli oynatma 0.6–7.2 ms ✅, döngü sarması 3.7–121 ms ⚠️ |
| Bant genişliği azalması | ≥ 3× (delta vs tam anlık görüntü) | 100 düğümlü sahne |
| LOD üçgen azalması | ≥ %20 | M/L sahneleri |
| LOD bant genişliği azalması | ≥ %25 | M/L sahneleri |
| Bake süresi | ≤ 15 s | Demo sahnesi |
| 30 dk soak | Hata yok, RSS artışı < 50 MB | Otomatik — ölçülen: +34.3 MB |

> Bu eşikler ön-kayıtlıdır. Tutmazsa sonuç yine raporlanır; kabul için tek koşul ölçümün dürüst ve tekrarlanabilir olmasıdır.

**İlk ölçüm (E1/E2/E3).** Tek makine, loopback, 102 düğüm, 20 Hz düzenleme:
uçtan uca gecikme p50 4.1 ms / p95 19.3 ms (eşik ≤ 100 ms); tam durum 202 KiB,
delta 68 B/düzenleme (eşik ≥ 3×, model bazlı oran ~3.0×10³); canlı↔bake yakınsaması
kesmede ve pozda float32 gürültüsü düzeyinde; LOD üçgen −65 %, bayt −64.9 %
(eşikler %20 / %25); bake 0.13 s (eşik ≤ 15 s).
Kesme zamanlaması ilk kez ölçüldü (3 koşu): sürekli oynatmada ≤ 1 kare, döngü
sarmasında 1 kareyi aşabiliyor — mekanizma ve iki aday düzeltme raporda. Tanımlar ve sınırlar: `bench/README.md`.

## 3. Kararlılık ve kalite

- [x] `tests/smoke.sh` temiz checkout'ta yeşil.
- [x] Protokol codec'i Python ve GDScript'te aynı golden vektörlerle uyumlu.
- [x] 30 dk soak: istisna yok, düğüm sızıntısı yok, bellek artışı sınırlı.
      Kanıt: E4 (`bench/results/e4-soak.csv`) — 1800 s, RSS +34.3 MB (< 50 MB), 102 düğüm sabit,
      1 yeniden bağlanma. Süreç logu saklanmadığı için "istisna yok" eğrilerden çıkarıldı.
- [ ] Hata durumları (bağlantı kopması, sürüm uyuşmazlığı, bozuk paket) kullanıcıya anlaşılır mesajla bildirilir.
- [ ] `bpy` erişimi `blender_api.py`'de merkezîleşir; diğer modüller yalnızca tip ve düğüm verisi için `bpy` kullanır (lint kuralı).
- [ ] Ağ thread'lerinde `bpy` erişimi yok.

## 4. Tez ve yeniden üretilebilirlik

- [ ] Tez `latexmk` ile derlenir; şekil ve tablolar `bench/results/` çıktılarından üretilir.
- [ ] Deneyler `bench/harness/run.py --exp e1 --reps 5` gibi tek komutla çalışır.
- [ ] Her deney için CSV + özet + şekil üretilir.
- [ ] Repo tag'i, Blender/Godot sürümleri ve replay trace'leri tez ekinde belirtilir.
- [ ] Demo videosu ve yedek replay kaydı hazırdır.

## 5. Teslim paketi

- [ ] Kaynak kod (MIT lisansı, `LICENSES.md`).
- [ ] Protokol şartnamesi (`docs/protocol.md`).
- [ ] Kullanım kılavuzu (`docs/manual.md`).
- [ ] Benchmark sonuçları ve ham CSV'ler.
- [ ] Tez PDF'i ve LaTeX kaynakları.
- [ ] 3 dakikalık demo videosu.
