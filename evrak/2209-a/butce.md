# 2209-A Bütçe — Revize Taslak

> **Durum:** 5 Kasım 2026. Önceki taslak 12.000 TL'yi (üst sınır) dolduruyordu; üç kalemi
> ölçüm makinesinin gerçek donanımıyla çelişiyordu. Bu sürüm gerçekle uyumludur.
> **Bağlayıcı:** çağrı metnindeki uygun gider listesi ve TTO/BAP'ın ön kontrolü.

## 1. Ölçüm makinesinin gerçek durumu (sn1p, 5 Kasım 2026)

| Bileşen | Gerçek değer | Önceki bütçe iddiası | Sonuç |
|---|---|---|---|
| RAM | **31 GiB** toplam (`free -h`: 31Gi) | "Bellek yükseltmesi (32 GB) — 3.500 TL" | ❌ **İptal**: makinede zaten 32 GB var |
| Disk | 953 GB, **316 GB boş** | "Harici SSD (ölçüm arşivi) — 2.500 TL" | ⚠️ Yedekleme için tutulabilir, gerekçesi değişmeli |
| GPU | RTX 5060 Laptop, **8 GB VRAM** | "Bulut GPU / CI — 3.000 TL" | ❌ **İptal**: yerel GPU yeterli; hizmet alımı uygunluğu şüpheli |
| CPU | i9-13900H, 20 thread | — | Yeterli |
| OS | Arch Linux, kernel 7.2 | — | Sabitlenir |

**Neden bu önemli:** Bir ölçüm/değerlendirme projesinde "donanım alışverişi" görüntüsü,
bilimsel nitelik (%35) ve yöntem (%25) puanlarına doğrudan zarar verir. Ayrıca TTO ön
kontrolünde bellek kalemi fiilen reddedilir (makinede mevcut).

## 2. Revize bütçe — önerilen

| Kalem | Tür | Tutar (TL) | Gerekçe |
|---|---|---|---|
| 2 TB taşınabilir SSD | Sarf/yedekleme | 2.000 | Ham trace + CSV arşivi ve **yedekleme**; tek cihaz arızasında ölçüm verisi kaybını önler (30 dk soak × 5 tekrar × 3 sahne) |
| Termal kararlılık ekipmanı (soğutma altlığı + harici güç) | Sarf | 700 | Ölçüm varyansını azaltır; risk tablosundaki "termal varyans" maddesinin doğrudan önlemi |
| Sarf malzeme (etiket, kablo, medya) | Sarf | 300 | Ölçüm düzeni ve arşiv etiketleme |
| **Toplam** | | **3.000** | 12.000 TL üst sınırının **%25'i** |

> **Not:** 12.000 TL'yi doldurmak zorunlu değildir. Düşük ve gerekçeli bütçe, şişirilmiş
> bütçeden daha iyi değerlendirilir; destek tutarı zaten üst sınır değil, talep edilen
> tutardır.

## 3. İptal edilen / sorgulanacak kalemler

| Kalem | Karar | Neden |
|---|---|---|
| Bellek yükseltmesi (32 GB) | ❌ İptal | Makinede 31 GiB mevcut; gerekçe geçersiz |
| Bulut GPU / CI dakikaları | ❌ İptal | Yerel RTX 5060 ölçüm için yeterli; 2209-A'da "hizmet alımı" uygunluğu teyitsiz |
| 1000 düğümlü sahne için ek donanım | ⏸️ Talep yok | VRAM 8 GB sınırı risk tablosunda: sahne 500'e düşürülür, ölçekleme eğrisi raporlanır |
| Harici SSD (2.500 TL) | ✏️ 2.000 TL'ye indirildi | Gerekçe "arşiv" değil **"yedekleme"** olarak yazıldı |

## 4. TTO/BAP'a sorulacaklar

- Teçhizat/sarf ayrımı: taşınabilir SSD hangi kaleme girer?
- Fiyat teklifi/piyasa araştırması zorunlu mu; kaç teklif isteniyor?
- IBAN yürütücü öğrenciye ait olacak — kabul ediliyor mu?
- Hizmet alımı kalemi bu proje için uygun mu? (Uygun değilse bütçe 3.000 TL'de kalır.)
- Bütçe kalemlerinin toplamı ile iş paketleri arasında bir tutarlılık beyanı isteniyor mu?

## 5. Eşleme — hangi kalem hangi iş paketini destekliyor

| İş paketi | İlgili bütçe kalemi |
|---|---|
| İP1 Ölçüm altyapısı | Sarf (medya/etiket) |
| İP2 E1/E2 deneyleri | Taşınabilir SSD (trace/CSV arşivi) |
| Termal/varyans kontrolü (E1-E2 ölçümleri) | Termal kararlılık ekipmanı |
| İP3 (LOD), İP4 (soak), İP5 (paketleme) | **Kapsam dışı (S2)** — bütçe talebi yok |

> Bu eşleme, "her bütçe kalemi bir iş paketine bağlı" ilkesini görünür kılar; değerlendiricinin
> en sık sorduğu "bu para neye gidiyor" sorusunu tabloda yanıtlar.
