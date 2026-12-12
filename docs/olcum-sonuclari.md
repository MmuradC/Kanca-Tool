# Ölçüm Sonuçları — ilk tur

Bu dosya, `docs/acceptance.md` §2'deki ön-kayıtlı eşiklerin **ölçülmüş** hâlini
tek yerde toplar. Yöntem ve sınırlar `bench/README.md`'de; her satırın altında
yeniden üretim komutu var. Sayılar tek makinede, loopback üzerinde alınmıştır.

## Özet

| Kabul ölçütü | Eşik | Ölçülen | Durum |
|---|---|---|---|
| Uçtan uca gecikme (p95) | ≤ 100 ms | **19.0 ms** (p50 4.5 ms) | ✅ |
| Bant genişliği azalması (delta vs tam) | ≥ 3× | **65 B/düzenleme**, tam durum 202 KiB (~3.2×10³×) | ✅ |
| LOD üçgen azalması | ≥ %20 | **−65 %** (6400 → 2240) | ✅ |
| LOD bant genişliği azalması | ≥ %25 | **−64.9 %** (538 → 189 KiB) | ✅ |
| Canlı ↔ bake kesme listesi | birebir | **0 uyuşmazlık**; poz hatası float32 gürültüsü | ✅ |
| Kesme zamanlama hatası | ≤ 1 kare | sürekli oynatmada **1.1–6.9 ms**; döngü sarmasında 26–107 ms | ⚠️ |
| Bake süresi | ≤ 15 s | **0.11 s** (demo sahnesi, 18 düğüm, 4 kesme) | ✅ |
| 30 dk soak | istisna yok, RSS < +50 MB | net **−3.4 MB** (tepe +39.2 MB), 102 düğüm sabit, 1 yeniden bağlanma | ✅ |

## Gecikme (E1)

5 tekrar × 10 s, 102 düğüm, 20 Hz düzenleme, ACK 50 ms:

| Ölçüm | Değer |
|---|---|
| p50 (uçtan uca) | 4.5 ms |
| p95 | 19.0 ms |
| p99 | 52.6 ms |
| en büyük | 60.1 ms |
| örnek sayısı | 970 |
| PING/PONG RTT | 0.5 ms |
| Sunucu payı (algılama + kodlama) | 4.3 ms (p50) |
| Taşıma payı | 0.2 ms (p50) |

Ayrıştırma önemli: gecikmenin **tamamı sunucu tarafında**; tel loopback'te
0.2 ms. Kuyruk (p99 ≈ 53 ms) bir düzenleme periyoduna denk geliyor ve ACK her
karede gönderildiğinde p95 de aynı yere oturuyor (53.0 ms) — yani 50 ms'lik ACK
toplaması kuyruğu **küçültüyor**. Mekanizma doğrulanmadı; `bench/README.md`
"açık sorular" bölümünde duruyor.

```bash
python3 bench/harness/run.py --exp e1 --reps 5 --nodes 100
python3 bench/harness/run.py --exp e1 --reps 5 --nodes 100 --ack-interval 0 --label=-ack0
```

## Bant genişliği (E3)

102 düğüm, 10 s pencere, 9.8 düzenleme/s:

| Ölçüm | Değer |
|---|---|
| Tam durum (burst) | 202 KiB |
| Pencere toplamı | 6.2 KiB |
| Düzenleme başına | 65 B |
| Pencere bütçesi | %54 `TRANSFORM`, %42 `TIME_SYNC` |

Tek nesne hareket ederken bant genişliğinin neredeyse tamamı **10 Hz'lik sabit
`TIME_SYNC` yükü**. Bu, protokolün delta tasarımının doğal sonucu: sahne
değişmese de saat akmak zorunda.

```bash
python3 bench/harness/run.py --exp e3 --seconds 10 --nodes 100 --mutation-hz 10
```

## Canlı ↔ bake yakınsaması (E2)

Demo sahnesi, 4 kesme, 3 animasyonlu düğüm, 274 glTF anahtarı:

| Ölçüm | Değer |
|---|---|
| Kesme uyuşmazlığı | 0 / 4 |
| Konum hatası | 0 |
| Ölçek hatası | 0 |
| Dönüş hatası (en büyük) | 9.7×10⁻⁶° |
| Bake süresi | 0.108 s (eşik ≤ 15 s) |

