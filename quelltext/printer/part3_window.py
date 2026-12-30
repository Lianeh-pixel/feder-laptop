

# ================================================================ Fenster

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
    def __init__(self, app, open_file=None):
        super().__init__(application=app, title='Printer', default_width=1000, default_height=720)
        global SCALE
        mons = Gdk.Display.get_default().get_monitors()
        SCALE = max([2] + [mons.get_item(i).get_scale_factor() for i in range(mons.get_n_items())])
        self.set_size_request(960, 700)
        self.add_css_class('printer')
        self.conf = load_conf()
        self.printers = []        # eingerichtete Drucker
        self.cur = None           # Standard-Drucker mit Status
        self.scanner_list = None  # None = noch nicht gesucht
        self.page = None
        self.loading = False
        self.scan_proc = []
        self.scan_pages = []      # (png, dpi)
        self.scan_tmp = tempfile.mkdtemp(prefix='printer-scan-')
        self.watch_job = None

        frame = Gtk.Overlay()
        frame.add_css_class('frame')
        frame.set_overflow(Gtk.Overflow.HIDDEN)
        bg = Gtk.DrawingArea(hexpand=True, vexpand=True)
        bg.set_draw_func(draw_background)
        frame.set_child(bg)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=200)
        frame.add_overlay(ZoomBin(self.stack, 1000, 720))
        head = Gtk.Box(spacing=6, halign=Gtk.Align.START, valign=Gtk.Align.START, margin_top=18, margin_start=31)
        self.back = Gtk.Button(tooltip_text='Zurück')
        self.back.set_child(icon('back', 'text', 18))
        self.back.add_css_class('flat-icon')
        self.back.connect('clicked', lambda *_: self.back_target and self.back_target())
        head.append(self.back)
        self.appname = label('Printer', 'appname')
        head.append(self.appname)
        frame.add_overlay(head)
        close = Gtk.Button(tooltip_text='Schließen', halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=18, margin_end=18)
        close.set_child(icon('close', 'text', 18))
        close.add_css_class('flat-icon')
        close.connect('clicked', lambda *_: self.close())
        frame.add_overlay(close)
        self.set_content(Gtk.WindowHandle(child=frame))
        self.connect('close-request', self.on_close)
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', self.on_key)
        self.add_controller(keys)

        if TEST:
            self.printers = sample_printers()
            self.cur = self.printers[0] if self.printers else None
            self.scanner_list = [{'dev': 'airscan:e0:Laserdrucker', 'name': 'Laserdrucker'}]
            GLib.idle_add(self.test_view)
            return
        self.show_loading()
        self.refresh(then=(lambda: self.show_print(open_file)) if open_file else self.show_home)
        threading.Thread(target=self.find_scanners, daemon=True).start()
        GLib.timeout_add_seconds(6, self.poll)

    def on_close(self, *_):
        for p in self.scan_proc:
            try:
                p.terminate()
            except Exception:
                pass
        shutil.rmtree(self.scan_tmp, ignore_errors=True)
        return False

    def on_key(self, ctl, keyval, code, state):
        if keyval == Gdk.KEY_Escape and self.back.get_visible():
            self.back_target()
            return True
        if keyval in (Gdk.KEY_Left, Gdk.KEY_Right) and getattr(self, 'preview', None) and self.page == 'print':
            self.preview.clicked(None, 1, 0 if keyval == Gdk.KEY_Left else 9999, 0)
            return True
        return False

    # ---------- Daten
    def refresh(self, then=None):
        if self.loading:
            return
        self.loading = True

        def work():
            prs = cups_printers()
            perm = [p for p in prs if not p['temp']] or prs
            dflt = read_lpoptions_default()
            cur = next((p for p in perm if p['name'] == dflt), perm[0] if perm else None)
            if cur:
                printer_status(cur)
            GLib.idle_add(done, perm, cur)

        def done(perm, cur):
            self.loading = False
            self.printers, self.cur = perm, cur
            if then:
                then()
            return False
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        if self.page in ('home', 'toner') and not self.loading:
            old = self.state_key()
            self.refresh(then=lambda: self.state_key() != old and (self.show_home() if self.page == 'home' else self.show_toner()))
        return True

    def state_key(self):
        c = self.cur
        return None if not c else (c['name'], c['state'], tuple(c['reasons']), tuple((m['key'], m['level']) for m in c['markers']))

    def find_scanners(self):
        lst = scanners()
        GLib.idle_add(self.scanners_found, lst)

    def scanners_found(self, lst):
        self.scanner_list = lst
        if self.page == 'home':
            self.show_home()
        return False

    # ---------- Navigation
    def show(self, name, widget, back=None):
        old = self.stack.get_visible_child()
        self.stack.add_named(widget, None)
        self.stack.set_visible_child(widget)
        if old:
            GLib.timeout_add(260, lambda: (old.get_parent() and self.stack.remove(old), False)[1])
        self.page = name
        self.back_target = back
        self.back.set_visible(back is not None)
        self.appname.set_margin_start(0 if back else 9)
        return widget

    def centered(self, ring, title, lines, buttons=(), extra=None, top=78, title_css='h1'):
        root = Gtk.Overlay()
        col = vbox(valign=Gtk.Align.START, halign=Gtk.Align.CENTER, margin_top=top)
        if ring:
            col.append(ring)
        col.append(label(title, title_css, margin_top=30 if ring else 0))
        for i, l in enumerate(lines):
            s = label(l, 'lead', wrap=True, margin_top=8 if i == 0 else 0)
            s.set_max_width_chars(64)
            col.append(s)
        if extra:
            col.append(extra)
        root.set_child(col)
        if buttons:
            root.add_overlay(self.button_row(buttons))
        return root

    def button_row(self, buttons, halign=Gtk.Align.CENTER, margin_end=0):
        row = Gtk.Box(spacing=14, halign=halign, valign=Gtk.Align.END, margin_bottom=46, margin_end=margin_end)
        for b in buttons:
            row.append(b)
        return row

    def show_loading(self):
        self.show('loading', self.centered(Ring(pct=None, spin=True, child=printer_picture()), 'Einen Moment', ['Printer fragt deine Drucker']))

    def toast(self, text, body=None):
        d = Adw.AlertDialog(heading=text, body=body or '')
        d.add_response('ok', 'OK')
        d.present(self)

    def failed(self, code, out=''):
        if code and code not in (126, 127):
            last = out.strip().splitlines()[-1] if out and out.strip() else ''
            self.toast('Hat nicht geklappt', last)

    # ---------- 1 · Startseite (mit Zuständen: kein Drucker, aus, Problem)
    def tile(self, glyph_widget, name, sub, cb, alert=False, strong=False):
        b = Gtk.Button()
        b.add_css_class('tile')
        b.set_size_request(148, -1)
        box = vbox()
        glyph_widget.set_halign(Gtk.Align.CENTER)
        box.append(glyph_widget)
        box.append(label(name, 'fname', margin_top=12))
        box.append(label(sub, 'small' + (' strong' if strong else '') + (' alert' if alert else ''), margin_top=3))
        b.set_child(box)
        b.connect('clicked', lambda *_: cb())
        return b

    def show_home(self):
        c = self.cur
        warn = self.conf.get('warn', 15)
        if not c:
            ring = Ring(pct=0, child=printer_picture(False), track=(31, 43, 45, .14))
            btn = button('Drucker verbinden', 'main', glyph='plus')
            btn.connect('clicked', lambda *_: self.show_connect(self.show_home))
            page = self.centered(ring, 'Kein Drucker verbunden', ['Verbinde einen Drucker im WLAN oder per USB.', 'Danach siehst du hier auch den Toner.'], [btn])
            return self.show('home', page)
        name = c['info']
        tiles = Gtk.Box(halign=Gtk.Align.CENTER, spacing=4, margin_top=48)
        njobs = len(jobs()) if not TEST else (1 if TEST == 'aus' else 0)
        online = c['state'] != 'offline'
        if c['problem']:
            title, hint, glyph = c['problem']
            ring = Ring(pct=100, colors=(R, '#D46A84'), child=icon(glyph, R, 64, 1.5))
            b1 = button('Auftrag abbrechen', 'second', 240)
            b1.connect('clicked', lambda *_: self.cancel_all())
            b2 = button('Weiter drucken', 'main', 240)
            b2.connect('clicked', lambda *_: self.resume())
            lines = [hint, 'Der Auftrag geht danach von allein weiter.' if njobs else '']
            page = self.centered(ring, title, [l for l in lines if l], [b1, b2] if njobs or c['state'] == 'stopped' else [])
            return self.show('home', page)
        tiles.append(self.tile(icon('file', P, 26), 'Drucken', 'Datei wählen' if online else 'Als PDF möglich', self.pick_file))
        if online and self.scanner_list:
            tiles.append(self.tile(icon('scan', P, 26), 'Scannen', 'Dokument, Foto', lambda: self.show_scan()))
        toner = [m for m in c['markers'] if m['kind'] == 'toner' and m['level'] >= 0]
        low_name = None
        if online and toner:
            black = next((m for m in toner if m['key'] == 'black'), None)
            colors = [m for m in toner if m['key'] != 'black']
            if black:
                tiles.append(self.tile(drop_icon(black['level'], False), 'Toner Schwarz', f'{black["level"]} %', self.show_toner,
                                       alert=black['level'] <= warn, strong=True))
                if black['level'] <= warn:
                    low_name = 'Schwarz'
            if colors:
                lo = min(colors, key=lambda m: m['level'])
                tiles.append(self.tile(drop_icon(lo['level'], True), 'Toner Farbe',
                                       f'{lo["name"]} {lo["level"]} %' if lo['level'] <= warn else f'{lo["level"]} %',
                                       self.show_toner, alert=lo['level'] <= warn, strong=True))
                if lo['level'] <= warn:
                    low_name = low_name or lo['name']
        tiles.append(self.tile(icon('list', P, 26), 'Aufträge', f'{njobs} wartet' if njobs == 1 else f'{njobs} warten' if njobs else 'Keine offen', self.show_jobs))
        tiles.append(self.tile(icon('printer', P, 26), 'Drucker', f'{len(self.printers)} eingerichtet', lambda: self.show_printers()))
        if online:
            busy = c['state'] == 'printing'
            ring = Ring(pct=None if busy else 100, spin=busy, colors=(P, '#B07D1A'), child=printer_picture())
            title = 'Druckt gerade' if busy else 'Bereit'
            sub = ' · '.join(x for x in (name, c['conn'], f'{low_name} bald leer' if low_name else '') if x)
            lines = [sub]
        else:
            ring = Ring(pct=0, child=printer_picture(False), track=(31, 43, 45, .14))
            title = f'{name} ist aus'
            lines = ['Schalte ihn ein, dann verbindet sich Printer von allein.']
        page = self.centered(ring, title, lines, extra=tiles)
        self.show('home', page)

    def cancel_all(self):
        code, out = run(['cancel', '-a', self.cur['name']]) if not TEST else (0, '')
        self.refresh(then=self.show_home)

    def resume(self):
        if TEST:
            return
        code, out = helper('resume', self.cur['name'])
        self.failed(code, out)
        self.refresh(then=self.show_home)

    # ---------- 2 · Drucker verbinden
    def show_connect(self, back):
        self.connect_back = back
        self.found = None
        self.sel = None
        self.render_connect()
        if not TEST:
            threading.Thread(target=self.search, daemon=True).start()

    def search(self):
        net = discover_network()
        usb = discover_usb()
        known = {p.get('uri') for p in self.printers}
        net = [d for d in net if d['uri'] not in known]
        GLib.idle_add(self.searched, net, usb)

    def searched(self, net, usb):
        if self.page != 'connect':
            return False
        self.found = (net, usb)
        if self.sel is None and net:
            self.sel = 0
        self.render_connect()
        GLib.timeout_add_seconds(12, lambda: self.page == 'connect' and threading.Thread(target=self.search, daemon=True).start() and False)
        return False

    def render_connect(self):
        if TEST:
            self.found = ([{'name': 'Laserdrucker', 'uri': 'ipp://x', 'scan': True, 'everywhere': True},
                           {'name': 'Wohnzimmer-Drucker', 'uri': 'ipp://y', 'scan': False, 'everywhere': True}], [])
            self.sel = 0
        col = vbox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=104)
        col.set_size_request(520, -1)
        col.append(label('Drucker verbinden', 'h1'))
        col.append(label('Schalte den Drucker ein. Printer sucht im WLAN und am USB-Kabel.', 'lead', wrap=True, margin_top=8))
        rows = vbox(margin_top=30)
        items = []
        if self.found is None:
            rows.append(label('Suche …', 'small', margin_top=20))
        else:
            net, usb = self.found
            for i, d in enumerate(net):
                items.append(('net', d))
            for d in usb:
                items.append(('usb', d))
            for i, (kind, d) in enumerate(items):
                b = Gtk.Button()
                b.add_css_class('rowbtn')
                r = hbox(20)
                r.set_size_request(-1, 64)
                r.append(icon('wifi' if kind == 'net' else 'usb', P if self.sel == i else 'muted', 24))
                tx = vbox(2, hexpand=True, valign=Gtk.Align.CENTER)
                tx.append(label(d['name'], 'rowname', xalign=0, ellipsize=Pango.EllipsizeMode.END))
                det = ('WLAN · ' + ('druckt und scannt' if d.get('scan') else 'nur drucken')) if kind == 'net' else 'USB-Kabel'
                tx.append(label(det, 'small', xalign=0))
                r.append(tx)
                dot = Gtk.DrawingArea(valign=Gtk.Align.CENTER)
                dot.set_size_request(22, 22)
                on = self.sel == i
                dot.set_draw_func(lambda a, cr, w, h, on=on: (cr.arc(11, 11, 10, 0, 7), cr.set_source_rgb(*hexrgb('#1F8F94')) if on else cr.set_source_rgb(*hexrgb('#C5D0CF')),
                                                              cr.fill() if on else (cr.set_line_width(1.5), cr.stroke()), on and (cr.set_source_rgb(1, 1, 1), cr.set_line_width(2.2),
                                                              cr.move_to(6.5, 11.5), cr.line_to(9.5, 14.5), cr.line_to(15.5, 8), cr.stroke())))
                r.append(dot)
                b.set_child(r)
                b.connect('clicked', lambda *_x, i=i: (setattr(self, 'sel', i), self.render_connect()))
                rows.append(b)
            if not usb:
                r = hbox(20, margin_start=10)
                r.set_size_request(-1, 64)
                r.append(icon('usb', 'muted', 24))
                tx = vbox(2, valign=Gtk.Align.CENTER)
                tx.append(label('Kein Drucker am USB-Kabel', 'rowname', xalign=0))
                tx.append(label('Kabel einstecken, dann wird neu gesucht', 'small', xalign=0))
                r.append(tx)
                rows.append(r)
            if not net:
                rows.prepend(label('Im WLAN noch nichts gefunden. Ist der Drucker im selben WLAN?', 'small', wrap=True, margin_bottom=10))
        col.append(rows)
        col.append(label('Treiber braucht es nicht, wenn der Drucker IPP Everywhere kann (fast alle neueren).', 'note', wrap=True, margin_top=18))
        root = Gtk.Overlay()
        root.set_child(col)
        btn = button('Verbinden', 'main')
        btn.set_sensitive(self.sel is not None and self.sel < len(items))
        btn.connect('clicked', lambda *_: self.do_connect(items[self.sel]))
        root.add_overlay(self.button_row([btn]))
        self.show('connect', root, back=self.connect_back)

    def do_connect(self, item):
        kind, d = item
        page = self.centered(Ring(pct=None, spin=True, child=printer_picture()), 'Wird verbunden …', [d['name']])
        self.show('connecting', page)

        def work():
            if kind == 'net':
                code, out = helper('add', safe_name(d['name']), d['uri'])
            else:
                code, out = helper('add-usb', safe_name(d['name']))
            if code == 0 and not read_lpoptions_default():
                set_default(safe_name(d['name']))
            GLib.idle_add(done, code, out)

        def done(code, out):
            if code == 0:
                self.refresh(then=self.show_home)
            else:
                self.render_connect()
                if code not in (126, 127):
                    msg = out.strip().splitlines()[-1] if out.strip() else ''
                    self.toast('Verbinden hat nicht geklappt', msg)
            return False
        threading.Thread(target=work, daemon=True).start()

    # ---------- 10 · Drucker (Liste)
    def show_printers(self):
        col = vbox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=96)
        col.set_size_request(540, -1)
        col.append(label('Drucker', 'h1'))
        col.append(label('Printer zeigt immer den Standard-Drucker', 'lead', margin_top=8))
        rows = vbox(margin_top=26)
        dflt = self.cur['name'] if self.cur else None
        for p in self.printers:
            std = p['name'] == dflt
            st = p if std else p
            r = hbox(20)
            r.set_size_request(-1, 66)
            known = 'state' in p
            off = known and p['state'] == 'offline'
            if off:
                r.add_css_class('dim')
            r.append(icon('usb' if connection_of(p.get('uri')) == 'USB' else 'wifi', 'muted' if off else P, 24))
            tx = vbox(2, hexpand=True, valign=Gtk.Align.CENTER)
            nm = hbox(10)
            nm.append(label(p['info'], 'rowname', xalign=0))
            if std:
                b = label('Standard', 'badge')
                b.set_valign(Gtk.Align.CENTER)
                nm.append(b)
            tx.append(nm)
            state = '' if not known else ('nicht verbunden' if off else 'Problem: ' + p['problem'][0] if p.get('problem') else 'druckt' if p['state'] == 'printing' else 'bereit')
            tx.append(label(' · '.join(x for x in (connection_of(p.get('uri')), state) if x), 'small', xalign=0))
            r.append(tx)
            if std and known and not off and p['markers']:
                toner = [m for m in p['markers'] if m['kind'] == 'toner' and m['level'] >= 0]
                dr = hbox(10, valign=Gtk.Align.CENTER)
                bl = next((m for m in toner if m['key'] == 'black'), None)
                co = [m for m in toner if m['key'] != 'black']
                if bl:
                    dr.append(drop_icon(bl['level'], False, 22))
                if co:
                    dr.append(drop_icon(min(m['level'] for m in co), True, 22))
                r.append(dr)
            elif not std:
                lb = Gtk.Button(label='Als Standard', valign=Gtk.Align.CENTER)
                lb.add_css_class('link')
                lb.connect('clicked', lambda *_x, n=p['name']: self.make_default(n))
                r.append(lb)
            self.attach_menu(r, p, std)
            rows.append(r)
        r = hbox(20)
        r.set_size_request(-1, 66)
        r.append(icon('file', R, 24))
        tx = vbox(2, valign=Gtk.Align.CENTER)
        tx.append(label('Als PDF drucken', 'rowname', xalign=0))
        tx.append(label('Immer da, speichert eine Datei', 'small', xalign=0))
        r.append(tx)
        rows.append(r)
        col.append(rows)
        col.append(label('Rechtsklick auf einen Drucker zum Entfernen', 'note', margin_top=14))
        root = Gtk.Overlay()
        root.set_child(col)
        btn = button('Drucker hinzufügen', 'main', glyph='plus')
        btn.connect('clicked', lambda *_: self.show_connect(self.show_printers))
        root.add_overlay(self.button_row([btn]))
        self.show('printers', root, back=self.show_home)
        if not TEST:
            def work():
                for p in self.printers:
                    if 'state' not in p:
                        printer_status(p)
                GLib.idle_add(lambda: self.page == 'printers' and self.show_printers() and False)
            if any('state' not in p for p in self.printers):
                threading.Thread(target=work, daemon=True).start()

    def attach_menu(self, row, p, std):
        pop = Gtk.Popover(has_arrow=False)
        pop.add_css_class('choices')
        col = vbox(2)
        for text, glyph, color, cb in (('Als Standard', 'star', P, lambda: self.make_default(p['name'])),
                                       ('Entfernen', 'trash', R, lambda: self.remove_printer(p))):
            if text == 'Als Standard' and std:
                continue
            b = Gtk.Button()
            b.add_css_class('choice')
            rr = hbox(12)
            rr.append(icon(glyph, color, 20))
            rr.append(label(text, 'optname', xalign=0))
            b.set_child(rr)
            b.connect('clicked', lambda *_x, cb=cb: (pop.popdown(), cb()))
            col.append(b)
        pop.set_child(col)
        pop.set_parent(row)
        g = Gtk.GestureClick(button=3)
        g.connect('pressed', lambda *_: pop.popup())
        row.add_controller(g)

    def make_default(self, name):
        if not TEST:
            set_default(name)
        self.refresh(then=self.show_printers)

    def remove_printer(self, p):
        d = Adw.AlertDialog(heading=f'„{p["info"]}“ entfernen?', body='Du kannst ihn jederzeit wieder hinzufügen.')
        d.add_response('no', 'Abbrechen')
        d.add_response('yes', 'Entfernen')
        d.set_response_appearance('yes', Adw.ResponseAppearance.DESTRUCTIVE)

        def answered(dlg, res):
            if res == 'yes':
                code, out = helper('remove', p['name'])
                self.failed(code, out)
                self.refresh(then=self.show_printers)
        d.connect('response', answered)
        d.present(self)

    # ---------- 3 · Toner
    def show_toner(self):
        c = self.cur
        if not c:
            return self.show_home()
        warn = self.conf.get('warn', 15)
        toner = [m for m in c['markers'] if m['kind'] == 'toner' and m['level'] >= 0]
        drum = next((m for m in c['markers'] if m['kind'] == 'drum' and m['level'] >= 0), None)
        black = next((m for m in toner if m['key'] == 'black'), None)
        colors = [m for m in toner if m['key'] != 'black']
        low = [m['name'] for m in toner if m['level'] <= warn]
        sub = (', '.join(low) + (' ist' if len(low) == 1 else ' sind') + ' bald leer') if low else 'Alles gut gefüllt'
        if low and black and black['level'] > 50 and 'Schwarz' not in low:
            sub += ', Schwarz reicht noch lange'
        root = vbox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=96)
        root.append(label('Toner', 'h1'))
        root.append(label(sub, 'lead', margin_top=8))
        cols = hbox(90, halign=Gtk.Align.CENTER, margin_top=40)
        if black:
            left = vbox(halign=Gtk.Align.CENTER)
            left.append(label('SCHWARZWEISS', 'sec'))
            inner = vbox(valign=Gtk.Align.CENTER)
            num = hbox(0, halign=Gtk.Align.CENTER)
            num.append(label(str(black['level']), 'pct'))
            pc = label('%', 'pctsign', valign=Gtk.Align.END, margin_bottom=12)
            num.append(pc)
            inner.append(num)
            inner.append(label('Schwarz', 'small'))
            left.append(Ring(size=200, pct=black['level'], colors=(K, '#46575A'), child=inner))
            left.get_last_child().set_margin_top(18)
            cols.append(left)
        if colors:
            right = vbox(valign=Gtk.Align.START)
            right.append(label('FARBE', 'sec', xalign=0, margin_bottom=8))
            hexes = {'cyan': P, 'magenta': R, 'yellow': O}
            for m in colors:
                top = hbox()
                top.append(label(m['name'], 'rowname', xalign=0, hexpand=True))
                top.append(label(f'{m["level"]} %', 'small strong' + (' alert' if m['level'] <= warn else '')))
                right.append(top)
                bar = Bar(m['level'], hexes.get(m['key'], P))
                bar.set_margin_top(9)
                bar.set_margin_bottom(20)
                right.append(bar)
            cols.append(right)
        if not toner:
            cols.append(label('Dieser Drucker meldet keinen Tonerstand.', 'lead'))
        root.append(cols)
        foot = hbox(56, halign=Gtk.Align.CENTER, margin_top=50)
        if drum:
            d = hbox(16)
            d.append(label('Trommel', 'rowname'))
            d.append(label(f'{drum["level"]} %', 'small strong'))
            foot.append(d)
        imp = c.get('attrs', {}).get('printer-impressions-completed')
        if imp and imp.isdigit():
            d = hbox(16)
            d.append(label('Gedruckt', 'rowname'))
            d.append(label(f'{int(imp):,} Seiten'.replace(',', '.'), 'small'))
            foot.append(d)
        d = hbox(16)
        d.append(label('Warnen ab', 'rowname'))

        def set_warn(v):
            self.conf['warn'] = int(v.split()[0])
            save_conf(self.conf)
        d.append(seg(['10 %', '15 %', '25 %'], f'{warn} %', set_warn))
        foot.append(d)
        root.append(foot)
        self.show('toner', root, back=self.show_home)

    # ---------- Aufträge
    def show_jobs(self):
        lst = jobs() if not TEST else [{'id': 'L-12', 'printer': 'Laserdrucker', 'title': 'Rechnung_2026-12-25.pdf', 'active': False}]
        col = vbox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=96)
        col.set_size_request(520, -1)
        col.append(label('Aufträge', 'h1'))
        col.append(label(f'{len(lst)} offen' if lst else 'Keine offenen Aufträge', 'lead', margin_top=8))
        rows = vbox(margin_top=26)
        names = {p['name']: p['info'] for p in self.printers}
        for j in lst:
            r = hbox(20)
            r.set_size_request(-1, 62)
            r.append(icon('file', P if j['active'] else 'muted', 24))
            tx = vbox(2, hexpand=True, valign=Gtk.Align.CENTER)
            tx.append(label(j['title'], 'rowname', xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE))
            tx.append(label(('Druckt gerade' if j['active'] else 'Wartet') + ' · ' + names.get(j['printer'], j['printer']), 'small', xalign=0))
            r.append(tx)
            b = Gtk.Button(label='Abbrechen', valign=Gtk.Align.CENTER)
            b.add_css_class('link')
            b.connect('clicked', lambda *_x, jid=j['id']: (cancel_job(jid), self.show_jobs()))
            r.append(b)
            rows.append(r)
        col.append(rows)
        self.show('jobs', col, back=self.show_home)
        if lst and not TEST:
            GLib.timeout_add_seconds(5, lambda: self.page == 'jobs' and self.show_jobs() and False)
