<p align="center">
  <img src="docs/images/logo.svg" alt="Kanca logosu" width="112">
</p>

<h1 align="center">Kanca-Tool</h1>

<p align="center">
  <b>Blender'dan Godot'a canlı cutscene aktarımı ve deterministik glTF bake</b>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT lisansı"></a>
  <a href="https://github.com/MmuradC/Kanca-Tool/releases/latest"><img src="https://img.shields.io/badge/sürüm-v0.1.0-success" alt="Sürüm 0.1.0"></a>
  <img src="https://img.shields.io/badge/Blender-5.2%2B-orange" alt="Blender 5.2 veya üzeri">
  <img src="https://img.shields.io/badge/Godot-4.7%2B-blue" alt="Godot 4.7 veya üzeri">
</p>

<p align="center">
  <a href="#özellikler">Özellikler</a> |
  <a href="#vitrin">Vitrin</a> |
  <a href="#kurulum">Kurulum</a> |
  <a href="#hızlı-başlangıç">Hızlı başlangıç</a> |
  <a href="#dokümantasyon">Dokümantasyon</a> |
  <a href="#testler">Testler</a> |
  <a href="CHANGELOG.md">Changelog</a>
</p>

## Kanca nedir?

Kanca, Blender'da kurgulanan sinematik sahneleri çalışan bir Godot sahnesine
yeniden yükleme olmadan aktarır. Kamera kesmelerini, NLA zamanlamasını ve temel
sahne verisini korur. Aynı sahne tek komutla deterministik GLB + `cutscene.json`
olarak da dışa aktarılabilir.

Kanca üç parçadan oluşur:

- **Blender eklentisi:** sahne değişikliklerini toplar, LOD üretir ve ikili TCP
  üzerinden yayınlar.
- **Godot eklentisi:** gelen sahneyi canlı uygular, zamanı senkronize eder ve
  bake çıktısını `KancaBakedPlayer` olarak oynatır.
- **Kanca Studio:** Blender sunucusu, Godot önizlemesi ve bake işlemlerini tek
  masaüstü penceresinden yönetir.

> **Sürüm 0.1.0.** Canlı senkronizasyon, LOD, bake, Godot çalışma zamanı, Studio,
> protokol testleri ve E1-E6 ölçüm harness'ı çalışıyor. Bilinen açık konular
> `docs/acceptance.md` ve `bench/README.md` dosyalarında dürüstçe listelenmiştir.

## Özellikler

- **Canlı cutscene aktarımı.** Blender'daki transform, mesh, ışık, kamera,
  materyal ve animasyon klipleri Godot'ta sahne yeniden yüklenmeden görünür.
- **Kamera kesmeleri.** Blender timeline marker'ları Godot'ta etkin kamerayı
  değiştirir; canlı ve bake yolları aynı shot listesini kullanır.
- **Delta ve ACK.** Her düğüm için revizyon tutulur; yalnızca onaylanmamış
  değişiklikler gönderilir.
- **Zaman senkronizasyonu.** 10 Hz `TIME_SYNC`, PING/PONG RTT ölçümü, 40 ms
  üzerinde sert seek ve altında yumuşak düzeltme.
- **LOD.** Talan istemcide yapılır; LOD0, LOD1 ve LOD2 için piksel yarıçapı
  eşikleri ve histerezis uygulanır.
- **Deterministik bake.** GLB + `cutscene.json` ve Godot post-import script'i
  ile kalıcı `KancaBakedPlayer`.
- **Kanca Studio.** Blender ve Godot süreçlerini başlatır, port bekler, bake
  çalıştırır ve günlükleri tek pencerede gösterir.
- **Varlık gerektirmeyen demo.** Prosedürel sahne ve bir komutla üretilen
  minimal Godot örneği.

## Vitrin

### Blender'da sahne

![Blender içinde Kanca sahnesi](docs/images/blender-scene.png)

### Godot'ta canlı önizleme

![Godot içinde canlı Kanca önizlemesi](docs/images/godot-live.png)

Serbest inceleme kamerasında sahne:

![Godot serbest kamera görünümü](docs/images/godot-review.png)

### Kanca Studio

![Kanca Studio kontrol paneli](docs/images/kanca-studio.png)

### Mimari

![Kanca mimari şeması](docs/images/architecture.png)

