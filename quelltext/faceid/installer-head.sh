#!/usr/bin/env bash
# FaceID installieren, aktualisieren oder entfernen
# Installieren:  bash faceid-installieren.sh
# Entfernen:     bash faceid-installieren.sh --entfernen
set -euo pipefail
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mFehler: %s\033[0m\n' "$*"; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "Bitte ohne sudo starten. Das Skript fragt selbst nach deinem Passwort."
command -v rpm >/dev/null || fail "Das hier ist kein Fedora."

APPID=io.github.lianehpixel.FaceID
BIN="$HOME/.local/bin/faceid"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"

if [ "${1:-}" = "--entfernen" ]; then
  say "FaceID entfernen"
  rm -f "$BIN" "$APPS/$APPID.desktop" "$ICONS/$APPID.svg"
  sudo systemctl disable faceid-ir-licht.service 2>/dev/null || true
  sudo rm -f /usr/libexec/faceid-helper /usr/libexec/faceid-neu /usr/share/polkit-1/actions/$APPID.policy \
    /usr/libexec/faceid-ir-licht /etc/systemd/system/faceid-ir-licht.service /etc/udev/rules.d/71-faceid-ir-licht.rules
  sudo systemctl daemon-reload 2>/dev/null || true
  sudo udevadm control --reload-rules 2>/dev/null || true
  echo "Entfernt. Howdy, deine Gesichter und die Einstellungen bleiben, wie sie sind."
  exit 0
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
sed '1,/^__PAYLOAD__$/d' "$0" | base64 -d | tar -xz -C "$WORK"

say "Benötigte Bausteine prüfen"
NEED=()
for p in python3-gobject gtk4 libadwaita python3-cairo polkit rsms-inter-fonts librsvg2 python3-numpy python3-opencv; do rpm -q "$p" >/dev/null 2>&1 || NEED+=("$p"); done
if [ ${#NEED[@]} -gt 0 ]; then sudo dnf install -y "${NEED[@]}"; fi

say "FaceID installieren"
install -Dm755 "$WORK/faceid" "$BIN"
mkdir -p "$APPS" "$ICONS"
sed "s|@BIN@|$BIN|" "$WORK/$APPID.desktop" > "$APPS/$APPID.desktop"
install -m644 "$WORK/$APPID.svg" "$ICONS/$APPID.svg"

say "Helfer einrichten (Passwort, Finger oder Gesicht, falls gefragt)"
sudo install -o root -g root -m755 "$WORK/faceid-helper" /usr/libexec/faceid-helper
sudo install -o root -g root -m755 "$WORK/faceid-neu" /usr/libexec/faceid-neu
sudo install -o root -g root -m644 "$WORK/$APPID.policy" /usr/share/polkit-1/actions/$APPID.policy

say "IR-Licht beim Anstecken und nach der Bereitschaft"
sudo install -o root -g root -m755 "$WORK/faceid-ir-licht" /usr/libexec/faceid-ir-licht
sudo install -o root -g root -m644 "$WORK/faceid-ir-licht.service" /etc/systemd/system/faceid-ir-licht.service
sudo install -o root -g root -m644 "$WORK/71-faceid-ir-licht.rules" /etc/udev/rules.d/71-faceid-ir-licht.rules
if command -v restorecon >/dev/null; then
  sudo restorecon /usr/libexec/faceid-helper /usr/libexec/faceid-neu /usr/libexec/faceid-ir-licht /etc/systemd/system/faceid-ir-licht.service \
    /etc/udev/rules.d/71-faceid-ir-licht.rules 2>/dev/null || true
fi
sudo systemctl daemon-reload
sudo systemctl enable faceid-ir-licht.service >/dev/null 2>&1 || true
sudo udevadm control --reload-rules 2>/dev/null || true
if [ -e /dev/ir-kamera ]; then sudo systemctl start --no-block faceid-ir-licht.service || true; fi

gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true
mkdir -p "$HOME/FaceID"
cp "$0" "$HOME/FaceID/faceid-installieren.sh" 2>/dev/null || true

say "Fertig!"
echo "FaceID findest du jetzt in der App-Übersicht."
echo "Entfernen:  bash ~/FaceID/faceid-installieren.sh --entfernen"
exit 0
__PAYLOAD__
