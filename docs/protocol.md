# Kanca Tel Protokolü — v0.1 (taslak)

> Durum: taslak. Bu şartname, Blender (sunucu) ile Godot (istemci) arasındaki ikili protokolü tanımlar. Protokoldeki her değişiklik `protocol/schema.json` sürümünü artırır ve golden vektörleri günceller.

## 1. Kapsam ve varsayımlar

- Tek istemci, tek sunucu, **loopback** bağlantı (MVP).
- Taşıma: TCP, `TCP_NODELAY`, küçük-endian.
- Amaç: cutscene verisinin (transform, kamera, ışık, mesh, animasyon klipleri, kesme listesi) artımlı ve zaman doğruluğu yüksek biçimde aktarılması.
- Kimlik doğrulama/şifreleme MVP kapsamı dışıdır; uzak makine senaryosu gelecek çalışmadır.

## 2. Çerçeve (frame)

Her mesaj tek bir TCP çerçevesidir:

```
+--------+--------+--------+------------------+
| u32 len| u16 op | u32 seq|     payload      |
+--------+--------+--------+------------------+
  4 byte   2 byte   4 byte   len - 6 byte
```

- `len`: `op` + `seq` + `payload` toplam bayt sayısı (yani 6 + payload).
- `seq`: gönderen tarafın monoton artan sıra numarası (u32, sarmalanır).
- Maksimum payload: 16 MiB. Daha büyük mesh'ler parçalanır (`MESH_REPLACE` + `chunk_index`).
- Alıcı, tamponunda `4 + len` bayt birikmeden mesajı işlemez.
- İsteğe bağlı CRC32, hata ayıklama modunda payload sonuna eklenir (varsayılan kapalı).

## 3. El sıkışma

### 3.1 `HELLO` (istemci → sunucu)
| Alan | Tip | Not |
|---|---|---|
| magic | 4 bayt | `"KNC1"` |
| proto_min | u16 | istemcinin desteklediği en düşük sürüm |
| proto_max | u16 | en yüksek sürüm |
| uuid_len | u8 | |
| client_uuid | uuid_len bayt | UTF-8, kararlı istemci kimliği |
| last_generation | u32 | istemcinin en son gördüğü sahne nesli; 0 = yok |
| caps | u16 | bit maskesi (bit 0: LOD, bit 1: mesh bölge deltası, bit 2: JSON codec) |

### 3.2 `HELLO_ACK` (sunucu → istemci)
| Alan | Tip | Not |
|---|---|---|
| version | u16 | seçilen sürüm (major<<8 \| minor) |
| generation | u32 | sunucunun sahne nesli |
| fps | f32 | Blender sahne FPS'i |
| scene_len | u8 | |
| scene_name | scene_len bayt | UTF-8 |
| object_count | u32 | |

Sürüm uyuşmazlığında sunucu `ERROR{code=PROTO_MAJOR}` gönderip bağlantıyı kapatır.

### 3.3 `WELCOME` / `SCENE_RESET`
- `last_generation == generation` ise sunucu yalnızca ACK edilmemiş revizyonlardan delta gönderir.
- Değilse `SCENE_RESET{generation}` gönderilir; istemci kayıt defterini temizler, ardından `SHOTS`, `CLIP` ve tam durum mesajları gelir.
- `WELCOME{generation, shot_count, clip_count}`, tam durum akışının başladığını bildiren işarettir.

## 4. Mesajlar

| Opcode | Ad | Yön | Amaç |
|---:|---|---|---|
| 1 | `HELLO` | C→S | El sıkışma |
| 2 | `HELLO_ACK` | S→C | Sürüm/nesil/FPS |
| 3 | `WELCOME` | S→C | Tam durum başlangıcı |
| 4 | `SCENE_RESET` | S→C | Kayıt defterini sıfırla |
| 10 | `NODE_UPSERT` | S→C | Düğüm oluştur/güncelle (tip, ad, ebeveyn, kanca_id) |
| 11 | `NODE_REMOVE` | S→C | Düğüm kaldır |
| 12 | `TRANSFORM` | S→C | Konum/rotasyon/ölçek delta |
| 13 | `MESH_REPLACE` | S→C | Tam mesh (vertex/index) |
| 14 | `LIGHT` | S→C | Işık parametreleri |
| 15 | `CAMERA` | S→C | Kamera içsel parametreleri |
| 16 | `SHOTS` | S→C | Kesme listesi |
| 17 | `CLIP` | S→C | Animasyon klibi (örneklenmiş TRS) |
| 18 | `TIME_SYNC` | S→C | Zaman otoritesi |
| 19 | `PLAYSTATE` | S→C | Oynatma durumu |
| 20 | `LOD_REQUEST` | C→S | Seviye isteği |
| 21 | `LOD_VARIANT` | S→C | LOD mesh varyantı |
| 22 | `MATERIAL` | S→C | Principled BSDF yüzey özellikleri |
| 30 | `ACK` | C→S | Alınan revizyonlar |
| 31 | `ERROR` | İki yön | Hata kodu + mesaj |
| 32 | `PING` | C→S | RTT ölçümü |
| 33 | `PONG` | S→C | RTT yanıtı |
| 99 | `BYE` | İki yön | Temiz kapanış |

