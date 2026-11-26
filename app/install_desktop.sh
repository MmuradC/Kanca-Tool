#!/usr/bin/env bash
# Install Kanca Studio for the current user (Linux): application-menu / rofi
# entry, icon theme icon and a `kanca-studio` command on PATH.
#
#   app/install_desktop.sh            install
#   app/install_desktop.sh --remove   uninstall
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
PYTHON="${PYTHON:-$(command -v python3)}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APPS="$DATA/applications"
ICONS="$DATA/icons/hicolor"
BIN="$HOME/.local/bin"
ENTRY="$APPS/kanca-studio.desktop"
LAUNCHER="$BIN/kanca-studio"
# Godot editörü ayrı bir girdi: proje terminal olmadan açılabilsin.
EDITOR_ENTRY="$APPS/kanca-godot.desktop"
EDITOR_LAUNCHER="$BIN/kanca-godot"
GODOT_BIN="${GODOT:-$(command -v godot || echo godot)}"
PROJECT="$ROOT/demo/godot_project"
SVG="$ROOT/evrak/marka/kanca-icon.svg"

if [[ "${1:-}" == "--remove" ]]; then
  rm -f "$ENTRY" "$LAUNCHER" "$EDITOR_ENTRY" "$EDITOR_LAUNCHER" \
    "$ICONS/scalable/apps/kanca-studio.svg" "$ICONS/256x256/apps/kanca-studio.png"
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1 || true
  echo "Kaldırıldı."
  exit 0
fi

mkdir -p "$APPS" "$BIN" "$ICONS/scalable/apps" "$ICONS/256x256/apps"

# Command-line launcher (works from a terminal and from rofi's `run` mode).
cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
exec "$PYTHON" "$HERE/kanca_studio.py" "\$@"
EOF
chmod +x "$LAUNCHER" "$HERE/kanca_studio.py"

# Godot editörünü doğrudan bu projeyle açan launcher.
cat > "$EDITOR_LAUNCHER" <<EOF
#!/usr/bin/env bash
exec "$GODOT_BIN" --editor --path "$PROJECT" "\$@"
EOF
chmod +x "$EDITOR_LAUNCHER"

# Icon: SVG for scalable lookups plus a PNG for launchers without SVG support.
cp "$SVG" "$ICONS/scalable/apps/kanca-studio.svg"
"$PYTHON" - "$SVG" "$ICONS/256x256/apps/kanca-studio.png" <<'PY' || echo "uyarı: PNG simge üretilemedi (SVG yine de kuruldu)"
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
app = QGuiApplication([])
image = QImage(256, 256, QImage.Format.Format_ARGB32)
image.fill(0)
painter = QPainter(image)
QSvgRenderer(sys.argv[1]).render(painter)
painter.end()
image.save(sys.argv[2])
PY

cat > "$ENTRY" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Kanca Studio
GenericName=Blender → Godot Live Sync
Comment=Blender'da kurgulanan cutscene'i Godot'ta canlı önizle
Exec=$LAUNCHER
Path=$ROOT
Icon=kanca-studio
Terminal=false
Categories=Graphics;3DGraphics;
Keywords=kanca;studio;blender;godot;cutscene;animation;
StartupNotify=true
StartupWMClass=kanca-studio
EOF

cat > "$EDITOR_ENTRY" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Kanca (Godot editörü)
GenericName=Godot editor for the Kanca demo project
Comment=Kanca demo projesini Godot editöründe açar
Exec=$EDITOR_LAUNCHER
Path=$ROOT
Icon=kanca-studio
Terminal=false
Categories=Graphics;3DGraphics;
Keywords=kanca;godot;editor;proje;
StartupNotify=true
EOF

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$ICONS" >/dev/null 2>&1 || true

echo "Kuruldu:"
echo "  menü girdisi : $ENTRY"
echo "  komut        : $LAUNCHER"
echo "  editör       : $EDITOR_LAUNCHER"
echo "rofi: rofi -show drun   (\"kanca\" yaz)   |   terminal: kanca-studio"
case ":$PATH:" in *":$BIN:"*) ;; *) echo "not: $BIN PATH'te değil; rofi drun yine de çalışır." ;; esac
