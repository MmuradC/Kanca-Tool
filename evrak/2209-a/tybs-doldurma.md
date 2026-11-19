# TYBS Doldurma Paketi — 2209-A

> Form sırasıyla yazıldı. Her bölüm **kopyala-yapıştır** metnidir; köşeli parantezli
> alanlar yalnızca sende olan bilgiler (`[IBAN]`, `[Bölüm]`, `[Danışman]`).
> Kaynak: `2209-a-analiz.md` (S2 kapsamı), `butce.md`, `on-calisma-destek-ayrimi.md`.

---

## 1. Bütçe kalemleri (4 tutar alanı)

| Alan | Tutar (TL) | Ne |
|---|---|---|
| **Makine Teçhizat Giderleri** | **2.000** | 2 TB taşınabilir SSD — ham trace/CSV arşivi ve yedekleme (tek cihaz arızasında ölçüm verisi kaybını önler) |
| **Hizmet Alımı Giderleri** | **0** | Talep edilmiyor (bulut GPU/CI gerekmiyor; yerel RTX 5060 yeterli) |
| **Sarf Malzemesi Gideri** | **1.000** | Termal kararlılık ekipmanı (soğutma altlığı, harici güç) 700 + medya/kablo/etiket 300 |
| **Ulaşım Giderleri** | **0** | Seyahat planlanmıyor |
| **TOPLAM** | **3.000** | 12.000 TL üst sınırının %25'i |

**Not 1:** 12.000 TL'yi doldurmak zorunlu değil; düşük ve gerekçeli bütçe değerlendirmede avantajdır.
**Not 2:** TTO "taşınabilir SSD sarf sayılır" derse → Makine Teçhizat **0**, Sarf **3.000**. Toplam değişmez.
**Not 3:** Makine/teçhizat kalemi fiyat teklifi gerektiriyorsa 2 teklif al; teklif tutarı bu hücreye yazılır.

---

## 2. Proje Başlığı (en fazla 495 karakter)

```
Kanca: Blender–Godot Canlı Cutscene Senkronizasyon Protokolünün Ölçümlenmesi — Delta Akışı ve Kesme Zamanlaması Üzerine Deneysel Bir Değerlendirme
```

*(~155 karakter. Tez başlığından farkı: LOD/ölçekleme iddiası çıkarıldı, çünkü S2 kapsamında değil.)*

---

## 3. Proje Özeti (25–450 kelime; 4 alt başlığı kapsamalı)

```
Bu proje, Blender'da kurgulanan sinematik ara sahnelerin Godot oyun motoruna canlı ve artımlı aktarımını sağlayan Kanca protokolünün ölçümlenmesini amaçlar. Ön çalışmada çalışan bir prototip geliştirilmiştir: düğüm başına revizyon ve ACK tabanlı delta senkronizasyonu, kesme (shot) zamanlamasının protokol verisi olarak taşınması ve deterministik glTF bake. Protokol, 24 golden vektörle iki dilde (Python/GDScript) bayt düzeyinde doğrulanmış; yedi süitli bir smoke paketiyle uçtan uca çalıştığı gösterilmiştir. Ancak mevcut kanıt tek bir demo sahnesiyle sınırlıdır; protokol farklı sahne karmaşıklıklarında gecikme, bant genişliği ve kesme zamanlaması açısından sistematik olarak ölçülmemiştir. Literatürdeki benzer araçlar da ürün odaklı tanıtılmış, bu nicelikler yayımlanmamıştır. Proje kapsamında (i) tek komutla çalışan bir ölçüm altyapısı ve üç sentetik sahne (10/100/1000 düğüm) geliştirilecek; (ii) E1 deneyinde tam anlık görüntü ile delta akışı gecikme (p50/p95), bayt/güncelleme ve birleştirilen güncelleme açısından karşılaştırılacak; (iii) E2 deneyinde canlı yol ile bake yolunun kesme zamanlamasında yakınsaması kare ve santimetre cinsinden ölçülecektir. Deneyler 5–10 tekrarlı, ön-kayıtlı eşiklerle ve eşleştirilmiş bootstrap güven aralıklarıyla yürütülecektir. Proje üç aylık iki iş paketine ayrılmıştır; her paketin ölçülebilir başarı ölçütü ve risk planı tanımlıdır. Çıktılar; MIT lisanslı ölçüm paketi (harness, sahne üreteçleri, ham CSV ve analiz betikleri), Türkçe teknik rapor ve tez bölümüdür. Yaygın etki, küçük ve orta ölçekli oyun stüdyolarında sanatçı–geliştirici iterasyonunu kısaltan, ölçümü tekrarlanabilir açık kaynak bir araca dayanır.
```

