#!/usr/bin/python3
"""Dock-Farbe passend zum Hintergrundbild (Feder Assistant).
Helles Bild unten: Dock weiß durchscheinend mit dunklen Punkten. Dunkles Bild: die vorherigen Werte.
Läuft als Benutzerdienst, prüft jede Minute (auch die Diashow wechselt das Bild von selbst)."""
import json, os, subprocess, sys, time
import xml.etree.ElementTree as ET
import gi
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf

HOME = os.path.expanduser('~')
STAND = os.path.join(HOME, '.local', 'state', 'feder-assistant', 'dock-vorher.json')
D2D = '/org/gnome/shell/extensions/dash-to-dock/'
BMS = '/org/gnome/shell/extensions/blur-my-shell/'
HELL = {D2D + 'custom-background-color': 'true', D2D + 'background-color': "'#FFFFFF'",
        D2D + 'transparency-mode': "'FIXED'", D2D + 'background-opacity': '0.55',
        D2D + 'custom-theme-customize-running-dots': 'true',
        D2D + 'custom-theme-running-dots-color': "'#2E3A3C'",
        D2D + 'custom-theme-running-dots-border-color': "'#2E3A3C'",
        BMS + 'dash-to-dock/blur': 'false'}


DOCK_UUID = 'dash-to-dock@micxgx.gmail.com'
CSS_START, CSS_END = '/* feder-hell: Assistant, helles Dock */', '/* /feder-hell */'
# Gilt immer (hell und dunkel): weißes Raster auf dunklem Plättchen, grauer Trennstrich.
# So muss Dash to Dock beim Farbwechsel nie neu geladen werden; wirkt ab dem nächsten Anmelden.
CSS = (CSS_START + '\n'
       '#dashtodockContainer .show-apps .overview-icon { background-color: rgba(46, 58, 60, 0.62); border-radius: 12px; }\n'
       '#dashtodockContainer .show-apps:hover .overview-icon { background-color: rgba(46, 58, 60, 0.78); }\n'
       '#dashtodockContainer .dash-separator { background-color: rgba(128, 128, 128, 0.6); }\n' + CSS_END + '\n')


def stylesheet():
    """Stylesheet von Dash to Dock im eigenen Ordner (nur dort darf es geändert werden)."""
    p = os.path.join(HOME, '.local', 'share', 'gnome-shell', 'extensions', DOCK_UUID, 'stylesheet.css')
    return p if os.path.exists(p) else None


def css_setzen(hell):
    """Raster „Anwendungen anzeigen“ und Trennstrich auf hellem Dock dunkel. Gibt True zurück, wenn sich etwas geändert hat."""
    p = stylesheet()
    if not p:
        return False
    text = open(p, encoding='utf-8').read()
    if CSS_START in text:
        a = text.index(CSS_START)
        e = text.find(CSS_END, a)
        ohne = text[:a] + (text[e + len(CSS_END):].lstrip('\n') if e >= 0 else '')
    else:
        ohne = text
    neu = ohne.rstrip('\n') + '\n\n' + CSS if hell else ohne
    if neu == text:
        return False
    open(p, 'w', encoding='utf-8').write(neu)
    return True


def dock_neu_laden():
    try:
        subprocess.run(['gnome-extensions', 'disable', DOCK_UUID], timeout=20)
        time.sleep(1)
        subprocess.run(['gnome-extensions', 'enable', DOCK_UUID], timeout=20)
    except (OSError, subprocess.SubprocessError):
        pass


def read(key):
    return subprocess.run(['dconf', 'read', key], capture_output=True, text=True).stdout.strip()


def write(key, val):
    if val:
        subprocess.run(['dconf', 'write', key, val])
    else:
        subprocess.run(['dconf', 'reset', key])


def bild():
    uri = subprocess.run(['gsettings', 'get', 'org.gnome.desktop.background', 'picture-uri'],
                         capture_output=True, text=True).stdout.strip().strip("'")
    path = uri[7:] if uri.startswith('file://') else uri
    if path.endswith('.xml'):
        return aus_diashow(path)
    return path


def aus_diashow(path):
    """Welches Bild zeigt die GNOME-Diashow gerade?"""
    try:
        root = ET.parse(path).getroot()
        st = root.find('starttime')
        start = time.mktime((int(st.findtext('year')), int(st.findtext('month')), int(st.findtext('day')),
                             int(st.findtext('hour')), int(st.findtext('minute')), int(float(st.findtext('second'))), 0, 0, -1))
        parts = []
        for el in root:
            if el.tag == 'static':
                parts.append((float(el.findtext('duration')), el.findtext('file')))
            elif el.tag == 'transition':
                parts.append((float(el.findtext('duration')), el.findtext('to')))
        total = sum(d for d, _ in parts)
        t = (time.time() - start) % total
        for d, f in parts:
            if t < d:
                return f
            t -= d
    except Exception:
        return None
    return None


def ist_hell(path):
    """Mittlere Helligkeit im unteren Viertel (dort sitzt das Dock)."""
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 64, -1, True)
    except Exception:
        return None
    w, h, n, rs = pb.get_width(), pb.get_height(), pb.get_n_channels(), pb.get_rowstride()
    px = pb.get_pixels()
    total = cnt = 0
    for y in range(int(h * 0.75), h):
        for x in range(w):
            i = y * rs + x * n
            total += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]
            cnt += 1
    return cnt and total / cnt / 255 > 0.6


def vorher():
    try:
        return json.load(open(STAND))
    except (OSError, ValueError):
        v = {k: read(k) for k in HELL}
        os.makedirs(os.path.dirname(STAND), exist_ok=True)
        json.dump(v, open(STAND, 'w'))
        return v


def anwenden(hell, alt):
    for k, v in (HELL if hell else alt).items():
        if read(k) != v:
            write(k, v)


def main():
    alt = vorher()
    if sys.argv[1:] == ['--zurueck']:
        anwenden(False, alt)
        css_setzen(False)
        os.remove(STAND)
        return
    zuletzt = None
    while True:
        p = bild()
        hell = ist_hell(p) if p and os.path.exists(p) else None
        if hell is not None and hell != zuletzt:
            anwenden(hell, alt)
            zuletzt = hell
        css_setzen(True)  # bleibt drin, auch nach einem Update von Dash to Dock (wirkt ab dem nächsten Anmelden)
        time.sleep(60)


main()
