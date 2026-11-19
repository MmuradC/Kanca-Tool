# Kanca — Bitirme Projesi Tanım Dosyası

| | |
|---|---|
| **Proje Adı** | Kanca: Blender'dan Godot'a Sinematik Sahne Aktarımı için Artımlı ve LOD-Farkında Gerçek Zamanlı Senkronizasyon Mimarisi |
| **Öğrenci** | Muhammed Murad Chamaa |
| **Öğrenci No** | [doldurulacak] |
| **Bölüm** | [doldurulacak] |
| **Danışman** | [doldurulacak] |
| **Tarih** | 27 Ekim 2026 |
| **Tez Dili** | Türkçe |

> Bu belge, bitirme projesinin problemini, araştırma sorularını, kapsamını, yöntemini ve değerlendirme planını tanımlar. TÜBİTAK 2209-A başvuru formundan ayrı bir belgedir; 2209-A formu aynı içerikten türetilir.
>
> **Karar notu (5 Kasım 2026):** 2209-B için gereken sanayi ortağı, 3 Kasım go/no-go
> tarihine kadar sağlanamadı; programa **2209-A** ile başvuruluyor.
> `docs/2209-b-kontrol-listesi.md` ve `docs/sanayi-ortagi-brief.md` arşivdir;
> güncel plan `evrak/2209-a/kontrol-listesi.md` dosyasındadır.

---

## 1. Özet

Kanca, Blender'da kurgulanan sinematik ara sahnelerin (cutscene) Godot oyun motoruna **canlı ve artımlı** biçimde aktarılmasını sağlayan bir araçtır. Sanatçı Blender'da bir kamera, ışık veya animasyon anahtarını değiştirdiğinde, çalışan Godot sahnesi yeniden yüklenmeden güncellenir; "Bake" düğmesi ise aynı sahneyi standart glTF çıktısına dönüştürerek kalıcı ve deterministik bir teslim yolu sunar.

Proje, "ilk canlı Blender–Godot bağlantısı" iddiasında değildir. Bu alanda Meridian, Blender-Godot Pipeline, Simple Blender Pipeline, Blendot ve GodotFlow Pro gibi araçlar bulunmaktadır. Tezin katkısı; **kesme (shot) zamanlamasını protokol düzeyinde birinci sınıf veri olarak modelleyen**, **revizyon/ACK tabanlı delta senkronizasyonu** kullanan ve **LOD-farkında değişken akış** sunan bir mimarinin tasarımı, gerçeklemesi ve ölçülmesidir. Canlı yol ile bake yolunun kesme zamanlamasında birbirine yakınsadığı da ölçümlerle gösterilecektir.

**Anahtar kelimeler:** Blender, Godot, gerçek zamanlı senkronizasyon, cutscene, glTF, delta kodlama, LOD, oyun üretim hattı.

---

## 2. Problem ve Motivasyon

Godot ile çalışan oyun ekipleri, sinematik sahneleri genellikle Blender'da kurgular. Ancak her değişiklikte şu manuel döngü tekrarlanır:

1. Blender'da sahneyi dışa aktar (glTF/GLB).
2. Godot'un içe aktarma (import) işlemini bekle.
3. Sahneyi yeniden aç veya yeniden yükle.
4. Animasyonun zamanlamasını, kamera geçişlerini ve materyalleri yeniden kontrol et.
5. Kamera kesmelerini Godot tarafında elle yeniden kur.

Bu döngü, özellikle kamera kesmeleri ve NLA (Non-Linear Animation) şeritleri söz konusu olduğunda zaman alıcı ve hataya açıktır. Mevcut araçlar bu döngünün bir kısmını otomatikleştirir:

| Araç | Ne yapar | Bu proje açısından boşluk |
|---|---|---|
| Meridian | TCP üzerinden canlı mesh/kamera/ışık bağlantısı, tek tık dışa aktarma | Kesme/zaman semantiği ve delta/geri baskı protokolü yayımlanmış değil |
| Blender-Godot Pipeline | Hot-reload, collider/multimesh/materyal yapılandırması | Animasyon zaman çizelgesi ve kesme modeli birinci sınıf değil |
| Simple Blender Pipeline | Blender'da kaydet → Godot'ta güncelle | Sahne yeniden yükleme ve durum koruma ölçülmemiş |
| Blendot | Godot varlıklarını Blender'da düzenleme | Cutscene zamanlaması ve LOD akışı kapsam dışı |
| GodotFlow Pro | Tek tık dışa aktarma, animasyon bölme, collision | Canlı delta senkronizasyonu ve ölçülmüş LOD politikası yok |

