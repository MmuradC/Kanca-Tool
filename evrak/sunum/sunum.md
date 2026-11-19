---
title: "Kanca"
subtitle: "Blender'dan Godot'a canlı cutscene aktarımı"
author: "Muhammed Murad Chamaa · 27 Ekim 2026 · Bitirme projesi durum sunumu"
lang: tr-TR
---

# Kanca

**Blender'da kurgula, Godot'ta çalışırken gör.**

Tek doğruluk kaynağı Blender; Godot sahnesi yeniden yüklenmeden güncellenir.
Canlı iterasyon + deterministik glTF bake, aynı protokolün iki çıkışı.

::: notes
Bu sunum bir ürün tanıtımı değil, bitirme projesinin durum ve plan sunumu.
İki dakikalık açılış: problemi, bugün çalışan prototipi ve önümüzdeki 12 haftanın
ölçüm planını anlatacağım. Vurgu, "canlı bağlantı yaptım" değil; "hangi veri ne
kadar gecikmeyle ve ne kadar hatayla gidiyor, ölçtüm" üzerinde olacak.
:::

# Sorun: her değişiklik tam bir tur

Bir cutscene'i Godot'ta görmek için bugün tekrarlanan döngü:

1. Blender'da dışa aktar (glTF/GLB)
2. Godot'un import işlemini bekle
3. Sahneyi yeniden yükle
4. Animasyon zamanlamasını ve kamera geçişlerini yeniden kur
5. Kamerayı, ışığı, materyali tekrar kontrol et

Kamera kesmeleri ve NLA şeritleri bu döngüde **elle yeniden kurulur**.
Sanatçı ile geliştirici arasındaki geri bildirim dakikalara değil, turlara bağlıdır.

::: notes
Buradaki kritik nokta sadece süre değil: her turda Godot tarafında yapılan elle
düzeltmeler bir sonraki import'ta kaybolur. Yani iterasyon hem yavaş hem de
kayıp üretiyor. Mevcut araçlar (Meridian, Blender-Godot Pipeline, Simple Blender
Pipeline, GodotFlow Pro) bu döngünün bir kısmını otomatikleştiriyor; hiçbiri
kesme zamanlamasını protokol verisi olarak taşımıyor.
:::

# Kanca ne yapıyor?

**Canlı yol**

- Blender bir TCP sunucusu açar; Godot'taki `KancaRuntime` istemcisi bağlanır.
- Yalnızca değişen düğümler, düğüm başına revizyon numarasıyla gönderilir.
- Animasyon klipleri bir kez aktarılır; oynatma Godot'ta yereldir.

**Bake yolu**

- Aynı sahne headless Blender ile GLB + `cutscene.json` olarak dışa aktarılır.
- Godot import'u kesme listesini ve klipleri kalıcı olarak kurar.

İki yol aynı sahne modelini ve aynı zaman semantiğini paylaşır.

::: notes
Hibrit yaklaşımın tez açısından önemi: canlı yol hızlı iterasyonu, bake yolu
deterministik teslimi temsil ediyor. Tezin ölçülebilir iddiası bu ikisinin
kesme zamanlamasında birbirine yakınsadığını göstermek. Yani "canlı önizleme
güzel" demek yetmiyor; aynı sahnenin bake çıktısıyla aynı karede aynı kamerayı
seçtiğini göstermem gerekiyor.
:::

# Canlı önizleme

![Godot 4.7 Forward+, 1920×1080. HUD: bağlantı, FPS, gecikme, düğüm ve LOD sayacı.](../gorseller/02-godot-canli-onizleme.png){height=4.6in}

::: notes
Bu kare uygulamanın kendi içinden alındı: Godot viewport'u `frame_post_draw`
sonrasında okuyup PNG'ye yazıyor. Yani ekran görüntüsü değil, motorun çizdiği
gerçek kare. HUD'da görünen sayaçlar protokolün canlı istatistikleri; sunumda
bunları büyüterek göstereceğim.
:::

# Serbest inceleme

![`C` ile inceleme kamerası · sol tuş yörünge · sağ tuş/kaydırma pan · tekerlek zoom · `F` çerçevele](../gorseller/03-godot-serbest-bakis.png){height=4.6in}