---

## 4. Anahtar Kelimeler (3–5 kelime, virgülle)

```
Blender, Godot, gerçek zamanlı senkronizasyon, delta kodlama, cutscene zamanlaması
```

---

## 5. Bilimsel ve Teknolojik Faaliyet Alanları

"Bilimsel ve Teknolojik Alan Ekle" → açılan ağaçtan:

| Sıra | Seçim |
|---|---|
| 1 (zorunlu) | **Mühendislik ve Teknoloji → Bilgisayar Bilimleri ve Mühendisliği → Yazılım Mühendisliği** |
| 2 (isteğe bağlı) | **Mühendislik ve Teknoloji → Bilgisayar Bilimleri ve Mühendisliği → Bilgi Sistemleri** |

> Ağaçtaki adlar çağrı dönemine göre değişebilir; "Yazılım" / "Bilgisayar Bilimleri"
> içeren en yakın düğümü seç. Sanat/hibrit bir alan (görselleştirme, oyun teknolojileri)
> varsa yazılım mühendisliğinin yanına ikinci alan olarak eklenebilir.

---

## 6. Öncelikli Alanlar — Evet / Hayır

**İşaretle: ☐ Hayır**

Gerekçe: Kanca bir yazılım mimarisi ve ölçüm çalışmasıdır; TÜBİTAK'ın öncelikli alan
listesindeki (yapay zekâ, büyük veri, siber güvenlik, robotik, enerji, sağlık vb.)
başlıklara doğrudan girmiyor. **Yine de** başvurudan önce listede "dijital oyun
teknolojileri / yazılım" benzeri bir başlık var mı diye kontrol et —
`https://tubitak.gov.tr/sites/default/files/2025-07/Oncelikli_Alanlar_2025-2.pdf`.
Varsa "Evet" işaretlemek puan avantajı sağlayabilir; o durumda 1.1'e bir cümle eklenir.

---

## 7. 1.1 Konunun Önemi ve Araştırma Önerisinin Bilimsel Niteliği (≥ 350 karakter)

```
Oyun üretiminde sinematik ara sahneler (cutscene) Blender gibi dijital içerik üretim araçlarında kurgulanır, Godot gibi oyun motorlarında tüketilir (Blender Foundation, t.y.; Godot Engine, t.y.; Gregory, 2018). Bir sahnede kamera açısı, ışık veya animasyon anahtarı değiştiğinde şu döngü tekrarlanır: glTF (Khronos Group, t.y.) dışa aktarma, Godot'ta import bekleme, sahneyi yeniden yükleme ve kamera kesmelerini elle yeniden kurma. Meridian, Blender-Godot Pipeline, Simple Blender Pipeline, Blendot ve GodotFlow Pro gibi araçlar (Blendot, t.y.; Blender-Godot Pipeline, t.y.; GodotFlow Pro, t.y.; Meridian, t.y.; XelophCode, t.y.) bu döngünün bir kısmını otomatikleştirir; ancak kesme (shot) zamanlamasını protokol düzeyinde birinci sınıf veri olarak modelleyen, düğüm başına revizyon ve ACK ile delta doğruluğunu garanti eden ve bu nicelikleri sistematik olarak ölçüp yayımlayan bir mimari literatürde yer almamaktadır. Mevcut araçlar ürün tanıtımı odaklıdır; uçtan uca gecikme, bant genişliği ve kesme zamanlaması hatası yayımlanmış değildir. Ön çalışmada geliştirilen Kanca prototipi bu boşluğu mimari düzeyde doldurur: 24 golden vektörle iki dilde doğrulanmış bir tel protokolü, revizyon/ACK tabanlı delta ve kesme listesini protokol verisi olarak taşıyan bir tasarım. Ancak prototipin nicel kanıtı tek bir demo sahnesiyle sınırlıdır; mimarinin farklı sahne karmaşıklıklarında ne kazandırdığı ölçülmemiştir. Bu projenin araştırma sorusu şudur: kesme-bazlı zamanlama semantiğini ve revizyon-tabanlı delta senkronizasyonunu tek bir hibrit protokolde birleştiren bir mimari, etkileşimli gecikme ve sınırlı bant genişliği altında deterministik bake çıktısıyla ölçülebilir biçimde tutarlı sonuç üretebilir mi? Hipotez: 30 Hz birleştirme ile düzenleme→görünür gecikme p95'te 100 ms'nin altında kalır; 100 düğümlü sahnede tam anlık görüntü akışına göre en az 3 kat bayt azalması sağlanır; canlı ve bake yollarında kesme hatası en fazla 1 karedir. Bu eşikler sonuçlardan önce kayıt altına alınmıştır ve deneysel tasarım literatüründeki ön-kayıt ilkesine uygundur (Wohlin vd., 2012).
```

