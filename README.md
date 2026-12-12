# Kanca

**Blender → Godot canlı cutscene aktarımı ve glTF bake aracı.**

Kanca, Blender'da kurgulanan sinematik sahneleri çalışan bir Godot sahnesine yeniden yükleme olmadan aktarır; kamera kesmelerini ve NLA zamanlamasını korur; aynı sahneyi tek tıkla deterministik glTF + `cutscene.json` olarak dışa aktarır.

> Durum: **çalışan prototip** (Ekim 2026). Canlı senkronizasyon çekirdeği, LOD, bake ve Godot çalışma-zamanı istemcisi uçtan uca çalışıyor; ölçüm harness'ı (E1/E3/E4) koşuyor. Canlı↔bake yakınsaması (E2), LOD kazancı ve 30 dakikalık soak sıradaki adım.

## Neden?

Blender'da bir cutscene değiştiğinde Godot tarafında export → import → sahneyi yeniden yükle → kamera kesmelerini elle kur döngüsü tekrarlanır. Kanca bu döngüyü canlı, artımlı senkronizasyona çevirir; "Bake" ile kalıcı çıktı verir.

## Bugün çalışanlar

| Alan | Durum |
|---|---|
| Tel protokolü | Python ve GDScript codec'leri 24 golden vektörde **bayt-bayt aynı** |
| El sıkışma | `HELLO` → `HELLO_ACK` → `SCENE_RESET`/`SHOTS` → `WELCOME` → tam durum |
| Delta | Düğüm başına `(node_id, kind)` revizyon + ACK; yalnızca ACK edilmemiş revizyon gönderilir |
| Canlı sahne | Transform, tam mesh, ışık, kamera, Principled BSDF materyali, animasyon klibi, kesme listesi |
| Animasyon | Action/NLA f-curve'ları FPS'te **bir kez** örneklenip `CLIP` olarak gider; Godot'ta yerel oynar, `TIME_SYNC` ile hizalanır (40 ms üzeri sert `seek`) |
| Zaman | 10 Hz `TIME_SYNC` + `PING/PONG` RTT; 40 ms üzeri sert `seek`, altında %20 yumuşak düzeltme |
| Kamera kesmeleri | Blender timeline marker'ları → shot listesi → Godot'ta `Camera3D.current` |
| LOD | İstemci talan, üç seviye (LOD0 tam, LOD1 Decimate 0.35, LOD2 Decimate 0.12): piksel yarıçapı eşikleri 200/80 px, hysteresis (0.85/1.15), 150 ms bekleme; çok düşük poligonlu mesh'ler için boş "kullanılamaz" yanıtı |
| Bake | Headless GLB + `cutscene.json` + Godot `EditorScenePostImport` ile `KancaBakedPlayer` |
| Testler | Codec (iki dil), Blender headless (snapshot/sargı/LOD/bake), canlı sunucu↔Godot turu |

Shading'in doğru görünmesi için mesh'ler Blender'ın **köşe (split) normalleri** ile gönderilir ve sarım yönü Godot'a çevrilir; düz gölgeli bir küp böylece yumuşak gradyan yerine keskin kenarlarla çizilir (bkz. `docs/protocol.md` §4.3).

Cloth, dokulu/çok yuvalı materyaller, bileşen sistemi **gelecek çalışma**; shader baking, Geometry Nodes, Quadify, Unity uyumu ve kuantum fikirleri **kapsam dışı**. `godot_addon/.../cloth_bridge.gd` yalnızca arayüz taslağıdır.

## F-16 kalkış sinematiği

12 saniyelik, dört kameralı bir kalkış: pist, art yakıcı, burun kaldırma ve tırmanış. Uçak
modeli repoda değildir; önce `demo/godot_project/assets/aircraft/SOURCE.md` ile
`demo/blender/kanca_aircraft_live.blend` üretilmiş olmalıdır.

```bash
blender -b --factory-startup -P demo/blender/build_aircraft_cinematic.py
blender -b demo/blender/kanca_f16_cinematic.blend -P demo/blender/bake_demo.py -- --out demo/godot_project/bake/cinematic
```

