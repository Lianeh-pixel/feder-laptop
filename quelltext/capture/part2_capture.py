

# ---------------------------------------------------------------- Video (Portal ScreenCast + GStreamer)
class Recorder:
    """Nimmt einen Bereich eines Bildschirms als WebM-Video auf."""

    def __init__(self, portal, conf, on_state):
        self.portal = portal
        self.conf = conf
        self.on_state = on_state  # on_state('laeuft'|'fertig'|'fehler', info)
        self.session = None
        self.pipeline = None
        self.path = None
        self.closed_sub = 0
        self.stopping = False

    @property
    def running(self):
        return self.pipeline is not None

    def start(self, rect, mon_size):
        """rect = (x, y, w, h) relativ zum Bildschirm, mon_size = (w, h) des Bildschirms (logisch)."""
        self.rect, self.mon_size = rect, mon_size
        p = self.portal
        stok = p.token()

        def created(code, res):
            if code != 0:
                return self.fail('Die Aufnahme konnte nicht beginnen.')
            self.session = res['session_handle']
            self.closed_sub = p.bus.signal_subscribe(PORTAL, 'org.freedesktop.portal.Session', 'Closed', self.session, None,
                                                     Gio.DBusSignalFlags.NO_MATCH_RULE, lambda *a: GLib.idle_add(self.stop))
            opts = {'types': GLib.Variant('u', 1), 'multiple': GLib.Variant('b', False),
                    'cursor_mode': GLib.Variant('u', self.cursor_mode()), 'persist_mode': GLib.Variant('u', 2)}
            if self.conf.get('restore_token'):
                opts['restore_token'] = GLib.Variant('s', self.conf['restore_token'])
            p.request('org.freedesktop.portal.ScreenCast', 'SelectSources',
                      lambda t: GLib.Variant('(oa{sv})', (self.session, dict(opts, handle_token=GLib.Variant('s', t)))), selected)

        def selected(code, res):
            if code != 0:
                return self.fail(None if code == 1 else 'Die Aufnahme konnte nicht beginnen.')
            p.request('org.freedesktop.portal.ScreenCast', 'Start',
                      lambda t: GLib.Variant('(osa{sv})', (self.session, '', {'handle_token': GLib.Variant('s', t)})), started)

        def started(code, res):
            if code != 0 or not res.get('streams'):
                return self.fail(None if code == 1 else 'Die Aufnahme konnte nicht beginnen.')
            if res.get('restore_token'):
                self.conf['restore_token'] = res['restore_token']
                save_conf(self.conf)
            node, props = res['streams'][0]
            size = props.get('size') or self.mon_size
            try:
                r = p.bus.call_with_unix_fd_list_sync(PORTAL, PORTAL_PATH, 'org.freedesktop.portal.ScreenCast',
                                                      'OpenPipeWireRemote', GLib.Variant('(oa{sv})', (self.session, {})),
                                                      GLib.VariantType('(h)'), Gio.DBusCallFlags.NONE, -1, None, None)
                ret, fdl = r
                fd = fdl.get(ret.unpack()[0])
            except GLib.Error as e:
                return self.fail('PipeWire antwortet nicht: ' + e.message)
            self.build_pipeline(fd, node, size)

        p.request('org.freedesktop.portal.ScreenCast', 'CreateSession',
                  lambda t: GLib.Variant('(a{sv})', ({'handle_token': GLib.Variant('s', t),
                                                      'session_handle_token': GLib.Variant('s', stok)},)), created)

    def cursor_mode(self):
        try:
            r = self.portal.bus.call_sync(PORTAL, PORTAL_PATH, 'org.freedesktop.DBus.Properties', 'Get',
                                          GLib.Variant('(ss)', ('org.freedesktop.portal.ScreenCast', 'AvailableCursorModes')),
                                          None, Gio.DBusCallFlags.NONE, 2000, None)
            modes = r.unpack()[0]
            return 2 if modes & 2 else 1
        except Exception:
            return 1

    def build_pipeline(self, fd, node, size):
        try:
            gi.require_version('Gst', '1.0')
            from gi.repository import Gst
        except Exception:
            return self.fail('GStreamer fehlt. Bitte den Installer erneut ausführen.')
        Gst.init(None)
        self.Gst = Gst
        self.path = capture_path('webm')
        desc = (f'pipewiresrc fd={fd} path={node} do-timestamp=true keepalive-time=1000 always-copy=true ! '
                'videoconvert ! videocrop name=crop ! videoconvert ! video/x-raw,format=I420 ! queue ! '
                'vp8enc deadline=1 cpu-used=8 threads=4 end-usage=vbr target-bitrate=8000000 ! queue ! webmmux ! '
                f'filesink name=sink')
        try:
            self.pipeline = Gst.parse_launch(desc)
        except GLib.Error as e:
            return self.fail('Video-Baustein fehlt: ' + e.message)
        self.pipeline.get_by_name('sink').set_property('location', self.path)
        crop = self.pipeline.get_by_name('crop')
        sw, sh = size
        x, y, w, h = self.rect

        def probe(pad, info):
            ev = info.get_event()
            if ev.type == Gst.EventType.CAPS:
                s = ev.parse_caps().get_structure(0)
                cw, ch = s.get_value('width'), s.get_value('height')
                f = cw / max(1, sw)
                left, top = max(0, int(x * f)), max(0, int(y * f))
                width = min(cw - left, int(w * f)) // 2 * 2
                height = min(ch - top, int(h * f)) // 2 * 2
                crop.set_property('left', left)
                crop.set_property('top', top)
                crop.set_property('right', max(0, cw - left - width))
                crop.set_property('bottom', max(0, ch - top - height))
            return Gst.PadProbeReturn.OK
        crop.get_static_pad('sink').add_probe(Gst.PadProbeType.EVENT_DOWNSTREAM, probe)
        bus = self.pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect('message', self.on_message)
        self.pipeline.set_state(Gst.State.PLAYING)
        self.on_state('laeuft', None)

    def on_message(self, bus, msg):
        Gst = self.Gst
        if msg.type == Gst.MessageType.EOS:
            self.finish(True)
        elif msg.type == Gst.MessageType.ERROR:
            err, dbg = msg.parse_error()
            print('Video-Fehler:', err.message, dbg, file=sys.stderr)
            self.finish(False, err.message)

    def stop(self):
        if not self.pipeline or self.stopping:
            return False
        self.stopping = True
        self.pipeline.send_event(self.Gst.Event.new_eos())
        GLib.timeout_add_seconds(5, lambda: (self.finish(True) if self.pipeline else None, False)[1])
        return False

    def finish(self, ok, err=None):
        if not self.pipeline:
            return
        self.pipeline.set_state(self.Gst.State.NULL)
        self.pipeline = None
        self.close_session()
        good = ok and self.path and os.path.exists(self.path) and os.path.getsize(self.path) > 0
        self.stopping = False
        self.on_state('fertig' if good else 'fehler', self.path if good else (err or 'Das Video ist leer.'))

    def close_session(self):
        if self.closed_sub:
            self.portal.bus.signal_unsubscribe(self.closed_sub)
            self.closed_sub = 0
        if self.session:
            self.portal.bus.call(PORTAL, self.session, 'org.freedesktop.portal.Session', 'Close', None, None,
                                 Gio.DBusCallFlags.NONE, -1, None, None)
            self.session = None

    def fail(self, msg):
        self.close_session()
        self.on_state('fehler', msg)