Karşılaştırma glTF anahtar zamanlarında yapılır: dışa aktarıcı anahtarların bir
kısmını atıyor (96 → 55), anahtarlar arasında karşılaştırmak "aynı hareket mi"
sorusunu değil interpolasyon stratejisini ölçerdi. Tolerans önceden ilan
edildi (1e-5 m, 0.01°); ölçülen değer bunun üç kat altında.

```bash
python3 bench/harness/run.py --exp e2
```

## LOD kazancı (E5)

20 mesh, ikosfer başına 320 üçgen, tek indirgenmiş seviye (Decimate oranı 0.35):

| Ölçüm | LOD0 | LOD1 | Kazanç |
|---|---|---|---|
| Üçgen | 6400 | 2240 | **−65 %** |
| Bayt | 538 KiB | 189 KiB | **−64.9 %** |
| Boş yanıt ("indirgenemez") | — | 0 | — |

```bash
python3 bench/harness/run.py --exp e5 --nodes 20 --detail 3 --seconds 6
```

## Soak (E4)

30 dakika, 102 düğüm, 5 Hz düzenleme, ortada bir yeniden bağlanma (361 örnek, 5 s aralık):

| Ölçüm | Değer |
|---|---|
| Süre | 1800 s |
| RSS | 403.6 → 400.2 MB (net **−3.4 MB**; tepe 442.8 MB = +39.2 MB; eşik < +50 MB) |
| Düğüm sayısı | 102 → 102 (sabit) |
| Çerçeve | 16 386 (6 351 transform) |
| Yeniden bağlanma | 1 (istemci tarafı tablolar temizlendi) |

Not: süreç çıktısı saklanmadığı için "istisna yok" ifadesi **log ile** değil,
RSS/düğüm/çerçeve eğrilerinin düzgünlüğüyle gerekçelendiriliyor.

```bash
python3 bench/harness/run.py --exp e4 --minutes 30 --nodes 100 --mutation-hz 5
```

## Kesme zamanlaması (canlı yol)

3 koşu × ~10 kesme, demo sahnesi (4 kesme, 4 s döngü), headless istemci. Her kesmede
o anki sahne saatinin kesme sınırından ne kadar geçtiği ölçüldü:

