# Danışman Görüşmesi — Karar Briefi

> **Tarih:** 5 Kasım 2026 · **Hedef:** 11 Kasım 2026, 17:30 başvurusu · **Görüşme:** ~20 dk
> **Durum özeti:** Prototip çalışıyor (7/7 smoke yeşil), 2209-B sanayi ortağı yok → 2209-A.
> **Kritik engel:** Mezuniyet **Şubat 2027** → 6 aylık kurgu sığmıyor (§2).
> **Karar (5 Kasım 2026): S2** — kapsam 3 aya indirildi (İP1+İP2).

---

## 1. Gündem — kapatılması gereken 6 karar

| # | Karar | Neden şimdi | Danışmandan istenen |
|---|---|---|---|
| **D1** | S2 (3 aylık kapsam: İP1+İP2) kayıt penceresine sığar mı? | Karar verildi: **S2**; kalan tek şey uygulama teyidi | "Uygun / uygun değil" + gerekçe |
| **D2** | TYBS onayı ve kota | Onaysız başvuru tamamlanmaz; onay **10 Kasım akşamı** bitmiş olmalı | TYBS yetkisi var mı, aynı dönem ≤5 kota uygun mu, onayı ne zaman verir |
| **D3** | Tez ↔ 2209-A sınırı | "Zaten bitmiş iş finanse ediliyor" itirazı projeyi düşürür | Prototip "ön çalışma", ölçüm/paketleme "proje çıktısı" ayrımının onayı |
| **D4** | Bütçe kalemleri | 12.000 TL'nin 9.000 TL'si gerçekle çelişiyordu (RAM zaten 32 GB) | Revize bütçenin onayı + TTO'ya birlikte sorma |
| **D5** | Metnin bilimsel çerçevesi | Bilimsel nitelik %35 — en yüksek ağırlık | ARQ/hipotez/ön-kayıtlı eşiklerin eleştirisi |
| **D6** | Evrak ve beyanlar | Eksik evrak son gün krizi yaratır | Transkript, ARBİS, Üretken YZ Kaynakça Taahhütnamesi gerekip gerekmediği |

---

## 2. En kritik madde — Şubat 2027 mezuniyeti

**Aritmetik:**

| Adım | Tarih | Not |
|---|---|---|
| Başvuru | 11 Kas 2026 | Danışman onayı + kurum e-imzası (16-23 Kas) |
| Destek kararı | tipik olarak başvurudan **aylar sonra** | Çağrı metninden teyit edilecek |
| Proje süresi | en fazla 12 ay, **kayıt süresince** | 6 aylık plan → karar + 6 ay |
| **Mezuniyet** | **Şubat 2027** | Bu tarihten sonra öğrenci kaydı yok |

**Sonuç:** Karar Şubat 2027'den sonra açıklanırsa proje **başlayamaz**; erken açıklansa bile
6 ay kayıt penceresine sığmaz. Yani mevcut 6 aylık kurgu bu mezuniyet tarihiyle uygulanamaz.

> **Seçim (5 Kasım 2026): S2.** Aşağıdaki tablo, kararın gerekçesi olarak korunmuştur.

**Üç seçenek — biri onaylandı (S2):**

| Seçenek | Ne yapılır | Risk | Ne zaman mantıklı |
|---|---|---|---|
| **S1 — Bu çağrıyı atla** | Başvuru yapılmaz; tez bitirilir. Lisansüstüne geçilirse 2209-A uygunluğu biter, farklı programlar danışmanla değerlendirilir | Destek kaybı; ama sakat başvurudan iyi | Mezuniyet kesin Şubat 2027 ve uzatma yoksa |
| **S2 — Kapsamı küçült (2-3 ay)** | Yalnızca İP1 + İP2: ölçüm altyapısı + E1/E2 deneyleri; puanlar 100'e yeniden dağıtılır | Karar geç açıklanırsa yine sığmaz; kapsam dar | Danışman kayıt penceresinin en az Nisan 2027'ye sarkabileceğini söylerse |
| **S3 — Mezuniyeti Haziran-Temmuz 2027'ye kaydır** | Ders/tez takvimi buna göre planlanır; 4-6 aylık kurgu mümkün olur | Akademik/idari sonuçları var; karar öğrencinin | Zaten bir ders/uzatma ihtimali varsa |

> **S1 ile S3 arasında karar verilmeden TYBS formu dondurulmaz.** Bu, görüşmenin tek
> gerçek çıktısıdır; diğer maddeler buna göre yazılır.

---

## 3. Danışmanın TYBS'de yapması gerekenler

> Yapılacakların tam listesi: [`danisman-yapilacaklar.md`](danisman-yapilacaklar.md) §B.

- [ ] TYBS hesabı/yetkisi aktif mi kontrol et (`tybsng.tubitak.gov.tr`).
- [ ] Aynı dönemdeki 2209-A proje sayısı **≤ 5** — kota müsait mi?
- [ ] Başvuruyu okuyup **onayla** — son tarih **10 Kasım 2026 akşamı** (11 Kasım 17:30 mutlak sınır).
- [ ] Varsa bölüm yazışması / iç onay — TTO'nun istediği belge var mı?
- [ ] Görüşme sonrası: öğrenciye D1–D6 kararlarını yazılı (e-posta yeter) teyit et.

---

## 4. Bütçe — görüşmeye götürülecek rakam

Ayrıntı: [`butce.md`](butce.md). Özet: makinede zaten 31 GiB RAM var → bellek kalemi iptal;
bulut GPU iptal; geriye **~3.000-3.500 TL** gerçekçi kalem kalıyor.
**Danışmandan istenen:** revize bütçeyi onaylaması ve TTO'ya "hizmet alımı uygun mu"
sorusunun birlikte sorulması.

---

## 5. Görüşmeye getirilecekler

1. Bu brief (1 sayfa).
2. `2209-a-analiz.md` §6 — TYBS metin taslakları (özet, 1.1, 1.2, 2).
3. `on-calisma-destek-ayrimi.md` §1-§2 — "bugün var / yok" kanıt tabloları.
4. `./tests/smoke.sh` çıktısı (`passed=7 skipped=0 failed=0`) — prototipin çalıştığının kanıtı.
5. `butce.md` §2 — revize bütçe.

---

## 6. Görüşmeden sonra 24 saat içinde

- [ ] D1 kararı `kontrol-listesi.md` §3'e işlenir (K1 kapanır).
- [ ] D2 cevabına göre onay takvimi netleşir.
- [ ] D3–D5 doğrultusunda TYBS metinleri revize edilir.
- [ ] TTO'ya bütçe + uygunluk soruları gönderilir.
