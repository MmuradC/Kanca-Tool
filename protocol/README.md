# Kanca Protokolü

Bu klasör, Blender ile Godot arasındaki tel protokolünün tek kaynağını tutar.

- `schema.json` — opcode'lar, mesaj alanları ve sürüm bilgisi.
- `golden/` — iki dilin (Python/GDScript) aynı şekilde kodlayıp çözmesi gereken bayt vektörleri.

Şartname taslağı: [`../docs/protocol.md`](../docs/protocol.md).

## Kural

Protokolde yapılan her değişiklik:
1. `schema.json` sürümünü artırır,
2. `docs/protocol.md`'yi günceller,
3. yeni golden vektör ekler,
4. hem Python hem GDScript testlerini yeşil bırakır.
