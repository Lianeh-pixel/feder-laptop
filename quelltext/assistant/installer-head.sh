#!/usr/bin/env bash
# Assistant (Feder Assistant) installieren, aktualisieren oder entfernen
# Installieren:  bash assistant-installieren.sh
# Entfernen:     bash assistant-installieren.sh --entfernen
set -euo pipefail
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mFehler: %s\033[0m\n' "$*"; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "Bitte ohne sudo starten. Das Skript fragt selbst nach deinem Passwort."
command -v rpm >/dev/null || fail "Das hier ist kein Fedora."

APPID=io.github.lianehpixel.FederAssistant
BIN="$HOME/.local/bin/feder-assistant"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"
DATA="$HOME/.local/share/feder-assistant"

if [ "${1:-}" = "--entfernen" ]; then
  say "Assistant entfernen"
  rm -f "$BIN" "$APPS/$APPID.desktop" "$ICONS/$APPID.svg"
  rm -rf "$DATA"
  sudo rm -f /usr/libexec/feder-assistant-helper /usr/share/polkit-1/actions/$APPID.policy
  echo "Entfernt. Was Assistant eingerichtet hat, bleibt so. Dein Stand liegt weiter in ~/.local/state/feder-assistant."
  exit 0
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
sed '1,/^__PAYLOAD__$/d' "$0" | base64 -d | tar -xz -C "$WORK"

say "Benötigte Bausteine prüfen"
NEED=()
for p in python3-gobject gtk4 libadwaita polkit rsms-inter-fonts librsvg2; do rpm -q "$p" >/dev/null 2>&1 || NEED+=("$p"); done
if [ ${#NEED[@]} -gt 0 ]; then sudo dnf install -y "${NEED[@]}"; fi

say "Assistant installieren"
install -Dm755 "$WORK/feder-assistant" "$BIN"
mkdir -p "$APPS" "$ICONS" "$DATA/zeiger"
sed "s|@BIN@|$BIN|" "$WORK/$APPID.desktop" > "$APPS/$APPID.desktop"
install -m644 "$WORK/$APPID.svg" "$ICONS/$APPID.svg"
install -m644 "$WORK"/zeiger/*.tar.gz "$DATA/zeiger/"
install -m644 "$WORK/LIZENZ-Mauszeiger.txt" "$DATA/LIZENZ-Mauszeiger.txt"

say "Helfer einrichten (Passwort, Finger oder Gesicht, falls gefragt)"
sudo install -o root -g root -m755 "$WORK/feder-assistant-helper" /usr/libexec/feder-assistant-helper
sudo install -o root -g root -m644 "$WORK/$APPID.policy" /usr/share/polkit-1/actions/$APPID.policy

gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true
mkdir -p "$HOME/Feder-Assistant"
cp "$0" "$HOME/Feder-Assistant/assistant-installieren.sh" 2>/dev/null || true

# Control soll auch Assistant aktuell halten (Eintrag in seiner App-Liste)
python3 - <<'PY' || true
import json, os
p = os.path.expanduser('~/.config/feder-control/apps.json')
try:
    d = json.load(open(p))
except (OSError, ValueError):
    d = {'apps': [], 'seen': []}
if isinstance(d, list):
    d = {'apps': d, 'seen': [a['name'] for a in d]}
if not any(a.get('name') == 'Assistant' for a in d['apps']):
    d['apps'].append({'name': 'Assistant', 'repo': 'Lianeh-pixel/feder-laptop', 'cmd': 'feder-assistant',
                      'asset': r'^assistant-([0-9.]+)-installieren\.sh$'})
    if 'Assistant' not in d['seen']:
        d['seen'].append('Assistant')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w'), indent=2, ensure_ascii=False)
PY

say "Fertig!"
echo "Assistant findest du jetzt in der App-Übersicht."
echo "Entfernen:  bash ~/Feder-Assistant/assistant-installieren.sh --entfernen"
exit 0
__PAYLOAD__
