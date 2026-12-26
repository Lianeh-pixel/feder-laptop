#!/usr/bin/python3
# Printer (Feder Printer): Drucker verbinden, Toner, Scannen und Drucken auf Lias Laptop (Fedora, GNOME).
# Läuft lokal. Drucken über CUPS (lp, IPP Everywhere), Toner über IPP (ipptool), Scannen über SANE (scanimage, eSCL/airscan).
# Was Administratorrechte braucht (Drucker hinzufügen/entfernen, Drucker fortsetzen), läuft über den Helfer per pkexec.
# Design: „Printer-Entwurf-2“ (hell, Feder-Verlauf oben, ruhig, Druckansicht 06e mit Symbolen).
import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
import gi, os, re, sys, json, glob, math, time, shutil, threading, subprocess, datetime, tempfile
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GdkPixbuf
import cairo
try:
    gi.require_version('Poppler', '0.18')
    from gi.repository import Poppler
except (ValueError, ImportError):
    Poppler = None

APP_ID = 'io.github.lianehpixel.FederPrinter'
VERSION = '1.0.1'
HELPER = '/usr/libexec/feder-printer-helper'
HOME = os.path.expanduser('~')
CONF_DIR = os.path.join(HOME, '.config', 'feder-printer')
CONF_FILE = os.path.join(CONF_DIR, 'einstellungen.json')
TEST = os.environ.get('FEDER_PRINTER_TEST', '')  # nur für Bildschirmfotos: zeigt eine Ansicht mit Beispielwerten

# ---------------------------------------------------------------- Farben (wie Control und FaceID)
BG = (0xF7, 0xF9, 0xF8)
P, R, O, K = '#17777C', '#BE425F', '#B07D1A', '#1F2B2D'
COL = {'petrol': P, 'rasp': R, 'ocher': O, 'text': K, 'grey': '#8A9898', 'muted': '#5D6D6E'}
BLOBS = [((214, 78, 112), .72, 560, 540, 1.00, 0.00), ((206, 160, 72), .60, 440, 380, 0.68, -0.08),
         ((44, 170, 122), .72, 460, 400, 0.36, -0.06), ((20, 140, 146), .85, 560, 560, 0.00, 0.00)]
FADE = [(0, 1), (.25, .84), (.5, .5), (.75, .16), (1, 0)]

