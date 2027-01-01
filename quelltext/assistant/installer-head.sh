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
  # Dock-Farbe läuft aus $DATA: ohne die Datei würde der Dienst ins Leere starten
  systemctl --user disable --now feder-dockfarbe.service 2>/dev/null || true
  rm -f "$HOME/.config/systemd/user/feder-dockfarbe.service"; systemctl --user daemon-reload 2>/dev/null || true
  rm -f "$BIN" "$APPS/$APPID.desktop" "$ICONS/$APPID.svg"
  rm -rf "$DATA" "$HOME/.local/share/gnome-background-properties/feder.xml"
  sudo rm -rf /usr/share/feder-assistant; sudo rm -f /usr/libexec/feder-assistant-helper /usr/libexec/feder-assistant-rootd /usr/libexec/feder-assistant-startbildschirm /usr/share/polkit-1/actions/$APPID.policy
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

# Offenes Assistant vorher normal schließen, nach dem Update wieder öffnen (nicht hart beenden)
WAR_OFFEN=0
for pid in $(pgrep -u "$(id -u)" -f "(^|/)feder-assistant( |\$)" 2>/dev/null); do
  cl=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null) || continue
  case "$cl" in *--sudo*|*--askpass*|*rootd*) continue ;; esac
  WAR_OFFEN=1; kill -TERM "$pid" 2>/dev/null || true
  for _ in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 0.3; done
done

