#!/usr/bin/python3
# Capture (Feder Capture): Bildschirmaufnahmen als Bild oder Video für Lias Laptop (Fedora, GNOME, Wayland).
# Läuft lokal ohne Internet. Bleibt nach dem ersten Start unsichtbar im Hintergrund, damit Tastenkürzel
# sofort reagieren und die letzte Aufnahme in der Zwischenablage bleibt.
# Aufnahme über die Desktop-Portale (Screenshot, ScreenCast), Texterkennung mit tesseract.
import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
import gi, os, re, sys, json, math, time, glob, random, shutil, datetime, threading, subprocess, urllib.parse
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('GdkPixbuf', '2.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, GObject, Pango, PangoCairo, GdkPixbuf
import cairo

APP_ID = 'io.github.lianehpixel.FederCapture'
VERSION = '1.0.4'
HOME = os.path.expanduser('~')
CONF_DIR = os.path.join(HOME, '.config', 'feder-capture')
CONF_FILE = os.path.join(CONF_DIR, 'einstellungen.json')
CACHE_DIR = os.path.join(HOME, '.cache', 'feder-capture')
AUTOSTART = os.path.join(HOME, '.config', 'autostart', APP_ID + '.desktop')
BIN = os.path.realpath(sys.argv[0]) if sys.argv and sys.argv[0] else 'feder-capture'
TEST = os.environ.get('FEDER_CAPTURE_TEST', '')  # nur für Bildschirmfotos

ACTIONS = [  # (Schlüssel, Titel, Befehl, Symbol, Farbe, Standard-Kürzel)
    ('bild', 'Bereich als Bild', '--bereich', 'area', 'petrol', '<Control><Alt>s'),
    ('video', 'Bereich als Video', '--video', 'video', 'rasp', '<Control><Alt>r'),
    ('fenster', 'Fenster als Bild', '--fenster', 'win', 'ocher', '<Control><Alt>f'),
    ('text', 'Text aus Bereich kopieren', '--text', 'ocr', 'green', ''),
]
DEFAULTS = {
    'kuerzel': {a[0]: a[5] for a in ACTIONS},
    'zwischenablage': True,
    'gleich_bearbeiten': False,
    'letzten_ordner': True,
    'letzter_ordner': '',
    'restore_token': '',
}

# ---------------------------------------------------------------- Farben (wie FaceID/Control hell)
BG = (0xF7, 0xF9, 0xF8)
COL = {'petrol': '#1B8C91', 'green': '#23916A', 'ocher': '#B07D1A', 'rasp': '#BE425F', 'grey': '#8A9898',
       'text': '#1F2B2D', 'muted': '#5D6D6E', 'white': '#FFFFFF'}
BLOBS = [
    ((214, 78, 112), .72, 560, 540, 1.00, 0.00),
    ((206, 160, 72), .60, 440, 380, 0.68, -0.08),
    ((44, 170, 122), .72, 460, 400, 0.36, -0.06),
    ((20, 140, 146), .85, 560, 560, 0.00, 0.00),
]
FADE = [(0, 1), (.25, .84), (.5, .5), (.75, .16), (1, 0)]
PEN_COLORS = ['#BE425F', '#1B8C91', '#B07D1A', '#1F2B2D', '#FFFFFF']

CSS = b'''
window.capture { background: none; color: #1F2B2D; font-family: Inter, "Adwaita Sans", sans-serif; }
.frame { border-radius: 22px; background-color: #F7F9F8; }
.frame stack, .frame scrolledwindow, .frame viewport { background: none; }
.appname { font-size: 15px; font-weight: 600; color: #1F2B2D; }
button.flat-icon { background: none; box-shadow: none; border: none; min-width: 34px; min-height: 34px; padding: 0; border-radius: 999px; }
button.flat-icon:hover { background-color: rgba(31,43,45,.07); }
.h1 { font-size: 30px; font-weight: 650; letter-spacing: -0.6px; color: #1F2B2D; }
.lead { font-size: 15px; color: #46575A; }
.label-caps { font-size: 13px; font-weight: 600; letter-spacing: .5px; color: #5D6D6E; }
.rowname { font-size: 16px; font-weight: 500; color: #1F2B2D; }
.small { font-size: 14px; color: #5D6D6E; }
.toolname { font-size: 12.5px; font-weight: 500; color: #5D6D6E; }
.toolname.sel { color: #1B8C91; font-weight: 600; }
button.tool { background: none; box-shadow: none; border: none; min-width: 48px; min-height: 48px; padding: 0; border-radius: 999px; }
button.tool:hover { background-color: rgba(31,43,45,.06); }
button.tool.sel { background-color: rgba(27,140,145,.16); }
button.toolwrap { background: none; box-shadow: none; border: none; padding: 0; border-radius: 16px; }
button.main, button.second { min-height: 46px; border-radius: 999px; font-size: 15.5px; font-weight: 600; box-shadow: none; border: none; padding: 0 22px; }
button.main { background: #17777C; color: #FFFFFF; }
button.main:hover { background: #136a6e; }
button.second { background: rgba(31,43,45,.08); color: #1F2B2D; }
button.second:hover { background: rgba(31,43,45,.13); }
button.link { background: none; box-shadow: none; border: none; color: #17777C; font-weight: 600; font-size: 15px; padding: 4px 10px; border-radius: 999px; }
button.link:hover { background: rgba(23,119,124,.08); }
button.tile { background: none; box-shadow: none; border: none; border-radius: 22px; padding: 14px 6px 12px; }
button.tile:hover { background-color: rgba(255,255,255,.55); }
.tilename { font-size: 16px; font-weight: 600; color: #1F2B2D; }
button.keys { background: none; box-shadow: none; border: none; padding: 4px 6px; border-radius: 12px; }
button.keys:hover { background: rgba(31,43,45,.06); }
.key { background: rgba(255,255,255,.88); border-radius: 9px; padding: 4px 11px; font-size: 14px; font-weight: 600; color: #1F2B2D;
  box-shadow: 0 1px 0 rgba(31,43,45,.14); }
.key.wait { background: rgba(27,140,145,.14); color: #17777C; box-shadow: none; }
.plus { font-size: 14px; color: #5D6D6E; }
.warn { font-size: 14px; color: #BE425F; font-weight: 500; }
button.mini { min-height: 34px; padding: 0 14px; border-radius: 999px; font-size: 14px; font-weight: 600; box-shadow: none; border: none;
  background: rgba(31,43,45,.08); color: #1F2B2D; }
button.mini.go { background: #17777C; color: #fff; }
switch { min-width: 46px; min-height: 26px; padding: 0; border: none; border-radius: 999px; background: #CFD8D7; box-shadow: none; outline: none; }
switch:checked { background: #1F8F94; }
switch > slider { min-width: 20px; min-height: 20px; margin: 3px; border-radius: 999px; background: #FFFFFF; border: none; box-shadow: none; }
switch > image { color: transparent; }
button.swatch { min-width: 26px; min-height: 26px; padding: 0; border-radius: 999px; border: none; box-shadow: none; }
scale.thick trough { min-height: 4px; border-radius: 2px; background: rgba(31,43,45,.15); }
scale.thick highlight { background: #1B8C91; border-radius: 2px; }
scale.thick slider { min-width: 16px; min-height: 16px; border-radius: 999px; background: #1B8C91; border: none; box-shadow: none; margin: -6px; }
entry.textin { font-size: 16px; min-height: 36px; border-radius: 12px; }
.thumb { border-radius: 12px; }
/* Leiste beim Aufnehmen */
window.overlay { background: none; font-family: Inter, "Adwaita Sans", sans-serif; }
.pill { background: rgba(255,255,255,.95); border-radius: 30px; padding: 6px; box-shadow: 0 14px 40px rgba(0,0,0,.28); }
.pill button.tool { min-width: 46px; min-height: 46px; }
.pill button.main { min-height: 44px; padding: 0 20px; }
.sep { background: rgba(31,43,45,.14); min-width: 1px; margin: 9px 6px; }
.hint { background: rgba(0,0,0,.62); color: #fff; border-radius: 16px; padding: 8px 16px; font-size: 14px; }
.sizebadge { background: rgba(0,0,0,.6); color: #fff; border-radius: 10px; padding: 3px 10px; font-size: 13px; font-weight: 600; }
.timerbadge { font-size: 11px; font-weight: 700; color: #1B8C91; }
'''

# ---------------------------------------------------------------- Symbole (Linien, 24er Raster)
GLYPHS = {
    'cam': '<rect x="3" y="7" width="18" height="13" rx="3"/><path d="M8 7l2-3h4l2 3"/><circle cx="12" cy="13.5" r="3.5"/>',
    'video': '<rect x="3" y="6" width="13" height="12" rx="3"/><path d="M16 10l5-3v10l-5-3"/>',
    'area': '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/>',
    'win': '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 9h18"/>',
    'screen': '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M9 20h6M12 16v4"/>',
    'timer': '<circle cx="12" cy="13" r="7"/><path d="M12 9v4l2 2M10 3h4"/>',
    'arrow': '<path d="M5 19L19 5M10 5h9v9"/>',
    'text': '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
    'mark': '<path d="M4 20h7M14 4l6 6-9 9H7v-4z"/>',
    'pix': '<rect x="4" y="4" width="5" height="5"/><rect x="9" y="9" width="5" height="5"/><rect x="14" y="4" width="5" height="5"/><rect x="4" y="14" width="5" height="5"/><rect x="14" y="14" width="5" height="5"/>',
    'rect': '<rect x="4" y="6" width="16" height="12" rx="2"/>',
    'crop': '<path d="M6 2v16h16M2 6h16v16"/>',
    'ocr': '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M8 10h8M8 14h5"/>',
    'copy': '<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
    'save': '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
    'undo': '<path d="M9 7L4 12l5 5M4 12h11a5 5 0 0 1 0 10h-2"/>',
    'close': '<path d="M6 6l12 12M18 6L6 18"/>',
    'back': '<path d="M15 5l-7 7 7 7"/>',
    'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4"/>',
    'stop': '<rect x="6" y="6" width="12" height="12" rx="2.5"/>',
}


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


_tex = {}
SCALE = 2


def svg_pixbuf(name, color, size, width=1.7):
    px = size * SCALE
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{GLYPHS[name]}</svg>')
    loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.write(svg.encode())
    loader.close()
    return loader.get_pixbuf()


def icon(name, color='text', size=20, width=1.7):
    color = COL.get(color, color)
    key = (name, color, size, SCALE, width)
    if key not in _tex:
        _tex[key] = Gdk.Texture.new_for_pixbuf(svg_pixbuf(name, color, size, width))
    img = Gtk.Image.new_from_paintable(_tex[key])
    img.set_pixel_size(size)
    return img


def label(text, css=None, xalign=.5, wrap=False, **kw):
    l = Gtk.Label(label=text, xalign=xalign, **kw)
    if wrap:
        l.set_wrap(True)
        l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    for c in (css or '').split():
        l.add_css_class(c)
    return l


def vbox(spacing=0, **kw):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing, **kw)


