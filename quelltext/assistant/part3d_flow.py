
# ---------------------------------------------------------------- Einrichtung (1.1.0) und Startseite „Einstellungen“

# Ablauf (Lia, 28.12.2026): Preparation läuft nach einer Bestätigung ohne weiteres Eingreifen durch.
PHASES = [('Preparation', PETROL), ('Authentication', GREEN), ('Credentials', OCHER), ('Cloud Integration', PETROL),
          ('Secure Boot', RASP)]
PREP_GROUPS = [
    ('Design', ['hintergrund', 'mauszeiger', 'dock', 'dockhide', 'leiste', 'dockfarbe', 'uebersicht', 'pfeiltasten', 'vollbildruhe', 'dockzahlen',
                'perfection', 'tiling', 'uhr', 'arbeitsflaechen', 'papirus', 'schnellmenue']),
    ('Energie', ['energie', 'akku', 'akkuprozent']),
    ('System', ['updates', 'ton', 'tastatur', 'startbildschirm', 'inter', 'skalierung', 'barrierefreiheit', 'zuklappen', 'wecken']),
    ('Apps', ['flathub', 'brave', 'claude', 'discord', 'proton', 'steam', 'capture', 'control', 'editor', 'faceid',
              'files', 'notes', 'office', 'printer', 'webapps', 'bravehintergrund']),
    ('Abschluss', ['firefox', 'standardbrowser', 'autostart', 'symbole', 'ordnen']),
]
PREP_IDS = [i for _, ids in PREP_GROUPS for i in ids]
PREP_SUMMARY = {'Design': 'Hintergrund, Mauszeiger, Dock, Symbole, Erweiterungen',
                'Energie': 'Energiesparen, Akku schonen, Akku in Prozent',
                'System': 'Updates, Tastatur, Startbildschirm, Inter, Anzeige, Zuklappen, Wecken',
                'Apps': 'Flathub, alle Apps und Web-Apps',
                'Abschluss': 'Firefox, Apps beim Anmelden, Feder-Symbole, App-Übersicht ordnen'}
PHASE_STEPS = {1: ['finger', 'gesicht'], 2: ['passwortmanager', 'bitwarden', 'wiederherstellung'], 3: ['cloud', 'cloudsystem', 'verschluesseln', 'tresor'],
               4: ['secureboot']}
PHASE_TEXT = ['Design, Energie, System, Apps', 'Finger, Gesicht', 'Passwortmanager, Wiederherstellungsschlüssel',
              'Cloud einbinden, System, Tresor', 'Neustart ins BIOS, optional']

# Passwortmanager: Name, Flatpak, Startdatei für „Apps beim Anmelden“
PASSWORD_MANAGERS = [('Bitwarden', 'com.bitwarden.desktop'), ('1Password', 'com.onepassword.OnePassword'),
                     ('Proton Pass', 'me.proton.Pass'), ('KeePassXC', 'org.keepassxc.KeePassXC'), ('Keiner', None)]
AUTOSTART_APPS += [('1Password', ('com.onepassword.OnePassword.desktop', '1password.desktop')),
                   ('Proton Pass', ('me.proton.Pass.desktop', 'proton-pass.desktop')),
                   ('KeePassXC', ('org.keepassxc.KeePassXC.desktop',))]

CAT_ICON.update({'Passwortmanager': ('key', OCHER), 'Apps': ('apps', OCHER)})

CSS = CSS + b'''
.side { background-color: rgba(255,255,255,.34); border-radius: 22px 0 0 22px; }
button.siderow { background: none; box-shadow: none; border-radius: 14px; min-height: 46px; padding: 0 16px; }
button.siderow:hover { background-color: rgba(255,255,255,.55); }
button.siderow.sel { background-color: rgba(255,255,255,.85); }
.sidename { font-size: 16px; font-weight: 500; }
.siderow.sel .sidename { font-weight: 650; }
.krow { min-height: 56px; padding: 2px 0; }
button.krowbtn { background: none; box-shadow: none; border-radius: 14px; min-height: 56px; padding: 2px 12px; margin: 0 -12px; }
button.krowbtn:hover { background-color: rgba(255,255,255,.6); }
button.pill.soft { background: rgba(23,119,124,.12); color: #17777C; }
button.pill.soft:hover { background: rgba(23,119,124,.2); }
button.linkchip { background-color: rgba(255,255,255,.62); color: #17777C; border-radius: 999px; font-size: 13px; font-weight: 600;
  padding: 5px 14px; min-height: 0; box-shadow: none; }
button.linkchip:hover { background-color: rgba(255,255,255,.9); }
.hero { background-color: rgba(255,255,255,.78); border-radius: 16px; padding: 18px 22px; }
.heroicon { background-color: rgba(23,119,124,.08); border-radius: 999px; }
.flatrow { padding: 6px 18px; min-height: 44px; }
.profname { font-size: 18px; font-weight: 650; color: #1F2B2D; }
.bgtile { background-color: rgba(255,255,255,.72); border-radius: 8px; }
.bgtiletext { font-size: 13px; font-weight: 600; color: #3B4C4F; }
.bgmore { background-color: rgba(31,43,45,.45); border-radius: 8px; }
.bgmoretext { color: #FFFFFF; font-size: 16px; font-weight: 700; }
.hintcard { background-color: #FFFFFF; color: #1F2B2D; border-radius: 12px; padding: 8px 14px; font-size: 14px; font-weight: 500;
  box-shadow: 0 6px 22px rgba(31,43,45,.16), 0 1px 3px rgba(31,43,45,.10); }
.tint-hidrive { background-color: rgba(176,125,26,.13); border-radius: 999px; }
.tint-gdrive { background-color: rgba(35,145,106,.13); border-radius: 999px; }
.tint-onedrive { background-color: rgba(46,111,176,.12); border-radius: 999px; }
.tint-dropbox { background-color: rgba(52,92,170,.12); border-radius: 999px; }
.tint-nextcloud { background-color: rgba(27,140,145,.13); border-radius: 999px; }
.tint-webdav { background-color: rgba(122,139,139,.14); border-radius: 999px; }
.heroname { font-size: 22px; font-weight: 650; }
.sechead { font-size: 15px; font-weight: 650; color: #1F2B2D; }
.kcard { background-color: rgba(255,255,255,.72); border-radius: 12px; padding: 10px 18px; min-height: 52px; }
button.kcardbtn { background: none; box-shadow: none; padding: 0; border-radius: 12px; }
button.kcardbtn:hover .kcard, button.kcardbtn:hover .hero { background-color: rgba(255,255,255,.95); }
.groupname { font-size: 21px; font-weight: 600; }
.stepname { font-size: 12px; color: #5D6D6E; }
.stepname.now { color: #1F2B2D; font-weight: 600; }
button.radio { background: none; box-shadow: none; border-radius: 14px; padding: 8px 12px; min-height: 0; }
button.radio:hover { background-color: rgba(255,255,255,.6); }
'''

# Entwurf „ohne Kasten“ (Lia 28.12.): A ganz ohne, B nur Auswahl und Eingabefelder mit Fläche
FLAT_COMMON = b'''
.side { background-color: transparent; }
button.siderow.sel { background-color: transparent; box-shadow: inset 3px 0 0 #17777C; border-radius: 0; }
button.siderow.sel .sidename { color: #17777C; }
button.siderow:hover { background-color: rgba(255,255,255,.35); }
.kcard { background-color: transparent; border-radius: 12px; }
button.kcardbtn:hover .kcard, button.kcardbtn:hover .hero { background-color: rgba(255,255,255,.45); }
.hero { background-color: transparent; }
.sechead { color: #5D6D6E; font-size: 13px; font-weight: 700; letter-spacing: .4px; }
.bgtile { background-color: transparent; box-shadow: inset 0 0 0 1.5px rgba(31,43,45,.18); }
'''
FLAT_A = b'''
.heroicon { background-color: transparent; }
button.pill.soft { background: none; color: #17777C; padding: 4px 6px; }
button.pill.soft:hover { background: none; color: #0F5B5F; }
button.linkchip { background: none; padding: 4px 6px; }
button.second { background: none; color: #1F2B2D; }
button.second:hover { background: rgba(255,255,255,.35); }
button.card { background-color: transparent; }
button.card:hover { background-color: rgba(255,255,255,.35); }
button.card.sel { background-color: transparent; box-shadow: inset 0 -3px 0 #17777C; border-radius: 0; }
button.card.sel .cardname { color: #17777C; }
entry { background-color: transparent; box-shadow: inset 0 -1.5px 0 rgba(31,43,45,.3); border-radius: 0; }
entry:focus-within { box-shadow: inset 0 -2px 0 #17777C; outline: none; }
'''
FLAT_B = b'''
button.card { background-color: transparent; }
button.card:hover { background-color: rgba(255,255,255,.4); }
button.card.sel { background-color: rgba(255,255,255,.8); box-shadow: inset 0 0 0 2px #17777C; }
'''
# Lia 28.12. („So übernehmen“): Mischung aus der Usability-Prüfung, alle Texte ≥ 4,5:1
FLAT_M = b'''
.side { background-color: transparent; }
button.siderow:hover { background-color: rgba(255,255,255,.45); }
button.siderow.sel { background-color: rgba(255,255,255,.85); }
.heroicon { background-color: transparent; }
.hero { background-color: transparent; }
.sechead { color: #46575A; font-size: 13px; font-weight: 700; letter-spacing: .4px; }
.kgroup { background-color: rgba(255,255,255,.72); border-radius: 14px; }
.kgroup .kcard { background-color: transparent; border-radius: 0; }
.kgroup button.kcardbtn { border-radius: 0; }
.kgroup button.kcardbtn:hover .kcard { background-color: rgba(255,255,255,.6); }
.ksep { background-color: rgba(31,43,45,.09); min-height: 1px; margin-left: 62px; margin-right: 18px; }
button.pill.soft { background: rgba(23,119,124,.16); color: #0F6468; }
button.pill.soft:hover { background: rgba(23,119,124,.26); }
button.linkchip { background-color: rgba(255,255,255,.72); color: #0F6468; }
.stepname { color: #34474A; }
button.card { background-color: rgba(255,255,255,.6); box-shadow: inset 0 0 0 1px rgba(31,43,45,.10); }
button.card:hover { background-color: rgba(255,255,255,.8); }
button.card.sel { background-color: rgba(255,255,255,.92); box-shadow: inset 0 0 0 2.5px #17777C; }
.bgtile { background-color: rgba(255,255,255,.72); }
.loginstd { background-color: #1d1d20; border-radius: 8px; }
button.colordot { background: none; box-shadow: none; padding: 4px 6px; border-radius: 12px; }
button.colordot:hover { background-color: rgba(255,255,255,.5); }
button.colordot.sel .dotfill { box-shadow: 0 0 0 3px rgba(255,255,255,.95), 0 0 0 5px #17777C; }
.dotname { font-size: 12px; color: #46575A; }
.warntext { color: #9A6A0F; }
.warnmark { color: #B58118; font-weight: 800; font-size: 17px; }
.bignum { font-size: 64px; font-weight: 700; color: #1F2B2D; }
entry.fsearch, searchbar entry, .fsearch { border-radius: 12px; min-height: 40px; background-color: rgba(255,255,255,.7); box-shadow: none; border: none; }
.fsearch:focus-within { background-color: rgba(255,255,255,.92); box-shadow: inset 0 0 0 2px rgba(23,119,124,.45); }
button.hitrow { background: none; box-shadow: none; border-radius: 12px; padding: 12px 18px; }
button.hitrow:hover { background-color: rgba(23,119,124,.07); }
.kgroup .flash, box.flash, .flash { background-color: rgba(23,119,124,.16); border-radius: 12px; transition: background-color 400ms ease-out; }
'''
if os.environ.get('FA_FLAT') in ('A', 'B'):
    CSS = CSS + FLAT_COMMON + (FLAT_A if os.environ['FA_FLAT'] == 'A' else FLAT_B)
else:
    CSS = CSS + FLAT_M


def _grouped(box):
    """Ein Kasten je Abschnitt mit Trennlinien (statt einem je Zeile)."""
    g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    g.add_css_class('kgroup')
    box.append(g)

    def add(w):
        if g.get_first_child() is not None:
            sp = Gtk.Box()
            sp.add_css_class('ksep')
            g.append(sp)
        g.append(w)
    return add



def open_app(cmd, step_id):
    """Eigene App öffnen, fehlt sie: über Assistant installieren."""
    def f(self=None):
        exe = shutil.which(cmd) or os.path.join(HOME, '.local/bin', cmd)
        if os.path.exists(exe):
            start([exe])
        elif APP_WIN[0]:
            APP_WIN[0].run_steps([APP_WIN[0].step(step_id)], back='home')
    return f


APP_WIN = [None]
# Karten, die direkt das Einrichtungsfenster öffnen
SETUP_WINDOWS = {
    'finger': lambda: settings_panel('users', 'system users'),
    'gesicht': open_app('faceid', 'faceid'),
}
# Verknüpfungen oben je Bereich: eigene Apps und die passende Seite der GNOME-Einstellungen
CAT_LINKS = {
    # Einstellen geht in Assistant vor; Links nur, wo es nicht anders geht (Lia 28.12.)
    # (Text, Aktion, öffnet etwas außerhalb von Assistant)
    'System': [('Control', open_app('feder-control', 'control'), True), ('Tastatur', lambda: APP_WIN[0].a_layout(), False),
               ('Bildschirme', lambda: settings_panel('display'), True),
               ('Profil sichern', lambda: APP_WIN[0].profile_save(), False), ('Profil laden', lambda: APP_WIN[0].profile_load(), False)],
}


