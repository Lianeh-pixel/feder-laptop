#!/bin/bash
# Tresor – Installation
#   bash feder-tresor-installieren.sh            installieren oder aktualisieren
#   bash feder-tresor-installieren.sh --entfernen  wieder entfernen
# Die App öffnet und schließt den verschlüsselten Cloud-Ordner ~/Tresor
# (rclone-Remote „tresor:“, angelegt in Assistant unter „Cloud“).
set -euo pipefail

APP_ID=io.github.lianehpixel.FederTresor
BIN="$HOME/.local/bin/feder-tresor"
ICON="$HOME/.local/share/icons/hicolor/scalable/apps/$APP_ID.svg"
DESKTOP="$HOME/.local/share/applications/$APP_ID.desktop"
AUTOSTART="$HOME/.config/autostart/$APP_ID.desktop"
CONF="$HOME/.config/feder-tresor"
UNIT="$HOME/.config/systemd/user/tresor-mount.service"
CHECK=/usr/libexec/feder-tresor-check
POLICY=/usr/share/polkit-1/actions/$APP_ID.policy
LOGIND=/etc/systemd/logind.conf.d/50-feder-tresor.conf
MOUNT="$HOME/Tresor"

gruen() { printf '\033[1;32m%s\033[0m\n' "$*"; }
hinweis() { printf '\033[1;33m%s\033[0m\n' "$*"; }

if [ "$(id -u)" = 0 ]; then
  echo "Bitte ohne sudo starten. Das Skript fragt selbst nach, wenn es sudo braucht."
  exit 1
fi

lesezeichen_weg() {
  local bm="$HOME/.config/gtk-3.0/bookmarks" uri="file://$MOUNT"
  [ -f "$bm" ] && sed -i "\#^$uri\( \|\$\)#d" "$bm" || true
}

if [ "${1:-}" = "--entfernen" ]; then
  echo "Die App „Tresor“ wird entfernt …"
  if systemctl --user is-active --quiet tresor-mount.service; then
    echo "Der Tresor ist noch offen. Er wird erst verschlossen."
    systemctl --user stop tresor-mount.service || true
  fi
  pkill -f "$BIN" 2>/dev/null || true
  rm -f "$BIN" "$ICON" "$DESKTOP" "$AUTOSTART"
  lesezeichen_weg
  gio set -t unset "$MOUNT" metadata::custom-icon 2>/dev/null || true
  if [ -f "$UNIT.vorher" ]; then
    mv -f "$UNIT.vorher" "$UNIT"
    echo "Dein früherer tresor-mount.service ist wiederhergestellt."
  fi
  systemctl --user daemon-reload || true
  sudo rm -f "$CHECK" "$POLICY" "$LOGIND"
  gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
  update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true
  gruen "Die App „Tresor“ ist entfernt. Deine Dateien in der Cloud bleiben unberührt."
  echo "Die Einstellungen in $CONF kannst du bei Bedarf selbst löschen."
  exit 0
fi

echo "Die App „Tresor“ wird installiert …"

# 1) Benötigte Pakete
fehlt=()
for p in rclone python3-gobject gtk4 libadwaita libsecret fuse3; do
  rpm -q "$p" >/dev/null 2>&1 || fehlt+=("$p")
