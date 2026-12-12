# Ölçüm harness'ı

Kanca'nın kabul ölçütlerini (`docs/acceptance.md` §2) ölçen betikler. Her deney
gerçek `dirty.KancaRuntime` sunucusunu 100 düğümlü bir sahne üzerinde çalıştırır
ve sonucu `bench/results/` altına CSV olarak yazar.

```bash
python3 bench/harness/run.py --exp e1 --reps 5      # düzenleme → tel üzerinde kare
python3 bench/harness/run.py --exp e2               # canlı ↔ bake yakınsaması
python3 bench/harness/run.py --exp e3               # tam anlık görüntü vs delta
python3 bench/harness/run.py --exp e5 --nodes 20 --detail 3   # LOD kazancı
python3 bench/harness/run.py --exp e4 --minutes 30   # soak (uzun: varsayılan 30 dk)
```

`--exp all`, E1 ve E3'ü koşar; soak 30 dakika sürdüğü için **asla** `all` içinde
değildir. Blender yoksa harness `skip` (çıkış 3) verir.

## Ne ölçülüyor (ve ne ölçülmüyor)

**E1 — düzenleme → tel üzerinde kare.** Sunucu, 20 Hz'de bir prob nesnesini
hareket ettirir ve her mutasyonu `CLOCK_MONOTONIC` ile damgalar. İstemci de
gelen her `TRANSFORM`'u aynı saatle damgalar; ikisi Linux'ta sistem geneli
olduğu için doğrudan karşılaştırılabilir. Gecikme, **her mutasyonun değerinin
ilk kez görüldüğü an** olarak tanımlanır: bir düzenleme, ACK gelene kadar birkaç
kez yeniden gönderilebilir; mükerrer kareleri saymak dağılımı şişirirdi.

Ölçüm üç parçaya ayrılır: `server_ms` (algılama + kodlama + kuyruk),
`transport_ms` (soket → istemci) ve bunların toplamı olan uçtan uca `p50_ms`.
Ayrıca PING/PONG `rtt_ms` raporlanır.

