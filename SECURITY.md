# Güvenlik

Kanca geliştirme ve yerel ağ kullanımı için tasarlanmış bir Blender/Godot aracıdır.

## Ağ varsayılanları

- Blender sunucusu ve Godot istemcisi varsayılan olarak `127.0.0.1` üzerinde çalışır.
- Protokol kimlik doğrulaması veya şifreleme içermez.
- Sunucuyu `0.0.0.0` gibi paylaşılan bir adrese bağlamak, aynı ağdaki süreçlerin bağlanmasına izin verir. Bunu yalnızca güvendiğiniz, izole bir ağda yapın.
- Kanca Studio ve demo projesi yalnızca yerel geliştirme akışı içindir.

## Dosya güvenliği

- `.blend`, `.glb`, `.tscn` ve eklenti dosyalarını yalnızca güvendiğiniz kaynaklardan açın.
- Blender dosyaları gömülü script çalıştırabilir. Güvenmediğiniz sahnelerde otomatik script çalıştırmayı kapalı tutun.
- Kurulum scripti yalnızca açıkça verdiğiniz Blender script klasörüne ve Godot proje klasörüne yazar.

## Bildirim

Güvenlik açığını herkese açık issue yerine GitHub deposundaki özel güvenlik bildirimi üzerinden paylaşın: <https://github.com/MmuradC/Kanca-Tool/security/advisories/new>.