### 4.1 `NODE_UPSERT`
| Alan | Tip | Not |
|---|---|---|
| node_id | u32 | kararlı kimlik (Blender nesne UUID'sinin özeti) |
| parent_id | u32 | 0 = kök |
| node_type | u8 | 1=empty, 2=mesh, 3=camera, 4=light, 5=armature |
| name_len | u8 | |
| name | name_len bayt | UTF-8 |
| revision | u32 | içerik revizyonu |

### 4.2 `TRANSFORM`
| Alan | Tip | Not |
|---|---|---|
| node_id | u32 | |
| base_rev | u32 | delta'nın dayandığı ACK edilmiş revizyon; 0 = tam |
| new_rev | u32 | |
| changed_mask | u8 | bit0 konum, bit1 rotasyon, bit2 ölçek |
| values | f32[] | yalnızca maskede açık bileşenler (3/4/3) |

Rotasyon kuaterniyon Godot sırasıyla (x, y, z, w) gönderilir. Blender'ın
mathutils sırası (w, x, y, z) eksen dönüşümüyle (x, z, −y, w) olur.

**Yönelim (kamera ve ışık).** Kuaterniyon, geometriyle aynı eksen dönüşümüyle
(eşlenik) gönderilir; mesh düğümleri için bu doğrudur, çünkü vertex'ler de aynı
dönüşümle Godot eksenlerine taşınır. Kamera ve ışıkların yerel −Z'si bakış
eksenidir ve o eksen geometriyle birlikte dönmez: ham uygulandığında kamera
kendi yerel +Y'sine, yani 90° yukarı bakar. Bu yüzden istemci kamera/ışık
düğümlerine yerel X etrafında −90° ek döndürme uygular
(`applier.gd: VIEW_NODE_FIX`). `tests/godot_project/applier_conformance.gd` her
iki konvansiyonu Blender'dan alınan altın değerlerle sabitler.

### 4.3 `MESH_REPLACE`
| Alan | Tip | Not |
|---|---|---|
| node_id | u32 | |
| base_rev | u32 | |
| new_rev | u32 | |
| topology_hash | u32 | vertex/index yapısı özeti |
| flags | u8 | bit0 = normaller dahil |
| vertex_count | u32 | |
| index_count | u32 | |
| positions | f32[3×vertex_count] | |
| normals | f32[3×vertex_count] | yalnızca `flags` bit0 açıksa |
| indices | u32[index_count] | |

MVP'de tam değişim. Bölge deltası (`MESH_REGION`) stretch'dir ve ayrı opcode olarak eklenecektir.

Üçgen sargısı Godot kuralına göre **saat yönünde** gönderilir. Blender'ın
değerlendirilmiş mesh'i saat yönünün tersidir; dönüşüm bir özel dönme olduğu
için yön korunur ve indeks sırası gönderim sırasında çevrilir.

**Normaller (gölgeleme).** `mesh.vertices[i].normal` *ortalanmış* köşe
normalidir; düz gölgeli bir küp böylece Godot'a köşegen normallerle varır ve
yüzler gradyan + üçgen dikişleriyle çizilir. Bu yüzden sunucu köşe (loop)
normallerini kullanır ve aynı konum + aynı normali paylaşan köşeleri birleştirip
diğerlerini ayırır (`blender_api.mesh_payload`). Sonuç Blender viewport'uyla
birebir aynıdır: düz yüz düz, pürüzsüz yüz pürüzsüz kalır. Pürüzsüz mesh'lerde
paylaşım korunduğu için vertex sayısı artmaz.

### 4.4 `LIGHT`
| Alan | Tip |
|---|---|
| node_id | u32 |
| revision | u32 |
| light_type | u8 (point/sun/spot/area) |
| energy | f32 |
| color | f32[3] |
| spot_size | f32 |
| spot_blend | f32 |
| shadow_soft_size | f32 |

### 4.5 `CAMERA`
| Alan | Tip |
|---|---|
| node_id | u32 |
| revision | u32 |
| lens | f32 |
| sensor_width | f32 |
| shift_x | f32 |
| shift_y | f32 |
| clip_start | f32 |
| clip_end | f32 |
| active | u8 |

### 4.6 `SHOTS`
| Alan | Tip | Not |
|---|---|---|
| count | u16 | |
| shots | kayıt dizisi | her kayıt: `frame u32`, `time_s f64`, `camera_id u32`, `name_len u8`, `name` |

Kesme sınırları, `time_s` ile sıralıdır. Godot tarafı ikili arama ile aktif kamerayı seçer.

### 4.7 `CLIP`
| Alan | Tip | Not |
|---|---|---|
| node_id | u32 | |
| clip_name_len | u8 | |
| clip_name | UTF-8 | |
| action_hash | u32 | içerik değişmediyse tekrar gönderilmez |
| fps | f32 | |
| frame_start | i32 | |
| frame_end | i32 | |
| sample_count | u32 | örnek kare sayısı |
| samples | f32[10×sample_count] | kare başına `pos3, quat4, scale3`; kuaterniyon (x, y, z, w) |

MVP'de klipler `fps`'te örneklenir; Godot `AnimationPlayer` ile yerel oynatır. Büyük klipler parçalanabilir.

- **Zaman eşlemesi:** istemci, klip-içi yerel zamanı `t_local = clamp(t_scene − frame_start / fps, 0, length)` ile bulur; `length = (sample_count − 1) / fps`. `TIME_SYNC` her 10 Hz'te `t_scene`'i günceller; istemci 40 ms'den büyük farkta sert `seek`, oynatma durmuşsa `pause` + `seek` uygular. Klip kendi süresini aştığında son karede tutulur.
- **Sahiplik:** bir düğümde aktif klip varsa sunucu o düğüm için **canlı `TRANSFORM` deltası göndermez**; düğümün yerel TRS'si klibe aittir. Tam durum akışında (`WELCOME` sonrası) bir kez tam transform yine gönderilir; böylece klip düşse bile düğüm doğru pozda durur. Klip içeriği değişmediyse (aynı `action_hash`) yeniden gönderilmez.
- **İptal:** klibi olan bir düğümün action'ı Blender'da silinirse `sample_count = 0` olan bir `CLIP` gönderilir; istemci `AnimationPlayer`'ı kaldırır ve canlı `TRANSFORM` akışı yeniden geçerli olur.
- **Statik kanallar:** klipler pos/quat/scale'in tamamını taşır; f-curve'u olmayan kanallar o anki sabit değerleriyle örneklenir. Bu sabitler değiştiğinde (ör. yalnızca rotasyonu animasyonlu bir nesnenin taşınması) sunucu klibi yeniden örnekleyip yeni `action_hash` ile gönderir.
- **NLA (MVP):** bir düğümde tek aktif klip taşınır; action yoksa geçerli kareyi kapsayan NLA şeridi (yoksa ilk şerit) örneklenir. Çoklu şerit geçişleri gelecek çalışmadır.

### 4.8 `MATERIAL`
| Alan | Tip | Not |
|---|---|---|
| node_id | u32 | |
| revision | u32 | |
| base_color | f32[4] | Principled BSDF "Base Color", doğrusal RGBA |
| metallic | f32 | |
| roughness | f32 | |
| emission_color | f32[3] | |
| emission_strength | f32 | |

Yalnızca Principled BSDF köprülenir; değerler yoksa materyalin viewport rengine
(`diffuse_color`) düşülür. Düğüm başına tek materyal vardır: çok yuvalı bir
Blender mesh'inin ilk yuvası gönderilir. Materyal değişikliği düğümün
`revision`'ını artırır (mesh tespitiyle aynı hız sınırında, varsayılan 10 Hz),
böylece ACK/yeniden gönderim mantığı mesh ile aynıdır. Doku, alfa modları ve
Principled dışı düğüm grafikleri gelecek çalışmadır; istemci o durumda düz
renkli `StandardMaterial3D` kullanır.

### 4.9 `TIME_SYNC`
| Alan | Tip | Not |
|---|---|---|
| time_s | f64 | Blender sahne zamanı (saniye) |
| frame | i32 | kare numarası |
| speed | f32 | oynatma hızı |
| playing | u8 | 0/1 |

**Zaman otoritesi.** Etkileşimli Blender oturumunda `time_s` sahne zaman çizelgesinden gelir (`frame_current / fps`) ve yalnızca sanatçı oynatırken ilerler. `blender -b` (headless) modunda ekran ve dolayısıyla oynatma durumu yoktur; sunucu bu durumda zamanı **duvar saatinden türeten** bir saat kullanır (`blender_api.HeadlessClock`) ve `playing=1` bildirir. Aksi hâlde tek bir donmuş an gönderilir, yönetmen ilerlemez ve önizleme ilk kesmede kalır. Saat kare sürmek yerine yalnızca raporlanan zamanı üretir: animasyonlu düğümlerin pozu zaten `CLIP` örneklerinden gelir ve Godot'ta yerel oynar; böylece depsgraph her karede yeniden değerlendirilmez ve `.blend`'in geçerli karesi değişmez.

### 4.10 `ACK`
| Alan | Tip | Not |
|---|---|---|
| acked_seq | u32 | istemcinin son işlediği sunucu sırası |
| count | u16 | |
| entries | kayıt dizisi | `(node_id u32, revision u32, kind u8)`; kind: 0=node, 1=transform, 2=mesh, 3=light, 4=camera, 5=material |

Sunucu, her `(node_id, kind)` çifti için son ACK edilen revizyonu tutar ve deltayı buna göre üretir. Ayrı tür revizyonları, bir mesh mesajının transform ACK'ini yanlışlıkla ilerletmesini önler.

### 4.11 `ERROR`
| Alan | Tip | Not |
|---|---|---|
| code | u16 | 1=PROTO_MAJOR, 2=BAD_FRAME, 3=UNKNOWN_NODE, 4=INTERNAL |
| msg_len | u16 | |
| message | UTF-8 | kullanıcıya gösterilebilir |

## 5. Delta ve revizyon modeli

- Her düğümün `revision` değeri içerik değiştikçe artar; `TRANSFORM`, `MESH_REPLACE`, `LIGHT` ve `CAMERA` kendi `kind` ACK'ini taşır.
- Sunucu, **son ACK edilen `(node_id, kind)` revizyonuna** göre delta üretir (son gönderilene göre değil). Böylece:
  - paket kaybı veya kuyruk taşması sonraki delta'da telafi edilir,
  - yeniden bağlanmada tam anlık görüntüye gerek kalmaz,
  - istemci her mesajı sırayla işlemek zorunda kalmaz.
- `base_rev == 0` ise tam durum gönderilir.
- İstemci bilinmeyen `base_rev` görürse `ERROR{UNKNOWN_NODE}` yerine tam durum ister (`RESYNC_REQUEST` gelecekte; MVP'de `SCENE_RESET`).

## 6. Zaman senkronizasyonu

- İstemci 10 Hz'te `PING{client_us}` gönderir; sunucu `PONG{client_us, server_us}` döner.
- Ofset: `offset ≈ server_us − (client_us + rtt/2)`; EWMA (α=0.2).
- `TIME_SYNC` 10 Hz'te ve Blender kare değişiminde (30 Hz'e sınırlı) gönderilir.
- Godot yönetmeni: gelen `TIME_SYNC` değeri `rtt/2` ile çapalanır ve yerel olarak ekstrapole edilir; tahmin ile yeni senkron arasındaki fark 40 ms'den büyükse sert düzeltme (`HARD_SNAP`), değilse hatanın %20'si kadar yumuşak düzeltme (`SOFT_CORRECTION = 0.2`). Evre-kilitli (PLL) bir hız düzeltmesi gelecek çalışmadır.
- Kanonik zaman **saniye (f64)**; kare numarası kesme karşılaştırması için ayrıca taşınır.

## 7. Geri baskı ve öncelik

| Sınıf | Mesajlar | Politika |
|---|---|---|
| Yüksek | `TIME_SYNC`, `PLAYSTATE`, `CAMERA`, `SHOTS`, `TRANSFORM` | Asla düşürülmez; en son değer kazanır |
| Orta | `LIGHT`, `NODE_UPSERT/REMOVE` | Kuyrukta tutulur; birleştirilir |
| Düşük | `MESH_REPLACE`, `CLIP`, `LOD_VARIANT` | Sınırlı kuyruk; son kazanır; ACK'e göre yeniden üretilir |

- Yazıcı kuyruğu sınırlıdır (örn. sınıf başına 3 mesaj). Kuyruk dolarsa düşük öncelikli mesajlar birleştirilir veya atlanır; yüksek öncelikli mesajlar her zaman geçer.
- Control ve bulk kuyrukları ayrı olsa da yazıcı **küresel kuyruğa giriş sırasını** korur: bulk bir çerçeve, kendisinden önce kuyruğa giren control çerçevesini geçemez. Böylece bir düğümün `NODE_UPSERT`'i her zaman `MESH_REPLACE`'inden önce gider.
- İstemci, düğümü henüz oluşmamış bir `MESH_REPLACE` alırsa payload'ı bekletir, `NODE_UPSERT` gelince uygular ve ACK'i ancak ondan sonra gönderir. Aksi hâlde sunucu, hiç uygulanmamış bir revizyonu teslim edilmiş sayardı.
- MVP'de credit tabanlı akış yoktur; stretch olarak eklenebilir.

## 8. LOD akışı

1. İstemci, ekran-uzayı piksel yarıçapını hesaplar:
   `r_px = r_world * viewport_h / (2 * tan(fov/2) * distance)`
2. Üç seviye vardır: `LOD0` tam mesh, `LOD1` ve `LOD2` sunucunun Decimate varyantları (oranlar tam mesh'e göre `0.35` ve `0.12`, Blender eklenti tercihlerinden değiştirilebilir). İki eşik vardır: `LOD0|LOD1` için `200` px, `LOD1|LOD2` için `80` px. Her eşikte histerezis `0.85`: kabalaşma `t*0.85` altında (`170` / `68` px), incelme `t*1.15` üstünde (`230` / `92` px); her geçişten sonra en az 150 ms bekleme. Kamera uzağa kestiğinde istemci `LOD0`'dan doğrudan `LOD2`'ye inebilir; yalnızca gereken seviye istenir, beklerken eldeki en yakın ince seviye gösterilir.
   Tam mesh değişince (`MESH_REPLACE`) istemci önbellekteki varyantları atar ve yenilerini istemeden önce 1 s bekler; düzenlenen bir nesne her ara durumda sunucuya Decimate yaptırmaz.
3. Gereken seviye önbellekte yoksa `LOD_REQUEST{node_id, level}` gönderilir.
4. Sunucu `LOD_VARIANT{node_id, level, base_rev, topology_hash, flags, vertex_count, index_count, positions, normals, indices}` döner.
5. Arka plan aktörleri için güncelleme hızı 10-15 Hz'e düşürülür. Bu bir **istemci politikasıdır**: MVP'de `NODE_UPSERT` böyle bir alan taşımaz, hız sınırı sunucunun `mesh_hz`/`lod` tercihlerinde ve istemcinin LOD yöneticisindedir.
6. Sunucu bir seviyeyi üretemezse (`vertex_count=0`, `index_count=0`, `flags=0`) **boş** bir `LOD_VARIANT` döner. Bu, "bu düğüm için o seviye yok" demektir: istemci isteği kapatır, bir alt seviyede kalır ve o seviyeyi (ve üstünü) yeniden istemez. MVP'de Decimate, `MIN_TRIANGLES = 256` altındaki mesh'lerde anlamlı sonuç vermediği için (12 üçgenli bir küp 4 üçgene düşüp sivri bir üçgene dönüşür) üretim yapılmaz. Boş yanıt göndermek, istemcinin 3 s zaman aşımına düşmesini önler.

## 9. Yeniden bağlanma

- İstemci 250 ms → 4 s üstel geri çekilme (jitter ±%20) ile yeniden bağlanır.
- `HELLO.last_generation` aynıysa sunucu ACK edilmemiş revizyonlardan devam eder.
- Farklıysa `SCENE_RESET` + tam durum.
- Heartbeat: 1 s `PING`; 3 s yanıt yoksa bağlantı kopmuş sayılır.
- MVP'de resume stretch; `SCENE_RESET` yeterlidir.

## 10. Sürümleme

- `schema.json` içinde `version: "MAJOR.MINOR.PATCH"`.
- `HELLO`/`HELLO_ACK` major uyuşmazlığında bağlantı kapatılır; minor uyuşmazlığında bilinmeyen opcode'lar yok sayılır.
- Golden vektörler (`protocol/golden/`) iki dilde aynı baytları üretmelidir.

## 11. Gelecek genişlemeler

- `MESH_REGION` (vertex bölge deltası) ve 16-bit konum kuantizasyonu.
- Dokulu ve çok yuvalı materyaller (`MATERIAL` yalnızca Principled BSDF'in düz değerlerini taşır).
- `CLOTH_SNAPSHOT` (animasyon verisini bozmayan simülasyon katmanı).
- Uzak makine için token/TLS ve sürüm anlaşması.
- `RESYNC_REQUEST` ile düğüm bazlı tam durum.