def hbox(spacing=0, **kw):
    return Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing, **kw)


def icon_button(name, css, tip=None, color='text', size=20, text=None):
    b = Gtk.Button(tooltip_text=tip)
    if text:
        box = hbox(10, halign=Gtk.Align.CENTER)
        box.append(icon(name, color, size))
        box.append(Gtk.Label(label=text))
        b.set_child(box)
    else:
        b.set_child(icon(name, color, size))
    for c in css.split():
        b.add_css_class(c)
    return b


def draw_background(area, cr, w, h, *_):
    cr.set_source_rgb(*[c / 255 for c in BG])
    cr.paint()
    for rgb, a, rx, ry, cx, cy in BLOBS:
        cr.save()
        cr.translate(cx * w, cy * h)
        cr.scale(rx, ry)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        for off, f in FADE:
            g.add_color_stop_rgba(off, rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, a * f)
        cr.set_source(g)
        cr.paint()
        cr.restore()


# ---------------------------------------------------------------- Einstellungen
def load_conf():
    c = json.loads(json.dumps(DEFAULTS))
    try:
        with open(CONF_FILE) as f:
            d = json.load(f)
        for k, v in d.items():
            if k == 'kuerzel' and isinstance(v, dict):
                c['kuerzel'].update({a: b for a, b in v.items() if a in c['kuerzel']})
            elif k in c:
                c[k] = v
    except Exception:
        pass
    return c


