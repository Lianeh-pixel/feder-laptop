

# ================================================================ Oberfläche
_tex = {}
SCALE = 2


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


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


def svg_texture(svg, key=None):
    key = key or svg
    if key not in _tex:
        loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
        loader.write(svg.encode())
        loader.close()
        _tex[key] = Gdk.Texture.new_for_pixbuf(loader.get_pixbuf())
    return _tex[key]


def icon(name, color, size, width=None):
    color = COL.get(color, color)
    sw = width or GLYPH_W.get(name, 1.7)
    px = size * SCALE
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{GLYPHS[name]}</svg>')
    img = Gtk.Image.new_from_paintable(svg_texture(svg))
    img.set_pixel_size(size)
    return img


def drop_icon(pct, bunt, size=26):
    img = Gtk.Image.new_from_paintable(svg_texture(drop_svg(pct, bunt, size * SCALE)))
    img.set_pixel_size(size)
    return img


def printer_picture(on=True, size=120):
    c = dict(line=K, body=K, led='#2BC08A', paper='#1B8C91') if on else dict(line='#A9B6B5', body='#C5D0CF', led='#A9B6B5', paper='#C5D0CF')
    svg = PRINTER_SVG.format(w=size * SCALE, h=int(size * 104 / 120) * SCALE, **c)
    img = Gtk.Image.new_from_paintable(svg_texture(svg))
    img.set_size_request(size, int(size * 104 / 120))
    img.set_pixel_size(size)
    return img


def label(text, css=None, xalign=.5, wrap=False, **kw):
    l = Gtk.Label(label=text, xalign=xalign, **kw)
    if wrap:
        l.set_wrap(True)
        l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        l.set_justify(Gtk.Justification.CENTER if xalign == .5 else Gtk.Justification.LEFT)
    for c in (css or '').split():
        l.add_css_class(c)
    return l


def button(text, css, width=300, glyph=None):
    b = Gtk.Button(halign=Gtk.Align.CENTER)
    box = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
    if glyph:
        box.append(icon(glyph, '#FFFFFF' if css == 'main' else K, 20, 2))
    box.append(Gtk.Label(label=text))
    b.set_child(box)
    b.add_css_class(css)
    b.set_size_request(width, 52)
    return b


def vbox(spacing=0, **kw):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing, **kw)


def hbox(spacing=0, **kw):
    return Gtk.Box(spacing=spacing, **kw)


class Ring(Gtk.Overlay):
    """Weißer Kreis mit Ring außen. pct=None und spin=True: drehender Bogen (läuft gerade)."""

    def __init__(self, size=236, pct=100, colors=(P, '#B07D1A'), child=None, spin=False, track=(31, 43, 45, .10)):
        super().__init__(halign=Gtk.Align.CENTER)
        self.size, self.pct, self.colors, self.spin, self.track, self.phase = size, pct, colors, spin, track, 0
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(size, size)
        self.area.set_draw_func(self.draw)
        self.set_child(self.area)
        if child:
            child.set_halign(Gtk.Align.CENTER)
            child.set_valign(Gtk.Align.CENTER)
            self.add_overlay(child)
        if spin:
            self.add_tick_callback(self.tick)

    def tick(self, widget, clock):
        self.phase = (clock.get_frame_time() / 1e6) % 1.6 / 1.6
        self.area.queue_draw()
        return True

    def draw(self, area, cr, w, h, *_):
        cx, cy, r = w / 2, h / 2, min(w, h) / 2 - 3
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.set_source_rgb(1, 1, 1)
        cr.fill_preserve()
        cr.set_source_rgba(self.track[0] / 255, self.track[1] / 255, self.track[2] / 255, self.track[3])
        cr.set_line_width(4)
        cr.stroke()
        if self.spin:
            a0 = -math.pi / 2 + self.phase * 2 * math.pi
            a1 = a0 + math.pi * .55
        elif self.pct and self.pct > 0:
            a0 = -math.pi / 2
            a1 = a0 + 2 * math.pi * min(self.pct, 100) / 100
        else:
            return
        g = cairo.LinearGradient(cx - r, cy + r, cx + r, cy - r)
        g.add_color_stop_rgb(0, *hexrgb(self.colors[0]))
        g.add_color_stop_rgb(1, *hexrgb(self.colors[1]))
        cr.set_source(g)
        cr.set_line_width(4)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.arc(cx, cy, r, a0, a1)
        cr.stroke()