def pm_name():
    return STATE.get('wahl', {}).get('passwortmanager', 'Bitwarden')


def pm_flatpak():
    return dict(PASSWORD_MANAGERS).get(pm_name())


def open_pm():
    fp = pm_flatpak()
    if fp and flatpak_ok(fp):
        start(open_flatpak(fp))
    elif pm_name() == 'Bitwarden' and has('bitwarden'):
        start(['bitwarden'])


def mark_circle(state, size=22):
    """Kreis für Fortschrittslisten: done (grüner Haken), now (Petrol), sonst leer."""
    a = Gtk.DrawingArea(content_width=size, content_height=size, valign=Gtk.Align.CENTER)

    def draw(_a, cr, w, h):
        r = size / 2 - 1.5
        if state == 'done':
            cr.set_source_rgb(0x23 / 255, 0x91 / 255, 0x6A / 255)
            cr.arc(w / 2, h / 2, r + 1, 0, 6.2832)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.set_line_width(2.2)
            cr.move_to(w * .3, h * .52)
            cr.line_to(w * .45, h * .66)
            cr.line_to(w * .72, h * .36)
            cr.stroke()
        elif state == 'fail':  # Ocker mit Ausrufezeichen: Phase lief durch, aber nicht alles hat geklappt
            cr.set_source_rgb(0xB5 / 255, 0x81 / 255, 0x18 / 255)
            cr.arc(w / 2, h / 2, r + 1, 0, 6.2832)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.set_line_width(max(1.6, size / 11))
            cr.move_to(w / 2, h * .27)
            cr.line_to(w / 2, h * .58)
            cr.stroke()
            cr.arc(w / 2, h * .72, max(1.0, size / 16), 0, 6.2832)
            cr.fill()
        elif state == 'now':
            cr.set_source_rgb(0x1B / 255, 0x8C / 255, 0x91 / 255)
            cr.set_line_width(3)
            cr.arc(w / 2, h / 2, r, 0, 4.7)
            cr.stroke()
        else:
            cr.set_source_rgb(0xC5 / 255, 0xD0 / 255, 0xCF / 255)
            cr.set_line_width(2)
            cr.arc(w / 2, h / 2, r, 0, 6.2832)
            cr.stroke()
    a.set_draw_func(draw)
    return a


def _flow_go(self, name):
    """In der Einrichtung führt „zurück zu den Schritten“ zum nächsten Schritt des Ablaufs."""
    if name == 'steps' and self.flow is not None:
        GLib.idle_add(lambda: (self.flow_next(), False)[1])
        return
    if name in ('steps', 'home'):
        self.build_home()
        return
    self.stack.set_visible_child_name(name)


def _flow_show_steps(self, cat, show=True):
    if cat == 'Anwendungen':
        cat = 'Apps'
    self.tab = cat if cat in CATS else self.tab
    if show and self.flow is None:
        self.build_home()
    elif self.flow is None and self.stack.get_visible_child_name() == 'home':
        self.build_home()


_orig_put = Window.put


def _flow_put(self, name, widget, show=True):
    if self.flow is not None and isinstance(widget, Page) and name != 'home':
        widget.add_overlay(self.stepper(self.flow['phase']))
    _orig_put(self, name, widget, show)


Window.go = _flow_go
Window.show_steps = _flow_show_steps
Window.put = _flow_put
Window.flow = None
Window.tab = 'Design'


def _stepper(self, cur):
    box = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=18, can_target=False)
    for i, (name, _c) in enumerate(PHASES):
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5, width_request=118)
        st = 'done' if i < cur else ('now' if i == cur else '')
        if st == 'done' and self.flow is not None and any(
                (x in self.flow['failed'] or x in self.flow.get('offen', {}))
                and next((s.status for s in self.steps if s.id == x), 'offen') not in ('ok', 'hide') for x in self.phase_ids(i)):
            st = 'fail'
        if i == len(PHASES) - 1 and cur >= i:  # Secure Boot ist freiwillig: kein drehender Kreis auf der Fertig-Seite
            sbs = next((s.status for s in self.steps if s.id == 'secureboot'), 'hide')
            st = '' if sbs in ('hide', 'passt-nicht') or self.phase_open(i) else 'done'  # ohne UEFI: kein Haken
        c = mark_circle(st, 18)
        c.set_halign(Gtk.Align.CENTER)
        col.append(c)
        col.append(label(name, 'stepname now' if st == 'now' else 'stepname', center=True))
        box.append(col)
    return box


Window.stepper = _stepper


def phase_ids(self, p):
    ids = list(PREP_IDS) if p == 0 else list(PHASE_STEPS.get(p, []) if isinstance(PHASE_STEPS, dict) else PHASE_STEPS[p])
    if p == 2:
        ids += ['passwortmanager', 'bitwarden']
    return ids


Window.phase_ids = phase_ids


# ---------- Startseite
def prep_open(self):
    return [self.step(i) for i in PREP_IDS if any(s.id == i for s in self.steps) and self.step(i).status in ('offen', 'testen')]


def prep_done(self):
    if STATE.get('preparation-fertig'):
        return True
    rest = [s for s in self.prep_open() if s.id != 'updates']
    return self.checked and not rest


def _build_home(self):
    if not self.checked:
        p = Page(self)
        lk = Ladekreis(120)
        lk.set_margin_top(300)
        p.body.append(lk)
        self.put('home', p)
        return
    if not self.prep_done():
        self.home_welcome()
    else:
        self.home_settings()


def home_welcome(self):
    p = Page(self)
    ring = Ring(180)
    ring.set_margin_top(150)
    ring.add('g', icon('feather', PETROL, 64, 1.3))
    ring.set('ok', 'g')
    p.body.append(ring)
    p.heading('Willkommen', '', top=28)
    p.buttons(button('Einrichtung starten', 'main', lambda: self.setup_overview(), 300))
    self.put('home', p)


def home_settings(self):
    APP_WIN[0] = self
    cat = self.tab if self.tab in CATS else 'Design'
    self.tab = cat
    page = Page(self)
    split = Gtk.Box()
    side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, width_request=300, hexpand=False)
    side.set_hexpand(False)
    side.add_css_class('side')
    self._rowmap = {}
    lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin_top=70, margin_start=26, margin_end=26)
    se = Gtk.SearchEntry(placeholder_text='')
    se.add_css_class('fsearch')
    se.set_margin_bottom(14)
    se.set_text(getattr(self, '_query', os.environ.get('FA_SUCHE', '') if TEST else ''))
    se.set_key_capture_widget(self)  # direkt lostippen
    self._search_entry = se

    def _unfocus():  # GTK gibt dem Suchfeld sonst beim Öffnen den Fokus, dann blinkt der Strich dauernd
        f = self.get_focus()
        if f is not None and not se.get_text() and (f is se or f.is_ancestor(se)):
            self.set_focus(None)
        return False
    GLib.timeout_add(60, _unfocus)
    GLib.timeout_add(400, _unfocus)
    lst.append(se)
    for c in CATS:
        if not self.visible(c):
            continue
        b = Gtk.Button()
        b.add_css_class('siderow')
        if c == cat:
            b.add_css_class('sel')
        inner = Gtk.Box(spacing=14)
        g, col = CAT_ICON.get(c, ('system', PETROL))
        inner.append(icon(g, col, 22))
        n = label(c, 'sidename')
        n.set_hexpand(True)
        inner.append(n)
        if self.open_count(c):
            inner.append(dot(OCHER, 7))
        b.set_child(inner)
        b.connect('clicked', lambda _b, c=c: (setattr(self, 'tab', c), self.build_home()))
        lst.append(b)
    side.append(lst)
    side.append(Gtk.Box(vexpand=True))
    left = [s for p in range(1, 5) for s in self.phase_open(p) if s.id != 'secureboot']
    if self.prep_open() or left:
        sb = button('Einrichtung fortsetzen', 'second', lambda: self.setup_overview(), 248)
        sb.set_halign(Gtk.Align.CENTER)
        side.append(sb)
    side.append(Gtk.Box(height_request=34))
    split.append(side)
    right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, margin_start=50, margin_end=56)
    kopf = os.environ.get('FA_KOPF') or 'C'  # Lia 28.12.: Kopf ohne Kasten, Entwurf C (A/B nur für Entwürfe)
    if kopf:
        return self.home_settings_entwurf(kopf, cat, page, split, right)
    h = label(cat, 'h1')
    h.set_margin_top(76)
    right.append(h)
    self.h_sub = label('', 'sub')
    self.h_sub.set_visible(False)
    right.append(self.h_sub)
    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_end=10)
    hero = self.konfig_hero(cat)
    hero.set_margin_top(16)
    content.append(hero)
    rows = self.konfig_rows(cat)
    rows.set_margin_top(14)
    rows.set_margin_bottom(30)
    content.append(rows)
    sw = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
    sw.set_child(content)
    right.append(sw)
    split.append(right)
    page.body.append(split)
    split.set_vexpand(True)
    self.put('home', page)


def _bg_thumb(self, w, h):
    uri = gget(BG, 'picture-uri') or ''
    path = urllib.parse.unquote(uri[7:]) if uri.startswith('file://') else ''
    if chk_diashow() == 'ok' or not os.path.isfile(path):
        pics = sorted(glob.glob(os.path.join(DIASHOW_DIR, '*.jpg')) + glob.glob(os.path.join(DIASHOW_DIR, '*.png')))
        path = pics[0] if pics else bg_paths(BACKGROUNDS[0][1])[0]
    area = Gtk.DrawingArea(content_width=w, content_height=h, valign=Gtk.Align.CENTER)
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, w * 2, h * 2, False)

        def draw(_a, cr, ww, hh, pb=pb):
            r = 14
            cr.new_sub_path()
            cr.arc(ww - r, r, r, -1.5708, 0)
            cr.arc(ww - r, hh - r, r, 0, 1.5708)
            cr.arc(r, hh - r, r, 1.5708, 3.1416)
            cr.arc(r, r, r, 3.1416, 4.7124)
            cr.close_path()
            cr.clip()
            cr.scale(ww / pb.get_width(), hh / pb.get_height())
            Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
            cr.paint()
        area.set_draw_func(draw)
    except GLib.Error:
        pass
    return area


class _RatioArea(Gtk.DrawingArea):
    """Zeichenfläche, die mit der Breite wächst und immer 16:9 bleibt."""
    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, orientation, for_size):
        if orientation == Gtk.Orientation.HORIZONTAL:
            return 160, self._nat_w, -1, -1
        w = for_size if for_size > 0 else self._nat_w
        # im normalen Fenster wie bisher (feste Höhe), erst bei viel Platz 16:9
        h = round(w * 9 / 16) if w > 420 else self._nat_h
        return h, h, -1, -1


def _pic(path, w, h, sel=False, grow=False, ratio=False):
    if ratio:
        area = _RatioArea(hexpand=True, valign=Gtk.Align.START)
        area._nat_w = w
        area._nat_h = h
    else:
        area = Gtk.DrawingArea(content_width=w, content_height=h, hexpand=grow)
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, max(w, 700) * 2 if grow else w * 2, -1, True)
    except GLib.Error:
        return area

    def draw(_a, cr, ww, hh):
        r = 12 if ww > 200 else 8

        def rr(x, y, w2, h2, r2):
            cr.new_sub_path()
            cr.arc(x + w2 - r2, y + r2, r2, -1.5708, 0)
            cr.arc(x + w2 - r2, y + h2 - r2, r2, 0, 1.5708)
            cr.arc(x + r2, y + h2 - r2, r2, 1.5708, 3.1416)
            cr.arc(x + r2, y + r2, r2, 3.1416, 4.7124)
            cr.close_path()
        cr.save()
        rr(0, 0, ww, hh, r)
        cr.clip()
        sc = max(ww / pb.get_width(), hh / pb.get_height())  # füllen, mittig zuschneiden
        cr.translate((ww - pb.get_width() * sc) / 2, (hh - pb.get_height() * sc) / 2)
        cr.scale(sc, sc)
        Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
        cr.paint()
        cr.restore()
        if sel:
            rr(1.5, 1.5, ww - 3, hh - 3, r - 1)
            cr.set_source_rgb(0x1B / 255, 0x8C / 255, 0x91 / 255)
            cr.set_line_width(3)
            cr.stroke()
    area.set_draw_func(draw)
    return area