def save_conf(c):
    os.makedirs(CONF_DIR, exist_ok=True)
    tmp = CONF_FILE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(c, f, indent=1, ensure_ascii=False)
    os.replace(tmp, CONF_FILE)


def capture_path(ext='png'):
    os.makedirs(CACHE_DIR, exist_ok=True)
    base = 'Aufnahme ' + datetime.datetime.now().strftime('%d.%m.%Y %H-%M')
    p = os.path.join(CACHE_DIR, f'{base}.{ext}')
    n = 2
    while os.path.exists(p):
        p = os.path.join(CACHE_DIR, f'{base} ({n}).{ext}')
        n += 1
    return p


def clean_cache(days=14):
    now = time.time()
    for p in glob.glob(os.path.join(CACHE_DIR, '*')):
        try:
            if now - os.path.getmtime(p) > days * 86400:
                os.remove(p)
        except OSError:
            pass


def recent_captures(n=4):
    files = [p for p in glob.glob(os.path.join(CACHE_DIR, 'Aufnahme *.png'))]
    files.sort(key=os.path.getmtime, reverse=True)
    return files[:n]


LOG_FILE = os.path.join(CACHE_DIR, 'protokoll.log')


def log(*parts):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(LOG_FILE, 'a') as f:
            f.write(datetime.datetime.now().strftime('%d.%m. %H:%M:%S ') + ' '.join(str(p) for p in parts) + '\n')
    except OSError:
        pass


