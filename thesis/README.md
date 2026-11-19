# Tez Kaynakları

Türkçe bitirme tezi. Hedef: 55-70 sayfa, `latexmk` ile derlenebilir.

## Planlanan yapı

```
thesis/
├── main.tex
├── chapters/
│   ├── 01-giris.tex
│   ├── 02-literatur.tex
│   ├── 03-mimari.tex
│   ├── 04-gercekleme.tex
│   ├── 05-degerlendirme.tex
│   └── 06-sonuc.tex
├── figures/          # bench/results/ altından üretilen şekiller
├── bib/              # biblatex kaynakları
└── notes/            # okuma notları, haftalık raporlar
```

## Kurallar

- Şablon ve biçim kuralları danışman/üniversiteden hafta 0'da alınır.
- Her şekil ve tablo `bench/results/` çıktısından yeniden üretilebilir olmalı.
- Kaynakça `biblatex` + `biber`; künyeler doğrulanmadan eklenmez.
- Haftalık yazma bloğu: Cuma 14:00-18:00.
