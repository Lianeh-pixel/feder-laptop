#!/bin/bash
# Baut printer-VERSION-installieren.sh aus den Teilen
set -e
cd "$(dirname "$0")"
cat part1_core.py part2_ui.py part3_window.py part4_print_scan.py > feder-printer
chmod +x feder-printer feder-printer-helper
python3 -m py_compile feder-printer feder-printer-helper
V=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" feder-printer)
OUT=printer-$V-installieren.sh
{ cat installer-head.sh; tar -cz feder-printer feder-printer-helper io.github.lianehpixel.FederPrinter.policy \
    io.github.lianehpixel.FederPrinter.desktop io.github.lianehpixel.FederPrinter.svg | base64 -w 76; } > "$OUT"
chmod +x "$OUT"
echo "$OUT $(du -h "$OUT" | cut -f1)"
