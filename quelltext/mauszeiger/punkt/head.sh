#!/bin/bash
# Mauszeiger „@THEMA@“ (Feder) installieren
#   bash @DATEI@            -> installieren und einschalten
#   bash @DATEI@ --zurueck  -> vorherigen Zeiger zurück, @THEMA@ entfernen
set -e
THEMA="@THEMA@"
ZIEL="$HOME/.local/share/icons/$THEMA"
MERK="$HOME/.config/feder-zeiger-vorher"

if [ "$1" = "--zurueck" ]; then
    VORHER=$(cat "$MERK" 2>/dev/null || echo "Adwaita")
    gsettings set org.gnome.desktop.interface cursor-theme "$VORHER"
    rm -rf "$ZIEL"
    echo "Fertig: Zeiger wieder $VORHER."
    exit 0
fi

AKTUELL=$(gsettings get org.gnome.desktop.interface cursor-theme | tr -d "'")
mkdir -p "$HOME/.config"
case "$AKTUELL" in Punkt|Tropfen|Zeiger|Pfeil) ;; *) echo "$AKTUELL" > "$MERK" ;; esac

mkdir -p "$HOME/.local/share/icons"
rm -rf "$ZIEL"
ZEILE=$(awk '/^__ARCHIV__$/{print NR+1; exit}' "$0")
tail -n +"$ZEILE" "$0" | base64 -d | tar xz -C "$HOME/.local/share/icons"
gsettings set org.gnome.desktop.interface cursor-theme "$THEMA"
echo "Fertig: Zeiger „$THEMA“ ist eingeschaltet."
echo "Manche Apps zeigen ihn erst nach einem Neustart der App (oder nach Ab- und Anmelden)."
echo "Zurück zum vorherigen Zeiger: bash $0 --zurueck"
exit 0
__ARCHIV__