**Problem cümlesi:** Blender'daki bir cutscene düzenlemesinin Godot'a yansıması, sahne yeniden yüklenmeden, kesme zamanlaması korunarak ve sınırlı bant genişliği içinde gerçekleşmemektedir. Mevcut çözümler bunu kısmen yapar; ancak hangi verinin ne kadar gecikmeyle, ne kadar bant genişliğiyle ve ne kadar zamanlama hatasıyla aktarıldığı sistematik olarak ölçülmemiştir.

**Motivasyon:** Küçük ve orta ölçekli oyun stüdyolarında sanatçı ile geliştirici arasındaki iterasyon süresini kısaltmak; cutscene'lerin Godot'ta yeniden kurulmasını gerektirmeden, Blender'ı tek doğruluk kaynağı olarak tutmak.

---

## 3. Amaç ve Araştırma Soruları

### 3.1 Amaç
Blender ile Godot arasında, cutscene'e özgü zaman semantiğini koruyan, artımlı ve ölçülebilir bir canlı senkronizasyon mimarisi tasarlamak; gerçeklemesini yapmak; canlı ve bake yollarını aynı ölçüm düzeneğinde karşılaştırmak.

### 3.2 Ana araştırma sorusu (ARQ)
> Blender'dan Godot'a sinematik sahne aktarımında; kesme-bazlı zamanlama semantiğini, revizyon-tabanlı delta senkronizasyonunu ve LOD-farkında değişken akışı tek bir hibrit protokolde birleştiren bir mimari, etkileşimli gecikme ve sınırlı bant genişliği altında, deterministik glTF "bake" çıktısıyla ölçülebilir biçimde tutarlı sonuç üretebilir mi?

### 3.3 Alt sorular
- **ARQ1 — Zaman doğruluğu:** NLA/action zamanlaması ve kamera kesme sınırları, canlı akışta ve bake çıktısında kaç kare hata ile yeniden üretilebiliyor?
- **ARQ2 — Verimlilik:** Revizyon-tabanlı delta ve birleştirme (coalescing), tam anlık görüntü akışına ve manuel glTF turuna göre gecikme, bayt ve güncelleme hızında ne kazandırıyor; sahne karmaşıklığıyla nasıl ölçekleniyor?
- **ARQ3 — Ölçeklenebilirlik:** İstemci talan LOD-varyant akışı (güncelleme hızı + 2 seviye mesh), LOD kapalıyken göre üçgen sayısı, kare süresi ve bant genişliğini hangi görsel hata sınırında azaltıyor?

### 3.4 Hipotez ve ön-kayıtlı eşikler
> **H1:** Loopback üzerinde, 30 Hz birleştirme ile çalışan bir Kanca protokolü; düzenleme→görünür gecikmede **p95 ≤ 100 ms**, 100 düğümlü sahnede tam anlık görüntüye göre **≥ 3× bayt azalması**, 30 s / 6 kesmeli bir sahnede **≤ 1 kare kesme hatası** ve LOD açıkken **≥ %20 üçgen** ile **≥ %25 bant genişliği** azalması sağlar.

Bu eşikler birer iddia değil, **ön-kayıtlı başarı ölçütüdür**. Deneysel sonuçlar eşiklerin altında veya üstünde kalırsa, tez ölçülen gerçek değerleri ve nedenlerini raporlar; hipotez bu haliyle sınanır.

---

## 4. Kapsam

### 4.1 MVP (teslim edilecek)
- Canlı senkronizasyon çekirdeği: transform, kamera, ışık, mesh (tam değişim), animasyon klipleri, kamera kesmeleri.
- Principled BSDF düz değerleriyle materyal köprüsü (base color, metallic, roughness, emission); düğüm başına tek materyal, doku yok.
- Revizyon/ACK tabanlı delta, birleştirme, yeniden bağlanma (`SCENE_RESET`).
- LOD: ekran-uzayı piksel yarıçapı + hysteresis, istemci talan tek indirgenmiş seviye (LOD1, Decimate). Çok seviyeli LOD gelecek çalışmadır.
- Bake: headless glTF + `cutscene.json` yan dosyası + Godot içe aktarma.
- Godot dock: Bağlan / Bake / LOD / durum; çalışan oyun penceresinde canlı önizleme.

### 4.2 Stretch (zaman kalırsa)
- Mesh bölge deltaları (vertex-region).
- Credit tabanlı geri baskı.
- JSON codec ile binary codec karşılaştırması.
- Editör sahnesi içinde canlı önizleme.