Blender eklentisi değişiklikleri toplar; Godot runtime gelen mesajları kayıt
defterine, yönetmene ve LOD yöneticisine dağıtır. Protokol şartnamesi
[`docs/protocol.md`](docs/protocol.md), makine-okunur şema
[`protocol/schema.json`](protocol/schema.json) dosyasındadır.

## Kurulum

İki kurulum yolu vardır:

| | Hazır paket | Kaynaktan |
|---|---|---|
| Kimin için | Hemen denemek isteyenler | Geliştirme veya özelleştirme |
| Gereksinim | Blender + Godot, Python 3.11+ | Aynı araçlar + Git |
| Çıktı | Sürüm arşivi ve kurulum scriptleri | Doğrudan çalışma kopyası |

### Seçenek 1: Hazır paket

[Son sürüm](https://github.com/MmuradC/Kanca-Tool/releases/latest) sayfasından
sisteminize uygun arşivi indirin:

| Dosya | İçerik |
|---|---|
| `kanca-tool-0.1.0.zip` | Tüm kaynak, eklentiler, demo, testler ve dokümanlar |
| `kanca-blender-addon-0.1.0.zip` | Blender'a `Install from Disk` ile kurulabilir eklenti |
| `kanca-godot-addon-0.1.0.zip` | Godot projesine açılabilir eklenti |

Tam paketi açıp doğrulayın:

```bash
unzip kanca-tool-0.1.0.zip
cd kanca-tool-0.1.0
python3 verify.py
```

Blender eklentisini kullanıcı klasörüne kurun:

```bash
python3 install.py --blender-addon
```

Blender'da `Edit > Preferences > Add-ons` bölümünden **Kanca Live Sync**
eklentisini etkinleştirin. Godot eklentisini bir projeye eklemek için:

```bash
python3 install.py --godot-project /yol/proje
```

Ardından Godot'ta `Project > Project Settings > Plugins` bölümünden eklentiyi
etkinleştirin. Eklenti `KancaRuntime` autoload'unu kendisi ekler.

Linux'ta uygulama menüsü kısayolları için:

```bash
./app/install_desktop.sh
```

### Seçenek 2: Kaynaktan

```bash
git clone https://github.com/MmuradC/Kanca-Tool.git
cd Kanca-Tool
python3 verify.py
```

Blender eklentisini zip olarak üretip `Install from Disk` ile kurabilirsiniz:

```bash
mkdir -p dist
cd blender_addon
zip -r ../dist/kanca-blender-addon.zip kanca
```

Kanca Studio için PySide6 gerekir:

```bash
python3 -m pip install PySide6
python3 app/kanca_studio.py
```

Ayrıntılı adımlar, Windows/macOS notları ve kaldırma için
[`docs/install.md`](docs/install.md) dosyasına bakın.

## Hızlı başlangıç

### 1. Minimal cutscene örneği

Tek komutla Blender sahnesini üretin, Godot projesine bake edin ve Godot varsa
headless import ile doğrulayın:

```bash
./examples/minimal-cutscene/build.sh
```

Çıktı `examples/minimal-cutscene/out/` altında oluşur. Godot 4.7'de
`godot_project` klasörünü açın, `minimal_cutscene.tscn` sahnesini seçin ve
**F6** ile oynatın.

### 2. Prosedürel demo

```bash
blender -b --factory-startup -P demo/blender/build_demo_scene.py -- \
  --out demo/blender/kanca_demo.blend
```

Demo 18 düğüm, 3 kamera, 4 kesme ve animasyonlu düğümlerden oluşur. Harici bir
model indirmez.

### 3. Canlı önizleme

1. Kanca Studio'yu açın: `python3 app/kanca_studio.py`
2. Sahne olarak `demo/blender/kanca_demo.blend` dosyasını seçin.
3. **Canlı önizlemeyi başlat** düğmesine basın.
4. Godot projesi `live.tscn` ile açılır ve Blender'daki değişiklikleri gösterir.

Studio olmadan iki terminal kullanılabilir:

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/start_live.py
godot --path demo/godot_project -- --kanca-connect
```

### 4. Bake

Blender panelindeki **Bake** düğmesi ya da:

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/bake_demo.py -- \
  --out demo/godot_project/bake
```

Godot projesi `.glb` dosyasını import ederken `bake_post_import.gd` yan
`cutscene.json` dosyasını okur ve `KancaBakedPlayer` düğümünü oluşturur.

### F-16 sinematik demosu

12 saniyelik, dört kameralı kalkış demosu opsiyonel bir uçak modeli kullanır.
Model repoda yoktur; kaynağı ve üretim adımları
[`demo/godot_project/assets/aircraft/SOURCE.md`](demo/godot_project/assets/aircraft/SOURCE.md)
dosyasında yazılıdır.

```bash
blender -b --factory-startup -P demo/blender/build_aircraft_cinematic.py
blender -b demo/blender/kanca_f16_cinematic.blend -P demo/blender/bake_demo.py -- \
  --out demo/godot_project/bake
```

## Kanca Studio

Studio, Blender'ı arka planda başlatır, port açılınca Godot önizlemesini açar,
bake işlemini çalıştırır ve çıktıları tek günlükte gösterir.

| Düğme | Görevi |
|---|---|
| Canlı önizlemeyi başlat | Headless Blender sunucusunu başlatır ve Godot editörünü açar |
| Godot önizlemesini aç | Çalışan sunucuya bağlanır |
| Godot editörü | `live.tscn` sahnesini editörde açar |
| Blender'ı aç | Sahneyi normal Blender penceresinde açar |
| Bake | GLB + `cutscene.json` üretir |
| Demo sahnesini oluştur | Prosedürel demo `.blend` dosyasını üretir |
| Hepsini durdur | Başlattığı süreçleri kapatır |

Başsız Blender sunucusunda zaman otoritesi duvar saatidir. Sanatçının kendi
penceresinde ise Blender zaman çizelgesi otoritedir ve animasyonun akması için
oynatma başlatılmalıdır.

## Özellik durumu

| Alan | Durum |
|---|---|
| Tel protokolü | Python ve GDScript codec'leri 24 golden vektörde bayt-bayt aynı |
| El sıkışma | `HELLO`, `HELLO_ACK`, sahne sıfırlama, shot listesi ve tam durum |
| Delta | Düğüm ve tür başına revizyon, ACK ve yalnızca onaysız revizyon gönderimi |
| Canlı sahne | Transform, mesh, ışık, kamera, Principled BSDF, animasyon klibi |
| Animasyon | Action/NLA f-curve'ları FPS'te bir kez örneklenir ve `CLIP` olarak gider |
| Zaman | 10 Hz `TIME_SYNC`, RTT ölçümü, 40 ms üzeri sert seek |
| Kamera kesmeleri | Blender marker'ları Godot'ta `Camera3D.current` değerini değiştirir |
| LOD | Talan istemcide, LOD0/LOD1/LOD2, histerezis ve 150 ms bekleme |
| Bake | GLB + `cutscene.json` + `KancaBakedPlayer` |
| Testler | Codec, Blender headless, GDScript conformance, live, Studio ve bake |

Cloth, dokulu/çok yuvalı materyaller ve bileşen sistemi gelecek çalışmadır.
Shader baking, Geometry Nodes, Quadify ve Unity uyumu kapsam dışıdır.

## Uyumluluk

| Bileşen | Doğrulanan | Not |
|---|---|---|
| Blender | 5.3.1 | Eklenti `bl_info` alt sınırı 4.2; önerilen 5.2+ |
| Godot | 4.7.2 | Proje `4.7` ve Forward+ özelliklerini kullanır |
| Python | 3.14.10 | Testler ve Studio için alt sınır 3.11 |
| PySide6 | 6.12.1 | Yalnızca Kanca Studio için isteğe bağlı |
| İşletim sistemi | Linux | Masaüstü kurulum scripti Linux içindir |

Blender ve Godot komutları `PATH` dışındaysa Studio ayarlarından yolları
değiştirebilir veya `verify.py --blender /yol/blender --godot /yol/godot`
kullanabilirsiniz.

## Dokümantasyon

- [Kurulum](docs/install.md)
- [Sorun giderme](docs/troubleshooting.md)
- [Testler](docs/testing.md)
- [Protokol şartnamesi](docs/protocol.md)
- [Kabul ölçütleri](docs/acceptance.md)
- [Ölçüm sonuçları](docs/olcum-sonuclari.md)
- [Benchmark harness'ı](bench/README.md)
- [Güvenlik](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Testler

```bash
./tests/smoke.sh
./tests/smoke.sh --quick
```

`tests/smoke.sh` dokuz süiti çalıştırır:

| Süit | Doğruladığı alan |
|---|---|
| `python-codec` | Python codec, golden baytlar ve sınır durumları |
| `gdscript-codec` | GDScript codec'in aynı vektörlerde aynı baytları üretmesi |
| `gdscript-applier` | Kamera/ışık yönelimi ve mesh dönüşümü |
| `gdscript-lod` | LOD seviyeleri ve histerezis |
| `blender-pipeline` | Snapshot, normaller, sarma yönü, LOD ve bake |
| `blender-server` | Canlı sunucunun tam durum, delta, klip ve PING davranışı |
| `live-roundtrip` | Gerçek soket üzerinden sunucu-Godot turu ve zaman hizası |
| `studio-app` | Studio süreç başlatma, port bekleme ve temiz kapatma |
| `bake-roundtrip` | GLB, sidecar, import ve `KancaBakedPlayer` doğrulaması |

Blender veya Godot eksikse ilgili süit `skip` olur. Paketleme ve sürüm testi
ayrıca çalıştırılabilir:

```bash
python3 -m unittest tests/test_release.py -v
```

## Ölçümler

Kabul ölçütlerini ölçen harness `bench/` altındadır. Tanımlar, sınırlar ve ham
veri `bench/README.md` ve `bench/results/` altında tutulur.

| Deney | Sonuç |
|---|---|
| E1 gecikme | p50 **4.1 ms**, p95 **19.3 ms** (kabul: p95 ≤ 100 ms), RTT 0.4 ms |
| E1, ACK her karede | p50 4.2 ms, p95 52.7 ms; ACK toplaması kuyruğu küçültüyor |
| E2 canlı-bake | Kesme uyuşmazlığı 0; konum/ölçek hatası 0; dönüş 9.7×10⁻⁶°; bake 0.13 s |
| E3 bant genişliği | Tam durum 202 KiB; delta 68 B/düzenleme; oran yaklaşık 3.0×10³ |
| E4 soak | 60 s doğrulama: RSS +1.7 MB. 30 dk: RSS +34.3 MB, 102 düğüm sabit |
| E5 LOD | Üçgen −%65, bayt −%64.9; boş yanıt 0 |
| E6 alternatifler | Karşılaştırma verisi `bench/results/e6-alternatives.csv` içinde |

Bilinen açıklar: döngü sarmasında kesme zamanı 1 kareyi aşabiliyor; 30 dakikalık
soak süreç logu saklanmadı; E5 yalnızca tek LOD oranı ölçüyor. Bunlar kabul
dokümanında açıkça işaretlidir.

## Repo düzeni

```text
app/                       Kanca Studio masaüstü kontrol paneli
blender_addon/kanca/       Blender eklentisi
godot_addon/addons/kanca/  Godot eklentisi ve çalışma zamanı
protocol/                  JSON şeması ve golden vektörler
demo/                      Prosedürel Blender ve Godot demosu
examples/                  Minimal cutscene örneği
tests/                     Codec, Blender, Godot, live, Studio ve bake testleri
bench/                     E1-E6 harness'ı ve ham sonuçlar
docs/                      Kurulum, protokol, test, kabul ve ölçüm belgeleri
evrak/                     Tez, sunum ve 2209-A kaynakları
.github/workflows/         CI ve sürüm iş akışları
```

## Paketleme ve sürümler

Sürüm numarası `VERSION` dosyasından okunur. Paketleri yeniden üretmek için:

```bash
python3 build_package.py --out dist
```

Komut üç arşiv ve `SHA256SUMS` üretir. `v*` etiketi push edildiğinde GitHub
Actions aynı paketleri oluşturur ve release'e yükler. Ayrıntılar
[`CHANGELOG.md`](CHANGELOG.md) dosyasındadır.

## Katkı ve destek

Hata bildirimi ve öneriler için GitHub issue'larını kullanın. Değişiklik
göndermeden önce `python3 verify.py`, `./tests/smoke.sh` ve
`python3 -m unittest tests/test_release.py -v` komutlarını çalıştırın.

## Lisans

MIT. Üçüncü taraf bileşenler ve varlık lisansları
[`LICENSES.md`](LICENSES.md) dosyasındadır.
