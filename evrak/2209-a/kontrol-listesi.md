# 2209-A Başvuru Kontrol Listesi ve 6 Günlük Plan

> **Durum:** 5 Kasım 2026. Bu belge `docs/2209-b-kontrol-listesi.md`'nin yerine geçer.
> Bağlayıcı olan TÜBİTAK çağrı metni ve üniversite TTO/BAP talimatlarıdır; her madde
> başvuru öncesi resmî kaynaktan teyit edilir.

## 1. Karar kaydı

- 2209-B'nin sanayi ortağı go/no-go tarihi (**3 Kasım 2026**) imzalı bir ortağı olmadan geçti.
- Bu nedenle 2209-B terk edildi; Kanca **2209-A** ile başvuruluyor.
  Gerekçe: 2209-A sanayi ortağı gerektirmez, değerlendirme ölçütleri aynıdır
  (bilimsel nitelik %35 · yöntem %25 · proje yönetimi %20 · yaygın etki %20),
  bilimsel içerikte kayıp yoktur.
- **Aynı dönemde 2209-B başvurusu yapılmayacak** (çağrı kuralı: birlikte başvurulamaz,
  tek projede yer alınabilir).
- 2209-B için yazılmış belgeler arşivdir: `docs/2209-b-kontrol-listesi.md`,
  `docs/sanayi-ortagi-brief.md`.

## 2. Geri sayım — son başvuru 11 Kasım 2026, 17:30 (6 gün)

| Tarih | Gün | İş | Çıktı |
|---|---|---|---|
| 5 Kas | Per | Danışman görüşmesi — karar briefi `danisman-gorusmesi.md` (D1–D6) | D1 kararı: S1 / S2 / S3 |
| 6 Kas | Cum | TTO/BAP'a bütçe + uygunluk soruları (§6); ARBİS kaydı kontrolü | Yazılı yanıt/ön kontrol |
| 7-8 Kas | Hafta sonu | TYBS metinlerinin son hâli: özet, 1.1, 1.2, 2, iş paketleri, risk tablosu | `2209-a-analiz.md` §6-§8 güncel |
| 9 Kas | Pzt | Danışman metni okur; düzeltmeler; kaynakça DOI kontrolü | Danışman yorumu kapandı |
| 10 Kas | Sal | TYBS'ye giriş, ön izleme (görsel/tablo taşması), **danışman onayı tamamlanmış** | Sistemde onaylı taslak |
| 11 Kas | Çar | Son kontrol (§7) + gönderim — hedef **15:00**, son sınır 17:30 | Başvuru çıktısı (PDF) |

> Danışman onayı son güne bırakılmaz: TYBS'de onay akışı tıkanırsa 11 Kasım 17:30
> geri döndürülemez bir kayıptır. **10 Kasım akşamı onay tamamlanmış olmalı.**

## 3. Kapatılması gereken kararlar (blocking)

> Danışmanla halledileceklerin tam listesi: [`danisman-yapilacaklar.md`](danisman-yapilacaklar.md).

| # | Karar | Kim cevaplar | Neden blocking |
|---|---|---|---|
| K1 | **Mezuniyet–proje takvimi** | Danışman | ✅ **Cevaplandı (5 Kas): mezuniyet Şubat 2027** → 6 aylık kurgu sığmadı. **S2 seçildi: 3 ay, İP1+İP2.** Kalan: danışmanın D1 teyidi — `danisman-yapilacaklar.md` §A/D1 |
| K2 | **Akademik danışman onayı** (TYBS yetkisi var mı, aynı dönem ≤5 proje kotası) | Danışman | Onaysız başvuru tamamlanmaz |
| K3 | **Bütçe kalemlerinin uygunluğu** (teçhizat / hizmet alımı) | TTO/BAP | Uygun olmayan kalem formu redde götürür; tutar sarf/teçhizata kaydırılır |

## 4. TYBS biçim kuralları (Bilgi Notu)

