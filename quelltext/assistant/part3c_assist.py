
    # ---------- Cloud einbinden
    PROVIDERS = [('HiDrive', 'hidrive', 'hidrive', {}), ('Google Drive', 'gdrive', 'drive', {'scope': 'drive'}),
                 ('OneDrive', 'onedrive', 'onedrive', {}), ('Dropbox', 'dropbox', 'dropbox', {}),
                 ('Nextcloud', 'nextcloud', 'webdav', {'vendor': 'nextcloud'}), ('WebDAV', 'webdav', 'webdav', {'vendor': 'other'})]

    def a_cloud(self):
        remotes = rclone_remotes()
        mounted = {r for r, path, unit, sub in cloud_dirs() if os.path.ismount(path)}
        p = Page(self, back='steps')
        h = label('Welche Cloud?', 'h1', center=True)
        h.set_margin_top(110)
        p.body.append(h)
        p.body.append(label('Schritt 1 von 3', 'sub', center=True))
        grid = Gtk.Grid(column_spacing=18, row_spacing=18, halign=Gtk.Align.CENTER, margin_top=34)
        sel = {'i': None}
        cards = []

        def pick(i):
            sel['i'] = i
            for j, c in enumerate(cards):
                (c.add_css_class if j == i else c.remove_css_class)('sel')
            nxt.set_sensitive(True)
        for i, (name, rname, rtype, opts) in enumerate(self.PROVIDERS):
            connected = any(n == rname or (v.get('type') == rtype and rtype != 'webdav') for n, v in remotes.items() if n in mounted)
            b = Gtk.Button()
            b.add_css_class('card')
            b.set_size_request(200, 118)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
            kind = {'hidrive': 'hidrive', 'gdrive': 'gdrive', 'onedrive': 'onedrive', 'dropbox': 'dropbox',
                    'nextcloud': 'nextcloud'}.get(rname, 'webdav')
            var = os.environ.get('FA_CLOUD') or 'A'  # Lia 28.12.: A einfarbig (B mit Farbton nur Entwurf)
            if var == 'B':
                col = PROVIDER_TINT[kind]
                circ = Gtk.Box(halign=Gtk.Align.CENTER, width_request=50, height_request=50)
                circ.add_css_class('tint-' + kind)
                ib = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, hexpand=True)
                ib.append(icon('p-' + kind, col, 28))
                circ.append(ib)
                box.append(circ)
            else:
                box.append(icon('p-' + kind if var == 'A' else 'cloud', PETROL if connected else '#4F6163', 30))
            box.append(label(name, 'cardname', center=True))
            if connected:
                box.append(label('Verbunden', 'cardsub', center=True))
            b.set_child(box)
            b.connect('clicked', lambda _b, i=i: pick(i))
            cards.append(b)
            grid.attach(b, i % 3, i // 3, 1, 1)
        p.body.append(grid)
        nxt = button('Weiter', 'main', lambda: self.cloud_next(self.PROVIDERS[sel['i']]), 236)
        nxt.set_sensitive(False)
        if TEST and os.environ.get('FA_SEL'):
            pick(1)
        p.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), nxt)
        self.put('assist', p)

    def cloud_next(self, prov):
        name, rname, rtype, opts = prov
        s = self.step('cloud')
        if not has('rclone') or not has('fusermount3'):
            s._jobs = lambda: [Job('root', 'rclone wird installiert', ['dnf-install', 'rclone', 'fuse3'])]
            self.run_steps([s], after=lambda ok: self.cloud_next(prov) if ok else self.go('steps'))
            return
        if rname in rclone_remotes():
            self.cloud_mount(prov)
            return
        if rtype == 'webdav':
            self.cloud_form(prov)
            return
        p = self.assist_page('cloud', PETROL, f'{name} · Schritt 2 von 3', 'Melde dich im Browser an',
                             'Der Browser öffnet sich gleich von selbst. Danach geht es hier weiter.', ring_steps=(2, 3), back=None)
        proc = {}

        def stop():
            if proc.get('p'):
                proc['p'].terminate()
            self.go('steps')
        p.buttons(button('Abbrechen', 'second', stop))
        self.put('assist', p)

        def work():
            cmd = ['rclone', 'config', 'create', rname, rtype] + [f'{k}={v}' for k, v in opts.items()]
            proc['p'] = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            out = proc['p'].communicate()[0]
            log(f'rclone config create {rname}: {proc["p"].returncode}')
            return proc['p'].returncode == 0 and rname in rclone_remotes(), out
        self.bg(work, lambda res: self.cloud_mount(prov) if res is True or (isinstance(res, tuple) and res[0])
                else self.cloud_failed(name))

    def cloud_form(self, prov):
        name, rname, rtype, opts = prov
        p = Page(self, back='steps')
        h = label(f'{name} verbinden', 'h1', center=True)
        h.set_margin_top(110)
        p.body.append(h)
        p.body.append(label('Schritt 2 von 3', 'sub', center=True))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=26, halign=Gtk.Align.CENTER, margin_top=40)
        box.set_size_request(420, -1)
        url = Gtk.Entry(placeholder_text='Adresse, z. B. https://cloud.example.de/remote.php/dav/files/name')
        user = Gtk.Entry(placeholder_text='Benutzername')
        pw = Gtk.PasswordText(placeholder_text='Passwort oder App-Passwort') if hasattr(Gtk, 'PasswordText') else Gtk.PasswordEntry(placeholder_text='Passwort oder App-Passwort')
        for e in (url, user, pw):
            e.add_css_class('line')
            box.append(e)
        p.body.append(box)

        def go_on():
            u, n, w = url.get_text().strip(), user.get_text().strip(), pw.get_text()
            pw.set_text('')
            if not u.startswith('http'):
                return
            args = ['rclone', 'config', 'create', rname, 'webdav', f'url={u}', f'vendor={opts["vendor"]}', f'user={n}', f'pass={w}', '--obscure']
            self.bg(lambda: run(args, 60)[0] == 0, lambda ok: self.cloud_mount(prov) if ok is True else self.cloud_failed(name))
        p.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), button('Weiter', 'main', go_on, 236))
        self.put('assist', p)

    def cloud_failed(self, name):
        p = self.assist_page('cloud', RASP, name, 'Verbinden hat nicht geklappt', 'Versuch es noch einmal oder wähl eine andere Cloud.')
        p.buttons(button('Zurück', 'second', self.a_cloud, 236), button('Fertig', 'main', lambda: self.go('steps'), 236))
        self.put('assist', p)

    def cloud_mount(self, prov):
        name, rname, rtype, opts = prov
        folder = name.replace(' ', '')
        p = self.assist_page('cloud', PETROL, f'{name} · Schritt 3 von 3', f'{name} wird als Ordner eingebunden', ring_steps=(3, 3), back=None)
        self.put('assist', p)

        def work():
            sub = ''
            # erst prüfen, ob die Anmeldung stimmt (sonst läuft der Dienst, aber der Ordner gibt nur E/A-Fehler)
            code, out = run(['rclone', 'lsd', f'{rname}:', '--max-depth', '1', '--contimeout', '20s', '--timeout', '40s'], 90)
            if code != 0:
                log(f'Cloud {name}: Anmeldung geprüft, Fehler: {out.strip()[-300:]}')
                run(['rclone', 'config', 'delete', rname], 30)  # nichts Halbes stehen lassen, „Nochmal“ fängt sauber an
                low = out.lower()
                return 'netz' if ('no such host' in low or 'dial tcp' in low or 'timeout' in low) and '401' not in low else 'login'
            if rtype == 'hidrive':  # eigener Bereich unter users/<name>
                code, out = run(['rclone', 'lsf', '--dirs-only', f'{rname}:users'], 60)
                dirs = [d.strip('/') for d in out.split() if d.endswith('/')] if code == 0 else []
                if len(dirs) == 1:
                    sub = f'users/{dirs[0]}'
            unit = f'{rname}-mount.service'
            path = os.path.join(HOME, '.config/systemd/user', unit)
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w') as f:
                    f.write(f'''[Unit]
Description=rclone: {name} als Ordner ~/{folder} (Feder Assistant)
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
ExecStartPre=-/usr/bin/fusermount3 -uz "%h/{folder}"
ExecStartPre=/usr/bin/mkdir -p "%h/{folder}"
ExecStart={shutil.which('rclone') or '/usr/bin/rclone'} mount "{rname}:{sub}" "%h/{folder}" --vfs-cache-mode full --vfs-cache-max-size 10G --vfs-cache-max-age 720h --vfs-refresh
ExecStop=/usr/bin/fusermount3 -u -z "%h/{folder}"
ExecStopPost=-/usr/bin/fusermount3 -uz "%h/{folder}"
Restart=on-failure
RestartSec=20

[Install]
WantedBy=default.target
''')
            run(['systemctl', '--user', 'daemon-reload'], 30)
            code, out = run(['systemctl', '--user', 'enable', '--now', unit], 120)
            bm = os.path.join(HOME, '.config/gtk-3.0/bookmarks')
            line = f'file://{urllib.parse.quote(os.path.join(HOME, folder))} {name}'
            if line.split()[0] not in read(bm):
                os.makedirs(os.path.dirname(bm), exist_ok=True)
                with open(bm, 'a') as f:
                    f.write(line + '\n')
            time.sleep(2)
            return dir_readable(os.path.join(HOME, folder))

        def done(ok):
            self.step('cloud').check()
            save_profile()
            if ok is True:  # erste Cloud gilt für „System“; eine andere wählt man unter Cloud › Cloud für System
                c = cloud_choice()
                if c is None or not c.get('dir'):
                    cloud_choice_write({'name': name, 'dir': os.path.join(HOME, folder), 'unit': f'{rname}-mount.service'})
                try:
                    screens_to_cloud()
                except Exception:
                    pass
            title = {True: f'{name} ist eingebunden', 'login': 'Anmeldung hat nicht geklappt',
                     'netz': 'Keine Verbindung zur Cloud'}.get(ok, 'Einbinden hat nicht geklappt')
            sub = {True: 'Du findest den Ordner links in Files.', 'login': 'Name oder Passwort stimmt nicht.',
                   'netz': 'Prüf die Internetverbindung.'}.get(ok, 'Details stehen im Protokoll.')
            q = self.assist_page('cloud', PETROL if ok is True else RASP, name, title, sub)
            if ok is True:
                q.buttons(button('Fertig', 'main', lambda: self.go('steps')))
            else:
                q.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), button('Nochmal', 'main', self.a_cloud, 236))
            self.put('assist', q)
            self.update_home()
        self.bg(work, done)

    # ---------- Ordner verschlüsseln (Tresor mit rclone crypt)
    def a_encrypt(self):
        clouds = [(r, path, sub) for r, path, unit, sub in cloud_dirs() if os.path.ismount(path)]
        if not clouds:
            p = self.assist_page('lock', OCHER, 'Tresor', 'Bind zuerst eine Cloud ein')
            p.buttons(button('Zurück', 'second', lambda: self.go('steps'), 236), button('Cloud einbinden', 'main', self.a_cloud, 236))
            self.put('assist', p)
            return
        remote, path, sub = clouds[0]
        target = f'{remote}:{sub.rstrip("/") + "/" if sub else ""}Tresor'
        p = Page(self, back='steps')
        t = label('ORDNER VERSCHLÜSSELN · SCHRITT 1 VON 2', 'tag', center=True)
        t.set_margin_top(100)
        p.body.append(t)
        h = label('Zwei Passwörter für deinen Tresor', 'h1', center=True)
        h.set_margin_top(8)
        p.body.append(h)
        p.body.append(label('Speichere beide in Bitwarden. Ohne sie sind die Dateien verloren.', 'sub', center=True))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=26, halign=Gtk.Align.CENTER, margin_top=40)
        box.set_size_request(420, -1)
        pw1 = Gtk.PasswordEntry(placeholder_text='Passwort', show_peek_icon=True)
        pw2 = Gtk.PasswordEntry(placeholder_text='Zweites Passwort', show_peek_icon=True)
        for e in (pw1, pw2):
            e.add_css_class('line')
            box.append(e)
        saved = Gtk.CheckButton(label='Beide sind in Bitwarden gespeichert')
        box.append(saved)
        p.body.append(box)
        go = button('Verschlüsseln', 'main', None, 236)

        def update(*_):
            go.set_sensitive(len(pw1.get_text()) >= 12 and len(pw2.get_text()) >= 12 and saved.get_active())
        for w, sig in ((pw1, 'changed'), (pw2, 'changed'), (saved, 'toggled')):
            w.connect(sig, update)
        update()

        def start_encrypt():
            a, b = pw1.get_text(), pw2.get_text()
            pw1.set_text('')
            pw2.set_text('')
            s = self.step('verschluesseln')

            def clean(text):
                # nie Passwörter (auch verschleierte) ins Protokoll oder auf den Bildschirm
                return '\n'.join(l for l in (text or '').splitlines() if 'password' not in l.lower() and a not in l and b not in l)

            def work():
                self._enc_err = ''
                # Ordner über den eingebundenen Cloud-Ordner anlegen (gleiche Stelle wie remote:sub/Tresor)
                try:
                    os.makedirs(os.path.join(path, 'Tresor'), exist_ok=True)
                except OSError as e:
                    code, out = run(['rclone', 'mkdir', target], 120)
                    if code != 0:
                        self._enc_err = f'Der Ordner „Tresor“ ließ sich in deiner Cloud nicht anlegen ({e.strerror}).'
                        return False, clean(out)[-300:] or str(e)
                obs = []
                for pw in (a, b):
                    p_ = subprocess.run(['rclone', 'obscure', '-'], input=pw, capture_output=True, text=True, timeout=30)
                    if p_.returncode != 0:
                        self._enc_err = 'rclone konnte die Passwörter nicht vorbereiten.'
                        return False, clean(p_.stderr)[-300:]
                    obs.append(p_.stdout.strip())
                code, out = run(['rclone', 'config', 'create', 'tresor', 'crypt', f'remote={target}',
                                 'filename_encryption=standard', 'directory_name_encryption=true',
                                 f'password={obs[0]}', f'password2={obs[1]}', '--no-obscure', '--non-interactive'], 60)
                obs.clear()
                if code != 0:
                    msg = clean(out).strip().splitlines()
                    self._enc_err = 'Der Tresor ließ sich nicht einrichten: ' + (msg[-1][:160] if msg else f'Fehler {code}')
                    return False, clean(out)[-300:]
                return True, ''
            s._jobs = lambda: [Job('user', 'Tresor wird angelegt', work)]
            self.run_steps([s], after=self.encrypt_done)
        go.connect('clicked', lambda *_: start_encrypt())
        p.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), go)
        self.put('assist', p)

    def encrypt_done(self, ok):
        tr = self.step('tresor')
        tr.check()
        p = self.assist_page('lock', OCHER if ok else RASP, 'Tresor · Schritt 2 von 2',
                             'Dein Tresor ist angelegt' if ok else 'Anlegen hat nicht geklappt',
                             'Mit Feder Tresor öffnest und schließt du ihn per Klick.' if ok else
                             (getattr(self, '_enc_err', '') or 'Details stehen im Protokoll.'), ring_steps=(2, 2))
        if ok and tr.status != 'ok':
            p.buttons(button('Später', 'second', lambda: self.go('steps'), 236),
                      button('Feder Tresor installieren', 'main', lambda: self.run_steps([tr]), 236))
        elif not ok:
            p.buttons(button('Protokoll öffnen', 'second', lambda: open_url('file://' + LOG_FILE), 236),
                      button('Noch einmal', 'main', self.a_encrypt, 236))
        else:
            p.buttons(button('Fertig', 'main', lambda: self.go('steps')))
        self.put('assist', p)
        self.update_home()

    # ---------- Mauszeiger
    def a_cursor(self):
        active = gget('org.gnome.desktop.interface', 'cursor-theme')
        if TEST:
            active = 'Tropfen'
        p = Page(self, back='steps')
        h = label('Mauszeiger', 'h1', center=True)
        h.set_margin_top(50)
        p.body.append(h)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, margin_top=22)
        col.set_size_request(872, -1)
        col.append(label('DEINE MAUSZEIGER', 'shd'))
        row = Gtk.Box(spacing=18, margin_top=8, homogeneous=True, halign=Gtk.Align.CENTER)
        sel = {'t': active if active in [c[1] for c in CURSORS] else CURSORS[0][1]}
        cards = {}

        def pick(theme):
            sel['t'] = theme
            for t, c in cards.items():
                (c.add_css_class if t == theme else c.remove_css_class)('sel')
            if 'size' in sel:
                big.show(next((n for n, t in CURSORS if t == theme), 'Zeiger'), sel['size'])
        for name, theme in CURSORS:
            b = Gtk.Button()
            b.add_css_class('card')
            b.set_size_request(204, 140)
            ov = Gtk.Overlay()
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
            box.append(cursor_preview(name))
            box.append(label(name, 'cardname', center=True))
            ov.set_child(box)
            if theme == active:
                badge = icon('check', GREEN, 18, 2.4)
                badge.set_halign(Gtk.Align.END)
                badge.set_valign(Gtk.Align.START)
                ov.add_overlay(badge)
            b.set_child(ov)
            b.connect('clicked', lambda _b, t=theme: pick(t))
            cards[theme] = b
            row.append(b)
        pick(sel['t'])
        col.append(row)
        gl = label('GRÖSSE', 'shd')
        gl.set_margin_top(30)
        col.append(gl)
        srow0 = Gtk.Box(spacing=10, margin_top=8, homogeneous=True)
        big = CursorSize(110)
        cur = cursor_size_now() if (cursor_size_user_set() and not TEST) else DEFAULT_CURSOR_SIZE
        sel['size'] = min((v for _n, v in CURSOR_SIZES), key=lambda v: abs(v - cur))
        size_btns = {}

        def pick_size(v):
            sel['size'] = v
            for k, b in size_btns.items():
                (b.add_css_class if k == v else b.remove_css_class)('sel')
            big.show(next((n for n, t in CURSORS if t == sel['t']), 'Zeiger'), v)
        for n, v in CURSOR_SIZES:
            b = Gtk.Button(label=n)
            b.add_css_class('card')
            b.set_size_request(-1, 52)
            b.connect('clicked', lambda _b, v=v: pick_size(v))
            size_btns[v] = b
            srow0.append(b)
        pick_size(sel['size'])
        col.append(srow0)
        big.set_margin_top(6)
        col.append(big)
        find = label('NEUE FINDEN', 'shd')
        find.set_margin_top(10)
        col.append(find)
        srow = Gtk.Box(spacing=14, margin_top=8)
        search = Gtk.Entry(placeholder_text='Mauszeiger suchen', hexpand=True)
        search.add_css_class('search')
        search.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, 'system-search-symbolic')

        def do_search(*_):
            q = search.get_text().strip()
            open_url('https://duckduckgo.com/?q=' + urllib.parse.quote(f'site:gnome-look.org cursors {q}'))
            self.a_cursor_new()
        search.connect('activate', do_search)
        srow.append(search)
        ov_btn = Gtk.Button()
        ov_btn.add_css_class('chipbtn')
        ib = Gtk.Box(spacing=8)
        ib.append(icon('out', '#17777C', 16, 2))
        ib.append(Gtk.Label(label='Übersicht auf gnome-look.org'))
        ov_btn.set_child(ib)
        ov_btn.connect('clicked', lambda *_: (open_url('https://www.gnome-look.org/browse?cat=107&ord=rating'), self.a_cursor_new()))
        srow.append(ov_btn)
        col.append(srow)
        p.body.append(col)

        def apply():
            theme = sel['t']
            ok = cursor_activate(theme, size=sel['size'])
            self.step('mauszeiger').check()
            if ok and getattr(self, 'flow', None) is None:
                self.go('home')  # geklappt: ohne Erledigt-Seite zurück
                return
            q = self.assist_page('pointer', PETROL if ok else RASP, 'Mauszeiger',
                                 f'„{theme}“ ist eingeschaltet' if ok else 'Einbinden hat nicht geklappt',
                                 'Manche Apps zeigen ihn erst nach einem Neustart der App.' if ok else 'Der Mauszeiger fehlt im Assistant.')
            q.buttons(button('Fertig', 'main', lambda: self.go('steps')))
            self.put('assist', q)
            self.update_home()
        p.buttons(button('Abbrechen', 'second', lambda: self.go('steps'), 236), button('Einbinden', 'main', apply, 236))
        self.put('assist', p)

    def a_cursor_new(self):
        p = Page(self, back=self.a_cursor)
        t = label('MAUSZEIGER · NEU EINBINDEN', 'tag', center=True)
        t.set_margin_top(110)
        p.body.append(t)
        h = label('Das machst du', 'h1', center=True)
        h.set_margin_top(8)
        p.body.append(h)
        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22, halign=Gtk.Align.CENTER, margin_top=44)
        lst.set_size_request(460, -1)
        for n, text in (('1', 'Such dir in der Übersicht einen Mauszeiger aus'), ('2', 'Lade unter „Files“ die Datei herunter'),
                        ('3', 'Wähle die Datei hier aus')):
            r = Gtk.Box(spacing=18)
            d = label(n, 'numdot', center=True)
            d.set_size_request(36, 36)
            r.append(d)
            r.append(label(text, 'row-name'))
            lst.append(r)
        p.body.append(lst)

        def choose():
            dlg = Gtk.FileDialog(title='Mauszeiger-Datei wählen')
            dl = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
            if dl:
                dlg.set_initial_folder(Gio.File.new_for_path(dl))
            f = Gtk.FileFilter()
            f.set_name('Mauszeiger-Archive')
            for pat in ('*.tar.gz', '*.tar.xz', '*.tar.bz2', '*.tgz', '*.zip', '*.tar'):
                f.add_pattern(pat)
            store = Gio.ListStore.new(Gtk.FileFilter)
            store.append(f)
            dlg.set_filters(store)

            def got(d, res):
                try:
                    file = d.open_finish(res)
                except GLib.Error:
                    return
                name = None
                try:
                    os.makedirs(CACHE, exist_ok=True)
                    name = cursor_from_file(file.get_path())
                except Exception as e:
                    log(f'Mauszeiger-Datei: {e}')
                self.step('mauszeiger').check()
                q = self.assist_page('pointer', PETROL if name else RASP, 'Mauszeiger',
                                     f'„{name}“ ist eingeschaltet' if name else 'In der Datei ist kein Mauszeiger',
                                     'Manche Apps zeigen ihn erst nach einem Neustart der App.' if name else 'Lade die Datei unter „Files“ auf gnome-look herunter.')
                q.buttons(button('Fertig', 'main', lambda: self.go('steps')))
                self.put('assist', q)
            dlg.open(self, None, got)
        p.buttons(button('Übersicht öffnen', 'second', lambda: open_url('https://www.gnome-look.org/browse?cat=107&ord=rating'), 236),
                  button('Datei wählen', 'main', choose, 236))
        self.put('assist', p)

    # ---------- nur für Bildschirmfotos
    def test_jump(self, what):
        if what in ('a:hintergrund', 'a:diashow', 'a:dockgroesse', 'a:passwortmanager', 'a:energie', 'a:webapps', 'a:cloudsystem', 'a:anmeldehintergrund', 'a:skalierung', 'a:schnellmenue'):
            s = self.step(what[2:]) if what != 'a:energie' else Step('energie', 'System', 'Energiesparen', 'A', '', lambda: 'ok')
            return self.start_assist(s)
        if what == 'laden':
            self.checked = False
            self.build_home()
        elif what.startswith('run:'):
            self.run_steps([self.step(what[4:])], back='home' if what.startswith('run:') and os.environ.get('FA_BACK') else 'steps')
        elif what == 'steps-refresh':  # Prüfung endet, während „Alle Schritte“ offen ist
            self.show_steps('System')
            GLib.timeout_add(800, lambda: (self.refresh(), False)[1])
        elif what == 'auth-bio':
            self.auth_begin(object())
        elif what == 'auth-pw':
            self.auth_begin(object())
            self._auth_pw_now()
        elif what == 'auth-card':
            import socket
            def ask():
                time.sleep(1)
                askpass_client('Passwort')
            threading.Thread(target=ask, daemon=True).start()
        elif what == 'cancel-test':
            s = self.step('printer')
            def slow():
                code, out = run_live(['sleep', '60'], 120, detach=True)
                return code == 0, out
            s._jobs = lambda: [Job('user', 'Printer wird geladen', slow), Job('user', 'Printer wird installiert', slow)]
            self.run_steps([s])
        elif what == 'root-test':
            s = self.step('updates')
            s._jobs = lambda: [Job('root', 'Testaufgabe mit Bestätigung', ['fingerprint-auth'])]
            self.run_steps([s])
        elif what == 'term-test':
            s = self.step('control')
            s._jobs = lambda: [Job('term', 'Control wird installiert', lambda: 'bash /tmp/fake-inst.sh')]
            self.run_steps([s])
        elif what == 'progress':
            def fake():
                for k in range(1, 60):
                    if LINE_SINK[0]:
                        LINE_SINK[0](f'[ {40 + k}/154] Aktualisieren  firefox-146.0-1.fc45.x86_64')
                    time.sleep(0.2)
                return True, ''
            s = self.step('updates')
            s._jobs = lambda: [Job('user', 'System wird aktualisiert', fake), Job('user', 'Flatpak-Apps werden aktualisiert', fake)]
            self.run_steps([s])
        elif what == 'result-fail':
            self.show_result([self.step('updates'), self.step('brave'), self.step('uhr')], [self.step('brave')], False, 'steps',
                             {'brave': 'Fehler: Keine Verbindung zu brave-browser-rpm-release.s3.brave.com'})
        elif what.startswith('assist:'):
            self.start_assist(self.step(what[7:]))
        elif what.startswith('steps:') or what.startswith('settings:'):
            STATE['preparation-fertig'] = True
            if os.environ.get('FA_PMFAIL'):
                STATE.setdefault('wahl', {})['passwortmanager'] = 'Bitwarden'
                self.step('passwortmanager').status = 'offen'
                self.step('gesicht').status = 'offen'
                self.step('anmeldehintergrund').status = 'offen'
                fail_note('anmeldehintergrund', 'Bild ließ sich nicht kopieren')
            self.tab = what.split(':', 1)[1]
            self.flow = None
            self.build_home()
        elif what == 'ablauf':
            self.setup_overview()
        elif what == 'confirm':
            self.flow = {'phase': 0, 'failed': {}, 'queue': None}
            self.prep_confirm()
        elif what == 'prep':
            self.flow = {'phase': 0, 'failed': {}, 'queue': None}

            def fake_job(n):
                def w():
                    for k in range(1, 40):
                        if LINE_SINK[0]:
                            LINE_SINK[0](f'[ {k}/96] Installieren  feder-note-1.0.11-1.fc45.noarch')
                        time.sleep(0.1)
                    return True, ''
                return w
            steps = [self.step(i) for i in PREP_IDS if any(x.id == i for x in self.steps)]
            for x in steps:
                x._jobs = (lambda x=x: [Job('user', f'{x.name} wird installiert', fake_job(x.name))])
            fast = [x for x in steps if x.id not in ('notes', 'office', 'printer', 'webapps', 'autostart', 'symbole')]
            for x in fast:
                x._jobs = (lambda x=x: [Job('user', x.name, lambda: (True, ''))])
            self.run_steps(steps, after=lambda ok: None, groups=[(g, [x for x in steps if x.id in ids]) for g, ids in PREP_GROUPS])
        elif what == 'pm':
            self.flow = {'phase': 2, 'failed': {}, 'queue': []}
            self.flow_pm()
        elif what == 'auth':
            self.flow = {'phase': 1, 'failed': {}, 'queue': []}
            self.a_finger()
        elif what == 'system-flow':
            self.flow = {'phase': 3, 'failed': {}, 'queue': []}
            self.a_cloud_system()
        elif what == 'cloud-flow':
            self.flow = {'phase': 3, 'failed': {}, 'queue': []}
            self.a_cloud()
        elif what == 'finish-viel':  # Abschluss mit Fehlern und übersprungenen Punkten
            for sid, msg in (('flathub', 'Keine Verbindung zu Flathub'), ('steam', 'Brauchen Flathub'), ('dock', 'Keine Verbindung zu extensions.gnome.org')):
                fail_note(sid, msg)
            self.flow = {'phase': 4, 'failed': {'flathub': True, 'steam': True, 'dock': True}, 'queue': [], 'offen': {'gesicht': True, 'tresor': True}}
            self.flow_finish()
        elif what == 'stepper-warn':
            self.flow = {'phase': 3, 'failed': {'steam': True}, 'queue': [], 'offen': {'gesicht': True}}
            self.a_cloud()
        elif what == 'finish':
            self.flow = {'phase': 4, 'failed': {'steam': True}, 'queue': []}
            self.flow_finish()
        elif what == 'flowtest':
            for x in self.steps:
                if x.id in PREP_IDS:
                    x.status = 'ok'
            self.flow_start()
        elif what == 'bg':
            self.a_background()
        elif what != 'home':
            {'gdm': self.a_gdm_entwurf, 'cursor': self.a_cursor, 'cursor-neu': self.a_cursor_new, 'cloud': self.a_cloud, 'encrypt': self.a_encrypt,
             'keyboard': self.a_keyboard, 'bitwarden-3': lambda: self.a_bitwarden(), 'manual': lambda: self.a_manual(self.step('hintergrund'))
             }[what]()


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.win = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        if self.win and not self.win.busy and self.newer_on_disk():
            # Assistant wurde aktualisiert, während das alte Fenster noch lief: neue Fassung starten statt der alten
            log('Neue Fassung installiert, Assistant startet neu')
            os.execv(sys.executable, [sys.executable, self.newer_on_disk()])
        if not self.win:
            self.win = Window(self)
        self.win.present()

    @staticmethod
    def newer_on_disk():
        path = os.path.join(HOME, '.local', 'bin', 'feder-assistant')
        try:
            with open(path, encoding='utf-8') as f:
                for line in f:
                    if line.startswith('VERSION = '):
                        return path if line.split("'")[1] != VERSION else None
        except (OSError, IndexError):
            pass
        return None


