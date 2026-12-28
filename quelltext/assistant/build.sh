#!/bin/bash
# Baut assistant-VERSION-installieren.sh aus den Teilen
set -e
cd "$(dirname "$0")"
{ cat part1_core.py part2_steps.py part3a_base.py part3b_ui.py; sed '/^class App(/,$d' part3c_assist.py; cat part3d_flow.py; echo; sed -n '/^class App(/,$p' part3c_assist.py; } > feder-assistant
chmod +x feder-assistant
python3 -m py_compile feder-assistant
V=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" feder-assistant)
OUT=assistant-$V-installieren.sh
{ cat installer-head.sh; tar -cz feder-assistant feder-assistant-helper io.github.lianehpixel.FederAssistant.policy \
    io.github.lianehpixel.FederAssistant.desktop io.github.lianehpixel.FederAssistant.svg LIZENZ-Mauszeiger.txt zeiger/*.tar.gz symbole.tar.gz dock/feder-dockfarbe.py feder-assistant-rootd feder-startbildschirm.sh feder-gdm-logo.png anmeldebild-ext uebersicht-ordnen.py pfeiltasten schnellmenue firefox hintergruende/*.jpg | base64 -w 76; } > "$OUT"
echo "$OUT $(du -h "$OUT" | cut -f1)"
