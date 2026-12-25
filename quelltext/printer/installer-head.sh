#!/usr/bin/env bash
# Printer (Feder Printer) installieren, aktualisieren oder entfernen
# Installieren:  bash printer-installieren.sh
# Entfernen:     bash printer-installieren.sh --entfernen
set -euo pipefail
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mFehler: %s\033[0m\n' "$*"; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "Bitte ohne sudo starten. Das Skript fragt selbst nach deinem Passwort."
command -v rpm >/dev/null || fail "Das hier ist kein Fedora."

APPID=io.github.lianehpixel.FederPrinter
BIN="$HOME/.local/bin/feder-printer"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"

if [ "${1:-}" = "--entfernen" ]; then
  say "Printer entfernen"
  rm -f "$BIN" "$APPS/$APPID.desktop" "$ICONS/$APPID.svg"
  sudo rm -f /usr/libexec/feder-printer-helper /usr/share/polkit-1/actions/$APPID.policy
  echo "Entfernt. Deine Drucker bleiben eingerichtet, deine Scans bleiben, wo sie sind."
  exit 0
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
sed '1,/^__PAYLOAD__$/d' "$0" | base64 -d | tar -xz -C "$WORK"

say "Benötigte Bausteine prüfen"
NEED=()
for p in python3-gobject gtk4 libadwaita python3-cairo polkit rsms-inter-fonts librsvg2 poppler-glib \
         cups cups-client cups-ipptool cups-filters avahi-tools sane-backends sane-airscan ocrmypdf tesseract-langpack-deu; do
  rpm -q "$p" >/dev/null 2>&1 || NEED+=("$p")
done
if [ ${#NEED[@]} -gt 0 ]; then sudo dnf install -y "${NEED[@]}"; fi

say "Printer installieren"
install -Dm755 "$WORK/feder-printer" "$BIN"
mkdir -p "$APPS" "$ICONS"
sed "s|@BIN@|$BIN|" "$WORK/$APPID.desktop" > "$APPS/$APPID.desktop"
install -m644 "$WORK/$APPID.svg" "$ICONS/$APPID.svg"

say "Helfer einrichten (Passwort, Finger oder Gesicht, falls gefragt)"
sudo install -o root -g root -m755 "$WORK/feder-printer-helper" /usr/libexec/feder-printer-helper
sudo install -o root -g root -m644 "$WORK/$APPID.policy" /usr/share/polkit-1/actions/$APPID.policy
sudo systemctl enable --now cups.socket >/dev/null 2>&1 || true

gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true
mkdir -p "$HOME/Feder-Printer"
cp "$0" "$HOME/Feder-Printer/printer-installieren.sh" 2>/dev/null || true

# Control soll Printer auch aktuell halten (Eintrag in seiner App-Liste)
python3 - <<'PY' || true
import json, os
p = os.path.expanduser('~/.config/feder-control/apps.json')
try:
    d = json.load(open(p))
except (OSError, ValueError):
    d = {'apps': [], 'seen': []}
if isinstance(d, list):
    d = {'apps': d, 'seen': [a['name'] for a in d]}
if not any(a.get('name') == 'Printer' for a in d['apps']):
    d['apps'].append({'name': 'Printer', 'repo': 'Lianeh-pixel/feder-laptop', 'cmd': 'feder-printer',
                      'asset': r'^printer-([0-9.]+)-installieren\.sh$'})
    if 'Printer' not in d['seen']:
        d['seen'].append('Printer')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w'), indent=2, ensure_ascii=False)
PY

say "Fertig!"
echo "Printer findest du jetzt in der App-Übersicht."
echo "Eine Datei direkt drucken:  feder-printer DATEI"
echo "Entfernen:  bash ~/Feder-Printer/printer-installieren.sh --entfernen"
exit 0
__PAYLOAD__
