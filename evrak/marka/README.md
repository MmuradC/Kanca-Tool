# Kanca — marka dosyaları

Siyah-beyaz, saf vektör. Tüm dosyalar fonta bağımlı olmayan path geometrisi kullanır
(yatay kilitteki kelime markası hariç; onun için Noto Sans gerekir).

| Dosya | Kullanım |
|---|---|
| `kanca-mark.svg` | Ana işaret. Şeffaf zemin, siyah. Başlık, belge, slayt. |
| `kanca-icon.svg` | Uygulama simgesi: beyaz işaret, siyah yuvarlatılmış kare. `Kanca Studio` için. |
| `kanca-logo.svg` | Yatay kilit: işaret + KANCA + açıklama satırı. Kapak, antet, README. |

## Kurallar

- **Tek renk:** yalnızca siyah (#000000) veya beyaz (#FFFFFF). Ara ton, gradyan, gölge yok.
- **Boşluk:** işaretin her yanında, kanca gövdesinin kalınlığı kadar (≈12 birim) boş alan bırakılır.
- **En küçük boy:** işaret 16 px; yatay kilit 120 px genişlik.
- **Zemin:** açık zeminde siyah, koyu zeminde beyaz (bkz. `kanca-icon.svg`).
- **Yapılmaz:** işareti esnetmek, döndürmek, kontur eklemek, üçüncü bir renk vermek.

## Yeniden üretme

SVG'ler elle yazılmış geometridir; betik gerekmez. PNG gerekiyorsa:

```bash
rsvg-convert -w 512 evrak/marka/kanca-icon.svg -o kanca-icon-512.png
```

## Geometri notu

İşaret bir kanca siluetidir: halka (göz) → gövde → dirsek → içe kıvrılan uç ve barb.
"Kanca" adı, Blender'dan Godot'a *takılan* sahne fikrini taşır; ayrıca iki uç arasındaki
bağı (göz ve uç) temsil eder.
