# Minimal cutscene örneği

Bu örnek, indirilen bir model olmadan Blender'da prosedürel bir cutscene üretir,
GLB + `cutscene.json` olarak bake eder ve oynatılabilir bir Godot projesi oluşturur.

## Çalıştırma

Blender `PATH` içinde olmalıdır:

```bash
./examples/minimal-cutscene/build.sh
```

Farklı bir çıktı klasörü için:

```bash
./examples/minimal-cutscene/build.sh /tmp/kanca-example
```

Godot `PATH` içindeyse script sonunda headless import çalıştırır.

## Çıktı

```text
out/
├── minimal.blend
└── godot_project/
    ├── addons/kanca/             Godot eklentisi
    ├── bake/
    │   ├── KancaDemo.glb
    │   └── cutscene.json
    ├── minimal_cutscene.tscn
    ├── live.tscn
    └── project.godot
```

Godot 4.7'de `out/godot_project` projesini açın, `minimal_cutscene.tscn` sahnesini
seçin ve **F6** ile oynatın. Sahne otomatik olarak başlar ve dört kamera kesmesini
içeren yaklaşık dört saniyelik cutscene'i oynatır.

## Ne gösterir?

- Prosedürel Blender sahnesi: 18 düğüm, 3 kamera, 4 kesme ve animasyonlu düğümler.
- GLB bake ve `cutscene.json` yan dosyası.
- `bake_post_import.gd` ile `KancaBakedPlayer` oluşturma.
- Canlı sunucuya ihtiyaç duymayan kalıcı Godot çıktısı.