CSS = b'''
window.printer { background: none; color: #1F2B2D; font-family: Inter, "Adwaita Sans", sans-serif; }
.frame { border-radius: 22px; background-color: #F7F9F8; }
.frame stack, .frame scrolledwindow, .frame viewport { background: none; }
.appname { font-size: 15px; font-weight: 600; color: #1F2B2D; }
button.flat-icon { background: none; box-shadow: none; border: none; min-width: 34px; min-height: 34px; padding: 0; border-radius: 999px; }
button.flat-icon:hover { background-color: rgba(31,43,45,.07); }
.h1 { font-size: 30px; font-weight: 650; letter-spacing: -0.6px; color: #1F2B2D; }
.lead { font-size: 15px; color: #46575A; }
.fname { font-size: 17px; font-weight: 600; color: #1F2B2D; }
.rowname { font-size: 17px; font-weight: 500; color: #1F2B2D; }
.optname { font-size: 15.5px; font-weight: 500; color: #1F2B2D; }
.small { font-size: 14px; font-weight: 400; color: #5D6D6E; }
.small.strong { font-weight: 600; color: #1F2B2D; }
.small.alert, .alert { color: #BE425F; }
.note { font-size: 13px; color: #5D6D6E; }
.sec { font-size: 12.5px; font-weight: 600; letter-spacing: .6px; color: #5D6D6E; }
.pct { font-size: 54px; font-weight: 700; letter-spacing: -2px; color: #1F2B2D; }
.pctsign { font-size: 17px; font-weight: 700; color: #1F2B2D; }
.dim { opacity: .55; }
.badge { font-size: 12px; font-weight: 600; color: #17777C; background: rgba(23,119,124,.10); padding: 2px 9px; border-radius: 999px; }
button.tile { background: none; box-shadow: none; border: none; border-radius: 22px; padding: 12px 0 10px; }
button.tile:hover { background-color: rgba(31,43,45,.045); }
button.rowbtn { background: none; box-shadow: none; border: none; border-radius: 14px; padding: 0 10px; }
button.rowbtn:hover { background-color: rgba(31,43,45,.045); }
button.main, button.second { min-height: 52px; border-radius: 999px; font-size: 16px; font-weight: 600; box-shadow: none; border: none; padding: 0 20px; }
button.main { background: #17777C; color: #FFFFFF; }
button.main:hover { background: #136a6e; }
button.main:disabled { background: rgba(23,119,124,.45); color: #FFFFFF; }
button.second { background: rgba(31,43,45,.13); color: #1F2B2D; }
button.second:hover { background: rgba(31,43,45,.18); }
button.link { background: none; box-shadow: none; border: none; padding: 4px 6px; min-height: 0; color: #5D6D6E; font-size: 14px; }
button.link:hover { color: #1F2B2D; }
menubutton.value > button, button.value { background: none; box-shadow: none; border: none; padding: 4px 8px; min-height: 0;
  border-radius: 10px; font-size: 15px; font-weight: 500; color: #1F2B2D; }
menubutton.value > button:hover, button.value:hover { background-color: rgba(31,43,45,.06); }
menubutton.value > button:disabled { color: #8A9898; }
popover.choices > contents { background: #FFFFFF; border-radius: 18px; padding: 8px; box-shadow: 0 14px 40px rgba(31,43,45,.18); border: none; }
popover.choices > arrow { background: none; border: none; }
button.choice { background: none; box-shadow: none; border: none; border-radius: 12px; padding: 9px 12px; min-height: 0;
  font-size: 15px; font-weight: 500; color: #1F2B2D; }
button.choice:hover { background-color: rgba(31,43,45,.05); }
button.choice.on { background-color: rgba(23,119,124,.08); }
switch { min-width: 46px; min-height: 27px; padding: 0; border: none; border-radius: 999px; background: #CFD8D7; box-shadow: none; outline: none; }
switch:checked { background: #1F8F94; }
switch > slider { min-width: 21px; min-height: 21px; margin: 3px; border-radius: 999px; background: #FFFFFF; border: none; box-shadow: none; }
switch > image { color: transparent; }
.seg { background: rgba(31,43,45,.08); border-radius: 999px; padding: 3px; }
.seg button { background: none; box-shadow: none; border: none; border-radius: 999px; padding: 5px 14px; min-height: 0; font-size: 14px; font-weight: 500; color: #46575A; }
.seg button.on { background: #FFFFFF; color: #1F2B2D; font-weight: 600; box-shadow: 0 1px 3px rgba(31,43,45,.12); }
entry.line { background: none; border: none; box-shadow: none; outline: none; border-radius: 0; border-bottom: 2px solid #1B8C91;
  font-size: 16px; color: #1F2B2D; padding: 4px 0; min-height: 28px; caret-color: #1B8C91; }
progressbar.thin trough { min-height: 8px; border-radius: 4px; background: rgba(31,43,45,.10); border: none; }
progressbar.thin progress { min-height: 8px; border-radius: 4px; background: #17777C; border: none; }
alertdialog button.destructive-action { color: #BE425F; background: rgba(190,66,95,.12); }
'''