| Kesme | Ölçülen | Değerlendirme |
|---|---|---|
| Açılış shot'u (istemci sahneye sonradan bağlanır) | 730–780 ms | **kesme sayılmaz**: kesme listesi tam durumdan sonra gelir |
| shot_2 / shot_3 / shot_4 (sürekli oynatma, n=21) | **1.1–6.9 ms** | ≤ 1 kare (60 fps'te 16.7 ms) ✅ |
| shot_1 (döngü sarması, n=6) | 26–107 ms | 1 kareyi aşıyor ⚠️ |

Ham log: `bench/results/kesme-zamanlama.log`.

Mekanizma: sunucu sahne saatini döngüde 3.96 s'den 0.04 s'e sıçratıyor; istemci
`TIME_SYNC`'i 10 Hz aldığı için sıçramayı bir sonraki senkronda görüp sert düzeltme
yapıyor ve o kesme, senkron gecikmesi kadar geç kalıyor. Döngü başına bir kesme
etkileniyor; sürekli oynatmadaki kesmeler etkilenmiyor.

İki aday düzeltme (henüz uygulanmadı):
1. İstemci, sahne uzunluğunun yarısından büyük sıçramayı "kesme" değil "seek" saysın
   ve kesmeyi aynı karede uygulasın.
2. Headless saat `--no-loop` ile tek tur oynasın; demo döngüye girmesin.

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/start_live.py -- --port 7900 &
godot --headless --path demo/godot_project -- --kanca-connect --kanca-quit-after 9 | grep KANCA_CUT
```

## Alternatiflerle karşılaştırma (E6)

Aynı Blender düzenlemesinin Godot'taki bir düğümde görünmesine kadar geçen süre. Blender
ve (headless) Godot editörü zaten açık; dört yol aynı bitiş noktasıyla ölçüldü. Yol ve
düzenleme başına 10 tekrar (2 ısınma atıldı), medyan [IQR], milisaniye. 10 Aralık 2026,
Blender 5.3.1, Godot 4.7.2.

**Demo sahnesi** (18 düğüm)

| Yol | Transform | Tek köşe (mesh) | Aktarılan / yazılan (transform) | Kesme listesi |
|---|---|---|---|---|
| Kanca canlı | **30** [11–52] | **52** [40–53] | < 130 B | var (4) |
| Elle glTF dışa aktarım + import | 92 [80–102] | 95 [81–101] | 86 KiB | yok |
| Godot'un `.blend` içe aktarımı | 95 [90–126] | 94 [88–105] | 149 KiB | yok |
| Kanca bake | 115 [98–131] | 114 [94–122] | 86 KiB | var (4) |

**F-16 sinematiği** (uçak 80 bin üçgen)

| Yol | Transform | Tek köşe (uçak mesh'i) | Aktarılan / yazılan (transform) | Kesme listesi |
|---|---|---|---|---|
| Kanca canlı | **52** [13–55] | **139** [135–149] | < 130 B | var (4) |
| Elle glTF dışa aktarım + import | 442 [426–483] | 437 [429–446] | 6,4 MiB | yok |
| Godot'un `.blend` içe aktarımı | 454 [445–472] | 449 [446–460] | 2,1 MiB | yok |
| Kanca bake | 451 [438–452] | 455 [446–474] | 6,4 MiB | var (4) |

Okuma:

- Canlı yol dört durumda da en hızlısı: küçük sahnede yaklaşık 2–3×, ağır sahnede
  transform'da yaklaşık 8×, mesh'te yaklaşık 3×.
- Canlı transform süresi iki tepeli (≈10 ms ve ≈50 ms), bu yüzden IQR geniş; nedeni
  incelenmedi.
- Mesh düzenlemesinde bütün mesh yeniden gönderilir (`MESH_REPLACE`, F-16'da 6,4 MiB).
  Yerel döngü arayüzünde ölçüldü; gerçek bir ağda bu boyut belirleyici olur.
- Kesme listesini yalnızca Kanca yolları taşıyor.

**Mesh yolu optimizasyonu.** İlk ölçümde F-16 köşe düzenlemesi **1210 ms** sürüyordu
(dosya yollarından yaklaşık 2,6× yavaş). Aşama aşama profil:

| Aşama (80 bin üçgen) | Önce | Sonra |
|---|---|---|
| Blender: köşeleri toplama | ≈ 645 ms | 81 ms |
| Blender: paketleme | ≈ 195 ms | 7 ms |
| Blender: içerik özeti | ≈ 55 ms | 7 ms |
| Godot: çözme | 87 ms | 10 ms |

Blender tarafı NumPy'ye, Godot tarafı toplu bayt dönüşümüne geçirildi. Tel üzerindeki
baytlar değişmedi (demo ve F-16'daki 21 mesh'te birebir aynı). Önceki ham veri
`bench/results/e6-alternatives-mesh-oncesi.csv`'de.

Sınırlar:

- Elle yapılan adımlar (dışa aktarım menüsü, pencere değiştirme) **sayılmadı**: glTF ve
  `.blend` süreleri gerçek kullanımın alt sınırıdır.
- Bitiş noktası düğümün güncellenmesidir, ekrana çizilmesi değil.
- Tek makine; ölçüm sırasında kullanıcıya ait bir Godot editörü de açıktı.
- Üçüncü taraf köprü eklentileri ölçülmedi.
- Mesh ölçümü, köşe düzenlemelerinin sunucu tarafından hiç algılanmaması hatası
  düzeltildikten **sonra** alındı (`dirty.py`, depsgraph güncellemeleri).

```bash
python3 bench/compare/run.py
python3 bench/compare/run.py --scene demo/blender/kanca_f16_cinematic.blend --name f16 --move Kule --mesh F16 --append
```

## Bu sayılar neyi söylemiyor

- **İstemci çizimi dahil değil.** E1 "düzenleme telde ne zaman hazır" sorusunu
  yanıtlar; Godot'un kare süresi, GPU ve görüntüye yansıma anı kapsam dışıdır.
- **Tek istemci, loopback.** Ağ gecikmesi, kayıp ve çok istemci ölçülmedi.
- **E5 istemci LOD yöneticisini çalıştırmıyor.** Üçgen/bayt kazancı sunucu
  tarafında ölçüldü; histerezis nedeniyle oluşan seviye geçiş sayısı
  (kabul ölçütündeki "geçiş sayısı sınırlı") istemci tarafında kalıyor.
- **Kuyruk (p99) açıklanmadı.** Bir mekanizma önerildi ama doğrulanmadı;
  tezde "gözlem" olarak raporlanmalı.
- **Soak logu yok.** Bir sonraki koşuda süreç çıktısı saklanmalı.
