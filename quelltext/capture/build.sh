#!/bin/bash
# Baut capture-VERSION-installieren.sh aus den Teilen
set -e
cd "$(dirname "$0")"
cat part1_core.py part2_capture.py part3_ui.py part4_app.py > feder-capture
chmod +x feder-capture
python3 -m py_compile feder-capture
V=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" feder-capture)
OUT=capture-$V-installieren.sh
{ cat installer-head.sh; tar -cz feder-capture io.github.lianehpixel.FederCapture.desktop io.github.lianehpixel.FederCapture.svg | base64 -w 76; } > "$OUT"
chmod +x "$OUT"
echo "$OUT $(du -h "$OUT" | cut -f1)"