::: notes
Bu kamera tezin bir parçası değil, doğrulama aracı: sanatçı Godot tarafında
modeli döndürüp Blender'dakiyle karşılaştırabilsin diye eklendi. Aynı zamanda
normallerin ve sarım yönünün doğru olduğunu gözle kontrol etmenin en hızlı yolu.
:::

# Kanca Studio

![Tek pencereden: sunucuyu başlat · Godot önizlemesini aç · bake al · hepsini durdur.](../gorseller/04-kanca-studio.png){height=4.6in}

::: notes
Bu, çekirdeğin etrafındaki operasyon kabuğu. Blender'ı headless başlatıyor,
port açılınca Godot'u bağlıyor, çıktıyı tek günlükte topluyor. Tezin katkısı
değil; demo ve ölçüm harness'ının tek komutla çalışmasını sağlayan altyapı.
Qt'nin offscreen platformunda `grab()` ile alındığı için ekran görüntüsü değil,
arayüzün gerçek çizimi.
:::

# Mimari

![](../gorseller/05-mimari.png){height=5.25in}

::: notes
Solda Blender: `bpy` yalnızca ana thread'de çalışır; depsgraph ve frame
hook'ları sadece "kirli" işaretler, `bpy.app.timers` 30 Hz'te birleştirip
serileştirir, iki thread'li sunucu yazar/okur. Sağda Godot: autoload runtime,
codec, registry, applier, director ve LOD yöneticisi. Ortada tel protokolü:
küçük-endian çerçeve, düğüm başına revizyon, ACK ve iki öncelik sınıfı.
:::

# Tel protokolü: neden kendi protokolü?

- **Taşıma:** TCP, loopback, `TCP_NODELAY` — sıra korunur, gecikme düşük.
- **Çerçeve:** `u32 uzunluk | u16 opcode | u32 seq | payload` (küçük-endian).
- **Kimlik:** kararlı `kanca_id`; Godot tarafında `NodePath`'e eşlenir.
- **Doğruluk:** her düğüm `(node_id, kind)` başına `revision` taşır; istemci `ACK` verir.
- **Sınıflar:** control (asla düşmez) / bulk (sınırlı kuyruk, son kazanır).
- **Sürümleme:** Python ve GDScript codec'leri aynı 24 golden vektörle sınanır.

::: notes
Neden hazır bir format değil? glTF bir dosya formatı; canlı akışta revizyon,
ACK, yeniden bağlanma ve geri baskı semantiği yok. WebSocket/JSON daha kolay
olurdu ama mesh payload'unda bayt maliyeti ve kare başına ayırma maliyeti
yüksek. Binary çerçeve, iki dilde bayt-bayt aynı codec ile doğrulanabiliyor.
24 vektörün hepsi `protocol/golden/vectors.json` içinde ve testlerde iki tarafta
da koşuyor.
:::

# El sıkışma ve kararlı durum

![](../gorseller/06-el-sikisma.png){height=5.25in}

::: notes
Sıralama önemli: HELLO ile istemci son gördüğü `generation`'ı bildirir; sunucu
aynı oturumsa delta, değilse `SCENE_RESET` + tam durum gönderir. İlk tam durumdan
sonra yalnızca ACK edilmemiş revizyonlar gider. TIME_SYNC 10 Hz, PING 1 Hz.
LOD isteği istemciden gelir; sunucu üretemiyorsa boş varyant döner.
:::

# Delta doğruluğu: "son gönderilen" değil, "son ACK edilen"

- Sunucu her düğüm için **son ACK edilen revizyonu** tutar.
- Yeni revizyon, ACK'lenmemiş revizyonun üzerine yazılır (coalescing).
- ACK gelmezse aynı revizyon bir sonraki turda yeniden gider.
- Bağlantı koparsa `last_generation` ile tam durum yeniden kurulur.

Böylece paket kaybı, geri baskı ve yeniden bağlanma aynı kuralla çözülür:
**istemci neyi aldığını söyler, sunucu ona göre fark üretir.**

::: notes
Bu, tezin en savunulabilir mühendislik kararı. "Son gönderilene göre delta"
yaklaşımı, paket düştüğünde sessizce kalıcı sapma üretir; testte bunu
gösterebiliyorum. ACK tabanlı yaklaşımda ise düşen mesaj bir sonraki turda
kendiliğinden telafi edilir. Ayrıca aynı revizyonun tekrar uygulanması
idempotent olduğu için yeniden gönderim zararsız.
:::