> Atıf biçimi **yazar-yıl** (TÜBİTAK kuralı): metinde `(Yazar, yıl)`, kaynakçada
> **alfabetik** liste. Numaralı `[1]` sistemi TÜBİTAK biçimine uymaz.

---

## 8. 1.2 Amaç ve Hedefler (≥ 350 karakter)

```
Projenin amacı, Kanca prototipinin ölçüm altyapısını kurmak ve delta akışı ile kesme zamanlamasına ilişkin iki temel deneyi yürüterek mimarinin ölçülebilir kazancını ortaya koymaktır. Hedefler: (H1) 10, 100 ve 1000 düğümlü üç sentetik sahnede tam anlık görüntü akışı ile revizyon/ACK tabanlı delta akışını gecikme (p50/p95), bayt/güncelleme ve birleştirilen güncelleme sayısı açısından karşılaştırmak; 100 düğümlü sahnede p95 gecikmeyi 100 ms'nin altında tutmak ve tam anlık görüntüye göre en az 3 kat bayt azalması sağlamak. (H2) Canlı yol ile bake yolunun kesme zamanlamasında yakınsamasını ölçmek; kesme hatasını kare, poz hatasını santimetre cinsinden raporlamak ve canlı yolun kesme hatasını bake referansına göre en fazla 1 karede tutmak (10 koşunun tamamında). (H3) Ölçüm paketini — harness, üç sahne üreteci, ham CSV ve analiz betikleri — MIT lisansıyla ve tek komutla yeniden üretilebilir biçimde yayımlamak. Her hedef ölçülebilir bir başarı ölçütüne ve bir iş paketine bağlanmıştır (bkz. 3.1). LOD kalite ölçümü, dayanıklılık/soak testleri ve paketleme bu üç aylık dönemin kapsamı dışındadır; tezde gelecek çalışma olarak raporlanır.
```

---

## 9. 2. Yöntem (≥ 350 karakter)

```
Araştırma, tasarım bilimi (design science) yöntemiyle yürütülecektir: artefakt tasarımı (ölçüm altyapısı), kontrollü ölçüm ve iteratif iyileştirme (Wohlin vd., 2012). Araştırma tasarımı deneysel karşılaştırmadır: aynı sahne, aynı donanım ve sabit koşullarda iki akış kipi ve iki çıktı yolu karşılaştırılır. Bağımsız değişkenler: sahne karmaşıklığı (10/100/1000 düğüm), akış kipi (tam anlık görüntü / delta) ve çıktı yolu (canlı / bake). Bağımlı değişkenler: uçtan uca gecikme (p50/p95), güncelleme başına bayt, birleştirilen ve düşen güncelleme sayısı, kesme hatası (kare), poz hatası (cm) ve kare süresi. Ölçümler tek makinede (i9-13900H, 31 GiB RAM, RTX 5060 8 GB), sabit FPS ve vsync kapalı olarak, 2 saniyelik ısınma atıldıktan sonra 5–10 tekrarla alınacaktır. İstatistiksel yöntem: her koşu için medyan ve çeyrekler arası açıklık (IQR) raporlanacak; koşu çiftleri arasında eşleştirilmiş bootstrap ile %95 güven aralığı hesaplanacak, ikincil olarak Wilcoxon işaretli sıra testi kullanılacaktır. n=5–10 olduğu için t-testi kullanılmayacaktır. Ölçüm varyansını kontrol etmek için sıcaklık günlüğü tutulacak ve düzenleme olayları kaydedilip (replay) aynı koşunun yeniden üretilebilirliği sınanacaktır. Ön çalışma olarak çalışan prototip ve 24 golden vektörlü iki dilli codec testi sunulmaktadır; prototip projenin girdisidir, çıktısı değildir. Yöntem, iş paketleriyle birebir eşleştirilmiştir: İP1 (1. ay) ölçüm altyapısını ve sahne üreteçlerini, İP2 (2–3. ay) E1 ve E2 deneylerini ve analizini kapsar (bkz. 3.1).
```