class Bar(Gtk.DrawingArea):
    """Tonerbalken: Spur in der eigenen Farbe getönt."""

    def __init__(self, pct, color, width=340):
        super().__init__()
        self.pct, self.color = pct, color
        self.set_size_request(width, 8)
        self.set_draw_func(self.draw)

    def draw(self, area, cr, w, h, *_):
        r, g, b = hexrgb(self.color)

        def pill(x, ww):
            rad = h / 2
            cr.new_sub_path()
            cr.arc(x + rad, rad, rad, math.pi / 2, 3 * math.pi / 2)
            cr.arc(x + ww - rad, rad, rad, -math.pi / 2, math.pi / 2)
            cr.close_path()
        pill(0, w)
        cr.set_source_rgba(r, g, b, .14)
        cr.fill()
        if self.pct and self.pct > 0:
            pill(0, max(h, w * min(self.pct, 100) / 100))
            cr.set_source_rgb(r, g, b)
            cr.fill()


class Preview(Gtk.DrawingArea):
    """Gefächerte Seitenvorschau. Klick links = zurück, rechts = weiter."""

    def __init__(self, doc, on_page=None, w=250, h=310, fan=True):
        super().__init__()
        self.doc, self.page, self.on_page, self.fan = doc, 0, on_page, fan
        self.set_size_request(w, h)
        self.set_draw_func(self.draw)
        click = Gtk.GestureClick()
        click.connect('pressed', self.clicked)
        self.add_controller(click)

    def clicked(self, g, n, x, y):
        if not self.doc:
            return
        n = self.doc.n_pages
        self.page = max(0, self.page - 1) if x < self.get_width() / 2 else min(n - 1, self.page + 1)
        self.queue_draw()
        if self.on_page:
            self.on_page(self.page)

    def draw(self, area, cr, W, H, *_):
        pw, ph = self.doc.page_size(self.page) if self.doc else (595, 842)
        bw, bh = W - 60, H - 40
        s = min(bw / pw, bh / ph)
        w, h = pw * s, ph * s
        x, y = 12, (H - h) / 2 - 8

        def sheet(dx, dy, rot):
            cr.save()
            cr.translate(x + w / 2 + dx, y + h / 2 + dy)
            cr.rotate(rot)
            for i in range(6, 0, -1):
                cr.set_source_rgba(.12, .17, .18, .018)
                cr.rectangle(-w / 2 - i + 1, -h / 2 - i + 5, w + 2 * i - 2, h + 2 * i - 2)
                cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(-w / 2, -h / 2, w, h)
            cr.fill()
            cr.restore()
        if self.fan and self.doc and self.doc.n_pages > 1:
            sheet(24, 10, math.radians(6))
            sheet(12, 5, math.radians(2.5))
        sheet(0, 0, 0)
        cr.save()
        cr.translate(x, y)
        cr.rectangle(0, 0, w, h)
        cr.clip()
        if self.doc:
            try:
                self.doc.draw(cr, self.page, w, h)
            except Exception:
                pass
        else:
            cr.set_source_rgb(.85, .88, .87)
            for i, ww in enumerate((55, 0, 100, 94, 98, 70, 0, 100, 88, 96, 60)):
                if ww:
                    cr.rectangle(w * .1, h * .08 + i * h * .06, w * .8 * ww / 100, h * .018)
                    cr.fill()
        cr.restore()


class Dots(Gtk.DrawingArea):
    def __init__(self, n, cur=0):
        super().__init__(halign=Gtk.Align.CENTER)
        self.n, self.cur = min(n, 9), cur
        self.set_size_request(max(30, self.n * 14 + 12), 8)
        self.set_draw_func(self.draw)

    def draw(self, area, cr, w, h, *_):
        if self.n <= 1:
            return
        x = (w - (self.n - 1) * 14 - 11) / 2
        for i in range(self.n):
            on = i == min(self.cur, self.n - 1)
            ww = 18 if on else 7
            cr.set_source_rgb(*hexrgb(P if on else '#C5D0CF'))
            cr.new_sub_path()
            cr.arc(x + 3.5, 3.5, 3.5, math.pi / 2, 3 * math.pi / 2)
            cr.arc(x + ww - 3.5, 3.5, 3.5, -math.pi / 2, math.pi / 2)
            cr.fill()
            x += ww + 7