# ---------------------------------------------------------------- Linien-Symbole (viewBox 24)
GLYPHS = {
    'back': '<path d="M15 6l-6 6 6 6"/>', 'close': '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>', 'chev': '<path d="M9.5 6l6 6-6 6"/>', 'down': '<path d="M6 9.5l6 6 6-6"/>',
    'printer': '<path d="M7 9V4h10v5"/><rect x="3.5" y="9" width="17" height="8" rx="2"/><path d="M7 14h10v6H7z"/>',
    'scan': '<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16M4 12h16"/>',
    'list': '<path d="M9 7h11M9 12h11M9 17h11"/><circle cx="4.8" cy="7" r=".9"/><circle cx="4.8" cy="12" r=".9"/><circle cx="4.8" cy="17" r=".9"/>',
    'wifi': '<path d="M3.5 9.5a12 12 0 0 1 17 0M6.5 12.7a7.6 7.6 0 0 1 11 0M9.5 15.8a3.3 3.3 0 0 1 5 0"/><circle cx="12" cy="18.6" r=".8"/>',
    'usb': '<path d="M12 3v15M12 18a2 2 0 1 0 0 .01M8 8l4-4 4 4M7 11v2l5 3M17 10v3l-5 3"/>',
    'file': '<path d="M7 3.5h7l4 4V20a.5.5 0 0 1-.5.5h-10A.5.5 0 0 1 6 20V4a.5.5 0 0 1 .5-.5z"/><path d="M14 3.5V8h4"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>', 'paper': '<path d="M6 4h12v16H6z"/><path d="M9 9h6M9 13h6"/>',
    'alert': '<path d="M12 8v5"/><circle cx="12" cy="16.5" r=".9"/><circle cx="12" cy="12" r="8.5"/>',
    'folder': '<path d="M3.5 7.5A1.5 1.5 0 0 1 5 6h4l2 2h8a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z"/>',
    'cloud': '<path d="M7.5 18.5h9.5a4 4 0 0 0 .6-7.95A5.8 5.8 0 0 0 6.6 10.6 4 4 0 0 0 7.5 18.5z"/>',
    'leaf': '<path d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14z"/><path d="M5 19l7-7"/>',
    'copies': '<rect x="8" y="3.5" width="11" height="14" rx="1.8"/><path d="M5 7v11.5A2 2 0 0 0 7 20.5h8"/>',
    'pages': '<path d="M7 3.5h7l4 4V20a.5.5 0 0 1-.5.5h-10A.5.5 0 0 1 6 20V4a.5.5 0 0 1 .5-.5z"/><path d="M9 12h6M9 15.5h6"/>',
    'grid': '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
    'palette': '<path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.2 0 1.8-.9 1.4-1.9-.5-1.2.3-2.4 1.6-2.4h1.6a3.9 3.9 0 0 0 3.9-3.9c0-4.9-3.8-8.8-8.5-8.8z"/><circle cx="7.8" cy="11" r="1"/><circle cx="10.5" cy="7.5" r="1"/><circle cx="15" cy="8" r="1"/>',
    'spark': '<path d="M12 3.5l1.8 5.2 5.2 1.8-5.2 1.8L12 17.5l-1.8-5.2L5 10.5l5.2-1.8z"/><path d="M18.5 16v4M16.5 18h4"/>',
    'size': '<rect x="5" y="3.5" width="14" height="17" rx="1.5"/><path d="M9 8h6"/>',
    'layers': '<path d="M12 4l8.5 4.5L12 13 3.5 8.5z"/><path d="M3.5 12.5L12 17l8.5-4.5"/>',
    'orient': '<rect x="7" y="3.5" width="10" height="13" rx="1.5"/><path d="M5 19.5h11M13.5 17.5l2.5 2-2.5 2"/>',
    'scale': '<path d="M4 9V4h5M20 15v5h-5M4 4l6 6M20 20l-6-6"/>',
    'duplex': '<path d="M6 4h9l3 3v13H6z"/><path d="M9 4v16" stroke-dasharray="1.5 2"/>',
    'rotate': '<path d="M19 12a7 7 0 1 1-2.1-5"/><path d="M19 4.5V8h-3.5"/>',
    'trash': '<path d="M5 7h14M10 7V5h4v2M7 7l.8 12a1.5 1.5 0 0 0 1.5 1.4h5.4a1.5 1.5 0 0 0 1.5-1.4L17 7"/>',
    'star': '<path d="M12 4l2.4 5 5.4.7-4 3.7 1 5.4-4.8-2.6-4.8 2.6 1-5.4-4-3.7 5.4-.7z"/>',
}
GLYPH_W = {'check': 2, 'back': 2, 'close': 1.8, 'chev': 1.8, 'down': 2}

