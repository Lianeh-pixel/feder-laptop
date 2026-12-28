

# ---------------------------------------------------------------- Assistant-Oberfläche

GLYPHS.update({
    'system': '<rect x="3.5" y="4.5" width="17" height="11.5" rx="2"/><path d="M8.5 19.5h7M12 16v3.5"/>',
    'apps': '<rect x="4" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.8"/>'
            '<rect x="4" y="13.5" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.8"/>',
    'brush': '<path d="M14 4l6 6-8 8-6-6z"/><path d="M6 12c-2 1-2 4-3 7 3-1 6-1 7-3"/>',
    'face': '<path d="M4 8V6a2 2 0 0 1 2-2h2M16 4h2a2 2 0 0 1 2 2v2M20 16v2a2 2 0 0 1-2 2h-2M8 20H6a2 2 0 0 1-2-2v-2"/>'
            '<path d="M9 9.5v1M15 9.5v1M12 10v3h-1M9.5 15.5c1.5 1.2 3.5 1.2 5 0"/>',
    'lock': '<rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5M12 14.5v2.5"/>',
    'keyboard': '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M6 10h.01M9.5 10h.01M13 10h.01M16.5 10h.01M7.5 14h9"/>',
    'plug': '<path d="M9 3v5M15 3v5M6.5 8h11v3a5.5 5.5 0 0 1-11 0zM12 16.5V21"/>',
    'search': '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4 4"/>',
    'pointer': '<path d="M6 3.5v15l4-3.8 2.6 5.6 2.3-1-2.6-5.6h5.6z"/>',
    'star': '<path d="M12 4l2.4 4.9 5.4.8-3.9 3.8.9 5.4-4.8-2.5-4.8 2.5.9-5.4-3.9-3.8 5.4-.8z"/>',
    'feather': '<path d="M20 4C12 4 6 9 6 17v3"/><path d="M6 17c6 0 11-3 12-9"/><path d="M10 13h5"/>',
})
AUTH_CSS = '''
.authshade { background-color: rgba(31, 43, 45, 0.28); border-radius: 22px; }
.authcard { background-color: #F7F9F8; border-radius: 28px; padding: 34px 40px 32px 40px;
  box-shadow: 0 18px 50px rgba(31, 43, 45, 0.22); }
.authtitle { font-size: 22px; font-weight: 650; letter-spacing: -0.3px; }
'''

CAT_ICON = {'System': ('system', PETROL), 'Anmeldung': ('finger', GREEN), 'Anwendungen': ('apps', OCHER),
            'Cloud': ('cloud', PETROL), 'Design': ('brush', GREEN)}

CSS = CSS + AUTH_CSS.encode() + b'''
.tabs { background-color: rgba(255,255,255,.55); border-radius: 999px; padding: 5px; }
button.tab { background: none; box-shadow: none; border-radius: 999px; min-height: 38px; padding: 0 18px;
  font-size: 15px; font-weight: 500; color: #46575A; }
button.tab:hover { background-color: rgba(255,255,255,.5); }
button.tab:checked { background-color: #FFFFFF; color: #1F2B2D; font-weight: 600; box-shadow: 0 2px 8px rgba(31,43,45,.08); }
.count { font-size: 12px; font-weight: 600; color: #17777C; background-color: rgba(23,119,124,.12); border-radius: 10px; padding: 1px 7px; }
.srow { min-height: 46px; border-radius: 14px; padding: 0 14px; }
.srow:hover { background-color: rgba(255,255,255,.75); }
.shd { font-size: 13px; font-weight: 600; letter-spacing: 1px; color: #5D6D6E; }
.chip { font-size: 12px; font-weight: 600; color: #17777C; background-color: rgba(23,119,124,.10); border-radius: 12px; padding: 3px 10px; }
button.pill.start { background: rgba(31,43,45,.11); color: #1F2B2D; }
button.pill.start:hover { background: rgba(31,43,45,.17); }
button.openlink { background: none; box-shadow: none; color: #17777C; font-size: 14px; font-weight: 600; padding: 6px 12px; min-height: 0; border-radius: 999px; }
button.openlink:hover { background-color: rgba(23,119,124,.08); }
.muted { color: #5D6D6E; font-size: 14px; }
.tag { font-size: 13px; font-weight: 600; color: #B07D1A; letter-spacing: .5px; }
button.card { background-color: rgba(255,255,255,.72); border-radius: 20px; box-shadow: none; border: none; padding: 14px; }
button.card:hover { background-color: rgba(255,255,255,.9); }
button.card.sel { box-shadow: inset 0 0 0 2.5px #17777C; }
.cardname { font-size: 15px; font-weight: 500; }
.cardsub { font-size: 13px; color: #5D6D6E; }
entry.search { background-color: rgba(255,255,255,.75); border-radius: 999px; min-height: 46px; padding: 0 18px; font-size: 15px;
  box-shadow: none; border: none; outline: none; }
button.chipbtn { background-color: rgba(23,119,124,.10); color: #17777C; border-radius: 999px; min-height: 46px; padding: 0 20px;
  font-size: 14px; font-weight: 600; box-shadow: none; }
.numdot { background-color: rgba(23,119,124,.12); color: #17777C; border-radius: 999px; font-weight: 650; min-width: 36px; min-height: 36px; }
.bignum { font-size: 54px; font-weight: 650; letter-spacing: -1.6px; }
.bignum-sub { font-size: 14px; font-weight: 500; color: #5D6D6E; }
tooltip { background-color: #FFFFFF; color: #1F2B2D; border-radius: 14px; padding: 4px 6px; box-shadow: 0 10px 30px rgba(31,43,45,.16); }
tooltip label { color: #1F2B2D; font-size: 14px; }
'''


def plural(n, one, many):
    return f'{n} {one if n == 1 else many}'


# Vorschau der vier Mauszeiger (weiß mit Schatten, wie die echten Themen)
CURSOR_SVG = {
    'Punkt': '<circle cx="10" cy="14" r="5"/><circle cx="30" cy="14" r="7.5" fill="none" stroke="#fff" stroke-width="2.6"/>'
             '<circle cx="30" cy="14" r="3"/><rect x="46" y="5" width="3" height="18" rx="1.5"/>',
    'Tropfen': '<path d="M3 3c8 2 15 6.5 15 12.5a6.5 6.5 0 0 1-11.4 4.2C4.2 16 3.3 9.5 3 3z"/>'
               '<path d="M27 13V6.5a1.8 1.8 0 0 1 3.6 0V12a1.8 1.8 0 0 1 3.6 0v1.5a1.8 1.8 0 0 1 3.6 0v6c0 3.5-2.5 6-6 6h-.6c-2.2 0-3.6-.8-4.8-2.6L23.6 19a1.7 1.7 0 0 1 2.7-2z"/>'
               '<rect x="46" y="5" width="3" height="18" rx="1.5"/>',
    'Zeiger': '<path d="M4.5 3.2c-.8-.5-1.8 0-1.8 1v15.6c0 1 1.2 1.4 1.9.7l4.3-4.4 6.6-.6c1-.1 1.3-1.2.6-1.8z"/>'
              '<path d="M27 13V6.5a1.8 1.8 0 0 1 3.6 0V12a1.8 1.8 0 0 1 3.6 0v1.5a1.8 1.8 0 0 1 3.6 0v6c0 3.5-2.5 6-6 6h-.6c-2.2 0-3.6-.8-4.8-2.6L23.6 19a1.7 1.7 0 0 1 2.7-2z"/>'
              '<rect x="46" y="5" width="3" height="18" rx="1.5"/>',
    'Pfeil': '<path d="M4.2 3.4c-.8-.5-1.7 0-1.7.9v15.6c0 .9 1.1 1.4 1.8.8l3.6-3.6 2.8 6c.3.6 1 .9 1.6.6l1.5-.7c.6-.3.9-1 .6-1.6l-2.8-5.9 5.2-.4c.9-.1 1.3-1.2.6-1.8z"/>'
             '<path d="M27 13V6.5a1.8 1.8 0 0 1 3.6 0V12a1.8 1.8 0 0 1 3.6 0v1.5a1.8 1.8 0 0 1 3.6 0v6c0 3.5-2.5 6-6 6h-.6c-2.2 0-3.6-.8-4.8-2.6L23.6 19a1.7 1.7 0 0 1 2.7-2z"/>'
             '<rect x="46" y="5" width="3" height="18" rx="1.5"/>',
}


def cursor_pixbuf(name, px):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{60 * px}" height="{30 * px}" viewBox="-3 -2 58 30">'
           '<defs><filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="1.2" stdDeviation="1.1" '
           'flood-color="#000" flood-opacity=".5"/></filter></defs>'
           f'<g fill="#fff" filter="url(#s)">{CURSOR_SVG.get(name, CURSOR_SVG["Zeiger"])}</g></svg>')
    loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.write(svg.encode())
    loader.close()
    return loader.get_pixbuf()