### 4.3 Gelecek çalışma
- GPU cloth köprüsü (alien-life MIT eklentisi üzerine, animasyon verisini bozmayan katman).
- Dokulu ve çok yuvalı materyaller (doku atlası, UV, Principled BSDF dışındaki node grafikleri).
- Çoklu take/dock yönetimi ve bileşen (component) sistemi.
- Çoklu kullanıcı / uzak makine senaryoları.

### 4.4 Kapsam dışı
Shader baking/prosedürel materyal, Geometry Nodes, triangle→quad (Quadify), Grover/kuantum optimizasyonu, Unity uyumluluğu, yeni bir bez çözücü, yeni bir oyun motoru.

**Gerekçe:** Tek geliştirici ve haftada 10-15 saatlik kapasiteyle, yukarıdaki maddelerin her biri ayrı bir tez konusudur. Kapsam, savunulabilir ve ölçülebilir bir çekirdeğe indirgenmiştir.

---

## 5. Yöntem ve Mimari

### 5.1 Hibrit yaklaşım
Kanca iki yolu birlikte sunar:

1. **Canlı yol:** Blender bir TCP sunucusu açar; Godot'taki `KancaRuntime` autoload istemcisi bağlanır. Değişen veri, revizyon numaralarına göre delta olarak gönderilir. Animasyon klipleri bir kez aktarılır, oynatma Godot'ta yerel yapılır; Blender yalnızca zaman otoritesidir.
2. **Bake yolu:** Aynı sahne, headless Blender ile glTF/GLB'ye ve `cutscene.json` yan dosyasına aktarılır. Godot import sonrası kesme listesi ve animasyon klipleri kalıcı olarak sahneye yerleşir.

Bu hibrit, tezin ölçülebilir iddiasını oluşturur: canlı yol hızlı iterasyon, bake yolu deterministik teslim sağlar; ikisinin kesme zamanlamasında yakınsaması gösterilir.

### 5.2 Bileşenler
```
Blender (sunucu)                         Godot (istemci)
┌─────────────────────────┐             ┌──────────────────────────┐
│ depsgraph / frame hooks │             │ KancaRuntime (autoload)  │
│ kirli küme + timer      │  TCP/binary │ registry + applier       │
│ snapshot + delta encode │ ──────────► │ director (klip + kesme)  │
│ anim / shots / LOD      │ ◄────────── │ lod_manager              │
│ bake (glTF + sidecar)   │   ACK/PING  │ dock (bağlan/bake/durum) │
└─────────────────────────┘             └──────────────────────────┘
```

- **Blender tarafı:** `depsgraph_update_post` yalnızca kirli küme işaretler; `bpy.app.timers` birleştirip serileştirir; `bpy` yalnızca ana thread'de çalışır. Ağ işlemleri ayrı thread'lerde yapılır.
- **Godot tarafı:** Kararlı `kanca_id` → düğüm eşlemesi; güncellemede düğüm yeniden oluşturulmaz. Animasyon `AnimationPlayer` ile yerel oynatılır; kamera kesmeleri önceden gelen shot listesinden uygulanır.
- **Protokol:** `u32 uzunluk | u16 opcode | u32 seq | payload` çerçevesi; el sıkışma, delta, ACK, zaman senkronizasyonu, LOD isteği, yeniden bağlanma.
- **LOD:** Ekran-uzayı piksel yarıçapı metriği; eşikler ve hysteresis; arka plan aktörleri daha seyrek güncellenir; mesh varyantı yalnızca istemci istediğinde gönderilir.
- **Bake:** `export_scene.gltf` (`GLB`, NLA tracks, kamera/ışık) + `cutscene.json`; Godot `EditorScenePostImport` ile shot listesi kurulur.

### 5.3 Neden bu mimari?
- Animasyonu her karede iskelet pozu olarak akıtmak, gecikmeyi animasyon kalitesine dönüştürür. Klip + yerel oynatma, bant genişliğini ve gecikmeyi ayırır.
- Delta'yı "son gönderilen"e değil "son ACK edilen" revizyona göre üretmek, paket kaybı ve geri baskı altında doğruluğu bedava sağlar.
- LOD'u "tüm varyantları gönder" değil "istemci istediğinde gönder" yapmak, ölçülebilir bir bant genişliği kazancı üretir.
- Bake yolunun korunması, canlı protokolünü deterministik bir referansa karşı sınanabilir kılar.

---

## 6. Değerlendirme Planı