def _bg_gallery(self):
    """Entwurf: großes Bild links, daneben kleine Bilder (Diashow: alle Bilder, sonst die anderen Motive)."""
    BW, BH, SW, SH = 330, 186, 100, 56
    wide = (os.environ.get('FA_WIDE') or 'a') if TEST else 'a'
    if wide:  # Vollbild A: großes Bild wächst in 16:9 (B nur Entwurf)
        if wide == 'b':
            SW, SH = 176, 99
    mode = os.environ.get('FA_BG', '')
    if not mode:
        mode = 'dia' if chk_diashow() == 'ok' and diashow_local() else 'ohne'
    box = Gtk.Box(spacing=14, hexpand=True)
    grid = Gtk.Grid(column_spacing=10, row_spacing=9, valign=Gtk.Align.START)

    def tile(child, onclick):
        b = Gtk.Button(hexpand=child.get_hexpand())
        b.add_css_class('kcardbtn')
        b.set_child(child)
        b.connect('clicked', lambda *_: onclick())
        return b

    def texttile(glyph, text, w):
        t = Gtk.Box(spacing=8, width_request=w, height_request=SH, halign=Gtk.Align.CENTER)
        t.add_css_class('bgtile')
        inner = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
        inner.append(icon(glyph, TEXT2, 18))
        inner.append(label(text, 'bgtiletext'))
        t.append(inner)
        return t
    open_bg = lambda: self.start_assist(self.step('hintergrund'))
    open_dia = lambda: self.start_assist(self.step('diashow'))
    if mode.startswith('dia'):
        pics = (sorted(glob.glob(os.path.join(os.environ['FA_BG_DIR'], '*.jpg'))) if os.environ.get('FA_BG_DIR')
                else diashow_local())
        box.append(tile(_pic(pics[0], BW, BH, grow=True, ratio=bool(wide)), open_dia))
        cells = pics if len(pics) <= 6 else pics[:5]
        for i, p in enumerate(cells):
            grid.attach(tile(_pic(p, SW, SH, sel=(i == 0)), open_dia), i % 2, i // 2, 1, 1)
        if len(pics) > 6:
            more = Gtk.Overlay()
            more.set_child(_pic(pics[5], SW, SH))
            veil = Gtk.Box(halign=Gtk.Align.FILL, valign=Gtk.Align.FILL)
            veil.add_css_class('bgmore')
            n = label(f'+{len(pics) - 5}', 'bgmoretext', center=True)
            n.set_hexpand(True)
            veil.append(n)
            more.add_overlay(veil)
            grid.attach(tile(more, open_dia), 1, 2, 1, 1)
    else:
        dark = style_dark()
        uri = gget(BG, 'picture-uri-dark' if dark else 'picture-uri') or gget(BG, 'picture-uri') or ''
        cur = urllib.parse.unquote(uri[7:]) if uri.startswith('file://') else ''
        if not os.path.isfile(cur) or cur.endswith('.xml'):
            cur = bg_paths(BACKGROUNDS[0][1])[0]
        box.append(tile(_pic(cur, BW, BH, grow=True, ratio=bool(wide)), open_bg))
        stem_of = lambda p: os.path.basename(p).rsplit('-', 1)[0]
        others = [bg_paths(stem)[1 if dark else 0] for _n, stem in BACKGROUNDS if stem != stem_of(cur)]
        for i, p in enumerate(others[:3]):
            grid.attach(tile(_pic(p, SW, SH), open_bg), i % 2, i // 2, 1, 1)
        grid.attach(tile(texttile('image', 'Eigenes', SW), open_bg), 1, 1, 1, 1)
        grid.attach(tile(texttile('history', 'Diashow', SW * 2 + 10), open_dia), 0, 2, 2, 1)
    box.append(grid)
    return box


def _avatar(path, size, letter):
    area = Gtk.DrawingArea(content_width=size, content_height=size, valign=Gtk.Align.CENTER)
    pb = None
    if path and os.path.isfile(path):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size * 2, size * 2, False)
        except GLib.Error:
            pb = None

    def draw(_a, cr, w, h):
        cr.arc(w / 2, h / 2, w / 2, 0, 6.2832)
        if pb is not None:
            cr.save()
            cr.clip()
            cr.scale(w / pb.get_width(), h / pb.get_height())
            Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
            cr.paint()
            cr.restore()
        else:
            cr.set_source_rgba(0x1B / 255, 0x8C / 255, 0x91 / 255, .14)
            cr.fill()
            cr.set_source_rgb(0x17 / 255, 0x77 / 255, 0x7C / 255)
            cr.select_font_face('Inter', 0, 1)
            cr.set_font_size(w * .42)
            ext = cr.text_extents(letter)
            cr.move_to(w / 2 - ext.width / 2 - ext.x_bearing, h / 2 - ext.height / 2 - ext.y_bearing)
            cr.show_text(letter)
    area.set_draw_func(draw)
    return area


def _profile_head(self):
    """Entwurf: Profilbild rund, daneben Name und „Ändern“."""
    name = os.environ.get('FA_NAME') or GLib.get_real_name() or USER
    if name in ('', 'Unknown'):
        name = USER
    path = os.environ.get('FA_AVATAR') or f'/var/lib/AccountsService/icons/{USER}'
    box = Gtk.Box(spacing=18, margin_top=14, margin_bottom=6, hexpand=True)
    box.append(_avatar(path, 72, name[:1].upper()))
    nl = label(name, 'profname')
    nl.set_hexpand(True)
    box.append(nl)
    ch = Gtk.Button(halign=Gtk.Align.END, valign=Gtk.Align.CENTER, margin_end=18)
    ch.add_css_class('linkchip')
    cb = Gtk.Box(spacing=6)
    cb.append(label('Ändern'))
    cb.append(icon('out', PETROL, 14, 1.8))
    ch.set_child(cb)
    ch.connect('clicked', lambda *_: settings_panel(('users', 'system users')))
    box.append(ch)
    return box


def link_rows(self, cat):
    """Verknüpfungen als normale Zeilen (Entwurf)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    links = CAT_LINKS.get(cat, [])
    if not links:
        return None
    h = label('Mehr', 'sechead')
    h.set_margin_top(22)
    h.set_margin_bottom(6)
    box.append(h)
    add = _grouped(box)
    glyphs = {'Control': 'system', 'Tastatur': 'keyboard', 'Bildschirme': 'monitor', 'Profil sichern': 'download', 'Profil laden': 'history'}
    for txt, fn, ext in links:
        inner = Gtk.Box(spacing=16)
        ib = Gtk.Box(width_request=28, valign=Gtk.Align.CENTER)
        ib.append(icon(glyphs.get(txt, 'system'), TEXT2, 22, 1.5))
        inner.append(ib)
        inner.append(text_rows(txt, ''))
        inner.append(icon('out' if ext else 'chev', MUTED, 18, 1.8))
        inner.add_css_class('kcard')
        b = Gtk.Button()
        b.add_css_class('kcardbtn')
        b.set_child(inner)
        b.connect('clicked', lambda *_b, f=fn: f())
        add(b)
    return box


def home_settings_entwurf(self, kopf, cat, page, split, right):
    g, col = CAT_ICON.get(cat, ('system', PETROL))
    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_end=10)
    value = ''  # aktueller Wert stünde gleich darunter in der ersten Zeile
    if kopf == 'A':  # Symbol + Titel auf dem Verlauf, dann gleich die Zeilen
        hb = Gtk.Box(spacing=16, margin_top=76)
        hb.append(icon(g, col, 34, 1.6))
        hb.append(label(cat, 'h1'))
        right.append(hb)
    elif kopf == 'B':  # nur Titel; bei Aussehen das Hintergrundbild ohne Karte, anklickbar
        h = label(cat, 'h1')
        h.set_margin_top(76)
        right.append(h)
        if cat == 'Design':
            b = Gtk.Button(halign=Gtk.Align.START)
            b.add_css_class('kcardbtn')
            b.set_child(self._bg_thumb(560, 150))
            b.set_margin_top(18)
            b.connect('clicked', lambda *_: self.start_assist(self.step('hintergrund')))
            content.append(b)
    else:  # C: großes Symbol (bei Aussehen das Bild) links, Titel und aktueller Wert daneben, ohne Kasten
        hb = Gtk.Box(spacing=22, margin_top=60, halign=Gtk.Align.START)
        if cat == 'Design':  # Lia 28.12.: Symbol wie die anderen, Bild darunter wie Entwurf B
            if True:  # Lia 28.12.: großes Bild + kleine Bilder daneben
                gal = self._bg_gallery()
                gal.set_margin_top(12)
                content.append(gal)
            else:
                b = Gtk.Button(halign=Gtk.Align.START)
                b.add_css_class('kcardbtn')
                b.set_child(self._bg_thumb(560, 150))
                b.set_margin_top(12)
                b.connect('clicked', lambda *_: self.start_assist(self.step('hintergrund')))
                content.append(b)
        if True:
            circ = Gtk.Box(halign=Gtk.Align.START, valign=Gtk.Align.CENTER, width_request=80, height_request=80, hexpand=False)
            circ.add_css_class('heroicon')
            ib = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
            ib.append(icon(g, col, 36, 1.4))
            circ.append(ib)
            hb.append(circ)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        t.append(label(cat, 'h1'))
        if value:
            t.append(label(value, 'row-detail'))
        hb.append(t)
        right.append(hb)
    if cat == 'Anmeldung':  # Lia 28.12.: Profilbild, Name, „Ändern“ rechts
        content.append(self._profile_head())
    rows = self.konfig_rows(cat)
    rows.set_margin_top(10)
    content.append(rows)
    lr = self.link_rows(cat)
    if lr:
        content.append(lr)
    content.set_margin_bottom(30)
    self.h_sub = label('', 'sub')
    sw = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
    wide = (os.environ.get('FA_WIDE') or 'a') if TEST else 'a'
    if wide:  # Lia 28.12. (Vollbild A): Inhalt mit Höchstbreite, mittig in der rechten Fläche (Kopf geht mit)
        maxw = 820 if wide == 'a' else 1240
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        hb_ = right.get_last_child()
        if hb_ is not None:
            right.remove(hb_)
            outer.append(hb_)
        outer.append(content)
        sw.set_child(Adw.Clamp(maximum_size=maxw, tightening_threshold=maxw, child=outer))
    else:
        sw.set_child(content)
    right.append(sw)
    self._settings_sw = sw
    split.append(self._search_wrap(right))
    page.body.append(split)
    split.set_vexpand(True)
    self.put('home', page)
    if TEST and os.environ.get('FA_JUMP') and not getattr(self, '_fa_jump_done', False):
        self._fa_jump_done = True
        self._jump = os.environ['FA_JUMP']
    jump = getattr(self, '_jump', None)
    if jump:
        self._jump = None
        GLib.timeout_add(250, lambda: (self._flash_row(jump), False)[1])


def konfig_detail(self, s):
    w = STATE.get('wahl', {})
    if s.status == 'offen' and fail_reason(s.id):
        return fail_reason(s.id)
    if s.id == 'passwortmanager' and s.status == 'offen' and w.get('passwortmanager') not in (None, 'Keiner'):
        return f"{w['passwortmanager']} · nicht installiert"
    if s.id == 'mauszeiger' and s.status == 'ok':
        size = cursor_size_now()
        name = next((n for n, v in CURSOR_SIZES if v == size), f'{size} px')
        return (gget('org.gnome.desktop.interface', 'cursor-theme') or '') + ' · ' + name
    if s.id == 'hintergrund' and s.status == 'ok':
        if chk_diashow() == 'ok':
            return 'Diashow'
        stem = w.get('hintergrund')
        uri = gget(BG, 'picture-uri') or ''
        for n, st in BACKGROUNDS:
            if st in uri:
                return 'Feder ' + n
        return 'Eigenes Bild' if uri else ''
    if s.id == 'autostart' and s.status == 'ok':
        on = [n for n, _src, _dst, o in autostart_candidates() if o]
        return ', '.join(on) if on else 'Keine'
    if s.id == 'firefox' and s.status == 'ok':
        return 'Linie'
    if s.id == 'passwortmanager' and s.status == 'ok':
        return pm_name()
    if s.id == 'cloudsystem':
        c = cloud_choice()
        return 'Keine' if c is not None and not c.get('dir') else (c or {}).get('name', '')
    if s.id == 'cloud' and s.status == 'ok':
        return ', '.join(sorted({os.path.basename(p) for r, p, u, sub in cloud_dirs() if os.path.ismount(p)}))
    if s.id == 'dockgroesse' and s.status == 'ok':
        px = dock_size()
        return next((n for n, v in DOCK_SIZES if v == px), f'{px} px')
    if s.id == 'energie' and s.status == 'ok':
        bat, ac = power_now()
        return f'Akku {power_text(bat)} · Strom {power_text(ac)}'
    if s.id == 'updates' and STATE.get('updates_um'):
        return 'Zuletzt ' + time.strftime('%d.%m. %H:%M', time.localtime(STATE['updates_um']))
    if s.id == 'webapps' and s.status == 'ok':
        return ', '.join(n for wid, n, _u, _k in all_webapps() if webapp_on(wid)) or 'Keine'
    if s.status == 'passt-nicht':
        return {'skalierung': 'Kein Laptop-Bildschirm', 'schnellmenue': 'Fehlt in dieser Version',
                'pfeiltasten': 'Fehlt in dieser Version', 'vollbildruhe': 'Fehlt in dieser Version'}.get(s.id, 'Passt nicht zu deiner GNOME-Version')
    return ''


WAIT_TEXT = {'tresor': 'Tresor unter Cloud', 'webapps': 'Brave', 'bravehintergrund': 'Brave', 'dockzahlen': 'Dash to Dock', 'dockfarbe': 'Dash to Dock',
             'dockhide': 'Dash to Dock', 'dockmulti': 'Dash to Dock'}
SECTIONS = {
    'Design': [('Hintergrund und Zeiger', ['hintergrund', 'diashow', 'mauszeiger']),
                 ('Dock', ['dock', 'dockgroesse', 'dockhide', 'vollbildruhe', 'dockmulti', 'dockfarbe', 'dockzahlen']),
                 ('Oberfläche', ['leiste', 'schnellmenue', 'appuebersicht', 'pfeiltasten', 'arbeitsflaechen', 'uhr', 'symbolschrift', 'designopt'])],
    'Apps': [('Allgemein', ['flathub', 'standardbrowser', 'autostart', 'webapps', 'bravehintergrund']),
             ('Feder-Apps', ['capture', 'control', 'editor', 'faceid', 'files', 'notes', 'office', 'printer', 'tresor']),
             ('Weitere Apps', ['firefox', 'brave', 'claude', 'discord', 'proton', 'steam', 'chiaki'])],
    'System': [('Updates', ['updates']), ('Anzeige und Ton', ['skalierung', 'barrierefreiheit', 'ton']), ('Energie', ['energie', 'akku', 'akkuprozent', 'zuklappen', 'wecken']),
               ('Start und Sicherheit', ['tastatur', 'startbildschirm', 'secureboot'])],
    'Anmeldung': [('Entsperren', ['finger', 'gesicht']), ('Passwörter', ['passwortmanager', 'bitwarden', 'wiederherstellung']),
                  ('Design', ['anmeldebild', 'anmeldehintergrund'])],  # Lia 28.12.: Passwortmanager unter Anmeldung
    'Cloud': [('', ['cloud', 'cloudsystem', 'verschluesseln'])],
}


STEP_GLYPH = {
    'hintergrund': 'image', 'diashow': 'image', 'mauszeiger': 'pointer', 'dock': 'apps', 'dockhide': 'apps', 'dockmulti': 'monitor',
    'dockfarbe': 'brush', 'dockzahlen': 'apps', 'dockgroesse': 'apps', 'leiste': 'monitor', 'uebersicht': 'search', 'uhr': 'history', 'arbeitsflaechen': 'monitor', 'papirus': 'star',
    'symbole': 'feather', 'ordnen': 'apps', 'pfeiltasten': 'keyboard', 'vollbildruhe': 'monitor', 'startbildschirm': 'lock', 'perfection': 'brush', 'quick': 'system', 'tiling': 'monitor',
    'flathub': 'download', 'ton': 'speaker', 'bravehintergrund': 'power', 'standardbrowser': 'out', 'autostart': 'power', 'webapps': 'apps', 'updates': 'download', 'energie': 'power', 'akku': 'battery',
    'akkuprozent': 'battery', 'skalierung': 'monitor', 'barrierefreiheit': 'a11y', 'symbolschrift': 'feather', 'designopt': 'brush', 'appuebersicht': 'apps', 'schnellmenue': 'system', 'zuklappen': 'devices', 'wecken': 'plug', 'tastatur': 'keyboard', 'secureboot': 'shield',
    'inter': 'feather', 'finger': 'finger', 'gesicht': 'face', 'profilbild': 'image', 'anmeldebild': 'lock',
    'passwortmanager': 'key', 'bitwarden': 'lock', 'wiederherstellung': 'key', 'cloud': 'cloud', 'verschluesseln': 'lock',
}


def short_explain(text):
    t = (text or '').split('. ')[0].rstrip('.')
    return t if len(t) <= 70 else t[:68].rsplit(' ', 1)[0] + ' …'


def konfig_hero(self, cat):
    """Übersichtskarte oben (wie in den Windows-Einstellungen): Bild oder Symbol, Stand, Verknüpfungen."""
    hero = Gtk.Box(spacing=24)
    hero.add_css_class('hero')
    items = [x for x in self.visible(cat) if x.status != 'opt' and x.id not in HIDE_IN_SETTINGS]
    done = sum(1 for x in items if x.status == 'ok')
    if cat == 'Design':
        uri = gget(BG, 'picture-uri') or ''
        path = urllib.parse.unquote(uri[7:]) if uri.startswith('file://') else ''
        if chk_diashow() == 'ok' or not os.path.isfile(path):
            pics = sorted(glob.glob(os.path.join(DIASHOW_DIR, '*.jpg')) + glob.glob(os.path.join(DIASHOW_DIR, '*.png')))
            path = pics[0] if pics else bg_paths(BACKGROUNDS[0][1])[0]
        area = Gtk.DrawingArea(content_width=196, content_height=110, valign=Gtk.Align.CENTER)
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 392, 220, False)

            def draw(_a, cr, w, h, pb=pb):
                r = 12
                cr.new_sub_path()
                cr.arc(w - r, r, r, -1.5708, 0)
                cr.arc(w - r, h - r, r, 0, 1.5708)
                cr.arc(r, h - r, r, 1.5708, 3.1416)
                cr.arc(r, r, r, 3.1416, 4.7124)
                cr.close_path()
                cr.clip()
                cr.scale(w / pb.get_width(), h / pb.get_height())
                Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
                cr.paint()
            area.set_draw_func(draw)
        except GLib.Error:
            pass
        hero.append(area)
        main = self.konfig_detail(self.step('hintergrund')) or 'Hintergrund'
        sub = ''
    else:
        g, col = CAT_ICON.get(cat, ('system', PETROL))
        circ = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, width_request=96, height_request=96)
        circ.add_css_class('heroicon')
        ib = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
        ib.append(icon(g, col, 44, 1.4))
        circ.append(ib)
        hero.append(circ)
        main = {'Passwortmanager': pm_name(), 'Cloud': self.konfig_detail(self.step('cloud')) or 'Keine Cloud verbunden',
                'System': 'Laptop' if is_laptop() else 'PC'}.get(cat, cat)
        sub = ''
    t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER, hexpand=True)
    t.append(label(main, 'heroname'))
    if sub:
        t.append(label(sub, 'row-detail'))  # kein „n offen“ (Lia 28.12.)
    links = CAT_LINKS.get(cat, [])
    if links:
        lr = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, row_spacing=8, max_children_per_line=3, margin_top=12, halign=Gtk.Align.START, homogeneous=False)
        for txt, fn, ext in links:
            b = Gtk.Button()
            b.add_css_class('linkchip')
            inner = Gtk.Box(spacing=6)
            inner.append(Gtk.Label(label=txt))
            if ext:
                inner.append(icon('out', PETROL, 14))
            b.set_child(inner)
            b.connect('clicked', lambda *_b, f=fn: (setattr(self, 'recheck', True), f()))
            lr.append(b)
        t.append(lr)
    hero.append(t)
    if cat == 'Design':
        # Karte öffnet die Hintergrund-Auswahl
        hero.append(icon('chev', MUTED, 18, 1.8))
        b = Gtk.Button()
        b.add_css_class('kcardbtn')
        b.set_child(hero)
        b.connect('clicked', lambda *_: self.start_assist(self.step('hintergrund')))
        return b
    return hero


# Echte App-Symbole in den Zeilen (Lia 28.12.): Starter-ID, sonst gleicher Name in der App-Übersicht
APP_DESKTOP = {
    'firefox': ('org.mozilla.firefox', 'firefox'), 'brave': ('com.brave.Browser', 'brave-browser'), 'discord': ('com.discordapp.Discord', 'discord'),
    'proton': ('me.proton.Mail', 'proton-mail'), 'steam': ('com.valvesoftware.Steam', 'steam'),
    'chiaki': ('io.github.streetpea.Chiaki4deck',), 'claude': ('claude-desktop', 'Claude'),
    'control': ('io.github.lianehpixel.FederControl',), 'faceid': ('io.github.lianehpixel.FaceID',),
    'files': ('io.github.lianehpixel.FederFiles',), 'notes': ('io.github.lianehpixel.FederNote',),
    'office': ('feder-office', 'io.github.lianehpixel.FederOffice'), 'capture': ('io.github.lianehpixel.FederCapture', 'feder-capture'),
    'editor': ('io.github.lianehpixel.FederEditor', 'feder-editor'), 'printer': ('io.github.lianehpixel.FederPrinter', 'feder-printer'),
    'tresor': ('io.github.lianehpixel.FederTresor', 'feder-tresor'),
}
_APP_ICONS = {}
# Kurze Erklärung beim Drüberfahren, nur bei Apps (Lia 28.12.)
APP_TIPS = {
    'capture': 'Bildschirmfotos und Aufnahmen', 'control': 'Updates und Systempflege', 'editor': 'Texte bearbeiten',
    'faceid': 'Gesichtserkennung einrichten', 'files': 'Dateien mit Ordnerbildern', 'notes': 'Aufgaben und Notizen',
    'firefox': 'Browser im Feder-Design', 'office': 'Texte, Tabellen, Präsentationen', 'printer': 'Drucken und Scannen', 'tresor': 'Verschlüsselte Cloud-Ordner',
    'brave': 'Browser', 'claude': 'Claude am Laptop', 'discord': 'Chat und Sprache', 'proton': 'E-Mail',
    'steam': 'Spiele', 'chiaki': 'PS5 am Laptop spielen', 'webapps': 'Streaming und Maps als Apps',
    'autostart': 'Apps beim Anmelden starten', 'flathub': 'Quelle für Apps',
    # alle anderen Einstellungen (Lia 28.12.: Erklärung beim Drüberfahren überall, nur kurz)
    'hintergrund': 'Bild auf dem Schreibtisch', 'diashow': 'Hintergrundbild wechselt von selbst',
    'mauszeiger': 'Form und Größe des Mauszeigers', 'dock': 'Apps-Leiste am unteren Rand (Dash to Dock)',
    'dockgroesse': 'Größe der Symbole im Dock', 'dockhide': 'Dock erscheint erst am unteren Rand',
    'dockmulti': 'Dock auf jedem Bildschirm', 'dockfarbe': 'Dock passt sich dem Bild an',
    'dockzahlen': 'Keine Zahlen auf den Dock-Symbolen', 'leiste': 'Leiste oben erscheint erst am oberen Rand',
    'ordnen': 'Apps sinnvoll auf Seiten verteilen', 'pfeiltasten': 'In der Übersicht mit ← und → den Workspace wechseln',
    'vollbildruhe': 'Bei Vollbild Dock und Übersicht nur per Super-Taste',
    'uebersicht': 'Weicher, dunkler Hintergrund in der App-Übersicht', 'uhr': 'Uhr oben mit Wochentag und Sekunden',
    'arbeitsflaechen': 'Zweiter Bildschirm bleibt beim Wechsel stehen',
    'papirus': 'Einheitliche App-Symbole', 'symbole': 'Neue Symbole für viele Apps',
    'inter': 'Schrift der Oberfläche', 'perfection': 'Unnötige Teile der Oberfläche ausblenden (Just Perfection)',
    'quick': 'Schnellmenü oben rechts aufräumen', 'tiling': 'Fenster nebeneinander anordnen (Tiling Shell)',
    'updates': 'Fedora und Apps aktualisieren', 'energie': 'Wann der Laptop schlafen geht',
    'akku': 'Akku nicht ganz voll laden, hält länger', 'akkuprozent': 'Akkustand in Prozent oben',
    'zuklappen': 'Am Monitor zuklappen ohne Schlafen', 'appuebersicht': 'Apps sinnvoll auf Seiten verteilen, Hintergrund in der Übersicht weich und dunkler', 'designopt': 'Oberfläche aufräumen, Fenster nebeneinander einrasten', 'symbolschrift': 'App-Symbole Papirus und Feder, Schrift Inter', 'schnellmenue': 'Kacheln oben rechts: Farbe, Auswahl, Reihenfolge', 'skalierung': 'Größe von Schrift und Fenstern je Bildschirm', 'barrierefreiheit': 'Vorleser, Bildschirmtastatur, große Schrift und Co. aus', 'wecken': 'Am Dock anstecken weckt den Laptop',
    'tastatur': 'Tastatur für das Festplatten-Passwort', 'startbildschirm': 'Bild beim Festplatten-Passwort',
    'secureboot': 'Schutz beim Starten', 'finger': 'Mit dem Finger entsperren', 'gesicht': 'Mit dem Gesicht entsperren',
    'profilbild': 'Bild deines Kontos', 'anmeldebild': 'Mauszeiger und Uhr am Anmeldebildschirm',
    'passwortmanager': 'App für deine Passwörter', 'wiederherstellung': 'Zweiter Schlüssel für die Festplatte',
    'cloud': 'Cloud als Ordner in Files', 'verschluesseln': 'Verschlüsselter Ordner in der Cloud einrichten', 'cloudsystem': 'Wo „System“ liegt, für alle Apps', 'anmeldehintergrund': 'Bild hinter der Anmeldung',
}


def app_icon(s):
    if s.id in _APP_ICONS:
        return _APP_ICONS[s.id]
    found = None
    for did in APP_DESKTOP.get(s.id, ()):
        try:
            info = Gio.DesktopAppInfo.new(did + '.desktop')
        except TypeError:
            info = None
        if info and info.get_icon():
            found = info.get_icon()
            break
    if not found:
        want = {s.name.lower(), s.name.replace('Feder ', '').lower()}
        for info in Gio.AppInfo.get_all():
            if (info.get_name() or '').lower() in want and info.get_icon():
                found = info.get_icon()
                break
    _APP_ICONS[s.id] = found
    return found


def konfig_rows(self, cat):
    """Karten eines Bereichs, in Abschnitte gegliedert."""
    items = self.visible(cat)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    cols = None
    if TEST and os.environ.get('FA_WIDE') == 'b':
        cols = []
    seen = set()
    secs = SECTIONS.get(cat, [('', [])])
    for title, ids in secs + [('Weitere', None)]:
        group = [x for x in items if (x.id in ids if ids is not None else x.id not in seen)]
        seen |= {x.id for x in group}
        if not group:
            continue
        group = [x for x in group if not (x.status == 'ok' and x.id in HIDE_WHEN_OK) and x.id not in HIDE_IN_SETTINGS]
        if not group:
            continue
        if title and len(secs) > 1:
            h = label(title, 'sechead')
            h.set_margin_top(22)
            h.set_margin_bottom(6)
            box.append(h)
        add = None
        if cols is not None:  # Entwurf B: Abschnitte nebeneinander
            sec = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, width_request=480, valign=Gtk.Align.START)
            last = box.get_last_child()
            if last is not None and last.has_css_class('sechead'):
                box.remove(last)
                last.set_margin_top(14)
                sec.append(last)
            cols.append(sec)
            target = sec
        else:
            target = box
        for x in sorted(group, key=lambda x: ids.index(x.id) if ids and x.id in ids else 99):
            r = self.konfig_row(x)
            if r is not None:
                getattr(self, '_rowmap', {})[x.id] = r
                add = add or _grouped(target)
                add(r)
    if cols:
        # zwei Spalten, jeder Abschnitt in die gerade kürzere (nach Anzahl Zeilen), Reihenfolge bleibt erhalten
        grid = Gtk.Box(spacing=28, homogeneous=True)
        colbox = [Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.START) for _ in range(2)]
        load = [0, 0]

        def rows_in(sec):
            n, c = 0, sec.get_first_child()
            while c is not None:
                n += 1 if c.has_css_class('sechead') else 0
                g = c.get_first_child() if c.has_css_class('kgroup') else None
                while g is not None:
                    n += 0 if g.has_css_class('ksep') else 2
                    g = g.get_next_sibling()
                c = c.get_next_sibling()
            return n
        for sec in cols:
            i = 0 if load[0] <= load[1] else 1
            colbox[i].append(sec)
            load[i] += rows_in(sec)
        for cb in colbox:
            grid.append(cb)
        box.append(grid)
    return box


def reconnect_step(units):
    return Step('neu-verbinden', 'Cloud', 'Neu verbinden', 'A', '', lambda: 'offen',
                lambda: [Job('user', 'Wird neu verbunden', lambda: cloud_reconnect(units))])


def konfig_row(self, s):
    """Einheitliche Zeile: Name + aktueller Wert links, rechts genau ein Bedienelement."""
    act = None
    undo = getattr(s, 'undo', None)
    right = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
    detail = self.konfig_detail(s)
    off = cloud_offline() if s.id in ('cloud', 'cloudsystem') and not TEST else []
    if TEST and os.environ.get('FA_OFFLINE') and s.id == 'cloud':
        off = [('hidrive', HOME + '/HiDrive', 'hidrive-mount.service')]
    if s.id == 'cloudsystem' and off:
        c = cloud_choice() or {}
        off = [o for o in off if o[1] == c.get('dir')]
    if off:
        # tote oder getrennte Verbindung: direkt neu verbinden statt nur „nicht verbunden“
        detail = 'Nicht verbunden: ' + ', '.join(os.path.basename(o[1]) for o in off)
        b = Gtk.Button(label='Neu verbinden')
        b.add_css_class('pill')
        b.add_css_class('soft')
        units = [o[2] for o in off]
        b.connect('clicked', lambda *_: self.run_steps([reconnect_step(units)], back='home'))
        right.append(b)
    elif s.id in SETUP_WINDOWS and s.status not in ('hide', 'passt-nicht'):
        # ganze Karte öffnet das Fenster, in dem man es einrichtet
        if s.status != 'ok':
            right.append(label('Nicht eingerichtet', 'warntext'))
        right.append(icon('out', PETROL, 16))
        fn = SETUP_WINDOWS[s.id]
        act = lambda fn=fn: (setattr(self, 'recheck', True), fn())
    elif s.kind == 'A' and undo and s.status in ('ok', 'offen', 'opt') and not (s.id in CHANGEABLE and s.status == 'ok') \
            and not (s.status == 'offen' and fail_reason(s.id)):
        sw = Gtk.Switch(active=s.status == 'ok', valign=Gtk.Align.CENTER)

        def toggled(w, _p, s=s):
            if w.get_active() == (s.status == 'ok'):
                return
            if w.get_active():
                self.run_steps([s], back='home')
            else:
                def undo_checked(s=s):
                    def verify():
                        # Schalter muss danach wirklich aus sein, sonst als Fehler zeigen
                        return (False, 'Ist danach noch eingeschaltet.') if s.check() == 'ok' else (True, '')
                    return s.undo() + [Job('user', 'Wird geprüft', verify)]
                self.run_steps([Step(s.id + '-zurueck', s.cat, s.name + ' aus', 'A', s.explain, lambda: 'offen', undo_checked)], back='home')
        sw.connect('notify::active', toggled)
        right.append(sw)
    elif s.status == 'ok':
        open_cmd = s.open_cmd or (['feder-tresor'] if s.id == 'verschluesseln' and has('feder-tresor') else None)
        if s.id in CHANGEABLE:
            right.append(icon('chev', MUTED, 18, 1.8))
            act = lambda s=s: self.start_assist(s)
        elif s.id == 'updates':
            b = Gtk.Button(label='Aktualisieren')
            b.add_css_class('pill')
            b.add_css_class('soft')
            b.connect('clicked', lambda *_: self.run_steps([s], back='home'))
            right.append(b)
        elif open_cmd:
            b = Gtk.Button(label='Öffnen')
            b.add_css_class('openlink')
            b.connect('clicked', lambda *_: start(open_cmd))
            right.append(b)
        else:
            return None  # nichts einzustellen: kein nackter Haken (Lia 28.12.)
    elif s.status == 'wartet':
        right.append(label('Wartet auf ' + WAIT_TEXT.get(s.id, WAITS_FOR.get(s.id, '')), 'muted'))
    elif s.status == 'passt-nicht':
        right.append(label('Passt nicht', 'muted'))
    else:
        txt = 'Aktualisieren' if getattr(s, 'update', False) else 'Nochmal' if fail_reason(s.id) or (
            s.id == 'passwortmanager' and STATE.get('wahl', {}).get('passwortmanager') not in (None, 'Keiner')) else 'Einrichten'
        b = Gtk.Button(label=txt)
        b.add_css_class('pill')
        b.add_css_class('soft')
        if s.kind in 'AL' and s._jobs is not None:
            b.connect('clicked', lambda *_: self.run_steps([s], back='home'))
        else:
            b.connect('clicked', lambda *_: self.start_assist(s))
        right.append(b)
    inner = Gtk.Box(spacing=16)
    g = STEP_GLYPH.get(s.id, 'system')
    ib = Gtk.Box(width_request=28, valign=Gtk.Align.CENTER)
    gi_ = app_icon(s) if s.kind == 'L' or s.id == 'firefox' else None
    if gi_:
        img = Gtk.Image.new_from_gicon(gi_)
        img.set_pixel_size(28)
        ib.append(img)
    else:
        ib.append(icon(g, TEXT2, 22, 1.5))
    inner.append(ib)
    t = text_rows(s.name, detail)
    t.get_last_child().set_ellipsize(Pango.EllipsizeMode.END)
    if s.status == 'offen' and detail:  # offen mit Grund: Ocker statt Grau
        t.get_last_child().add_css_class('warntext')
    inner.append(t)
    inner.append(right)
    inner.add_css_class('kcard')
    tip = APP_TIPS.get(s.id)
    w = inner
    if act:
        w = Gtk.Button()
        w.add_css_class('kcardbtn')
        w.set_child(inner)
        w.connect('clicked', lambda *_: act())
    if tip:
        hover_hint(w, tip)
    return w


for _f in (prep_open, prep_done, home_welcome, home_settings, _bg_thumb, _bg_gallery, _profile_head, link_rows, home_settings_entwurf, konfig_detail, konfig_row, konfig_rows, konfig_hero):
    setattr(Window, _f.__name__, _f)
Window.build_home = _build_home


def _update_home(self):
    if self.stack.get_visible_child_name() == 'home' and self.flow is None:
        self.build_home()


Window.update_home = _update_home


# ---------- Ablauf
def phase_open(self, p):
    if p == 0:
        return self.prep_open()
    out = []
    for i in PHASE_STEPS[p]:
        if any(s.id == i for s in self.steps):
            s = self.step(i)
            if s.status in ('offen', 'testen', 'wartet') or (i == 'secureboot' and s.status == 'opt'):
                out.append(s)
    return out


def setup_overview(self):
    p = Page(self, back='home')
    h = label('Ablauf', 'h1', center=True)
    h.set_margin_top(84)
    p.body.append(h)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, halign=Gtk.Align.CENTER, margin_top=34)
    box.set_size_request(460, -1)
    for i, (name, col) in enumerate(PHASES):
        done = not self.phase_open(i)
        na = i == len(PHASES) - 1 and not any(s.id == 'secureboot' and s.status not in ('hide', 'passt-nicht') for s in self.steps)
        r = Gtk.Box(spacing=20, margin_top=8, margin_bottom=8)
        if done and not na:
            c = mark_circle('done', 38)
        else:
            c = Gtk.Label(label=str(i + 1))
            c.add_css_class('numdot')
            c.set_size_request(38, 38)
        r.append(c)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, valign=Gtk.Align.CENTER)
        t.append(label(name, 'row-name'))
        t.append(label('Nicht verfügbar' if na else 'Erledigt' if done else PHASE_TEXT[i], 'row-detail'))
        r.append(t)
        box.append(r)
    p.body.append(box)
    p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Starten', 'main', lambda: self.flow_start(), 236))
    self.put('setup', p)


def flow_start(self):
    self.flow = {'phase': 0, 'failed': {}, 'queue': None}
    if self.prep_open():
        self.prep_confirm()
    else:
        self.flow_next_phase()


def flow_next_phase(self):
    self.flow['phase'] += 1
    self.flow['queue'] = None
    if self.flow['phase'] >= 4:
        self.flow_finish()
        return
    self.flow_next()


def flow_next(self):
    """Nächster offener Schritt der aktuellen Phase, sonst nächste Phase."""
    f = self.flow
    if f is None:
        self.build_home()
        return
    ph = f['phase']
    if ph >= 4:
        self.flow_finish()
        return
    if f['queue'] is None:
        f['queue'] = [s.id for s in self.phase_open(ph)]
        if ph == 2 and f['queue'] and 'passwortmanager' not in f['queue']:
            f['queue'].insert(0, 'passwortmanager')  # Frage nach dem Passwortmanager immer zuerst
    cur = f.pop('current', None)
    if cur and cur not in f['failed']:  # zuletzt gezeigter Schritt: noch offen = übersprungen oder nicht fertig
        cs = self.step(cur)
        cs.check()
        if cs.status in ('offen', 'testen'):
            f.setdefault('offen', {})[cur] = True
    while f['queue']:
        sid = f['queue'].pop(0)
        f['current'] = sid
        if sid == 'passwortmanager':
            self.flow_pm()
            return
        s = self.step(sid)
        s.check()
        if s.status not in ('offen', 'testen', 'wartet'):
            continue
        if sid == 'tresor':
            if s.status == 'wartet':
                continue
            self.run_steps([s], after=lambda ok: self.flow_after_run([s], ok))
            return
        self.start_assist(s)
        return
    self.flow_next_phase()


def flow_after_run(self, steps, ok):
    for s in steps:
        s.check()
        if s.status in ('offen',) and not ok:
            self.flow['failed'][s.id] = True
    self.flow_next()


# ---------- Preparation
def prep_confirm(self):
    ask_kb = any(s.id == 'tastatur' for s in self.prep_open())
    sel = {'kb': None}
    p = Page(self, back=lambda: self.flow_cancel())
    ring = Ring(180)
    ring.set_margin_top(100)
    ring.add('g', icon('face', PETROL, 56, 1.3))
    ring.set('ok', 'g')
    p.body.append(ring)
    t = label('PREPARATION', 'tag', center=True)
    t.set_margin_top(24)
    p.body.append(t)
    p.heading('Einmal bestätigen', '', top=8)
    self.prep_status = p.sub
    if ask_kb:
        q = label('Hat dein Festplatten-Passwort y, z, Umlaute oder Sonderzeichen?', 'row-detail', center=True)
        q.set_margin_top(26)
        p.body.append(q)
        chips = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=10)
        cards = []

        def pick(v):
            sel['kb'] = v
            for c, val in cards:
                (c.add_css_class if val == v else c.remove_css_class)('sel')
            go.set_sensitive(True)
        for txt, val in (('Ja', 'englisch'), ('Nein', 'deutsch')):
            b = Gtk.Button(label=txt)
            b.add_css_class('card')
            b.set_size_request(120, 46)
            b.connect('clicked', lambda _b, v=val: pick(v))
            cards.append((b, val))
            chips.append(b)
        p.body.append(chips)

    def confirm():
        if ask_kb:
            STATE.setdefault('wahl', {})['tastatur'] = sel['kb']
            save_state(STATE)
            kb = self.step('tastatur')
            if sel['kb'] == 'deutsch':
                kb._jobs = lambda: [Job('root', 'Tastatur beim Start wird umgestellt', ['keymap-de']), Job('root', 'Startdateien werden neu gebaut', ['initramfs'])]
                kb.kind = 'A'
            else:
                kb.check()
        go.set_sensitive(False)
        self.prep_status.set_label('In die Kamera schauen oder Finger auflegen …')
        self.bg(RootSession.open, lambda ok: self.prep_run() if ok is True else self.prep_denied())
    go = button('Bestätigen', 'main', confirm, 236)
    go.set_sensitive(not ask_kb)
    p.buttons(button('Abbrechen', 'second', lambda: self.flow_cancel(), 236), go)
    self.put('confirm', p)


def prep_denied(self):
    self.prep_status.set_label('Bestätigung abgebrochen oder abgelehnt. Bitte nochmal.')
    btn = getattr(self.stack.get_child_by_name('confirm'), 'btnbox', None)
    if btn:
        btn.get_last_child().set_sensitive(True)


def flow_cancel(self):
    self.flow = None
    RootSession.close()
    self.refresh()
    self.build_home()


def prep_run(self):
    steps = [s for s in self.prep_open() if s.kind in 'AL' and s._jobs is not None]
    groups = [(g, [s for s in steps if s.id in ids]) for g, ids in PREP_GROUPS]

    def after(ok):
        for s in steps:
            if s.status in ('offen',):
                self.flow['failed'][s.id] = True
        STATE['preparation-fertig'] = True
        save_state(STATE)
        self.flow_next_phase()
    self.run_steps(steps, after=after, groups=groups)


# ---------- Credentials
def flow_pm(self):
    """Welcher Passwortmanager? Bitwarden bekommt danach das Entsperren mit Gesicht und Finger."""
    in_flow = self.flow is not None
    p = Page(self, back=(lambda: self.flow_next()) if in_flow else 'home')
    t = label('CREDENTIALS' if in_flow else 'PASSWORTMANAGER', 'tag', center=True)
    t.set_margin_top(110)
    p.body.append(t)
    h = label('Welchen Passwortmanager nutzt du?', 'h1', center=True)
    h.set_margin_top(8)
    p.body.append(h)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, halign=Gtk.Align.CENTER, margin_top=30)
    box.set_size_request(340, -1)
    sel = {'v': pm_name()}
    holders = []

    def pick(v):
        sel['v'] = v
        for holder, name in holders:
            clear(holder)
            holder.append(_radio_on() if name == v else mark_circle('', 20))
    for name, fp in PASSWORD_MANAGERS:
        b = Gtk.Button()
        b.add_css_class('radio')
        inner = Gtk.Box(spacing=16)
        holder = Gtk.Box(valign=Gtk.Align.CENTER)
        inner.append(holder)
        sub = 'Entsperren mit Gesicht oder Finger' if name == 'Bitwarden' else ('Installiert' if fp and flatpak_ok(fp) else '')
        inner.append(text_rows(name, sub))
        b.set_child(inner)
        b.connect('clicked', lambda _b, v=name: pick(v))
        holders.append((holder, name))
        box.append(b)
    p.body.append(box)
    pick(sel['v'])

    def go():
        STATE.setdefault('wahl', {})['passwortmanager'] = sel['v']
        save_state(STATE)
        for i in ('passwortmanager', 'bitwarden'):
            self.step(i).check()
        if not in_flow and sel['v'] == 'Bitwarden' and self.step('bitwarden').status != 'ok':
            return self.start_assist(self.step('bitwarden'))  # Installieren und Entsperren mit Gesicht/Finger
        self.flow_install_pm()
    if in_flow:
        p.buttons(button('Weiter', 'main', go, 236))
    else:
        # Bitwarden hat keine eigene Zeile mehr: Öffnen und Entsperren hier (Lia 28.12.)
        btns = [button('Abbrechen', 'second', lambda: self.go('home'), 200)]
        fp = pm_flatpak()
        if fp and flatpak_ok(fp):
            btns.append(button('Öffnen', 'second', lambda: start(['flatpak', 'run', fp]), 200))
        if pm_name() == 'Bitwarden' and self.step('bitwarden').status == 'ok':
            btns.append(button('Entsperren', 'second', lambda: self.start_assist(self.step('bitwarden')), 200))
        btns.append(button('Übernehmen', 'main', go, 200))
        p.buttons(*btns)
    self.put('assist', p)


def _radio_on():
    a = Gtk.DrawingArea(content_width=20, content_height=20, valign=Gtk.Align.CENTER)

    def draw(_a, cr, w, h):
        cr.set_source_rgb(0x1B / 255, 0x8C / 255, 0x91 / 255)
        cr.set_line_width(2)
        cr.arc(10, 10, 8.5, 0, 6.2832)
        cr.stroke()
        cr.arc(10, 10, 4.5, 0, 6.2832)
        cr.fill()
    a.set_draw_func(draw)
    return a


def flow_install_pm(self):
    """Gewählten Passwortmanager installieren (Bitwarden installiert sein eigener Schritt mit Entsperren)."""
    name, fp = pm_name(), pm_flatpak()
    if not fp or name == 'Bitwarden' or flatpak_ok(fp):
        self.pm_autostart()
        self.step('passwortmanager').check()
        self.go('steps')
        return
    tmp = Step('pm', 'Anmeldung', name, 'L', '', lambda: 'ok' if flatpak_ok(fp) else 'offen',
               lambda: flatpak_job(fp, name))

    def after(ok):
        global _flatpaks
        _flatpaks = None
        if ok:
            self.pm_autostart()
        elif self.flow is not None:
            self.flow['failed']['passwortmanager'] = True
        self.step('passwortmanager').check()
        self.go('steps')
    self.run_steps([tmp], after=after)


def pm_autostart(self):
    for n, src, dst, on in autostart_candidates():
        if n == pm_name():
            autostart_set(src, dst, True)


# ---------- Abschluss
def flow_finish(self):
    self.flow['phase'] = 4
    RootSession.close()
    for s in self.steps:
        s.check()
    failed = [s for s in self.steps if s.id in self.flow['failed'] and s.status not in ('ok', 'hide')]
    left = [s for s in self.steps if s.id in self.flow.get('offen', {}) and s.status not in ('ok', 'hide')
            and s.id not in self.flow['failed'] and s.id != 'secureboot']
    sb = [s for s in self.phase_open(4)]
    todo = failed + left
    n = len(todo)
    p = Page(self)
    ring = Ring(150 if n else 180)
    ring.set_margin_top(90 if n else 100)
    if n:
        z = label(str(n), 'bignum')
        ring.add('n', z)
        ring.set('warn', 'n')
    else:
        ring.add('ok', icon('check', TEXT, 50, 1.4))
        ring.set('ok', 'ok')
    p.body.append(ring)
    if n:
        p.heading('Fast fertig', f'{n} Punkt ist offen.' if n == 1 else f'{n} Punkte sind offen.', top=20)
    else:
        p.heading('Fertig', 'Einmal ab- und anmelden.', top=24)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, halign=Gtk.Align.CENTER, margin_top=18)
    box.set_size_request(440, -1)

    def again(s):
        self.start_assist(s) if s.assist or s.kind == 'S' else self.run_steps([s], back='home')

    def reason(s):
        if s in failed:
            return fail_reason(s.id) or s.note or 'Hat nicht geklappt'
        if s.id in ('gesicht', 'finger'):
            return 'Noch nicht eingerichtet'
        return 'Übersprungen'
    for s in todo[:5]:
        b = Gtk.Button(label='Nochmal')
        b.add_css_class('openlink')
        b.connect('clicked', lambda _b, s=s: again(s))
        mark_ = label('!', 'warnmark')
        mark_.set_size_request(20, -1)
        box.append(row(mark_, s.name, reason(s)[:60], b))
    if n > 5:
        box.append(label(f'… und {n - 5} weitere unter Einstellungen', 'row-detail', center=True))
    for s in sb:
        sh = label('OPTIONAL', 'shd')
        sh.set_margin_top(14 if n else 0)
        box.append(sh)
        b = Gtk.Button(label='Starten')
        b.add_css_class('openlink')
        b.connect('clicked', lambda _b, s=s: self.start_assist(s))
        box.append(row(icon('shield', OCHER, 20), 'Secure Boot', 'Neustart ins BIOS', b))
    p.body.append(box)

    def later():
        self.flow = None
        self.build_home()

    def logout():
        self.flow = None
        start(['gnome-session-quit', '--logout'])
        self.build_home()

    def all_again():
        ab = [s for s in todo if not (s.assist or s.kind == 'S') and s._jobs is not None]
        rest = [s for s in todo if s not in ab]
        if ab:
            self.run_steps(ab, back='home', after=(lambda _ok: self.start_assist(rest[0])) if rest else None)
        elif rest:
            self.start_assist(rest[0])
    if n:
        p.buttons(button('Protokoll', 'second', lambda: open_url('file://' + LOG_FILE), 200),
                  button('Alle nochmal', 'second', all_again, 200),
                  button('Ab- und anmelden', 'main', logout, 200))
    else:
        p.buttons(button('Später', 'second', later, 236), button('Ab- und anmelden', 'main', logout, 236))
    self.put('done', p)


for _f in (phase_open, setup_overview, flow_start, flow_next_phase, flow_next, flow_after_run, prep_confirm, prep_denied,
           flow_cancel, prep_run, flow_pm, flow_install_pm, pm_autostart, flow_finish):
    setattr(Window, _f.__name__, _f)


# ---------- Hintergrund ändern
def a_background(self):
    p = Page(self, back='steps')
    h = label('Hintergrund', 'h1', center=True)
    h.set_margin_top(84)
    p.body.append(h)
    grid = Gtk.Grid(column_spacing=14, row_spacing=14, halign=Gtk.Align.CENTER, margin_top=44)
    cur = STATE.get('wahl', {}).get('hintergrund')
    for i, (name, stem) in enumerate(BACKGROUNDS):
        b = Gtk.Button()
        b.add_css_class('card')
        if stem == cur and chk_diashow() != 'ok':
            b.add_css_class('sel')
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        light, _dark = bg_paths(stem)
        tw, th = 168, 94
        area = Gtk.DrawingArea(content_width=tw, content_height=th)
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(light, tw * 2, th * 2, False)

            def draw(_a, cr, w, h, pb=pb):
                cr.scale(w / pb.get_width(), h / pb.get_height())
                Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
                cr.paint()
            area.set_draw_func(draw)
        except GLib.Error:
            pass
        box.append(area)
        box.append(label(name, 'cardname', center=True))
        b.set_child(box)

        def choose(_b, stem=stem):
            if chk_diashow() == 'ok':
                diashow_undo()
            set_background(stem)
            self.step('hintergrund').check()
            self.a_background()
        b.connect('clicked', choose)
        grid.attach(b, i, 0, 1, 1)
    p.body.append(grid)
    # Hell oder dunkel (die Feder-Motive wechseln mit)
    sl = label('Stil', 'sub', center=True)
    sl.set_margin_top(26)
    p.body.append(sl)
    chips = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=10)
    for text, dark in (('Hell', False), ('Dunkel', True)):
        c = Gtk.Button(label=text)
        c.add_css_class('card')
        c.set_size_request(130, 48)
        if style_dark() == dark:
            c.add_css_class('sel')
        c.connect('clicked', lambda _b, d=dark: (set_style(d), self.a_background()))
        chips.append(c)
    p.body.append(chips)

    def own(*_):
        dlg = Gtk.FileDialog(title='Bild wählen')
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
                f = d.open_finish(res)
            except GLib.Error:
                return
            if f and f.get_path():
                if chk_diashow() == 'ok':
                    for j in diashow_undo():
                        j.payload()
                set_own_background(f.get_path())
                self.step('hintergrund').check()
                self.go('home')
        dlg.open(self, None, got)
    p.buttons(button('Diashow', 'second', lambda: self.a_diashow(), 200),
              button('Eigenes Bild', 'second', own, 200),
              button('Fertig', 'main', lambda: self.go('home'), 200))
    self.put('assist', p)


def a_dock_size(self):
    s = self.step('dockgroesse')
    p = self.assist_page('apps', PETROL, 'Dock', 'Größe der Symbole', back='home')
    chips = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=30)
    cur = dock_size()
    for text, px in DOCK_SIZES:
        c = Gtk.Button(label=text)
        c.add_css_class('card')
        c.set_size_request(130, 52)
        if px == cur:
            c.add_css_class('sel')
        c.connect('clicked', lambda _b, v=px: (set_dock_size(v), s.check(), self.a_dock_size()))
        chips.append(c)
    p.body.append(chips)
    p.buttons(button('Fertig', 'main', lambda: self.go('home'), 236))
    self.put('assist', p)


Window.a_dock_size = a_dock_size

LAYOUTS = [('Deutsch', 'de'), ('Deutsch ohne Tottasten', 'de+nodeadkeys'), ('Englisch (US)', 'us'), ('Englisch international', 'us+intl')]


def layout_now():
    m = re.search(r"\('xkb', '([^']+)'\)", gget('org.gnome.desktop.input-sources', 'sources') or '')
    return m.group(1) if m else ''


def a_layout(self):
    """Tastaturbelegung nach der Anmeldung. Die Tastatur beim Start (Festplatten-Passwort) bleibt davon getrennt."""
    p = self.assist_page('keyboard', PETROL, 'Tastatur', 'Belegung', back='home')
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, halign=Gtk.Align.CENTER, margin_top=24)
    box.set_size_request(340, -1)
    cur = layout_now()
    for name, code in LAYOUTS:
        b = Gtk.Button()
        b.add_css_class('radio')
        inner = Gtk.Box(spacing=16)
        holder = Gtk.Box(valign=Gtk.Align.CENTER)
        holder.append(_radio_on() if code == cur else mark_circle('', 20))
        inner.append(holder)
        inner.append(text_rows(name, ''))
        b.set_child(inner)
        b.connect('clicked', lambda _b, c=code: (gset('org.gnome.desktop.input-sources', 'sources', f"[('xkb', '{c}')]"), self.a_layout()))
        box.append(b)
    p.body.append(box)
    p.buttons(button('Fertig', 'main', lambda: self.go('home'), 236))
    self.put('assist', p)


Window.a_layout = a_layout


Window.a_background = a_background
_orig_start_assist = Window.start_assist


def a_cloud_system(self):
    """Wahl der Cloud für „System“ (ohne Kästen wie Web-Apps B)."""
    p = Page(self, back='home')
    h = label('System', 'h1', center=True) if getattr(self, 'flow', None) is not None else label('Speicherort für System', 'h1', center=True)
    h.set_margin_top(84)
    p.body.append(h)
    col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, halign=Gtk.Align.CENTER, width_request=520)
    col.set_margin_top(26)
    ents = cloud_entries()
    if TEST and not ents:
        ents = [{'name': 'HiDrive', 'dir': HOME + '/HiDrive', 'unit': 'hidrive-mount.service'},
                {'name': 'Google Drive', 'dir': HOME + '/GoogleDrive', 'unit': 'gdrive-mount.service'}]
    cur = cloud_choice() or {}
    flow = getattr(self, 'flow', None) is not None
    if flow and not cur:
        mounted = [e for e in ents if os.path.ismount(e['dir']) or TEST]
        if len(mounted) == 1:
            cur = dict(mounted[0], neu=True)  # vorausgewählt, ein Klick auf Weiter genügt
    if flow:
        p.body.append(label('Back-up · Feder Notes · Icons · Screens · Settings · Installer', 'sub', center=True))
    group = None
    btns = []
    for e in ents + [None]:
        r = Gtk.Box(spacing=14)
        r.add_css_class('flatrow')
        r.append(icon('p-' + {'HiDrive': 'hidrive', 'Google Drive': 'gdrive', 'OneDrive': 'onedrive', 'Dropbox': 'dropbox',
                              'Nextcloud': 'nextcloud'}.get(e['name'], 'webdav') if e else 'monitor', TEXT2, 22))
        offline = e is not None and not (mount_connected(e['dir']) or TEST)
        sub = 'nicht verbunden' if offline else ''
        r.append(text_rows(e['name'] if e else 'Keine, alles bleibt auf dem Laptop', sub))
        if offline and e.get('unit'):
            nb = Gtk.Button(label='Neu verbinden', valign=Gtk.Align.CENTER)
            nb.add_css_class('pill')
            nb.add_css_class('soft')

            def again(_b, e=e):
                _b.set_sensitive(False)
                _b.set_label('Verbindet …')
                self.bg(lambda: cloud_reconnect([e['unit']]), lambda res: self.a_cloud_system())
            nb.connect('clicked', again)
            r.append(nb)
        cb = Gtk.CheckButton(valign=Gtk.Align.CENTER)
        if group:
            cb.set_group(group)
        group = group or cb
        cb.set_active((e or {}).get('dir') == cur.get('dir') if cur else False)
        r.append(cb)
        btns.append((cb, e))
        col.append(r)
    p.body.append(col)

    def leave():
        self.update_home()
        if flow:
            self.flow_next()
        else:
            self.go('home')

    def make_system(e):
        """True, wenn „System“ da ist (oder keine Cloud gewählt). Schlägt es fehl, bleibt die Wahl unverändert."""
        if not e:
            return True
        if not dir_readable(e['dir']):
            return False
        try:
            os.makedirs(os.path.join(e['dir'], 'System'), exist_ok=True)
        except OSError as ex:
            log(f'System in {e["name"]} anlegen: {ex}')
            return False
        try:
            screens_to_cloud()
        except OSError:
            pass
        return True

    def failed(e):
        if flow:
            self.flow['failed']['cloudsystem'] = True
        q = self.assist_page('cloud', RASP, 'System', '„System“ ließ sich nicht anlegen',
                             f"{e['name']} ist gerade nicht erreichbar.")
        q.buttons(button('Überspringen', 'second', leave, 236), button('Nochmal', 'main', self.a_cloud_system, 236))
        self.put('assist', q)

    def apply():
        e = next((e for cb, e in btns if cb.get_active()), 'x')
        if e == 'x':
            return leave()
        if (e or {}).get('dir') == cur.get('dir') and not cur.get('neu'):
            return leave() if make_system(e) else failed(e)
        old = cur.get('dir')
        if e is None or not old or cur.get('neu') or not os.path.isdir(os.path.join(old, 'System')):
            if not make_system(e):
                return failed(e)
            cloud_choice_write(e)
            return leave()
        q = Page(self, back='home')
        t = label('„System“ mitnehmen?', 'h1', center=True)
        t.set_margin_top(110)
        q.body.append(t)
        q.body.append(label(f"Von {cur.get('name', 'der alten Cloud')} nach {e['name']}. In der alten Cloud bleibt alles.", 'sub', center=True))

        def copy():
            stp = Step('systemkopie', 'Cloud', 'System kopieren', 'A', '', lambda: 'offen', lambda: system_copy_jobs(old, e))
            if flow:
                self.run_steps([stp], after=lambda ok: self.flow_after_run([], ok))
            else:
                self.run_steps([stp], back='home')

        def nocopy():
            if not make_system(e):
                return failed(e)
            cloud_choice_write(e)
            leave()
        q.buttons(button('Nicht kopieren', 'second', nocopy, 236), button('Kopieren', 'main', copy, 236))
        self.put('assist', q)
    if flow:
        p.buttons(button('Überspringen', 'second', lambda: self.flow_next(), 236), button('Weiter', 'main', apply, 236))
    else:
        p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Übernehmen', 'main', apply, 236))
    self.put('assist', p)


Window.a_cloud_system = a_cloud_system


def a_login_bg(self):
    """Anmeldebild wählen: Standard, Feder-Motive (dunkle Fassung, weiße Schrift bleibt lesbar), eigenes Bild."""
    p = Page(self, back='home')
    h = label('Hintergrundbild', 'h1', center=True)
    h.set_margin_top(84)
    p.body.append(h)
    cur = STATE.get('wahl', {}).get('anmeldebild', 'standard' if not os.path.exists(LOGIN_BG_DCONF) else '')
    sel = {'v': cur, 'own': None}
    flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=3,
                       column_spacing=14, row_spacing=14, halign=Gtk.Align.CENTER, homogeneous=True)
    flow.set_margin_top(26)
    cards = []

    def pick(v):
        sel['v'] = v
        for c, cv in cards:
            (c.add_css_class if cv == v else c.remove_css_class)('sel')

    def card(v, child, name):
        b = Gtk.Button()
        b.add_css_class('card')
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.append(child)
        box.append(label(name, 'cardname', center=True))
        b.set_child(box)
        b.connect('clicked', lambda *_: pick(v) if v != 'eigenes' else choose())
        cards.append((b, v))
        flow.append(b)
        return b
    std = Gtk.Box(width_request=176, height_request=99)
    std.add_css_class('loginstd')
    card('standard', std, 'Standard')
    for name, stem in BACKGROUNDS:
        card(stem, _pic(bg_paths(stem)[1], 176, 99), name)
    own_area = Gtk.Box(width_request=176, height_request=99, halign=Gtk.Align.CENTER)
    own_area.add_css_class('bgtile')
    oi = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
    oi.append(icon('image', TEXT2, 26))
    own_area.append(oi)
    own_btn = card('eigenes', own_area, 'Eigenes Bild')

    def choose():
        dlg = Gtk.FileDialog(title='Bild für die Anmeldung')
        flt = Gtk.FileFilter()
        flt.set_name('Bilder')
        for m in ('image/jpeg', 'image/png', 'image/webp'):
            flt.add_mime_type(m)
        store = Gio.ListStore.new(Gtk.FileFilter)
        store.append(flt)
        dlg.set_filters(store)

        def done(d, res):
            try:
                fobj = d.open_finish(res)
            except GLib.Error:
                return
            sel['own'] = fobj.get_path()
            box = own_btn.get_child()
            box.remove(box.get_first_child())
            box.prepend(_pic(sel['own'], 176, 99))
            pick('eigenes')
        dlg.open(self, None, done)
    pick(cur)
    p.body.append(flow)

    def apply():
        v = sel['v']
        if v == cur and v != 'eigenes':
            return self.go('home')
        if v == 'standard':
            jobs = [Job('root', 'Anmeldebild wird zurückgestellt', ['anmeldehintergrund-weg']),
                    Job('user', 'Sperrbildschirm wird zurückgestellt', lambda: sperrbild_set(False))]
        else:
            src = sel['own'] if v == 'eigenes' else bg_paths(v)[1]
            if not src:
                return
            holder = {}

            def prep():
                try:
                    holder['f'] = login_bg_prepare(src, v == 'eigenes')
                    return True, ''
                except (GLib.Error, OSError) as e:
                    return False, f'Bild lässt sich nicht lesen: {e}'
            jobs = [Job('user', 'Bild wird vorbereitet', prep),
                    Job('root', 'Anmeldebild wird gesetzt', lambda: ['anmeldehintergrund', holder['f']] if 'f' in holder else None),
                    Job('user', 'Sperrbildschirm wird eingerichtet', lambda: sperrbild_set(True))]

        def remember():
            STATE.setdefault('wahl', {})['anmeldebild'] = v
            save_state(STATE)
            return True, ''
        jobs.append(Job('user', 'Wahl gemerkt', remember))
        stp = Step('anmeldebild-wahl', 'Anmeldung', 'Anmeldebild', 'A', '', lambda: 'offen', lambda: jobs)
        self.run_steps([stp], back='home')
    p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Übernehmen', 'main', apply, 236))
    self.put('assist', p)


Window.a_login_bg = a_login_bg


def a_scale(self):
    """Skalierung je Bildschirm. Nur Stufen, die GNOME für die Auflösung anbietet; GNOME fragt danach selbst nach."""
    p = Page(self, back='home')
    h = label('Skalierung', 'h1', center=True)
    h.set_margin_top(84)
    p.body.append(h)
    st = disp_state() if not TEST else {
        'mons': {'eDP-1': {'conn': 'eDP-1', 'name': 'Laptop', 'builtin': True, 'scales': [1.0, 1.25, 1.3333333, 1.5, 1.75, 2.0]},
                 'DP-2': {'conn': 'DP-2', 'name': 'Philips 27"', 'builtin': False, 'scales': [1.0, 1.25, 1.5, 1.75, 2.0]}},
        'lms': [{'conns': ['eDP-1'], 'scale': 1.3333333}, {'conns': ['DP-2'], 'scale': 1.0}]}
    if not st or not st['lms']:
        p.body.append(label('Keine Bildschirme gefunden', 'dim', center=True))
        p.buttons(button('Zurück', 'second', lambda: self.go('home'), 236))
        return self.put('assist', p)
    wahl = {}
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22, halign=Gtk.Align.CENTER)
    box.set_margin_top(30)
    for lm in st['lms']:
        m = st['mons'][lm['conns'][0]]
        wahl[m['conn']] = lm['scale']
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        row.append(label('Laptop' if m['builtin'] else m['name'], 'sechead'))
        chips = Gtk.Box(spacing=8)
        btns = []

        def pick(conn, sc, mine):
            wahl[conn] = sc
            for b, v in mine:
                (b.add_css_class if abs(v - sc) < 0.01 else b.remove_css_class)('sel')
        for sc in m['scales']:
            b = Gtk.Button(label=f'{round(sc * 100)} %')
            b.add_css_class('card')
            b.set_size_request(84, 40)
            btns.append((b, sc))
            b.connect('clicked', lambda _b, c=m['conn'], v=sc, mine=btns: pick(c, v, mine))
            chips.append(b)
        pick(m['conn'], lm['scale'], btns)
        row.append(chips)
        box.append(row)
    p.body.append(box)

    def apply():
        def work():
            ok, msg = disp_apply(dict(wahl))
            if ok:
                mark('skalierung')
            return ok, msg
        stp = Step('skalierung-wahl', 'System', 'Skalierung', 'A', '', lambda: 'offen',
                   lambda: [Job('user', 'Skalierung wird gesetzt', work)])
        self.run_steps([stp], back='home')
    p.buttons(button('Abbrechen', 'second', lambda: self.go('home'), 236), button('Übernehmen', 'main', apply, 236))
    self.put('assist', p)


Window.a_scale = a_scale


def a_quick(self):
    """Schnellmenü: Kacheln, die GNOME auf diesem Gerät zeigt, mit Schalter; Reihenfolge per Ziehen am Griff."""
    p = Page(self, back='home')
    h = label('Schnellmenü', 'h1', center=True)
    h.set_margin_top(84)
    p.body.append(h)
    found = qs_found()
    conf = qs_conf()
    if not found:
        p.body.append(label('Nach dem nächsten Anmelden stehen hier deine Kacheln.', 'dim', center=True))
        p.buttons(button('Zurück', 'second', lambda: self.go('home'), 236))
        return self.put('assist', p)
    pos = {k: i for i, k in enumerate(conf['order'])}
    items = sorted(found, key=lambda x: pos.get(x['id'], 1000 + found.index(x)))
    hidden = set(conf['hidden']) - QS_LOCKED
    if TEST:
        hidden = {'KeyboardBrightnessToggle', 'RfkillToggle', 'BackgroundAppsToggle'}
    farbe = {'v': conf['color']}
    fbox = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER)
    fbox.set_margin_top(20)
    dots = []

    def pickc(v):
        farbe['v'] = v
        for b, bv in dots:
            (b.add_css_class if bv == v else b.remove_css_class)('sel')
    for name, hexv in QS_COLORS:
        b = Gtk.Button(tooltip_text=name)
        b.add_css_class('colordot')
        inner = Gtk.Box(width_request=30, height_request=30, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        inner.add_css_class('dotfill')
        prov = Gtk.CssProvider()
        bg = hexv or 'linear-gradient(135deg, #3584E4, #9A9996)'
        prov.load_from_data(f'box {{ background: {bg}; border-radius: 99px; }}'.encode())
        inner.get_style_context().add_provider(prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        v.append(inner)
        v.append(label(name, 'dotname', center=True))
        b.set_child(v)
        b.connect('clicked', lambda *_a, hv=hexv: pickc(hv))
        dots.append((b, hexv))
        fbox.append(b)
    # Eigene Farbe: Farbwähler, der Punkt zeigt danach die gewählte Farbe
    known = {h for _n, h in QS_COLORS}
    ob = Gtk.Button(tooltip_text='Eigene Farbe')
    ob.add_css_class('colordot')
    oin = Gtk.Box(width_request=30, height_request=30, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    oin.add_css_class('dotfill')
    oprov = Gtk.CssProvider()
    oin.get_style_context().add_provider(oprov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    oplus = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
    oplus.append(icon('plus', TEXT2, 16))
    oin.append(oplus)

    def own_show(hexv):
        oprov.load_from_data((f'box {{ background: {hexv}; border-radius: 99px; }}' if hexv else
                              'box { background: rgba(255,255,255,.7); border-radius: 99px; box-shadow: inset 0 0 0 1.5px rgba(31,43,45,.25); }').encode())
        oplus.set_visible(not hexv)
    own = {'v': farbe['v'] if farbe['v'] not in known else None}
    own_show(own['v'])
    ov = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    ov.append(oin)
    ov.append(label('Eigene', 'dotname', center=True))
    ob.set_child(ov)

    def choose_color(*_a):
        dlg = Gtk.ColorDialog(title='Farbe', with_alpha=False)
        init = Gdk.RGBA()
        init.parse(own['v'] or '#1B8C91')

        def done(d, res):
            try:
                c = d.choose_rgba_finish(res)
            except GLib.Error:
                return
            hexv = '#%02X%02X%02X' % (round(c.red * 255), round(c.green * 255), round(c.blue * 255))
            own['v'] = hexv
            own_show(hexv)
            dots[-1] = (ob, hexv)
            pickc(hexv)
        dlg.choose_rgba(self, init, None, done)
    ob.connect('clicked', choose_color)
    dots.append((ob, own['v'] or '#own'))
    fbox.append(ob)
    pickc(farbe['v'])
    p.body.append(fbox)
    col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, halign=Gtk.Align.CENTER, width_request=520)
    col.set_margin_top(14)
    rows = []

    def rebuild():
        while (c := col.get_first_child()):
            col.remove(c)
        for it in items:
            col.append(make(it))

    def make(it):
        r = Gtk.Box(spacing=14)
        r.add_css_class('flatrow')
        grip = Gtk.Box(valign=Gtk.Align.CENTER)
        grip.append(icon('grip', MUTED, 18))
        r.append(grip)
        r.append(icon(QS_GLYPH.get(it['id'], 'system'), TEXT2, 18))
        r.append(text_rows(it['title'], ''))
        sw = Gtk.Switch(active=it['id'] not in hidden, valign=Gtk.Align.CENTER)
        if it['id'] in QS_LOCKED:
            sw.set_sensitive(False)
            sw.set_active(True)
        sw.connect('notify::active', lambda s, *_a, i=it['id']: (hidden.discard(i) if s.get_active() else hidden.add(i)))
        r.append(sw)
        src = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
        src.connect('prepare', lambda *_a, i=it['id']: Gdk.ContentProvider.new_for_value(i))
        grip.add_controller(src)
        dst = Gtk.DropTarget.new(str, Gdk.DragAction.MOVE)

        def dropped(_t, val, _x, y, target=it['id']):
            if val == target:
                return False
            a = next(x for x in items if x['id'] == val)
            items.remove(a)
            idx = next(n for n, x in enumerate(items) if x['id'] == target)
            items.insert(idx + (1 if y > r.get_height() / 2 else 0), a)
            rebuild()
            return True
        dst.connect('drop', dropped)
        r.add_controller(dst)
        return r
    rebuild()
    sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
    sc.set_child(col)
    p.body.append(sc)

    def apply():
        qs_conf_write([x['id'] for x in items], sorted(hidden), farbe['v'])

        def done(later):
            if later is not True:
                self.update_home()
                return self.go('home')
            r = Page(self)
            ring = Ring(220)
            ring.set_margin_top(56)
            ring.add('ok', icon('check', TEXT, 52, 1.4))
            ring.set('ok', 'ok')
            r.body.append(ring)
            r.heading('Gespeichert', 'Wirkt nach dem Ab- und Anmelden.', top=26)
            r.buttons(button('Später', 'second', lambda: self.go('home'), 236),
                      button('Ab- und anmelden', 'main', lambda: start(['gnome-session-quit', '--logout', '--no-prompt']), 236))
            self.put('result', r)
            self.update_home()
        self.bg(qs_apply, done)

    def standard():
        if os.path.exists(QS_CONF):
            os.remove(QS_CONF)
        self.go('home')
    p.buttons(button('Standard', 'second', standard, 236), button('Übernehmen', 'main', apply, 236))
    self.put('assist', p)


Window.a_quick = a_quick


# ---------------------------------------------------------------- Suche in den Einstellungen (Lia 28.12.)
SEARCH_WORDS = {
    'appuebersicht': 'app sortierung apps sortieren ordnen seiten ordner hintergrund optimierung weicher unscharf blur ubersicht',
    'designopt': 'just perfection tiling shell fenster anordnen einrasten erweiterungen oberflache aufraumen',
    'symbolschrift': 'symbole und schrift papirus feder-symbole icons symbole inter schrift schriftart font',
    'schnellmenue': 'kacheln wlan bluetooth nachtmodus dunkler stil flugzeugmodus nicht stören farbe oben rechts quick settings',
    'hintergrund': 'bild hintergrundbild wallpaper desktop motiv', 'diashow': 'bilder wechseln hintergrund screens',
    'mauszeiger': 'cursor maus zeiger größe', 'skalierung': 'größe zoom schrift groß klein auflösung monitor bildschirm prozent',
    'barrierefreiheit': 'männchen vorlesen bildschirmtastatur große schrift kontrast lupe',
    'dock': 'taskleiste leiste apps unten favoriten', 'dockgroesse': 'größe symbole dock', 'dockhide': 'ausblenden dock',
    'dockmulti': 'monitor bildschirme dock', 'dockfarbe': 'farbe dock transparent', 'dockzahlen': 'zahlen badges benachrichtigungen',
    'leiste': 'obere leiste panel oben ausblenden', 'uhr': 'zeit datum wochentag sekunden', 'ton': 'ton audio lautsprecher knistern knacken sound', 'bravehintergrund': 'brave hintergrund beenden einfügen zwischenablage', 'standardbrowser': 'browser standard links firefox internet', 'arbeitsflaechen': 'workspace arbeitsfläche monitor bildschirm zweiter hauptbildschirm', 'inter': 'schrift schriftart font',
    'papirus': 'icons symbole', 'symbole': 'icons app-symbole papierkorb downloads', 'ordnen': 'app-übersicht ordner sortieren',
    'pfeiltasten': 'tastatur pfeiltasten übersicht arbeitsfläche workspace wechseln',
    'vollbildruhe': 'vollbild maximiert dock übersicht maus unten rand heiße ecke super taste', 'uebersicht': 'unscharf blur übersicht weicher hintergrund',
    'energie': 'akku strom bereitschaft ruhezustand bildschirm aus', 'akku': 'batterie laden 80 prozent schonen',
    'akkuprozent': 'batterie prozent anzeige', 'zuklappen': 'deckel monitor dock', 'wecken': 'aufwecken dock anstecken',
    'updates': 'aktualisieren dnf flatpak system', 'tastatur': 'layout deutsch start festplatte passwort',
    'startbildschirm': 'plymouth boot festplatten-passwort', 'secureboot': 'uefi signatur',
    'cloud': 'hidrive onedrive google drive dropbox nextcloud webdav einbinden', 'cloudsystem': 'system ordner cloud',
    'verschluesseln': 'tresor verschlüsseln crypt geheim', 'anmeldebild': 'gdm login logo zeiger uhr anmeldebildschirm',
    'anmeldehintergrund': 'login hintergrund bild anmeldebildschirm', 'finger': 'fingerabdruck entsperren',
    'gesicht': 'faceid howdy kamera entsperren', 'passwortmanager': 'bitwarden passwörter 1password keepass proton pass',
    'bitwarden': 'passwörter biometrie', 'wiederherstellung': 'schlüssel festplatte recovery luks',
    'webapps': 'youtube netflix crunchyroll prime video streaming google maps', 'autostart': 'anmelden starten autostart',
    'flathub': 'flatpak quelle apps',
}


def _norm(t):
    return (t or '').lower().replace('ä', 'a').replace('ö', 'o').replace('ü', 'u').replace('ß', 'ss')


def search_hits(self, q):
    q = _norm(q).strip()
    if not q:
        return []
    hits = []
    for cat in CATS:
        secs = {i: t for t, ids in SECTIONS.get(cat, []) for i in ids}
        for s in self.visible(cat):
            if s.id in HIDE_IN_SETTINGS:
                continue
            name = _norm(s.name)
            hay = ' '.join([name, _norm(OLD_NAMES.get(s.id)), _norm(APP_TIPS.get(s.id)), _norm(SEARCH_WORDS.get(s.id)), _norm(secs.get(s.id)), _norm(cat)])
            words = q.split()
            if all(w in hay for w in words):
                score = 0 if name.startswith(q) else 1 if q in name else 2
                hits.append((score, s, cat, secs.get(s.id) or ''))
    hits.sort(key=lambda h: (h[0], CATS.index(h[2]), h[1].name))
    return hits


def _search_wrap(self, right):
    """Rechte Seite: normal die Zeilen des Bereichs, bei Text im Suchfeld die Treffer aus allen Bereichen."""
    stack = Gtk.Stack(hexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120)
    stack.add_named(right, 'normal')
    res = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=50, margin_end=56)
    stack.add_named(res, 'suche')
    se = self._search_entry

    def show(*_a):
        q = se.get_text()
        self._query = q
        while (c := res.get_first_child()):
            res.remove(c)
        if not q.strip():
            stack.set_visible_child_name('normal')
            return
        h = label('Suche', 'h1')
        h.set_margin_top(76)
        res.append(h)
        hits = self.search_hits(q)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_margin_top(18)
        if not hits:
            box.append(label('Nichts gefunden', 'dim'))
        else:
            add = _grouped(box)
            for _sc, s, cat, sec in hits[:30]:
                b = Gtk.Button()
                b.add_css_class('hitrow')
                row = Gtk.Box(spacing=16)
                row.append(icon(STEP_GLYPH.get(s.id, CAT_ICON.get(cat, ('system',))[0]), PETROL, 20))
                row.append(text_rows(s.name, cat + (' · ' + sec if sec and sec != cat else '')))
                sp = Gtk.Box(hexpand=True)
                row.append(sp)
                row.append(icon('chev', MUTED, 16))
                b.set_child(row)
                b.connect('clicked', lambda *_a, s=s, cat=cat: self.search_jump(s.id, cat))
                add(b)
        sw = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        sw.set_child(box)
        res.append(sw)
        stack.set_visible_child_name('suche')

    se.connect('search-changed', show)
    se.connect('stop-search', lambda *_a: se.set_text(''))  # Esc leert
    se.connect('activate', lambda *_a: (lambda h: h and self.search_jump(h[0][1].id, h[0][2]))(self.search_hits(se.get_text())))
    if se.get_text().strip():
        GLib.idle_add(lambda: (show(), False)[1])
    return stack


def search_jump(self, sid, cat):
    self._query = ''
    self.tab = cat
    self._jump = sid
    self.build_home()


def search_focus(self):
    se = getattr(self, '_search_entry', None)
    if se and se.get_root() is self:
        se.grab_focus()


def _flash_row(self, sid):
    r = getattr(self, '_rowmap', {}).get(sid)
    sw = getattr(self, '_settings_sw', None)
    if not r or not sw:
        return
    ok, pt = r.compute_point(sw.get_child(), Graphene.Point())
    if ok:
        adj = sw.get_vadjustment()
        adj.set_value(max(0, min(pt.y - 80, adj.get_upper() - adj.get_page_size())))
    r.add_css_class('flash')
    GLib.timeout_add(1600 if not TEST else 60000, lambda: (r.remove_css_class('flash'), False)[1])


Window.search_hits = search_hits
Window._search_wrap = _search_wrap
Window.search_jump = search_jump
Window.search_focus = search_focus
Window._flash_row = _flash_row


def _start_assist(self, s):
    if s.assist == 'hintergrund' or s.id == 'hintergrund':
        self.a_background()
    elif s.id == 'dockgroesse':
        self.a_dock_size()
    elif s.id == 'cloudsystem':
        self.a_cloud_system()
    elif s.id == 'anmeldehintergrund':
        self.a_login_bg()
    elif s.id == 'skalierung':
        self.a_scale()
    elif s.id == 'schnellmenue':
        self.a_quick()
    elif s.assist == 'passwortmanager':
        self.flow_pm()
    else:
        _orig_start_assist(self, s)


Window.start_assist = _start_assist