def setup_log():
    """Fehler und Ablauf in ~/.cache/feder-capture/protokoll.log (höchstens ca. 200 KB)."""
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 200000:
            os.replace(LOG_FILE, LOG_FILE + '.alt')
        sys.stderr = open(LOG_FILE, 'a', buffering=1)
    except OSError:
        pass

    def hook(t, v, tb):
        import traceback
        log('FEHLER:', ''.join(traceback.format_exception(t, v, tb)))
    sys.excepthook = hook


def run(cmd, timeout=60, inp=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=inp)
        return r.returncode, r.stdout, r.stderr
    except Exception as e:
        return 1, '', str(e)


def ocr(path):
    """Text im Bild erkennen (Deutsch + Englisch). Gibt Text oder '' zurück."""
    if not shutil.which('tesseract'):
        return None
    code, out, _ = run(['tesseract', path, '-', '-l', 'deu+eng', '--psm', '3'], timeout=90)
    if code != 0:
        code, out, _ = run(['tesseract', path, '-', '--psm', '3'], timeout=90)
    text = re.sub(r'\n{3,}', '\n\n', (out or '').replace('\f', '')).strip()
    return text


def set_autostart(on=True):
    if on:
        os.makedirs(os.path.dirname(AUTOSTART), exist_ok=True)
        with open(AUTOSTART, 'w') as f:
            f.write('[Desktop Entry]\nType=Application\nName=Capture\nComment=Tastenkürzel für Bildschirmaufnahmen\n'
                    f'Exec={BIN} --hintergrund\nIcon={APP_ID}\nX-GNOME-Autostart-enabled=true\nNoDisplay=true\n'
                    'X-Feder-Autostart=true\n')
    elif os.path.exists(AUTOSTART):
        os.remove(AUTOSTART)


# ---------------------------------------------------------------- Tastenkürzel (GNOME)
MK = 'org.gnome.settings-daemon.plugins.media-keys'
MK_CUSTOM = MK + '.custom-keybinding'
MK_PATH = '/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/'
SCAN_SCHEMAS = ['org.gnome.desktop.wm.keybindings', 'org.gnome.shell.keybindings', 'org.gnome.mutter.keybindings',
                'org.gnome.mutter.wayland.keybindings', MK]
GERMAN = {  # bekannte GNOME-Kürzel mit deutschem Namen
    'show-screenshot-ui': 'Bildschirmfoto', 'screenshot': 'Bildschirmfoto', 'screenshot-window': 'Fenster-Bildschirmfoto',
    'show-screen-recording-ui': 'Bildschirmaufnahme', 'screencast': 'Bildschirmaufnahme', 'terminal': 'Terminal öffnen',
    'switch-applications': 'Zwischen Apps wechseln', 'switch-windows': 'Zwischen Fenstern wechseln', 'close': 'Fenster schließen',
    'toggle-maximized': 'Fenster maximieren', 'minimize': 'Fenster minimieren', 'screensaver': 'Bildschirm sperren',
    'logout': 'Abmelden', 'home': 'Persönlichen Ordner öffnen', 'www': 'Browser öffnen', 'email': 'Mail öffnen',
    'search': 'Suche', 'calculator': 'Rechner', 'toggle-overview': 'Übersicht', 'toggle-application-view': 'App-Übersicht',
    'toggle-message-tray': 'Benachrichtigungen', 'focus-active-notification': 'Benachrichtigung',
    'switch-input-source': 'Tastaturbelegung wechseln', 'switch-input-source-backward': 'Tastaturbelegung wechseln',
    'panel-run-dialog': 'Befehl ausführen', 'show-desktop': 'Schreibtisch zeigen', 'begin-move': 'Fenster verschieben',
    'begin-resize': 'Fenstergröße ändern', 'switch-to-workspace-left': 'Arbeitsfläche wechseln',
    'switch-to-workspace-right': 'Arbeitsfläche wechseln', 'move-to-workspace-left': 'Fenster auf andere Arbeitsfläche',
    'move-to-workspace-right': 'Fenster auf andere Arbeitsfläche', 'restore-shortcuts': 'Kürzel wiederherstellen',
}


