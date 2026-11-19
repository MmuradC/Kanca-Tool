# Evrak

Kanca'nın sunum, tez ve TÜBİTAK 2209-A belgeleri. Her şekil ve slayt, bu
klasördeki betiklerle yeniden üretilebilir.

| Belge | Dosya | Durum |
|---|---|---|
| Durum sunumu | [`sunum/sunum.pptx`](sunum/sunum.pptx), [`sunum/sunum.pdf`](sunum/sunum.pdf) | 24 sayfa (kapak + 23), konuşmacı notlu |
| Tez Bölüm 1 — Giriş | [`tez/bolum-giris.tex`](tez/bolum-giris.tex) | Problem, ARQ1–3, hipotez, katkılar, kapsam |
| Tez Bölüm 2 — Arka plan | [`tez/bolum-arka-plan.tex`](tez/bolum-arka-plan.tex) | Blender/Godot iç yapısı, glTF, ilgili araçlar, LOD literatürü |
| Tez Bölüm 3 — Tasarım | [`tez/bolum-tasarim.tex`](tez/bolum-tasarim.tex) | Senaryolar, R1–R10/N1–N8, mimari, protokol, LOD, bake |
| Tez Bölüm 4 — Gerçekleme | [`tez/bolum-gercekleme.tex`](tez/bolum-gercekleme.tex) | Thread modeli, delta, Godot istemcisi, bake |
| Tez taslağı — Word/PDF | [`tez/kanca-tez-taslak.docx`](tez/kanca-tez-taslak.docx), [`tez/kanca-tez-taslak.pdf`](tez/kanca-tez-taslak.pdf) | 44 sayfa, A4, TNR 12, 1,5 aralık, IEEE kaynakça |
| Tez derleme sarmalayıcısı | [`tez/main.tex`](tez/main.tex) | Bölüm 1–4 + kaynakça; `biber` ile derlenir |
| Kaynakça | [`tez/kaynakca.bib`](tez/kaynakca.bib) | Doğrulanmış künyeler; IEEE CSL |
| 2209-A analizi ve başvuru taslağı | [`2209-a/2209-a-analiz.md`](2209-a/2209-a-analiz.md) | Taslak; TYBS metinleri hazır |

## Klasör düzeni

```
evrak/
├── gorseller/      # 01-04 uygulama görüntüleri, 05-07 üretilen diyagramlar
├── sunum/          # sunum.md (kaynak), reference.pptx, sunum.pptx, sunum.pdf
├── tez/            # bölüm .tex dosyaları, kaynakça, main.tex, .docx/.pdf
├── 2209-a/         # program analizi, TYBS bölüm taslakları, kontrol listesi
└── araclar/        # görüntü ve diyagram üreticileri
```

## Görseller

| Dosya | Ne gösterir | Kaynak |
|---|---|---|
| `01-blender-sahnesi.png` | Demo cutscene, Blender'da | `render_blender_still.py` |
| `02-godot-canli-onizleme.png` | Canlı senkronize Godot penceresi, HUD açık | Godot demo ekran görüntüsü |
| `03-godot-serbest-bakis.png` | Serbest inceleme kamerası, HUD kapalı | Godot demo ekran görüntüsü |
| `04-kanca-studio.png` | Kanca Studio, çalışan sunucu ve günlük | `capture_studio.py` (offscreen Qt) |
| `05-mimari.png` | Blender–protokol–Godot mimarisi | `make_diagrams.py` |
| `06-el-sikisma.png` | HELLO → WELCOME → delta → ACK akışı | `make_diagrams.py` |
| `07-lod-histerezis.png` | 170/200/230 px eşikleri ve histerezis | `make_diagrams.py` |

Diyagramların `.svg` kaynakları aynı klasördedir; PNG'ler `rsvg-convert` ile
1920×1080 üretilir.

## Yeniden üretme

### Diyagramlar

```bash
python3 evrak/araclar/make_diagrams.py
```

### Sunum

```bash
python3 evrak/araclar/make_reference_pptx.py          # 13.33x7.5 in, 20 pt gövde

pandoc evrak/sunum/sunum.md -o evrak/sunum/sunum.pptx \
  --slide-level=1 \
  --resource-path=evrak/sunum \
  --reference-doc=evrak/sunum/reference.pptx

soffice --headless --convert-to pdf \
  --outdir evrak/sunum evrak/sunum/sunum.pptx
```

`reference.pptx` stok pandoc şablonundan üretilir; 10×5.625 in ve 24 pt gövde
metniyle her slayt taşıyordu. `sunum.md` içinde görseller `{height=...}`
özniteliğiyle, açıklama metniyle birlikte tek slayta sığacak biçimde
yerleştirilmiştir. Konuşmacı notları `::: notes` bloklarındadır.