class CursorSize(Gtk.DrawingArea):
    """Vorschau des gewählten Zeigers in echter Größe (Höhe der Zeichnung = Zeigergröße in Pixeln)."""
    def __init__(self, h=110):
        super().__init__(content_width=2 * h, content_height=h, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.name, self.size, self.pb = 'Zeiger', 48, None
        self.set_draw_func(self.draw)

    def show(self, name, size):
        self.name, self.size = name, size
        self.pb = cursor_pixbuf(name, 4 * SCALE)
        self.queue_draw()

    def draw(self, _a, cr, w, h):
        if not self.pb:
            return
        th = self.size * 30 / 26  # Zeichnung 30 Einheiten hoch, der Zeiger selbst etwa 26
        tw = th * 2
        cr.translate((w - tw) / 2, (h - th) / 2)
        cr.scale(tw / self.pb.get_width(), th / self.pb.get_height())
        Gdk.cairo_set_source_pixbuf(cr, self.pb, 0, 0)
        cr.paint()


def cursor_preview(name):
    px = 2 * SCALE
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{60 * px}" height="{30 * px}" viewBox="-3 -2 58 30">'
           '<defs><filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="1.2" stdDeviation="1.1" '
           'flood-color="#000" flood-opacity=".5"/></filter></defs>'
           f'<g fill="#fff" filter="url(#s)">{CURSOR_SVG.get(name, CURSOR_SVG["Zeiger"])}</g></svg>')
    loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
    loader.write(svg.encode())
    loader.close()
    pb = loader.get_pixbuf()
    area = Gtk.DrawingArea(content_width=120, content_height=60, halign=Gtk.Align.CENTER)

    def draw(_a, cr, w, h):
        cr.scale(120 / pb.get_width(), 60 / pb.get_height())
        Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
        cr.paint()
    area.set_draw_func(draw)
    return area


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Assistant', default_width=W, default_height=H)
        if TEST and os.environ.get('FA_WINSIZE'):  # nur für Entwurfsbilder: große Fläche
            ww, hh = (int(v) for v in os.environ['FA_WINSIZE'].split('x'))
            self.set_default_size(ww, hh)
        global SCALE
        mons = Gdk.Display.get_default().get_monitors()
        SCALE = max([2] + [mons.get_item(i).get_scale_factor() for i in range(mons.get_n_items())])
        self.set_size_request(900, 660)
        self.add_css_class('feder')
        self.steps = build_steps()
        self.checked = False
        self.busy = False
        self.tab = 'System'
        self.cancel = False
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=200)
        overlay = Gtk.Overlay(child=self.stack)
        self.overlay = overlay
        # Minimieren + Schließen: eigene Knöpfe, damit Minimieren nicht von GNOMEs Titelleisten-Einstellung abhängt.
        # Sie liegen immer ganz oben (auch über der Passwortkarte); Arbeit läuft beim Minimieren weiter.
        self.winbtns = Gtk.Box(spacing=6, halign=Gtk.Align.END, valign=Gtk.Align.START, margin_end=24, margin_top=22)
        mini = Gtk.Button(tooltip_text='Minimieren (Strg+M)')
        mini.set_child(icon('minimize', TEXT, 18))
        mini.add_css_class('flatglyph')
        mini.connect('clicked', lambda *_: self.minimize())
        close = Gtk.Button(tooltip_text='Fenster schließen')
        close.set_child(icon('close', TEXT, 18))
        close.add_css_class('flatglyph')
        close.connect('clicked', lambda *_: self.close())
        self.winbtns.append(mini)
        self.winbtns.append(close)
        overlay.add_overlay(self.winbtns)
        self.hint_layer = Gtk.Fixed(can_target=False)  # Hinweise beim Drüberfahren
        overlay.add_overlay(self.hint_layer)
        keys = Gtk.ShortcutController(scope=Gtk.ShortcutScope.GLOBAL)
        keys.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string('<Control>m'),
                                       action=Gtk.CallbackAction.new(lambda *_: (self.minimize(), True)[1])))
        keys.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string('<Control>f'),
                                       action=Gtk.CallbackAction.new(lambda *_: (self.search_focus(), True)[1])))
        self.add_controller(keys)
        self.set_content(Gtk.WindowHandle(child=overlay))
        self.connect('notify::is-active', self.on_active)
        self.build_home()
        self.refresh()
        self.start_askpass_server()
        AUTH_UI['begin'] = lambda sess: GLib.idle_add(self.auth_begin, sess)
        AUTH_UI['end'] = lambda sess: GLib.idle_add(self.auth_end, sess)
        AUTH_UI['line'] = lambda line: GLib.idle_add(self.auth_line, line)

    # ---------- Bestätigung im eigenen Fenster (sudo → askpass → hier)
    def start_askpass_server(self):
        import socket
        try:
            os.unlink(ASKPASS_SOCK)
        except OSError:
            pass
        try:
            srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            srv.bind(ASKPASS_SOCK)
            os.chmod(ASKPASS_SOCK, 0o600)
            srv.listen(2)
        except OSError as e:
            log(f'Passwortabfrage im Fenster nicht möglich: {e}')
            return

        def loop():
            while True:
                try:
                    conn, _ = srv.accept()
                except OSError:
                    return
                f = conn.makefile('rb')
                prompt = f.readline().decode(errors='replace').strip()
                GLib.idle_add(self.ask_inline, prompt, conn)
        threading.Thread(target=loop, daemon=True).start()

    def _auth_card(self):
        """Bestätigungs-Karte über dem ganzen Fenster (wie Control 1.7.3). Modus „bio“: Gesicht oder Finger; Modus „pw“: Passwortfeld."""
        if getattr(self, '_auth', None):
            return self._auth
        a = {}
        shade = Gtk.Box(hexpand=True, vexpand=True)
        shade.add_css_class('authshade')
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
        card.add_css_class('authcard')
        card.set_size_request(460, -1)
        ring = Ring(112)
        ring.set_halign(Gtk.Align.CENTER)
        bio = Gtk.Box(spacing=14, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        bio.append(icon('camera', TEXT, 34))
        bio.append(icon('finger', TEXT, 34))
        ring.add('bio', bio)
        ring.add('key', icon('key', TEXT, 38))
        card.append(ring)
        a['title'] = label('', 'authtitle', center=True)
        a['title'].set_margin_top(20)
        card.append(a['title'])
        a['desc'] = label('', 'sub', center=True, wrap=True)
        a['desc'].set_margin_top(8)
        card.append(a['desc'])
        a['status'] = label('', 'row-detail', center=True, wrap=True)
        a['status'].set_margin_top(10)
        card.append(a['status'])
        a['entry'] = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text='Passwort', margin_top=22)
        a['entry'].add_css_class('line')
        card.append(a['entry'])
        btns = Gtk.Box(spacing=14, halign=Gtk.Align.CENTER, margin_top=28)
        a['cancel'] = button('Abbrechen', 'second', lambda: self._auth_answer(False), 200)
        a['ok'] = button('Bestätigen', 'main', lambda: self._auth_answer(True), 200)
        a['pwbtn'] = button('Passwort', 'main', self._auth_pw_now, 200)
        btns.append(a['cancel'])
        btns.append(a['pwbtn'])
        btns.append(a['ok'])
        card.append(btns)
        a['entry'].connect('activate', lambda *_: self._auth_answer(True))
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', lambda _c, kv, *_: (self._auth_answer(False), True)[1] if kv == Gdk.KEY_Escape else False)
        card.add_controller(keys)
        shade.append(card)
        a.update(shade=shade, ring=ring, conn=None, session=None)
        self.overlay.add_overlay(shade)
        self.overlay.remove_overlay(self.winbtns)  # Fensterknöpfe bleiben oben und bedienbar
        self.overlay.add_overlay(self.winbtns)
        self._auth = a
        return a

    def _auth_bio(self, status=''):
        a = self._auth_card()
        a['ring'].set('ok', 'bio')
        a['title'].set_label('Bitte bestätigen')
        a['desc'].set_label('Schau in die Kamera oder leg deinen Finger auf den Sensor.')
        a['desc'].set_visible(True)
        a['status'].set_label(status)
        a['status'].set_visible(bool(status))
        a['entry'].set_visible(False)
        a['ok'].set_visible(False)
        a['pwbtn'].set_visible(not status)
        self.present()

    def _auth_pw_now(self):
        """Gleich mit Passwort: Feld sofort zeigen; das Passwort geht an sudo, sobald es danach fragt (nur im Speicher)."""
        a = getattr(self, '_auth', None)
        if not a:
            return
        a['ring'].set('ok', 'key')
        a['title'].set_label('Passwort eingeben')
        a['desc'].set_visible(False)
        a['status'].set_visible(False)
        a['pwbtn'].set_visible(False)
        a['entry'].set_visible(True)
        a['ok'].set_visible(True)
        a['early'] = True
        a['entry'].grab_focus()

    def auth_begin(self, session):
        a = self._auth_card()
        a['session'] = session
        self._auth_bio()

    def auth_end(self, session):
        a = getattr(self, '_auth', None)
        if a and a.get('session') is session and not a.get('conn'):
            self._auth_close()

    def auth_line(self, line):
        a = getattr(self, '_auth', None)
        if not a or a.get('conn'):
            return
        low = line.lower()
        if 'identified face' in low or ('fingerprint' in low and 'match' in low):
            a['status'].set_label('Erkannt, es geht los …')
            a['status'].set_visible(True)
        elif 'finger' in low or 'swipe' in low:
            a['status'].set_label('Leg jetzt deinen Finger auf den Sensor.')
            a['status'].set_visible(True)
        elif 'face' in low or 'howdy' in low or 'dark' in low:
            a['status'].set_label('Gesicht nicht erkannt.')
            a['status'].set_visible(True)

    def _auth_close(self):
        a = getattr(self, '_auth', None)
        if a:
            a['entry'].set_text('')
            a['pending'] = None
            self.overlay.remove_overlay(a['shade'])
            self._auth = None

    def _auth_answer(self, ok):
        a = getattr(self, '_auth', None)
        if not a:
            return
        conn = a.get('conn')
        if not conn and a.get('early'):
            if ok:
                a['pending'] = a['entry'].get_text()
                a['early'] = False
                a['entry'].set_text('')
                self._auth_bio('Wird geprüft …')
                return
            if a.get('session'):
                a['session'].cancel()
            self._auth_close()
            return
        if conn:
            try:
                conn.sendall((('=' + a['entry'].get_text()) if ok else '-').encode() + b'\n')
            except OSError:
                pass
            conn.close()
            a['conn'] = None
            a['entry'].set_text('')
            self._auth_at = time.monotonic() if ok else -99
            if a.get('session') and ok:
                self._auth_bio('Wird geprüft …')  # Karte bleibt, bis die Freigabe da ist
                return
            if a.get('session') and not ok:
                a['session'].cancel()
            self._auth_close()
        elif not ok:
            if a.get('session'):
                a['session'].cancel()
            self._auth_close()

    def ask_inline(self, prompt, conn):
        a = getattr(self, '_auth', None)
        if a and a.get('conn'):  # schon eine Passwort-Abfrage offen: eigenes kleines Fenster
            try:
                conn.sendall(b'\x00FENSTER\n')
            finally:
                conn.close()
            return False
        a = self._auth_card()
        if a.get('pending') is not None and not a.get('used_pending'):
            # schon vorab eingegeben: sofort weitergeben, nur einmal
            pw, a['pending'], a['used_pending'] = a['pending'], None, True
            try:
                conn.sendall(('=' + pw).encode() + b'\n')
            except OSError:
                pass
            conn.close()
            self._auth_at = time.monotonic()
            return False
        a['conn'] = conn
        retry = time.monotonic() - getattr(self, '_auth_at', -99) < 10
        a['ring'].set('ok', 'key')
        a['title'].set_label('Passwort eingeben')
        a['desc'].set_label('Das hat nicht gepasst. Bitte nochmal.' if retry else '')
        a['desc'].set_visible(retry)
        a['status'].set_label('')
        a['status'].set_visible(False)
        a['pwbtn'].set_visible(False)
        a['entry'].set_visible(True)
        a['ok'].set_visible(True)
        self.present()
        a['entry'].grab_focus()
        return False

    # ---------- Hilfen
    def put(self, name, widget, show=True):
        old = self.stack.get_child_by_name(name)
        if old:
            self.stack.get_page(old).set_property('name', f'alt-{id(old)}')
        self.stack.add_named(widget, name)
        if show:
            self.stack.set_visible_child_name(name)
        elif old is not None and self.stack.get_visible_child() is old:
            # die alte Ansicht ist gerade sichtbar: still austauschen, sonst bleibt das Fenster nach dem Entfernen leer
            self.stack.set_visible_child_full(name, Gtk.StackTransitionType.NONE)
        if old:
            GLib.timeout_add(400, lambda: (self.stack.remove(old) if old.get_parent() else None, False)[1])

    def go(self, name):
        if name == 'home':
            self.update_home()
            self.stack.set_visible_child_name('home')
        elif name == 'steps':
            self.show_steps(self.tab)
        else:
            self.stack.set_visible_child_name(name)

    def bg(self, work, done):
        def t():
            try:
                res = work()
            except Exception as e:
                log(f'Fehler: {e}')
                res = e
            GLib.idle_add(lambda: (done(res), False)[1])
        threading.Thread(target=t, daemon=True).start()

    def on_active(self, *_):
        # zurück aus einem Terminal oder den Einstellungen: neu prüfen
        if self.is_active() and self.checked and not self.busy and getattr(self, 'recheck', False):
            self.recheck = False
            self.refresh()

    def step(self, sid):
        return next(s for s in self.steps if s.id == sid)

    def visible(self, cat=None):
        return [s for s in self.steps if s.status not in ('hide',) and (cat is None or s.cat == cat)]

    def counts(self):
        vis = [s for s in self.visible() if s.status != 'opt']
        done = sum(1 for s in vis if s.status == 'ok')
        return done, len(vis)

    def open_count(self, cat):
        return sum(1 for s in self.visible(cat) if s.status in ('offen', 'testen') and s.id not in HIDE_IN_SETTINGS)

    # ---------- Prüfen
    def refresh(self):
        global _flatpaks
        _flatpaks = None

        def work():
            load_profile()
            for s in self.steps:
                s.check()
            if not TEST:
                try:
                    cloud_choice_auto()
                    screens_to_cloud()
                except Exception:  # Cloud hängt o. Ä.: beim nächsten Mal wieder
                    pass
            return True

        def done(_):
            self.checked = True
            self.update_home()
            name = self.stack.get_visible_child_name()
            if name == 'steps':
                self.show_steps(self.tab, show=False)
            test = os.environ.get('FEDER_ASSISTANT_SHOT')
            if test and not getattr(self, '_jumped', False):
                self._jumped = True
                GLib.timeout_add(300, lambda: (self.test_jump(test), False)[1])
        self.bg(work, done)

    # ---------- Startseite
    def build_home(self):
        p = Page(self)
        self.h_ring = Ring(240)
        self.h_ring.set_margin_top(64)
        num = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER)
        self.h_num = label('…', 'bignum', center=True)
        self.h_of = label('', 'bignum-sub', center=True)
        num.append(self.h_num)
        num.append(self.h_of)
        self.h_ring.add('num', num)
        self.h_ring.add('check', icon('check', TEXT, 44, 1.6))
        p.body.append(self.h_ring)
        p.heading('', '', top=28)
        self.h_title, self.h_sub = p.h1, p.sub
        tiles = Gtk.Box(halign=Gtk.Align.CENTER, margin_top=40, homogeneous=True)
        self.tiles = {}
        for cat in CATS:
            glyph, color = CAT_ICON[cat]
            b = Gtk.Button()
            b.add_css_class('tile')
            b.set_size_request(150, -1)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            ib = Gtk.Box(halign=Gtk.Align.CENTER)
            ib.append(icon(glyph, color, 36))
            box.append(ib)
            n = label(cat, 'fname', center=True)
            n.set_margin_top(10)
            box.append(n)
            s = label('…', 'fsub', center=True)
            s.set_margin_top(2)
            box.append(s)
            b.set_child(box)
            b.connect('clicked', lambda _b, c=cat: self.show_steps(c))
            tiles.append(b)
            self.tiles[cat] = s
        p.body.append(tiles)
        prow = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER, margin_top=22)
        for txt, fn in (('Profil sichern', self.profile_save), ('Profil laden', self.profile_load)):
            lb = Gtk.Button(label=txt, tooltip_text='Deine Auswahl (ohne Passwörter) als Datei, z. B. für einen neuen Rechner')
            lb.add_css_class('openlink')
            lb.connect('clicked', lambda *_b, f=fn: f())
            prow.append(lb)
        p.body.append(prow)
        p.buttons(button('Alle Schritte', 'main', lambda: self.show_steps(self.tab)))
        self.put('home', p)

    def profile_save(self):
        d = Gtk.FileDialog(title='Profil sichern', initial_name=PROFILE_NAME)

        def done(dlg, res):
            try:
                f = dlg.save_finish(res)
            except GLib.Error:
                return
            try:
                export_profile(f.get_path())
                self.h_sub.set_label('Profil gespeichert: ' + os.path.basename(f.get_path()))
                self.h_sub.set_visible(True)
            except OSError as e:
                self.h_sub.set_label(f'Profil nicht gespeichert: {e.strerror}')
        d.save(self, None, done)

    def profile_load(self):
        d = Gtk.FileDialog(title='Profil laden')

        def done(dlg, res):
            try:
                f = dlg.open_finish(res)
            except GLib.Error:
                return
            try:
                import_profile(f.get_path())
                self.refresh()
            except (OSError, ValueError):
                self.h_sub.set_label('Diese Datei ist kein Assistant-Profil')
        d.open(self, None, done)

    def update_home(self):
        if not self.checked:
            self.h_ring.set('progress', 'num', 0)
            return
        done, total = self.counts()
        left = total - done
        if left == 0:
            self.h_ring.set('ok', 'check')
            self.h_title.set_label('Alles eingerichtet')
        else:
            self.h_num.set_label(str(done))
            self.h_of.set_label(f'von {total} erledigt')
            self.h_ring.set('progress', 'num', done / max(total, 1))
            self.h_title.set_label(plural(left, 'Schritt offen', 'Schritte offen'))
        self.h_sub.set_label('Laptop erkannt' if is_laptop() else 'PC erkannt')
        for cat, lab in self.tiles.items():
            o = self.open_count(cat)
            lab.set_label(f'{o} offen' if o else 'Fertig')
            lab.set_css_classes(['fsub', 'strong'] if o else ['fsub'])

    # ---------- Alle Schritte (Reiter)
    def show_steps(self, cat, show=True):
        self.tab = cat
        p = Page(self, back='home')
        h = label('Alle Schritte', 'h1', center=True)
        h.set_margin_top(66)
        p.body.append(h)
        tabs = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER, margin_top=22)
        tabs.add_css_class('tabs')
        first = None
        for c in CATS:
            t = Gtk.ToggleButton()
            t.add_css_class('tab')
            inner = Gtk.Box(spacing=8)
            inner.append(Gtk.Label(label=c))
            o = self.open_count(c)
            if o:
                inner.append(label(str(o), 'count'))
            t.set_child(inner)
            if first:
                t.set_group(first)
            else:
                first = t
            t.set_active(c == cat)
            t.connect('toggled', lambda b, c=c: b.get_active() and c != self.tab and self.show_steps(c))
            tabs.append(t)
        p.body.append(tabs)

        items = self.visible(cat)
        two = len(items) > 8
        width = 860 if two else 540
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, margin_top=26)
        outer.set_size_request(width, -1)
        groups = []
        for s in items:
            if not groups or groups[-1][0] != s.sub:
                groups.append((s.sub, []))
            groups[-1][1].append(s)
        for sub, group in groups:
            if sub:
                chipbox = Gtk.Box(margin_top=14, margin_bottom=4, margin_start=14)
                chipbox.append(label(f'Nur {sub}', 'chip'))
                outer.append(chipbox)
            if two:
                grid = Gtk.Grid(column_spacing=40, column_homogeneous=True)
                half = (len(group) + 1) // 2
                for i, s in enumerate(group):
                    grid.attach(self.step_row(s), i // half, i % half, 1, 1)
                outer.append(grid)
            else:
                for s in group:
                    outer.append(self.step_row(s))
        sw = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        sw.set_child(outer)
        p.body.append(sw)
        runnable = [s for s in items if s.runnable and s.status == 'offen']
        if runnable:
            p.buttons(button(f'Alle ausführen ({len(runnable)})', 'main', lambda: self.run_steps(runnable)))
        else:
            p.buttons()
        self.put('steps', p, show)

    def step_row(self, s):
        r = Gtk.Box(spacing=12, valign=Gtk.Align.CENTER)
        r.add_css_class('srow')
        r.set_tooltip_text(s.explain)
        r.append(label(s.name, 'row-name'))
        r.get_first_child().set_hexpand(True)
        right = Gtk.Box(spacing=4, valign=Gtk.Align.CENTER)
        if s.status == 'ok':
            right.append(icon('check', GREEN, 22, 2.2))
            if s.kind == 'L' and s.open_cmd:
                b = Gtk.Button(label='Öffnen')
                b.add_css_class('openlink')
                b.connect('clicked', lambda *_: start(s.open_cmd))
                right.append(b)
            if s.id in CHANGEABLE:
                b = Gtk.Button(label='Ändern', tooltip_text='Erledigt. Hier kannst du die Einstellung später anpassen.')
                b.add_css_class('openlink')
                b.connect('clicked', lambda *_: self.start_assist(s))
                right.append(b)
            if getattr(s, 'undo', None):
                b = Gtk.Button(label='Zurück', tooltip_text='Macht diesen Schritt rückgängig')
                b.add_css_class('openlink')
                b.connect('clicked', lambda *_: self.run_steps(
                    [Step(s.id + '-zurueck', s.cat, s.name + ' zurück', 'A', s.explain, lambda: 'offen', s.undo)]))
                right.append(b)
        elif s.status == 'passt-nicht':
            right.append(label('Passt nicht', 'muted'))
        elif s.status == 'wartet':
            # wartet auf einen anderen Schritt: „Starten“ führt zum Reiter, wo der fehlende Schritt steht
            b = Gtk.Button(label='Starten', tooltip_text=s.explain)
            b.add_css_class('pill')
            b.add_css_class('start')
            b.connect('clicked', lambda *_: self.show_steps(WAITS_FOR.get(s.id, s.cat)))
            right.append(b)
        elif s.kind in 'AL':
            b = Gtk.Button(label='Aktualisieren' if getattr(s, 'update', False) else 'Ausführen')
            b.add_css_class('pill')
            b.connect('clicked', lambda *_: self.run_steps([s]))
            right.append(b)
        else:
            b = Gtk.Button(label='Starten')
            b.add_css_class('pill')
            b.add_css_class('start')
            b.connect('clicked', lambda *_: self.start_assist(s))
            right.append(b)
        r.append(right)
        return r

    # ---------- Ausführen
    def run_steps(self, steps, back='steps', after=None, groups=None):
        """Vorher einmal fragen, ob offene Apps fürs Update geschlossen werden dürfen (Lia 28.12.)."""
        if self.busy:
            return
        self.busy = True
        CLOSE_OK.clear()

        def ask(apps):
            self.busy = False
            if isinstance(apps, Exception) or not apps:
                return self._run_steps(steps, back, after, groups)
            p = Page(self)
            p.heading('Wird geschlossen', ', '.join(n for _k, n in apps), top=200)

            def go(ok):
                if ok:
                    CLOSE_OK.update(k for k, _n in apps)
                self._run_steps(steps, back, after, groups)
            p.buttons(button('Überspringen', 'second', lambda: go(False), 236), button('Weiter', 'main', lambda: go(True), 236))
            self.put('schliessen', p)
        self.bg(lambda: open_apps_to_close(steps), ask)

    def _run_steps(self, steps, back='steps', after=None, groups=None):
        if self.busy:
            return
        self.busy, self.cancel = True, False
        CANCEL[0] = False
        jobs = []
        for s in steps:
            for j in s.jobs():
                jobs.append((s, j))
        # Startdateien nur einmal neu bauen, ganz am Ende der betroffenen Schritte
        rebuild = [k for k, (_s, j) in enumerate(jobs) if j.kind == 'root' and j.payload == ['initramfs']]
        if len(rebuild) > 1:
            jobs = [x for k, x in enumerate(jobs) if k not in rebuild[:-1]]
        p = Page(self)
        flow = self.flow is not None
        ring = Ring(180 if flow else 300)
        ring.set_margin_top(100 if flow else 56)
        glyph = Gtk.Box()
        ring.add('g', glyph)
        p.body.append(ring)
        p.heading('', '', top=26)
        title, sub = p.h1, p.sub
        detail = label('', 'row-detail', center=True)
        detail.set_margin_top(10)
        detail.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        detail.set_max_width_chars(70)
        # keine Rohausgaben (dnf, flatpak …) anzeigen (Lia 28.12.: wenig Erklärtexte)
        gmarks = []
        if groups:
            gbox = Gtk.Box(spacing=44, halign=Gtk.Align.CENTER, margin_top=44)
            for gname, gsteps in groups:
                if not gsteps:
                    continue
                holder = Gtk.Box(valign=Gtk.Align.CENTER)
                holder.append(mark_circle('', 30))
                r = Gtk.Box(spacing=12)
                r.append(holder)
                r.append(label(gname, 'groupname'))
                gbox.append(r)
                gmarks.append((holder, [x.id for x in gsteps], ['']))
            p.body.append(gbox)

        def set_groups(cur_sid, done_ids):
            for holder, ids, state in gmarks:
                new = 'done' if all(x in done_ids for x in ids) else ('now' if cur_sid in ids else '')
                if new != state[0]:
                    state[0] = new
                    clear(holder)
                    holder.append(mark_circle(new, 30))
        def do_cancel():
            self.cancel = True
            CANCEL[0] = True
            st['state'] = 'Wird abgebrochen'
            cancel.set_sensitive(False)
            refresh()
        cancel = button('Abbrechen', 'second', lambda: do_cancel())
        p.buttons(cancel)
        self.put('run', p)
        total = max(len(jobs), 1)
        result = {'failed': [], 'term': [], 'msgs': {}}
        st = {'i': 0, 'frac': 0.0, 'state': '', 'line': '', 'start': time.time(), 'jobstart': time.time(), 'alive': True}
        prog = re.compile(r'\[\s*(\d+)\s*/\s*(\d+)\s*\]|(\d+)/(\d+)')

        def refresh():
            ring.set('progress', 'g', min((st['i'] + st['frac']) / total, 0.99))
            secs = int(time.time() - st['jobstart'])
            t = f'{secs // 60}:{secs % 60:02d}'
            sub.set_label(st['state'] if groups else (f"{st['state']} · {t}" if st['state'] else t))
            detail.set_label(st['line'])
            return st['alive']
        GLib.timeout_add(1000, refresh)

        def ui(i, j, s, state):
            clear(glyph)
            if groups:
                pct = label(f'{int(i / total * 100)} %', 'h1', center=True)
                glyph.append(pct)
            else:
                glyph.append(icon(CAT_ICON.get(s.cat, ('system', PETROL))[0], CAT_ICON.get(s.cat, ('system', PETROL))[1], 64, 1.2))
            st.update(i=i, frac=0.0, state=state, line='', jobstart=time.time())
            if groups:
                order = []
                for x, _j in jobs:
                    if x not in order:
                        order.append(x)
                k = order.index(s)
                nxt = next((x for x in order[k + 1:] if x.id not in result['failed']), None)
                title.set_label(j.label)
                st['state'] = f'Schritt {k + 1} von {len(order)}' + (f' · als Nächstes {nxt.name}' if nxt else '')
                set_groups(s.id, {x.id for x in order[:k]})
            else:
                title.set_label(j.label + (f'  ({i + 1} von {total})' if total > 1 else ''))
            refresh()

        def on_line(line):
            # Farbcodes und Pfeile der Installer weg, damit die Zeile lesbar bleibt
            line = re.sub(r'\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|[\x00-\x08\x0b-\x1f]', '', line)
            line = re.sub(r'^\s*(==+>|==|->|\*+)\s*', '', line).strip()
            if not line:
                return
            if line.startswith('@@'):
                if line.startswith('@@ '):
                    st['state'] = 'Bestätigt, läuft'
                return
            low = line.lower()
            if 'identified face' in low or 'fingerprint' in low and 'match' in low:
                st['state'] = 'Bestätigt, läuft'
            elif 'place your' in low and 'finger' in low or 'swipe' in low:
                st['state'] = 'Finger auflegen'
            if 'lecture' in low or low.startswith('#') or 'great power' in low or 'think before' in low or 'privacy of others' in low \
                    or 'password you type' in low or 'administrator' in low:
                return
            m = prog.search(line)
            if m:
                a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
                if int(b) > 0 and int(a) <= int(b):
                    st['frac'] = int(a) / int(b) * 0.98
            st['line'] = re.sub(r'\s+', ' ', line)[:160]

        def short(msg):
            ls = [x for x in (msg or '').splitlines() if x.strip() and not x.startswith('@@')]
            return ls[-1].strip()[:140] if ls else ''

        def work():
            LINE_SINK[0] = lambda line: GLib.idle_add(on_line, line)
            own_session = False
            needs_root = any(j.kind in ('root', 'term') for _s, j in jobs)
            if needs_root and not RootSession.active() and os.path.exists(ROOTD):
                # eine Bestätigung für den ganzen Lauf; die Karte erscheint sofort
                own_session = RootSession.open()
                if not own_session and any(j.kind == 'root' for _s, j in jobs):
                    for s, j in jobs:
                        if j.kind == 'root' and s.id not in result['failed']:
                            result['failed'].append(s.id)
                            result['msgs'][s.id] = 'Bestätigung abgebrochen oder abgelehnt'
                            fail_note(s.id, result['msgs'][s.id])
            try:
                for i, (s, j) in enumerate(jobs):
                    if self.cancel:
                        break
                    if s.id in result['failed'] and not getattr(j, 'always', False):
                        continue
                    ok, msg = True, ''
                    if j.kind == 'root':
                        args = j.payload() if callable(j.payload) else j.payload
                        if args is None:
                            continue
                        GLib.idle_add(ui, i, j, s, 'Läuft' if RootSession.active() else 'Bitte bestätigen')
                        code = None
                        if RootSession.active():
                            GLib.idle_add(ui, i, j, s, 'Läuft')
                            lines = []

                            def sink(line, lines=lines):
                                lines.append(line)
                                if LINE_SINK[0]:
                                    LINE_SINK[0](line)
                            code = rootd_stream([HELPER] + args, sink)
                            out = '\n'.join(lines)
                            denied = False
                        if code is not None:
                            pass
                        elif has('sudo'):
                            code, out = run_live(['sudo', '-A', '-p', 'Passwort', HELPER] + args, 7200, env=askpass_env(), detach=True,
                                                 killable=False)
                            denied = code != 0 and '@@' not in out
                        else:
                            code, out = run_live(['pkexec', HELPER] + args, 7200)
                            denied = code in (126, 127) and '@@' not in out
                        ok, msg = code == 0, out[-2000:]
                        if denied:
                            msg = 'Bestätigung abgebrochen oder abgelehnt'
                    elif j.kind == 'user':
                        GLib.idle_add(ui, i, j, s, 'Läuft')
                        try:
                            ok, msg = j.payload()
                        except Exception as e:
                            ok, msg = False, str(e)
                    elif j.kind == 'term':
                        # Installer laufen jetzt unsichtbar im Hintergrund, ihre Ausgabe erscheint hier
                        cmd = j.payload()
                        if cmd:
                            GLib.idle_add(ui, i, j, s, 'Läuft' if RootSession.active() else 'Läuft, bei Bedarf mit Gesicht, Finger oder Passwort bestätigen')
                            code, out = run_live(['bash', '-c', cmd], 7200, env=askpass_env(), detach=True)
                            ok, msg = code == 0, out[-2000:]
                    log(f'{s.name}: {j.label}: {"ok" if ok else "FEHLER " + (msg or "")[-1500:]}')
                    if not ok:
                        result['failed'].append(s.id)
                        result['msgs'][s.id] = short(msg) or 'Unbekannter Fehler'
                        fail_note(s.id, result['msgs'][s.id])
            finally:
                LINE_SINK[0] = None
                if own_session:
                    RootSession.close()
            if result['term'] and not self.cancel:
                lines = ['echo "Assistant installiert jetzt Apps. Bei Bedarf fragt das Terminal nach deinem Passwort."']
                for s, cmd in result['term']:
                    lines.append(f'echo; echo "== {s.name}"; {cmd} || echo "{s.name} hat nicht geklappt"')
                lines.append('echo; read -p "Fertig. Mit Enter schließt du dieses Fenster. "')
                terminal('; '.join(lines))
            for s in steps:
                s.check()
            return result

        def done(res):
            self.busy = False
            st['alive'] = False
            if result['term']:
                self.recheck = True
            failed = [self.step(x) for x in result['failed']]
            if after:
                after(not failed)
                return
            self.show_result(steps, failed, bool(result['term']), back, result['msgs'], self.cancel)
        self.bg(work, done)

    def show_result(self, steps, failed, term, back, msgs=None, cancelled=False):
        msgs = msgs or {}
        flow = getattr(self, 'flow', None) is not None
        relogin = [x for x in steps if x.id in RELOGIN_STEPS]
        if not flow and back == 'home' and not failed and not cancelled and not term and relogin:
            # Symbole und Namen erscheinen erst nach echtem Ab- und Anmelden (Sperren reicht nicht)
            save_profile()
            p = Page(self)
            ring = Ring(220)
            ring.set_margin_top(56)
            ring.add('ok', icon('check', TEXT, 52, 1.4))
            ring.set('ok', 'ok')
            p.body.append(ring)
            p.heading('Erledigt', 'Wirkt nach dem Ab- und Anmelden.', top=26)
            p.buttons(button('Später', 'second', lambda: self.go(back), 236),
                      button('Ab- und anmelden', 'main', lambda: start(['gnome-session-quit', '--logout', '--no-prompt']), 236))
            self.put('result', p)
            self.update_home()
            return
        if not flow and back == 'home' and not failed and not cancelled and not term:
            # Änderung in den Einstellungen geklappt: ohne Erledigt-Seite zurück
            save_profile()
            self.go(back)
            self.update_home()
            return
        p = Page(self)
        ring = Ring(180 if flow else 220)
        ring.set_margin_top(100 if flow else 56)
        p.body.append(ring)
        if failed or cancelled:
            ring.add('x', icon('cross', RASP, 52, 1.6))
            ring.set('bad', 'x')
            if cancelled:
                p.heading('Abgebrochen', '', top=26)
            else:
                p.heading(plural(len(failed), 'Schritt hat', 'Schritte haben') + ' nicht geklappt', '', top=26)
        else:
            ring.add('ok', icon('check', TEXT, 52, 1.4))
            ring.set('ok', 'ok')
            n = len(steps)
            p.heading('Erledigt' if n == 1 else 'Alles erledigt',
                      'Rest läuft im Terminal' if term else
                      '', top=26)
        # je Schritt eine Zeile: geklappt, nicht geklappt (mit Grund) oder im Terminal
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER)
        box.set_margin_top(22)
        for s in steps[:7]:
            line = Gtk.Box(spacing=12)
            if s.id in msgs:
                line.append(icon('cross', RASP, 18, 1.8))
                t = label(f'{s.name}: {nice_reason(msgs[s.id])}', 'row-detail', wrap=True)
            else:
                state = s.status
                line.append(icon('check', GREEN if state == 'ok' else MUTED, 18, 1.8))
                t = label(s.name + ('' if state == 'ok' else ' (läuft im Terminal)' if term else ''), 'row-detail')
            t.set_max_width_chars(70)
            line.append(t)
            box.append(line)
        if len(steps) > 7:
            box.append(label(f'… und {len(steps) - 7} weitere', 'row-detail', center=True))
        p.body.append(box)
        save_profile()
        btns = [button('Fertig', 'main', lambda: self.go(back), 236)]
        if failed and not cancelled:
            btns.insert(0, button('Protokoll öffnen', 'second', lambda: open_url('file://' + LOG_FILE), 236))
        p.buttons(*btns)
        self.put('result', p)
        self.update_home()

    # ---------- Assistenten
    def start_assist(self, s):
        if s.id == 'energie':
            return self.a_energie(s)
        if s.id == 'webapps':
            return self.a_webapps(s)
        {'tastatur': self.a_keyboard, 'wecken': self.a_wake, 'finger': self.a_finger, 'gesicht': self.a_face,
         'bitwarden': self.a_bitwarden, 'cloud': self.a_cloud, 'mauszeiger': self.a_cursor,
         'verschluesseln': self.a_encrypt, 'wiederherstellung': self.a_recovery, 'autostart': self.a_autostart, 'diashow': self.a_diashow, 'secureboot': self.a_secureboot}.get(s.assist, lambda: self.a_manual(s))()

    def assist_page(self, glyph, color, tag, title, sub='', ring_steps=None, back='steps'):
        p = Page(self, back=back)
        flow = getattr(self, 'flow', None) is not None
        ring = Ring(180 if flow else 240)
        ring.set_margin_top(100 if flow else 64)
        ring.add('g', icon(glyph, color, 56 if flow else 64, 1.3))
        if ring_steps:
            ring.set('progress', 'g', ring_steps[0] / ring_steps[1])
        else:
            ring.set('ok', 'g')
        p.body.append(ring)
        t = label(tag.upper(), 'tag', center=True)
        t.set_margin_top(26)
        p.body.append(t)
        h = label(title, 'h1', center=True, wrap=True)
        h.set_margin_top(8)
        h.set_margin_start(120)
        h.set_margin_end(120)
        p.body.append(h)
        if sub:
            sl = label(sub, 'sub', center=True, wrap=True)
            sl.set_margin_top(6)
            sl.set_margin_start(200)
            sl.set_margin_end(200)
            p.body.append(sl)
        return p

    def a_keyboard(self):
        p = self.assist_page('keyboard', PETROL, 'Tastatur beim Start · Schritt 1 von 2',
                             'Hat dein Festplatten-Passwort y, z, Umlaute oder Sonderzeichen?', ring_steps=(1, 2))

        def yes():
            STATE.setdefault('wahl', {})['tastatur'] = 'englisch'
            save_state(STATE)
            save_profile()
            self.step('tastatur').check()
            q = self.assist_page('keyboard', PETROL, 'Tastatur beim Start', 'Die Tastatur beim Start bleibt englisch',
                                 'Ändere erst dein Festplatten-Passwort, dann kannst du hier umstellen.')
            q.buttons(button('Fertig', 'main', lambda: self.go('steps')))
            self.put('assist2', q)

        def no():
            s = self.step('tastatur')
            s._jobs = lambda: [Job('root', 'Tastatur wird umgestellt', ['keymap-de']), Job('root', 'Startdateien werden neu gebaut', ['initramfs'])]
            self.run_steps([s], after=lambda ok: self.keyboard_done(ok))
        p.buttons(button('Ja', 'second', yes, 236), button('Nein', 'main', no, 236))
        self.put('assist', p)

    def keyboard_done(self, ok):
        q = self.assist_page('keyboard', PETROL if ok else RASP, 'Tastatur beim Start · Schritt 2 von 2',
                             'Beim nächsten Start ist die Tastatur deutsch' if ok else 'Umstellen hat nicht geklappt',
                             '' if ok else 'Die Tastatur beim Start bleibt, wie sie war.', ring_steps=(2, 2))
        q.buttons(button('Fertig', 'main', lambda: self.go('steps')))
        self.put('assist', q)
        self.update_home()

    def a_wake(self):
        s = self.step('wecken')

        def test_page(_ok=True):
            p = self.assist_page('plug', PETROL, 'Wecken am Dock · Schritt 2 von 2',
                                 'Klapp den Laptop am Dock zu, steck ihn ab und nach einer Minute wieder an. Wacht er auf?',
                                 ring_steps=(2, 2))

            def ja():
                mark('wecken-getestet')
                s.check()
                self.go('steps')

            def nein():
                q = self.assist_page('plug', RASP, 'Wecken am Dock', 'Dein Dock weckt den Laptop nicht',
                                     'Öffne ihn dann einfach kurz, Zuklappen am Monitor klappt trotzdem.')
                q.buttons(button('Fertig', 'main', lambda: self.go('steps')))
                self.put('assist2', q)
            p.buttons(button('Nein', 'second', nein, 236), button('Ja', 'main', ja, 236))
            self.put('assist', p)
        if s.status == 'offen':
            s._jobs = lambda: [Job('root', 'Wecken wird eingeschaltet', ['usb-wakeup'])]
            self.run_steps([s], after=test_page)
        else:
            test_page()

    def a_finger(self):
        p = self.assist_page('finger', GREEN, 'Fingerabdruck', 'Leg deinen Finger in den Einstellungen auf',
                             'Unter Benutzer bei „Fingerabdruck-Anmeldung“. Er gilt am Sperrbildschirm und bei Bestätigungen, nach Neustart oder Abmelden fragt GNOME das Passwort.')

        def opened():
            self.recheck = True
            settings_panel('users', 'system users')
        p.buttons(button('Einstellungen öffnen', 'second', opened, 236),
                  button('Erledigt', 'main', lambda: (self.step('finger').check(), self.go('steps')), 236))
        self.put('assist', p)

    def a_face(self):
        if rpm_ok('howdy') and face_models() and not howdy_dark_ok():
            s = self.step('gesicht')
            s._jobs = lambda: [Job('root', 'Gesicht klappt auch bei wenig Licht', ['howdy-dark'])]
            self.run_steps([s])
            return
        p = self.assist_page('face', GREEN, 'Anmeldung', 'Gesicht einrichten',
                             'Das übernimmt FaceID mit seinem eigenen Assistenten.' +
                             ('' if has('faceid') or os.path.exists(os.path.join(HOME, '.local/bin/faceid')) else
                              ' FaceID wird vorher installiert.'))

        def go_faceid():
            self.recheck = True
            fid = shutil.which('faceid') or os.path.join(HOME, '.local/bin/faceid')
            if os.path.exists(fid):
                start([fid])
                self.face_wait()
            else:  # erst FaceID installieren, danach wieder hierher
                self.run_steps([self.step('faceid')], after=lambda ok: self.a_face() if ok else self.go('steps'))
        p.buttons(button('Überspringen', 'second', lambda: self.go('steps'), 236),
                  button('In FaceID einrichten', 'main', go_faceid, 236))
        self.put('assist', p)

    def face_wait(self, again=False):
        """FaceID ist offen: warten, bis das Gesicht gespeichert ist (nicht sofort weiter)."""
        p = self.assist_page('face', GREEN, 'Anmeldung', 'Gesicht in FaceID einrichten',
                             'Noch kein Gesicht gespeichert.' if again else '')

        def check():
            s = self.step('gesicht')
            s.check()
            if s.status == 'ok':
                self.go('steps')
            else:
                self.face_wait(True)
        p.buttons(button('Überspringen', 'second', lambda: self.go('steps'), 236), button('Erledigt', 'main', check, 236))
        self.put('assist', p)

    def a_bitwarden(self):
        s = self.step('bitwarden')
        jobs = []
        if not (flatpak_ok('com.bitwarden.desktop') or rpm_ok('bitwarden')):
            jobs += flatpak_job('com.bitwarden.desktop', 'Bitwarden')
        if not os.path.exists('/usr/share/polkit-1/actions/com.bitwarden.Bitwarden.policy'):
            jobs.append(Job('root', 'Entsperren mit Gesicht wird vorbereitet', ['bitwarden-polkit']))

        def last(ok=True):
            if not ok:  # Installation oder Polkit-Datei hat nicht geklappt: nicht so tun, als ginge es weiter
                if self.flow is not None:
                    self.flow['failed']['bitwarden'] = True
                fail_note('passwortmanager', 'Bitwarden · nicht installiert' if not (flatpak_ok('com.bitwarden.desktop') or rpm_ok('bitwarden')) else 'Bitwarden · Entsperren fehlt')
                q = self.assist_page('lock', RASP, 'Bitwarden', 'Einrichten hat nicht geklappt',
                                     fail_reason('passwortmanager') or 'Hat nicht geklappt')
                q.buttons(button('Protokoll', 'second', lambda: open_url('file://' + LOG_FILE), 200),
                          button('Überspringen', 'second', lambda: self.go('steps'), 200), button('Nochmal', 'main', self.a_bitwarden, 200))
                self.put('assist', q)
                return
            p = self.assist_page('lock', OCHER, 'Bitwarden · Schritt 3 von 3',
                                 'Schalte in Bitwarden das Entsperren per Systemauthentifizierung ein',
                                 'Einstellungen, Bereich Sicherheit. Danach reichen Gesicht oder Finger.', ring_steps=(2, 3))

            def done():
                mark('bitwarden-biometrie')
                s.check()
                self.go('steps')
            p.buttons(button('Bitwarden öffnen', 'second', lambda: start(open_flatpak('com.bitwarden.desktop')) if flatpak_ok(
                'com.bitwarden.desktop') else start(['bitwarden']), 236), button('Erledigt', 'main', done, 236))
            self.put('assist', p)
        if jobs:
            s._jobs = lambda: jobs
            self.run_steps([s], after=last)
        else:
            last()

    def a_autostart(self):
        s = self.step('autostart')
        p = self.assist_page('power', PETROL, 'Apps beim Anmelden', 'Welche Apps sollen von selbst starten?')
        cands = autostart_candidates()
        if TEST and not cands:
            cands = [(n, '', '', n in ('Bitwarden', 'Proton Mail')) for n, _ in AUTOSTART_APPS[:6]]
        grid = Gtk.Grid(column_spacing=64, row_spacing=14, halign=Gtk.Align.CENTER)
        grid.set_margin_top(28)
        if not cands:
            grid.attach(label('Noch keine passenden Apps installiert', 'sub', center=True), 0, 0, 1, 1)
        for i, (name, src, dst, on) in enumerate(cands):
            box = Gtk.Box(spacing=16)
            l = label(name, 'row-name')
            l.set_hexpand(True)
            l.set_size_request(170, -1)
            sw = Gtk.Switch(active=on, valign=Gtk.Align.CENTER)
            if src:
                sw.connect('notify::active', lambda w, _p, a=src, b=dst: autostart_set(a, b, w.get_active()))
            box.append(l)
            box.append(sw)
            grid.attach(box, i % 2, i // 2, 1, 1)
        p.body.append(grid)

        def done():
            mark('autostart')
            s.check()
            self.go('steps')
        p.buttons(button('Fertig', 'main', done, 236))
        self.put('assist', p)

    def a_energie(self, s):
        bat, ac = power_now()
        sel = {'akku': bat, 'strom': ac}
        p = self.assist_page('power', PETROL, 'Energie', 'Bereitschaft nach', back='home')
        rows = []
        for key, name in (('akku', 'Im Akkubetrieb'), ('strom', 'Am Strom')):
            l = label(name, 'sub', center=True)
            l.set_margin_top(26)
            p.body.append(l)
            chips = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=10)
            for text, secs in POWER_CHOICES:
                c = Gtk.Button(label=text)
                c.add_css_class('card')
                c.set_size_request(120, 52)
                c.connect('clicked', lambda _b, k=key, v=secs: (sel.update({k: v}), refresh()))
                chips.append(c)
                rows.append((key, secs, c))
            p.body.append(chips)

        def refresh():
            for key, secs, c in rows:
                (c.add_css_class if sel[key] == secs else c.remove_css_class)('sel')

        def apply():
            power_set(sel['akku'], sel['strom'])
            s.check()
            self.go('home')
        p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Übernehmen', 'main', apply, 236))
        refresh()
        self.put('assist', p)

    def a_webapps(self, s):
        """Web-Apps (Lia 28.12., Entwurf B): ohne Kästen, oben eigene hinzufügen (Name + Adresse), darunter alle mit Schalter."""
        p = Page(self, back='home')
        h = label('Web-Apps', 'h1', center=True)
        h.set_margin_top(84)
        p.body.append(h)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, halign=Gtk.Align.CENTER, width_request=560)
        col.set_margin_top(22)
        st = {'want': {}, 'neu': [], 'weg': set()}
        listbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)

        add = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=18, margin_end=18, margin_bottom=10)
        head = Gtk.Box(spacing=14)
        head.append(icon('plus', PETROL, 20, 1.8))
        head.append(label('Web-App hinzufügen', 'row-name'))
        add.append(head)
        fields = Gtk.Box(spacing=10)
        n = Gtk.Entry(placeholder_text='Name', width_chars=12)
        u = Gtk.Entry(placeholder_text='Adresse', hexpand=True)
        ab = Gtk.Button()
        ab.add_css_class('pill')
        ab.add_css_class('soft')
        ab.set_child(label('Hinzufügen'))
        fields.append(n)
        fields.append(u)
        fields.append(ab)
        add.append(fields)
        col.append(add)
        col.append(listbox)

        def row(wid, name, sub, on, removable):
            r = Gtk.Box(spacing=14)
            r.add_css_class('flatrow')
            r.append(self.webapp_img(wid, name))
            r.append(text_rows(name, sub))
            if removable:
                rm = Gtk.Button(valign=Gtk.Align.CENTER, tooltip_text='Entfernen')
                rm.add_css_class('flatglyph')
                rm.set_child(icon('trash', MUTED, 18))

                def drop(*_a, wid=wid, r=r):
                    st['weg'].add(wid)
                    st['want'].pop(wid, None)
                    st['neu'][:] = [x for x in st['neu'] if x[0] != wid]
                    listbox.remove(r)
                rm.connect('clicked', drop)
                r.append(rm)
            sw = Gtk.Switch(active=on, valign=Gtk.Align.CENTER)
            r.append(sw)
            st['want'][wid] = (on, sw)
            listbox.append(r)
        own_ids = {w[0] for w in webapps_own()}
        for wid, name, url, _k in all_webapps():
            on = webapp_on(wid) if not TEST else wid != 'googlemaps'
            row(wid, name, urllib.parse.urlparse(url).netloc if wid in own_ids else '', on, wid in own_ids)

        def do_add(*_a):
            name, url = n.get_text().strip(), u.get_text().strip()
            if not name or '.' not in url:
                (n if not name else u).grab_focus()
                return
            wid = 'neu-%d' % len(st['neu'])
            full = url if re.match(r'^https?://', url) else 'https://' + url
            st['neu'].append((wid, name, full))
            row(None, name, urllib.parse.urlparse(full).netloc, True, True)
            # die eben angelegte Zeile unter ihrer vorläufigen Kennung führen
            st['want'][wid] = st['want'].pop(None)
            n.set_text('')
            u.set_text('')
        ab.connect('clicked', do_add)
        u.connect('activate', do_add)

        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        sc.set_child(col)
        p.body.append(sc)

        def apply():
            neu = [(name, url, st['want'][wid][1].get_active()) for wid, name, url in st['neu'] if wid in st['want']]
            changes = [(wid, sw.get_active()) for wid, (on, sw) in st['want'].items()
                       if not wid.startswith('neu-') and sw.get_active() != on]
            weg = [w for w in st['weg'] if not w.startswith('neu-')]
            if not (neu or changes or weg):
                return self.go('home')

            def work():
                for wid in weg:
                    ok, msg = webapp_own_remove(wid)
                    if not ok:
                        return False, msg
                for name, url, on in neu:
                    wid = webapp_own_add(name, url)
                    ok, msg = webapp_set(wid, on)
                    if not ok:
                        return False, msg
                for wid, on in changes:
                    ok, msg = webapp_set(wid, on)
                    if not ok:
                        return False, msg
                return True, ''
            stp = Step('webapps-wahl', s.cat, 'Web-Apps', 'A', '', lambda: 'offen', lambda: [Job('user', 'Web-Apps werden angepasst', work)])
            self.run_steps([stp], back='home')
        p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Übernehmen', 'main', apply, 236))
        self.put('assist', p)

    def webapp_img(self, wid, name, size=24):
        """Echtes Symbol der Web-App: Symbolthema, sonst mitgelieferte Symbole, sonst Weltkugel."""
        theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
        if wid and theme.has_icon(webapp_icon_name(wid)):
            img = Gtk.Image.new_from_icon_name(webapp_icon_name(wid))
            img.set_pixel_size(size)
            return img
        try:
            pkg = SYMBOLE_PAKET if os.path.exists(SYMBOLE_PAKET) or not TEST else os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'symbole.tar.gz')
            with tarfile.open(pkg) as t:
                data = t.extractfile(f'symbole/{name}.svg').read()
            loader = GdkPixbuf.PixbufLoader.new_with_type('svg')
            loader.set_size(size * 2, size * 2)
            loader.write(data)
            loader.close()
            img = Gtk.Image.new_from_paintable(Gdk.Texture.new_for_pixbuf(loader.get_pixbuf()))
            img.set_pixel_size(size)
            return img
        except (OSError, KeyError, AttributeError, tarfile.TarError, GLib.Error):
            return icon('p-webdav', TEXT2, size - 4)

    def a_gdm_entwurf(self):
        """Entwurf: Anmeldebildschirm direkt in Assistant (nur dconf-Schlüssel von GDM, kein Eingriff ins Shell-Thema)."""
        p = Page(self, back='home')
        h = label('Anmeldebildschirm', 'h1', center=True)
        h.set_margin_top(84)
        p.body.append(h)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, halign=Gtk.Align.CENTER, width_request=560)
        col.set_margin_top(26)
        for glyph, name, on in (('feather', 'Feder-Logo unten', True), ('power', 'Neustart-Knöpfe ausblenden', False),
                                ('pointer', 'Mauszeiger wie am Schreibtisch', True), ('history', 'Uhr mit Wochentag', True)):
            r = Gtk.Box(spacing=14)
            r.add_css_class('kcard')
            ib = Gtk.Box(width_request=28, valign=Gtk.Align.CENTER)
            ib.append(icon(glyph, TEXT2, 20))
            r.append(ib)
            r.append(text_rows(name, ''))
            r.append(Gtk.Switch(active=on, valign=Gtk.Align.CENTER))
            col.append(r)
        p.body.append(col)
        p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Übernehmen', 'main', lambda: self.go('home'), 236))
        self.put('assist', p)

    INTERVALS = [('5 Min.', 300), ('15 Min.', 900), ('1 Stunde', 3600), ('1 Tag', 86400)]

    def a_diashow(self):
        s = self.step('diashow')
        old = STATE.get('wahl', {}).get('diashow', {})
        start_pics = diashow_local() if chk_diashow() == 'ok' else []
        sel = {'pics': list(start_pics), 'on': set(start_pics), 'secs': old.get('sekunden', 900)}
        if not sel['pics']:  # Lia 28.12.: Feder-Bilder vorausgewählt
            sel['pics'] = [x for x in feder_pictures() if os.path.isfile(x)]
            sel['on'] = set(sel['pics'])
        p = Page(self, back='home')
        h = label('Diashow', 'h1', center=True)
        h.set_margin_top(84)
        p.body.append(h)
        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, min_children_per_line=3,
                           column_spacing=10, row_spacing=10, halign=Gtk.Align.CENTER, valign=Gtk.Align.START, homogeneous=False)
        flow.set_margin_top(20)
        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=230, max_content_height=230,
                                propagate_natural_height=True)
        sc.set_child(flow)
        p.body.append(sc)
        add_row = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=14)
        p.body.append(add_row)
        chips = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=18)
        p.body.append(chips)
        cards = []

        def tile(path):
            b = Gtk.Button(halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
            b.add_css_class('card')
            tw, th = 128, 72
            area = Gtk.DrawingArea(content_width=tw, content_height=th, hexpand=False, vexpand=False,
                                   halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, tw * 2, th * 2, False)

                def draw(_a, cr, w, h, pb=pb):
                    cr.scale(w / pb.get_width(), h / pb.get_height())
                    Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
                    cr.paint()
                area.set_draw_func(draw)
            except GLib.Error:
                pass
            b.set_child(area)
            b.connect('clicked', lambda _b, x=path: (sel['on'].symmetric_difference_update({x}), refresh()))
            return b

        def rebuild():
            while (c := flow.get_first_child()) is not None:
                flow.remove(c)
            for x in sel['pics']:
                flow.append(tile(x))
            refresh()

        def refresh():
            for i, x in enumerate(sel['pics']):
                child = flow.get_child_at_index(i)
                if child:
                    (child.get_child().add_css_class if x in sel['on'] else child.get_child().remove_css_class)('sel')
            for c, (_, secs) in zip(cards, self.INTERVALS):
                (c.add_css_class if secs == sel['secs'] else c.remove_css_class)('sel')
            go_btn.set_sensitive(len(sel['on']) >= 2)

        def add(paths):
            for x in paths:
                if x not in sel['pics']:
                    sel['pics'].append(x)
                sel['on'].add(x)
            rebuild()

        def pick_files(*_):
            dlg = Gtk.FileDialog(title='Bilder hinzufügen')
            flt = Gtk.FileFilter()
            flt.set_name('Bilder')
            for e in PIC_EXT:
                flt.add_suffix(e.lstrip('.'))
            store = Gio.ListStore.new(Gtk.FileFilter)
            store.append(flt)
            dlg.set_filters(store)
            dlg.set_initial_folder(Gio.File.new_for_path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or HOME))

            def got(d, res):
                try:
                    files = d.open_multiple_finish(res)
                except GLib.Error:
                    return
                add([files.get_item(i).get_path() for i in range(files.get_n_items()) if files.get_item(i).get_path()])
            dlg.open_multiple(self, None, got)

        def pick_folder(*_):
            dlg = Gtk.FileDialog(title='Ordner hinzufügen')

            def got(d, res):
                try:
                    f = d.select_folder_finish(res)
                except GLib.Error:
                    return
                if f and f.get_path():
                    add(diashow_pictures(f.get_path()))
            dlg.select_folder(self, None, got)

        for text, fn in (('Bilder hinzufügen', pick_files), ('Ordner hinzufügen', pick_folder)):
            b = Gtk.Button(label=text)
            b.add_css_class('openlink')
            b.connect('clicked', fn)
            add_row.append(b)
        for text, secs in self.INTERVALS:
            b = Gtk.Button(label=text)
            b.add_css_class('card')
            b.set_size_request(120, 48)
            b.connect('clicked', lambda _b, v=secs: (sel.update(secs=v), refresh()))
            cards.append(b)
            chips.append(b)

        def go():
            chosen = [x for x in sel['pics'] if x in sel['on']]
            s._jobs = lambda: diashow_jobs(chosen, sel['secs'], dark=feder_pictures(True) if sorted(chosen) == sorted(feder_pictures()) else None)
            self.run_steps([s], back='home')
        go_btn = button('Starten', 'main', go, 236)
        btns = [button('Abbrechen', 'second', lambda: self.go('home'), 236)]
        if chk_diashow() == 'ok':
            btns.append(button('Diashow aus', 'second', lambda: self.run_steps(
                [Step('diashow-aus', s.cat, 'Diashow aus', 'A', '', lambda: 'offen', diashow_undo)], back='home'), 236))
        p.buttons(*btns, go_btn)
        rebuild()
        self.put('assist', p)

    def a_recovery(self):
        """LUKS-Wiederherstellungsschlüssel: entsteht nur im Terminal, Assistant sieht und speichert ihn nie.
        Der Haken kommt erst, wenn der Schlüssel nachweislich in der Festplatte steht."""
        s = self.step('wiederherstellung')
        stamp = RECOVERY_STAMP
        os.makedirs(os.path.dirname(stamp), exist_ok=True)
        cmd = ('dev=$(sudo blkid -t TYPE=crypto_LUKS -o device | head -n1); '
               'if [ -z "$dev" ]; then echo "Keine verschlüsselte Festplatte gefunden."; '
               'else echo "Gib gleich dein Festplatten-Passwort ein (klappt es nicht: y und z vertauschen)."; echo; '
               'if sudo systemd-cryptenroll --recovery-key "$dev" && sudo cryptsetup luksDump "$dev" | grep -q systemd-recovery; then '
               f'touch "{stamp}"; echo; echo "Fertig: Der Schlüssel oben ist jetzt gültig. Speichere ihn in deinem Passwortmanager."; '
               'else echo; echo "Es wurde kein Schlüssel angelegt. Schließ das Fenster und versuch es in Assistant noch einmal."; fi; fi; echo; '
               'read -r -p "Schlüssel sicher abgelegt? Dann Enter drücken, das Fenster leert sich. "; clear')

        def check_existing():
            # schon vorher (z. B. im Terminal) erzeugt: einmal mit Bestätigung nachsehen
            s._jobs = lambda: [Job('root', 'Wiederherstellungsschlüssel wird gesucht', ['luks-recovery-check'])]

            def after(ok):
                if ok:
                    open(stamp, 'w').close()
                    s.check()
                second()
            self.run_steps([s], after=after)

        def second():
            ok = os.path.exists(stamp)
            if ok:
                q = self.assist_page('lock', OCHER, 'Wiederherstellungsschlüssel · Schritt 2 von 2',
                                     ('Schreib den Schlüssel auf' if pm_name() == 'Keiner' else f'Speichere den Schlüssel in {pm_name()}'),
                                     ('Bewahr ihn sicher und getrennt vom Laptop auf.' if pm_name() == 'Keiner' else
                                      'Als sichere Notiz, zum Beispiel „Festplatte Laptop“. Prüf am Handy, ob du ihn dort siehst.'),
                                     ring_steps=(2, 2))

                def done():
                    s.check()
                    self.go('steps')
                q.buttons(None if pm_name() == 'Keiner' else button(f'{pm_name()} öffnen', 'second', open_pm, 236),
                          button('Erledigt', 'main', done, 236))
            else:
                q = self.assist_page('key', RASP, 'Wiederherstellungsschlüssel',
                                     'Noch kein Schlüssel gefunden',
                                     'Öffne das Terminal und gib dort dein Festplatten-Passwort ein. '
                                     'Hast du ihn schon anders erzeugt, kann Assistant nachsehen.', ring_steps=(1, 2))
                q.buttons(button('Nachsehen', 'second', check_existing, 236), button('Terminal öffnen', 'main', open_term, 236))
            self.put('assist2', q)

        def open_term():
            self.recheck = True
            if not terminal(cmd):
                first('Kein Terminal gefunden. Installiere die App „Ptyxis“ und versuch es noch einmal.')

        def first(note=''):
            p = self.assist_page('key', PETROL, 'Wiederherstellungsschlüssel · Schritt 1 von 2',
                                 'Erzeuge einen zweiten Schlüssel für die Festplatte',
                                 note or 'Im Terminal gibst du dein Festplatten-Passwort ein. Der Schlüssel erscheint dort nur einmal. '
                                 'Dein Passwort bleibt gültig.', ring_steps=(1, 2))
            p.buttons(button('Terminal öffnen', 'second', open_term, 236), button('Weiter', 'main', second, 236))
            self.put('assist', p)
        first()

    def a_secureboot(self):
        """Secure Boot lässt sich nur im BIOS einschalten: prüfen, Anleitung, Neustart ins BIOS erst nach Bestätigung."""
        s = self.step('secureboot')
        if secureboot_state():
            p = self.assist_page('shield', GREEN, 'Secure Boot', 'Secure Boot ist eingeschaltet',
                                 'Unter Einstellungen → Datenschutz und Sicherheit → Gerätesicherheit sollte die Warnung jetzt weg sein.')
            p.buttons(button('Fertig', 'main', lambda: (s.check(), self.go('steps')), 236))
            self.put('assist', p)
            return
        bad = secureboot_blockers()
        if bad:
            p = self.assist_page('shield', RASP, 'Secure Boot · Prüfung', 'Noch nicht einschalten',
                                 'Diese Treiber würden mit Secure Boot nicht mehr laden: ' + ', '.join(bad) +
                                 '. Frag zuerst Claude, wie es mit ihnen weitergeht.', ring_steps=(1, 3))
            p.buttons(button('Zurück', 'main', lambda: self.go('steps'), 236))
            self.put('assist', p)
            return

        def third():
            q = self.assist_page('power', OCHER, 'Secure Boot · Schritt 3 von 3', 'Jetzt ins BIOS neu starten?',
                                 'Speichere vorher alles, was offen ist. Der Laptop startet sofort neu und öffnet das BIOS. '
                                 'Startet Fedora danach nicht: Secure Boot im BIOS wieder ausschalten.', ring_steps=(3, 3))

            def reboot():
                code, out = run(['systemctl', 'reboot', '--firmware-setup'], 30)
                if code != 0:
                    log(f'Neustart ins BIOS: {out.strip()}')
                    e = self.assist_page('power', RASP, 'Secure Boot', 'Neustart ins BIOS hat nicht geklappt',
                                         'Starte neu und drück beim Lenovo-Logo F2 (oder Fn+F2).', ring_steps=(3, 3))
                    e.buttons(button('Zurück', 'main', lambda: self.go('steps'), 236))
                    self.put('assist3', e)
            q.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236),
                      button('Ins BIOS neu starten', 'main', reboot, 236))
            self.put('assist3', q)

        def second():
            q = self.assist_page('shield', PETROL, 'Secure Boot · Schritt 2 von 3', 'So geht es im BIOS',
                                 'Reiter „Security“ → „Secure Boot“ auf Enabled. Gibt es „Allow Microsoft 3rd Party UEFI CA“, '
                                 'ebenfalls einschalten. Nichts mit „Clear“ oder „Keys“ ändern. Mit F10 speichern. '
                                 'Merk dir das oder fotografier es mit dem Handy.', ring_steps=(2, 3))
            q.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), button('Verstanden', 'main', third, 236))
            self.put('assist2', q)

        p = self.assist_page('shield', GREEN, 'Secure Boot · Schritt 1 von 3', 'Prüfung bestanden',
                             'Secure Boot ist aus, und alle Treiber sind von Fedora signiert. Der Ruhezustand bleibt danach '
                             'normalerweise gesperrt, die Bereitschaft geht weiter.', ring_steps=(1, 3))
        p.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), button('Weiter', 'main', second, 236))
        self.put('assist', p)

    def a_manual(self, s):
        title, btn, action = MANUAL.get(s.id, (s.explain, 'Öffnen', None))

        def do_open():
            self.recheck = True
            if isinstance(action, str):  # Flatpak-App, wird bei Bedarf installiert
                if flatpak_ok(action):
                    start(open_flatpak(action))
                else:
                    s._jobs = lambda: flatpak_job(action, btn.replace(' öffnen', ''))
                    self.run_steps([s], after=lambda ok: (start(open_flatpak(action)) if ok else None, self.a_manual(s)))
            elif action:
                action()

        def done():
            mark(s.id)
            s.check()
            self.go('steps')
        p = self.assist_page('brush', GREEN, s.name, title)
        p.buttons(button(btn, 'second', do_open, 236), button('Erledigt', 'main', done, 236))
        self.put('assist', p)
