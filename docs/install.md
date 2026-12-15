# Kurulum

Kanca iki şekilde kullanılabilir: sürüm arşivini indirerek veya kaynaktan çalıştırarak.

## Gereksinimler

| Bileşen | Gereksinim | Not |
|---|---|---|
| Blender | 4.2+ eklenti API'si, önerilen 5.2+ | 5.3.1 ile doğrulandı |
| Godot | 4.7+ | 4.7.2 ile doğrulandı |
| Python | 3.11+ | Kanca Studio ve testler için |
| PySide6 | 6.x | Yalnızca Kanca Studio için isteğe bağlı |
| İşletim sistemi | Linux | Masaüstü kurulum scripti Linux içindir |

Blender ve Godot komutları `PATH` içinde olmalıdır. Studio, farklı yollar için ayarlarındaki `blender` ve `godot` değerlerini kullanır.

## Seçenek 1: Sürüm paketi

GitHub sürümlerinden `kanca-tool-0.1.0.zip` dosyasını indirip açın:

```bash
unzip kanca-tool-0.1.0.zip
cd kanca-tool-0.1.0
python3 verify.py
```

Blender eklentisini kullanıcı klasörüne kurun:

```bash
python3 install.py --blender-addon
```

Blender'ı açın, `Edit > Preferences > Add-ons` altında **Kanca Live Sync** eklentisini etkinleştirin. Alternatif olarak `kanca-blender-addon-0.1.0.zip` dosyasını Blender'ın `Install from Disk` komutuyla da kurabilirsiniz.

Godot eklentisini bir projeye eklemek için:

```bash
python3 install.py --godot-project /yol/proje
```

Ardından Godot'ta `Project > Project Settings > Plugins` bölümünden **Kanca Live Sync** eklentisini etkinleştirin. Eklenti `KancaRuntime` autoload'unu kendisi ekler.

Linux masaüstü kısayollarını kurmak için:

```bash
./app/install_desktop.sh
```

Kaldırmak için:

```bash
./app/install_desktop.sh --remove
```

## Seçenek 2: Kaynaktan

```bash
git clone https://github.com/MmuradC/Kanca-Tool.git
cd Kanca-Tool
python3 verify.py
```

Blender eklentisini zip olarak üretmek:

```bash
mkdir -p dist
cd blender_addon
zip -r ../dist/kanca-blender-addon.zip kanca
```

Blender'da `Install from Disk` ile bu zip dosyasını kurun.

Godot eklentisini bir projeye eklemek:

```bash
python3 install.py --godot-project /yol/proje
```

Kanca Studio için PySide6 gerekir:

```bash
python3 -m pip install PySide6
python3 app/kanca_studio.py
```

Masaüstü kısayolları için `./app/install_desktop.sh` komutunu çalıştırın.

## İlk açılış kontrolü

```bash
python3 verify.py
./examples/minimal-cutscene/build.sh
```

`verify.py` Blender/Godot komutlarını ve sürümlerini, PySide6 durumunu ve proje dosyalarını kontrol eder. Araç eksikse uyarı verir; `--require-tools` ile bu durum hata sayılır.

## Paket üretme

Sürümlü arşivleri ve SHA-256 dosyalarını yeniden üretmek için:

```bash
python3 build_package.py --out dist
```

Çıktılar `dist/` altında oluşur.