say "Assistant installieren"
install -Dm755 "$WORK/feder-assistant" "$BIN"
mkdir -p "$APPS" "$ICONS" "$DATA/zeiger"
sed "s|@BIN@|$BIN|" "$WORK/$APPID.desktop" > "$APPS/$APPID.desktop"
install -m644 "$WORK/$APPID.svg" "$ICONS/$APPID.svg"
install -m644 "$WORK"/zeiger/*.tar.gz "$DATA/zeiger/"
install -m644 "$WORK/LIZENZ-Mauszeiger.txt" "$DATA/LIZENZ-Mauszeiger.txt"
install -m644 "$WORK/symbole.tar.gz" "$DATA/symbole.tar.gz"
install -m755 "$WORK/dock/feder-dockfarbe.py" "$DATA/feder-dockfarbe.py"
install -m755 "$WORK/uebersicht-ordnen.py" "$DATA/uebersicht-ordnen.py"
rm -rf "$DATA/pfeiltasten" && cp -r "$WORK/pfeiltasten" "$DATA/pfeiltasten"
rm -rf "$DATA/vollbild" && cp -r "$WORK/vollbild" "$DATA/vollbild"
rm -rf "$DATA/schnellmenue" && cp -r "$WORK/schnellmenue" "$DATA/schnellmenue"
# Schnellmenü schon eingerichtet: neue Fassung gleich einsetzen. GNOME lädt sie erst nach dem Ab- und Anmelden,
# deshalb schaltet ein einmaliger Autostart sie dann ein (die alte Fassung ließ das Dock blinken, 1.1.42).
QS="$HOME/.local/share/gnome-shell/extensions/feder-schnellmenue@lianehpixel.github.io"
if [ -d "$QS" ]; then
  cp -f "$WORK"/schnellmenue/* "$QS/"
  mkdir -p "$HOME/.config/autostart"
  printf '%s\n' '#!/bin/sh' 'sleep 5' 'gnome-extensions enable feder-schnellmenue@lianehpixel.github.io' \
    'rm -f "$HOME/.config/autostart/feder-schnellmenue-einschalten.desktop"' > "$DATA/schnellmenue-einschalten.sh"
  chmod 755 "$DATA/schnellmenue-einschalten.sh"
  printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Schnellmenü einschalten' 'NoDisplay=true' \
    "Exec=$DATA/schnellmenue-einschalten.sh" > "$HOME/.config/autostart/feder-schnellmenue-einschalten.desktop"
fi
# Sperrbildschirm mit dem Anmeldebild (nur wenn ein Anmeldebild gewählt ist); eingeschaltet nach der nächsten Anmeldung
rm -rf "$DATA/sperrbild" && cp -r "$WORK/sperrbild" "$DATA/sperrbild"
SB="$HOME/.local/share/gnome-shell/extensions/feder-sperrbild@lianehpixel.github.io"
if [ -f /usr/share/feder-assistant/anmeldebild.jpg ]; then
  mkdir -p "$SB" && cp -f "$WORK"/sperrbild/* "$SB/"
  mkdir -p "$HOME/.config/autostart"
  printf '%s\n' '#!/bin/sh' 'sleep 5' 'gnome-extensions enable feder-sperrbild@lianehpixel.github.io' \
    'rm -f "$HOME/.config/autostart/feder-sperrbild-einschalten.desktop"' > "$DATA/sperrbild-einschalten.sh"
  chmod 755 "$DATA/sperrbild-einschalten.sh"
  printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Sperrbild einschalten' 'NoDisplay=true' \
    "Exec=$DATA/sperrbild-einschalten.sh" > "$HOME/.config/autostart/feder-sperrbild-einschalten.desktop"
fi
# Feder-Hintergründe (hell und dunkel), auch in den GNOME-Einstellungen wählbar
BGD="$HOME/.local/share/backgrounds/feder"
mkdir -p "$BGD" "$HOME/.local/share/gnome-background-properties"
install -m644 "$WORK"/hintergruende/*.jpg "$BGD/"
{
  echo '<?xml version="1.0"?>'
  echo '<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">'
  echo '<wallpapers>'
  for n in A-schimmer:Schimmer B-seidenband:Seidenband C-feder:Feder D-wellen:Wellen; do
    f=${n%%:*}; t=${n#*:}
    echo "  <wallpaper deleted=\"false\"><name>Feder $t</name><filename>$BGD/$f-hell.jpg</filename><filename-dark>$BGD/$f-dunkel.jpg</filename-dark><options>zoom</options><shade_type>solid</shade_type><pcolor>#1F2B2D</pcolor><scolor>#1F2B2D</scolor></wallpaper>"
  done
  echo '</wallpapers>'
} > "$HOME/.local/share/gnome-background-properties/feder.xml"
systemctl --user try-restart feder-dockfarbe.service 2>/dev/null || true

say "Helfer einrichten (Passwort, Finger oder Gesicht, falls gefragt)"
sudo install -o root -g root -m755 "$WORK/feder-assistant-helper" /usr/libexec/feder-assistant-helper
sudo install -o root -g root -m755 "$WORK/feder-assistant-rootd" /usr/libexec/feder-assistant-rootd
sudo install -o root -g root -m755 "$WORK/feder-startbildschirm.sh" /usr/libexec/feder-assistant-startbildschirm
sudo install -D -o root -g root -m644 -t /usr/share/feder-assistant/anmeldebild-ext "$WORK"/anmeldebild-ext/*
# vorhandenes Anmeldebild auf den neuen Stand bringen (Bild je Monitor, ohne Feder-Logo)
if [ -d /usr/share/gnome-shell/extensions/feder-anmeldebild@lianehpixel.github.io ] || [ -f /etc/dconf/db/gdm.d/99-feder-assistant ]; then
  sudo /usr/libexec/feder-assistant-helper anmeldebild-auffrischen >/dev/null 2>&1 || true
fi
# Firefox-Größe fest 1 (Lia 30.12.): 1.3 bzw. -1.0 (aus 1.1.58) in user.js ersetzen, gilt beim nächsten Firefox-Start
for f in "$HOME"/.mozilla/firefox/*/user.js "${XDG_CONFIG_HOME:-$HOME/.config}"/mozilla/firefox/*/user.js; do
  [ -f "$f" ] && sed -i -E 's/user_pref\("layout\.css\.devPixelsPerPx", "(1\.3|-1\.0)"\);/user_pref("layout.css.devPixelsPerPx", "1.0");/' "$f"
done
# Brave-Richtlinie aus 1.1.50 wieder weg (Brave zeigte sonst „Von Organisation verwaltet“)
if [ -f /etc/brave/policies/managed/feder-assistant.json ]; then
  sudo /usr/libexec/feder-assistant-helper brave-shields-weg >/dev/null 2>&1 || true
fi
sudo install -D -o root -g root -m644 -t /usr/share/feder-assistant/firefox "$WORK"/firefox/*.xpi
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
[ "$WAR_OFFEN" = 1 ] && (setsid -f "$BIN" </dev/null >/dev/null 2>&1 || true)
echo "Assistant findest du jetzt in der App-Übersicht."
echo "Entfernen:  bash ~/Feder-Assistant/assistant-installieren.sh --entfernen"
exit 0
__PAYLOAD__