def choice(options, current, on_change, sensitive=True):
    """Wert als Text mit kleinem Pfeil; Klick öffnet eine weiße Auswahl.
    options: Liste von Texten oder (Text, Untertitel, Symbol, Farbe, Wert)."""
    mb = Gtk.MenuButton(halign=Gtk.Align.END, valign=Gtk.Align.CENTER, sensitive=sensitive)
    mb.add_css_class('value')
    box = hbox(6)
    lab = Gtk.Label(label=str(current))
    box.append(lab)
    box.append(icon('down', 'muted', 14))
    mb.set_child(box)
    pop = Gtk.Popover(has_arrow=False)
    pop.add_css_class('choices')
    col = vbox(2)
    for opt in options:
        text, sub, glyph, gcol, value = (opt + (None,) * 5)[:5] if isinstance(opt, tuple) else (opt, None, None, None, None)
        value = text if value is None else value
        b = Gtk.Button()
        b.add_css_class('choice')
        row = hbox(12)
        if glyph:
            row.append(icon(glyph, gcol or P, 20))
        tx = vbox(1, hexpand=True)
        tx.append(label(text, 'optname', xalign=0))
        if sub:
            tx.append(label(sub, 'note', xalign=0))
        row.append(tx)
        if str(text) == str(current):
            b.add_css_class('on')
            row.append(icon('check', P, 18, 2.2))
        b.set_child(row)
        b.set_size_request(230 if sub or glyph else 150, -1)

        def picked(_b, v=value, t=text):
            pop.popdown()
            on_change(v)
        b.connect('clicked', picked)
        col.append(b)
    pop.set_child(col)
    mb.set_popover(pop)
    mb.text_label = lab
    return mb


def seg(options, current, on_change):
    box = hbox(0, halign=Gtk.Align.END, valign=Gtk.Align.CENTER)
    box.add_css_class('seg')
    btns = []
    for o in options:
        b = Gtk.Button(label=o)
        if o == current:
            b.add_css_class('on')

        def picked(_b, o=o):
            for x in btns:
                x.remove_css_class('on')
            _b.add_css_class('on')
            on_change(o)
        b.connect('clicked', picked)
        btns.append(b)
        box.append(b)
    return box


def switch(active, on_change, sensitive=True):
    sw = Gtk.Switch(active=active, valign=Gtk.Align.CENTER, halign=Gtk.Align.END, sensitive=sensitive)
    sw.connect('notify::active', lambda s, *_: on_change(s.get_active()))
    return sw


def opt_row(glyph, color, name, right, height=44, sub=None):
    row = hbox(16)
    row.set_size_request(-1, height)
    if glyph:
        ic = icon(glyph, color, 22)
        ic.set_valign(Gtk.Align.CENTER)
        row.append(ic)
    tx = vbox(1, hexpand=True, valign=Gtk.Align.CENTER)
    tx.append(label(name, 'optname', xalign=0))
    if sub:
        tx.append(label(sub, 'note', xalign=0))
    row.append(tx)
    right.set_valign(Gtk.Align.CENTER)
    row.append(right)
    return row


def sec_label(text):
    return label(text.upper(), 'sec', xalign=0, margin_bottom=4)


# ---------------------------------------------------------------- Beispielwerte für Bildschirmfotos
def sample_printers():
    lp = {'name': 'Laserdrucker', 'info': 'Laserdrucker', 'uri': 'ipp://drucker.local:631/ipp/print', 'temp': False, 'model': 'Farblaser',
          'state': 'idle', 'reasons': [], 'conn': 'WLAN', 'color': True, 'duplex': True, 'media': [], 'media_types': [], 'problem': None,
          'markers': [{'key': 'black', 'name': 'Schwarz', 'level': 62, 'kind': 'toner'}, {'key': 'cyan', 'name': 'Cyan', 'level': 48, 'kind': 'toner'},
                      {'key': 'magenta', 'name': 'Magenta', 'level': 9, 'kind': 'toner'}, {'key': 'yellow', 'name': 'Gelb', 'level': 71, 'kind': 'toner'},
                      {'key': 'drum', 'name': 'Trommel', 'level': 81, 'kind': 'drum'}], 'attrs': {}}
    bt = {'name': 'Buero-Tintenstrahler', 'info': 'Büro-Tintenstrahler', 'uri': 'usb://Canon/Pixma', 'temp': False, 'model': '', 'state': 'offline',
          'reasons': [], 'conn': 'USB', 'color': True, 'duplex': False, 'media': [], 'media_types': [], 'problem': None, 'markers': [], 'attrs': {}}
    if TEST == 'aus':
        lp.update(state='offline', markers=[])
    if TEST == 'problem':
        lp.update(problem=('Papier ist leer', 'Lege Papier in die Kassette ein.', 'paper'), reasons=['media-empty'], state='stopped')
    return [] if TEST == 'ohne' else [lp, bt]
