#!/usr/bin/env bash
# Editor installieren, aktualisieren oder entfernen
# Installieren:  bash editor-VERSION-installieren.sh
# Entfernen:     bash editor-VERSION-installieren.sh --entfernen
set -euo pipefail
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mFehler: %s\033[0m\n' "$*"; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "Bitte ohne sudo starten. Das Skript fragt selbst nach deinem Passwort, falls nötig."
command -v rpm >/dev/null || fail "Das hier ist kein Fedora."

APPID=io.github.lianehpixel.FederEditor
BIN="$HOME/.local/bin/feder-editor"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"
MIMES="text/plain text/x-log text/x-readme text/x-nfo application/x-zerosize"
MIMELIST="$HOME/.config/mimeapps.list"

if [ "${1:-}" = "--entfernen" ]; then
  say "Editor entfernen"
  rm -f "$BIN" "$APPS/$APPID.desktop" "$ICONS/$APPID.svg"
  # Zuordnung für Textdateien wieder freigeben (andere Einträge bleiben)
  for f in "$MIMELIST" "$APPS/mimeapps.list"; do
    [ -f "$f" ] && sed -i "s/$APPID\.desktop;\?//g; /^[^=[]*=$/d" "$f"
  done
  update-desktop-database -q "$APPS" 2>/dev/null || true
  echo "Entfernt. Deine Textdateien bleiben, wo sie sind. Einstellungen: ~/.config/feder-editor (kann weg)."
  exit 0
fi

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
sed '1,/^__PAYLOAD__$/d' "$0" | base64 -d | tar -xz -C "$WORK"

say "Benötigte Bausteine prüfen"
NEED=()
for p in python3-gobject gtk4 libadwaita python3-cairo rsms-inter-fonts librsvg2; do
  rpm -q "$p" >/dev/null 2>&1 || NEED+=("$p")
done
if [ ${#NEED[@]} -gt 0 ]; then sudo dnf install -y "${NEED[@]}"; else echo "Alles schon da."; fi

say "Editor installieren"
install -Dm755 "$WORK/feder-editor" "$BIN"
mkdir -p "$APPS" "$ICONS"
sed "s|@BIN@|$BIN|g" "$WORK/$APPID.desktop" > "$APPS/$APPID.desktop"
install -m644 "$WORK/$APPID.svg" "$ICONS/$APPID.svg"
gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true

say "Editor als Standard für Textdateien eintragen"
for m in $MIMES; do
  gio mime "$m" "$APPID.desktop" >/dev/null 2>&1 || xdg-mime default "$APPID.desktop" "$m"
done
echo "Textdateien (.txt, .log …) öffnen sich jetzt per Doppelklick im Editor."
mkdir -p "$HOME/Editor"
cp "$0" "$HOME/Editor/editor-installieren.sh" 2>/dev/null || true

say "Fertig!"
echo "Du findest „Editor“ in der App-Übersicht. Doppelklick auf eine .txt-Datei in Files öffnet sie direkt."
echo "Entfernen:  bash ~/Editor/editor-installieren.sh --entfernen"
exit 0
__PAYLOAD__
