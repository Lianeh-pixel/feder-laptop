
# ---------------------------------------------------------------- Oberfläche

# Aussehen nach dem Entwurf „Control – ruhig, hell“ (16 Ansichten) und der Bauanleitung:
# immer hell, Grund #F7F9F8, Feder-Verlauf am oberen Rand, alles mittig in einer Spalte,
# keine Kästen, Linien oder Menüs, höchstens zwei Knöpfe pro Ansicht.
import cairo
import math

W, H = 1000, 720
COL = 500  # Breite der Spalte


def _fade(r, g, b, a):
    stops = ', '.join(f'rgba({r},{g},{b},{a * f:.3f}) {p}%' for f, p in ((1, 0), (.84, 25), (.5, 50), (.16, 75), (0, 100)))
    return stops


GRADIENT = ', '.join([
    f'radial-gradient(ellipse 560px 560px at 0% 0%, {_fade(20, 140, 146, .85)})',
    f'radial-gradient(ellipse 460px 400px at 36% -6%, {_fade(44, 170, 122, .72)})',
    f'radial-gradient(ellipse 440px 380px at 68% -8%, {_fade(206, 160, 72, .60)})',
    f'radial-gradient(ellipse 560px 540px at 100% 0%, {_fade(214, 78, 112, .72)})',
])

TEXT, TEXT2, MUTED = '#1F2B2D', '#46575A', '#5D6D6E'
PETROL, GREEN, OCHER, RASP = '#1B8C91', '#23916A', '#B07D1A', '#BE425F'

CSS = ('''
window.feder { background-color: #F7F9F8; color: #1F2B2D; border-radius: 22px;
  font-family: Inter, "Adwaita Sans", sans-serif; background-image: %s; }
window.feder scrolledwindow, window.feder viewport, window.feder stack { background: none; }
.appname { font-size: 15px; font-weight: 600; }
button.flatglyph { background: none; box-shadow: none; padding: 0; min-width: 32px; min-height: 32px; border-radius: 999px; }
button.flatglyph:hover { background-color: rgba(31,43,45,.07); }
.h1 { font-size: 30px; font-weight: 650; letter-spacing: -0.6px; }
.sub { font-size: 15px; color: #46575A; }
.fname { font-size: 17px; font-weight: 600; }
.fsub { font-size: 14px; color: #5D6D6E; font-weight: 400; }
.fsub.strong { color: #1F2B2D; font-weight: 600; }
.row-name { font-size: 17px; font-weight: 500; }
.row-detail { font-size: 14px; color: #5D6D6E; font-weight: 400; }
.row-right { font-size: 15px; color: #5D6D6E; font-weight: 400; }
.row-right.strong { color: #1F2B2D; font-weight: 650; }
.alert { color: #BE425F; }
.note { font-size: 13px; color: #5D6D6E; }
.pct { font-size: 60px; font-weight: 700; letter-spacing: -2px; }
.pctsign { font-size: 16px; font-weight: 700; }
button.main, button.second { border-radius: 999px; min-height: 52px; padding: 0 20px; font-size: 16px;
  font-weight: 600; box-shadow: none; border: none; }
button.main { background: #17777C; color: #FFFFFF; }
button.main:hover { background: #136A6F; }
button.main:disabled { background: rgba(23,119,124,.45); color: #FFFFFF; }
button.second { background: rgba(31,43,45,.13); color: #1F2B2D; }
button.second:hover { background: rgba(31,43,45,.18); }
button.pill { background: #17777C; color: #FFFFFF; border-radius: 999px; font-size: 14px; font-weight: 600;
  padding: 6px 18px; min-height: 0; box-shadow: none; }
button.pill:hover { background: #136A6F; }
button.link { background: none; box-shadow: none; padding: 4px 6px; min-height: 0; color: #5D6D6E; font-size: 14px; }
button.link:hover { color: #1F2B2D; background: none; }
button.tile, button.rowbtn { background: none; box-shadow: none; border-radius: 18px; padding: 8px 0; }
button.rowbtn { padding: 0; border-radius: 12px; }
button.tile:hover, button.rowbtn:hover { background-color: rgba(31,43,45,.05); }
checkbutton { padding: 0; }
checkbutton check { min-width: 18px; min-height: 18px; padding: 0; border-radius: 6px; border: 1.5px solid #C5D0CF;
  background: rgba(255,255,255,.7); box-shadow: none; -gtk-icon-source: none; color: transparent; }
checkbutton check:checked { background-color: #1F8F94; border-color: #1F8F94; color: #FFFFFF;
  -gtk-icon-source: -gtk-icontheme("object-select-symbolic"); }
switch { min-width: 46px; min-height: 27px; border-radius: 999px; background: #CFD8D7; border: none; padding: 0; box-shadow: none; }
switch:checked { background: #1F8F94; }
switch slider { min-width: 21px; min-height: 21px; margin: 3px; border-radius: 999px; background: #FFFFFF; box-shadow: none; border: none; }
switch image { color: transparent; }
entry.line, password.line { background: none; box-shadow: none; border: none; border-radius: 0;
  border-bottom: 1.5px solid #C5D0CF; padding: 6px 0; font-size: 17px; min-height: 36px; color: #1F2B2D; outline: none; }
entry.line:focus-within, password.line:focus-within { border-bottom: 2px solid #1B8C91; box-shadow: none; outline: none; }
password.line text, entry.line text { caret-color: #1B8C91; }
password.line text placeholder, entry.line text placeholder { color: #5D6D6E; }
textview.logview, textview.logview text { background-color: transparent; color: #46575A; font-family: monospace; font-size: 12px; }
.logbox { background-color: rgba(31,43,45,.05); border-radius: 14px; }
''' % GRADIENT).encode()

