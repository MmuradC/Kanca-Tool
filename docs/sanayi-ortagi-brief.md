> **ARŞİV — 5 Kasım 2026.** Bu bilgi notu 2209-B (sanayi ortaklı) başvurusu için
> yazılmıştı. Proje 2209-A ile yürütüldüğü için güncel değildir. Belge yine de
> 2209-A'nın *yaygın etki* bölümünde kullanılacak paydaş görüşmesi için şablon
> olarak kullanılabilir.

# Kanca — Sanayi Ortağı Bilgi Notu (1 sayfa)

## Tek cümle
Blender'da kurgulanan sinematik sahneleri Godot'a **canlı, artımlı ve kesme zamanlaması korunarak** aktaran, aynı zamanda standart glTF "bake" çıktısı üreten açık kaynak bir üretim hattı aracı.

## Stüdyonun bugünkü problemi
Bir cutscene'de kamera açısı, ışık veya animasyon anahtarı değiştiğinde ekip şu döngüyü tekrarlıyor:
Blender'da export → Godot'ta import → sahneyi yeniden yükle → kamera kesmelerini ve zamanlamayı elle kontrol et.
Bu döngü özellikle çok sayıda kamera kesmesi ve NLA şeridi olan sahnelerde saatler alıyor; sanatçı ile geliştirici arasında sürekli bir "yeniden kurma" maliyeti yaratıyor.

## Kanca ne yapıyor?
- **Canlı önizleme:** Blender'da yapılan değişiklik, çalışan Godot sahnesinde yeniden yükleme olmadan görünür.
- **Kesme bazlı zamanlama:** Kamera kesmeleri, NLA şeritleri ve shot listesi protokol düzeyinde taşınır; Godot tarafında yeniden kurulmaz.
- **LOD-farkında akış:** Arka plan aktörleri daha seyrek güncellenir; mesh varyantları yalnızca gerektiğinde gönderilir.
- **Bake:** Aynı sahne, tek tıkla deterministik glTF + `cutscene.json` olarak teslim edilir.
- **Açık kaynak:** MIT lisanslı eklenti + benchmark paketi; stüdyo kendi hattına uyarlayabilir.

## Stüdyo ne kazanır?
- Sanatçı–geliştirici iterasyon süresinde ölçülebilir azalma.
- Cutscene'lerin Godot'ta yeniden kurulmasının önlenmesi.
- LOD ve bant genişliği üzerinde ölçülebilir kontrol.
- Projenin erken tasarımına girdi verme ve kendi demo sahnesini belirleme imkânı.

## 2209-B için stüdyodan beklenen
TÜBİTAK 2209-B, sanayi odaklı lisans bitirme projelerini destekler. Başvuru için:
1. **Sanayi danışmanı** (akademik danışmandan farklı bir kişi).
2. **İmzalı ve kaşeli sanayi onay yazısı** (TÜBİTAK formatında).
3. Projenin stüdyonun bir ihtiyacına bağlanması (cutscene/animasyon üretim hattı yeterli).
4. Uygunluk: 5746 sayılı Kanun kapsamında Ar-Ge/tasarım merkezi, 4691 kapsamında teknopark şirketi, 4562 kapsamında OSB firması **veya** en az bir TÜBİTAK destekli proje tamamlamış özel sektör kuruluşu.

> Not: Uygunluk, başvuru öncesinde üniversite TTO/BAP ve TÜBİTAK çağrı metniyle teyit edilmelidir. Küçük bir bağımsız stüdyo, teknopark şirketi değilse veya daha önce TÜBİTAK projesi tamamlamadıysa 2209-B kapsamına girmeyebilir.

## Takvim
| Tarih | Adım |
|---|---|
| 27 Ekim 2026 | Okul proje tanım dosyası; danışman görüşmesi |
| 3 Kasım 2026 | Sanayi ortağı go/no-go |
| 11 Kasım 2026, 17:30 | 2209-B başvurusu (form + onay yazıları) |
| 16-23 Kasım 2026 | Kurum yetkili imza penceresi |
| Aralık 2026 | Prototip + ölçümler |
| Ocak 2027 | Bitirme tezi teslimi |
| 12 ay | 2209-B proje süresi |

## İletişim
Muhammed Murad Chamaa · [Telefon] · [E-posta] · [GitHub]

---

## Ek — Gönderilecek kısa e-posta taslağı

**Konu:** Blender→Godot cutscene üretim hattı için 2209-B sanayi iş birliği

Sayın [Yetkili],

Ben [Üniversite] [Bölüm] son sınıf öğrencisi Muhammed Murad Chamaa. Bitirme projemde, Blender'da kurgulanan sinematik sahnelerin Godot'a canlı ve kesme zamanlaması korunarak aktarılmasını sağlayan "Kanca" adlı açık kaynak bir araç geliştiriyorum.

TÜBİTAK 2209-B programına başvurmak istiyorum; bu program için bir sanayi ortağı ve sanayi danışmanı gerekiyor. Stüdyonuzun cutscene/animasyon üretim hattında iterasyon süresini kısaltabilecek bu projeye uygun bir iş birliği olup olmadığını görüşmek isterim.

Ekli bir sayfalık bilgi notunda projenin kapsamını, stüdyoya sağlayacağı katkıyı ve 2209-B için gerekenleri bulabilirsiniz. 15 dakikalık kısa bir görüşme için uygun bir zamanınız var mı?

Saygılarımla,
Muhammed Murad Chamaa
[Telefon] · [E-posta]