class Askpass(Gtk.Application):
    """Kleines Passwortfenster für sudo (SUDO_ASKPASS). Das Passwort geht nur an sudo, nichts wird gespeichert."""
    def __init__(self, prompt):
        super().__init__(flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.prompt, self.code = prompt, 1

    def do_activate(self):
        Adw.init()
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = Gtk.ApplicationWindow(application=self, title='Assistant', default_width=480, resizable=False)
        win.add_css_class('feder')
        win.add_css_class('askpass')
        p2 = Gtk.CssProvider()
        p2.load_from_data(b'window.feder.askpass { background-image: none; background-color: #F7F9F8; }')
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p2, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=28, margin_bottom=24, margin_start=28, margin_end=28)
        box.append(label('Passwort für die Installation', 'row-name'))
        box.append(label('Gesicht oder Finger hat nicht geklappt. Gib dein Benutzer-Passwort ein.', 'row-detail', wrap=True))
        entry = Gtk.PasswordEntry(show_peek_icon=True)
        box.append(entry)
        row_ = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=8)

        def finish(ok):
            if ok:
                sys.stdout.write(entry.get_text() + '\n')
                sys.stdout.flush()
                self.code = 0
            entry.set_text('')
            win.destroy()
        c = button('Abbrechen', 'second', lambda: finish(False), 150)
        o = button('Bestätigen', 'main', lambda: finish(True), 150)
        entry.connect('activate', lambda *_: finish(True))
        row_.append(c)
        row_.append(o)
        box.append(row_)
        win.set_child(box)
        win.present()
        entry.grab_focus()


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--sudo':
        sys.exit(sudo_shim(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == '--askpass':
        r = askpass_client(sys.argv[2] if len(sys.argv) > 2 else '')
        if r is None:
            sys.exit(1)
        if r is not False:
            sys.stdout.write(r + '\n')
            sys.exit(0)
        a = Askpass(sys.argv[2] if len(sys.argv) > 2 else '')
        a.run([sys.argv[0]])
        sys.exit(a.code)
    if '--version' in sys.argv:
        print(VERSION)
        sys.exit(0)
    sys.exit(App().run([sys.argv[0]]))