# feine Linien-Symbole (viewBox 0 0 24 24)
GLYPHS = {
    'speaker': '<path d="M11 5 6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/>',
    'wifi': '<path d="M3 9.5a13 13 0 0 1 18 0M6 13a8.5 8.5 0 0 1 12 0M9.2 16.4a4 4 0 0 1 5.6 0"/><path d="M12 19.5h.01" stroke-width="2.6"/>',
    'bt': '<path d="M7 7.5l10 9-5 4.5v-18l5 4.5-10 9"/>',
    'gauge': '<path d="M4.5 17a8.5 8.5 0 1 1 15 0"/><path d="M12 13.5l3.5-3.5"/>',
    'moon': '<path d="M19 14.5A7.5 7.5 0 1 1 9.5 5a6 6 0 0 0 9.5 9.5z"/>',
    'contrast': '<circle cx="12" cy="12" r="8"/><path d="M12 4v16M12 8h4.3M12 12h5.5M12 16h4.3"/>',
    'belloff': '<path d="M6.5 16v-5a5.5 5.5 0 0 1 9.4-3.9M17.5 11v5l1.5 2H8M10 20.5h4M4 4l16 16"/>',
    'plane': '<path d="M3 13.5l8-2.5V5.5a1 1 0 0 1 2 0V11l8 2.5v2l-8-1.5v4l2 1.5v1.5l-3-1-3 1V19l2-1.5v-4l-8 1.5z"/>',
    'rotate': '<path d="M19 12a7 7 0 1 1-2.1-5M19 4v4h-4"/>',
    'grip': '<path d="M9 7h.01M15 7h.01M9 12h.01M15 12h.01M9 17h.01M15 17h.01" stroke-width="2.6"/>',
    'a11y': '<circle cx="12" cy="5.2" r="1.6"/><path d="M5.5 8.6c4.3 1.2 8.7 1.2 13 0M12 9.6v4.6M12 14.2l-3 6M12 14.2l3 6"/>',
    'back': '<path d="M15 6l-6 6 6 6"/>',
    'close': '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    'minimize': '<path d="M6.5 12h11"/>',
    'shield': '<path d="M12 3.5l7 2.8v5.2c0 4.3-2.9 7.8-7 9-4.1-1.2-7-4.7-7-9V6.3z"/><path d="M9 12l2.2 2.2L15.2 10"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'cross': '<path d="M7 7l10 10M17 7L7 17"/>',
    'chev': '<path d="M9.5 6l6 6-6 6"/>',
    'out': '<path d="M8 16L16 8M9.5 8H16v6.5"/>',
    'download': '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>',
    'devices': '<rect x="3" y="5" width="12" height="9" rx="2"/><path d="M15 9h4a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2v-2"/>',
    'history': '<path d="M4 12a8 8 0 1 0 2.3-5.6"/><path d="M4 4.5v4h4"/><path d="M12 8v4.3l2.8 1.8"/>',
    'power': '<path d="M12 3.5v8"/><path d="M7.2 6.6a7.2 7.2 0 1 0 9.6 0"/>',
    'database': '<ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v12c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8V6M5 12c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8"/>',
    'key': '<circle cx="8" cy="15.5" r="3.6"/><path d="M10.6 12.9L18.5 5M15.6 7.9l2.2 2.2"/>',
    'camera': '<path d="M4 8.6A1.6 1.6 0 0 1 5.6 7h2.2L9.4 5h5.2l1.6 2h2.2A1.6 1.6 0 0 1 20 8.6v8.8a1.6 1.6 0 0 1-1.6 1.6H5.6A1.6 1.6 0 0 1 4 17.4z"/><circle cx="12" cy="12.8" r="3.4"/>',
    'image': '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17l5-4.5 3.5 3 3-2.5 4.5 4"/>',
    'cloud': '<path d="M7.5 18.5h9.5a4 4 0 0 0 .6-7.95A5.8 5.8 0 0 0 6.6 10.6 4 4 0 0 0 7.5 18.5z"/>',
    'monitor': '<rect x="3.5" y="5" width="17" height="11" rx="2"/><path d="M12 16v3.5M8.5 19.5h7"/>',
    'battery': '<rect x="3" y="7.5" width="16" height="9" rx="2"/><path d="M21 11v2"/>',
    'trash': '<path d="M5 7h14M10 7V5h4v2M7 7l.8 12a1.5 1.5 0 0 0 1.5 1.4h5.4a1.5 1.5 0 0 0 1.5-1.4L17 7M10.5 11v6M13.5 11v6"/>',
    'finger': '<path d="M7 18c.7-2 1-4 1-6a4 4 0 0 1 8 0c0 2.4-.4 4.7-1.2 6.8M11 19.5c.7-2.3 1-4.7 1-7.5"/><path d="M5.5 9a7 7 0 0 1 13 0"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    # Cloud-Anbieter als Linien, angelehnt an die Form der Logos
    'p-hidrive': '<rect x="8.3" y="8.3" width="7.4" height="7.4" rx="1.6"/><path d="M12.5 4h5.5a2 2 0 0 1 2 2v5.5M11.5 20H6a2 2 0 0 1-2-2v-5.5"/>',
    'p-gdrive': '<path d="M8.6 4h6.8l6.1 10.5-3.4 5.5H5.9l-3.4-5.5z"/><path d="M8.6 4l6.3 10.5h6.6M15.4 4L9 14.5M2.5 14.5h12.4L18.1 20"/>',
    'p-onedrive': '<path d="M5.8 15.2A3.6 3.6 0 0 1 6.6 8a5.4 5.4 0 0 1 9.6-1.6"/><path d="M9.6 19.5h9.2a3.4 3.4 0 0 0 .4-6.8 5 5 0 0 0-9.4-.6 3.7 3.7 0 0 0-.2 7.4z"/>',
    'p-dropbox': '<path d="M7.5 3.8L12 6.8 7.5 9.8 3 6.8zM16.5 3.8L21 6.8l-4.5 3-4.5-3zM7.5 9.8l4.5 3-4.5 3-4.5-3zM16.5 9.8l4.5 3-4.5 3-4.5-3zM8.2 17.6l3.8 2.6 3.8-2.6-3.8-2.5z"/>',
    'p-nextcloud': '<circle cx="12" cy="12" r="3.8"/><circle cx="4.6" cy="12" r="2.1"/><circle cx="19.4" cy="12" r="2.1"/>',
    'p-webdav': '<circle cx="12" cy="12" r="8.5"/><ellipse cx="12" cy="12" rx="3.7" ry="8.5"/><path d="M3.5 12h17M5 7.5h14M5 16.5h14"/>',
}
PROVIDER_TINT = {'hidrive': '#B07D1A', 'gdrive': '#23916A', 'onedrive': '#2E6FB0', 'dropbox': '#345CAA',
                 'nextcloud': '#1B8C91', 'webdav': '#6A7B7B'}
