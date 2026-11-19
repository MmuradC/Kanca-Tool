# Ön Çalışma / Destek Dönemi Ayrımı

> **Amaç:** 2209-A değerlendirmesinde iki itirazı kanıtla kapatmak:
> (1) "iş zaten bitmiş, destek neyi finanse edecek?" ve
> (2) "başvurudan önce tamamlanmış iş finanse ediliyor (geriye dönük finansman)".
>
> **Durum:** 5 Kasım 2026. Aşağıdaki "var / yok" tabloları tahmin değil, depodaki
> dosya durumuna dayanır; her satırın kanıt komutu verilmiştir.

---

## 1. Başvurudan ÖNCE tamamlanmış olan (ön çalışma)

Bu iş başvurudan önce bittiği için **destek kapsamına girmez** ve TYBS metninde
"ön çalışma / fizibilite" olarak sunulur.

| Bileşen | Kanıt |
|---|---|
| Tel protokolü + 24 golden vektör, iki dilde codec | `protocol/schema.json`, `protocol/golden/vectors.json`; `./tests/smoke.sh` → `python-codec 54 checks`, `gdscript-codec 24 vectors` |
| Revizyon/ACK tabanlı delta çekirdeği | `blender_addon/kanca/dirty.py` (880 satır), `protocol.py` (932 satır) |
| Godot istemci çalışma zamanı, applier, director, LOD yöneticisi | `godot_addon/addons/kanca/runtime/` (`kanca_runtime.gd` 674 satır, `protocol.gd` 961 satır) |
| Bake: GLB + `cutscene.json` + post-import | `blender_addon/kanca/bake.py`, `godot_addon/.../import/bake_post_import.gd` |
| Demo sahne (18 düğüm, 3 kamera, 4 kesme, 3 klip) | `demo/blender/build_demo_scene.py`; smoke: `nodes=18 cameras=3 shots=4 clips=3` |
| Kanca Studio kontrol paneli | `app/kanca_studio.py` (413 satır); smoke: `studio-app ... stopped=True` |
| Tez Bölüm 1–4 taslağı | `evrak/tez/bolum-*.tex`, `kanca-tez-taslak.docx/pdf` (44 sayfa) |

**Ön çalışmanın doğrulanmış durumu (5 Kasım 2026):**

```
$ ./tests/smoke.sh
pass  python-codec         54 checks
pass  gdscript-codec       24 vectors
pass  gdscript-applier     camera=(-0.671492, -0.313364, -0.671492) ...
pass  blender-pipeline     nodes=18 ... hero_tris=2208 lod_tris=772 lod_ratio=0.350 glb=81732
pass  blender-server       shots=4 nodes=18 ... hero_transforms=1
pass  live-roundtrip       nodes=5 shots=2 lod1=1
pass  studio-app           port=33933 status='Sunucu: dinliyor' stopped=True
passed=7 skipped=0 failed=0
```

Ortam: Blender 5.2.3 LTS · Godot 4.7.2 · Python 3.14.9.

---

## 2. Başvuru anında HENÜZ VAR OLMAYAN (destek döneminin işi)

Destek döneminin çıktısı, bugün depoda **hiç bulunmayan** dosyalardır. Bu, "iş bitti"
itirazının doğrudan cevabıdır.