> Not: Form "herhangi bir ön çalışmanın sunulması" istiyorsa son iki cümle tam olarak
> bunu karşılıyor; silme.

---

## 10. 3.1 Çalışma Takvimi — "+ Ekle" ile 2 satır

**Satır 1 — Proje Süresi: 1 (ay)**

| Alan | Metin |
|---|---|
| Faaliyetler | Ölçüm altyapısının geliştirilmesi: `bench/harness/run.py` (tek komutla koşu, `--exp e1/e2 --reps N`, CSV çıktısı, sabit tohum ve FPS, vsync kapalı, 2 s ısınma), CSV şeması, üç sentetik sahne üreteci (10/100/1000 düğüm; ~5k/100k/1M üçgen), düzenleme olaylarının kaydı ve yeniden oynatımı (replay). Literatür taraması bu paketin içinde yürütülür. |
| Kim(ler) Tarafından Gerçekleştirileceği | Yürütücü (Muhammed Murad Chamaa); akademik danışman gözden geçirmesi |
| Başarı Ölçütü ve Katkısı | Tek komutla CSV + özet üretimi; üç sahne hazır; aynı replay aynı sonucu veriyor. Katkı: tüm ölçümlerin tekrarlanabilir ve denetlenebilir olmasını sağlar. **(40/100)** |

**Satır 2 — Proje Süresi: 2 (ay)**

| Alan | Metin |
|---|---|
| Faaliyetler | E1 (karmaşıklık × akış kipi) ve E2 (canlı × bake kesme zamanlaması) deneylerinin yürütülmesi; 5–10 tekrar; medyan/IQR ve eşleştirilmiş bootstrap %95 güven aralığı ile analiz; ham CSV'lerin, özet tabloların ve şekillerin üretilmesi; teknik rapor taslağı. |
| Kim(ler) Tarafından Gerçekleştirileceği | Yürütücü; akademik danışman değerlendirmesi |
| Başarı Ölçütü ve Katkısı | 5 tekrar × 3 sahne tamamlandı; p95 ≤ 100 ms; 100 düğümlü sahnede ≥ 3× bayt azalması; kesme hatası ≤ 1 kare (10/10 koşu). Katkı: araştırma sorusunun ve hipotezin sayısal yanıtı. **(60/100)** |

> Puanlar toplamı **100**. "Literatür taraması", "rapor yazımı", "malzeme alımı" ayrı iş
> adımı olarak **açılmadı** (Bilgi Notu kuralı) — ilgili paketlerin içine gömüldü.

---

## 11. 3.2 Risk Yönetimi — "+ Ekle" ile 5 satır

| En Önemli Riskler | Alınacak Tedbirler (B Planı) |
|---|---|
| Destek kararının gecikmesi ve kayıt penceresinin daralması | Kapsam İP1'e indirilir: harness ve üç sahne yine teslim edilir; E2, tezdeki mevcut verilerle sınırlı raporlanır. Kapsam daraltması raporun kapsam bölümünde açıkça yazılır. |
| Ölçümlerde yüksek varyans (termal, arka plan yükü) | 10 tekrara çıkılır; medyan ve IQR raporlanır; sıcaklık günlüğü ve sabit güç profili uygulanır; termal kararlılık ekipmanı bütçeye dahil edilmiştir. |
| Blender veya Godot sürüm/API değişimi | Sürümler sabitlenir (Blender 5.2.3 LTS, Godot 4.7.2); tüm `bpy` erişimi tek adaptör modülünde toplanmıştır; her ölçüm günü öncesi smoke koşusu yapılır. |
| 1000 düğümlü sahnenin 8 GB VRAM sınırını aşması | Sahne boyutu 500 düğüme düşürülür; sonuç ölçekleme eğrisi olarak raporlanır (kırılma noktası zaten bir bulgudur). |
| Ölçüm verisinin bozulması veya kaybolması | Replay kaydı tutulur; ham CSV'ler harici SSD'ye iki kopya olarak yazılır (bütçe kalemi); her koşunun manifestosu (sürüm, tarih, hash) saklanır. |