### 6.1 Metrikler
| Metrik | Tanım |
|---|---|
| Uçtan uca gecikme | `t_görünür − t_düzenleme`; p50/p95, mesaj sınıfına göre |
| Bant genişliği | bayt/s, güncelleme başına bayt, mesh için bayt/vertex |
| Senkron hatası | Eşleşen zamanda dünya-konumu hatası (cm); kesme hatası (kare) |
| Güncelleme hızı | uygulanan güncelleme/s, birleştirilen/düşen sayısı |
| Godot kare süresi | `Performance.TIME_PROCESS`, 1% low |
| LOD kalitesi | Üçgen sayısı, kare süresi, silüet IoU (L0 vs Lx) |
| Bake süresi | buton→hazır sahne |
| İterasyon süresi | manuel glTF turu vs Bake vs canlı |
| Kararlılık | 30 dk soak: hata, RSS büyümesi, düğüm sızıntısı |

### 6.2 Deneyler
- **E1 — Karmaşıklık × mod:** 3 sahne (S: 10 düğüm/5k üçgen, M: 100/100k, L: 1000/1M) × {tam anlık görüntü, delta} × 30 Hz × 5 tekrar.
- **E2 — Canlı vs bake:** 30 s / 24 fps / 6 kesme / 3 NLA şerit × {canlı, bake} × 10 tekrar.
- **E3 — LOD:** M ve L × {kapalı, 2 seviye} × kamera yakın→uzak × 5 tekrar.
- **E4 — İterasyon maliyeti:** {manuel glTF turu, Bake, canlı} × 10 tekrar.

**İstatistik:** 5-10 tekrar, 2 s ısınma atılır; medyan + IQR; eşleştirilmiş bootstrap %95 güven aralığı; Wilcoxon ikincil. n=5'te t-testi kullanılmaz.

**Kontroller:** sabit FPS, vsync kapalı, 1280×720, aynı makine, aynı Blender örneği, sabit tohum. Loopback ve tek GPU ailesi, geçerlilik tehditleri bölümünde açıkça belirtilir.

---

## 7. İş-Zaman Çizelgesi

| Hafta | Tarih | Teslim | Kapı |
|---|---|---|---|
| 0 | 23-27 Eki | Tanım dosyası; danışman toplantısı; TTO/partner araştırması | **27 Eki 16:00 dosya** |
| 1 | 28 Eki-3 Kas | 2209-A form taslağı; repo iskeleti | **3 Kas go/no-go: sanayi ortağı yok → 2209-A** |
| 2 | 4-10 Kas | Form + ekler + imzalar; protokol codec + golden vektörler | Codec testleri yeşil |
| 3 | 11-17 Kas | **11 Kas başvuru**; Blender kirli küme/timer; Godot runtime | **M1: transform canlı** |
| 4 | 18-24 Kas | Kamera/ışık + tam mesh; revision/ACK | **M2: mesh canlı** |
| 5 | 25 Kas-1 Ara | Animasyon klipleri + shot listesi + time sync | **M3: 6 kesmeli sahne** |
| 6 | 2-8 Ara | LOD + Bake + sidecar | **M4: LOD + Bake** |
| 7 | 9-15 Ara | Dock, demo sahnesi, hata düzeltme; özellik dondurma | **M5: MVP tamam** |
| 8 | 16-22 Ara | Benchmark harness; E1 + E2; tez Bölüm 3-4 | **M6: ilk sayılar** |
| 9 | 23-29 Ara | E3 + E4; tez Bölüm 1-2 | **M7: sonuçlar** |
| 10 | 30 Ara-5 Oca | Sonuç tabloları/şekiller; tez Bölüm 5; tampon | Taslak %80 |
| 11 | 6-12 Oca | Tam tez taslağı; danışman revizyonu; demo videosu | Tam taslak |
| 12 | 13-15 Oca | Düzeltmeler, biçim, teslim, sunum provası | **Teslim** |

> Haftada 10-15 saatlik kapasite varsayılmıştır. İlk üç hafta belge ağırlıklıdır; yazılım 11 Kasım'dan sonra hızlanır. Sınav haftaları için 3-4 gün tampon ayrılmıştır.

---

## 8. Beklenen Çıktılar

1. **Açık kaynak Kanca eklentisi:** Blender add-on (Python) + Godot add-on (GDScript).
2. **Protokol şartnamesi:** Sürümlenmiş mesaj formatı ve test vektörleri.
3. **Benchmark paketi:** Sahne üreticileri, ölçüm harness'ı, CSV/şekil üretimi.
4. **Bitirme tezi:** Türkçe, 55-70 sayfa, ölçüm sonuçları ve tartışma.
5. **Demo:** 3 dakikalık video + çalışan demo sahnesi (Kenney/Quaternius CC0 varlıklar; Mixamo yalnızca yerel videoda).
6. **2209-A çıktıları:** Ölçüm paketi (harness, ham CSV, şekiller), Türkçe teknik
   dokümantasyon ve tag'li açık kaynak sürüm.

