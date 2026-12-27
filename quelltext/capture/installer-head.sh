#!/usr/bin/env bash
# Capture installieren, aktualisieren oder entfernen
# Installieren:  bash capture-VERSION-installieren.sh
# Entfernen:     bash capture-VERSION-installieren.sh --entfernen
set -euo pipefail
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mFehler: %s\033[0m\n' "$*"; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "Bitte ohne sudo starten. Das Skript fragt selbst nach deinem Passwort."
command -v rpm >/dev/null || fail "Das hier ist kein Fedora."

APPID=io.github.lianehpixel.FederCapture
BIN="$HOME/.local/bin/feder-capture"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"

stop_running() { pkill -f "$BIN" 2>/dev/null || true; sleep 0.5; }

if [ "${1:-}" = "--entfernen" ]; then
  say "Capture entfernen"
  [ -x "$BIN" ] && "$BIN" --aufraeumen 2>/dev/null || true
  stop_running
  rm -f "$BIN" "$APPS/$APPID.desktop" "$ICONS/$APPID.svg" "$HOME/.config/autostart/$APPID.desktop"
  rm -rf "$HOME/.cache/feder-capture"
  echo "Entfernt. Die Tastenkürzel sind wieder frei. Gespeicherte Aufnahmen bleiben, wo du sie abgelegt hast."
  exit 0
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
sed '1,/^__PAYLOAD__$/d' "$0" | base64 -d | tar -xz -C "$WORK"

say "Benötigte Bausteine prüfen"
NEED=()
for p in python3-gobject gtk4 libadwaita python3-cairo rsms-inter-fonts librsvg2 tesseract tesseract-langpack-deu \
         python3-gstreamer1 gstreamer1-plugins-base gstreamer1-plugins-good pipewire-gstreamer xdg-desktop-portal-gnome; do
  rpm -q "$p" >/dev/null 2>&1 || NEED+=("$p")
done
if [ ${#NEED[@]} -gt 0 ]; then sudo dnf install -y "${NEED[@]}"; fi

say "Capture installieren"
stop_running
install -Dm755 "$WORK/feder-capture" "$BIN"
mkdir -p "$APPS" "$ICONS"
sed "s|@BIN@|$BIN|" "$WORK/$APPID.desktop" > "$APPS/$APPID.desktop"
install -m644 "$WORK/$APPID.svg" "$ICONS/$APPID.svg"
gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true

say "Tastenkürzel und Autostart einrichten"
"$BIN" --einrichten
mkdir -p "$HOME/Capture"
cp "$0" "$HOME/Capture/capture-installieren.sh" 2>/dev/null || true
if [ -n "${WAYLAND_DISPLAY:-}${DISPLAY:-}" ]; then
  setsid "$BIN" --hintergrund >/dev/null 2>&1 < /dev/null &
fi

say "Fertig!"
echo "Capture läuft jetzt im Hintergrund und startet beim Anmelden mit."
echo "Bereich als Bild: Strg + Alt + S   ·   Video: Strg + Alt + R (nochmal drücken beendet)"
echo "Beim ersten Mal fragt GNOME, ob Capture den Bildschirm aufnehmen darf: bitte erlauben."
echo "Entfernen:  bash ~/Capture/capture-installieren.sh --entfernen"
exit 0
__PAYLOAD__
