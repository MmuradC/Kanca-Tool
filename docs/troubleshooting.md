# Sorun giderme

## Blender veya Godot bulunamadı

`blender` ve `godot` komutlarının `PATH` içinde olduğundan emin olun:

```bash
blender --version
godot --version
```

Kanca Studio farklı yollar için kendi ayarlarını kullanır. `verify.py --require-tools` eksik aracı hata olarak raporlar.

## Godot panelinde Kanca görünmüyor

1. `python3 install.py --godot-project /yol/proje` komutunu çalıştırın.
2. Godot'ta `Project > Project Settings > Plugins` bölümünden **Kanca Live Sync** eklentisini etkinleştirin.
3. `project.godot` içinde `KancaRuntime` autoload'unun bulunduğunu kontrol edin.

## Canlı bağlantı kurulmuyor

- Blender tarafında **Start Live Sync** düğmesine basın.
- Varsayılan adres `127.0.0.1`, port `7777` olmalıdır.
- Portu başka bir süreç kullanıyorsa Studio'daki port değerini değiştirin.
- Bu ağ ortamında güvenlik duvarı loopback bağlantısını engellememelidir.

## Bake sonrası Godot'ta animasyon oynamıyor

- `.glb` ve `cutscene.json` dosyalarının aynı klasörde olduğundan emin olun.
- Godot projesindeki `importer_defaults` ayarının `res://addons/kanca/import/bake_post_import.gd` dosyasını gösterdiğini kontrol edin.
- Godot projesinin `.godot/` import önbelleğini yeniden oluşturun.

## Kanca Studio açılmıyor

```bash
python3 -c "import PySide6"
```

Bu komut hata veriyorsa PySide6 kurun: `python3 -m pip install PySide6`.

Wayland veya başsız oturumda test için `QT_QPA_PLATFORM=offscreen` kullanılabilir. Normal kullanım için bir masaüstü oturumu gerekir.

## Testler neden atlanıyor?

`tests/smoke.sh` Blender veya Godot bulamazsa ilgili süiti `skip` olarak raporlar. Bu bir hata değildir. Tam doğrulama için iki araç da `PATH` içinde olmalıdır.

Ayrıntılı test komutları için [testing.md](testing.md) dosyasına bakın.