| Eksik | Nasıl doğrulandı | İş paketi |
|---|---|---|
| Ölçüm altyapısı (harness, CSV şeması, tek komutla koşu) | `bench/` dizini **yok** (`ls bench` → No such file) | İP1 |
| Üç karmaşıklık sahnesi (10 / 100 / 1000 düğüm) | Yalnızca 18 düğümlü demo var; ölçek sahneleri yok | İP1 |
| Hiçbir ölçüm sonucu (p95 gecikme, bayt/güncelleme, kesme hatası) | `bench/results/` ve hiçbir CSV yok | İP2 |
| Canlı ↔ bake kesme yakınsaması ölçümü (E2) | Karşılaştırma betiği/verisi yok | İP2 |
| LOD kalite ölçümü (üçgen, kare süresi, silüet IoU) | IoU hesabı hiç yok; kabul ölçütünde işaretsiz | İP3 |
| İterasyon maliyeti ölçümü: manuel glTF turu / bake / canlı (E4) | Betik yok | İP3 |
| 30 dk soak + hata enjeksiyonu (bozuk paket, kopma, sürüm uyuşmazlığı) | `docs/acceptance.md` §3'te işaretsiz `[ ]` | İP4 |
| Kullanım kılavuzu | `docs/manual.md` **yok** | İP5 |
| Sürümlenmiş (tag'li) açık kaynak paket, demo videosu | Tag yok; depo GitHub'da 12 baytlık README | İP5 |
| Stüdyo/geliştirici geri bildirim raporu | Görüşme yapılmamış | İP5 |

> Not: Depo git durumu da bunu destekler — çalışma ağacındaki 80 küsur dosya henüz
> commit edilmemiştir (tek commit: `Initial commit`, tek izlenen dosya: `README.md`).
> Yani "yayımlanmış açık kaynak paket" henüz yoktur; İP5 gerçek bir iştir.

---

## 3. Takvim: kayıt penceresine göre geriye planlama

**Sorun:** 2209-A, proje süresi boyunca ön lisans/lisans programına kayıtlı olmayı şart
koşar. Çağrı en fazla 12 ay verir, ancak gerçek üst sınır **kayıt penceresidir**.
Destek kararı başvurudan aylar sonra açıklandığı için, "tez bittikten sonra 6 ay ölçüm"
kurgusu öğrenci mezunsa çöker.

**Kural:**

```
proje_süresi ≤ min( 12 ay , mezuniyet_tarihi − destek_başlangıcı − 1 ay tampon )
```

İş paketleri bu üst sınıra göre **geriye** planlanır; sığmıyorsa kapsam kısılır
(öncelik: İP1 → İP2 → İP4 → İP3 → İP5).

> **K1 teyidi (5 Kasım 2026):** Mezuniyet **Şubat 2027** olarak bildirildi; buna göre
> **Senaryo A** geçerlidir ve mevcut 6 aylık kurgu bu tarihle uygulanamaz. B/C/D
> senaryoları ancak mezuniyet kayarsa devreye girer. Karar, `danisman-gorusmesi.md` §2'deki
> S1 (bu çağrıyı atla) / S2 (kapsamı 2-3 aya küçült) / S3 (mezuniyeti kaydır) seçeneklerinden biridir.
>
> **Seçim (5 Kasım 2026): S2** — kapsam **İP1 + İP2**, süre **3 ay**, başarı ölçütleri 100'e
> yeniden dağıtıldı. İP3 (LOD), İP4 (soak), İP5 (paketleme) bu dönemin dışında; metinde
> açıkça kapsam dışı olarak yazılır. Ayrıntı: `2209-a-analiz.md` §7.

| Senaryo | Mezuniyet | Olası destek başlangıcı | Uygulanabilir süre | Kurgu |
|---|---|---|---|---|
| **A** | Şubat 2027 | Mart-Nisan 2027 | ~0–1 ay → **sığmaz** | Bu çağrıda başvurma; ya tez teslimini ertele, ya lisansüstü planına göre 2027 çağrısını bekle. Danışmanla K1 kararı. |
| **B** | Haziran-Temmuz 2027 | Mart 2027 | ~3-4 ay | İP1+İP2+İP4 (İP3 kısaltılır, İP5 minimal) — 100 puan yeniden dağıtılır |
| **C** | Haziran-Temmuz 2027 | Nisan-Mayıs 2027 | ~2-3 ay | Yalnızca İP1+İP2; kapsam "ölçüm paketi" olarak daraltılır |
| **D** | 2028 veya lisansüstü | — | 6 ay | `2209-a-analiz.md` §7'deki beş paket aynen uygulanır (hedef kurgu) |

> **K1 cevabı gelmeden form dondurulmaz.** Senaryo D hedef kurgudur; A–C yalnızca
> kayıt penceresi darsa devreye girer. Bu tablo, çağrı metnindeki "destek kararından
> sonra en geç 1 yıl içinde tamamlanmalı" ifadesiyle birlikte okunmalıdır.

---

## 4. TYBS metnine yapıştırılacak hazır paragraflar

### 4.1 — "Ön çalışma" paragrafı (bölüm 2 · Yöntem'in sonuna)

> Ön çalışma olarak, Blender–Godot arasında çalışan bir prototip geliştirilmiştir:
> 24 golden vektörle iki dilde (Python/GDScript) bayt düzeyinde doğrulanmış bir tel
> protokolü, düğüm başına revizyon ve ACK tabanlı delta senkronizasyonu, kesme
> zamanlamasının protokol verisi olarak taşınması, istemci talan LOD ve deterministik
> glTF bake. Prototip, 18 düğümlü tek bir demo sahnesinde uçtan uca çalışmaktadır ve
> yedi süitli smoke paketiyle doğrulanmıştır. Bu prototip, projenin **girdisidir**;
> projenin çıktısı değildir. Ölçüm altyapısı, ölçek sahneleri, deneysel sonuçlar,
> sağlamlaştırma ve açık kaynak paketleme henüz mevcut değildir ve bu projenin
> kapsamını oluşturur.

### 4.2 — Düzeltilmiş H2 hedefi (bölüm 1.2'deki eşik)

> (H2) Canlı ve bake yollarında kesme zamanlamasını kare, poz hatasını santimetre
> cinsinden ölçmek; canlı yolun kesme zamanlamasında bake referansına göre hatayı
> **en fazla 1 karede** tutmak.

*(Önceki taslakta "%5'in altına indirmek" yazıyordu; bu, `docs/acceptance.md`'deki
"≤ 1 kare" ölçütüyle çelişiyordu. Yüzde ile kare karıştırılamaz — tek ölçüt kare'dir.)*

---

## 5. Eşik uyum tablosu (tek kaynak: `docs/acceptance.md`)

| Ölçüt | Tez (`proje-tanim.md`) | 2209-A metni | Kabul ölçütü |
|---|---|---|---|
| Uçtan uca gecikme | p95 ≤ 100 ms | p95 ≤ 100 ms | ✅ aynı |
| Delta kazancı | ≥ 3× bayt azalması (100 düğüm) | ≥ 3× | ✅ aynı |
| Kesme hatası | ≤ 1 kare (10/10 koşu) | ≤ 1 kare (düzeltildi) | ✅ aynı |
| LOD üçgen azalması | ≥ %20 | ≥ %20 | ✅ aynı |
| LOD bant genişliği | ≥ %25 | ≥ %25 | ✅ aynı |
| Soak | 30 dk, RSS < 50 MB | aynı | ✅ aynı |
| Yeniden bağlanma | doğru durum, yinelenen düğüm yok | 2 s içinde toparlanma | ✅ aynı |

Bu tablo her metin değişikliğinde yeniden kontrol edilir; bir metinde sayı
değişirse `docs/acceptance.md` ve tez de aynı anda güncellenir.