- **Canlı:** Studio'da sahne olarak `demo/blender/kanca_f16_cinematic.blend` seç, *Canlı
  önizlemeyi başlat* (düzenleyerek çalışmak için *Blender'da düzenle*).
- **Godot editöründe:** `demo/godot_project` projesini aç, `cinematic.tscn` sahnesini aç ve
  **F6** ile oynat. Bu sahne bake çıktısını kullanır; Blender'daki değişikliği görmek için
  yeniden bake et. Bake gerektirmeyen canlı görünüm için `live.tscn` sahnesini aç.

## Mimari

```
┌────────────────────────────┐            ┌────────────────────────────┐
│ Blender eklentisi          │   TCP      │ Godot eklentisi            │
│  depsgraph → kirli küme    │  loopback  │  KancaRuntime (autoload)   │
│  timers → birleştirme      │ ─────────▶ │   ├─ KancaProtocol         │
│  KancaServer (2 thread)    │ küçük-     │   ├─ KancaRegistry         │
│  revision/ACK tablosu      │ endian     │   ├─ KancaApplier          │
│  Decimate LOD üretimi      │ ◀───────── │   ├─ KancaDirector         │
│  Bake → GLB + sidecar      │ ACK/PING/  │   └─ KancaLodManager       │
└────────────────────────────┘ LOD istek  └────────────────────────────┘
```

Protokol şartnamesi: [`docs/protocol.md`](docs/protocol.md) · makine-okunur şema: [`protocol/schema.json`](protocol/schema.json).

## Uygulama: Kanca Studio

Kanca'yı iki terminalden yönetmek yerine tek pencereden açabilirsin: **Kanca Studio**, Blender'ı arka planda (headless) sunucu olarak başlatır, port açılınca Godot önizlemesini kendisi açar, bake'i çalıştırır ve tüm çıktıyı tek günlükte gösterir.

```bash
python3 app/kanca_studio.py        # doğrudan çalıştır
./app/install_desktop.sh           # uygulama menüsüne "Kanca Studio" olarak kur
```

`install_desktop.sh` yalnızca `~/.local/share/applications/kanca-studio.desktop` yazar (kaldırmak için dosyayı sil); sistem genelinde hiçbir şey değiştirmez. Kurulumdan sonra menüden ya da `gtk-launch kanca-studio` ile açılır.

| Düğme | Ne yapar |
|---|---|
| **Canlı önizlemeyi başlat** | `blender -b <sahne> -P demo/blender/start_live.py` ile sunucuyu başlatır, port dinlemeye başlayınca Godot editörünü `live.tscn` ile açar; sahne editörün 3D görünümünde ve alttaki **Kanca Canlı** panelinde canlı görünür (oyun penceresi açılmaz) |
| **Godot önizlemesini aç** | Yalnızca Godot; çalışan bir sunucuya bağlanır |
| **Godot editörü** | Godot editöründe canlı sahneyi (`live.tscn`) açar (`Ctrl+Shift+G`); **Proje klasörünü aç** yanındaki düğme klasörü dosya yöneticisinde açar |
| **Blender'ı aç (düzenleme)** | Sahneyi normal Blender arayüzünde açar; `N` paneli → **Kanca** → *Start Live Sync* |
| **Bake** | `demo/godot_project/bake/` altına GLB + `cutscene.json` üretir; Godot projesi içinde olduğu için import kendiliğinden tetiklenir |
| **Demo sahnesini oluştur** | Prosedürel demo sahnesini `demo/blender/kanca_demo.blend` yoluna yeniden üretir ve seçer; seçili dosyana dokunmaz (temiz klonda bu dosya yoktur) |
| **Hepsini durdur** | Başlattığı süreçleri `SIGTERM`, gerekirse `SIGKILL` ile kapatır; Godot editörü ile düzenleme için açılan Blender bağımsız çalışır ve açık kalır |

`blender -b` ile başlatılan sunucuda Blender'ın zaman çizelgesi kendi kendine ilerlemez (`bpy.context.screen` yoktur), bu yüzden `start_live.py` zaman otoritesini duvar saatine bırakır: kesmeler döner, klipler Godot'ta yerel oynar. Sanatçının kendi penceresinde ise zaman çizelgesi otoritedir — animasyonun akması için Blender'da oynatmayı başlat. `--no-play` eski (donuk) davranışı, `--no-loop` ise son karede durmayı seçer.

Pencere kapanınca süreçler de kapanır. Blender/Godot `PATH` dışındaysa `QSettings` anahtarlarından (`blender`, `godot`) yol verilebilir; varsayılan olarak `blender` ve `godot` komutları kullanılır. Gereksinim: `PySide6` (yalnızca bu arayüz için; çekirdek ve testler onsuz çalışır).

## Hızlı başlangıç

### 1. Blender eklentisi

```bash
cd blender_addon && zip -r kanca.zip kanca
```

Blender → `Edit > Preferences > Add-ons > Install from Disk…` → `kanca.zip` → **Kanca Live Sync**'i etkinleştir. View3D kenar çubuğunda (`N`) **Kanca** sekmesi açılır: port ve "Start Live Sync".

### 2. Demo sahnesi

```bash
blender -b --factory-startup -P demo/blender/build_demo_scene.py -- \
  --out "$PWD/demo/blender/kanca_demo.blend"
```

Sahne prosedüreldir (indirilen varlık yok): 18 düğüm, 3 kamera, 2 ışık, 4 kesme, animasyonlu küre.

### 3. Godot projesi

`demo/godot_project` projesini Godot 4.7 ile aç, `F5`. HUD'daki **Connect** düğmesi (veya `--kanca-connect` bayrağı) `KancaRuntime` autoload'una bağlanır; sahne yeniden yüklenmeden Blender'daki değişiklikler görünür.

Önizleme **Forward+** ile çalışır (MSAA 3D, ACES ton eşleme, SSAO, glow, sky) ve bakım için sahneyi döndürebilirsin: **C** inceleme kamerasını açar/kapatır, **sol tık sürükle** yörüngede döndürür, **sağ tık** veya **Shift+sol tık** kaydırır, **tekerlek** yakınlaştırır, **F** başlangıç görünümüne döner. İnceleme kamerası açıkken shot yönetmeni kamerayı değiştirmez; kapatınca geçerli shot'ın kamerası geri gelir.

Kendi projene kurmak için `godot_addon/addons/kanca` klasörünü projenin `addons/` dizinine kopyala, `Project > Project Settings > Plugins`'ten etkinleştir. Eklenti `KancaRuntime` autoload'unu kendisi ekler.

### 4. Bake

Blender panelindeki **Bake** düğmesi ya da aynı işlevi çağıran betik:

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/bake_demo.py -- \
  --out "$PWD/demo/godot_project/bake"
```

Çıktı: `demo/godot_project/bake/KancaDemo.glb` + `cutscene.json`. Godot `.glb`'yi import ederken `import/bake_post_import.gd` yan dosyayı okur; düğüm kimlikleri `kanca_id` extras'ından eşlenir, nesne başına yazılan glTF animasyonları tek bir `KancaBaked` klibinde birleştirilir ve sahneye `KancaBakedPlayer` eklenir. Bu script proje ayarında (`importer_defaults`) varsayılan olduğu için ek adım gerekmez.

## Komut satırı ve yapılandırma

Godot çalışma zamanı `user://kanca.cfg` dosyasını okur (`host`, `port`, `auto_connect`); plugin dock'u bu dosyayı yazar. Bayraklar `--` sonrasına verilir:

```
--kanca-host 127.0.0.1   --kanca-port 7777
--kanca-connect          --kanca-lod-off
--kanca-lod-level 0|1|2|auto   (tüm mesh'leri bir seviyeye sabitle)
--kanca-quit-after 6     # smoke/bench için
```

Blender tarafı: `kanca.preferences` içinde port, otomatik başlatma, LOD üretimi ve güncelleme hızı sınırları.

## Testler

```bash
./tests/smoke.sh          # sekiz süit: python-codec, gdscript-codec/-applier, blender-pipeline/-server, live-roundtrip, studio-app, bake-roundtrip
./tests/smoke.sh --quick  # Blender olmadan
```

| Süit | Ne doğrular |
|---|---|
| `tests/protocol/test_roundtrip.py` | Python codec + golden baytlar + sınır durumları |
| `tests/godot_project/protocol_conformance.gd` | GDScript codec aynı vektörlerde aynı baytlar |
| `tests/godot_project/applier_conformance.gd` | Kamera/ışık yönelimi: Blender'dan alınan altın kuaterniyon kamerayı hedefe, mesh düğümünü ham eşleniğe yerleştirir |
| `tests/blender/smoke.py` | Snapshot, köşe normalleri, Godot sargı yönü, Decimate LOD, GLB + sidecar |
| `tests/blender/live_server.py` | Gerçek `dirty.KancaRuntime` sunucusu: tam durum, transform/ışık/kamera/mesh revizyonları, `CLIP` ve key düzenlemesinde klip yenilenmesi, PING, LOD isteği |
| `tests/integration/run_live_smoke.py` | Gerçek soket üzerinden sunucu↔Godot: ACK'ler, kesmeler, istemci talan LOD, klip oynatma ve zaman hizası (drift < 40 ms) |
| `tests/app/studio_smoke.py` | Kanca Studio'nun süreç kontrolü: headless sunucuyu başlatır, portu ve durum etiketini doğrular, temiz kapatır (offscreen Qt) |
| `tests/bake/check_bake.py` | Bake → Godot import → baked player: GLB'de animasyon ve `kanca_id` extras, yan dosya tutarlılığı, `KancaBakedPlayer`ın eklenmesi, animasyonların tek klipte birleşmesi, kesme/poz eşleşmesi |

`tests/smoke.sh` çıktısı `passed=N skipped=N failed=0` ile bitmelidir; Blender veya Godot yoksa ilgili süit `skip` olur, diğerleri yine çalışır.

## Ölçüm

Kabul ölçütlerini (`docs/acceptance.md` §2) ölçen harness `bench/` altındadır; tanımlar
ve sınırlar `bench/README.md`'de.

```bash
python3 bench/harness/run.py --exp e1 --reps 5     # düzenleme → tel üzerinde kare
python3 bench/harness/run.py --exp e3              # tam anlık görüntü vs delta
python3 bench/harness/run.py --exp e4 --minutes 30 # soak (uzun)
```

İlk ölçüm (tek makine, loopback, 100 düğüm, 20 Hz düzenleme; ayrıntı ve sınırlar
[`docs/olcum-sonuclari.md`](docs/olcum-sonuclari.md)):

| Deney | Sonuç |
|---|---|
| E1 gecikme | p50 **4.1 ms**, p95 **19.3 ms** (kabul: p95 ≤ 100 ms), RTT 0.4 ms |
| E1 (ACK her karede) | p50 4.2 ms, p95 52.7 ms — 50 ms'lik ACK toplaması kuyruğu küçültüyor |
| E2 canlı ↔ bake | kesme uyuşmazlığı 0; konum/ölçek hatası 0, dönüş 9.7×10⁻⁶° |
| E3 bant genişliği | tam durum 202 KiB, delta **68 B/düzenleme** |
| E5 LOD kazancı | üçgen **−65 %**, bayt **−64.9 %** (eşikler %20 / %25) |
| E4 soak (60 s doğrulama) | RSS +1.7 MB, 1 yeniden bağlanma |

Kesme zamanlama hatası (≤ 1 kare) ve bake süresi henüz ölçülmedi; 30 dakikalık soak
`--exp e4` ile ayrıca koşulur.

## Repo düzeni

```
app/                       Kanca Studio masaüstü kontrol paneli (PySide6)
blender_addon/kanca/       Blender eklentisi (bpy erişimi yalnızca blender_api.py'de)
godot_addon/addons/kanca/  Godot eklentisi (runtime/, plugin, import/)
protocol/                  schema.json + golden vektörler
demo/blender/              Prosedürel demo sahnesi
demo/godot_project/        Çalışan demo (addons/kanca → symlink)
tests/                     Codec, Blender, entegrasyon, bake, smoke.sh
bench/                     Ölçüm harness'ı (E1 gecikme, E3 bant genişliği, E4 soak)
docs/                      Tanım, protokol, kabul ölçütleri, 2209-A analizi
evrak/tez/                 LaTeX tez kaynakları (thesis/ yalnızca plan notu)
```

## Gereksinimler

- Blender 5.2 LTS (4.2+ hedefi; `parent_recursive` gibi 5.x kaldırmaları ele alındı)
- Godot 4.7 (demo Forward+ ile çalışır; `mobile` yöntemi proje ayarlarında tanımlı)
- Linux geliştirme ortamı; Blender'ın kendi Python'u, testler için sistem Python 3.11+

## Lisans

MIT. Üçüncü taraf bileşenler ve varlık lisansları [`LICENSES.md`](LICENSES.md) dosyasında.

## İletişim

Muhammed Murad Chamaa — [e-posta]
