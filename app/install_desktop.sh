#!/usr/bin/env bash
# Install Kanca Studio into the per-user application menu (Linux).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
PYTHON="${PYTHON:-$(command -v python3)}"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ENTRY="$APPS/kanca-studio.desktop"

mkdir -p "$APPS"
cat > "$ENTRY" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Kanca Studio
GenericName=Blender → Godot Live Sync
Comment=Blender'da kurgulanan cutscene'i Godot'ta canlı önizle
Exec=$PYTHON $HERE/kanca_studio.py
Path=$ROOT
Icon=$ROOT/evrak/marka/kanca-icon.svg
Terminal=false
Categories=Graphics;3DGraphics;
Keywords=blender;godot;cutscene;animation;
StartupWMClass=kanca_studio.py
EOF

chmod +x "$ENTRY" "$HERE/kanca_studio.py"
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS" >/dev/null 2>&1 || true
fi

echo "Kuruldu: $ENTRY"
echo "Uygulama menüsünde 'Kanca Studio' olarak görünür (veya: gtk-launch kanca-studio)."