---

## 12. 3.3 Araştırma Olanakları — "+ Ekle" ile satırlar

| Kuruluşta Bulunan Altyapı/Ekipman Türü - Modeli | Projede Kullanım Amacı |
|---|---|
| Kişisel iş istasyonu: Intel i9-13900H, 31 GiB RAM, NVIDIA RTX 5060 8 GB, Arch Linux | Blender 5.2.3 ve Godot 4.7.2'nin çalıştırılması; tüm ölçüm koşularının yapılması |
| Açık kaynak yazılım: Blender 5.2.3 LTS, Godot 4.7.2, Python 3.14 | Prototipin ve ölçüm altyapısının geliştirilmesi, deneylerin yürütülmesi |
| Bölüm bilgisayar laboratuvarı (`[laboratuvar adı]`) | Ölçümlerin ikinci bir ortamda doğrulanması, yedek koşu imkânı |
| Kanca açık kaynak deposu (ön çalışma çıktısı: Blender eklentisi, Godot eklentisi, protokol şeması, 24 golden vektör) | Projenin girdisi; ölçülecek sistem |

> `[laboratuvar adı]` alanını gerçek adla doldur; laboratuvar erişimin yoksa **o satırı sil**.
> Olmayan ekipmanı yazmak, değerlendirmede en hızlı geri dönüş sebeplerinden biri.

---

## 13. 4. Araştırma Önerisinin Yaygın Etkisi — 3 alan

**Bilimsel/Akademik Çıktılar**

```
Hakemli/ulusal bir konferansta yöntem ve ölçüm sonuçlarını sunan bildiri hedeflenmektedir. Bitirme tezi, ölçüm bölümüyle birlikte tamamlanacaktır. Açık kaynak ölçüm paketi (harness, üç sahne üreteci, ham CSV, analiz betikleri) MIT lisansıyla yayımlanarak aynı deneylerin başka araştırmacılarca tekrarlanması sağlanacak; böylece Blender–oyun motoru aktarımı literatüründe yayımlanmış nicel bir referans noktası oluşacaktır.
```

**Ekonomik/Ticari/Sosyal Çıktılar**

```
Küçük ve orta ölçekli oyun stüdyolarında sanatçı–geliştirici iterasyon döngüsünü kısaltan, MIT lisanslı ve motor bağımsız bir açık kaynak prototip ortaya çıkacaktır. Cutscene değişikliklerinin sahne yeniden yüklenmeden görülmesi, manuel glTF→import→yeniden kur döngüsünü azaltır. Ölçüm paketi, sektörde "hangi veri ne kadar gecikmeyle gidiyor" sorusuna yayımlanmış bir yanıt verir; bu da araç seçiminde ve üretim hattı kararlarında kullanılabilir kanıt sağlar.
```

**Yeni Proje(ler) Oluşturmasına Yönelik Çıktılar**

```
Ölçüm altyapısı, aynı mimarinin LOD kalite ölçümü (silüet IoU, kare süresi), 30 dakikalık dayanıklılık/soak testleri ve çok kullanıcılı senaryolarla genişletilmesine taban oluşturur; bu genişletmeler lisansüstü tez veya yeni bir 2209/TÜBİTAK başvurusu konusu olabilir. Protokol şeması ve golden vektörler, başka motorlara (ör. Unity) yönelik istemci geliştiren ekipler için yeniden kullanılabilir bir başlangıç noktasıdır.
```

---

## 14. 5. Belirtmek İstediğiniz Diğer Konular

```
Bu çalışma insan katılımcı, kişisel veri veya canlı denek içermediği için etik kurul izni gerektirmemektedir. Proje metninin ve İngilizce terimlerin düzenlenmesinde üretken yapay zekâdan yararlanılmıştır; tüm kaynak künyeleri ve DOI'ler ayrıca doğrulanmış, hiçbir künye üretilmemiştir. Kod ve ölçüm verisi MIT lisansıyla açık olacaktır.
```

> ⚠️ Üretken yapay zekâ cümlesini **gerçeğe göre** düzelt: bu metinleri ben yazdığım için
> beyanı kaldırmaman doğru olur (çağrıda Kaynakça Taahhütnamesi isteniyor).

---

## 15. 6. Ekler