WIDTH = {'check': 2, 'cross': 2, 'back': 2, 'close': 1.8, 'minimize': 1.8, 'chev': 1.8, 'out': 1.8}
PROBLEM_GLYPH = {'hidrive': 'cloud', 'camera': 'camera', 'monitors': 'monitor', 'power': 'battery', 'finger': 'finger'}

_textures = {}
SCALE = 2


def icon(name, color, size, width=None):
    key = (name, color, size, SCALE, width)
    if key not in _textures:
        sw = width or WIDTH.get(name, 1.5)
        px = size * SCALE
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 24 24" fill="none" '
               f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{GLYPHS[name]}</svg>')
        loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
        loader.write(svg.encode())
        loader.close()
        _textures[key] = Gdk.Texture.new_for_pixbuf(loader.get_pixbuf())
    img = Gtk.Image.new_from_paintable(_textures[key])
    img.set_pixel_size(size)
    img.set_valign(Gtk.Align.CENTER)
    return img


_hint = {'card': None}


def hover_hint(widget, text, delay=150):
    """Eigener Hinweis beim Drüberfahren: nach 150 ms sanft eingeblendet, helle Karte unter dem Zeilentitel.
    Liegt in einer Ebene über dem Fenster, die keine Klicks annimmt."""
    st = {'t': 0}

    def hide():
        card = _hint['card']
        if card is not None:
            p = card.get_parent()
            if p is not None:
                p.remove(card)
            _hint['card'] = None

    def show():
        st['t'] = 0
        win = widget.get_root()
        layer = getattr(win, 'hint_layer', None)
        if layer is None or not widget.get_mapped():
            return False
        hide()
        card = Gtk.Label(label=text, can_target=False)
        card.add_css_class('hintcard')
        h = widget.get_height()
        ok, pt = widget.compute_point(layer, Graphene.Point().init(54, h - 6))
        if not ok:
            return False
        _m, nat, *_r = card.measure(Gtk.Orientation.VERTICAL, -1)
        y = pt.y
        if y + nat > layer.get_height() - 8:  # unten kein Platz: über die Zeile
            ok2, top = widget.compute_point(layer, Graphene.Point().init(54, 6))
            y = top.y - nat
        card.set_opacity(0)
        layer.put(card, pt.x, y)
        _hint['card'] = card
        t0 = {'v': None}

        def tick(w, clock):
            now = clock.get_frame_time()
            if t0['v'] is None:
                t0['v'] = now
            a = min(1.0, (now - t0['v']) / 140000)
            w.set_opacity(a)
            return a < 1.0
        card.add_tick_callback(tick)
        return False

    def enter(*_a):
        if st['t']:
            GLib.source_remove(st['t'])
        # von Zeile zu Zeile direkt wechseln, ohne erneutes Warten
        st['t'] = GLib.timeout_add(30 if _hint['card'] is not None else delay, show)

    def leave(*_a):
        if st['t']:
            GLib.source_remove(st['t'])
            st['t'] = 0
        GLib.timeout_add(60, lambda: (hide() if _hint['card'] is not None and not any_hover() else None, False)[1])

    def any_hover():
        return _hint.get('over') is not None

    m = Gtk.EventControllerMotion()
    m.connect('enter', lambda *_a: (_hint.__setitem__('over', widget), enter()))
    m.connect('leave', lambda *_a: (_hint.__setitem__('over', None) if _hint.get('over') is widget else None, leave()))
    widget.add_controller(m)
    widget.connect('unmap', lambda *_a: hide())