PRINTER_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 120 104" fill="none" stroke-linejoin="round" stroke-linecap="round">
<rect x="30" y="8" width="60" height="34" rx="4" fill="#fff" stroke="{line}" stroke-width="2.4"/>
<rect x="8" y="34" width="104" height="42" rx="10" fill="{body}"/>
<circle cx="94" cy="48" r="3.2" fill="{led}"/>
<rect x="28" y="62" width="64" height="38" rx="3" fill="#fff" stroke="{line}" stroke-width="2.4"/>
<path d="M40 76h40M40 86h28" stroke="{paper}" stroke-width="2.4"/></svg>'''

DROP = 'M12 3.5c3 3.6 5.5 6.6 5.5 9.8a5.5 5.5 0 0 1-11 0c0-3.2 2.5-6.2 5.5-9.8z'


def drop_svg(pct, bunt, px):
    """Toner-Tropfen: füllt sich mit dem Füllstand (unter 12 % leer). Farbe = diagonale Streifen Petrol, Ocker, Himbeere."""
    lvl = 0 if pct is None or pct < 12 else min(pct, 100)
    y = 18.8 - 15.3 * lvl / 100
    if bunt:
        defs = (f'<linearGradient id="g" gradientUnits="userSpaceOnUse" x1="7" y1="18.5" x2="17" y2="6">'
                f'<stop offset="0" stop-color="{P}"/><stop offset=".36" stop-color="{P}"/><stop offset=".36" stop-color="{O}"/>'
                f'<stop offset=".64" stop-color="{O}"/><stop offset=".64" stop-color="{R}"/><stop offset="1" stop-color="{R}"/></linearGradient>')
        paint = 'url(#g)'
    else:
        defs, paint = '', K
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 24 24" fill="none"><defs>{defs}'
            f'<clipPath id="c"><path d="{DROP}"/></clipPath></defs><rect x="0" y="{y:.2f}" width="24" height="24" fill="{paint}" clip-path="url(#c)"/>'
            f'<path d="{DROP}" stroke="{paint}" stroke-width="1.7" stroke-linejoin="round"/></svg>')


# ---------------------------------------------------------------- Hilfen
def run(cmd, timeout=60, inp=None, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=inp, env=env)
        return r.returncode, (r.stdout + ('\n' + r.stderr if r.stderr else '')).strip()
    except Exception as e:
        return 1, str(e)


def run_out(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, LC_ALL='C', LANG='C'))
        return r.returncode, r.stdout
    except Exception as e:
        return 1, ''


def helper(*args, timeout=180):
    return run(['pkexec', HELPER, *args], timeout=timeout)


def load_conf():
    try:
        return json.load(open(CONF_FILE))
    except (OSError, ValueError):
        return {}


def save_conf(c):
    os.makedirs(CONF_DIR, exist_ok=True)
    tmp = CONF_FILE + '.neu'
    json.dump(c, open(tmp, 'w'), indent=2, ensure_ascii=False)
    os.replace(tmp, CONF_FILE)


def cloud_dir():
    """Cloud-Ordner wie in Control (~/.config/feder-control/cloud.json), sonst ~/HiDrive."""
    try:
        d = json.load(open(os.path.join(HOME, '.config', 'feder-control', 'cloud.json'))).get('dir')
    except (OSError, ValueError):
        d = None
    d = os.path.expanduser(d or '~/HiDrive')
    return d if os.path.ismount(d) or (os.path.isdir(d) and os.listdir(d)) else None


def default_scan_dir():
    c = load_conf().get('scan_dir')
    if c and os.path.isdir(c):
        return c
    cd = cloud_dir()
    if cd:
        return os.path.join(cd, 'Scans')
    docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.join(HOME, 'Dokumente')
    return os.path.join(docs, 'Scans')


def nice_dir(d):
    cd = cloud_dir()
    if cd and d.startswith(cd):
        return 'Cloud' + d[len(cd):].replace('/', ' / ', 1).replace('/', ' / ')
    if d.startswith(HOME + '/'):
        return d[len(HOME) + 1:].replace('/', ' / ')
    return d


def safe_name(s):
    s = re.sub(r'[^A-Za-z0-9_-]+', '-', s).strip('-')
    return (s or 'Drucker')[:60]


# ---------------------------------------------------------------- Drucker (CUPS / IPP)
STATE_TEXT = [  # (Grund aus printer-state-reasons, Titel, Hinweis, Symbol)
    ('media-jam', 'Papierstau', 'Öffne den Drucker und entferne das Papier vorsichtig.', 'paper'),
    ('media-empty', 'Papier ist leer', 'Lege Papier in die Kassette ein.', 'paper'),
    ('media-needed', 'Papier ist leer', 'Lege Papier in die Kassette ein.', 'paper'),
    ('door-open', 'Klappe ist offen', 'Schließe die Klappe am Drucker.', 'alert'),
    ('cover-open', 'Klappe ist offen', 'Schließe die Klappe am Drucker.', 'alert'),
    ('toner-empty', 'Toner ist leer', 'Setze eine neue Tonerkartusche ein.', 'alert'),
    ('marker-supply-empty', 'Toner ist leer', 'Setze eine neue Tonerkartusche ein.', 'alert'),
    ('input-tray-missing', 'Kassette fehlt', 'Schiebe die Papierkassette ganz ein.', 'paper'),
]
COLOR_NAMES = {'black': 'Schwarz', 'cyan': 'Cyan', 'magenta': 'Magenta', 'yellow': 'Gelb'}
COLOR_HEX = {'#000000': 'black', '#00FFFF': 'cyan', '#FF00FF': 'magenta', '#FFFF00': 'yellow'}


def parse_ipptool(out):
    attrs = {}
    for line in out.splitlines():
        m = re.match(r'^\s+([a-z0-9-]+) \(([^)]+)\) = (.*)$', line)
        if m and m.group(1) not in attrs:
            attrs[m.group(1)] = m.group(3).strip()
    return attrs


def ipp_attrs(uri, timeout=8):
    if not uri or not shutil.which('ipptool'):
        return {}
    code, out = run_out(['ipptool', '-T', str(timeout), '-tv', uri, 'get-printer-attributes.test'], timeout=timeout + 4)
    return parse_ipptool(out) if 'printer-state' in out else {}


def split_list(v):
    if not v:
        return []
    return [x.strip() for x in re.split(r',(?![^{]*})', v) if x.strip()]


def markers(attrs):
    """Toner aus marker-names/levels/colors/types: [{'key','name','level','kind'}]."""
    names = split_list(attrs.get('marker-names'))
    levels = split_list(attrs.get('marker-levels'))
    colors = split_list(attrs.get('marker-colors'))
    types = split_list(attrs.get('marker-types'))
    res = []
    for i, n in enumerate(names):
        try:
            lv = int(levels[i])
        except (IndexError, ValueError):
            lv = -1
        t = types[i] if i < len(types) else ''
        c = (colors[i] if i < len(colors) else '').upper()
        low = n.lower()
        if t in ('opc', 'developer') or 'drum' in low or 'trommel' in low or 'opc' in low:
            res.append({'key': 'drum', 'name': 'Trommel', 'level': lv, 'kind': 'drum'})
            continue
        if t and t not in ('toner', 'ink', 'ink-cartridge', 'toner-cartridge', 'inkCartridge', 'tonerCartridge'):
            continue
        key = COLOR_HEX.get(c[:7])
        if not key:
            for k in COLOR_NAMES:
                if k in low or (k == 'black' and ('schwarz' in low or re.search(r'\bk\b', low))):
                    key = k
                    break
        if key:
            res.append({'key': key, 'name': COLOR_NAMES[key], 'level': lv, 'kind': 'toner'})
    return res


def read_lpoptions_default():
    for p in (os.path.join(HOME, '.cups', 'lpoptions'), os.path.join(HOME, '.lpoptions')):
        try:
            for line in open(p):
                m = re.match(r'^Default\s+([^\s/]+)', line)
                if m:
                    return m.group(1)
        except OSError:
            pass
    code, out = run_out(['lpstat', '-d'])
    m = re.search(r'destination: (\S+)', out)
    return m.group(1) if m else None


def cups_printers():
    """Eingerichtete Drucker: [{'name','uri','info','temp'}]."""
    res = {}
    code, out = run_out(['lpstat', '-v'])
    for line in out.splitlines():
        m = re.match(r'^device for (\S+): (\S+)', line)
        if m:
            res[m.group(1)] = {'name': m.group(1), 'uri': m.group(2), 'temp': False}
    code, out = run_out(['lpstat', '-l', '-e'])
    for line in out.splitlines():
        m = re.match(r'^(\S+)\s+(permanent|temporary)\s+(\S+)\s+(\S+)', line)
        if m and m.group(1) not in res:
            res[m.group(1)] = {'name': m.group(1), 'uri': m.group(4), 'temp': m.group(2) == 'temporary'}
    for name, p in res.items():
        code, out = run_out(['lpoptions', '-p', name])
        opts = dict(re.findall(r"(\S+?)=('(?:[^']*)'|\S+)", out))
        p['info'] = opts.get('printer-info', name).strip("'") or name
        p['model'] = opts.get('printer-make-and-model', '').strip("'")
        p['opts'] = opts
    return list(res.values())


def connection_of(uri):
    if not uri:
        return ''
    if uri.startswith('usb:') or 'ipp-usb' in uri or uri.startswith('ipp://localhost:60000'):
        return 'USB'
    return 'WLAN'


def printer_status(p):
    """Fragt den Drucker selbst (IPP) und fällt auf CUPS zurück. Ergänzt p um state, reasons, markers, caps."""
    uri = p.get('uri', '')
    attrs = {}
    if re.match(r'^ipps?://', uri):
        attrs = ipp_attrs(uri)
    if not attrs:
        attrs = ipp_attrs(f'ipp://localhost/printers/{p["name"]}', timeout=5)
        if attrs and uri.startswith(('ipp', 'dnssd', 'implicitclass')):
            # CUPS antwortet immer; ob der Drucker selbst da ist, sagt erst er selbst
            st = attrs.get('printer-state-reasons', '')
            if 'offline' in st or 'connecting-to-device' in st:
                attrs['_offline'] = '1'
    p['attrs'] = attrs
    reasons = split_list(attrs.get('printer-state-reasons', 'none'))
    p['reasons'] = [re.sub(r'-(error|warning|report)$', '', r) for r in reasons if r != 'none']
    state = attrs.get('printer-state', '')
    p['state'] = 'offline' if not attrs or attrs.get('_offline') or 'offline' in p['reasons'] else (
        'printing' if state.startswith('processing') or state == '4' else 'stopped' if state.startswith('stopped') or state == '5' else 'idle')
    p['markers'] = markers(attrs) or markers({k: v.strip("'") for k, v in p.get('opts', {}).items()})
    p['color'] = any(m['key'] in ('cyan', 'magenta', 'yellow') for m in p['markers']) or 'color' in attrs.get('print-color-mode-supported', '')
    p['duplex'] = 'two-sided' in attrs.get('sides-supported', 'two-sided')
    p['media'] = split_list(attrs.get('media-supported'))
    p['media_types'] = split_list(attrs.get('media-type-supported'))
    p['conn'] = connection_of(uri)
    p['problem'] = None
    for key, title, hint, glyph in STATE_TEXT:
        if key in p['reasons']:
            p['problem'] = (title, hint, glyph)
            break
    if not p['problem'] and p['state'] == 'stopped':
        p['problem'] = ('Drucker ist angehalten', 'Ein Fehler hat den Drucker angehalten.', 'alert')
    return p


def set_default(name):
    return run(['lpoptions', '-d', name])


# ---------- Drucker finden (WLAN per DNS-SD, USB per sysfs)
def unescape_avahi(s):
    return re.sub(r'\\(\d{3})', lambda m: chr(int(m.group(1))), s).replace('\\.', '.').replace('\\\\', '\\')


def discover_network(timeout=8):
    found = {}
    if not shutil.which('avahi-browse'):
        return []
    for svc in ('_ipp._tcp', '_ipps._tcp', '_uscan._tcp', '_uscans._tcp'):
        code, out = run_out(['avahi-browse', '-rpt', svc], timeout=timeout)
        for line in out.splitlines():
            f = line.split(';')
            if len(f) < 10 or f[0] != '=' or f[2] != 'IPv4':
                continue
            name = unescape_avahi(f[3])
            txt = dict(re.findall(r'"([^=]+)=([^"]*)"', ';'.join(f[9:])))
            d = found.setdefault(name, {'name': name, 'host': f[6], 'addr': f[7], 'scan': False, 'uri': None, 'everywhere': False})
            if svc.startswith('_uscan'):
                d['scan'] = True
                continue
            rp = txt.get('rp', 'ipp/print')
            scheme = 'ipps' if svc == '_ipps._tcp' else 'ipp'
            if not d['uri'] or scheme == 'ipp':
                d['uri'] = f'{scheme}://{f[6]}:{f[8]}/{rp}'
            d['model'] = txt.get('ty', d.get('model', ''))
            pdl = txt.get('pdl', '')
            d['everywhere'] = d['everywhere'] or 'URF' in txt or 'image/urf' in pdl or 'image/pwg-raster' in pdl or 'application/pdf' in pdl
            d['color'] = txt.get('Color', 'F') == 'T'
    return [d for d in found.values() if d['uri']]


def discover_usb():
    res = []
    for dev in glob.glob('/sys/bus/usb/devices/*:*'):
        try:
            if open(os.path.join(dev, 'bInterfaceClass')).read().strip() != '07':
                continue
            parent = os.path.dirname(os.path.realpath(dev))
            prod = open(os.path.join(parent, 'product')).read().strip() if os.path.exists(os.path.join(parent, 'product')) else 'USB-Drucker'
            maker = open(os.path.join(parent, 'manufacturer')).read().strip() if os.path.exists(os.path.join(parent, 'manufacturer')) else ''
            name = prod if maker and maker.lower() in prod.lower() else f'{maker} {prod}'.strip()
            if name not in [r['name'] for r in res]:
                res.append({'name': name, 'usb': True})
        except OSError:
            pass
    return res


# ---------- Aufträge
def jobs(printer=None):
    """Offene Aufträge: [{'id','printer','title','state'}] aus lpq (zeigt Dateinamen)."""
    res = []
    code, out = run_out(['lpstat', '-o'] + ([printer] if printer else []))
    ids = []
    for line in out.splitlines():
        m = re.match(r'^(\S+)-(\d+)\s', line)
        if m:
            ids.append((m.group(1), m.group(2)))
    titles = {}
    for pr in sorted({p for p, _ in ids}):
        code, out = run_out(['lpq', '-P', pr])
        for line in out.splitlines():
            m = re.match(r'^(active|\d+\w*)\s+\S+\s+(\d+)\s+(.+?)\s+\d+ bytes', line)
            if m:
                titles[(pr, m.group(2))] = (m.group(3).strip(), m.group(1) == 'active')
    for pr, jid in ids:
        t, active = titles.get((pr, jid), (f'Auftrag {jid}', False))
        res.append({'id': f'{pr}-{jid}', 'printer': pr, 'title': os.path.basename(t), 'active': active})
    return res


def cancel_job(jid):
    return run(['cancel', jid])


# ---------------------------------------------------------------- Scanner (SANE)
def scanners(timeout=25):
    if not shutil.which('scanimage'):
        return []
    code, out = run_out(['scanimage', '-L'], timeout=timeout)
    res = []
    for line in out.splitlines():
        m = re.match(r"^device `([^']+)' is a (.+)$", line)
        if m:
            dev, desc = m.group(1), m.group(2)
            if dev.startswith('v4l:'):
                continue
            desc = re.sub(r'\s+ip=\S+', '', desc).replace('eSCL ', '').replace('WSD ', '').strip()
            res.append({'dev': dev, 'name': desc})
    # airscan (eSCL) zuerst: geht ohne Treiber am besten
    res.sort(key=lambda s: (not s['dev'].startswith('airscan:'), s['name']))
    return res


def scan_page(dev, mode, dpi, out_png, progress=None, proc_holder=None):
    """Scannt eine Seite nach out_png. mode: Color | Gray | Lineart."""
    cmd = ['scanimage', '-d', dev, '--format=png', '--resolution', str(dpi), '--mode', mode, '-o', out_png, '-p']
    try:
        pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, bufsize=1)
    except OSError as e:
        return 1, str(e)
    if proc_holder is not None:
        proc_holder.append(pr)
    err, buf = [], ''
    while True:
        ch = pr.stderr.read(1)
        if not ch:
            break
        if ch in '\r\n':
            m = re.search(r'Progress: ([\d.]+)%', buf)
            if m and progress:
                progress(float(m.group(1)))
            elif buf.strip():
                err.append(buf.strip())
            buf = ''
        else:
            buf += ch
    pr.wait()
    if pr.returncode != 0 and mode == 'Lineart':
        return scan_page(dev, 'Gray', dpi, out_png, progress, proc_holder)
    return pr.returncode, '\n'.join(err[-3:])


def pages_to_pdf(pngs, dpi, out_pdf):
    """Seitenbilder als PDF (A4-Größe aus der Auflösung), ohne Zusatzprogramme."""
    surf = None
    for png in pngs:
        pb = GdkPixbuf.Pixbuf.new_from_file(png)
        w, h = pb.get_width() * 72 / dpi, pb.get_height() * 72 / dpi
        if surf is None:
            surf = cairo.PDFSurface(out_pdf, w, h)
        else:
            surf.set_size(w, h)
        cr = cairo.Context(surf)
        cr.scale(72 / dpi, 72 / dpi)
        Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
        cr.paint()
        surf.show_page()
    if surf:
        surf.finish()


def ocr_pdf(pdf):
    """Macht das PDF durchsuchbar (ocrmypdf, Deutsch). Gibt False zurück, wenn es nicht geht."""
    if not shutil.which('ocrmypdf'):
        return False
    tmp = pdf + '.ocr.pdf'
    langs = 'deu+eng' if os.path.exists('/usr/share/tesseract/tessdata/deu.traineddata') else 'eng'
    rot = ['--rotate-pages'] if os.path.exists('/usr/share/tesseract/tessdata/osd.traineddata') else []
    code, out = run(['ocrmypdf', '-q', '-l', langs, *rot, '--deskew', '--output-type', 'pdf', pdf, tmp], timeout=600)
    if code == 0 and os.path.exists(tmp):
        os.replace(tmp, pdf)
        return True
    if os.path.exists(tmp):
        os.remove(tmp)
    return False


# ---------------------------------------------------------------- Drucken
QUALITY = {'Entwurf': '3', 'Normal': '4', 'Hoch': '5'}
MEDIA = [('A4', 'iso_a4_210x297mm'), ('A5', 'iso_a5_148x210mm'), ('A3', 'iso_a3_297x420mm'), ('Brief (US)', 'na_letter_8.5x11in'),
         ('Umschlag DL', 'iso_dl_110x220mm'), ('Foto 10 × 15', 'na_index-4x6_4x6in')]
MEDIA_TYPES = [('Normal', 'stationery'), ('Dick', 'cardstock'), ('Fotopapier', 'photographic'), ('Etiketten', 'labels'), ('Umschlag', 'envelope')]
SCALING = {'Anpassen': ['-o', 'fit-to-page'], 'Original': ['-o', 'print-scaling=none'], 'Füllen': ['-o', 'print-scaling=fill']}
SIDES = {'Aus': 'one-sided', 'Lange Seite': 'two-sided-long-edge', 'Kurze Seite': 'two-sided-short-edge'}


def print_options(o):
    args = ['-n', str(o['copies'])]
    if o['pages']:
        args += ['-P', o['pages']]
    if o['nup'] != 1:
        args += ['-o', f'number-up={o["nup"]}']
    args += ['-o', 'print-color-mode=' + ('color' if o['color'] else 'monochrome')]
    args += ['-o', 'print-quality=' + ('3' if o['saver'] else QUALITY[o['quality']])]
    args += ['-o', 'media=' + dict(MEDIA)[o['media']]]
    args += ['-o', 'media-type=' + dict(MEDIA_TYPES)[o['media_type']]]
    args += ['-o', 'orientation-requested=' + ('4' if o['landscape'] else '3')]
    args += SCALING[o['scaling']]
    args += ['-o', 'sides=' + SIDES[o['sides']]]
    return args


def submit(printer, path, o, title):
    code, out = run(['lp', '-d', printer, '-t', title] + print_options(o) + ['--', path], timeout=120)
    m = re.search(r'request id is (\S+)', out)
    return (m.group(1) if code == 0 and m else None), out


def print_to_pdf(path, o, out_pdf):
    """„Als PDF drucken“: CUPS-Filter wandeln die Datei mit denselben Einstellungen in ein PDF."""
    cf = shutil.which('cupsfilter') or '/usr/sbin/cupsfilter'
    ppd = '/usr/share/ppd/cupsfilters/Generic-PDF_Printer-PDF.ppd'
    # vnd.cups-pdf = nach pdftopdf: Seitenauswahl, Seiten pro Blatt, Format und Ausrichtung sind dann schon eingerechnet
    args = [cf, '-p', ppd, '-m', 'application/vnd.cups-pdf'] if os.path.exists(ppd) else [cf, '-m', 'application/pdf']
    opts = print_options(o)
    i = 0
    while i < len(opts):
        k = opts[i]
        if k == '-o':
            args += ['-o', opts[i + 1]]
        elif k == '-P':
            args += ['-o', 'page-ranges=' + opts[i + 1]]
        i += 2  # Kopien ergeben bei einer PDF-Datei keinen Sinn
    try:
        with open(out_pdf, 'wb') as f:
            r = subprocess.run(args + [path], stdout=f, stderr=subprocess.PIPE, timeout=300)
        ok = r.returncode == 0 and os.path.getsize(out_pdf) > 0
        if not ok and path.lower().endswith('.pdf'):
            shutil.copyfile(path, out_pdf)  # Rückfall: PDF unverändert speichern
            ok = True
        return ok, r.stderr.decode(errors='replace')[-300:]
    except Exception as e:
        return False, str(e)


class Document:
    """Vorschau einer Datei: PDF (Poppler), Bild (GdkPixbuf) oder Text."""

    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.pdf = None
        self.pix = None
        self.text = None
        low = path.lower()
        try:
            if low.endswith('.pdf') and Poppler:
                self.pdf = Poppler.Document.new_from_file(GLib.filename_to_uri(path), None)
            elif re.search(r'\.(png|jpe?g|gif|bmp|tiff?|webp)$', low):
                self.pix = GdkPixbuf.Pixbuf.new_from_file(path)
            else:
                self.text = open(path, errors='replace').read(6000)
        except Exception:
            pass

    @property
    def n_pages(self):
        if self.pdf:
            return self.pdf.get_n_pages()
        if self.text is not None:
            return max(1, math.ceil(len(self.text.splitlines()) / 60))
        return 1

    def page_size(self, i):
        if self.pdf:
            return self.pdf.get_page(i).get_size()
        if self.pix:
            return self.pix.get_width(), self.pix.get_height()
        return 595, 842

    def draw(self, cr, i, w, h):
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(0, 0, w, h)
        cr.fill()
        if self.pdf:
            pg = self.pdf.get_page(i)
            pw, ph = pg.get_size()
            cr.save()
            cr.scale(w / pw, h / ph)
            pg.render(cr)
            cr.restore()
        elif self.pix:
            cr.save()
            cr.scale(w / self.pix.get_width(), h / self.pix.get_height())
            Gdk.cairo_set_source_pixbuf(cr, self.pix, 0, 0)
            cr.paint()
            cr.restore()
        else:
            lines = (self.text or '').splitlines()[i * 60:(i + 1) * 60]
            cr.set_source_rgb(.2, .24, .25)
            cr.select_font_face('monospace')
            fs = h / 70
            cr.set_font_size(fs)
            for n, l in enumerate(lines):
                cr.move_to(w * .08, h * .06 + (n + 1) * fs * 1.1)
                cr.show_text(l[:90])