def schema_exists(sid):
    src = Gio.SettingsSchemaSource.get_default()
    return src is not None and src.lookup(sid, True) is not None


def norm_accel(a):
    if not a:
        return None
    ok, key, mods = Gtk.accelerator_parse(a)
    if not ok or not key:
        return None
    return (Gdk.keyval_to_lower(key), int(mods) & int(Gtk.accelerator_get_default_mod_mask()))


def our_path(key):
    return f'{MK_PATH}feder-capture-{key}/'


def find_conflict(accel, own_key):
    """Sucht das Kürzel in GNOME. Gibt (Beschreibung, Rückgängig-Funktion) oder None."""
    target = norm_accel(accel)
    if not target:
        return None
    for sid in SCAN_SCHEMAS:
        if not schema_exists(sid):
            continue
        s = Gio.Settings.new(sid)
        schema = s.props.settings_schema
        for k in schema.list_keys():
            sk = schema.get_key(k)
            vt = sk.get_value_type().dup_string()
            if vt not in ('as', 's'):
                continue
            v = s.get_value(k).unpack()
            vals = v if isinstance(v, list) else [v]
            for a in vals:
                if isinstance(a, str) and norm_accel(a) == target:
                    name = GERMAN.get(k) or (sk.get_summary() or k)

                    def free(s=s, k=k, vt=vt, a=a):
                        if vt == 'as':
                            s.set_strv(k, [x for x in s.get_strv(k) if norm_accel(x) != target])
                        else:
                            s.set_string(k, '')
                    return name, free
    if schema_exists(MK):
        mk = Gio.Settings.new(MK)
        for p in mk.get_strv('custom-keybindings'):
            if p.startswith(f'{MK_PATH}feder-capture-'):
                other = p[len(f'{MK_PATH}feder-capture-'):].strip('/')
                if other == own_key:
                    continue
                c = Gio.Settings.new_with_path(MK_CUSTOM, p)
                if norm_accel(c.get_string('binding')) == target:
                    title = next((t for k2, t, *_ in ACTIONS if k2 == other), 'Capture')
                    return f'Capture: {title}', None
                continue
            c = Gio.Settings.new_with_path(MK_CUSTOM, p)
            if norm_accel(c.get_string('binding')) == target:
                return (c.get_string('name') or 'Eigenes Kürzel'), (lambda c=c: c.set_string('binding', ''))
    return None


def apply_shortcut(key, accel):
    """Trägt das Kürzel als eigenes GNOME-Tastenkürzel ein (oder entfernt es bei leerem Kürzel)."""
    if not schema_exists(MK):
        return False
    mk = Gio.Settings.new(MK)
    paths = list(mk.get_strv('custom-keybindings'))
    path = our_path(key)
    title, cmd = next((t, c) for k, t, c, *_ in ACTIONS if k == key)
    c = Gio.Settings.new_with_path(MK_CUSTOM, path)
    if accel:
        c.set_string('name', f'Capture: {title}')
        c.set_string('command', f'{BIN} {cmd}')
        c.set_string('binding', accel)
        if path not in paths:
            paths.append(path)
    else:
        for k in ('name', 'command', 'binding'):
            c.reset(k)
        paths = [p for p in paths if p != path]
    mk.set_strv('custom-keybindings', paths)
    Gio.Settings.sync()
    return True


def apply_all_shortcuts(conf):
    for k, *_ in ACTIONS:
        apply_shortcut(k, conf['kuerzel'].get(k, ''))