---

## 9. Riskler ve Kesme Sırası

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| 2209-A'da mezuniyet/kayıt penceresinin proje süresini kısıtlaması | Orta | Yüksek | İş paketlerini kayıt penceresine göre geriye planla (bkz. `evrak/2209-a/on-calisma-destek-ayrimi.md` §3); danışmandan K1 teyidi |
| Blender 5.2 API değişimi | Yüksek | Yüksek | Tüm `bpy` tek adaptörde; glTF parametrelerini çalışma anında doğrula |
| Godot 4.7 API değişimi | Orta | Yüksek | Adaptör katmanı; tam mesh değişimi yedek |
| Solo yük / hastalık | Orta | Yüksek | Hafta 7 özellik dondurma; tampon haftalar |
| Danışman kapsam baskısı | Yüksek | Orta | Kapsam dışı tablosu + "gelecek çalışma" listesi |
| Demo başarısızlığı | Orta | Yüksek | Kayıtlı video + replay trace |
| Zaman aşımı | Yüksek | Yüksek | Aşağıdaki kesme sırası |

**Kesme sırası (önce düşen):** (1) Cloth, (2) JSON codec/E5, (3) mesh bölge deltaları, (4) LOD 2 seviye → yalnızca güncelleme hızı LOD'u, (5) dock süslemesi, (6) reconnect resume → yalnızca `SCENE_RESET`, (7) çoklu take meta verisi.

**Asla kesilmeyecek:** revizyon/ACK doğruluğu, kesme zamanlaması ölçümü, bake yolu, benchmark harness.

---

## 10. Kaynakça

1. Khronos Group. *glTF 2.0 Specification*. https://www.khronos.org/gltf/
2. Blender Foundation. *Blender Python API — Dependency Graph, NLA, Application Handlers, Timers*. https://docs.blender.org/api/current/
3. Godot Engine. *Godot 4 Documentation — EditorPlugin, StreamPeerTCP, ArrayMesh, RenderingServer, Visibility Ranges*. https://docs.godotengine.org/
4. Meridian — Blender to Godot Pipeline. https://naxela.github.io/Meridian_Web/
5. michaeljared. *Blender-Godot Pipeline*. https://store.godotengine.org/asset/michael-jared/blender-godot-pipeline/
6. XelophCode. *Simple Blender Pipeline*. https://github.com/XelophCode/simple-blender-pipeline
7. *Blendot*. Godot Asset Library. https://godotengine.org/asset-library/asset/5504
8. *GodotFlow Pro*. Blender Extensions. https://extensions.blender.org/approval-queue/godotflow-pro/
9. Luebke, D. et al. *Level of Detail for 3D Graphics*. Morgan Kaufmann, 2003.
10. Müller, M. et al. "Position Based Dynamics." *Journal of Visual Communication and Image Representation*, 18(2), 2007.
11. Gregory, J. *Game Engine Architecture*, 3rd ed., CRC Press, 2018.
12. Wohlin, C. et al. *Experimentation in Software Engineering*. Springer, 2012.

---

## Ek A — Danışmana Sorulacaklar

1. Konu ve kapsam onayı; bu kapsamın bitirme tezi için yeterli/uygun olup olmadığı.
2. 2209-A'da mezuniyet tarihi ve kayıt penceresinin proje süresine etkisi (proje kaç aya planlanmalı?).
3. Bütçe kalemlerinin (teçhizat/hizmet alımı) 2209-A kapsamında uygunluğu.
4. Tez şablonu, dil, sayfa limiti, teslim tarihi ve değerlendirme ölçütleri.
5. Haftalık toplantı/rapor düzeni; demo ve ölçüm beklentisi.
6. Cloth/dokulu materyal gibi "gelecek çalışma" maddelerinin tezde nasıl sunulacağı.

## Ek B — Kısaltmalar

| Kısaltma | Açıklama |
|---|---|
| ARQ | Araştırma sorusu (Research Question) |
| NLA | Non-Linear Animation (Blender) |
| LOD | Level of Detail |
| glTF | GL Transmission Format |
| ACK | Acknowledgement (onay mesajı) |
| PBD | Position Based Dynamics |
| DCC | Digital Content Creation |
