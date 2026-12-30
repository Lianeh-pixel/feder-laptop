

# ---------------------------------------------------------------- Zeichenfläche zum Bearbeiten
TOOLS = [('arrow', 'Pfeil'), ('rect', 'Rahmen'), ('text', 'Text'), ('mark', 'Markieren'), ('pix', 'Verpixeln'), ('crop', 'Zuschneiden')]


class Canvas(Gtk.DrawingArea):
    def __init__(self, path, on_change):
        super().__init__(hexpand=True, vexpand=True)
        self.path = path
        self.on_change = on_change
        self.base = cairo.ImageSurface.create_from_png(path)
        self.iw, self.ih = self.base.get_width(), self.base.get_height()
        self.unit = max(1.0, max(self.iw, self.ih) / 900)
        self.objs = []
        self.history = []  # ('obj', None) oder ('crop', vorheriger_zuschnitt)
        self.crop = None
        self.tool = 'arrow'
        self.color = PEN_COLORS[0]
        self.thick = 4
        self.cur = None
        self.set_draw_func(self.draw)
        self.set_cursor(Gdk.Cursor.new_from_name('crosshair'))
        d = Gtk.GestureDrag()
        d.connect('drag-begin', self.begin)
        d.connect('drag-update', self.update)
        d.connect('drag-end', self.end)
        self.add_controller(d)

    # ----- Umrechnung
    def region(self):
        return self.crop or (0, 0, self.iw, self.ih)

    def view(self):
        w, h = self.get_width(), self.get_height()
        rx, ry, rw, rh = self.region()
        s = min((w - 24) / rw, (h - 24) / rh, 2.0)
        s = max(s, 0.05)
        return s, (w - rw * s) / 2, (h - rh * s) / 2

    def to_img(self, x, y):
        s, ox, oy = self.view()
        rx, ry, _, _ = self.region()
        return (x - ox) / s + rx, (y - oy) / s + ry

    # ----- Zeichnen
    def lw(self, o=None):
        return (o['thick'] if o else self.thick) * self.unit * 1.2

    def paint_objects(self, cr, objs):
        for o in [o for o in objs if o['t'] == 'pix']:
            self.paint_pix(cr, o)
        for o in [o for o in objs if o['t'] != 'pix']:
            getattr(self, 'paint_' + o['t'])(cr, o)

    def paint_pix(self, cr, o):
        x, y, w, h = self.norm(o['r'])
        if w < 2 or h < 2:
            return
        block = max(8, int(self.unit * 12))
        sw, sh = max(1, int(w / block)), max(1, int(h / block))
        small = cairo.ImageSurface(cairo.FORMAT_ARGB32, sw, sh)
        c2 = cairo.Context(small)
        c2.scale(sw / w, sh / h)
        c2.set_source_surface(self.base, -x, -y)
        c2.paint()
        cr.save()
        cr.rectangle(x, y, w, h)
        cr.clip()
        cr.translate(x, y)
        cr.scale(w / sw, h / sh)
        cr.set_source_surface(small, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        cr.restore()

    def paint_arrow(self, cr, o):
        x1, y1, x2, y2 = o['p']
        lw = self.lw(o)
        ang = math.atan2(y2 - y1, x2 - x1)
        head = lw * 4.5
        cr.set_source_rgb(*hexrgb(o['c']))
        cr.set_line_width(lw)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        bx, by = x2 - math.cos(ang) * head * .8, y2 - math.sin(ang) * head * .8
        cr.move_to(x1, y1)
        cr.line_to(bx, by)
        cr.stroke()
        cr.move_to(x2, y2)
        cr.line_to(x2 - head * math.cos(ang - .45), y2 - head * math.sin(ang - .45))
        cr.line_to(x2 - head * math.cos(ang + .45), y2 - head * math.sin(ang + .45))
        cr.close_path()
        cr.fill()

    def paint_rect(self, cr, o):
        x, y, w, h = self.norm(o['r'])
        lw = self.lw(o)
        r = min(lw * 2.5, w / 2, h / 2)
        Overlay.round_rect(cr, x, y, w, h, max(r, .1))
        cr.set_source_rgb(*hexrgb(o['c']))
        cr.set_line_width(lw)
        cr.stroke()

    def paint_mark(self, cr, o):
        pts = o['pts']
        if len(pts) < 2:
            return
        r, g, b = hexrgb(o['c'])
        cr.set_source_rgba(r, g, b, .38)
        cr.set_line_width(self.lw(o) * 5)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(*pts[0])
        for p in pts[1:]:
            cr.line_to(*p)
        cr.stroke()

    def paint_text(self, cr, o):
        x, y = o['p']
        lay = PangoCairo.create_layout(cr)
        size = (10 + o['thick'] * 3) * self.unit
        lay.set_font_description(Pango.FontDescription.from_string(f'Inter Bold {size:.1f}px'))
        lay.set_text(o['s'], -1)
        cr.move_to(x, y)
        cr.set_source_rgb(*hexrgb(o['c']))
        PangoCairo.show_layout(cr, lay)

    def paint_crop(self, cr, o):  # nur Vorschau beim Aufziehen
        x, y, w, h = self.norm(o['r'])
        cr.set_source_rgba(.04, .08, .09, .45)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        rx, ry, rw, rh = self.region()
        cr.rectangle(rx, ry, rw, rh)
        cr.rectangle(x, y, w, h)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(2 / self.view()[0])
        cr.rectangle(x, y, w, h)
        cr.stroke()

    @staticmethod
    def norm(r):
        x, y, w, h = r
        if w < 0:
            x, w = x + w, -w
        if h < 0:
            y, h = y + h, -h
        return x, y, w, h

    def draw(self, area, cr, w, h):
        s, ox, oy = self.view()
        rx, ry, rw, rh = self.region()
        # Schatten
        for i in range(8, 0, -1):
            cr.set_source_rgba(.12, .17, .18, .018)
            Overlay.round_rect(cr, ox - i, oy - i + 6, rw * s + 2 * i, rh * s + 2 * i, 14 + i)
            cr.fill()
        cr.save()
        Overlay.round_rect(cr, ox, oy, rw * s, rh * s, 12)
        cr.clip()
        cr.translate(ox, oy)
        cr.scale(s, s)
        cr.translate(-rx, -ry)
        cr.set_source_surface(self.base, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_GOOD)
        cr.paint()
        objs = self.objs + ([self.cur] if self.cur and self.cur['t'] != 'crop' else [])
        self.paint_objects(cr, objs)
        if self.cur and self.cur['t'] == 'crop':
            self.paint_crop(cr, self.cur)
        cr.restore()

    def export(self, dest):
        rx, ry, rw, rh = [int(round(v)) for v in self.region()]
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, rw), max(1, rh))
        cr = cairo.Context(surf)
        cr.translate(-rx, -ry)
        cr.set_source_surface(self.base, 0, 0)
        cr.paint()
        self.paint_objects(cr, self.objs)
        surf.write_to_png(dest)

    # ----- Maus
    def begin(self, g, x, y):
        ix, iy = self.to_img(x, y)
        t = self.tool
        if t == 'text':
            self.ask_text(x, y, ix, iy)
            self.cur = None
            return
        base = {'t': t, 'c': self.color, 'thick': self.thick}
        if t == 'arrow':
            self.cur = dict(base, p=[ix, iy, ix, iy])
        elif t in ('rect', 'pix', 'crop'):
            self.cur = dict(base, r=[ix, iy, 0, 0])
        elif t == 'mark':
            self.cur = dict(base, pts=[(ix, iy)])
        self.start = (x, y)

    def update(self, g, dx, dy):
        if not self.cur:
            return
        x, y = self.start
        ix, iy = self.to_img(x + dx, y + dy)
        rx, ry, rw, rh = self.region()
        ix, iy = min(max(ix, rx), rx + rw), min(max(iy, ry), ry + rh)
        c = self.cur
        if c['t'] == 'arrow':
            c['p'][2:] = [ix, iy]
        elif c['t'] == 'mark':
            c['pts'].append((ix, iy))
        else:
            c['r'][2], c['r'][3] = ix - c['r'][0], iy - c['r'][1]
        self.queue_draw()

    def end(self, g, dx, dy):
        c, self.cur = self.cur, None
        if not c:
            return
        if c['t'] == 'arrow' and math.hypot(c['p'][2] - c['p'][0], c['p'][3] - c['p'][1]) < 6 * self.unit:
            self.queue_draw()
            return
        if c['t'] in ('rect', 'pix', 'crop'):
            x, y, w, h = self.norm(c['r'])
            if w < 4 or h < 4:
                self.queue_draw()
                return
            c['r'] = [x, y, w, h]
        if c['t'] == 'crop':
            self.history.append(('crop', self.crop))
            self.crop = tuple(c['r'])
        else:
            self.objs.append(c)
            self.history.append(('obj', None))
        self.queue_draw()
        self.on_change()

    def ask_text(self, x, y, ix, iy):
        pop = Gtk.Popover()
        pop.set_parent(self)
        pop.set_pointing_to(Gdk.Rectangle(int(x), int(y), 1, 1))
        e = Gtk.Entry(placeholder_text='Text eingeben, Enter', width_chars=22)
        e.add_css_class('textin')
        pop.set_child(e)

        def done(*_):
            s = e.get_text().strip()
            pop.popdown()
            if s:
                self.objs.append({'t': 'text', 'c': self.color, 'thick': self.thick, 'p': (ix, iy), 's': s})
                self.history.append(('obj', None))
                self.queue_draw()
                self.on_change()
        e.connect('activate', done)
        pop.connect('closed', lambda *_: GLib.idle_add(pop.unparent))
        pop.popup()
        e.grab_focus()

    def undo(self):
        if not self.history:
            return
        kind, data = self.history.pop()
        if kind == 'obj' and self.objs:
            self.objs.pop()
        elif kind == 'crop':
            self.crop = data
        self.queue_draw()
        self.on_change()