# Zamanlama ve kamera kesmeleri

- Action/NLA f-curve'ları FPS'te **bir kez** örneklenir, `CLIP` olarak gider.
- Godot klibi yerel oynatır; ağ gecikmesi animasyon kalitesine dönüşmez.
- `TIME_SYNC` 10 Hz: 40 ms üzeri hatada sert `seek`, altında %20 yumuşak düzeltme.
- Blender timeline marker'ları → `SHOTS` → Godot'ta `Camera3D.current`.
- Kesme sınırı bir kare bile kayarsa görünür; bu yüzden ölçümün merkezinde.

::: notes
Animasyonu her karede ağdan göndermek yerine bir kez gönderip yerelde oynatmak,
gecikmeyi "animasyon kalitesi" olmaktan çıkarıyor. Sunucu yalnızca zaman
otoritesi. Kesme listesi ayrı bir mesaj (`SHOTS`) çünkü tezin iddiası tam da bu
verinin birinci sınıf olması: kesme adı, frame, time_s ve kamera kimliği.
:::

# LOD: gerekeni iste

![](../gorseller/07-lod-histerezis.png){height=5.25in}

::: notes
LOD kararı istemcide: dünya yarıçapı AABB'den, ekran-uzayı yarıçapı viewport
yüksekliği ve FOV ile hesaplanıyor. Tek eşik 200 px; histerezis 0.85/1.15 ile
170/230 px'e açılıyor, arada seviye değişmiyor. 150 ms bekleme, kamera sınırda
gezerken istek fırtınasını engelliyor. Sunucu Decimate ile tek alt seviye
üretiyor; 256 üçgenin altında anlamlı olmadığı için boş varyant dönüyor ve
istemci LOD0'da kalıyor.
:::

# Bake: aynı sahne, kalıcı çıktı

```bash
blender -b sahne.blend -P blender_addon/kanca/bake.py -- --out demo/bake
```

- `scene.glb`: GLB, NLA şeritleri, kameralar, ışıklar (`export_apply`, `export_yup`).
- `cutscene.json`: kesme listesi, klip manifestosu, sürüm ve üretici bilgisi.
- Godot `EditorScenePostImport`: sidecar'ı okur, `KancaBakedPlayer` düğümünü kurar.

Canlı yol ile bake yolu **aynı sahne modelinden** üretilir; kesme zamanlaması
aynı ölçüm düzeneğinde karşılaştırılır.

::: notes
Bake'in deterministik olması tezin "kalıcı teslim" ayağı. Sidecar'ı glTF'e
gömmek yerine ayrı dosya tutmak, hem insan tarafından okunabilir hem de
sürümlenebilir olmasını sağlıyor. Import tarafında `EditorScenePostImport`
kullanmak, oyun kodunda tek satır değişiklik gerektirmiyor.
:::

# Görsel doğruluk: normaller ve sarım

![Blender'ın **köşe (split) normalleri** korunur; üçgen sarımı Godot'un saat yönüne çevrilir. Düz gölgeli küp 24 ayrı köşe olarak gider.](../gorseller/01-blender-sahnesi.png){height=4.6in}

::: notes
Bu, projede karşılaştığımız en somut hata sınıfıydı: mesh doğru görünmüyordu
çünkü köşe normalleri ortalanıyordu. Çözüm, `(vertex_index, normal)` çiftine
göre kaynak yapmak ve sarım yönünü çevirmek. Regresyon testi de bunu ölçüyor:
düz küp 24 köşeye ayrılmalı, yumuşak modelde köşe sayısı üçgen sayısından az
kalmalı. Soldaki kare Blender'ın kendi EEVEE render'ı; referans görüntü olarak
kullanılıyor.
:::

# Bugün çalışanlar

| Alan | Durum |
|---|---|
| Codec | Python ve GDScript, 24 golden vektörde bayt-bayt aynı |
| Canlı sahne | Transform, mesh, ışık, kamera, materyal, klip, kesme listesi |
| Delta | Revizyon + ACK; yalnızca ACK edilmemiş revizyon |
| Zaman | 10 Hz TIME_SYNC, PING/PONG, 40 ms eşikli düzeltme |
| LOD | Piksel yarıçapı + histerezis + boş varyant |
| Bake | GLB + `cutscene.json` + Godot post-import |
| Testler | Codec, headless Blender, canlı sunucu ↔ Godot turu |