done
if [ ${#fehlt[@]} -gt 0 ]; then
  echo "Es fehlen noch: ${fehlt[*]}"
  sudo dnf install -y "${fehlt[@]}"
fi
RCLONE="$(command -v rclone)"

# 2) Die App selbst
mkdir -p "$(dirname "$BIN")" "$(dirname "$ICON")" "$(dirname "$DESKTOP")" "$(dirname "$AUTOSTART")" "$CONF"
cat > "$BIN" <<'EOF_APP'
#!/usr/bin/python3
# Tresor – öffnet und schließt den verschlüsselten Cloud-Ordner (rclone crypt „tresor:“) per Klick.
# Teil der Feder-Familie. Läuft lokal; der Tresor bleibt in der Cloud, in der er angelegt wurde.

import json
import math
import os
import sys
import threading
import time
import base64
import urllib.request

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango, PangoCairo  # noqa: E402

APP_ID = 'io.github.lianehpixel.FederTresor'
VERSION = '1.0.2'
HOME = os.path.expanduser('~')
MOUNT = os.path.join(HOME, 'Tresor')
CONF_DIR = os.path.join(GLib.get_user_config_dir(), 'feder-tresor')
SETTINGS_FILE = os.path.join(CONF_DIR, 'einstellungen.json')
RC_ENV = os.path.join(CONF_DIR, 'rc.env')
RC_URL = 'http://127.0.0.1:5573/'
SERVICE = 'tresor-mount.service'
CHECK = '/usr/libexec/feder-tresor-check'
DATA_DIR = os.path.join(GLib.get_user_data_dir(), 'feder-tresor')
BOOKMARKS = os.path.join(GLib.get_user_config_dir(), 'gtk-3.0', 'bookmarks')
ICON_FILE = os.path.join(GLib.get_user_data_dir(), 'icons', 'hicolor', 'scalable', 'apps', APP_ID + '.svg')

DEFAULTS = {'sperren': True, 'ohne_nutzung': True, 'minuten': 30, 'ruhezustand': True,
            'nach_anmelden': False, 'in_files': True}
MINUTEN_WAHL = [10, 15, 30, 45, 60, 90]

PETROL, GRUEN, OCKER, HIMBEERE = (0x1B, 0x8C, 0x91), (0x23, 0x91, 0x6A), (0xB5, 0x81, 0x18), (0xBE, 0x42, 0x5F)

CSS = """
.ft-window { background: #1F2B2D; border-radius: 22px; }
.ft-window, .ft-window label { font-family: Inter, "Noto Sans", sans-serif; color: #EEF3F2; }
.ft-apptitle { font-size: 17px; font-weight: 700; }
.ft-title { font-size: 54px; font-weight: 700; letter-spacing: -1px; }
.ft-text { font-size: 18px; color: #C9D5D4; }
button.ft-round { min-width: 40px; min-height: 40px; padding: 0; border-radius: 20px; border: none;
  box-shadow: none; background: rgba(255,255,255,.14); color: #EEF3F2; }
button.ft-round:hover { background: rgba(255,255,255,.22); }
.ft-settings button.ft-round { background: rgba(255,255,255,.09); }
.ft-settings button.ft-round:hover { background: rgba(255,255,255,.16); }
button.ft-primary { min-height: 52px; padding: 0 26px; border-radius: 26px; border: none; box-shadow: none;
  background: #EEF3F2; }
button.ft-primary:hover { background: #ffffff; }
button.ft-primary label, button.ft-primary { color: #1F2B2D; font-size: 17px; font-weight: 600; }
button.ft-secondary { min-height: 52px; padding: 0 26px; border-radius: 26px; border: none; box-shadow: none;
  background: rgba(255,255,255,.13); }
button.ft-secondary:hover { background: rgba(255,255,255,.2); }
button.ft-secondary label, button.ft-secondary { color: #ffffff; font-size: 17px; font-weight: 600; }
button.ft-primary:disabled { background: rgba(238,243,242,.75); }
.ft-h2 { font-size: 32px; font-weight: 700; }
.ft-group { font-size: 14px; font-weight: 500; color: #A9BAB9; }
.ft-row-name { font-size: 16px; font-weight: 500; }
.ft-row-sub, .ft-row-sub label { font-size: 14px; color: #C9D5D4; }
menubutton.ft-pick > button { padding: 0; min-height: 0; background: none; box-shadow: none; border: none; }
menubutton.ft-pick { color: #C9D5D4; }
popover.ft-pop contents { background: #2F3F42; border-radius: 14px; padding: 6px; }
popover.ft-pop button { border-radius: 10px; padding: 6px 14px; background: none; }
popover.ft-pop button:hover { background: rgba(255,255,255,.1); }
popover.ft-pop label { color: #EEF3F2; font-size: 15px; }
switch { min-width: 44px; min-height: 26px; padding: 0; border: none; border-radius: 13px;
  background: #3B4C4F; box-shadow: none; outline-color: transparent; }
switch:checked { background: #1B8C91; }
switch slider { min-width: 20px; min-height: 20px; margin: 3px; border-radius: 10px; background: #EEF3F2;
  box-shadow: none; border: none; }
switch image { color: transparent; }
"""


# ---------------------------------------------------------------- Einstellungen

def lade_einstellungen():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE) as f:
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return s


def speichere_einstellungen(s):
    os.makedirs(CONF_DIR, exist_ok=True)
    tmp = SETTINGS_FILE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(s, f, indent=2)
    os.replace(tmp, SETTINGS_FILE)


def setze_lesezeichen(an):
    """Tresor links in Files (GTK-Lesezeichen) zeigen oder entfernen."""
    uri = Gio.File.new_for_path(MOUNT).get_uri()
    try:
        with open(BOOKMARKS) as f:
            zeilen = [z.rstrip('\n') for z in f]
    except OSError:
        zeilen = []
    ohne = [z for z in zeilen if z.split(' ')[0] != uri]
    neu = ohne + [uri + ' Tresor'] if an else ohne
    if neu != zeilen:
        os.makedirs(os.path.dirname(BOOKMARKS), exist_ok=True)
        with open(BOOKMARKS, 'w') as f:
            f.write(''.join(z + '\n' for z in neu))
    if an and os.path.exists(ICON_FILE):
        try:
            os.makedirs(MOUNT, exist_ok=True)
            Gio.File.new_for_path(MOUNT).set_attribute_string(
                'metadata::custom-icon', Gio.File.new_for_path(ICON_FILE).get_uri(),
                Gio.FileQueryInfoFlags.NONE, None)
        except GLib.Error:
            pass


# ---------------------------------------------------------------- Tresor (Hintergrund)

class Tresor:
    """Steuert tresor-mount.service und beobachtet, wann der Tresor zu schließen ist."""

    def __init__(self, app, demo=None):
        self.app = app
        self.demo = demo
        self.zustand = 'zu'          # zu | pruefen | oeffnen | offen | schliessen
        self.fehler = ''
        self.ausstehend = 0
        self.letzte_nutzung = time.monotonic()
        self.hemmung_fd = None
        self.beobachter = None
        self.einst = lade_einstellungen()
        if demo:
            self.zustand = {'zu': 'zu', 'offen': 'offen', 'offen-ohne-zeit': 'offen',
                            'schliessen': 'schliessen', 'einstellungen': 'zu', 'leer': 'zu'}.get(demo, 'zu')
            self.ausstehend = 2 if demo == 'schliessen' else 0
            if demo == 'offen-ohne-zeit':
                self.einst['ohne_nutzung'] = False
            if demo == 'offen':
                self.letzte_nutzung = time.monotonic() - 6 * 60 - 1
            return
        self.zustand = 'offen' if self.ist_offen() else 'zu'
        self._dbus_verbinden()
        GLib.timeout_add_seconds(5, self._takt)
        if self.zustand == 'offen':
            self._beim_oeffnen()

    # -- Abfragen
    def eingerichtet(self):
        """Gibt es den rclone-Remote „tresor:“? Ohne ihn zeigt die App nur einen Hinweis."""
        if self.demo:
            return self.demo != 'leer'
        if self.zustand != 'zu':
            return True
        pfad = os.environ.get('RCLONE_CONFIG') or os.path.join(GLib.get_user_config_dir(), 'rclone', 'rclone.conf')
        try:
            with open(pfad, encoding='utf-8', errors='replace') as f:
                inhalt = f.read()
        except OSError:
            return False
        if inhalt.startswith('# Encrypted rclone configuration'):
            return True   # verschlüsselt: nicht lesbar, also annehmen, dass er da ist
        return any(z.strip() == '[tresor]' for z in inhalt.splitlines())

    def ist_offen(self):
        try:
            r = Gio.Subprocess.new(['systemctl', '--user', 'is-active', '--quiet', SERVICE],
                                   Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
            r.wait()
            return r.get_successful() and os.path.ismount(MOUNT)
        except GLib.Error:
            return False

    def rest_minuten(self):
        if not self.einst['ohne_nutzung']:
            return None
        gesamt = self.einst['minuten'] * 60
        rest = gesamt - (time.monotonic() - self.letzte_nutzung)
        return max(0, math.ceil(rest / 60))

    def genutzt(self):
        self.letzte_nutzung = time.monotonic()
        self.app.aktualisieren()

    # -- Öffnen
    def oeffnen(self):
        if self.zustand != 'zu' or not self.eingerichtet():
            return
        self.fehler = ''
        self.zustand = 'pruefen'
        self.app.aktualisieren()
        if self.demo:
            GLib.timeout_add(1200, lambda: (self._demo_offen(), False)[1])
            return
        try:
            p = Gio.Subprocess.new(['pkexec', CHECK], Gio.SubprocessFlags.STDERR_SILENCE)
            p.wait_async(None, self._geprueft)
        except GLib.Error as e:
            self._fehlschlag('Die Abfrage konnte nicht starten (%s).' % e.message)

    def _demo_offen(self):
        self.zustand = 'offen'
        self.letzte_nutzung = time.monotonic()
        self.app.aktualisieren()

    def _geprueft(self, p, res):
        try:
            p.wait_finish(res)
        except GLib.Error:
            pass
        if not p.get_if_exited() or p.get_exit_status() != 0:
            self.zustand = 'zu'
            self.app.aktualisieren()
            return
        self.zustand = 'oeffnen'
        self.app.aktualisieren()
        p2 = Gio.Subprocess.new(['systemctl', '--user', 'start', SERVICE],
                                Gio.SubprocessFlags.STDERR_PIPE)
        p2.communicate_utf8_async(None, None, self._gestartet)

    def _gestartet(self, p, res):
        try:
            _, _, err = p.communicate_utf8_finish(res)
        except GLib.Error as e:
            err = e.message
        if p.get_successful() and os.path.ismount(MOUNT):
            self.zustand = 'offen'
            self._beim_oeffnen()
        else:
            self._fehlschlag('Öffnen hat nicht geklappt. Ist die Cloud erreichbar?')
            if err:
                print(err, file=sys.stderr)
        self.app.aktualisieren()

    def _fehlschlag(self, text):
        self.zustand = 'zu'
        self.fehler = text
        self.app.aktualisieren()

    def _beim_oeffnen(self):
        self.letzte_nutzung = time.monotonic()
        self._hemmung_holen()
        try:
            self.beobachter = Gio.File.new_for_path(MOUNT).monitor_directory(
                Gio.FileMonitorFlags.WATCH_MOVES, None)
            self.beobachter.connect('changed', lambda *a: self.genutzt())
        except GLib.Error:
            self.beobachter = None

    # -- Schließen
    def schliessen(self, danach=None):
        if self.zustand not in ('offen', 'oeffnen'):
            if danach:
                danach()
            return
        self.zustand = 'schliessen'
        self.app.aktualisieren()
        if self.demo:
            GLib.timeout_add(2000, lambda: (self._geschlossen(danach), False)[1])
            return
        threading.Thread(target=self._schliessen_faden, args=(danach,), daemon=True).start()

    def _schliessen_faden(self, danach):
        ende = time.monotonic() + 30 * 60
        while time.monotonic() < ende:
            n = self._uploads()
            GLib.idle_add(self._zeige_ausstehend, n)
            if n == 0:
                break
            time.sleep(1.5)
        os.system('systemctl --user stop ' + SERVICE + ' >/dev/null 2>&1')
        GLib.idle_add(self._geschlossen, danach)

    def _zeige_ausstehend(self, n):
        self.ausstehend = n
        self.app.aktualisieren()
        return False

    def _uploads(self):
        """Zahl der Dateien, die rclone noch in die Cloud hochladen muss."""
        try:
            env = dict(z.strip().split('=', 1) for z in open(RC_ENV) if '=' in z)
            req = urllib.request.Request(RC_URL + 'vfs/stats', data=b'{}', method='POST',
                                         headers={'Content-Type': 'application/json'})
            tok = base64.b64encode(('%s:%s' % (env.get('RCLONE_RC_USER', ''),
                                               env.get('RCLONE_RC_PASS', ''))).encode()).decode()
            req.add_header('Authorization', 'Basic ' + tok)
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(req, timeout=3) as r:
                d = json.load(r).get('diskCache', {})
            return int(d.get('uploadsInProgress', 0)) + int(d.get('uploadsQueued', 0))
        except Exception:
            return 0

    def _geschlossen(self, danach):
        self.zustand = 'zu'
        self.ausstehend = 0
        if self.beobachter:
            self.beobachter.cancel()
            self.beobachter = None
        self._hemmung_freigeben()
        self.app.aktualisieren()
        if danach:
            danach()
        return False

    # -- Automatisch schließen
    def _takt(self):
        offen = self.ist_offen()
        if self.zustand == 'offen' and not offen:
            self._geschlossen(None)
        elif self.zustand == 'zu' and offen:
            self.zustand = 'offen'
            self._beim_oeffnen()
            self.app.aktualisieren()
        if self.zustand == 'offen':
            if self._in_benutzung():
                self.letzte_nutzung = time.monotonic()
            if self.einst['ohne_nutzung'] and self.rest_minuten() == 0:
                self.schliessen()
            self.app.aktualisieren()
        return True

    def _in_benutzung(self):
        """Hat ein Programm gerade eine Datei im Tresor offen (oder steht darin)?"""
        uid = os.getuid()
        pfad = os.path.realpath(MOUNT)
        eigen = str(os.getpid())
        for pid in os.listdir('/proc'):
            if not pid.isdigit() or pid == eigen:
                continue
            try:
                if os.stat('/proc/' + pid).st_uid != uid:
                    continue
                ziele = [os.readlink('/proc/%s/cwd' % pid)]
                fd_dir = '/proc/%s/fd' % pid
                for fd in os.listdir(fd_dir):
                    try:
                        ziele.append(os.readlink(os.path.join(fd_dir, fd)))
                    except OSError:
                        pass
            except OSError:
                continue
            for z in ziele:
                if z == pfad or z.startswith(pfad + '/'):
                    if 'rclone' in open('/proc/%s/comm' % pid).read():
                        break
                    return True
        return False

    def _dbus_verbinden(self):
        try:
            self.sitzung = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self.sitzung.signal_subscribe(None, 'org.gnome.ScreenSaver', 'ActiveChanged',
                                          '/org/gnome/ScreenSaver', None, Gio.DBusSignalFlags.NONE,
                                          self._sperre, None)
        except GLib.Error:
            self.sitzung = None
        try:
            self.system = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self.system.signal_subscribe('org.freedesktop.login1', 'org.freedesktop.login1.Manager',
                                         'PrepareForSleep', '/org/freedesktop/login1', None,
                                         Gio.DBusSignalFlags.NONE, self._schlaf, None)
        except GLib.Error:
            self.system = None

    def _sperre(self, conn, sender, path, iface, signal, params, data):
        if params.unpack()[0] and self.einst['sperren'] and self.zustand == 'offen':
            self.schliessen()

    def _schlaf(self, conn, sender, path, iface, signal, params, data):
        if params.unpack()[0]:
            if self.einst['ruhezustand'] and self.zustand in ('offen', 'schliessen'):
                if self.zustand == 'offen':
                    self.schliessen()
            else:
                self._hemmung_freigeben()
        elif self.zustand == 'offen':
            self._hemmung_holen()

    def _hemmung_holen(self):
        """Bittet logind, vor dem Ruhezustand zu warten, bis der Tresor zu ist."""
        if self.hemmung_fd is not None or not self.system or not self.einst['ruhezustand']:
            return
        try:
            res, fds = self.system.call_with_unix_fd_list_sync(
                'org.freedesktop.login1', '/org/freedesktop/login1', 'org.freedesktop.login1.Manager',
                'Inhibit', GLib.Variant('(ssss)', ('sleep', 'Tresor',
                                                   'Tresor wird vor dem Ruhezustand verschlossen', 'delay')),
                GLib.VariantType('(h)'), Gio.DBusCallFlags.NONE, -1, None, None)
            self.hemmung_fd = fds.get(res.unpack()[0])
        except GLib.Error:
            self.hemmung_fd = None

    def _hemmung_freigeben(self):
        if self.hemmung_fd is not None:
            try:
                os.close(self.hemmung_fd)
            except OSError:
                pass
            self.hemmung_fd = None

    def einstellung(self, schluessel, wert):
        self.einst[schluessel] = wert
        if not self.demo:
            speichere_einstellungen(self.einst)
            if schluessel == 'in_files':
                setze_lesezeichen(wert)
            if schluessel == 'ruhezustand' and self.zustand == 'offen':
                self._hemmung_holen() if wert else self._hemmung_freigeben()
        if schluessel in ('minuten', 'ohne_nutzung'):
            self.letzte_nutzung = time.monotonic()
        self.app.aktualisieren()


# ---------------------------------------------------------------- Zeichnen

def _mischen(a, b, t):
    return tuple((a[i] + (b[i] - a[i]) * t) / 255 for i in range(3))


def _farbe_bei(t):
    """Verlauf Petrol → Grün → Ocker → Himbeere (t von 0 bis 1)."""
    stufen = [PETROL, GRUEN, OCKER, HIMBEERE]
    t = min(max(t, 0), 1) * 3
    i = min(int(t), 2)
    return _mischen(stufen[i], stufen[i + 1], t - i)


def _farbe_voll(t):
    """Geschlossener Kreis: wie oben, am Ende zurück zu Petrol."""
    stufen = [PETROL, GRUEN, OCKER, HIMBEERE, PETROL]
    t = min(max(t, 0), 1) * 4
    i = min(int(t), 3)
    return _mischen(stufen[i], stufen[i + 1], t - i)


def zeichne_schimmer(cr, w, h, flecken):
    cr.set_source_rgb(0x1F / 255, 0x2B / 255, 0x2D / 255)
    cr.paint()
    import cairo
    for (rx, ry, cx, cy, farbe, alpha, ende) in flecken:
        cr.save()
        cr.translate(cx * w, cy * h)
        cr.scale(max(rx * w, 1), max(ry * h, 1))
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        r, gg, b = (c / 255 for c in farbe)
        schritte = 8
        for k in range(schritte + 1):
            t = k / schritte
            # weich auslaufen lassen, ohne harte Kante
            g.add_color_stop_rgba(t * ende, r, gg, b, alpha * (1 - t) ** 1.15)
        g.add_color_stop_rgba(1, r, gg, b, 0)
        cr.set_source(g)
        cr.paint()
        cr.restore()


SCHIMMER_HAUPT = [(0.70, 0.95, 0.00, 0, PETROL, .9, .68), (0.48, 0.74, 0.42, 0, GRUEN, .5, .66),
                  (0.60, 0.90, 1.00, 0, HIMBEERE, .75, .66), (0.38, 0.60, 0.73, 0, OCKER, .42, .66)]
SCHIMMER_EINST = [(0.75, 0.60, 0.00, 0, PETROL, .5, .70), (0.60, 0.55, 1.00, 0, HIMBEERE, .32, .70)]


def zeichne_schloss(cr, cx, cy, groesse, offen):
    s = groesse / 24
    cr.save()
    cr.translate(cx - groesse / 2, cy - groesse / 2)
    cr.scale(s, s)
    cr.set_source_rgb(1, 1, 1)
    cr.set_line_width(1.6)
    cr.set_line_cap(1)
    cr.set_line_join(1)
    x, y, w, h, r = 4.5, 10.5, 15, 10.5, 2.6
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()
    cr.stroke()
    cr.move_to(8, 10.5)
    cr.line_to(8, 7)
    if offen:
        cr.arc(12, 7, 4, math.pi, math.pi + 1.95)
    else:
        cr.arc(12, 7, 4, math.pi, 2 * math.pi)
        cr.line_to(16, 10.5)
    cr.stroke()
    cr.move_to(12, 14.6)
    cr.line_to(12, 16.8)
    cr.stroke()
    cr.restore()


def zeichne_text(cr, text, px, gewicht, farbe, cx, y):
    lay = PangoCairo.create_layout(cr)
    fd = Pango.FontDescription.from_string('Inter, Noto Sans')
    fd.set_absolute_size(px * Pango.SCALE)
    fd.set_weight(gewicht)
    lay.set_font_description(fd)
    lay.set_text(text, -1)
    w, h = lay.get_pixel_size()
    cr.set_source_rgb(*farbe)
    cr.move_to(cx - w / 2, y)
    PangoCairo.show_layout(cr, lay)
    return h


class Ring(Gtk.DrawingArea):
    GROESSE = 276
    DICKE = 17

    def __init__(self):
        super().__init__()
        self.set_size_request(self.GROESSE, self.GROESSE)
        self.set_valign(Gtk.Align.CENTER)
        self.anteil = 1.0
        self.mitte = 'zu'       # zu | offen | zahl
        self.zahl = ''
        self.set_draw_func(self._zeichnen)

    def setzen(self, anteil, mitte, zahl=''):
        self.anteil, self.mitte, self.zahl = anteil, mitte, zahl
        self.queue_draw()

    def _zeichnen(self, area, cr, w, h):
        cx, cy = w / 2, h / 2
        r = min(w, h) / 2 - self.DICKE / 2
        cr.set_line_width(self.DICKE)
        cr.set_line_cap(0)
        start = -math.pi / 2
        voll = self.anteil >= 1
        bogen = 2 * math.pi * self.anteil
        n = 360
        for i in range(n):
            a0 = 2 * math.pi * i / n
            a1 = 2 * math.pi * (i + 1) / n
            if a0 >= bogen:
                break
            t = a0 / (2 * math.pi) if voll else (a0 / bogen if bogen else 0)
            cr.set_source_rgb(*(_farbe_voll(t) if voll else _farbe_bei(t)))
            cr.arc(cx, cy, r, start + a0, start + min(a1, bogen) + 0.004)
            cr.stroke()
        if not voll:
            cr.set_source_rgba(1, 1, 1, .09)
            cr.arc(cx, cy, r, start + bogen, start + 2 * math.pi)
            cr.stroke()
        if self.mitte == 'zahl':
            zeichne_text(cr, self.zahl, 84, Pango.Weight.BOLD, (0xEE / 255, 0xF3 / 255, 0xF2 / 255), cx, cy - 66)
            zeichne_text(cr, 'Minuten übrig', 17, Pango.Weight.NORMAL,
                         (0xC9 / 255, 0xD5 / 255, 0xD4 / 255), cx, cy + 34)
        else:
            zeichne_schloss(cr, cx, cy, 84, self.mitte == 'offen')


class Schimmer(Gtk.DrawingArea):
    def __init__(self, flecken):
        super().__init__()
        self.flecken = flecken
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.set_draw_func(lambda a, cr, w, h: zeichne_schimmer(cr, w, h, self.flecken))


def _bogen_pfad(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def _symbol_pfade(cr, name):
    """Zeichnet die Linien eines Symbols im 24er-Raster und gibt die Strichbreite zurück."""
    if name in ('schloss', 'schloss-offen'):
        _bogen_pfad(cr, 5, 11, 14, 10, 2.5)
        cr.move_to(8, 11)
        cr.line_to(8, 7.5)
        if name == 'schloss':
            cr.arc(12, 7.5, 4, math.pi, 2 * math.pi)
            cr.line_to(16, 11)
        else:
            cr.arc(12, 7.5, 4, math.pi, math.pi * 1.83)
        cr.move_to(12, 15)
        cr.line_to(12, 17)
        return 2.2
    if name == 'ordner':
        cr.move_to(3, 7.5)
        cr.arc(5.5, 7.5, 2.5, math.pi, 3 * math.pi / 2)
        cr.line_to(9, 5)
        cr.line_to(11, 7)
        cr.line_to(18.5, 7)
        cr.arc(18.5, 9.5, 2.5, -math.pi / 2, 0)
        cr.line_to(21, 16.5)
        cr.arc(18.5, 16.5, 2.5, 0, math.pi / 2)
        cr.line_to(5.5, 19)
        cr.arc(5.5, 16.5, 2.5, math.pi / 2, math.pi)
        cr.close_path()
        return 2.2
    if name == 'regler':
        for (x1, y1, x2, y2) in ((4, 8, 13, 8), (17, 8, 20, 8), (4, 16, 7, 16), (11, 16, 20, 16)):
            cr.move_to(x1, y1)
            cr.line_to(x2, y2)
        cr.new_sub_path()
        cr.arc(15, 8, 2, 0, 2 * math.pi)
        cr.new_sub_path()
        cr.arc(9, 16, 2, 0, 2 * math.pi)
        return 2
    if name == 'schliessen':
        cr.move_to(6, 6)
        cr.line_to(18, 18)
        cr.move_to(18, 6)
        cr.line_to(6, 18)
        return 2.2
    if name == 'zurueck':
        cr.move_to(15, 6)
        cr.line_to(9, 12)
        cr.line_to(15, 18)
        return 2.2
    if name == 'pfeil':
        cr.move_to(6, 9)
        cr.line_to(12, 15)
        cr.line_to(18, 9)
        return 2.6
    return 2


class Symbol(Gtk.DrawingArea):
    """Kleines Liniensymbol, in der Textfarbe des Knopfs gezeichnet."""

    def __init__(self, name, groesse=18):
        super().__init__()
        self.name = name
        self.set_content_width(groesse)
        self.set_content_height(groesse)
        self.set_valign(Gtk.Align.CENTER)
        self.set_halign(Gtk.Align.CENTER)
        self.set_draw_func(self._zeichnen)

    def setzen(self, name):
        self.name = name
        self.queue_draw()

    def _zeichnen(self, area, cr, w, h):
        f = self.get_color()
        s = min(w, h) / 24
        cr.translate((w - 24 * s) / 2, (h - 24 * s) / 2)
        cr.scale(s, s)
        breite = _symbol_pfade(cr, self.name)
        cr.set_source_rgba(f.red, f.green, f.blue, f.alpha)
        cr.set_line_width(breite)
        cr.set_line_cap(1)   # rund
        cr.set_line_join(1)  # rund
        cr.stroke()


# ---------------------------------------------------------------- Oberfläche

def knopf(icon, text, klasse):
    b = Gtk.Button()
    b.add_css_class(klasse)
    box = Gtk.Box(spacing=12)
    box.set_halign(Gtk.Align.CENTER)
    bild = Symbol(icon)
    lab = Gtk.Label(label=text)
    box.append(bild)
    box.append(lab)
    b.set_child(box)
    b.bild, b.lab = bild, lab
    return b


def rundknopf(icon, hinweis):
    b = Gtk.Button()
    b.add_css_class('ft-round')
    b.set_tooltip_text(hinweis)
    b.update_property([Gtk.AccessibleProperty.LABEL], [hinweis])
    b.set_child(Symbol(icon))
    b.set_valign(Gtk.Align.CENTER)
    return b



# ---------------------------------------------------------------- Vollbild
# Im großen Fenster (Vollbild, maximiert) wird die Seite als Ganzes größer
# gezeichnet: gleicher Aufbau wie im Mini-Fenster, nur größer (bis 1,6-fach).
import math
from gi.repository import Gsk


class ZoomBin(Gtk.Widget):
    def __init__(self, child, base_w, base_h, max_scale=1.6):
        super().__init__(hexpand=True, vexpand=True)
        self.base_w, self.base_h, self.max_scale = base_w, base_h, max_scale
        self.child = child
        child.set_parent(self)
        self.scale = 1.0

    def do_measure(self, orientation, for_size):
        mn, nat, _a, _b = self.child.measure(orientation, -1)
        return mn, nat, -1, -1

    def do_size_allocate(self, w, h, baseline):
        s = min(w / self.base_w, h / self.base_h, self.max_scale)
        s = math.floor(s * 20) / 20
        if s < 1.15:
            s = 1.0
        self.scale = s
        if s == 1.0:
            self.child.allocate(w, h, baseline, None)
            return
        self.child.allocate(int(w / s), int(h / s), -1, Gsk.Transform().scale(s, s))

    def do_snapshot(self, snap):
        self.snapshot_child(self.child, snap)

    def do_dispose(self):
        if self.child:
            self.child.unparent()
            self.child = None


class Fenster(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Tresor')
        self.app = app
        self.set_default_size(900, 540)
        self.set_size_request(900, 540)
        self.add_css_class('ft-window')
        self.connect('close-request', self._verstecken)

        self.stapel = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=180)
        self.stapel.add_named(self._hauptseite(), 'haupt')
        self.stapel.add_named(self._einstellungsseite(), 'einstellungen')
        self.set_content(ZoomBin(self.stapel, 900, 540))

    def _verstecken(self, *a):
        self.set_visible(False)
        self.stapel.set_visible_child_name('haupt')
        return True

    def _kopf(self, links, rechts):
        griff = Gtk.WindowHandle()
        box = Gtk.Box(spacing=12)
        box.set_margin_top(18)
        box.set_margin_start(22)
        box.set_margin_end(18)
        for w in links:
            box.append(w)
        fueller = Gtk.Box()
        fueller.set_hexpand(True)
        box.append(fueller)
        for w in rechts:
            box.append(w)
        griff.set_child(box)
        return griff

    def _hauptseite(self):
        ueber = Gtk.Overlay()
        ueber.set_child(Schimmer(SCHIMMER_HAUPT))
        senkrecht = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        titel = Gtk.Label(label='Tresor')
        titel.add_css_class('ft-apptitle')
        einst = rundknopf('regler', 'Einstellungen')
        einst.connect('clicked', lambda b: self.stapel.set_visible_child_name('einstellungen'))
        zu = rundknopf('schliessen', 'Fenster schließen')
        zu.connect('clicked', lambda b: self.close())
        senkrecht.append(self._kopf([titel], [einst, zu]))

        inhalt = Gtk.Box(spacing=32)
        inhalt.set_vexpand(True)
        inhalt.set_valign(Gtk.Align.CENTER)
        inhalt.set_margin_start(52)
        inhalt.set_margin_end(72)
        inhalt.set_margin_bottom(36)

        links = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        links.set_hexpand(True)
        links.set_valign(Gtk.Align.CENTER)
        links.set_size_request(440, -1)
        self.ueberschrift = Gtk.Label(xalign=0, wrap=True, max_width_chars=14)
        self.ueberschrift.add_css_class('ft-title')
        self.text = Gtk.Label(xalign=0, wrap=True, max_width_chars=38)
        self.text.add_css_class('ft-text')
        knoepfe = Gtk.Box(spacing=12)
        knoepfe.set_margin_top(10)
        self.k_oeffnen = knopf('schloss-offen', 'Tresor öffnen', 'ft-primary')
        self.k_oeffnen.connect('clicked', lambda b: self.app.tresor.oeffnen())
        self.k_schliessen = knopf('schloss', 'Tresor schließen', 'ft-primary')
        self.k_schliessen.connect('clicked', lambda b: self.app.tresor.schliessen())
        self.k_dateien = knopf('ordner', 'Dateien anzeigen', 'ft-secondary')
        self.k_dateien.connect('clicked', self._dateien_zeigen)
        for k in (self.k_oeffnen, self.k_schliessen, self.k_dateien):
            knoepfe.append(k)
        links.append(self.ueberschrift)
        links.append(self.text)
        links.append(knoepfe)

        self.ring = Ring()
        inhalt.append(links)
        inhalt.append(self.ring)
        senkrecht.append(inhalt)
        ueber.add_overlay(senkrecht)
        return ueber

    def _dateien_zeigen(self, b):
        self.app.tresor.genutzt()
        if self.app.tresor.demo:
            return
        uri = Gio.File.new_for_path(MOUNT).get_uri()
        for befehl in (['feder-files', MOUNT], ['nautilus', MOUNT]):
            if GLib.find_program_in_path(befehl[0]):
                Gio.Subprocess.new(befehl, Gio.SubprocessFlags.NONE)
                return
        Gio.AppInfo.launch_default_for_uri(uri, None)

    def _einstellungsseite(self):
        t = self.app.tresor
        ueber = Gtk.Overlay()
        ueber.add_css_class('ft-settings')
        ueber.set_child(Schimmer(SCHIMMER_EINST))
        senkrecht = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        zurueck = rundknopf('zurueck', 'Zurück')
        zurueck.connect('clicked', lambda b: self.stapel.set_visible_child_name('haupt'))
        zu = rundknopf('schliessen', 'Fenster schließen')
        zu.connect('clicked', lambda b: self.close())
        senkrecht.append(self._kopf([zurueck], [zu]))

        spalte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        spalte.set_size_request(560, -1)
        spalte.set_halign(Gtk.Align.CENTER)
        spalte.set_margin_top(-4)
        h = Gtk.Label(label='Einstellungen', xalign=0)
        h.add_css_class('ft-h2')
        h.set_margin_bottom(22)
        spalte.append(h)

        def gruppe(name):
            g = Gtk.Label(label=name, xalign=0)
            g.add_css_class('ft-group')
            g.set_margin_bottom(8)
            spalte.append(g)

        def zeile(name, unter, schluessel, letzte=False):
            z = Gtk.Box(spacing=16)
            z.set_margin_top(10)
            z.set_margin_bottom(32 if letzte else 10)
            texte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            texte.set_hexpand(True)
            n = Gtk.Label(label=name, xalign=0)
            n.add_css_class('ft-row-name')
            texte.append(n)
            if isinstance(unter, str):
                u = Gtk.Label(label=unter, xalign=0)
                u.add_css_class('ft-row-sub')
                texte.append(u)
            else:
                texte.append(unter)
            sw = Gtk.Switch(active=t.einst[schluessel], valign=Gtk.Align.CENTER)
            sw.update_property([Gtk.AccessibleProperty.LABEL], [name])
            sw.connect('notify::active', lambda s, p: t.einstellung(schluessel, s.get_active()))
            z.append(texte)
            z.append(sw)
            spalte.append(z)

        gruppe('Automatisch schließen')
        zeile('Beim Sperren des Bildschirms', 'Zuklappen oder über das Menü oben rechts', 'sperren')
        zeile('Ohne Nutzung', self._minuten_wahl(), 'ohne_nutzung')
        zeile('Vor dem Ruhezustand', 'Wartet, bis alles hochgeladen ist', 'ruhezustand', letzte=True)
        gruppe('Anzeige')
        zeile('Nach dem Anmelden öffnen', 'Fragt trotzdem nach dem Gesicht', 'nach_anmelden')
        zeile('In Files anzeigen', 'Links in der Leiste', 'in_files')

        senkrecht.append(spalte)
        ueber.add_overlay(senkrecht)
        return ueber

    def _minuten_wahl(self):
        t = self.app.tresor
        mb = Gtk.MenuButton()
        mb.add_css_class('ft-pick')
        mb.add_css_class('ft-row-sub')
        mb.set_halign(Gtk.Align.START)
        box = Gtk.Box(spacing=6)
        lab = Gtk.Label(label='Nach %d Minuten' % t.einst['minuten'])
        pfeil = Symbol('pfeil', 12)
        box.append(lab)
        box.append(pfeil)
        mb.set_child(box)
        mb.update_property([Gtk.AccessibleProperty.LABEL], ['Zeit ändern'])
        pop = Gtk.Popover()
        pop.add_css_class('ft-pop')
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        for m in MINUTEN_WAHL:
            b = Gtk.Button(label='%d Minuten' % m)
            b.get_child().set_xalign(0)

            def gewaehlt(_b, m=m):
                t.einstellung('minuten', m)
                lab.set_label('Nach %d Minuten' % m)
                pop.popdown()
            b.connect('clicked', gewaehlt)
            liste.append(b)
        pop.set_child(liste)
        mb.set_popover(pop)
        return mb

    def aktualisieren(self):
        t = self.app.tresor
        z = t.zustand
        texte = {
            'zu': ('Verschlossen', t.fehler or 'Deine Dateien liegen verschlüsselt in der Cloud.'),
            'pruefen': ('Verschlossen', 'Schau kurz in die Kamera.'),
            'oeffnen': ('Verschlossen', 'Wird geöffnet …'),
            'offen': ('Geöffnet', 'In Files unter „Tresor“.'),
            'schliessen': ('Wird verschlossen',
                           ('Noch %d %s hochgeladen.'
                            % (t.ausstehend, 'Datei wird' if t.ausstehend == 1 else 'Dateien werden'))
                           if t.ausstehend else 'Einen Moment …'),
        }[z]
        leer = z == 'zu' and not t.eingerichtet()
        if leer:
            texte = ('Kein Tresor', 'Anlegen in Assistant unter „Cloud“.')
        self.ueberschrift.set_label(texte[0])
        self.text.set_label(texte[1])
        self.text.set_max_width_chars(30 if z == 'offen' else 46)
        zu = z in ('zu', 'pruefen', 'oeffnen')
        self.k_oeffnen.set_visible(zu and not leer)
        self.k_oeffnen.set_sensitive(z == 'zu')
        self.k_oeffnen.lab.set_label({'pruefen': 'Gesicht wird erkannt …',
                                      'oeffnen': 'Wird geöffnet …'}.get(z, 'Tresor öffnen'))
        self.k_schliessen.set_visible(z == 'offen')
        self.k_dateien.set_visible(z == 'offen')
        if z == 'offen':
            rest = t.rest_minuten()
            if rest is None:
                self.ring.setzen(1.0, 'offen')
            else:
                self.ring.setzen(min(1.0, rest / t.einst['minuten']), 'zahl', str(rest))
        else:
            self.ring.setzen(1.0, 'zu')


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.tresor = None
        self.fenster = None
        self.gehalten = False

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        beenden = Gio.SimpleAction.new('beenden', None)
        beenden.connect('activate', lambda *a: self.quit())
        self.add_action(beenden)

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        demo = None
        for a in args:
            if a.startswith('--demo='):
                demo = a.split('=', 1)[1]
        if '--version' in args:
            cl.print_literal('Tresor %s\n' % VERSION)
            return 0
        if self.tresor is None:
            self.tresor = Tresor(self, demo)
        if not self.gehalten and not demo:
            self.hold()            # läuft weiter, damit das automatische Schließen klappt
            self.gehalten = True
        if '--hintergrund' in args:
            if self.tresor.einst['nach_anmelden'] and self.tresor.zustand == 'zu' and self.tresor.eingerichtet():
                self._fenster().present()
                self.tresor.oeffnen()
            return 0
        f = self._fenster()
        if demo == 'einstellungen':
            f.stapel.set_visible_child_name('einstellungen')
        f.present()
        return 0

    def _fenster(self):
        if self.fenster is None:
            self.fenster = Fenster(self)
            self.aktualisieren()
        return self.fenster

    def aktualisieren(self):
        if self.fenster is not None:
            self.fenster.aktualisieren()


if __name__ == '__main__':
    if '--version' in sys.argv[1:]:
        print('Tresor %s' % VERSION)
        sys.exit(0)
    sys.exit(App().run(sys.argv))
EOF_APP
chmod 755 "$BIN"

# 3) App-Symbol (A3)
cat > "$ICON" <<'EOF_ICON'
<svg width="512" height="512" viewBox="0 0 512 512" xmlns="http://www.w3.org/2000/svg" xmlns:c2pa="http://c2pa.org/manifest"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1B8C91"/><stop offset=".36" stop-color="#23916A"/><stop offset=".71" stop-color="#BE425F"/><stop offset="1" stop-color="#B58118"/></linearGradient><mask id="mg"><rect width="512" height="512" fill="#fff"/><circle cx="256" cy="300" r="24" fill="#000"/><rect x="245" y="306" width="22" height="50" rx="11" fill="#000"/></mask></defs><path d="M176 236V184a80 80 0 0 1 160 0v52" fill="none" stroke="#1B8C91" stroke-width="40" stroke-linecap="round"/><rect x="128" y="222" width="256" height="200" rx="44" fill="url(#g)" mask="url(#mg)"/><metadata><c2pa:manifest>AAAWgmp1bWIAAAAeanVtZGMycGEAEQAQgAAAqgA4m3EDYzJwYQAAABZcanVtYgAAAEdqdW1kYzJtYQARABCAAACqADibcQN1cm46YzJwYTphMGNjYWMyYy0wNTIyLTQxNDgtYmVmOC1mODUyZWYyOWMyZDEAAAADl2p1bWIAAAApanVtZGMyYXMAEQAQgAAAqgA4m3EDYzJwYS5hc3NlcnRpb25zAAAAALxqdW1iAAAARGp1bWRjYm9yABEAEIAAAKoAOJtxE2MycGEuaW5ncmVkaWVudC52MwAAAAAYYzJzaLFVnpa34pTSpy/pg9S5njUAAABwY2JvcqNpZGM6Zm9ybWF0bWltYWdlL3N2Zyt4bWxqaW5zdGFuY2VJRHgseG1wOmlpZDo5Y2IzNTliNy02OGJhLTQ1YzYtODZlNy03YjZhMTZkMGJiMDlscmVsYXRpb25zaGlwaHBhcmVudE9mAAAB4mp1bWIAAABBanVtZGNib3IAEQAQgAAAqgA4m3ETYzJwYS5hY3Rpb25zLnYyAAAAABhjMnNoPA6TBNXLKnAcn8lowWmsPgAAAZljYm9yomdhY3Rpb25zgqJmYWN0aW9ua2MycGEub3BlbmVkanBhcmFtZXRlcnOha2luZ3JlZGllbnRzgaJjdXJseC1zZWxmI2p1bWJmPWMycGEuYXNzZXJ0aW9ucy9jMnBhLmluZ3JlZGllbnQudjNkaGFzaFggY9KwaSOeWhglHtTq8Vjzu+1QiWvsyLQEiI8Ts8kVeLWkZmFjdGlvbngdY29tLmFudGhyb3BpYy5jbGF1ZGUucHJvdmlkZWRqcGFyYW1ldGVyc6F4H2NvbS5hbnRocm9waWMub3JpZ2luLWNvbmZpZGVuY2VndW5rbm93bmtkZXNjcmlwdGlvbnhmQ2xhdWRlIHByb3ZpZGVkIHRoaXMgZmlsZSBhdCB0aGUgcmVxdWVzdCBvZiBhIHVzZXIgYW5kIG1heSBoYXZlIGNyZWF0ZWQgb3IgbW9kaWZpZWQgdGhlIGZpbGUgY29udGVudHMubXNvZnR3YXJlQWdlbnShZG5hbWVmQ2xhdWRlcmFsbEFjdGlvbnNJbmNsdWRlZPUAAADIanVtYgAAAEBqdW1kY2JvcgARABCAAACqADibcRNjMnBhLmhhc2guZGF0YQAAAAAYYzJzaGZOUL8DSaDDi7bXxxsZz8kAAACAY2JvcqVjYWxnZnNoYTI1NmNwYWRMAAAAAAAAAAAAAAAAZGhhc2hYIH8jHYyeo2ZGEePNE2dsTiJbB0T9X22r/qpyJAxxaDkoZG5hbWVuanVtYmYgbWFuaWZlc3RqZXhjbHVzaW9uc4GiZXN0YXJ0GQMCZmxlbmd0aBkeBAAAAj5qdW1iAAAAJ2p1bWRjMmNsABEAEIAAAKoAOJtxA2MycGEuY2xhaW0udjIAAAACD2Nib3KlY2FsZ2ZzaGEyNTZpc2lnbmF0dXJleE1zZWxmI2p1bWJmPS9jMnBhL3VybjpjMnBhOmEwY2NhYzJjLTA1MjItNDE0OC1iZWY4LWY4NTJlZjI5YzJkMS9jMnBhLnNpZ25hdHVyZWppbnN0YW5jZUlEeCx4bXA6aWlkOmZjYWMxYTVjLTM2NTctNDIzOC04MmU5LTliYjVjYzQ4YTU5ZXJjcmVhdGVkX2Fzc2VydGlvbnODomN1cmx4LXNlbGYjanVtYmY9YzJwYS5hc3NlcnRpb25zL2MycGEuaW5ncmVkaWVudC52M2RoYXNoWCBj0rBpI55aGCUe1OrxWPO77VCJa+zItASIjxOzyRV4taJjdXJseCpzZWxmI2p1bWJmPWMycGEuYXNzZXJ0aW9ucy9jMnBhLmFjdGlvbnMudjJkaGFzaFggZppRoHfxH+tZDcPFBA/kPKlGOnljqvaedcCGFzPVT2GiY3VybHgpc2VsZiNqdW1iZj1jMnBhLmFzc2VydGlvbnMvYzJwYS5oYXNoLmRhdGFkaGFzaFgggU04yL39ZoBOZtSVAZpMB44TP9gmZfrUYqDOsF8609V0Y2xhaW1fZ2VuZXJhdG9yX2luZm+jZG5hbWVvQW50aHJvcGljIEZpbGVzZ3ZlcnNpb25lMS4wLjBrc3BlY1ZlcnNpb25lMi40LjAAABA4anVtYgAAAChqdW1kYzJjcwARABCAAACqADibcQNjMnBhLnNpZ25hdHVyZQAAABAIY2JvctKEWQISogEmGCFZAgowggIGMIIBjaADAgECAhRA5aAK7sI50L64g/oGQgU9Z1UTADAKBggqhkjOPQQDAzBJMRcwFQYDVQQKEw5BbnRocm9waWMsIFBCQzEuMCwGA1UEAxMlQW50aHJvcGljIENvbnRlbnQgQ3JlZGVudGlhbHMgUm9vdCBDQTAeFw0yNjA4MDcxODQzNTZaFw0yODA4MDYxOTQzNTZaMEQxFzAVBgNVBAoTDkFudGhyb3BpYywgUEJDMSkwJwYDVQQDEyBBbnRocm9waWMgQ2xhdWRlIENvbnRlbnQgU2lnbmluZzBZMBMGByqGSM49AgEGCCqGSM49AwEHA0IABJh6CmvLUBgFFNU0vUKlOVtE6djd17L5SuwX0LemFisBM3dkd/3cyjxFA3Qo5S46fX0/ihY0VZ7mfb9KF703t5OjWDBWMA4GA1UdDwEB/wQEAwIHgDAVBgNVHSUEDjAMBgorBgEEAYPoXgIBMAwGA1UdEwEB/wQCMAAwHwYDVR0jBBgwFoAUzlHiBIFOZFsj+OPEz5o+nMHXXMIwCgYIKoZIzj0EAwMDZwAwZAIwMXMdFJ4BetLLVY7ORuE9noqbbAZOZn/aArXyTwFAZfKrPzxF2vPoJNf1+UCdg1XGAjBwX1zd9WGqYkqmL5SFqw1QySjr1zJfpJM9+1rdDwSPLMOPOjKuiXjoU/pUUeG9RwmhY3BhZFkNngAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAPZYQD2U3xjwOvogU9DaFKx6megElTwaRA1v5NB9RHkxiHIlhIsA91G+3gKb93/VSA9WXdlF/lZ1nNnrIWTNlOM3a8g=</c2pa:manifest></metadata></svg>
EOF_ICON

# 4) Eintrag im App-Menü und Autostart
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Tresor
Comment=Verschlüsselten Cloud-Ordner öffnen und schließen
Exec=$BIN
Icon=$APP_ID
Categories=Utility;Security;
Keywords=Tresor;Cloud;HiDrive;rclone;verschlüsselt;
StartupNotify=true
EOF
cat > "$AUTOSTART" <<EOF
[Desktop Entry]
Type=Application
Name=Tresor
Comment=Schließt den Tresor automatisch beim Sperren, ohne Nutzung und vor dem Ruhezustand
Exec=$BIN --hintergrund
Icon=$APP_ID
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF

# 5) Zugang für die App zu rclone (nur auf diesem Rechner, 127.0.0.1)
if [ ! -f "$CONF/rc.env" ]; then
  umask 077
  printf 'RCLONE_RC_USER=feder\nRCLONE_RC_PASS=%s\n' "$(head -c 24 /dev/urandom | base64 | tr -d '/+=')" > "$CONF/rc.env"
  umask 022
fi
chmod 600 "$CONF/rc.env"

# 6) Dienst, der den Tresor einhängt (startet nur über die App)
mkdir -p "$(dirname "$UNIT")" "$MOUNT"
NEU_UNIT="$(cat <<EOF
[Unit]
Description=Tresor (verschlüsselter Cloud-Ordner)
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
EnvironmentFile=%h/.config/feder-tresor/rc.env
Environment="RCLONE_PASSWORD_COMMAND=secret-tool lookup app feder-tresor"
ExecStartPre=/usr/bin/mkdir -p %h/Tresor
ExecStart=$RCLONE mount tresor: %h/Tresor --vfs-cache-mode full --vfs-cache-max-size 10G --rc --rc-addr 127.0.0.1:5573
ExecStop=/usr/bin/fusermount3 -u -z %h/Tresor
TimeoutStopSec=60
EOF
)"
if [ -f "$UNIT" ] && [ "$(cat "$UNIT")" != "$NEU_UNIT" ] && [ ! -f "$UNIT.vorher" ]; then
  cp "$UNIT" "$UNIT.vorher"
  echo "Dein bisheriger tresor-mount.service ist gesichert als tresor-mount.service.vorher"
fi
printf '%s\n' "$NEU_UNIT" > "$UNIT"
# kein automatischer Start beim Anmelden: das macht die App
systemctl --user disable tresor-mount.service >/dev/null 2>&1 || true
systemctl --user daemon-reload || true

# 7) Links in Files, mit dem Tresor-Symbol
bm="$HOME/.config/gtk-3.0/bookmarks"
mkdir -p "$(dirname "$bm")"
touch "$bm"
grep -q "^file://$MOUNT\( \|\$\)" "$bm" || echo "file://$MOUNT Tresor" >> "$bm"
gio set "$MOUNT" metadata::custom-icon "file://$ICON" 2>/dev/null || true

gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true

# 8) Systemteile (einmal sudo)
echo
echo "Jetzt fragt sudo einmal nach deinem Passwort (oder Gesicht) für drei kleine Systemdateien."
TMPD="$(mktemp -d)"
cat > "$TMPD/check" <<'EOF'
#!/bin/sh
# Tresor: prüft nur, ob du es bist (Gesicht, Finger oder Passwort über Polkit).
exit 0
EOF
cat > "$TMPD/policy" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <vendor>Feder</vendor>
  <action id="$APP_ID.oeffnen">
    <description>Tresor öffnen</description>
    <message>Bestätige, dass du deinen Tresor öffnen möchtest.</message>
    <icon_name>$APP_ID</icon_name>
    <defaults>
      <allow_any>no</allow_any>
      <allow_inactive>no</allow_inactive>
      <allow_active>auth_self</allow_active>
    </defaults>
    <annotate key="org.freedesktop.policykit.exec.path">$CHECK</annotate>
  </action>
</policyconfig>
EOF
cat > "$TMPD/logind" <<'EOF'
# Tresor: dem Tresor vor dem Ruhezustand bis zu 60 Sekunden zum Hochladen geben
[Login]
InhibitDelayMaxSec=60
EOF
sudo install -D -m 755 "$TMPD/check" "$CHECK"
sudo install -D -m 644 "$TMPD/policy" "$POLICY"
sudo install -D -m 644 "$TMPD/logind" "$LOGIND"
rm -rf "$TMPD"
sudo systemctl reload systemd-logind 2>/dev/null || true

echo
gruen "Die App „Tresor“ ist installiert."
echo "Du findest die App im App-Menü unter „Tresor“. Ab der nächsten Anmeldung läuft sie im Hintergrund mit."
echo "Entfernen: bash $(basename "$0") --entfernen"
