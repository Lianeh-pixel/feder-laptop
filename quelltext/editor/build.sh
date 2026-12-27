#!/bin/bash
# Baut editor-VERSION-installieren.sh
set -e
cd "$(dirname "$0")"
python3 -m py_compile feder-editor
V=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" feder-editor)
OUT=editor-$V-installieren.sh
{ cat installer-head.sh; tar -cz feder-editor io.github.lianehpixel.FederEditor.desktop io.github.lianehpixel.FederEditor.svg | base64 -w 76; } > "$OUT"
chmod +x "$OUT"
echo "$OUT $(du -h "$OUT" | cut -f1)"