def thumbnail(path, w, h):
    da = Gtk.DrawingArea(content_width=w, content_height=h)
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, w * 3, h * 3, True)
    except GLib.Error:
        pb = None

    def draw(a, cr, ww, hh):
        Overlay.round_rect(cr, 0, 0, ww, hh, 12)
        cr.clip()
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        if pb:
            s = max(ww / pb.get_width(), hh / pb.get_height())
            cr.translate((ww - pb.get_width() * s) / 2, (hh - pb.get_height() * s) / 2)
            cr.scale(s, s)
            Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_GOOD)
            cr.paint()
    da.set_draw_func(draw)
    return da


# ---------------------------------------------------------------- Hauptfenster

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


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Capture', default_width=1200, default_height=760)
        global SCALE
        mons = Gdk.Display.get_default().get_monitors()
        SCALE = max([2] + [mons.get_item(i).get_scale_factor() for i in range(mons.get_n_items())])
        self.app = app
        self.set_size_request(940, 660)
        self.add_css_class('capture')
        self.canvas = None
        self.edit_path = None
        self.waiting = None  # Schlüssel der Kürzel-Zeile, die gerade auf Tasten wartet
        self.page = None
        self.change_id = 0

        frame = Gtk.Overlay()
        frame.add_css_class('frame')
        frame.set_overflow(Gtk.Overflow.HIDDEN)
        bg = Gtk.DrawingArea(hexpand=True, vexpand=True)
        bg.set_draw_func(draw_background)
        frame.set_child(bg)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=200)
        frame.add_overlay(ZoomBin(self.stack, 1200, 760))
        head = hbox(6, halign=Gtk.Align.START, valign=Gtk.Align.START, margin_top=18, margin_start=31)
        self.back = icon_button('back', 'flat-icon', 'Zurück', size=18)
        self.back.connect('clicked', lambda *_: self.show_start())
        head.append(self.back)
        self.appname = label('Capture', 'appname')
        head.append(self.appname)
        frame.add_overlay(head)
        right = hbox(4, halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=18, margin_end=18)
        self.undo_btn = icon_button('undo', 'flat-icon', 'Rückgängig (Strg + Z)', size=19)
        self.undo_btn.connect('clicked', lambda *_: self.canvas and self.canvas.undo())
        right.append(self.undo_btn)
        close = icon_button('close', 'flat-icon', 'Schließen', size=18)
        close.connect('clicked', lambda *_: self.close())
        right.append(close)
        frame.add_overlay(right)
        self.set_content(Gtk.WindowHandle(child=frame))

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.on_key)
        self.add_controller(keys)
        self.connect('close-request', self.on_close)

    def on_close(self, *_):
        self.stop_waiting()
        if self.canvas:
            self.flush_change()
        self.set_visible(False)
        self.app.main_window = None
        return False

    def show(self, name, widget, back=False):
        old = self.stack.get_visible_child()
        self.page_no = getattr(self, 'page_no', 0) + 1
        self.stack.add_named(widget, f'{name}-{self.page_no}')
        self.stack.set_visible_child(widget)
        if old:
            GLib.timeout_add(260, lambda: (self.stack.remove(old) if old.get_parent() else None, False)[1])
        self.page = name
        self.back.set_visible(back)
        self.appname.set_margin_start(0 if back else 9)
        self.undo_btn.set_visible(name == 'edit')
        if name != 'edit':
            self.canvas = None

    # ---------- Startseite
    def show_start(self):
        self.stop_waiting()
        if self.canvas:
            self.flush_change()
        conf = self.app.conf
        page = vbox(0, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, margin_top=56, margin_bottom=24)
        page.append(label('Neue Aufnahme', 'h1'))
        page.append(label('Mit den Tastenkürzeln geht es auch, ohne dieses Fenster zu öffnen.', 'lead', margin_top=8))
        tiles = hbox(8, halign=Gtk.Align.CENTER, margin_top=40, homogeneous=True)
        for key, title, cmd, ic, col, _ in ACTIONS:
            b = Gtk.Button()
            b.add_css_class('tile')
            b.set_size_request(176, -1)
            box = vbox(8)
            box.append(icon(ic, col, 40, 1.6))
            box.append(label(title, 'tilename', wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=14))
            box.append(label(accel_text(conf['kuerzel'].get(key, '')), 'small'))
            b.set_child(box)
            b.connect('clicked', lambda _b, c=cmd: self.app.command(c))
            tiles.append(b)
        page.append(tiles)
        recent = recent_captures(4)
        if recent:
            page.append(label('ZULETZT', 'label-caps', xalign=0, margin_top=42, margin_start=8))
            row = hbox(16, margin_top=12, margin_start=8)
            for p in recent:
                b = Gtk.Button(tooltip_text=os.path.basename(p))
                b.add_css_class('toolwrap')
                b.set_child(thumbnail(p, 150, 96))
                b.connect('clicked', lambda _b, p=p: self.open_editor(p))
                row.append(b)
            page.append(row)
        sb = Gtk.Button(halign=Gtk.Align.CENTER, margin_top=40)
        sb.add_css_class('link')
        sbox = hbox(8)
        sbox.append(icon('gear', 'petrol', 18))
        sbox.append(Gtk.Label(label='Einstellungen'))
        sb.set_child(sbox)
        sb.connect('clicked', lambda *_: self.show_settings())
        page.append(sb)
        self.show('start', page)

    # ---------- Bearbeiten
    def open_editor(self, path):
        self.stop_waiting()
        if self.canvas:
            self.flush_change()
        self.edit_path = path
        self.canvas = None
        root = vbox(0)
        tools = hbox(0, halign=Gtk.Align.CENTER, margin_top=24)
        self.tool_btns = {}
        canvas = Canvas(path, self.on_canvas_change)
        for t, name in TOOLS:
            b = Gtk.Button()
            b.add_css_class('toolwrap')
            col = vbox(4)
            ib = Gtk.Box(halign=Gtk.Align.CENTER)
            ib.add_css_class('toolcircle')
            col.append(ib)
            col.append(label(name, 'toolname'))
            b.set_child(col)
            b.set_size_request(80, -1)
            b.connect('clicked', lambda _b, t=t: self.set_tool(t))
            self.tool_btns[t] = (b, ib, col.get_last_child())
            tools.append(b)
        root.append(tools)
        root.append(canvas)
        canvas.set_margin_start(60)
        canvas.set_margin_end(60)
        canvas.set_margin_top(10)
        # Farben und Dicke
        opts = hbox(12, halign=Gtk.Align.CENTER, margin_top=6)
        self.swatches = []
        for c in PEN_COLORS:
            sw = Gtk.Button(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            sw.set_size_request(26, 26)
            sw.add_css_class('swatch')
            prov = Gtk.CssProvider()
            prov.load_from_data(f'button {{ background: {c}; }}'.encode(), -1)
            sw.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
            sw.connect('clicked', lambda _b, c=c: self.set_color(c))
            self.swatches.append((c, sw, prov))
            opts.append(sw)
        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        sep.add_css_class('sep')
        opts.append(sep)
        opts.append(label('Dicke', 'small'))
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 10, 1)
        sc.set_value(4)
        sc.set_draw_value(False)
        sc.set_size_request(130, -1)
        sc.add_css_class('thick')
        sc.connect('value-changed', lambda s: setattr(canvas, 'thick', int(s.get_value())))
        opts.append(sc)
        root.append(opts)
        acts = hbox(10, halign=Gtk.Align.CENTER, margin_top=22)
        b1 = icon_button('ocr', 'second', None, size=19, text='Text kopieren')
        b1.connect('clicked', lambda *_: self.app.copy_text(self.current_file(), self))
        b2 = icon_button('save', 'second', None, size=19, text='Speichern unter …')
        b2.connect('clicked', lambda *_: self.app.save_as(self.current_file(), self))
        b3 = icon_button('copy', 'main', None, color='white', size=19, text='Kopieren und schließen')
        b3.connect('clicked', lambda *_: self.copy_and_close())
        for b in (b1, b2, b3):
            acts.append(b)
        root.append(acts)
        hint = 'Jede Änderung landet sofort auch in der Zwischenablage' if self.app.conf['zwischenablage'] else \
            'Die Zwischenablage ist in den Einstellungen ausgeschaltet'
        root.append(label(hint, 'small', margin_top=10, margin_bottom=16))
        self.show('edit', root, back=True)
        self.canvas = canvas
        self.set_tool('arrow')
        self.set_color(PEN_COLORS[0])
        self.present()

    def set_tool(self, t):
        if not self.canvas:
            return
        self.canvas.tool = t
        for k, (b, ib, lab) in self.tool_btns.items():
            on = k == t
            old = ib.get_first_child()
            if old:
                ib.remove(old)
            tb = Gtk.Button()
            tb.add_css_class('tool')
            if on:
                tb.add_css_class('sel')
            tb.set_child(icon(k, 'petrol' if on else 'text', 22))
            tb.set_can_target(False)
            ib.append(tb)
            (lab.add_css_class if on else lab.remove_css_class)('sel')

    def set_color(self, c):
        if self.canvas:
            self.canvas.color = c
        for col, sw, prov in self.swatches:
            ring = f'box-shadow: 0 0 0 3px #F7F9F8, 0 0 0 5px {col};' if col == c else \
                ('box-shadow: inset 0 0 0 1px rgba(31,43,45,.18);' if col == '#FFFFFF' else '')
            prov.load_from_data(f'button {{ background: {col}; {ring} }}'.encode(), -1)

    def on_canvas_change(self):
        if self.change_id:
            GLib.source_remove(self.change_id)
        self.change_id = GLib.timeout_add(350, self.flush_change)

    def flush_change(self):
        if self.change_id:
            GLib.source_remove(self.change_id)
            self.change_id = 0
        if self.canvas and self.edit_path:
            self.canvas.export(self.edit_path)
            if self.app.conf['zwischenablage']:
                self.app.clip_image(self.edit_path)
        return False

    def current_file(self):
        self.flush_change()
        return self.edit_path

    def copy_and_close(self):
        self.flush_change()
        self.app.clip_image(self.edit_path, force=True)
        self.close()

    # ---------- Einstellungen
    def show_settings(self):
        self.stop_waiting()
        if self.canvas:
            self.flush_change()
        conf = self.app.conf
        page = vbox(0, halign=Gtk.Align.CENTER, margin_top=84, margin_bottom=40)
        page.set_size_request(620, -1)
        page.append(label('Einstellungen', 'h1', xalign=0))
        page.append(label('TASTENKÜRZEL', 'label-caps', xalign=0, margin_top=30, margin_bottom=4))
        self.key_rows = {}
        for key, title, cmd, ic, col, _ in ACTIONS:
            row = hbox(18, margin_top=6, margin_bottom=6)
            row.set_size_request(-1, 52)
            row.append(icon(ic, col, 24))
            row.append(label(title, 'rowname', xalign=0, hexpand=True))
            kb = Gtk.Button(tooltip_text='Antippen und neue Tasten drücken')
            kb.add_css_class('keys')
            kb.connect('clicked', lambda _b, k=key: self.start_waiting(k))
            row.append(kb)
            page.append(row)
            warn = vbox(8, margin_start=42, margin_bottom=8)
            wl = label('', 'warn', xalign=0, wrap=True)
            warn.append(wl)
            wb = hbox(8)
            take = Gtk.Button(label='Trotzdem nehmen')
            take.add_css_class('mini')
            take.add_css_class('go')
            other = Gtk.Button(label='Andere Tasten')
            other.add_css_class('mini')
            wb.append(take)
            wb.append(other)
            warn.append(wb)
            rev = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, child=warn)
            page.append(rev)
            self.key_rows[key] = {'btn': kb, 'rev': rev, 'warn': wl, 'take': take, 'other': other, 'pending': None}
            take.connect('clicked', lambda _b, k=key: self.take_pending(k))
            other.connect('clicked', lambda _b, k=key: self.start_waiting(k))
            self.render_keys(key)
        page.append(label('Antippen und neue Tasten drücken. Rücktaste entfernt ein Kürzel, Esc bricht ab.', 'small',
                          xalign=0, wrap=True, margin_start=42, margin_top=4))
        page.append(label('NACH DER AUFNAHME', 'label-caps', xalign=0, margin_top=30, margin_bottom=4))
        for k, title, sub in [('zwischenablage', 'In die Zwischenablage legen', 'Als Bild und als Datei, zum Einfügen in Files'),
                              ('gleich_bearbeiten', 'Gleich zum Bearbeiten öffnen', 'Sonst nur eine kurze Meldung'),
                              ('letzten_ordner', '„Speichern unter“ öffnet zuletzt gewählten Ordner',
                               'Zum Beispiel ' + self.app.folder_label())]:
            row = hbox(18, margin_top=8, margin_bottom=8)
            col = vbox(2, hexpand=True)
            col.append(label(title, 'rowname', xalign=0))
            col.append(label(sub, 'small', xalign=0))
            row.append(col)
            sw = Gtk.Switch(active=bool(conf[k]), valign=Gtk.Align.CENTER)
            sw.connect('notify::active', lambda s, _p, k=k: self.set_option(k, s.get_active()))
            row.append(sw)
            page.append(row)
        page.append(label(f'Capture {VERSION}', 'small', margin_top=30))
        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, child=page)
        self.show('settings', sc, back=True)
        self.present()

    def set_option(self, k, v):
        self.app.conf[k] = v
        save_conf(self.app.conf)

    def render_keys(self, key, waiting=False):
        r = self.key_rows[key]
        box = hbox(6, valign=Gtk.Align.CENTER)
        if waiting:
            box.append(label('Tasten drücken …', 'key wait'))
        else:
            parts = accel_parts(self.app.conf['kuerzel'].get(key, ''))
            if not parts:
                box.append(label('Nicht belegt', 'small'))
            for i, p in enumerate(parts):
                if i:
                    box.append(label('+', 'plus'))
                box.append(label(p, 'key'))
        r['btn'].set_child(box)

    def start_waiting(self, key):
        self.stop_waiting()
        self.waiting = key
        self.key_rows[key]['rev'].set_reveal_child(False)
        self.render_keys(key, True)
        surf = self.get_surface()
        if surf and hasattr(surf, 'inhibit_system_shortcuts'):
            surf.inhibit_system_shortcuts(None)  # sonst fängt GNOME belegte Kürzel ab

    def stop_waiting(self):
        if self.waiting and self.page == 'settings':
            self.render_keys(self.waiting)
        self.waiting = None
        surf = self.get_surface()
        if surf and hasattr(surf, 'restore_system_shortcuts'):
            surf.restore_system_shortcuts()

    def on_key(self, ctrl, keyval, code, state):
        if self.waiting:
            key = self.waiting
            mods = int(state) & int(Gtk.accelerator_get_default_mod_mask())
            if keyval in (Gdk.KEY_Control_L, Gdk.KEY_Control_R, Gdk.KEY_Alt_L, Gdk.KEY_Alt_R, Gdk.KEY_Shift_L, Gdk.KEY_Shift_R,
                          Gdk.KEY_Super_L, Gdk.KEY_Super_R, Gdk.KEY_Meta_L, Gdk.KEY_Meta_R, Gdk.KEY_ISO_Level3_Shift):
                return True
            if keyval == Gdk.KEY_Escape and not mods:
                self.stop_waiting()
                return True
            if keyval == Gdk.KEY_BackSpace and not mods:
                self.stop_waiting()
                self.store_key(key, '')
                return True
            lower = Gdk.keyval_to_lower(keyval)
            fkey = Gdk.KEY_F1 <= lower <= Gdk.KEY_F12 or lower == Gdk.KEY_Print
            if not (mods & int(Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.SUPER_MASK)) and not fkey:
                return True  # einzelne Buchstaben wären beim Tippen im Weg
            accel = Gtk.accelerator_name(lower, Gdk.ModifierType(mods))
            self.stop_waiting()
            self.check_key(key, accel)
            return True
        if self.page == 'edit' and self.canvas:
            mods = int(state) & int(Gtk.accelerator_get_default_mod_mask())
            if mods == int(Gdk.ModifierType.CONTROL_MASK) and Gdk.keyval_to_lower(keyval) == Gdk.KEY_z:
                self.canvas.undo()
                return True
            if mods == int(Gdk.ModifierType.CONTROL_MASK) and Gdk.keyval_to_lower(keyval) == Gdk.KEY_c:
                self.flush_change()
                self.app.clip_image(self.edit_path, force=True)
                return True
        if keyval == Gdk.KEY_Escape and self.page in ('settings', 'edit'):
            self.show_start()
            return True
        return False

    def check_key(self, key, accel):
        r = self.key_rows[key]
        if norm_accel(accel) == norm_accel(self.app.conf['kuerzel'].get(key, '')):
            r['rev'].set_reveal_child(False)
            return
        conflict = find_conflict(accel, key)
        if conflict:
            name, free = conflict
            r['pending'] = (accel, free)
            r['warn'].set_label(f'{accel_text(accel)} ist schon belegt: {name}.'
                                + ('' if free else ' Bitte dort zuerst ändern oder andere Tasten wählen.'))
            r['take'].set_visible(free is not None)
            r['rev'].set_reveal_child(True)
            return
        r['rev'].set_reveal_child(False)
        self.store_key(key, accel)

    def take_pending(self, key):
        r = self.key_rows[key]
        if not r['pending']:
            return
        accel, free = r['pending']
        if free:
            free()
        r['pending'] = None
        r['rev'].set_reveal_child(False)
        self.store_key(key, accel)

    def store_key(self, key, accel):
        self.app.conf['kuerzel'][key] = accel
        save_conf(self.app.conf)
        apply_shortcut(key, accel)
        self.render_keys(key)