Boş bırakılabilir. Eklemek istersen **yalnızca değerlendirmeye katkı sağlayacak** bir şey koy:
protokol şemasının tek sayfalık özeti (`protocol/schema.json` alan listesi). Tez, sunum,
ekran görüntüsü ekleme — kural gereği katkı sağlamıyorsa eklenmez.

---

## 16. Kaynaklar — alfabetik, TÜBİTAK biçimi

```
Blender Foundation. "Blender Python API — Dependency Graph, Application Handlers, Timers". Blender Documentation, https://docs.blender.org/api/current/ Son erişim tarihi: 5 Kasım 2026.

Blender-Godot Pipeline. "Blender-Godot Pipeline". Godot Asset Store, https://store.godotengine.org/asset/michael-jared/blender-godot-pipeline/ Son erişim tarihi: 5 Kasım 2026.

Blendot. "Blendot". Godot Asset Library, https://godotengine.org/asset-library/asset/5504 Son erişim tarihi: 5 Kasım 2026.

Godot Engine. "Godot 4 Documentation — EditorPlugin, StreamPeerTCP, ArrayMesh, Visibility Ranges". Godot Documentation, https://docs.godotengine.org/en/stable/ Son erişim tarihi: 5 Kasım 2026.

GodotFlow Pro. "GodotFlow Pro". Blender Extensions, https://extensions.blender.org/approval-queue/godotflow-pro/ Son erişim tarihi: 5 Kasım 2026.

Gregory, J. 2018. Game Engine Architecture (3. Basım). Boca Raton: CRC Press.

Khronos Group. "glTF 2.0 Specification". The Khronos Group, https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html Son erişim tarihi: 5 Kasım 2026.

Meridian. "Meridian — Blender to Godot Pipeline", https://naxela.github.io/Meridian_Web/ Son erişim tarihi: 5 Kasım 2026.

Wohlin, C., Runeson, P., Höst, M., Ohlsson, M. C., Regnell, B., Wesslén, A. 2012. Experimentation in Software Engineering. Berlin: Springer. DOI: 10.1007/978-3-642-29044-2

XelophCode. "Simple Blender Pipeline". GitHub, https://github.com/XelophCode/simple-blender-pipeline Son erişim tarihi: 5 Kasım 2026.
```

> **Doğrulama durumu (5 Kasım 2026):** Wohlin vd. DOI'si Crossref üzerinden **doğrulandı**.
> Gregory için ISBN **bilerek yazılmadı** (teyit edilmedi); kitabın künye sayfasından
> tamamlayabilirsin. Kural: doğrulanmamış DOI/ISBN yazmak, hiç yazmamaktan risklidir.
> İnternet kaynaklarında **son erişim tarihini** güncellemeyi unutma.

---

## 17. Etik Kurulu Onay Belgesi

**Boş bırak.** İnsan katılımcı, kişisel veri, canlı denek yok; form da "zorunlu değil" diyor.

---

## 18. Proje Yürütücüsüne Ait Banka Hesap Bilgileri

Kendi adına kayıtlı hesabın IBAN'ını gir. Form uyarıları:
- Fiziki şubesi olmayan banka hesaplarına ödeme yapılamıyor → IBAN gir.
- Hesap sahibi başvuru sahibinden farklıysa ödeme yapılmıyor → **kendi hesabın olmalı**.

---

## 19. Gönderim öncesi 10 kontrol

- [ ] Başlık ≤ 495 karakter, Özet 25–450 kelime, dört alt başlığı kapsıyor.
- [ ] 1.1 / 1.2 / 2 ≥ 350 karakter (hepsi rahatça üstünde).
- [ ] Metindeki her (Yazar, yıl) atıfının kaynakçada karşılığı var; tersi de doğru.
- [ ] Kaynakça alfabetik; internet kaynaklarında son erişim tarihi yazılı.
- [ ] Kaynaklardaki DOI/ISBN'ler doğrulandı; uydurma künye yok.
- [ ] 3.1'de iki satır var; puanlar toplamı 100; süre 3 ay.
- [ ] 3.2'de 5 riskin her birinin B planı var.
- [ ] 3.3'te yalnızca **gerçekten erişimin olan** ekipman yazılı.
- [ ] Bütçe toplamı 3.000 TL; TTO kalem sınıflandırmasını onayladı.
- [ ] Öncelikli Alanlar sorusu liste kontrolünden sonra işaretlendi.
- [ ] Danışman onayı sistemde tamamlandı (10 Kasım akşamı), IBAN girildi.
