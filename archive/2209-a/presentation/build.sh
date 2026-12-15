#!/usr/bin/env bash
# Kanca 2209-A presentation: SVG slides -> single vector PDF
#   ./build.sh          # SVG + PDF (and PNG preview)
#   ./build.sh svg      # generate SVG only
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
python3 generate_slides.py
[[ "${1:-}" == "svg" ]] && exit 0

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
for f in slide-*.svg; do
  rsvg-convert -f pdf -w 1280 -h 720 "$f" -o "$TMP/${f%.svg}.pdf"
done
pdfunite "$TMP"/slide-*.pdf "kanca-2209a-presentation.pdf"
echo "PDF: $(pwd)/kanca-2209a-presentation.pdf"
pdfinfo kanca-2209a-presentation.pdf 2>/dev/null | grep -E "Pages|Page size" || true