# ---------------------------------------------------------------- Bereich wählen (über allen Bildschirmen)
HANDLE = 7


class Overlay:
    """Zeigt das eingefrorene Bildschirmbild auf jedem Bildschirm und lässt einen Bereich aufziehen.
    kind: 'bild' | 'video' | 'text'.  on_done(ergebnis, overlay) wird gerufen, solange das Fenster noch den Fokus hat."""

    TIMERS = [0, 3, 5, 10]

    def __init__(self, app, shot, kind, area, on_done):
        self.app, self.kind, self.area, self.on_done = app, kind, area, on_done
        self.timer = 0
        self.sel = None  # (mon_index, x, y, w, h)
        self.drag = None
        self.finished = False
        self.surface = cairo.ImageSurface.create_from_png(shot) if shot else None
        display = Gdk.Display.get_default()
        mons = display.get_monitors()
        self.mons = [mons.get_item(i) for i in range(mons.get_n_items())]
        geos = [m.get_geometry() for m in self.mons]
        self.bx = min(g.x for g in geos)
        self.by = min(g.y for g in geos)
        bw = max(g.x + g.width for g in geos) - self.bx
        self.k = (self.surface.get_width() / bw) if self.surface else 1
        self.wins, self.areas, self.pills, self.hints = [], [], [], []
        for i, m in enumerate(self.mons):
            self.make_window(i, m)
        self.refresh_tools()

    # ----- Fenster je Bildschirm
    def make_window(self, i, mon):
        g = mon.get_geometry()
        w = Gtk.Window(application=self.app, decorated=False, title='Capture', default_width=g.width, default_height=g.height)
        w.add_css_class('overlay')
        ov = Gtk.Overlay()
        da = Gtk.DrawingArea(hexpand=True, vexpand=True)
        da.set_draw_func(lambda a, cr, ww, hh, i=i: self.draw(i, cr, ww, hh))
        da.set_cursor(Gdk.Cursor.new_from_name('crosshair'))
        drag = Gtk.GestureDrag()
        drag.connect('drag-begin', lambda g, x, y, i=i: self.drag_begin(i, x, y))
        drag.connect('drag-update', lambda g, dx, dy, i=i: self.drag_update(i, dx, dy))
        drag.connect('drag-end', lambda g, dx, dy, i=i: self.drag_end(i, dx, dy))
        da.add_controller(drag)
        click = Gtk.GestureClick()
        click.connect('pressed', lambda g, n, x, y, i=i: self.confirm() if n == 2 and self.sel else None)
        da.add_controller(click)
        ov.set_child(da)
        hint = label('', 'hint', halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=24)
        ov.add_overlay(hint)
        pill = self.make_pill()
        ov.add_overlay(pill)
        w.set_child(ov)
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', self.on_key)
        w.add_controller(keys)
        w.connect('close-request', lambda *_: self.cancel() or False)
        self.wins.append(w)
        self.areas.append(da)
        self.pills.append(pill)
        self.hints.append(hint)
        w.fullscreen_on_monitor(mon)
        w.present()

    def make_pill(self):
        pill = hbox(4, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=34)
        pill.add_css_class('pill')
        t = {}
        t['bild'] = icon_button('cam', 'tool', 'Bild')
        t['video'] = icon_button('video', 'tool', 'Video')
        t['sep1'] = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        t['bereich'] = icon_button('area', 'tool', 'Bereich')
        t['fenster'] = icon_button('win', 'tool', 'Fenster')
        t['bildschirm'] = icon_button('screen', 'tool', 'Ganzer Bildschirm')
        t['sep2'] = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        tb = Gtk.Button(tooltip_text='Selbstauslöser')
        tb.add_css_class('tool')
        tbox = vbox(0, valign=Gtk.Align.CENTER)
        tbox.append(icon('timer', 'text', 22))
        t['timerlabel'] = label('', 'timerbadge')
        tbox.append(t['timerlabel'])
        tb.set_child(tbox)
        t['timer'] = tb
        t['sep3'] = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        go = Gtk.Button(label='Aufnehmen')
        go.add_css_class('main')
        t['go'] = go
        x = icon_button('close', 'tool', 'Abbrechen (Esc)')
        for n in ('sep1', 'sep2', 'sep3'):
            t[n].add_css_class('sep')
        for n in ('bild', 'video', 'sep1', 'bereich', 'fenster', 'bildschirm', 'sep2', 'timer', 'sep3', 'go'):
            pill.append(t[n])
        pill.append(x)
        t['bild'].connect('clicked', lambda *_: self.set_kind('bild'))
        t['video'].connect('clicked', lambda *_: self.set_kind('video'))
        t['bereich'].connect('clicked', lambda *_: self.set_area('bereich'))
        t['fenster'].connect('clicked', lambda *_: self.set_area('fenster'))
        t['bildschirm'].connect('clicked', lambda *_: self.set_area('bildschirm'))
        tb.connect('clicked', lambda *_: self.next_timer())
        go.connect('clicked', lambda *_: self.confirm())
        x.connect('clicked', lambda *_: self.cancel())
        pill.tools = t
        return pill

    def refresh_tools(self):
        for i, pill in enumerate(self.pills):
            t = pill.tools
            for n in ('bild', 'video', 'bereich', 'fenster', 'bildschirm'):
                on = n in (self.kind, self.area)
                t[n].set_child(icon({'bild': 'cam', 'video': 'video', 'bereich': 'area', 'fenster': 'win', 'bildschirm': 'screen'}[n],
                                    'petrol' if on else 'text', 22))
                (t[n].add_css_class if on else t[n].remove_css_class)('sel')
            text = self.kind == 'text'
            for n in ('bild', 'video', 'sep1', 'fenster'):
                t[n].set_visible(not text)
            t['fenster'].set_sensitive(self.kind == 'bild')
            t['timerlabel'].set_label(f'{self.timer} s' if self.timer else '')
            t['timerlabel'].set_visible(bool(self.timer))
            t['go'].set_label('Aufnahme starten' if self.kind == 'video' else ('Text kopieren' if text else 'Aufnehmen'))
            pill.set_visible(self.sel is None or self.sel[0] == i)
        hint = {'bild': 'Bereich aufziehen · Enter nimmt auf · Esc bricht ab',
                'video': 'Bereich aufziehen, dann „Aufnahme starten“ · Esc bricht ab',
                'text': 'Bereich mit Text aufziehen · Esc bricht ab'}[self.kind]
        if self.area == 'bildschirm':
            hint = 'Bildschirm anklicken · Esc bricht ab'
        elif self.area == 'fenster':
            hint = '„Aufnehmen“ wählt ein Fenster aus · Esc bricht ab'
        for h in self.hints:
            h.set_label(hint)
        for a in self.areas:
            a.queue_draw()

    def set_kind(self, k):
        self.kind = k
        if k == 'video' and self.area == 'fenster':
            self.area = 'bereich'
        self.refresh_tools()

    def set_area(self, a):
        self.area = a
        if a != 'bereich':
            self.sel = None
        self.refresh_tools()

    def next_timer(self):
        self.timer = self.TIMERS[(self.TIMERS.index(self.timer) + 1) % len(self.TIMERS)]
        self.refresh_tools()

    # ----- Zeichnen
    def draw(self, i, cr, w, h):
        g = self.mons[i].get_geometry()
        if self.surface:
            cr.save()
            cr.scale(1 / self.k, 1 / self.k)
            cr.set_source_surface(self.surface, -(g.x - self.bx) * self.k, -(g.y - self.by) * self.k)
            cr.get_source().set_filter(cairo.FILTER_GOOD)
            cr.paint()
            cr.restore()
        else:
            cr.set_source_rgb(.17, .37, .39)
            cr.paint()
        cr.set_source_rgba(.04, .08, .09, .45)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.rectangle(0, 0, w, h)
        if self.sel and self.sel[0] == i:
            _, x, y, sw, sh = self.sel
            cr.rectangle(x, y, sw, sh)
        cr.fill()
        if self.sel and self.sel[0] == i:
            _, x, y, sw, sh = self.sel
            cr.set_source_rgb(1, 1, 1)
            cr.set_line_width(2)
            cr.rectangle(x - 1, y - 1, sw + 2, sh + 2)
            cr.stroke()
            if self.kind == 'video' or not self.drag:
                for hx, hy in self.handles():
                    cr.arc(hx, hy, HANDLE, 0, 2 * math.pi)
                    cr.set_source_rgb(1, 1, 1)
                    cr.fill_preserve()
                    cr.set_source_rgb(*hexrgb(COL['petrol']))
                    cr.set_line_width(2)
                    cr.stroke()
            k = self.k
            txt = f'{int(sw * k)} × {int(sh * k)}'
            cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(13)
            ext = cr.text_extents(txt)
            bx, by = x + sw - ext.width - 20, y + sh + 10
            if by + 26 > h:
                by = y + sh - 36
            self.round_rect(cr, bx, by, ext.width + 20, 24, 10)
            cr.set_source_rgba(0, 0, 0, .6)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.move_to(bx + 10, by + 17)
            cr.show_text(txt)

    @staticmethod
    def round_rect(cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()

    def handles(self):
        _, x, y, w, h = self.sel
        return [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]

    # ----- Maus
    def drag_begin(self, i, x, y):
        if self.area == 'fenster':
            return
        if self.area == 'bildschirm':
            g = self.mons[i].get_geometry()
            self.sel = (i, 0, 0, g.width, g.height)
            self.refresh_tools()
            if self.kind != 'video':
                self.confirm()
            return
        self.drag = None
        if self.sel and self.sel[0] == i:
            for n, (hx, hy) in enumerate(self.handles()):
                if abs(x - hx) <= HANDLE + 6 and abs(y - hy) <= HANDLE + 6:
                    _, sx, sy, sw, sh = self.sel
                    ax = sx + sw if n in (0, 2) else sx  # fester Gegenpunkt
                    ay = sy + sh if n in (0, 1) else sy
                    self.drag = ('resize', i, ax, ay, x, y)
                    return
            _, sx, sy, sw, sh = self.sel
            if sx <= x <= sx + sw and sy <= y <= sy + sh:
                self.drag = ('move', i, x, y, sx, sy)
                return
        self.drag = ('new', i, x, y, x, y)
        self.sel = (i, x, y, 0, 0)
        self.refresh_tools()

    def drag_update(self, i, dx, dy):
        if not self.drag:
            return
        kind, i, a, b, c, d = self.drag
        g = self.mons[i].get_geometry()
        if kind == 'move':
            _, _, _, sw, sh = self.sel
            nx = min(max(0, c + dx), g.width - sw)
            ny = min(max(0, d + dy), g.height - sh)
            self.sel = (i, nx, ny, sw, sh)
        else:
            px = min(max(0, c + dx), g.width)
            py = min(max(0, d + dy), g.height)
            self.sel = (i, min(a, px), min(b, py), abs(px - a), abs(py - b))
        self.areas[i].queue_draw()

    def drag_end(self, i, dx, dy):
        if not self.drag:
            return
        kind = self.drag[0]
        self.drag = None
        if self.sel and (self.sel[3] < 4 or self.sel[4] < 4):
            self.sel = None
            self.refresh_tools()
            return
        self.refresh_tools()
        if kind == 'new' and self.kind in ('bild', 'text'):
            self.confirm()

    def on_key(self, ctrl, keyval, code, state):
        if keyval == Gdk.KEY_Escape:
            self.cancel()
            return True
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.confirm()
            return True
        return False

    # ----- Abschluss
    def confirm(self):
        if self.finished:
            return
        if self.area == 'fenster':
            self.finished = True
            self.close()
            GLib.timeout_add(150, lambda: (self.on_done({'fenster': True, 'timer': self.timer}, None), False)[1])
            return
        if not self.sel and self.area == 'bildschirm':
            g = self.mons[0].get_geometry()
            self.sel = (0, 0, 0, g.width, g.height)
        if not self.sel:
            return
        self.finished = True
        i, x, y, w, h = self.sel
        g = self.mons[i].get_geometry()
        res = {'kind': self.kind, 'timer': self.timer, 'rect': (x, y, w, h), 'mon': (g.x, g.y, g.width, g.height),
               'pixels': (int((g.x - self.bx + x) * self.k), int((g.y - self.by + y) * self.k),
                          max(1, int(w * self.k)), max(1, int(h * self.k)))}
        self.on_done(res, self)

    def cancel(self):
        if not self.finished:
            self.finished = True
            self.on_done(None, self)
        self.close()

    def close(self):
        for w in self.wins:
            w.destroy()
        self.wins = []

    def busy(self, text):
        for h in self.hints:
            h.set_label(text)
        for p in self.pills:
            p.set_visible(False)


def crop_png(src, pixels, dest):
    pb = GdkPixbuf.Pixbuf.new_from_file(src)
    x, y, w, h = pixels
    x, y = max(0, min(x, pb.get_width() - 1)), max(0, min(y, pb.get_height() - 1))
    w, h = max(1, min(w, pb.get_width() - x)), max(1, min(h, pb.get_height() - y))
    pb.new_subpixbuf(x, y, w, h).savev(dest, 'png', [], [])
    return dest