Ölçüm harness'ı ve tez yazımı sıradaki adım.

::: notes
Bu tablo README'deki durum tablosunun özeti. Dürüst olmak gerekirse eksik olan
kısım ölçüm: elimizde çalışan bir sistem var ama henüz E1-E4 deneylerinin
sayıları yok. Sunumun geri kalanı bu boşluğu nasıl dolduracağımızla ilgili.
:::

# Araştırma sorusu

> Blender'dan Godot'a sinematik sahne aktarımında; kesme-bazlı zamanlama
> semantiğini, revizyon-tabanlı delta senkronizasyonunu ve LOD-farkında değişken
> akışı tek bir hibrit protokolde birleştiren bir mimari, etkileşimli gecikme ve
> sınırlı bant genişliği altında, deterministik glTF bake çıktısıyla ölçülebilir
> biçimde tutarlı sonuç üretebilir mi?

- **ARQ1 — Zaman doğruluğu:** kesme ve NLA sınırları kaç kare hata ile yeniden üretiliyor?
- **ARQ2 — Verimlilik:** delta + birleştirme, tam anlık görüntüye göre ne kazandırıyor?
- **ARQ3 — Ölçeklenebilirlik:** LOD, hangi görsel hata sınırında üçgen ve baytı azaltıyor?

::: notes
Üç alt soru, üç ayrı deneye karşılık geliyor: E2 zaman doğruluğu, E1 verimlilik,
E3 LOD. E4 ise iterasyon maliyeti: manuel glTF turu, bake ve canlı yolun
duvar saati süresi. Savunmada en kolay anlatılacak deney E4 olacak.
:::

# Hipotez ve ön-kayıtlı eşikler

| Ölçüt | Hedef |
|---|---|
| Düzenleme → görünür gecikme (p95) | ≤ 100 ms |
| 100 düğümlü sahnede bayt azalması | ≥ 3× |
| 30 s / 6 kesmeli sahnede kesme hatası | ≤ 1 kare |
| LOD ile üçgen azalması | ≥ %20 |
| LOD ile bant genişliği azalması | ≥ %25 |

Eşikler iddia değil, **ön-kayıtlı başarı ölçütü**. Tutmazsa ölçülen değer ve nedeni raporlanır.

::: notes
Eşikleri şimdi yazıyorum ki sonuçlara göre hareket ettirmeyeyim. Bu, tezin
yöntem bölümünde açıkça yer alacak. Özellikle 3× bayt azalması iddialı; 100
düğümlü sahnede tam anlık görüntünün ne kadarının gerçekten değiştiğine bağlı.
Tutmazsa bunu başarısızlık değil, ölçüm sonucu olarak yazacağım.
:::

# Değerlendirme planı

| Deney | Karşılaştırma | Ölçüm |
|---|---|---|
| **E1** | tam anlık görüntü ↔ delta, 3 sahne boyutu | gecikme, bayt, düşen mesaj |
| **E2** | canlı ↔ bake, 30 s / 6 kesme | kesme hatası (kare), poz hatası (cm) |
| **E3** | LOD kapalı ↔ açık, M ve L sahneler | üçgen, kare süresi, bayt, IoU |
| **E4** | manuel tur ↔ bake ↔ canlı | duvar saati süresi |

5-10 tekrar, 2 s ısınma atılır; medyan + IQR, eşleştirilmiş bootstrap %95 GA.

::: notes
Tek kişi ve haftada 10-15 saatle ancak bu kadarını yapabilirim; bu yüzden
deneyleri küçülttüm ama istatistiksel olarak savunulabilir tuttum. n=5'te
t-testi kullanmayacağım. Tüm CSV'ler tek şemada: run_id, mono_us, source, event,
class, node_id, bytes, seq. Bu şema tez ekinde de olacak.
:::

# Takvim ve kilometre taşları