def remove_all_shortcuts():
    for k, *_ in ACTIONS:
        apply_shortcut(k, '')


MOD_NAMES = [('<Control>', 'Strg'), ('<Primary>', 'Strg'), ('<Alt>', 'Alt'), ('<Shift>', 'Umschalt'), ('<Super>', 'Super')]
KEY_NAMES = {'Print': 'Druck', 'space': 'Leertaste', 'Return': 'Enter', 'Escape': 'Esc', 'Delete': 'Entf', 'Insert': 'Einfg',
             'Home': 'Pos1', 'End': 'Ende', 'Page_Up': 'Bild auf', 'Page_Down': 'Bild ab', 'BackSpace': 'Rücktaste',
             'Tab': 'Tab', 'Left': '←', 'Right': '→', 'Up': '↑', 'Down': '↓', 'minus': '-', 'plus': '+', 'period': '.',
             'comma': ',', 'numbersign': '#', 'adiaeresis': 'Ä', 'odiaeresis': 'Ö', 'udiaeresis': 'Ü', 'ssharp': 'ß'}


def accel_parts(accel):
    """'<Control><Alt>s' → ['Strg', 'Alt', 'S']"""
    if not accel:
        return []
    ok, key, mods = Gtk.accelerator_parse(accel)
    parts = []
    m = int(mods)
    if m & int(Gdk.ModifierType.CONTROL_MASK):
        parts.append('Strg')
    if m & int(Gdk.ModifierType.ALT_MASK):
        parts.append('Alt')
    if m & int(Gdk.ModifierType.SHIFT_MASK):
        parts.append('Umschalt')
    if m & int(Gdk.ModifierType.SUPER_MASK):
        parts.append('Super')
    name = Gdk.keyval_name(Gdk.keyval_to_lower(key)) or '?'
    name = KEY_NAMES.get(name, name)
    parts.append(name.upper() if len(name) == 1 else name)
    return parts


def accel_text(accel):
    return ' + '.join(accel_parts(accel)) if accel else 'nicht belegt'


# ---------------------------------------------------------------- Desktop-Portal
PORTAL = 'org.freedesktop.portal.Desktop'
PORTAL_PATH = '/org/freedesktop/portal/desktop'


class Portal:
    """Kleine Hilfe für Portal-Anfragen mit Antwort-Signal."""

    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.sender = self.bus.get_unique_name()[1:].replace('.', '_')

    def token(self):
        return 'feder%d' % random.randint(100000, 999999)

    def request(self, iface, method, args_fn, on_done, fd_list=None):
        """args_fn(token) → GLib.Variant der Argumente; on_done(code, results)."""
        tok = self.token()
        handle = f'/org/freedesktop/portal/desktop/request/{self.sender}/{tok}'
        sub = [0]

        def on_resp(conn, sender, path, iface_, signal, params):
            conn.signal_unsubscribe(sub[0])
            code, results = params.unpack()
            log('Portal-Antwort', method, code, {k: v for k, v in results.items() if k != 'restore_token'})
            on_done(code, results)
        sub[0] = self.bus.signal_subscribe(PORTAL, 'org.freedesktop.portal.Request', 'Response', handle, None,
                                           Gio.DBusSignalFlags.NONE, on_resp)

        def called(conn, res):
            try:
                conn.call_finish(res)
            except GLib.Error as e:
                conn.signal_unsubscribe(sub[0])
                log('Portal-Fehler', method, e.message)
                on_done(3, {'error': e.message})
        log('Portal-Anfrage', method)
        self.bus.call(PORTAL, PORTAL_PATH, iface, method, args_fn(tok), None, Gio.DBusCallFlags.NONE, -1, None, called)

    def screenshot(self, interactive, on_done):
        """on_done(pfad oder None, fehler)"""
        def done(code, res):
            if code == 0 and 'uri' in res:
                on_done(Gio.File.new_for_uri(res['uri']).get_path(), None)
            else:
                on_done(None, res.get('error') if code == 3 else ('abgebrochen' if code == 1 else 'fehlgeschlagen'))
        self.request('org.freedesktop.portal.Screenshot', 'Screenshot',
                     lambda t: GLib.Variant('(sa{sv})', ('', {'handle_token': GLib.Variant('s', t),
                                                               'interactive': GLib.Variant('b', interactive),
                                                               'modal': GLib.Variant('b', False)})), done)