### Uygulama görüntüleri

Blender sahnesi:

```bash
blender -b demo/blender/kanca_demo.blend \
  -P evrak/araclar/render_blender_still.py -- \
  --out evrak/gorseller/01-blender-sahnesi.png
```

Kanca Studio (görünür pencere açmaz):

```bash
python3 evrak/araclar/capture_studio.py
```

Godot ekran görüntüleri, çalışan bir canlı sunucuya bağlanıp demo
penceresinin kendi bayraklarıyla alınır:

```bash
blender -b demo/blender/kanca_demo.blend \
  -P demo/blender/start_live.py -- --port 7791

# 02 — HUD açık
godot --path demo/godot_project -- \
  --kanca-connect --kanca-port 7791 \
  --kanca-screenshot evrak/gorseller/02-godot-canli-onizleme.png \
  --kanca-screenshot-after 8 --kanca-quit-after -1

# 03 — serbest bakış, HUD kapalı
godot --path demo/godot_project -- \
  --kanca-connect --kanca-port 7791 \
  --kanca-screenshot evrak/gorseller/03-godot-serbest-bakis.png \
  --kanca-screenshot-after 8 --kanca-quit-after -1 \
  --kanca-screenshot-review --kanca-screenshot-no-hud
```

Port ve bekleme süresi serbestçe değiştirilebilir; `--kanca-screenshot-after`
sahnenin ilk kez tam senkronize olduğu ana denk gelmelidir.

### Tez (Word, PDF ve LaTeX)

Word sürümü:

```bash
python3 evrak/araclar/make_thesis_docx.py

soffice --headless --convert-to pdf \
  --outdir evrak/tez evrak/tez/kanca-tez-taslak.docx
```

Betik pandoc'un stok şablonundan A4, 2,5 cm kenar, Times New Roman 12 pt,
1,5 satır aralıklı ve asılı girintili kaynakçalı bir `reference.docx`
üretir; `main.tex` içindeki dört bölümü `--number-sections` ile çevirir,
`kaynakca.bib` ve `ieee.csl` ile citeproc'u çalıştırır. Pandoc başlıkları ve
`\ref` etiketlerini bölüm bazında numaralar (`Şekil 3.1`, `Bölüm 4.8`), ancak
şekil/tablo altyazılarına önek koymaz; betik belgeyi sırayla tarayıp bölüm
numarasını izleyerek `Şekil 3.1:` / `Tablo 3.1:` / `Kod 4.1:` öneklerini
ekler. Tablo sütun genişlikleri hücre metni uzunluğuna göre dağıtılır ve
satırlara sayfa sonunda bölünmeme kuralı (`cantSplit`) verilir.

Word'de elle yapılan düzenlemeler yeniden üretimde kaybolur; kalıcı
değişiklik `.tex` dosyasına veya `kaynakca.bib`'e yazılmalıdır. Yeni bir
atıf eklerken `\cite{anahtar}` ile `kaynakca.bib` anahtarının eşleşmesi
gerekir; eksik anahtar citeproc'u uyarır.

LaTeX sürümü (TeX kurulu bir makinede):

```bash
cd evrak/tez && latexmk -pdf main.tex
```

`main.tex` bölüm 1–4'ü ve kaynakçayı içerir; `biber` arka planda çalışır
(`latexmk` bunu kendisi tetikler). Bu makinede TeX dağıtımı kurulu değil;
kaynaklar yazıldı ama LaTeX derlemesi sınanmadı. Okul şablonu kullanıldığında
bölüm dosyaları şablonun `chapters/` klasörüne taşınır, `main.tex` yerine
şablonun ana dosyası kullanılır ve `\addbibresource{kaynakca.bib}` şablonun
kaynakça düzenine uyarlanır. Şekil yolları
`\graphicspath{{../gorseller/}}` ile çözülür; şablon farklı bir dizin yapısı
kullanıyorsa bu satır güncellenmelidir.

## Notlar

- Sunum PDF'i LibreOffice ile üretilir; Arial, Linux'ta Liberation Sans'a
  düşer. PowerPoint'te Arial olarak açılır, metin akışı değişmez.
- Sunumdaki tüm sayılar (24 golden vektör, 170/200/230 px, 40 ms, 150 ms,
  p95 ≤ 100 ms) `docs/protocol.md` ve gerçekleme ile aynıdır; slayt için
  yuvarlanmış ayrı bir değer kullanılmamıştır.
- 2209-A belgesindeki 2026 takvimi ve sınırlar TÜBİTAK'ın resmî çağrı
  duyurusu ile Bilgi Notu'ndan alınmıştır; başvuru öncesi yeniden
  doğrulanmalıdır (bkz. belgenin §11 kontrol listesi).
