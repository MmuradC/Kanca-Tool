#!/usr/bin/env bash
# Kanca 2209-A sunumu: SVG slaytlar -> tek vektor PDF
#   ./build.sh          # SVG + PDF (ve PNG onizleme)
#   ./build.sh svg      # yalnizca SVG uret
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
python3 gen_sunum.py
[[ "${1:-}" == "svg" ]] && exit 0

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
for f in slide-*.svg; do
  rsvg-convert -f pdf -w 1280 -h 720 "$f" -o "$TMP/${f%.svg}.pdf"
done
pdfunite "$TMP"/slide-*.pdf "kanca-2209a-sunum.pdf"
echo "PDF: $(pwd)/kanca-2209a-sunum.pdf"
pdfinfo kanca-2209a-sunum.pdf 2>/dev/null | grep -E "Pages|Page size" || true