def label(text, css=None, xalign=0.0, wrap=False, center=False):
    l = Gtk.Label(label=text, xalign=0.5 if center else xalign)
    if wrap:
        l.set_wrap(True)
        l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        l.set_max_width_chars(1)
        l.set_hexpand(True)
        if center:
            l.set_justify(Gtk.Justification.CENTER)
    else:
        l.set_ellipsize(Pango.EllipsizeMode.END)
    for c in (css or '').split():
        l.add_css_class(c)
    return l


def button(text, css, cb=None, width=300):
    b = Gtk.Button(label=text)
    b.add_css_class(css)
    b.set_size_request(width, 52)
    if cb:
        b.connect('clicked', lambda *_: cb())
    return b


def find_terminal():
    return next((t for t in ('ptyxis', 'kgx', 'gnome-terminal') if shutil.which(t)), None)


def terminal_cmd(term, inner):
    if term == 'ptyxis':
        return ['ptyxis', '--new-window', '--', 'bash', '-c', inner]
    if term == 'kgx':
        return ['kgx', '--', 'bash', '-c', inner]
    return ['gnome-terminal', '--wait', '--', 'bash', '-c', inner]


def clear(box):
    while (c := box.get_first_child()):
        box.remove(c)


class Ladekreis(Gtk.DrawingArea):
    """Ladeanzeige wie beim Startbildschirm (ohne Schloss): 24 Punkte, umlaufender Schweif in Feder-Farben,
    eine Runde pro 1,2 Sekunden. Auf hellem Grund: ruhende Punkte dunkelgrau statt weiß."""
    N, RUNDE = 24, 1.2
    FARBEN = [(0x1B, 0x8C, 0x91), (0x23, 0x91, 0x6A), (0xB5, 0x81, 0x18), (0xBE, 0x42, 0x5F)]

    def __init__(self, size=120):
        super().__init__(content_width=size, content_height=size, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.size = size
        self.set_draw_func(self.draw)
        self.update_property([Gtk.AccessibleProperty.LABEL], ['Lädt'])
        self.add_tick_callback(lambda w, clock: (w.queue_draw(), True)[1])

    @classmethod
    def mix(cls, t):
        t = max(0.0, min(1.0, t))
        seg = t * 3
        i = min(int(seg), 2)
        f = seg - i
        a, b = cls.FARBEN[i], cls.FARBEN[i + 1]
        return tuple((a[j] + (b[j] - a[j]) * f) / 255 for j in range(3))

    def draw(self, area, cr, w, h):
        k = self.size / 320  # Startbildschirm: Kranz mit Radius 150 bei 1920 Pixel Breite
        R = 150 * k
        cx, cy = w / 2, h / 2
        kopf = int(time.monotonic() / self.RUNDE * self.N) % self.N
        for i in range(self.N):
            wk = -math.pi / 2 + 2 * math.pi * i / self.N
            x, y = cx + R * math.cos(wk), cy + R * math.sin(wk)
            ab = (kopf - i) % self.N
            if ab < 8:
                rgb, d = self.mix(ab / 7), (20 - ab * 1.4) * k
                cr.set_source_rgba(*rgb, 0.22)  # leichter Schein
                cr.arc(x, y, d * 0.85, 0, 2 * math.pi)
                cr.fill()
                cr.set_source_rgb(*rgb)
            else:
                d = 11 * k
                cr.set_source_rgba(0x1F / 255, 0x2B / 255, 0x2D / 255, 0.16)
            cr.arc(x, y, d / 2, 0, 2 * math.pi)
            cr.fill()


class Ring(Gtk.Overlay):
    """Weißer Kreis mit feinem Farbring (Petrol, Grün, Ocker) oder Himbeer-Ring bei Problemen.
    Im Fortschritts-Modus läuft der Ring von oben im Uhrzeigersinn."""

    def __init__(self, size):
        super().__init__(halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
        self.size, self.mode, self.frac = size, 'ok', 1.0
        self.area = Gtk.DrawingArea(content_width=size, content_height=size)
        self.area.set_draw_func(self.draw)
        self.set_child(self.area)
        self.center = Gtk.Stack(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, vhomogeneous=False, hhomogeneous=False,
                                transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=160)
        self.add_overlay(self.center)

    def set(self, mode, child_name=None, frac=1.0):
        self.mode, self.frac = mode, frac
        if child_name:
            self.center.set_visible_child_name(child_name)
        self.area.queue_draw()

    def add(self, name, widget):
        self.center.add_named(widget, name)

    def draw(self, area, cr, w, h):
        lw = 3 if self.size < 220 else 3.5
        r = min(w, h) / 2 - lw / 2 - 1
        cx, cy = w / 2, h / 2
        cr.arc(cx, cy, r, 0, 2 * 3.14159265)
        cr.set_source_rgb(1, 1, 1)
        cr.fill()
        cr.set_line_width(lw)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        if self.mode in ('bad', 'warn'):
            cr.set_source_rgb(*((0xBE / 255, 0x42 / 255, 0x5F / 255) if self.mode == 'bad' else (0xB5 / 255, 0x81 / 255, 0x18 / 255)))
            cr.arc(cx, cy, r, 0, 2 * 3.14159265)
            cr.stroke()
            return
        g = cairo.LinearGradient(cx - r, cy + r, cx + r, cy - r)
        g.add_color_stop_rgb(0, 20 / 255, 140 / 255, 146 / 255)
        g.add_color_stop_rgb(.55, 44 / 255, 150 / 255, 110 / 255)
        g.add_color_stop_rgb(1, 176 / 255, 140 / 255, 50 / 255)
        if self.mode == 'progress':
            cr.set_source_rgb(0xE3 / 255, 0xE9 / 255, 0xE8 / 255)
            cr.arc(cx, cy, r, 0, 2 * 3.14159265)
            cr.stroke()
            if self.frac > 0:
                cr.set_source(g)
                a0 = -3.14159265 / 2
                cr.arc(cx, cy, r, a0, a0 + 2 * 3.14159265 * min(1, self.frac))
                cr.stroke()
            return
        cr.set_source(g)
        cr.arc(cx, cy, r, 0, 2 * 3.14159265)
        cr.stroke()


class Page(Gtk.Overlay):
    """Eine Ansicht: Kopf (Zurück + „Assistant“) liegt über dem Inhalt, Knöpfe unten mittig."""

    def __init__(self, win, back=None):
        super().__init__()
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_child(self.body)
        head = Gtk.Box(spacing=6, halign=Gtk.Align.START, valign=Gtk.Align.START,
                       margin_start=40 - (34 if back else 0), margin_top=22)
        self.back = None
        if back:
            self.back = Gtk.Button(tooltip_text='Zurück')
            self.back.set_child(icon('back', TEXT, 18))
            self.back.add_css_class('flatglyph')
            self.back.connect('clicked', lambda *_: back() if callable(back) else win.go(back))
            head.append(self.back)
        name = label('Assistant', 'appname')
        head.append(name)
        if not back:
            name.set_margin_top(7)
        self.add_overlay(head)

    def heading(self, title, sub, top=93):
        self.h1 = label(title, 'h1', center=True)
        self.h1.set_margin_top(top)
        self.sub = label(sub, 'sub', center=True)
        self.sub.set_margin_top(6)
        self.body.append(self.h1)
        self.body.append(self.sub)

    def column(self, margin_top=40, spacing=24, scroll=True):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing, valign=Gtk.Align.START)
        clamp = Adw.Clamp(maximum_size=COL, tightening_threshold=COL, child=box)
        if scroll:
            sw = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER, margin_top=margin_top)
            sw.set_child(clamp)
            self.body.append(sw)
        else:
            clamp.set_margin_top(margin_top)
            self.body.append(clamp)
        return box

    def buttons(self, *btns):
        if not any(isinstance(b, Gtk.Widget) for b in btns):
            if not any(c.get_vexpand() for c in self.children()):
                self.body.append(Gtk.Box(vexpand=True))
            return
        box = Gtk.Box(spacing=14, halign=Gtk.Align.CENTER, margin_bottom=52, margin_top=16)
        for b in btns:
            if b is not None:
                box.append(b)
        self.btnbox = box
        if not any(c.get_vexpand() for c in self.children()):
            self.body.append(Gtk.Box(vexpand=True))
        self.body.append(box)
        return box

    def children(self):
        c = self.body.get_first_child()
        while c:
            yield c
            c = c.get_next_sibling()


