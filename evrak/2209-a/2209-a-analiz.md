# TÜBİTAK 2209-A — Kanca için program analizi ve başvuru taslağı

> **Durum:** çalışma belgesi. **5 Kasım 2026'da S2 kapsamına (3 ay, İP1+İP2) göre
> revize edildi.** TYBS'ye yapıştırılacak metinler taslaktır; danışman onayı ve resmî
> çağrı metniyle son hâli verilecektir.
>
> **Kaynaklar:** 2209-A 2026 Yılı Çağrı Duyurusu ve *2209-A Başvuru İçeriği
> Bilgi Notu* (TÜBİTAK, Ekim 2026). Bağlantılar §10'da.

---

## 1. Kısa karar

Kanca, 2209-A için uygundur: yazılım araştırması, tek öğrenci, danışman
desteğiyle yürütülebilir, sanayi ortağı gerektirmez. Ancak iki takvim sorunu
vardır ve ikisi de danışmanla netleştirilmeden form dondurulmamalıdır:

1. **Mezuniyet ve kayıt koşulu.** 2209-A, başvuru sırasında ve proje boyunca
   ön lisans/lisans programına kayıtlı olmayı şart koşar. Tez 15 Ocak 2027'de
   teslim edilirse, destek sonuçlandığında (tipiki olarak başvurudan aylar
   sonra) öğrenci mezun olmuş olabilir. Bu durumda proje yürütücülüğü
   düşebilir.
2. **Geriye dönük finansman yasağı (örtük).** Destek, başvurudan önce
   tamamlanmış işi finanse edemez. Tez çekirdeği Ocak 2027'de bitecekse,
   2209-A projesi "tezin aynısı" değil, **tez sonrası ölçekleme ve
   değerlendirme** olarak kurgulanmalıdır.

Birinci sorun **K1 olarak cevaplandı: mezuniyet Şubat 2027** — bu nedenle kapsam
küçültüldü. Bu belgede iki seçenek sunulmuştur (§5). **Seçilen: Seçenek B, S2
kapsamıyla** — mevcut prototip "ön çalışma" olarak sunulur; destek, ölçüm
altyapısının kurulması ve E1/E2 deneylerinin yürütülmesi için istenir.
Sağlamlaştırma (İP4) ve paketleme (İP5), mezuniyet tarihi nedeniyle bu dönemin
kapsamı dışındadır ve metinde açıkça öyle yazılır.

**Kanıt ve plan:** "bugün var olan / destek döneminde yapılacak" ayrımı ve kayıt
penceresine göre takvim [`on-calisma-destek-ayrimi.md`](on-calisma-destek-ayrimi.md)
dosyasında; 11 Kasım'a kadar olan günlük plan [`kontrol-listesi.md`](kontrol-listesi.md)
dosyasındadır.

---

## 2. 2026 çağrısının doğrulanmış koşulları

