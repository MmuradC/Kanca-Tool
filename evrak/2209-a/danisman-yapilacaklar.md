# Danışmanla Halledilecekler — Kontrol Listesi

> **Tek amaç:** 11 Kasım 2026, 17:30'a kadar 2209-A başvurusunun danışman tarafını kapatmak.
> **Karar durumu:** Kapsam **S2** (3 aylık ölçüm paketi, İP1+İP2) olarak seçildi.
> Bu belge yalnızca yapılacakları listeler; gerekçeler `danisman-gorusmesi.md` ve
> `on-calisma-destek-ayrimi.md` dosyalarındadır.

---

## A. Danışmandan alınması gereken 6 cevap

| # | Sorulacak soru | Senin önerin | İstenen cevap |
|---|---|---|---|
| **D1** | Şubat 2027 mezuniyetimle 3 aylık kurgu (İP1+İP2) kayıt penceresine sığar mı? "Proje süresi boyunca kayıtlı olma" kuralını nasıl uyguluyorsunuz? | S2: süre 3 ay | "Uygun / uygun değil" + gerekçe |
| **D2** | TYBS yetkiniz var mı, aynı dönem 2209-A kotanız (≤5) müsait mi, onayı **10 Kasım akşamına** kadar verebilir misiniz? | Onay 10 Kasım'da bitsin | "Evet, 10 Kasım'a kadar" |
| **D3** | Prototipi "ön çalışma", harness+E1/E2'yi "proje çıktısı" sayan ayrımı onaylıyor musunuz? | Ayrım kanıtlı (`on-calisma-destek-ayrimi.md` §1-§2) | "Onaylıyorum / şu düzeltmeyle" |
| **D4** | 3.000 TL'lik revize bütçe (taşınabilir SSD + termal ekipman + sarf) uygun mu? TTO'ya "hizmet alımı gerekmez" diye birlikte yazalım mı? | RAM ve bulut GPU iptal | "Uygun" |
| **D5** | ARQ, hipotez ve ön-kayıtlı eşikler (p95 ≤100 ms, ≥3× bayt, ≤1 kare) yeterince iddialı mı? | Eşikler `docs/acceptance.md` ile tek kaynak | "Yeterli / şu eşiği değiştir" |
| **D6** | Onaylı transkript, ARBİS, öğrenci belgesi ve Üretken YZ Kaynakça Taahhütnamesi gerekiyor mu? Bölüm iç onayı isteniyor mu? | Gerekiyorsa beyan edilecek | "Şu belgeler gerekli" |

---

## B. Danışmanın TYBS'de yapması gerekenler

- [ ] **1.** TYBS hesabı ve 2209-A danışmanlık yetkisi aktif mi kontrol et.
- [ ] **2.** Aynı dönemdeki 2209-A proje sayısı **≤ 5** — kota müsait mi doğrula.
- [ ] **3.** Başvuruyu (özet, 1.1, 1.2, yöntem, takvim, risk, bütçe) okuyup **onayla**.
      **Son tarih: 10 Kasım 2026 akşamı.** (11 Kasım 17:30 mutlak sınır.)
- [ ] **4.** Varsa bölüm iç onayı / TTO'nun istediği ek belgeyi tamamla.
- [ ] **5.** Görüşme sonrası D1–D6 cevaplarını e-postayla yazılı teyit et.

---

## C. Yanında götüreceklerin

- [ ] Bu kontrol listesi (1 sayfa).
- [ ] `danisman-gorusmesi.md` — S1/S2/S3 gerekçesi.
- [ ] `2209-a-analiz.md` §6 — TYBS metin taslakları.
- [ ] `on-calisma-destek-ayrimi.md` §1-§2 — "bugün var / yok" kanıt tabloları.
- [ ] `./tests/smoke.sh` çıktısı: **passed=7 skipped=0 failed=0**.
- [ ] `butce.md` §2 — revize bütçe.

---

## D. Kritik tarihler

| Tarih | İş | Kim |
|---|---|---|
| **5 Kasım** | Danışmana mesaj + görüşme (`docs/email-danisan.md`) | Sen |
| 6 Kasım | TTO'ya bütçe/uygunluk soruları | Sen |
| 9 Kasım | Danışman metni okur, düzeltmeler gelir | Danışman + sen |
| **10 Kasım akşamı** | **TYBS onayı tamamlanmış olmalı** | Danışman |
| **11 Kasım 15:00** | Başvuru gönderildi (son sınır 17:30) | Sen |
| 16-23 Kasım | Kurum yetkili e-imza penceresi | Üniversite |

---

## E. Görüşmeden sonra 24 saat içinde

- [ ] D1–D6 cevapları `kontrol-listesi.md` §3'e işlenir.
- [ ] D3–D5 doğrultusunda TYBS metinleri revize edilir.
- [ ] TTO'ya bütçe soruları gönderilir (`butce.md` §4).
- [ ] Onay takvimi teyit edilir, 10 Kasım hatırlatması kurulur.