Kapsam **dışında** olanlar: istemci çizimi (Godot'un kare süresi), GPU, ağ
gecikmesi (loopback), birden çok istemci. Yani bu sayı "düzenleme Godot'ta
görünene kadar" değil, "düzenleme telde ne zaman hazır" sorusunun cevabıdır.

**E2 — canlı ↔ bake yakınsaması.** Tek bir Blender oturumunda, istemci/sunucu
olmadan: canlı yolun ürettiği kesme listesi ve örneklenmiş klipler, bake'in
glTF çıktısıyla karşılaştırılır. Kesme listesi birebir aynı olmalı (frame, zaman,
kamera kimliği, ad); pozlar ise **glTF anahtar zamanlarında** karşılaştırılır —
dışa aktarıcı gereksiz anahtarları atıyor (96 örnek → 55), anahtarlar arasında
karşılaştırmak "aynı hareket mi" sorusunu değil interpolasyon stratejisini
(lerp/slerp, Euler/kuaterniyon) ölçerdi. Tolerans baştan ilan edilir: float32
saklama gürültüsü (1e-5 m/ölçek, 0.01°). Dönüş farkı, `2·acos(dot)` yerine
toplam/fark normlarından hesaplanır: `acos` 1'e yakın yerde sonsuz dik olduğu
için float32 yuvarlamasını görünürde 0.3°'lik bir sapmaya çeviriyordu.

**E3 — tam anlık görüntü vs delta.** Bağlantıdan sonraki ilk patlama (tam
durum) ile, tek nesne hareket ederken geçen pencerenin baytları karşılaştırılır.
`WELCOME` bir **başlangıç** işaretidir (bkz. `docs/protocol.md` §3.3), bu yüzden
anlık görüntü boyutu "akış 150 ms sustuğunda" ölçülür. `ratio`, her düzenlemede
tüm sahneyi yeniden gönderme politikasına göre kazançtır — agresif bir tabandır;
asıl anlamlı sayı `delta_bytes_per_edit`.

**E5 — LOD kazancı.** Her mesh için indirgenmiş seviye istenir ve aynı düğümün
tam çözünürlüklü `MESH_REPLACE`'iyle üçgen ve bayt olarak karşılaştırılır. Sahne
`--detail 3` ile üretilir (ikosfer başına 320 üçgen): sunucunun Decimate tabanı
256 üçgen olduğu için daha küçük mesh'ler "indirgenemez" boş yanıtı döner ve
bunlar **sayılır**, sessizce düşülmez.

**E4 — soak.** Blender sürecinin RSS'i, düğüm/çerçeve sayaçları ve **ortada bir
yeniden bağlanma**. Yeniden bağlanma özellikle önemli: istemci başına tutulan
tablolar (mesh/transform/klip gönderim damgaları) eskiden bağlantı kopunca
temizlenmiyordu.

## İlk ölçüm (tek makine, loopback, 100+2 düğüm)

| Deney | Ayar | Sonuç |
|---|---|---|
| E1 | 5 tekrar × 10 s, 20 Hz, ACK 50 ms | **p50 4.1 ms, p95 19.3 ms**, p99 52.4 ms, RTT 0.4 ms (n=969) |
| E1 | aynı, ACK her karede | p50 4.2 ms, **p95 52.7 ms**, p99 53.1 ms (n=970) |
| E2 | demo sahnesi, 4 kesme / 3 animasyon | kesme uyuşmazlığı **0**, konum/ölçek hatası **0**, dönüş **9.7×10⁻⁶°** (274 anahtar); bake **0.13 s** |
| E3 | 10 s, 10 Hz | anlık görüntü **202 KiB**, **68 B/düzenleme**, oran ~3.0×10³ |
| E5 | 20 mesh × 320 üçgen, tek LOD seviyesi (oran 0.35) | üçgen 6400 → 2240 (**−65 %**), bayt 538 → 189 KiB (**−64.9 %**), boş yanıt 0 |
| E4 | 60 s (doğrulama), 5 Hz | RSS 353.7 → 355.4 MB (**+1.7 MB**) |
| E4 | **30 dk**, 5 Hz, ortada 1 yeniden bağlanma | RSS 345.5 → 379.8 MB (**+34.3 MB**, eşik < 50 MB), 102 düğüm sabit, 16 589 çerçeve |

Kabul eşiği p95 ≤ 100 ms; ölçülen 19.3 ms. E3'teki pencere bütçesinin %62'si
`TRANSFORM`, %37'si `TIME_SYNC` (10 Hz sabit yük).

## Bilinen sınırlar ve açık sorular

- 30 dakikalık soak koşuldu (+34.3 MB) ama **log saklanmadı**: "istisna yok"
  ifadesi RSS/düğüm/çerçeve eğrilerinden çıkarıldı, süreç çıktısından değil.
  Sonraki koşuda `run.py` çıktısı dosyaya alınmalı.
- E5 tek bir LOD seviyesi ve tek bir oran (0.35) ölçüyor; çok seviyeli LOD
  gelecek çalışma olduğu için ölçülecek bir şey de yok. Histerezis nedeniyle
  oluşan geçiş sayısı (kabul ölçütündeki "geçiş sayısı sınırlı") istemci
  tarafında; bu harness istemci LOD yöneticisini çalıştırmıyor.
- E1'in kuyruğu (p99 ≈ 53 ms) bir mutasyon periyoduna denk geliyor ve ACK her
  karede gönderildiğinde p95 de aynı yere oturuyor. Mekanizma doğrulanmadı;
  aday açıklama, sunucunun okuma iş parçacığının artan ACK trafiğiyle aynı
  süreçte jitter üretmesi. Ölçmek için `--ack-interval` ve `BENCH_TICK`
  çıktısı hazır.
- Mutasyonlar 20 Hz'de tek bir prob nesnesinde yapılıyor; mesh yeniden
  gönderimi tetiklenmiyor (geometri değişmiyor). Mesh ağır senaryo ayrı bir
  deney olarak eklenmeli.

**E6 — alternatiflerle karşılaştırma** (`compare/run.py`, ayrı betik). Aynı düzenleme
dört yoldan Godot'a taşınır: Kanca canlı, glTF dışa aktarım, Godot'un `.blend` içe
aktarımı, Kanca bake. Sonuçlar `docs/olcum-sonuclari.md`'de, ham veri
`results/e6-alternatives.csv`'de.

## Dosyalar

```
bench/scene_bench.py            prosedürel benchmark sahnesi (N ikosfer + prob)
bench/harness/blender_server.py sunucu tarafı: KancaRuntime + mutasyon + damgalar
bench/harness/wire_client.py    protokol istemcisi: ACK, PING, kayıt
bench/harness/run.py            orkestratör: süreç, eşleştirme, CSV, özet
bench/results/*.csv             ölçüm çıktıları (sürümlenir)
```