| Kural | Sınır | Bu başvuruda durum |
|---|---|---|
| Özet | 25–450 kelime, dört alt başlığı kapsar | Taslak ~215 kelime ✅ |
| 1.1 Konunun önemi | ≥ 350 karakter, literatüre atıf + ARQ/hipotez | Taslak var ✅ |
| 1.2 Amaç ve hedefler | ≥ 350 karakter, ölçülebilir | Taslak var ✅ (H2 eşiği düzeltildi) |
| 2. Yöntem | ≥ 350 karakter, tasarım/değişkenler/istatistik/**ön çalışma** | Taslak var ✅ + ön çalışma paragrafı eklendi |
| 3.1 Çalışma takvimi | ≥ 1 iş adımı; süre **≤ 12 ay**; başarı ölçütleri toplamı **100** | **3 ay / 100** ✅ (S2: İP1+İP2) |
| 3.2 Risk yönetimi | Her risk için B planı | Tablo var ✅ |
| 3.3 Araştırma olanakları | Kurum altyapısı/ekipman | Yazılacak ⬜ |
| 4. Yaygın etki | Ölçülebilir, gerçekçi | Taslak var ✅ |
| Kaynakça | TÜBİTAK bibliyografik kuralı, DOI zorunlu | DOI eklenmeli ⬜ |
| Yasak iş adımları | Literatür taraması, sonuç raporu, sonuç paylaşımı, malzeme alımı **ayrı iş adımı olamaz** | Uyulmuş ✅ |

## 5. Bu repoda geçerli tutarlılık kuralları

1. **Tek eşik kaynağı** `docs/acceptance.md`'dir. Tez, 2209-A metni ve sunum aynı sayıları
   kullanır: p95 ≤ 100 ms · delta ≥ 3× bayt azalması · kesme hatası ≤ 1 kare ·
   LOD ≥ %20 üçgen ve ≥ %25 bayt · RSS artışı < 50 MB · 2 s içinde toparlanma.
2. **Ön çalışma / destek dönemi ayrımı** `on-calisma-destek-ayrimi.md`'de kanıtla tanımlıdır;
   TYBS metnine bu ayrım yazılır.
3. İş paketleri `2209-a-analiz.md` §7'deki beş paketle birebir eşleşir (İP1–İP5).

## 6. TTO/BAP'a sorulacaklar (2209-A)

- 2026 2209-A destek üst sınırı ve uygun gider kalemleri neler? (Teçhizat: bellek/SSD;
  hizmet alımı: bulut GPU/CI gerçekten uygun mu?)
- Bütçe kalemleri için fiyat teklifi/piyasa araştırması zorunlu mu, kaç teklif?
- Destek kararı tipik olarak hangi ayda açıklanıyor; proje başlangıç- bitiş tarihleri
  karar tarihine göre nasıl belirleniyor?
- **Proje süresi içinde mezuniyet olursa yürütücülük ne olur?** (K1'in resmî cevabı)
- Danışman TYBS yetkisi ve aynı dönem kotası (≤5 proje) nasıl kontrol edilir?
- 2209-B için hazırlanan sanayi ortağı belgeleri bu başvuruya eklenmeli mi, yoksa
  tamamen ayrı mı tutulmalı?
- Üretken Yapay Zekâ Kaynakça Taahhütnamesi bu dönemde isteniyor mu?

## 7. Gönderim öncesi son kontrol

- [ ] K1–K3 kararları yazılı olarak kapandı (danışman + TTO).
- [ ] Özet 25–450 kelime; dört alt başlığı kapsıyor.
- [ ] 1.1 / 1.2 / 2 bölümleri ≥ 350 karakter.
- [ ] İş paketleri toplamı **100** puan; süre ≤ 12 ay ve kayıt penceresine sığıyor.
- [ ] Her riskin B planı var; "Mezuniyet/kayıt" riski güncel B planıyla yazıldı.
- [ ] Kaynakça DOI'leri tamam; metin içinde atıf var; uydurma künye yok.
- [ ] Bütçe kalemleri TTO ön kontrolünden geçti.
- [ ] Ön izleme yapıldı; tablo/görsel taşması yok.
- [ ] **Danışman onayı sistemde tamamlandı** (10 Kasım akşamı).
- [ ] Başvuru çıktısı PDF olarak indirildi ve yedeklendi.
