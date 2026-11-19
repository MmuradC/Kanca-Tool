# Kanca — 2209-A sunumu (siyah-beyaz, vektör)

13 slayt, 16:9, yalnızca siyah (#000) ve beyaz (#FFF). Metinler doğrudan 2209-A
dosyalarından türetilmiştir; sayılar `docs/acceptance.md` ve `evrak/2209-a/`
belgeleriyle aynıdır.

## Görsel politikası

- Bu sunumda **üretilmiş fotoğraf, illüstrasyon veya yapay zekâ görseli yoktur.**
  Her şey el yazımı SVG path'i + tipografidir.
- Ekran görüntüsü gereken yerlere **kesikli çerçeveli vektör yer tutucular** konmuştur
  (slayt 04). Çerçeve, köşe tırnakları ve etiketler her durumda vektör kalır.
- Fotoğrafları sen koyacaksın. İki yol var:
  1. **Otomatik:** dosyaları bu klasöre `gorsel-01.png`, `gorsel-02.png`, `gorsel-03.png`
     adıyla bırak ve `./build.sh` çalıştır. Betik görseli çerçevenin içine gömer
     (`preserveAspectRatio="xMidYMid slice"`).
  2. **Elle:** `gen_sunum.py` içindeki `s_visual()` fonksiyonunda `image_slot(...)`
     çağrısını kendi `<image>` öğenle değiştir.

## Dosyalar

| Dosya | Ne |
|---|---|
| `gen_sunum.py` | **Tek kaynak.** Izgara, tipografi yardımcıları, 13 slayt fonksiyonu |
| `slide-01.svg` … `slide-13.svg` | Üretilen slaytlar (1600×900, saf vektör) |
| `kanca-2209a-sunum.pdf` | 13 sayfalık vektör PDF (960×540 pt = 13.33×7.5 in) |
| `build.sh` | SVG üret + PDF birleştir |

```bash
./build.sh          # SVG + PDF
./build.sh svg      # yalnızca SVG
```

Gereksinim: `python3`, `rsvg-convert`, `pdfunite`.

## Tipografi

| Rol | Yazı tipi | Ağırlık / ölçek |
|---|---|---|
| Display (kapak, başlık) | Noto Sans | 700 · 46–132 px · negatif harf aralığı (−1.5 … −5) |
| Gövde | Noto Sans | 400 · 16–24 px |
| Açıklama | Noto Sans *italic* | 400 · 15 px |
| Mikro etiket | JetBrains Mono | 400 · 11 px · geniş aralık (+2.4 … +3.6), BÜYÜK HARF |
| Sayısal vurgu | JetBrains Mono | **800** · 56–62 px · −2 aralık |

Kurallar: en fazla iki yazı tipi ailesi, en fazla üç ağırlık aynı slaytta; vurgu
renkle değil **ağırlık, ölçek ve harf aralığıyla** yapılır.

## Slayt listesi

| # | Slayt | Kaynak |
|---|---|---|
| 01 | Kapak | — |
| 02 | Her değişiklikte tam tur (problem) | `docs/proje-tanim.md` §2 |
| 03 | Prototip çalışıyor: yedi süit yeşil | `./tests/smoke.sh` çıktısı |
| 04 | Prototipin görünen yüzü (yer tutucular) | — |
| 05 | İki yol, tek doğruluk kaynağı | `proje-tanim.md` §5.1 |
| 06 | Üç katman, iki uç (mimari) | `blender_addon/kanca/server.py` sözleşmesi |
| 07 | Çerçeve: 4 alan, 22 opcode | `protocol/schema.json` |
| 08 | Bugün var olan, destek döneminin işi değildir | `on-calisma-destek-ayrimi.md` §1-2 |
| 09 | Üç hedef, üç ölçülebilir eşik | `2209-a-analiz.md` §6.3 |
| 10 | Kontrollü ölçüm, tek makine | `2209-a-analiz.md` §6.4 |
| 11 | Üç ay, iki iş paketi, 100 puan | `2209-a-analiz.md` §7 (S2) |
| 12 | Her riskin yazılı bir B planı var | `2209-a-analiz.md` §8 |
| 13 | Bütçe: 3.000 TL | `butce.md` |

## Notlar

- Slayt numaraları ve toplam sayfa **otomatik** üretilir; slayt ekleyip çıkarırsan
  `SLIDES` listesini düzenle, numaralar kendini toparlar.
- Doldurulması gereken alan: kapak alt satırındaki `[Bölüm]` ve `[Danışman]`.
- SVG'ler üretilmiş çıktıdır; elle düzenlenmez, `gen_sunum.py` değiştirilir.