def text_rows(name, detail, detail_css='row-detail', wrap=False):
    t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, hexpand=True, valign=Gtk.Align.CENTER)
    t.append(label(name, 'row-name'))
    if detail:
        t.append(label(detail, detail_css, wrap=wrap))
    return t


def row(lead, name, detail, right=None, detail_css='row-detail', wrap=False):
    r = Gtk.Box(spacing=0)
    if lead is not None:
        lb = Gtk.Box(width_request=34, valign=Gtk.Align.CENTER)
        lb.append(lead)
        r.append(lb)
    r.append(text_rows(name, detail, detail_css, wrap))
    if right is not None:
        right.set_valign(Gtk.Align.CENTER)
        r.append(right)
    return r


def dot(color, size):
    a = Gtk.DrawingArea(content_width=size, content_height=size, valign=Gtk.Align.CENTER, halign=Gtk.Align.START)
    rgb = Gdk.RGBA()
    rgb.parse(color)

    def draw(_a, cr, w, h):
        cr.arc(w / 2, h / 2, size / 2, 0, 6.2832)
        cr.set_source_rgba(rgb.red, rgb.green, rgb.blue, rgb.alpha)
        cr.fill()
    a.set_draw_func(draw)
    b = Gtk.Box(width_request=20)
    a.set_margin_start(5)
    b.append(a)
    return b