| Hafta | Tarih | Kilometre taşı |
|---|---|---|
| 0 | 23-27 Eki | Tanım dosyası, danışman toplantısı |
| 1 | 28 Eki-3 Kas | 2209 formu, partner go/no-go |
| 3 | 11-17 Kas | **Başvuru** · M1: transform canlı |
| 4-5 | 18 Kas-1 Ara | M2: mesh canlı · M3: 6 kesmeli sahne |
| 6-7 | 2-15 Ara | M4: LOD + bake · M5: MVP dondurma |
| 8-9 | 16-29 Ara | E1-E4 · ilk sonuç tabloları |
| 10-12 | 30 Ara-15 Oca | Tez taslağı, revizyon, teslim |

::: notes
Kritik eşik 3 Kasım: sanayi ortağı imza niyeti yoksa 2209-A'ya geçiyoruz.
Yazılım tarafında 15 Aralık'ta özellik dondurma var; sonrasında yalnızca hata
düzeltme ve ölçüm. Tez yazımı Cuma bloklarında, kod yazmadan ilerliyor.
:::

# 2209-B / 2209-A durumu

- **2209-B:** sanayi ortağı ve sanayi danışmanı zorunlu; 3 Kasım'a kadar imza niyeti.
- **2209-A:** sanayi ortağı yok; aynı son tarih, 12.000 TL, 12 ay.
- Son başvuru **11 Kasım 2026, 17:30**; e-imza penceresi **16-23 Kasım**.
- Aynı dönemde 2209-A ve 2209-B birlikte başvurulamıyor.
- Değerlendirme: bilimsel nitelik %35, yöntem %25, proje yönetimi %20, yaygın etki %20.

Karar: **3 Kasım**'da partner durumuna göre tek program seçilecek.

::: notes
2209-A'ya geçiş bir geri çekilme değil; sanayi ortağı bulunamazsa aynı araştırma
sorusuyla, aynı takvimle devam etmek anlamına geliyor. Formun bölümleri
neredeyse aynı; fark sanayi odaklı çıktılar ve bütçe kalemleri. Bu kararı
danışmanla 27 Ekim toplantısında netleştirmek istiyorum.
:::

# Riskler ve kesme sırası

| Risk | Önlem |
|---|---|
| Sanayi ortağı bulunamaması | 3 Kasım go/no-go, 2209-A'ya geçiş |
| Blender/Godot API değişimi | Tüm `bpy` tek modülde; günlük smoke |
| Solo yük, hastalık | 15 Aralık'ta özellik dondurma, tampon hafta |
| Demo başarısızlığı | Kayıtlı video + replay trace |

**Kesme sırası:** cloth → JSON codec → bölge deltaları → ikinci LOD seviyesi → dock süslemesi.
**Asla kesilmez:** revizyon/ACK doğruluğu, kesme ölçümü, bake yolu, harness.

::: notes
Kesme sırasını şimdi yazmak, savunmada "neden bunu yapmadınız" sorusuna cevap
veriyor. Cloth zaten gelecek çalışma; çalışan bir simülasyon iddiam yok,
yalnızca arayüz taslağı var. Asla kesilmeyecekler listesi ise tezin omurgası.
:::

# Danışmana sorular

1. Konu ve kapsam onayı; tek indirgenmiş LOD seviyesi yeterli mi?
2. 2209-B sanayi ortağı süreci: TTO mu, bölüm mü yönlendirmeli?
3. Tez şablonu, dil ve sayfa beklentisi; değerlendirme ölçütleri.
4. Haftalık ilerleme raporu formatı ve sıklığı.
5. Cloth ve dokulu materyalin "gelecek çalışma" olarak sunumu uygun mu?

::: notes
Bu soruların cevaplarını toplantı sonrası not edip tanım dosyasına işleyeceğim.
Özellikle 1 ve 2 kritik: kapsamı danışman onaylamadan 2209 formunu
dondurmak istemiyorum.
:::

# Teşekkürler

**Demo:** `python3 app/kanca_studio.py` → *Canlı önizlemeyi başlat*

Kod, protokol şartnamesi ve testler: `Kanca-Tool` deposu.

::: notes
Toplantıda 3 dakikalık canlı demo planlıyorum: Studio'yu aç, sunucuyu başlat,
Godot'ta kamerayı döndür, Blender'da ışığı değiştir, kesmeyi oynat, bake al.
Demo başarısız olursa diye kayıtlı bir video ve replay trace yedeği var.
:::