| Konu | 2026 kuralı |
|---|---|
| Başvuru penceresi | 7 Ekim – **11 Kasım 2026, 17.30** |
| Danışman onayı | Başvuru ile birlikte, 11 Kasım'a kadar |
| Kurum yetkilisi e-imzası | **16 – 23 Kasım 2026** |
| Destek üst sınırı | **12.000 TL** |
| Süre | En fazla **12 ay**; destek kararından sonra en geç 1 yıl içinde tamamlanmalı |
| Ekip | 1 yürütücü + en fazla 4 ortak + 1 akademik danışman |
| Danışman yükü | Aynı dönemde en fazla **5** 2209-A projesi |
| Sanayi ortağı | **Gerekmez** (2209-B'den temel fark) |
| Başvuru yeri | Yalnızca **TYBS** (`tybsng.tubitak.gov.tr`), çevrim içi |
| Form | Sistemde otomatik oluşur; ayrı dosya yüklenmez |
| Transkript | Çağrı metninden teyit edilecek; ARBİS ve öğrenci belgesi hazır tutulmalı |
| Aynı dönem 2209-B | **Birlikte başvurulamaz**; tek projede yer alınabilir |
| Değerlendirme | Bilimsel nitelik %35 · Yöntem %25 · Proje yönetimi %20 · Yaygın etki %20 |

**Uygun giderler:** makine/teçhizat, sarf malzeme, seyahat, hizmet alımı.
**Kapsam dışı:** kongre/konferans katılımı, yayın/patent, konaklama,
gündelik/yeme-içme. IBAN yürütücü öğrenciye ait olmalıdır.

**2026'ya özgü ek belge:** şartlı kabul aşamasında *Üretken Yapay Zekâ
Kaynakça Taahhütnamesi* isteniyor (üniversite duyurularında bildirildi).
Metin üretiminde yapay zekâ kullanıldıysa beyan edilmelidir; kaynakça
uydurulmamalıdır.

---

## 3. 2209-A ile 2209-B arasındaki fark

| | 2209-A | 2209-B |
|---|---|---|
| Sanayi ortağı | Yok | Zorunlu (uygun firma + sanayi danışmanı) |
| Sanayi onay yazısı | Yok | Zorunlu, imzalı-kaşeli |
| Destek | 12.000 TL | 16.000 TL (2026) |
| Odak | Araştırma sorusu ve bilimsel yöntem | Sanayi odaklı çıktı ve uygulama |
| Değerlendirme | Aynı dört ölçüt | Aynı dört ölçüt + sanayi boyutu |
| Başvuru | TYBS | TYBS + ekler |

Kanca için pratik sonuç: sanayi ortağı bulunamazsa 2209-A, bilimsel içerik
açısından kayıp üretmez; yalnızca "sanayi odaklı çıktı" bölümü yerine
"yaygın etki" bölümü güçlendirilir.

---

## 4. Başvuru içeriğinin zorunlu yapısı

Bilgi Notu'ndaki sıra ve alt sınırlar aynen korunmalıdır:

| Bölüm | Kural |
|---|---|
| Özet | **25–450 kelime**; (1) bilimsel nitelik, (2) yöntem, (3) proje yönetimi, (4) yaygın etkiyi kapsar; en son yazılır |
| 1.1 Konunun önemi ve bilimsel niteliği | **En az 350 karakter**; literatüre atıf, araştırma sorusu/hipotez |
| 1.2 Amaç ve hedefler | **En az 350 karakter**; ölçülebilir, gerçekçi |
| 2. Yöntem | **En az 350 karakter**; tasarım, değişkenler, istatistik, ön çalışma |
| 3.1 Çalışma takvimi | En az 1 iş adımı; süre ≤ 12 ay; başarı ölçütleri toplamı **100** |
| 3.2 Risk yönetimi | Risk + B planı tablosu |
| 3.3 Araştırma olanakları | Kurumdaki altyapı/ekipman |
| 4. Yaygın etki | Ölçülebilir, gerçekçi çıktılar |
| 5. Diğer | Yalnızca değerlendirmeye katkı sağlayacak ekler |
| 6. Ekler | Ölçek, anket vb. |
| Kaynakça | TÜBİTAK bibliyografik kuralları; DOI zorunlu |

**Yasak iş adımları:** literatür taraması, sonuç raporu hazırlama, sonuçların
paylaşımı ve malzeme alımı ayrı iş adımı olarak gösterilemez. Bunlar ilgili
iş paketlerinin içine gömülmelidir.

---

## 5. İki proje kurgusu

### Seçenek A — "Tezle eşzamanlı"

Amaç: tezin kendisini finanse etmek. Avantaj: metin hazır, kapsam net.
Dezavantaj: destek kararı verildiğinde iş büyük ölçüde bitmiş olacak; ayrıca
mezuniyet sonrası yürütücülük riski var. **Önerilmez.**

### Seçenek B — "Tez sonrası ölçekleme" — **seçildi (S2: 3 aylık ölçüm paketi)**

Amaç: Tez kapsamında geliştirilen prototipi, destekli dönemde **ölçekli olarak
değerlendirmek** — ölçüm altyapısını kurmak ve iki temel deneyi (E1, E2) yürütmek.
Tez, ön çalışma olarak sunulur; destek henüz var olmayan işi finanse eder.

**Geriye dönük finansman itirazına karşı kanıt:** `on-calisma-destek-ayrimi.md` §2 —
`bench/` dizini, ölçüm harness'ı, üç ölçek sahnesi, hiçbir CSV ve hiçbir ölçüm sonucu
bugün depoda **yoktur**.

**Takvim kuralı (kayıt koşulu).** 2209-A, proje süresi boyunca öğrenci kaydının
sürmesini şart koşar; çağrının izin verdiği 12 ay, kayıt penceresinden uzun olamaz.
Bu nedenle iş paketleri mezuniyet tarihine göre **geriye** planlanır:
`proje_süresi ≤ min(12 ay, mezuniyet − destek başlangıcı − 1 ay tampon)`.

**K1 teyidi (5 Kasım 2026):** Mezuniyet **Şubat 2027**. Altı aylık kurgu bu tarihe
sığmadığı için **Senaryo S2** seçildi: kapsam İP1 + İP2'ye indirildi, süre **3 ay**,
başarı ölçütleri 100'e yeniden dağıtıldı. Mezuniyet kayarsa İP3–İP5 geri eklenebilir
(senaryo tablosu: `on-calisma-destek-ayrimi.md` §3).

**Kapsam sınırı (metinde açıkça yazılır):** LOD kalite ölçümü (E3), iterasyon maliyeti
(E4), 30 dakikalık soak ve hata enjeksiyonu, tag'li paketleme ve demo videosu bu destek
döneminin **dışındadır**; tez ve gelecek çalışma olarak raporlanır. Üç aylık süreye
dürüst bir kapsam uyarlamasıdır — eksik bırakılan iş gizlenmez, sınırı yazılır.

**Proje başlığı (öneri):**

> Kanca: Blender–Godot Canlı Cutscene Senkronizasyon Protokolünün Ölçümlenmesi —
> Delta Akışı ve Kesme Zamanlaması Üzerine Deneysel Bir Değerlendirme

---

## 6. TYBS metin taslakları

### 6.1 Özet (25–450 kelime)

> Bu proje, Blender'da kurgulanan sinematik ara sahnelerin Godot oyun motoruna canlı ve
> artımlı aktarımını sağlayan Kanca protokolünün ölçümlenmesini amaçlar. Ön çalışmada
> çalışan bir prototip geliştirilmiştir: düğüm başına revizyon ve ACK tabanlı delta
> senkronizasyonu, kesme (shot) zamanlamasının protokol verisi olarak taşınması ve
> deterministik glTF bake. Protokol, 24 golden vektörle iki dilde (Python/GDScript)
> bayt düzeyinde doğrulanmıştır ve yedi süitli bir smoke paketiyle uçtan uca çalıştığı
> gösterilmiştir. Ancak mevcut kanıt tek bir demo sahnesiyle sınırlıdır; protokol farklı
> sahne karmaşıklıklarında gecikme, bant genişliği ve kesme zamanlaması açısından
> sistematik olarak ölçülmemiştir.
> Proje kapsamında (i) tek komutla çalışan bir ölçüm altyapısı ve üç sentetik sahne
> (10/100/1000 düğüm) geliştirilecek; (ii) E1 deneyinde tam anlık görüntü ile delta akışı
> gecikme (p50/p95), bayt/güncelleme ve birleştirilen güncelleme açısından
> karşılaştırılacak; (iii) E2 deneyinde canlı yol ile bake yolunun kesme zamanlamasında
> yakınsaması kare ve santimetre cinsinden ölçülecektir. Deneyler 5–10 tekrarlı,
> ön-kayıtlı eşiklerle ve eşleştirilmiş bootstrap güven aralıklarıyla yürütülecektir.
> Çıktılar; açık kaynak ölçüm paketi (harness, sahne üreteçleri, ham CSV ve analiz
> betikleri), teknik rapor ve tez bölümüdür. Proje üç aylık iki iş paketine ayrılmış, her
> paketin ölçülebilir başarı ölçütü ve risk planı tanımlanmıştır. LOD kalite ölçümü ve
> dayanıklılık testleri bu dönemin kapsamı dışındadır.

*(Yaklaşık 205 kelime.)*

### 6.2 1.1 Konunun önemi ve bilimsel niteliği (≥350 karakter)

> Oyun üretiminde sinematik sahneler Blender'da kurgulanır, Godot'ta
> tüketilir. Her değişiklikte glTF dışa aktarma, import bekleme, sahneyi
> yeniden yükleme ve kamera kesmelerini elle yeniden kurma döngüsü
> tekrarlanır. Meridian, Blender-Godot Pipeline ve GodotFlow Pro gibi araçlar
> bu döngünün bir kısmını otomatikleştirir; ancak kesme zamanlamasını
> protokol düzeyinde birinci sınıf veri olarak modelleyen, düğüm başına
> revizyon/ACK ile delta doğruluğunu garanti eden ve LOD'u istemci talan
> biçimde yöneten bir mimari yayımlanmamıştır. Literatürde canlı bağlantı
> araçları ürün odaklı tanıtılmış, gecikme ve bant genişliği sistematik
> ölçülmemiştir. Bu projenin araştırma sorusu şudur: kesme-bazlı zamanlama
> semantiğini, revizyon-tabanlı delta senkronizasyonunu ve LOD-farkında akışı
> tek bir hibrit protokolde birleştiren bir mimari, etkileşimli gecikme ve
> sınırlı bant genişliği altında deterministik bake çıktısıyla ölçülebilir
> biçimde tutarlı sonuç üretebilir mi? Hipotez, 30 Hz birleştirme ile
> düzenleme→görünür gecikmenin p95'te 100 ms altında kalacağı, 100 düğümlü
> sahnede tam anlık görüntüye göre en az 3 kat bayt azalması sağlanacağı ve
> 30 saniyelik altı kesmeli sahnede kesme hatasının en fazla 1 kare olacağı
> yönündedir. Bu eşikler, sonuçlardan önce kayıt altına alınmış başarı
> ölçütleridir.

### 6.3 1.2 Amaç ve hedefler (≥350 karakter)

> Projenin amacı, Kanca prototipinin ölçüm altyapısını kurmak ve delta akışı ile kesme
> zamanlamasına ilişkin iki temel deneyi yürütmektir. Hedefler: (H1) 10, 100 ve 1000
> düğümlü üç sahnede tam anlık görüntü ile delta akışını gecikme (p50/p95),
> bayt/güncelleme ve birleştirilen güncelleme açısından karşılaştırmak; 100 düğümlü
> sahnede p95 gecikmeyi 100 ms'nin altında tutmak ve tam anlık görüntüye göre en az 3 kat
> bayt azalması sağlamak. (H2) Canlı ve bake yollarında kesme zamanlamasını kare, poz
> hatasını santimetre cinsinden ölçmek; canlı yolun kesme hatasını bake referansına göre
> en fazla 1 karede tutmak (10/10 koşu). (H3) Ölçüm paketini — harness, üç sahne üreteci,
> ham CSV ve analiz betikleri — MIT lisansıyla ve tek komutla yeniden üretilebilir biçimde
> yayımlamak. Her hedef, ölçülebilir bir başarı ölçütüne ve bir iş paketine bağlanmıştır.
> LOD kalite ölçümü, dayanıklılık testleri ve paketleme bu üç aylık dönemin kapsamı
> dışındadır ve tezde gelecek çalışma olarak raporlanır.

### 6.4 2. Yöntem (≥350 karakter)

> Araştırma, tasarım bilimi (design science) yöntemiyle yürütülecektir: artefakt
> (ölçüm altyapısı) tasarımı, kontrollü ölçüm ve iteratif iyileştirme. Bağımsız
> değişkenler sahne karmaşıklığı (10/100/1000 düğüm), akış kipi (tam anlık görüntü/delta)
> ve çıktı yolu (canlı/bake); bağımlı değişkenler uçtan uca gecikme (p50/p95),
> bayt/güncelleme, birleştirilen/düşen güncelleme, kesme hatası (kare) ve poz hatası
> (cm). Ölçümler tek makinede (i9-13900H, 31 GiB RAM, RTX 5060), sabit FPS ve vsync kapalı
> olarak, 2 saniye ısınma sonrası 5–10 tekrarla alınacak; medyan ve çeyrekler arası açıklık
> raporlanacak, eşleştirilmiş bootstrap ile %95 güven aralığı hesaplanacaktır. Tekrarları
> ve varyansı kontrol etmek için sıcaklık günlüğü tutulacak, düzenleme olayları kaydedilip
> (replay) aynı koşunun yeniden üretilebilirliği sınanacaktır.
> Ön çalışma olarak çalışan prototip ve 24 golden vektörlü iki dilli codec testi
> sunulmaktadır; prototip projenin girdisidir, çıktısı değildir. Yöntem iş paketleriyle
> birebir eşleştirilmiştir: İP1 ölçüm altyapısını ve sahne üreteçlerini, İP2 E1 ve E2
> deneylerini kapsar.

## 7. Çalışma takvimi (3 ay, başarı ölçütleri toplamı 100)

| İP | Faaliyet | Süre | Başarı ölçütü | Puan |
|---|---|---|---|---|
| İP1 | Ölçüm altyapısı: harness (`run.py --exp e1/e2 --reps N`), CSV şeması, üç sentetik sahne üreteci (10/100/1000 düğüm), replay kaydı | 1 ay | Tek komutla CSV + özet üretimi; üç sahne hazır; replay aynı sonucu veriyor | 40 |
| İP2 | E1 (karmaşıklık × akış kipi) ve E2 (canlı × bake kesme zamanlaması) deneyleri; istatistiksel analiz | 2 ay | 5 tekrar × 3 sahne; p95 ≤ 100 ms; ≥ 3× bayt azalması (100 düğüm); kesme hatası ≤ 1 kare (10/10) | 60 |
| | **Toplam** | **3 ay** | | **100** |

**Kapsam dışı (metinde açıkça belirtilir):** E3 (LOD kalite), E4 (iterasyon maliyeti),
30 dk soak ve hata enjeksiyonu, tag'li paketleme, demo videosu, paydaş görüşmeleri.
Bunlar tezde ve gelecek çalışmada raporlanır; bu dönemin başarı ölçütlerine dahil değildir.

Not: Literatür taraması, rapor yazımı ve malzeme alımı ayrı iş adımı olarak
gösterilmemiştir; ilgili paketlerin içindedir (Bilgi Notu kuralı).

## 8. Risk yönetimi

| Risk | Etki | B planı |
|---|---|---|
| Destek kararının gecikmesi / kayıt penceresinin daralması | E2'nin tamamlanamaması | Kapsam İP1'e indirilir: harness + üç sahne yine teslim edilir; E2, tez ekindeki mevcut verilerle sınırlı raporlanır |
| Ölçümlerde yüksek varyans (termal, arka plan yükü) | Sonuçların güvenilirliği | 10 tekrar, medyan/IQR, sıcaklık günlüğü, sabit güç profili, termal kararlılık ekipmanı (bütçe kalemi) |
| Blender/Godot API değişimi | Ölçümün kesintiye uğraması | Sürümleri sabitle (Blender 5.2.3, Godot 4.7.2); tüm `bpy` erişimi tek adaptörde; günlük smoke koşusu |
| 1000 düğümlü sahnenin 8 GB VRAM'i aşması | E1'in L noktası | Sahne boyutunu 500'e düşür; ölçekleme eğrisini raporla |
| Mezuniyet/kayıt sorunu | Yürütücülüğün düşmesi | S2 ile süre 3 aya indirildi; karar gecikirse İP1-only kurguya geçilir |
| Ölçüm verisinin bozulması/kaybı | Sonuçların yeniden üretilememesi | Replay kaydı + harici SSD'ye iki kopya (bütçe kalemi) |

## 9. Yaygın etki ve bütçe

**Çıktılar**

- MIT lisanslı açık kaynak **ölçüm paketi**: harness, üç sahne üreteci, ham CSV'ler,
  analiz betikleri — tek komutla yeniden üretilebilir.
- Blender eklentisi, Godot eklentisi ve protokol şartnamesi (24 golden vektör) —
  mevcut açık kaynak çekirdek, ölçümle birlikte sürümlenir.
- Türkçe teknik rapor ve tez bölümü (ölçüm sonuçları).
- Hedef: ulusal bir konferansta bildiri.
- Gelecek çalışma olarak raporlanan: LOD kalite ölçümü, dayanıklılık/soak testleri,
  paydaş görüşmeleri, demo videosu.

**Bütçe**

Revize bütçe ve gerekçeleri ayrı belgededir: [`butce.md`](butce.md).
Özet: **3.000 TL** (12.000 TL üst sınırının %25'i) — 2 TB taşınabilir SSD (trace/CSV
arşivi ve yedekleme), termal kararlılık ekipmanı, sarf. Makinede 31 GiB RAM mevcut
olduğu için bellek yükseltmesi, yerel RTX 5060 yeterli olduğu için bulut GPU kalemleri
iptal edilmiştir.

## 10. Kaynaklar

- TÜBİTAK, *2209-A 2026 Yılı Çağrı Duyurusu*:
  <https://tubitak.gov.tr/sites/default/files/2026-10/2209-A_2026_Yili_Cagri_Duyurusu.pdf>
- TÜBİTAK, *2209-A Başvuru İçeriği Bilgi Notu*:
  <https://tubitak.gov.tr/sites/default/files/2026-10/2209-A_Basvuru_Icerigi_Bilgi_Notu.pdf>
- 2209-A program sayfası:
  <https://tubitak.gov.tr/tr/burslar/lisans-onlisans/destek-programlari/2209-universite-ogrencileri-arastirma-projeleri-destekleme-programi>
- TYBS: <https://tybsng.tubitak.gov.tr/> · ARBİS: <https://arbis.tubitak.gov.tr/>
- Öncelikli alanlar:
  <https://tubitak.gov.tr/sites/default/files/2025-07/Oncelikli_Alanlar_2025-2.pdf>
- glTF 2.0 şartnamesi: <https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html>
- Godot 4 dokümantasyonu: <https://docs.godotengine.org/en/stable/>
- Blender Python API: <https://docs.blender.org/api/current/>

Kaynakça TYBS'ye eklenirken TÜBİTAK'ın bibliyografik düzen kurallarına
uyulacak; DOI'si olan her kaynağa DOI eklenecektir.

---

## 11. Başvuru öncesi kontrol listesi

- [ ] Mezuniyet tarihi ve kayıt koşulu danışmanla netleşti.
- [ ] 2209-A / 2209-B tercihi kesinleşti; aynı dönemde iki başvuru yok.
- [ ] ARBİS kaydı güncel; danışmanın TYBS yetkisi var.
- [ ] Özet 25–450 kelime; dört alt başlığı kapsıyor.
- [ ] 1.1, 1.2 ve 2. bölümler 350 karakterin üzerinde.
- [ ] Çalışma takviminde en az 1 iş adımı; süre ≤ 12 ay ve kayıt penceresine sığmış
      (plan: **3 ay, S2**); puanlar 100.
- [ ] Risk tablosunda her risk için B planı var.
- [ ] Kaynakça DOI'leri tamam; metin içinde atıf var.
- [ ] Üretken Yapay Zekâ Kaynakça Taahhütnamesi gerekiyorsa hazır.
- [ ] Bütçe kalemleri TTO tarafından doğrulandı.
- [ ] Ön izleme yapıldı; görsel/tablo taşması yok.
- [ ] Danışman onayı ve kurum e-imzası için son tarihler takvime işlendi.
