

# ---------------------------------------------------------------- Schritte

class Job:
    """Eine Arbeit beim Ausführen. kind: root (Helfer mit Passwort), user (Python-Funktion), term (Terminal)."""
    def __init__(self, kind, label, payload):
        self.kind, self.label, self.payload = kind, label, payload


RAW_HINT = re.compile(r'^(error|warning|failed|fehler:|e:|curl|cannot|could not|can.t|unable|no such|unexpected|traceback|no space|permission denied)|https?://|\.(py|sh)\b', re.I)


def nice_reason(msg):
    """Rohe Ausgaben von dnf, flatpak, curl … in einen kurzen deutschen Grund übersetzen (Lia: keine Rohausgaben)."""
    m = (msg or '').strip()
    if not m:
        return 'Hat nicht geklappt'
    low = m.lower()
    if not RAW_HINT.search(m) and not re.search(r'[A-Za-z]{3,} (the|to|for|of|not|is) ', m):
        return m[:70]  # schon ein eigener, deutscher Text
    if 'flathub' in low:
        return 'Keine Verbindung zu Flathub'
    if any(x in low for x in ('resolve', 'timed out', 'timeout', 'network', 'connection', 'download', "can't load uri", 'curl', 'unreachable')):
        host = re.search(r'https?://([^/\s"\']+)', m)
        h = host.group(1) if host else ''
        for name, key in (('Flathub', 'flathub'), ('GitHub', 'github'), ('extensions.gnome.org', 'extensions.gnome.org'),
                          ('Brave', 'brave'), ('Fedora', 'fedoraproject')):
            if key in low or (len(h) >= 2 and key.startswith(h.split('.')[0][:len(key)])):
                return f'Keine Verbindung zu {name}'
        if h and '.' in h:
            return f'Keine Verbindung zu {h[4:] if h.startswith("www.") else h}'[:70]
        if not net_ok():
            return 'Keine Internetverbindung'
        return 'Download nicht erreichbar'
    if 'space' in low and ('no ' in low or 'left' in low):
        return 'Kein Speicherplatz frei'
    if 'permission' in low or 'not authorized' in low:
        return 'Keine Berechtigung'
    return 'Hat nicht geklappt'


def fail_note(sid, msg):
    """Grund, warum ein Schritt nicht geklappt hat: steht danach in der Zeile in den Einstellungen. Rohtext nur im Protokoll."""
    nice = nice_reason(msg)
    if msg and nice != (msg or '').strip()[:70]:
        log(f'{sid}: {msg}')
    STATE.setdefault('gruende', {})[sid] = nice
    save_state(STATE)


def fail_reason(sid):
    r = STATE.get('gruende', {}).get(sid)
    return nice_reason(r) if r else None


class Step:
    def __init__(self, sid, cat, name, kind, explain, check, jobs=None, assist=None, open_cmd=None,
                 sub=None, optional=False, need=()):
        self.id, self.cat, self.name, self.kind, self.explain = sid, cat, name, kind, explain
        self._check, self._jobs, self.assist, self.open_cmd = check, jobs, assist, open_cmd
        self.sub, self.optional, self.need = sub, optional, need
        self.status = 'offen'
        self.note = ''

    def check(self):
        if TEST and self.id in TEST_STATUS:
            self.status = TEST_STATUS[self.id]
            return self.status
        try:
            s = self._check()
        except Exception as e:  # eine kaputte Prüfung soll die App nicht aufhalten
            log(f'Prüfung {self.id}: {e}')
            s = 'offen'
        self.update = s == 'update'  # installiert, aber es gibt eine neuere Fassung
        if self.update:
            s = 'offen'
        if s == 'offen' and self.optional:
            s = 'opt'
        if s in ('ok', 'hide') and STATE.get('gruende', {}).get(self.id):
            STATE['gruende'].pop(self.id, None)  # geklappt: alter Fehlergrund gilt nicht mehr
            save_state(STATE)
        self.status = s
        return s

    def jobs(self):
        js = self._jobs() if self._jobs else []
        if getattr(self, 'update', False) and self.id in APP_PROCS and js:
            # Lia 28.12.: App vor dem Update schließen, danach wieder öffnen (nur wenn sie offen war)
            return close_reopen_jobs(self.name.replace('Feder ', ''), APP_PROCS[self.id], js, self.id)
        return js

    @property
    def runnable(self):
        """Läuft mit „Ausführen“ ohne weitere Fragen."""
        return self.kind in 'AL' and self._jobs is not None and self.status in ('offen', 'opt')


# Programmnamen (argv[0], Skript oder -m Modul) der eigenen Apps, für Schließen und Wiederöffnen beim Update
APP_PROCS = {
    'capture': ('feder-capture',), 'control': ('feder-control',), 'editor': ('feder-editor',), 'faceid': ('faceid',),
    'files': ('feder-files',), 'notes': ('feder-note', 'feder_note', 'feder-pad', 'feder_pad'),
    'office': ('feder-office', 'wordcraft', 'gridcraft', 'deckcraft'), 'printer': ('feder-printer',), 'tresor': ('feder-tresor',),
}


# Nur diese dürfen per SIGTERM geschlossen werden: dabei geht nachweislich nichts verloren (kein Text, keine laufende Arbeit).
# Alle anderen bleiben offen und werden mit „X ist noch offen“ übersprungen (Lia/Koordinator 28.12.).
SAFE_CLOSE = {'faceid', 'printer'}
CLOSE_OK = set()        # vom Nutzer vor dem Lauf freigegeben („Weiter“): Schritt-IDs bzw. Flatpak-IDs
_FLATPAK_UPDATES = {}   # zuletzt gefundene Flatpak-Updates, damit der Lauf nicht zweimal sucht


# Apps, die im Hintergrund weiterlaufen und sich für ein Update selbst beenden können (gleich wie Control 1.7.24):
# GAction „ende-fuer-update“ beendet die App nur, wenn kein Fenster sichtbar ist und nichts läuft.
BG_APPS = {'capture': 'io.github.lianehpixel.FederCapture', 'notes': 'io.github.lianehpixel.FederNote'}


def _actions_call(app_id, method, *args):
    return run(['gdbus', 'call', '--session', '--dest', app_id, '--object-path', '/' + app_id.replace('.', '/'),
                '--method', 'org.gtk.Actions.' + method, *args], 10)


def can_end_for_update(sid):
    app_id = BG_APPS.get(sid)
    if not app_id:
        return False
    code, out = _actions_call(app_id, 'List')
    return code == 0 and "'ende-fuer-update'" in out


def end_for_update(sid, procs, sec=8):
    """True, wenn sich die App selbst beendet hat; False: Fenster offen oder Aufnahme läuft."""
    _actions_call(BG_APPS[sid], 'Activate', 'ende-fuer-update', '[]', '{}')
    end = time.time() + sec
    while time.time() < end and any(alive(p) for p, _a in procs):
        time.sleep(0.3)
    return not any(alive(p) for p, _a in procs)


def background_cmd(sid, argv):
    """Gleicher Start wie vorher, aber im Hintergrund (ohne Fenster)."""
    if '--hintergrund' in argv:
        return list(argv)
    names = APP_PROCS.get(sid, ())
    i = next((k for k, x in enumerate(argv) if os.path.basename(x) in names), None)
    return (argv[:i + 1] if i is not None else [names[0]]) + ['--hintergrund']


def safe_to_close(sid, argv):
    return sid in SAFE_CLOSE or (sid == 'notes' and '--hintergrund' in argv)


def find_procs(names):
    """Eigene laufende Prozesse, deren Programm einer der Namen ist: [(pid, argv)]."""
    me, uid, found = os.getpid(), os.getuid(), []
    for d in os.listdir('/proc'):
        if not d.isdigit() or int(d) == me:
            continue
        try:
            if os.stat(f'/proc/{d}').st_uid != uid:
                continue
            argv = [a for a in open(f'/proc/{d}/cmdline', 'rb').read().decode('utf-8', 'replace').split('\0') if a]
        except OSError:
            continue
        if not argv or '--sudo' in argv or '--askpass' in argv:
            continue
        cand = [os.path.basename(argv[0])]
        if cand[0].startswith('python') and len(argv) > 1:
            cand.append(argv[2] if argv[1] == '-m' and len(argv) > 2 else os.path.basename(argv[1]))
        if any(c in names for c in cand):
            found.append((int(d), argv))
    return found


def alive(pid):
    try:
        os.kill(pid, 0)
        return not open(f'/proc/{pid}/stat').read().split(') ')[1].startswith('Z')
    except (OSError, IndexError):
        return False


def close_procs(procs, wait=15):
    """Normal beenden (SIGTERM, wie beim Abmelden), nie hart. True, wenn alle zu sind."""
    for pid, _a in procs:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    end = time.time() + wait
    while time.time() < end and any(alive(p) for p, _a in procs):
        time.sleep(0.3)
    return not any(alive(p) for p, _a in procs)


def reopen(argvs):
    for argv in argvs:
        try:
            subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True, cwd=HOME)
        except OSError as e:
            log(f'Wiederöffnen {argv[0]}: {e}')


def has_children(pid):
    """Läuft unter dem Prozess noch etwas (z. B. eine Aufnahme)?"""
    try:
        for t in os.listdir(f'/proc/{pid}/task'):
            if open(f'/proc/{pid}/task/{t}/children').read().strip():
                return True
    except OSError:
        pass
    return False


def flatpak_updates(refresh=True):
    if refresh or 'apps' not in _FLATPAK_UPDATES:
        code, out = run(['flatpak', 'remote-ls', '--updates', '--app', '--columns=application'], 120)
        _FLATPAK_UPDATES['apps'] = set(out.split()) if code == 0 else set()
    return _FLATPAK_UPDATES['apps']


def open_apps_to_close(steps):
    """Offene Apps, die für den Lauf geschlossen werden müssten und Ungespeichertes haben könnten: [(schlüssel, name)]."""
    out = []
    for s in steps:
        if s.id == 'updates':
            ups = flatpak_updates()
            out += [(a, flatpak_name(a)) for a in sorted(flatpak_running()) if a in ups]
        elif getattr(s, 'update', False) and s.id in APP_PROCS:
            procs = find_procs(APP_PROCS[s.id])
            if not procs or all(safe_to_close(s.id, a) for _p, a in procs):
                continue
            if can_end_for_update(s.id):
                continue  # beendet sich selbst, nur wenn nichts offen ist; ohne Frage
            out.append((s.id, s.name.replace('Feder ', '')))
        elif s.id in ('firefox', 'firefox-zurueck') and ff_main_procs():
            out.append(('firefox', 'Firefox'))
        elif s.id in ('bravehintergrund', 'bravehintergrund-zurueck') and brave_main_procs():
            out.append(('brave', 'Brave'))
    return out


def close_reopen_jobs(name, names, jobs, sid=''):
    held = {'argv': []}

    def close():
        procs = find_procs(names)
        if not procs:
            return True, ''
        if can_end_for_update(sid):
            if not end_for_update(sid, procs):
                return False, f'{name} ist noch offen'
            held['argv'] = [background_cmd(sid, a) for _p, a in procs[:1]]
            return True, ''
        if not all(safe_to_close(sid, a) for _p, a in procs):
            # könnte Ungespeichertes haben: nur nach „Weiter“ schließen, laufende Aufnahme nie
            if sid not in CLOSE_OK or (sid == 'capture' and any(has_children(pid) for pid, _a in procs)):
                return False, f'{name} ist noch offen'
        held['argv'] = [a for _p, a in procs]
        if not close_procs(procs):
            held['argv'] = []
            return False, f'{name} ist noch offen'
        return True, ''

    def again():
        reopen(held['argv'])
        return True, ''
    j = Job('user', f'Wieder öffnen: {name}', again)
    j.always = True
    return [Job('user', f'{name} wird geschlossen', close)] + jobs + [j]


def flatpak_running():
    """Laufende Flatpak-Apps: {app_id: [pid der App]}."""
    code, out = run(['flatpak', 'ps', '--columns=child-pid,application'], 20)
    apps = {}
    for line in out.splitlines() if code == 0 else []:
        parts = line.split()
        if len(parts) == 2 and parts[0].isdigit():
            apps.setdefault(parts[1], []).append(int(parts[0]))
    return apps


def flatpak_name(app_id):
    """Angezeigter Name einer Flatpak-App (aus ihrem Starter), sonst letzter Teil der ID."""
    for base in ('/var/lib/flatpak/exports/share/applications', os.path.join(HOME, '.local/share/flatpak/exports/share/applications')):
        try:
            m = re.search(r'^Name=(.+)$', open(os.path.join(base, app_id + '.desktop'), encoding='utf-8').read(), re.M)
            if m:
                return m.group(1).strip()
        except OSError:
            pass
    return app_id.rsplit('.', 1)[-1]


def flatpak_job(app_id, name):
    def work():
        code, out = run_live(['flatpak', 'install', '-y', '--noninteractive', 'flathub', app_id], 1800)
        global _flatpaks
        _flatpaks = None
        return code == 0, out[-300:]
    return [Job('user', f'{name} wird installiert', work)]


def feder_term_job(name, pattern, where='dist', repo=APPS_REPO):
    """Eigene App mit Installer: herunterladen, dann im Terminal ausführen (der Installer fragt selbst nach sudo)."""
    holder = {}

    def fetch():
        n = newest(repo, where, pattern)
        if not n:
            return False, (f'{name}: keine Datei auf GitHub gefunden' if net_ok() else 'Keine Internetverbindung')
        holder['file'] = download(n[2], n[1])
        return True, ''
    return [Job('user', f'{name} wird geladen', fetch),
            Job('term', f'{name} wird installiert', lambda: f'bash "{holder["file"]}"' if 'file' in holder else None)]


def feder_rpm_job(name, pattern, where, repo):
    holder = {}

    def fetch():
        n = newest(repo, where, pattern)
        if not n:
            return False, (f'{name}: keine Datei auf GitHub gefunden' if net_ok() else 'Keine Internetverbindung')
        holder['file'] = download(n[2], n[1])
        return True, ''
    return [Job('user', f'{name} wird geladen', fetch),
            Job('root', f'{name} wird installiert', lambda: ['install-rpm', holder['file']] if 'file' in holder else None)]


def ext_step(sid, name, uuid, explain):
    def check():
        if ext_enabled(uuid):
            return 'ok'
        if ext_passt_nicht(uuid):
            return 'passt-nicht'
        return 'offen'

    def jobs():
        def work():
            pre = ext_precheck(uuid, name)
            if pre:
                return pre
            ok, msg = ext_install(uuid)
            return ok, msg
        return [Job('user', f'{name} wird installiert', work)]
    st = Step(sid, 'Design', name, 'A', explain, check, jobs)
    st.undo = lambda: [Job('user', f'{name} wird ausgeschaltet', lambda: (ext_disable(uuid), ''))]
    return st


def ext_disable(uuid):
    run(['gnome-extensions', 'disable', uuid], 20)
    exts = re.findall(r"'([^']+)'", gget('org.gnome.shell', 'enabled-extensions') or '')
    if uuid in exts:
        gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts if x != uuid) + ']')
    return True


GDM_FILE = '/etc/dconf/db/gdm.d/99-feder-assistant'
LOGIN_BG_DCONF = '/etc/dconf/db/gdm.d/98-feder-anmeldebild'
LOGIN_BG_CACHE = os.path.join(HOME, '.cache', 'feder-assistant', 'anmeldebild.jpg')


SB_UUID = 'feder-sperrbild@lianehpixel.github.io'
SB_SRC = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'sperrbild')
SB_DIR = os.path.join(HOME, '.local', 'share', 'gnome-shell', 'extensions', SB_UUID)


def sperrbild_set(on):
    """Sperrbildschirm mit dem Anmeldebild an/aus. GNOME lädt eine neue Erweiterung erst nach dem Anmelden:
    eingeschaltet wird sie dann durch einen einmaligen Autostart (wie das Schnellmenü)."""
    sh = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'sperrbild-einschalten.sh')
    auto = os.path.join(HOME, '.config', 'autostart', 'feder-sperrbild-einschalten.desktop')
    if TEST:
        return True, ''
    if on:
        if not os.path.isdir(SB_SRC):
            return True, ''  # ältere Installation ohne Erweiterung: Anmeldebild trotzdem gesetzt
        shutil.rmtree(SB_DIR, ignore_errors=True)
        shutil.copytree(SB_SRC, SB_DIR)
        if ext_state(SB_UUID) in ('ACTIVE', 'ENABLED'):
            return True, ''
        run(['gnome-extensions', 'enable', SB_UUID], 20)
        if ext_state(SB_UUID) not in ('ACTIVE', 'ENABLED'):
            os.makedirs(os.path.dirname(auto), exist_ok=True)
            with open(sh, 'w') as f:
                f.write(f'#!/bin/sh\nsleep 5\ngnome-extensions enable {SB_UUID}\nrm -f "{auto}"\n')
            os.chmod(sh, 0o755)
            with open(auto, 'w') as f:
                f.write(f'[Desktop Entry]\nType=Application\nName=Sperrbild einschalten\nNoDisplay=true\nExec={sh}\n')
    else:
        run(['gnome-extensions', 'disable', SB_UUID], 20)
        for f in (auto, sh):
            try:
                os.remove(f)
            except OSError:
                pass
        shutil.rmtree(SB_DIR, ignore_errors=True)
    return True, ''


def login_bg_prepare(src, darken):
    """Bild für den Anmeldebildschirm vorbereiten: höchstens 3840 px breit, als JPEG; eigene Bilder etwas
    abgedunkelt, damit die weiße Schrift lesbar bleibt. Der Helfer kopiert nur diese Datei."""
    pb = GdkPixbuf.Pixbuf.new_from_file(src)
    pb = pb.apply_embedded_orientation() or pb
    w, h = pb.get_width(), pb.get_height()
    if w > 3840:
        pb = pb.scale_simple(3840, int(h * 3840 / w), GdkPixbuf.InterpType.BILINEAR)
    if pb.get_has_alpha():
        pb = pb.composite_color_simple(pb.get_width(), pb.get_height(), GdkPixbuf.InterpType.BILINEAR, 255, 64, 0x1d1d20, 0x1d1d20)
    if darken:
        black = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, pb.get_width(), pb.get_height())
        black.fill(0x000000ff)
        black.composite(pb, 0, 0, pb.get_width(), pb.get_height(), 0, 0, 1, 1, GdkPixbuf.InterpType.NEAREST, 90)
    os.makedirs(os.path.dirname(LOGIN_BG_CACHE), exist_ok=True)
    pb.savev(LOGIN_BG_CACHE, 'jpeg', ['quality'], ['90'])
    return LOGIN_BG_CACHE


def manual_step(sid, name, explain, check=None, assist='manuell'):
    return Step(sid, 'Design', name, 'S', explain, check or (lambda: 'ok' if marked(sid) else 'offen'), assist=assist)



# --- Eigene App-Symbole (aus Lias Projekt „Apps“, liegen dem Assistant bei)
# Das Skript legt ein eigenes Symbolthema „Lia-Symbole“ an, das alles Übrige vom bisherigen Thema (z. B. Papirus) erbt.
SYMBOLE_PAKET = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'symbole.tar.gz')
_DATA = os.environ.get('XDG_DATA_HOME') or os.path.join(HOME, '.local', 'share')
SYMBOLE_STAND = os.path.join(_DATA, 'lia-symbole')
LIA_THEME = 'Lia-Symbole'
LIA_THEME_INDEX = os.path.join(_DATA, 'icons', LIA_THEME, 'index.theme')
SYMBOLE_FASSUNG = '11'  # Fassung des beiliegenden Skripts; bei neuer Fassung wird „Ausführen“ wieder angeboten
SYMBOLE_MARKE = os.path.join(SYMBOLE_STAND, 'assistant-fassung')


def lia_theme_active():
    return (gget('org.gnome.desktop.interface', 'icon-theme') or '') == LIA_THEME and os.path.exists(LIA_THEME_INDEX)


def theme_name_fix():
    """Sichtbarer Name des Symbolthemas ohne persönlichen Namen (Ordnername bleibt, damit nichts bricht)."""
    try:
        lines = open(LIA_THEME_INDEX, encoding='utf-8').read().splitlines()
    except OSError:
        return
    new = ['Name=Feder Symbole' if l.startswith('Name=') else 'Comment=App-Symbole' if l.startswith('Comment=') else l for l in lines]
    if new != lines:
        try:
            open(LIA_THEME_INDEX, 'w', encoding='utf-8').write('\n'.join(new) + '\n')
        except OSError:
            pass


def chk_symbole():
    theme_name_fix()
    if not (lia_theme_active() and os.path.exists(os.path.join(SYMBOLE_STAND, 'installiert.json'))):
        return 'offen'
    try:
        return 'ok' if open(SYMBOLE_MARKE).read().strip() == SYMBOLE_FASSUNG else 'offen'
    except OSError:
        return 'offen'


def _undo_feder_symbole():
    """Aufräumen der kurzlebigen Fassung aus Assistant 1.0.30 (Ordner feder-symbole)."""
    state = os.path.join(_DATA, 'feder-symbole')
    man = os.path.join(state, 'installiert.json')
    if not os.path.exists(man):
        return
    try:
        for item in reversed(json.load(open(man, encoding='utf-8'))):
            if os.path.exists(item['file']):
                os.remove(item['file'])
            if item.get('backup') and os.path.exists(item['backup']):
                shutil.move(item['backup'], item['file'])
    except (OSError, ValueError, KeyError) as e:
        log(f'feder-symbole aufräumen: {e}')
    shutil.rmtree(state, ignore_errors=True)


def symbole_jobs(back=False):
    def work():
        if not os.path.exists(SYMBOLE_PAKET):
            return False, 'Symbole fehlen, bitte Assistant neu installieren'
        _undo_feder_symbole()
        tmp = tempfile.mkdtemp(prefix='symbole-')
        try:
            with tarfile.open(SYMBOLE_PAKET) as t:
                t.extractall(tmp, filter='data')
            cmd = ['python3', '-I', os.path.join(tmp, 'installer.py'), os.path.join(tmp, 'symbole')]
            if back:
                cmd.append('--zurueck')
            code, out = run_live(cmd, 120)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if code != 0:
            return False, (out.strip().splitlines() or ['Fehler'])[-1]
        if not back and os.path.isdir(SYMBOLE_STAND):
            open(SYMBOLE_MARKE, 'w').write(SYMBOLE_FASSUNG)
        try:  # alte Sicherungen konnten die Fensterklasse der Web-Apps zurückdrehen (Dock zeigte Brave)
            webapps_fix_class()
        except OSError as e:
            log(f'Web-Apps nach Symbolen: {e}')
        missing = [l for l in out.splitlines() if l.startswith('Nicht gefunden')]
        return True, missing[0] if missing else ''
    return [Job('user', 'Alte Symbole kommen zurück' if back else 'Symbole werden eingesetzt', work)]


# --- Web-Apps über Brave (eigene Fenster mit eigenem Symbol)
WEBAPPS = [  # (Kennung, Name, Adresse, Namen, an denen eine schon vorhandene Brave-App erkannt wird)
    ('youtube', 'YouTube', 'https://www.youtube.com/', ('YouTube',)),
    ('crunchyroll', 'Crunchyroll', 'https://www.crunchyroll.com/', ('Crunchyroll',)),
    ('netflix', 'Netflix', 'https://www.netflix.com/', ('Netflix',)),
    ('primevideo', 'Prime Video', 'https://www.primevideo.com/', ('Prime Video', 'Amazon Prime Video', 'Amazon Prime')),
    ('googlemaps', 'Google Maps', 'https://www.google.com/maps', ('Google Maps',)),
    ('whatsapp', 'WhatsApp', 'https://web.whatsapp.com/', ('WhatsApp', 'WhatsApp Web')),
]
WEBAPP_DIR = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'webapps')


def webapps_own():
    """Selbst hinzugefügte Web-Apps (Lia 28.12.), gemerkt in stand.json: [{"id", "name", "url"}]."""
    return [(w['id'], w['name'], w['url'], (w['name'],)) for w in STATE.get('webapps_eigene', [])
            if isinstance(w, dict) and w.get('id') and w.get('url')]


def all_webapps():
    return WEBAPPS + webapps_own()


def webapp_own_add(name, url):
    url = url.strip()
    if not re.match(r'^https?://', url):
        url = 'https://' + url
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'app'
    wid = 'e-' + slug
    known = {w[0] for w in all_webapps()}
    n = 2
    while wid in known:
        wid = f'e-{slug}-{n}'
        n += 1
    STATE.setdefault('webapps_eigene', []).append({'id': wid, 'name': name.strip(), 'url': url})
    save_state(STATE)
    return wid


def webapp_own_remove(wid):
    ok, msg = webapp_set(wid, False)
    for d in ('scalable', '256x256'):
        for ext in ('svg', 'png'):
            try:
                os.remove(os.path.join(HOME, '.local', 'share', 'icons', 'hicolor', d, 'apps', f'feder-web-{wid}.{ext}'))
            except OSError:
                pass
    STATE['webapps_eigene'] = [w for w in STATE.get('webapps_eigene', []) if w.get('id') != wid]
    STATE['webapps_aus'] = [x for x in STATE.get('webapps_aus', []) if x != wid]
    save_state(STATE)
    return ok, msg
APPS_DIR = os.path.join(HOME, '.local', 'share', 'applications')


def brave_cmd():
    if has('brave-browser'):
        return ['brave-browser']
    if flatpak_ok('com.brave.Browser'):
        return ['flatpak', 'run', 'com.brave.Browser']
    return None


def webapp_names():
    """Namen aller Starter im eigenen Ordner (dort legt auch Brave seine Web-Apps ab)."""
    names = set()
    for f in glob.glob(os.path.join(APPS_DIR, '*.desktop')):
        try:
            for line in open(f, encoding='utf-8', errors='replace'):
                if line.startswith('Name='):
                    names.add(line[5:].strip())
                    break
        except OSError:
            pass
    return names


def webapp_prefix():
    """Brave als Flatpak: GNOME ordnet Fenster aus der Sandbox nur Startern zu, deren Name mit der App-Kennung beginnt."""
    b = brave_cmd()
    return 'com.brave.Browser.' if b and b[0] == 'flatpak' else ''


def webapp_file(wid, prefix=None):
    return os.path.join(APPS_DIR, f'{webapp_prefix() if prefix is None else prefix}feder-web-{wid}.desktop')


def webapps_wrong_name():
    """Starter mit dem falschen Namen (passt nicht zur Brave-Installation): Dock zeigt dann Brave statt der App."""
    pre = webapp_prefix()
    other = '' if pre else 'com.brave.Browser.'
    return [w for w in all_webapps() if os.path.exists(webapp_file(w[0], other)) and not os.path.exists(webapp_file(w[0], pre))]


def webapps_missing():
    names = webapp_names()
    aus = set(STATE.get('webapps_aus', []))
    return [w for w in all_webapps() if w[0] not in aus and not os.path.exists(webapp_file(w[0])) and not names & set(w[3])]


def webapp_on(wid):
    w = next((x for x in all_webapps() if x[0] == wid), (wid, '', '', ()))
    return os.path.exists(webapp_file(wid)) or bool(webapp_names() & set(w[3]))


def webapp_set(wid, on):
    """Einzelne Web-App ein- oder ausschalten (aus = nur unser Starter weg, Abwahl gemerkt)."""
    aus = set(STATE.get('webapps_aus', []))
    (aus.discard if on else aus.add)(wid)
    STATE['webapps_aus'] = sorted(aus)
    save_state(STATE)
    if on:
        return webapps_job()[0].payload()
    for pre in (webapp_prefix(), '', 'com.brave.Browser.'):
        try:
            os.remove(webapp_file(wid, pre))
        except OSError:
            pass
    run(['update-desktop-database', '-q', APPS_DIR], 30)
    return True, ''


HICOLOR_APPS = os.path.join(HOME, '.local', 'share', 'icons', 'hicolor')


def webapp_icon_name(wid):
    # eigener Symbolname je Web-App: ein Symbolthema (z. B. Lia-Symbole) kann ihn ersetzen
    return f'feder-web-{wid}'


def webapp_icon_install(wid, name, url):
    """Ersatzbild unter dem Symbolnamen in hicolor ablegen (greift, wenn das Thema keins hat)."""
    svg_dir = os.path.join(HICOLOR_APPS, 'scalable', 'apps')
    png_dir = os.path.join(HICOLOR_APPS, '256x256', 'apps')
    svg = os.path.join(svg_dir, webapp_icon_name(wid) + '.svg')
    png = os.path.join(png_dir, webapp_icon_name(wid) + '.png')
    if os.path.exists(svg) or os.path.exists(png):
        return
    data = None
    try:  # Bild aus den mitgelieferten Symbolen
        with tarfile.open(SYMBOLE_PAKET) as t:
            data = t.extractfile(f'symbole/{name}.svg').read()
    except (OSError, KeyError, AttributeError, tarfile.TarError):
        pass
    if data is None:  # früher angelegtes Bild weiterverwenden
        for ext in ('svg', 'png'):
            old = os.path.join(WEBAPP_DIR, f'{wid}.{ext}')
            if os.path.exists(old) and os.path.getsize(old) > 0:
                data = open(old, 'rb').read()
                if ext == 'png':
                    os.makedirs(png_dir, exist_ok=True)
                    open(png, 'wb').write(data)
                    return
                break
    if data is not None:
        os.makedirs(svg_dir, exist_ok=True)
        open(svg, 'wb').write(data)
        return
    os.makedirs(png_dir, exist_ok=True)  # sonst Symbol der Seite laden
    host = urllib.parse.urlparse(url).netloc
    run(['curl', '-fsSL', '--max-time', '20', '-o', png, f'https://www.google.com/s2/favicons?domain={host}&sz=256'], 30)
    if os.path.exists(png) and os.path.getsize(png) == 0:
        os.remove(png)


def webapps_wrong_icon():
    """Starter, deren Icon= ein fester Pfad oder „web-browser“ ist."""
    bad = []
    for w in all_webapps():
        f = webapp_file(w[0])
        if os.path.exists(f):
            m = re.search(r'^Icon=(.*)$', read(f), re.M)
            if m and (m.group(1).startswith('/') or m.group(1).strip() == 'web-browser'):
                bad.append(w)
    return bad


def webapps_fix_icons():
    for wid, name, url, _ in webapps_wrong_icon():
        webapp_icon_install(wid, name, url)
        f = webapp_file(wid)
        txt = re.sub(r'^Icon=.*$', 'Icon=' + webapp_icon_name(wid), read(f), flags=re.M)
        open(f, 'w', encoding='utf-8').write(txt)


BRAVE_OWN = ('com.brave.Browser.flextop.brave-', 'brave-')
# eigene Bilder für Web-Apps, die direkt in Brave installiert wurden (nach angezeigtem Namen)
BRAVE_OWN_ICONS = {'Pen&Paper': 'Pen-Paper.svg'}


def brave_own_apps():
    """Direkt in Brave installierte Web-Apps, deren Starter fest auf ein Bild zeigt (Symbolthemen greifen dann nicht)."""
    out = []
    for f in glob.glob(os.path.join(APPS_DIR, '*.desktop')):
        base = os.path.basename(f)
        if not base.startswith(BRAVE_OWN) or 'feder-web-' in base:
            continue
        txt = read(f)
        m = re.search(r'^Icon=(/.*)$', txt, re.M)
        if m and '--app-id=' in txt:
            out.append((f, m.group(1).strip()))
    return out


def brave_own_fix():
    for f, img in brave_own_apps():
        name = os.path.basename(f)[:-8]
        txt = read(f)
        title = (re.search(r'^Name=(.*)$', txt, re.M) or [None, ''])[1].strip()
        src, ext = img, os.path.splitext(img)[1].lower() or '.png'
        if title in BRAVE_OWN_ICONS:
            try:
                with tarfile.open(SYMBOLE_PAKET) as t:
                    data = t.extractfile('symbole/' + BRAVE_OWN_ICONS[title]).read()
                d = os.path.join(HICOLOR_APPS, 'scalable', 'apps')
                os.makedirs(d, exist_ok=True)
                open(os.path.join(d, name + '.svg'), 'wb').write(data)
                src = None
            except (OSError, KeyError, AttributeError, tarfile.TarError):
                pass
        if src:
            if not os.path.exists(src):
                continue
            d = os.path.join(HICOLOR_APPS, 'scalable' if ext == '.svg' else '256x256', 'apps')
            os.makedirs(d, exist_ok=True)
            shutil.copyfile(src, os.path.join(d, name + ('.svg' if ext == '.svg' else '.png')))
        open(f, 'w', encoding='utf-8').write(re.sub(r'^Icon=.*$', 'Icon=' + name, txt, flags=re.M))


# Netflix lädt nicht, solange Brave Shields an sind (Lia 28.12.): Shields nur für Netflix aus, als Seiten-Eintrag
# im Brave-Profil, genau wie der Schalter beim Löwen ihn setzt. Nur bei geschlossenem Brave, Sicherung daneben.
# Keine Richtlinie: die zeigt in Brave „Von Organisation verwaltet“ (Lia: Hinweis raus).
BRAVE_POLICY = '/etc/brave/policies/managed/feder-assistant.json'  # aus 1.1.50, wird beim Update entfernt
SHIELDS_AUS = {'netflix': ('www.netflix.com',)}  # netflix.com leitet sofort dorthin weiter
BRAVE_PROFILES = (os.path.join(HOME, '.config', 'BraveSoftware', 'Brave-Browser'),
                  os.path.join(HOME, '.var', 'app', 'com.brave.Browser', 'config', 'BraveSoftware', 'Brave-Browser'))


def brave_profile():
    """Ordner des Brave-Profils passend zur Installation (rpm oder Flatpak)."""
    b = brave_cmd()
    if not b:
        return None
    return BRAVE_PROFILES[1] if b[0] == 'flatpak' else BRAVE_PROFILES[0]


def shields_hosts():
    aus = set(STATE.get('webapps_aus', []))
    return [h for wid, hosts in SHIELDS_AUS.items() if wid not in aus for h in hosts]


def _brave_prefs():
    d = brave_profile()
    f = os.path.join(d, 'Default', 'Preferences') if d else None
    data = {}
    if f and os.path.exists(f):
        try:
            data = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            return f, None
    return f, data


def shields_missing():
    f, data = _brave_prefs()
    if not f or data is None:
        return []
    ex = data.get('profile', {}).get('content_settings', {}).get('exceptions', {}).get('braveShields', {})
    return [h for h in shields_hosts() if (ex.get(f'*://{h}/*,*') or {}).get('setting') != 2]


def brave_running():
    return bool(find_procs(('brave', 'brave-browser', 'brave-browser-stable')))


def brave_main_procs():
    """Brave-Hauptprozess(e), ohne Renderer und Helfer."""
    return [(p, a) for p, a in find_procs(('brave', 'brave-browser', 'brave-browser-stable')) if not any(x.startswith('--type=') for x in a)]


# Brave nicht im Hintergrund weiterlaufen lassen (Lia 30.12.: Einfügen ging erst nach komplettem Beenden wieder).
# Wert background_mode.enabled in „Local State“; Brave schreibt die Datei beim Beenden, darum nur bei geschlossenem Brave.
def _brave_local_state():
    d = brave_profile()
    return os.path.join(d, 'Local State') if d else None


def brave_bg_enabled():
    f = _brave_local_state()
    try:
        return json.load(open(f, encoding='utf-8')).get('background_mode', {}).get('enabled', True) is not False
    except (OSError, ValueError, TypeError, AttributeError):
        return True


def chk_bravehintergrund():
    if not brave_cmd():
        return 'wartet'
    return 'ok' if not brave_bg_enabled() else 'offen'


def _brave_bg_jobs(enable):
    held = {'open': False}

    def close():
        procs = brave_main_procs()
        if not procs:
            return True, ''
        if 'brave' not in CLOSE_OK:
            return False, 'Brave ist noch offen'
        held['open'] = True
        if not close_procs(procs, 30) or brave_running():
            time.sleep(2)
            if brave_running():
                return False, 'Brave ist noch offen'
        return True, ''

    def work():
        f = _brave_local_state()
        if not f:
            return False, 'Brave fehlt'
        data = {}
        if os.path.exists(f):
            try:
                data = json.load(open(f, encoding='utf-8'))
            except (OSError, ValueError):
                return False, 'Brave-Einstellungen nicht lesbar'
            shutil.copy2(f, f + '.vor-assistant')
        else:
            os.makedirs(os.path.dirname(f), exist_ok=True)
        data.setdefault('background_mode', {})['enabled'] = enable
        tmp = f + '.feder-tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, separators=(',', ':'))
        os.replace(tmp, f)
        return True, ''

    def again():
        if held['open']:
            b = brave_cmd()
            if b:
                reopen([b + ['--restore-last-session']])  # Tabs und Web-Apps wie vorher
        return True, ''
    j = Job('user', 'Brave wieder öffnen', again)
    j.always = True
    return [Job('user', 'Brave wird geschlossen', close),
            Job('user', 'Brave wird eingestellt', work), j]


def shields_set():
    """Fehlende Einträge ins Profil schreiben (Brave muss zu sein). True, wenn danach alles passt."""
    miss = shields_missing()
    if not miss:
        return True
    if brave_running():
        return False
    f, data = _brave_prefs()
    if data is None:
        return False
    if os.path.exists(f):
        shutil.copy2(f, f + '.vor-assistant')
    else:
        os.makedirs(os.path.dirname(f), exist_ok=True)
    stamp = str(int((time.time() + 11644473600) * 1000000))
    ex = data.setdefault('profile', {}).setdefault('content_settings', {}).setdefault('exceptions', {}) \
        .setdefault('braveShields', {})
    for h in miss:
        ex[f'*://{h}/*,*'] = {'last_modified': stamp, 'setting': 2}
    tmp = f + '.feder-tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, separators=(',', ':'))
    os.replace(tmp, f)
    if LINE_SINK[0]:
        LINE_SINK[0]('Netflix: Shields aus')
    return True


def chk_webapps():
    if not brave_cmd():
        return 'ok' if not webapps_missing() else 'wartet'
    if shields_missing() and not brave_running():
        return 'update'
    if webapps_wrong_name() or webapps_wrong_class() or webapps_wrong_icon() or brave_own_apps():
        return 'update'
    return 'ok' if not webapps_missing() else 'offen'


def webapps_rename():
    """Alte Starter auf den passenden Namen umstellen, ohne Dubletten; angeheftete Dock-Einträge mitnehmen."""
    wrong = webapps_wrong_name()
    if not wrong:
        return
    pre = webapp_prefix()
    other = '' if pre else 'com.brave.Browser.'
    favs = gget('org.gnome.shell', 'favorite-apps')
    lst = re.findall(r"'([^']+)'", favs or '')
    for w in wrong:
        old_id, new_id = f'{other}feder-web-{w[0]}.desktop', f'{pre}feder-web-{w[0]}.desktop'
        os.remove(os.path.join(APPS_DIR, old_id))  # wird gleich mit richtigem Namen neu angelegt
        lst = [new_id if x == old_id else x for x in lst]
    if favs is not None:
        gset('org.gnome.shell', 'favorite-apps', '[' + ', '.join(f"'{x}'" for x in lst) + ']')


def webapp_class(url, prefix=None):
    """So nennt Brave das Fenster einer --app-Adresse (Wayland app_id), damit das Dock Fenster und Starter
    zusammenbringt. Brave als Flatpak setzt davor „com.brave.Browser.flextop.“ (CHROME_WEB_APP_DESKTOP_ID_PREFIX)."""
    u = urllib.parse.urlparse(url)
    base = 'brave-' + u.netloc + '_' + (u.path or '/').replace('/', '_') + '-Default'
    pre = webapp_prefix() if prefix is None else prefix
    return (pre + 'flextop.' if pre else '') + base


def webapps_wrong_class():
    """Starter mit passendem Namen, aber falscher Fensterklasse (Assistant bis 1.0.43): Dock zeigt Brave."""
    bad = []
    for w in all_webapps():
        f = webapp_file(w[0])
        if not os.path.exists(f):
            continue
        try:
            txt = open(f, encoding='utf-8').read()
        except OSError:
            continue
        if f'StartupWMClass={webapp_class(w[2])}\n' not in txt + '\n':
            bad.append(w)
    return bad


def webapps_fix_class():
    """Nur die Zeile StartupWMClass ersetzen, Symbol und Rest bleiben, wie sie sind."""
    for w in webapps_wrong_class():
        f = webapp_file(w[0])
        lines = [l for l in open(f, encoding='utf-8').read().splitlines() if not l.startswith('StartupWMClass=')]
        out, done = [], False
        for l in lines:
            out.append(l)
            if l.startswith('Exec=') and not done:
                out.append('StartupWMClass=' + webapp_class(w[2]))
                done = True
        if not done:
            out.append('StartupWMClass=' + webapp_class(w[2]))
        open(f, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
        if LINE_SINK[0]:
            LINE_SINK[0](f'{w[1]}: Fensterklasse angepasst')


def webapps_job():
    def work():
        brave = brave_cmd()
        if not brave:
            return False, 'Brave fehlt, bitte zuerst Brave installieren'
        os.makedirs(WEBAPP_DIR, exist_ok=True)
        os.makedirs(APPS_DIR, exist_ok=True)
        themed = lia_theme_active()
        if webapps_wrong_name():
            if themed:  # eigene Symbole kurz zurücknehmen, sie zeigen noch auf die alten Starter
                for j in symbole_jobs(True):
                    j.payload()
            webapps_rename()
        webapps_fix_class()
        webapps_fix_icons()
        brave_own_fix()
        shields_set()
        made = []
        for wid, name, url, _ in webapps_missing():
            if CANCEL[0]:
                return False, 'Abgebrochen'
            webapp_icon_install(wid, name, url)
            import shlex
            exec_ = ' '.join(shlex.quote(x) for x in brave) + ' --app=' + shlex.quote(url)
            with open(webapp_file(wid), 'w', encoding='utf-8') as f:
                f.write('[Desktop Entry]\nType=Application\n'
                        f'Name={name}\nComment=Web-App in Brave\nExec={exec_}\n'
                        f'Icon={webapp_icon_name(wid)}\n'
                        f'StartupWMClass={webapp_class(url)}\nCategories=Network;AudioVideo;\nTerminal=false\n')
            if LINE_SINK[0]:
                LINE_SINK[0](f'{name} angelegt')
            made.append(name)
        if made and (themed or lia_theme_active()):
            # eigene Symbole sind schon eingerichtet: neu anwenden, damit die neuen Web-Apps ihr Symbol bekommen
            for j in symbole_jobs():
                j.payload()
        return True, ''
    return [Job('user', 'Web-Apps werden angelegt', work)]


# --- Keine Zahlen-Blasen an den App-Symbolen im Dock (Dash to Dock)
DOCK_UUID = 'dash-to-dock@micxgx.gmail.com'
DOCK_KEYS = ('show-icons-emblems', 'show-icons-notifications-counter')


def chk_dock_badges():
    if not ext_installed(DOCK_UUID):
        return 'wartet'
    vals = [run(['dconf', 'read', f'/org/gnome/shell/extensions/dash-to-dock/{k}'], 10)[1].strip() for k in DOCK_KEYS]
    return 'ok' if all(v == 'false' for v in vals) else 'offen'


def job_dock_badges():
    def work():
        for k in DOCK_KEYS:
            code, out = run(['dconf', 'write', f'/org/gnome/shell/extensions/dash-to-dock/{k}', 'false'], 10)
            if code != 0:
                return False, out.strip()
        return True, ''
    return [Job('user', 'Zahlen an den App-Symbolen werden ausgeblendet', work)]


def dock_badges_undo():
    def work():
        for k in DOCK_KEYS:
            run(['dconf', 'reset', f'/org/gnome/shell/extensions/dash-to-dock/{k}'], 10)
        return True, ''
    return [Job('user', 'Zahlen werden wieder gezeigt', work)]


# --- Diashow als Hintergrund (GNOME-eigene Hintergrund-XML, Bilder werden lokal kopiert,
#     damit sie auch da sind, wenn die Cloud beim Anmelden noch nicht verbunden ist)
DIASHOW_DIR = os.path.join(HOME, '.local', 'share', 'backgrounds', 'feder-diashow')
DIASHOW_XML = os.path.join(DIASHOW_DIR, 'diashow.xml')
DIASHOW_VORHER = os.path.join(DIASHOW_DIR, 'vorher.json')
DIASHOW_XML_DARK = os.path.join(DIASHOW_DIR, 'diashow-dunkel.xml')
BG = 'org.gnome.desktop.background'
PIC_EXT = ('.jpg', '.jpeg', '.png', '.webp', '.jxl', '.avif')


def diashow_pictures(folder):
    try:
        return sorted(os.path.join(folder, f) for f in os.listdir(folder)
                      if f.lower().endswith(PIC_EXT) and not f.startswith('.') and os.path.isfile(os.path.join(folder, f)))
    except OSError:
        return []


def chk_diashow():
    return 'ok' if 'feder-diashow' in (gget(BG, 'picture-uri') or '') and os.path.exists(DIASHOW_XML) else 'offen'


def diashow_local():
    """Bilder der laufenden Diashow (lokale Kopien)."""
    try:
        return sorted(os.path.join(DIASHOW_DIR, f) for f in os.listdir(DIASHOW_DIR) if f.lower().endswith(PIC_EXT))
    except OSError:
        return []


def diashow_jobs(source, seconds, dark=None):
    """source: Ordner oder Liste einzelner Bilder (Lia 28.12.: Bilder einzeln wählen).
    dark: Liste für den dunklen Stil (Feder-Standard: hell und dunkel getrennt), sonst gleiche Bilder."""
    def work():
        pics = diashow_pictures(source) if isinstance(source, str) else [x for x in source if os.path.isfile(x)]
        if len(pics) < 2:
            return False, 'Weniger als zwei Bilder gewählt'
        os.makedirs(DIASHOW_DIR, exist_ok=True)
        if not os.path.exists(DIASHOW_VORHER):
            json.dump({k: gget(BG, k) for k in ('picture-uri', 'picture-uri-dark', 'picture-options')},
                      open(DIASHOW_VORHER, 'w', encoding='utf-8'))
        neu = DIASHOW_DIR + '.neu'
        shutil.rmtree(neu, ignore_errors=True)
        os.makedirs(neu)
        names = []
        for i, src in enumerate(pics, 1):  # erst kopieren (Quelle kann eine alte Kopie sein), dann tauschen
            if CANCEL[0]:
                shutil.rmtree(neu, ignore_errors=True)
                return False, 'Abgebrochen'
            n = f'{i:03d}{os.path.splitext(src)[1].lower()}'
            shutil.copyfile(src, os.path.join(neu, n))
            names.append(n)
            if LINE_SINK[0]:
                LINE_SINK[0](f'[{i}/{len(pics)}] {os.path.basename(src)}')
        for f in os.listdir(DIASHOW_DIR):
            if f.lower().endswith(PIC_EXT):
                os.remove(os.path.join(DIASHOW_DIR, f))
        for n in names:
            os.replace(os.path.join(neu, n), os.path.join(DIASHOW_DIR, n))
        shutil.rmtree(neu, ignore_errors=True)
        local = [os.path.join(DIASHOW_DIR, n) for n in names]
        from xml.sax.saxutils import escape

        def write_xml(files, path):
            parts = ['<background>', '  <starttime><year>2026</year><month>1</month><day>1</day>'
                     '<hour>0</hour><minute>0</minute><second>0</second></starttime>']
            for i, f in enumerate(files):
                nxt = files[(i + 1) % len(files)]
                parts.append(f'  <static><duration>{seconds}.0</duration><file>{escape(f)}</file></static>')
                parts.append(f'  <transition><duration>2.0</duration><from>{escape(f)}</from><to>{escape(nxt)}</to></transition>')
            parts.append('</background>')
            tmp = path + '.neu'
            open(tmp, 'w', encoding='utf-8').write('\n'.join(parts) + '\n')
            os.replace(tmp, path)
        write_xml(local, DIASHOW_XML)
        uri = 'file://' + DIASHOW_XML
        uri_dark = uri
        dark_dir = os.path.join(DIASHOW_DIR, 'dunkel')
        shutil.rmtree(dark_dir, ignore_errors=True)
        if dark and len([x for x in dark if os.path.isfile(x)]) >= 2:
            os.makedirs(dark_dir)
            dl = []
            for i, src in enumerate([x for x in dark if os.path.isfile(x)], 1):
                n = os.path.join(dark_dir, f'{i:03d}{os.path.splitext(src)[1].lower()}')
                shutil.copyfile(src, n)
                dl.append(n)
            write_xml(dl, DIASHOW_XML_DARK)
            uri_dark = 'file://' + DIASHOW_XML_DARK
        else:
            try:
                os.remove(DIASHOW_XML_DARK)
            except OSError:
                pass
        gset(BG, 'picture-uri', f"'{uri}'")
        gset(BG, 'picture-uri-dark', f"'{uri_dark}'")
        gset(BG, 'picture-options', "'zoom'")
        STATE.setdefault('wahl', {})['diashow'] = {'ordner': source if isinstance(source, str) else '', 'sekunden': seconds}
        save_state(STATE)
        return True, f'{len(local)} Bilder'
    return [Job('user', 'Diashow wird eingerichtet', work)]


def diashow_undo():
    def work():
        try:
            old = json.load(open(DIASHOW_VORHER, encoding='utf-8'))
        except (OSError, ValueError):
            old = {}
        for k in ('picture-uri', 'picture-uri-dark', 'picture-options'):
            if old.get(k):
                gset(BG, k, f"'{old[k]}'")
            else:
                run(['gsettings', 'reset', BG, k], 10)
        shutil.rmtree(DIASHOW_DIR, ignore_errors=True)
        return True, ''
    return [Job('user', 'Vorheriger Hintergrund kommt zurück', work)]


# --- Ruhige App-Übersicht: Blur my Shell nur für die Übersicht, stark weich und dunkel.
#     Dock, obere Leiste, Sperrbildschirm und Desktop bleiben unverändert.
BMS_UUID = 'blur-my-shell@aunetx'
BMS = '/org/gnome/shell/extensions/blur-my-shell/'
BMS_PIPE = 'pipeline_feder'
BMS_KEYS = ('overview/blur', 'overview/pipeline', 'overview/pipeline-auto-mode', 'overview/style-components', 'pipelines',
            'appfolder/style-dialogs')
BMS_STAND = os.path.join(STATE_DIR, 'uebersicht-vorher.json')


def dconf_read(key):
    return run(['dconf', 'read', BMS + key], 10)[1].strip()


UEBERSICHT_FASSUNG = 3  # 3: Ordner dunkel mit heller Schrift; dunkler und weicher als in 1.0.36; ältere Einrichtung bietet „Ausführen“ wieder an


def chk_uebersicht():
    if not ext_enabled(BMS_UUID):
        return 'passt-nicht' if ext_passt_nicht(BMS_UUID) else 'offen'
    ok = dconf_read('overview/pipeline') == f"'{BMS_PIPE}'" and marked('uebersicht-fassung') == UEBERSICHT_FASSUNG
    return 'ok' if ok else 'offen'


def uebersicht_jobs():
    def install():
        if ext_enabled(BMS_UUID):
            return True, ''
        pre = ext_precheck(BMS_UUID, 'Blur my Shell')
        if pre:
            return pre
        had = ext_installed(BMS_UUID)
        ok, msg = ext_install(BMS_UUID)
        if ok and not had:
            mark('bms-von-assistant')
        return ok, msg

    def configure():
        if not ext_installed(BMS_UUID):
            return False, 'Blur my Shell ist nicht installiert'
        if not os.path.exists(BMS_STAND):  # jetzige Werte merken, „Zurück“ stellt genau sie wieder her
            os.makedirs(STATE_DIR, exist_ok=True)
            json.dump({k: dconf_read(k) for k in BMS_KEYS}, open(BMS_STAND, 'w'))
        else:  # ältere Sicherung um neue Schlüssel ergänzen, damit „Zurück“ auch sie zurückstellt
            try:
                stand = json.load(open(BMS_STAND))
                if any(k not in stand for k in BMS_KEYS):
                    stand.update({k: dconf_read(k) for k in BMS_KEYS if k not in stand})
                    json.dump(stand, open(BMS_STAND, 'w'))
            except (OSError, ValueError):
                pass
        # eigene Pipeline: starker Weichzeichner, deutlich dunkler
        try:
            cur = dconf_read('pipelines')
            pipes = GLib.Variant.parse(GLib.VariantType.new('a{sv}'), cur, None, None).unpack() if cur else {}
        except Exception:
            pipes = {}
        # Effekt aus der vorhandenen Standard-Pipeline übernehmen (Name und Werte hängen von der Version ab),
        # nur stärker weich und dunkler; die Standard-Pipeline selbst bleibt unverändert
        base = (pipes.get('pipeline_default') or {}).get('effects') or []
        eff = next((dict(e) for e in base if 'blur' in str(e.get('type', ''))), None)
        if eff:
            params = dict(eff.get('params') or {})
            for k in list(params):
                if 'radius' in k:
                    params[k] = max(float(params[k]) * 4, 120.0) if isinstance(params[k], float) else max(int(params[k]) * 4, 120)
            params['brightness'] = 0.3
            eff.update(id='effect_feder0000001', params=params)
        else:
            eff = {'type': 'native_static_gaussian_blur', 'id': 'effect_feder0000001',
                   'params': {'radius': 120, 'unscaled_radius': 120, 'brightness': 0.3}}
        pipes[BMS_PIPE] = {'name': 'Übersicht ruhig', 'effects': [eff]}
        def v(x):
            if isinstance(x, bool):
                return GLib.Variant('b', x)
            if isinstance(x, int):
                return GLib.Variant('i', x)
            if isinstance(x, float):
                return GLib.Variant('d', x)
            if isinstance(x, str):
                return GLib.Variant('s', x)
            if isinstance(x, list):
                return GLib.Variant('av', [v(i) for i in x])
            return GLib.Variant('a{sv}', {k: v(i) for k, i in x.items()})
        text = GLib.Variant('a{sv}', {k: v(i) for k, i in pipes.items()}).print_(True)
        writes = [('pipelines', text), ('overview/blur', 'true'), ('overview/pipeline-auto-mode', 'false'),
                  ('overview/pipeline', f"'{BMS_PIPE}'"), ('overview/style-components', '2'),
                  ('appfolder/style-dialogs', '1')]  # geöffnete Ordner dunkel mit heller Schrift (0 hell, 1 dunkel, 2 automatisch)
        for k, val in writes:
            code, out = run(['dconf', 'write', BMS + k, val], 10)
            if code != 0:
                return False, out.strip()[-200:]
        mark('uebersicht-fassung', UEBERSICHT_FASSUNG)
        return True, ''
    return [Job('user', 'Blur my Shell wird installiert', install),
            Job('user', 'App-Übersicht wird abgedunkelt', configure)]


def uebersicht_undo():
    def work():
        try:
            old = json.load(open(BMS_STAND))
        except (OSError, ValueError):
            old = {}
        for k, val in old.items():
            if val:
                run(['dconf', 'write', BMS + k, val], 10)
            else:
                run(['dconf', 'reset', BMS + k], 10)
        if marked('bms-von-assistant'):
            run(['gnome-extensions', 'uninstall', BMS_UUID], 20)
            mark('bms-von-assistant', False)
        mark('uebersicht-fassung', False)
        try:
            os.remove(BMS_STAND)
        except OSError:
            pass
        return True, ''
    return [Job('user', 'App-Übersicht wie vorher', work)]


# --- Dock passend zum Hintergrund: helles Bild = Dock weiß durchscheinend (Benutzerdienst prüft jede Minute)
DOCKFARBE_PY = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'feder-dockfarbe.py')
DOCKFARBE_UNIT = os.path.join(HOME, '.config', 'systemd', 'user', 'feder-dockfarbe.service')


def chk_dockfarbe():
    if not ext_installed(DOCK_UUID):
        return 'wartet'
    code, out = run(['systemctl', '--user', 'is-enabled', 'feder-dockfarbe.service'], 10)
    return 'ok' if out.strip() == 'enabled' else 'offen'


def dockfarbe_jobs():
    def work():
        if not os.path.exists(DOCKFARBE_PY):
            return False, 'Hilfsdatei fehlt, bitte Assistant neu installieren'
        os.makedirs(os.path.dirname(DOCKFARBE_UNIT), exist_ok=True)
        with open(DOCKFARBE_UNIT, 'w') as f:
            f.write('[Unit]\nDescription=Dock-Farbe passend zum Hintergrund (Feder Assistant)\n'
                    'After=graphical-session.target\nPartOf=graphical-session.target\n\n'
                    f'[Service]\nExecStart=/usr/bin/python3 {DOCKFARBE_PY}\nRestart=on-failure\nRestartSec=30\n\n'
                    '[Install]\nWantedBy=graphical-session.target\n')
        run(['systemctl', '--user', 'daemon-reload'], 20)
        code, out = run(['systemctl', '--user', 'enable', '--now', 'feder-dockfarbe.service'], 20)
        if code != 0:
            return False, out.strip()[-200:]
        run(['systemctl', '--user', 'restart', 'feder-dockfarbe.service'], 20)
        return True, ''
    return [Job('user', 'Dock-Farbe wird eingerichtet', work)]


def dockfarbe_undo():
    def work():
        run(['systemctl', '--user', 'disable', '--now', 'feder-dockfarbe.service'], 20)
        if os.path.exists(DOCKFARBE_PY):
            run(['python3', DOCKFARBE_PY, '--zurueck'], 30)
        try:
            os.remove(DOCKFARBE_UNIT)
        except OSError:
            pass
        run(['systemctl', '--user', 'daemon-reload'], 20)
        return True, ''
    return [Job('user', 'Dock wie vorher', work)]



# --- Startbildschirm „Feder“ (Plymouth, Abfrage des Festplatten-Passworts)
STARTBILD_VERSION = '1.0.0'


def chk_startbild():
    if not os.path.exists('/usr/libexec/feder-assistant-startbildschirm'):
        return 'offen'
    code, out = run(['plymouth-set-default-theme'], 10)
    if code != 0 or out.strip() != 'feder':
        return 'offen'
    return 'ok' if read('/usr/share/plymouth/themes/feder/version').strip() == STARTBILD_VERSION else 'update'


def startbild_jobs():
    return [Job('root', 'Startbildschirm wird eingerichtet', ['startbildschirm']),
            Job('root', 'Startdateien werden neu gebaut', ['initramfs'])]


def startbild_undo():
    return [Job('root', 'Vorheriger Startbildschirm kommt zurück', ['startbildschirm-weg']),
            Job('root', 'Startdateien werden neu gebaut', ['initramfs'])]


# --- App-Übersicht ordnen (Freizeit, Alltag, Ordner Tools/System/Gnome)
ORDNEN_PY = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'uebersicht-ordnen.py')


def chk_ordnen():
    if not os.path.exists(ORDNEN_PY):
        return 'offen'
    return run(['python3', ORDNEN_PY, '--pruefen'], 20)[1].strip() or 'offen'


def ordnen_jobs():
    def work():
        code, out = run(['python3', ORDNEN_PY], 60)
        return code == 0, ('' if code == 0 else out.strip()[-200:])
    return [Job('user', 'App-Übersicht wird geordnet', work)]


def ordnen_undo():
    def work():
        code, out = run(['python3', ORDNEN_PY, '--zurueck'], 60)
        return code == 0, ('' if code == 0 else out.strip()[-200:])
    return [Job('user', 'Alte Ordnung der App-Übersicht kommt zurück', work)]


# --- Übersicht: Pfeiltasten (eigene kleine Erweiterung, nur in der Fensterübersicht)
PFEIL_UUID = 'overview-pfeiltasten@lianehpixel.github.io'
PFEIL_SRC = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'pfeiltasten')
PFEIL_DIR = os.path.join(HOME, '.local', 'share', 'gnome-shell', 'extensions', PFEIL_UUID)


def _enabled_exts():
    return [x for x in re.findall(r"'([^']+)'", gget('org.gnome.shell', 'enabled-extensions') or '')]


def chk_pfeil():
    if not os.path.isdir(PFEIL_SRC) and not TEST:
        return 'passt-nicht'
    ok = os.path.exists(os.path.join(PFEIL_DIR, 'extension.js')) and PFEIL_UUID in _enabled_exts()
    if ok and read(os.path.join(PFEIL_DIR, 'extension.js')) != read(os.path.join(PFEIL_SRC, 'extension.js')):
        return 'update'
    return 'ok' if ok else 'offen'


def pfeil_jobs():
    def work():
        shutil.rmtree(PFEIL_DIR, ignore_errors=True)
        shutil.copytree(PFEIL_SRC, PFEIL_DIR)
        exts = _enabled_exts()
        if PFEIL_UUID not in exts:
            # neue Erweiterungen lädt GNOME erst nach dem Ab- und Anmelden; eingeschaltet wird sie hier schon
            gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts + [PFEIL_UUID]) + ']')
        run(['gnome-extensions', 'enable', PFEIL_UUID], 10)
        return True, ''
    return [Job('user', 'Pfeiltasten für die Übersicht werden eingerichtet', work)]


def pfeil_undo():
    def work():
        run(['gnome-extensions', 'disable', PFEIL_UUID], 10)
        exts = [x for x in _enabled_exts() if x != PFEIL_UUID]
        gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts) + ']')
        shutil.rmtree(PFEIL_DIR, ignore_errors=True)
        return True, ''
    return [Job('user', 'Pfeiltasten in der Übersicht wie vorher', work)]

# --- Ruhe im Vollbild (eigene kleine Erweiterung, Lia 1.1.2027): bei maximiertem Fenster oder Vollbild
# blendet die Maus unten kein Dock ein und keine heiße Ecke öffnet die Übersicht; Super-Taste bleibt.
VOLL_UUID = 'feder-vollbild-ruhe@lianehpixel.github.io'
VOLL_SRC = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'vollbild')
VOLL_DIR = os.path.join(HOME, '.local', 'share', 'gnome-shell', 'extensions', VOLL_UUID)


def chk_voll():
    if not os.path.isdir(VOLL_SRC) and not TEST:
        return 'passt-nicht'
    ok = os.path.exists(os.path.join(VOLL_DIR, 'extension.js')) and VOLL_UUID in _enabled_exts()
    if ok and read(os.path.join(VOLL_DIR, 'extension.js')) != read(os.path.join(VOLL_SRC, 'extension.js')):
        return 'update'
    return 'ok' if ok else 'offen'


def voll_jobs():
    def work():
        shutil.rmtree(VOLL_DIR, ignore_errors=True)
        shutil.copytree(VOLL_SRC, VOLL_DIR)
        exts = _enabled_exts()
        if VOLL_UUID not in exts:
            gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts + [VOLL_UUID]) + ']')
        run(['gnome-extensions', 'enable', VOLL_UUID], 10)
        return True, ''
    return [Job('user', 'Ruhe im Vollbild wird eingerichtet', work)]


def voll_undo():
    def work():
        run(['gnome-extensions', 'disable', VOLL_UUID], 10)
        exts = [x for x in _enabled_exts() if x != VOLL_UUID]
        gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts) + ']')
        shutil.rmtree(VOLL_DIR, ignore_errors=True)
        return True, ''
    return [Job('user', 'Dock und Übersicht im Vollbild wie vorher', work)]

# --- Dock immer ausblenden: kommt nur, wenn die Maus an den unteren Rand geht
DOCKHIDE_KEYS = {'intellihide': 'false', 'autohide': 'true', 'dock-fixed': 'false', 'require-pressure-to-show': 'false'}
DOCKHIDE_STAND = os.path.join(STATE_DIR, 'dock-ausblenden-vorher.json')
D2D_PATH = '/org/gnome/shell/extensions/dash-to-dock/'


def chk_dockhide():
    if not ext_installed(DOCK_UUID):
        return 'wartet'
    vals = {k: run(['dconf', 'read', D2D_PATH + k], 10)[1].strip() for k in DOCKHIDE_KEYS}
    # leer = Standardwert (autohide an, dock-fixed aus, intellihide an)
    ok = (vals['intellihide'] == 'false' and vals['autohide'] != 'false' and vals['dock-fixed'] != 'true'
          and vals['require-pressure-to-show'] == 'false')
    return 'ok' if ok else 'offen'


def dockhide_jobs():
    def work():
        if not os.path.exists(DOCKHIDE_STAND):
            os.makedirs(STATE_DIR, exist_ok=True)
            json.dump({k: run(['dconf', 'read', D2D_PATH + k], 10)[1].strip() for k in DOCKHIDE_KEYS},
                      open(DOCKHIDE_STAND, 'w'))
        for k, v in DOCKHIDE_KEYS.items():
            run(['dconf', 'write', D2D_PATH + k, v], 10)
        # Dash to Dock übernimmt die Werte sofort; nie aus- und einschalten (führt sonst leicht zu „ERROR“)
        if ext_error(DOCK_UUID):
            return True, 'Eingestellt. Dash to Dock hängt gerade, bitte einmal ab- und wieder anmelden.'
        return True, ''
    return [Job('user', 'Dock wird auf Ausblenden gestellt', work)]


def dockhide_undo():
    def work():
        try:
            old = json.load(open(DOCKHIDE_STAND))
        except (OSError, ValueError):
            old = {}
        for k in DOCKHIDE_KEYS:
            if old.get(k):
                run(['dconf', 'write', D2D_PATH + k, old[k]], 10)
            else:
                run(['dconf', 'reset', D2D_PATH + k], 10)
        if chk_dockhide() == 'ok':
            # „vorher“ war schon ausblenden (z. B. von Hand gesetzt): auf Standard zurück, sonst bliebe der Schalter an
            for k in DOCKHIDE_KEYS:
                run(['dconf', 'reset', D2D_PATH + k], 10)
        try:
            os.remove(DOCKHIDE_STAND)
        except OSError:
            pass
        return True, ''
    return [Job('user', 'Dock wie vorher', work)]


# --- Dock auf allen Bildschirmen (Dash to Dock multi-monitor)
def chk_dockmulti():
    if not ext_installed(DOCK_UUID):
        return 'wartet'
    return 'ok' if run(['dconf', 'read', D2D_PATH + 'multi-monitor'], 10)[1].strip() == 'true' else 'offen'


def dockmulti_jobs(on=True):
    def work():
        if on:
            run(['dconf', 'write', D2D_PATH + 'multi-monitor', 'true'], 10)
        else:
            run(['dconf', 'reset', D2D_PATH + 'multi-monitor'], 10)
        return True, ''
    return [Job('user', 'Dock auf allen Bildschirmen' if on else 'Dock nur auf dem Hauptbildschirm', work)]


# --- Obere Leiste ausblenden (Hide Top Bar): versteckt, kommt, wenn die Maus oben an den Rand geht
HTB_UUID = 'hidetopbar@mathieu.bidon.ca'
HTB_PATH = '/org/gnome/shell/extensions/hidetopbar/'
HTB_KEYS = {'mouse-sensitive': 'true', 'enable-intellihide': 'false'}
HTB_STAND = os.path.join(STATE_DIR, 'leiste-vorher.json')


def chk_leiste():
    if not ext_enabled(HTB_UUID):
        return 'passt-nicht' if ext_passt_nicht(HTB_UUID) else 'offen'
    vals = {k: run(['dconf', 'read', HTB_PATH + k], 10)[1].strip() for k in HTB_KEYS}
    return 'ok' if all(vals[k] == v for k, v in HTB_KEYS.items()) else 'offen'


def leiste_jobs():
    def install():
        if ext_enabled(HTB_UUID):
            return True, ''
        pre = ext_precheck(HTB_UUID, 'Hide Top Bar')
        if pre:
            return pre
        had = ext_installed(HTB_UUID)
        ok, msg = ext_install(HTB_UUID)
        if ok and not had:
            mark('htb-von-assistant')
        return ok, msg

    def configure():
        if not os.path.exists(HTB_STAND):
            os.makedirs(STATE_DIR, exist_ok=True)
            json.dump({k: run(['dconf', 'read', HTB_PATH + k], 10)[1].strip() for k in HTB_KEYS}, open(HTB_STAND, 'w'))
        for k, v in HTB_KEYS.items():
            run(['dconf', 'write', HTB_PATH + k, v], 10)
        return True, ''
    return [Job('user', 'Hide Top Bar wird eingeschaltet', install), Job('user', 'Obere Leiste wird auf Ausblenden gestellt', configure)]


def leiste_undo():
    def work():
        try:
            old = json.load(open(HTB_STAND))
        except (OSError, ValueError):
            old = {}
        for k in HTB_KEYS:
            if old.get(k):
                run(['dconf', 'write', HTB_PATH + k, old[k]], 10)
            else:
                run(['dconf', 'reset', HTB_PATH + k], 10)
        if chk_leiste() == 'ok':
            for k in HTB_KEYS:
                run(['dconf', 'reset', HTB_PATH + k], 10)
        if marked('htb-von-assistant'):
            run(['gnome-extensions', 'uninstall', HTB_UUID], 20)
            mark('htb-von-assistant', False)
        try:
            os.remove(HTB_STAND)
        except OSError:
            pass
        return True, ''
    return [Job('user', 'Obere Leiste wie vorher', work)]


# --- Eigene Apps: „Aktualisieren“, wenn auf GitHub eine neuere Fassung liegt
def installed_version(rpm=None, cmd=None):
    if rpm:
        code, out = run(['rpm', '-q', '--qf', '%{VERSION}', rpm], 10)
        if code == 0 and re.match(r'^[0-9.]+$', out.strip()):
            return out.strip()
    if cmd:
        exe = cmd if has(cmd) else os.path.join(HOME, '.local', 'bin', cmd)
        if has(cmd) or os.path.exists(exe):
            code, out = run([exe, '--version'], 15)
            m = re.findall(r'\d+(?:\.\d+)+', out)
            if code == 0 and m:
                return m[-1]
    return None


def with_update(base, pattern, rpm=None, cmd=None, where='dist', repo=None):
    def c():
        st = base()
        if st != 'ok':
            return st
        mine = installed_version(rpm, cmd)
        if not mine:
            return st  # Fassung unbekannt: nicht drängen
        try:
            n = newest(repo or APPS_REPO, where, pattern)
        except Exception:
            n = None
        return 'update' if n and ver_tuple(n[0]) > ver_tuple(mine) else st
    return c

# --- einzelne Prüfungen

def chk_updates():
    t = STATE.get('updates_um', 0)
    return 'ok' if time.time() - t < 3 * 86400 else 'offen'


def job_updates():
    def flat():
        # Offene Apps mit Update: nur nach „Weiter“ normal schließen, aktualisieren, wieder öffnen; sonst weglassen
        updates = flatpak_updates(refresh=False)
        running = {a: pids for a, pids in flatpak_running().items() if a in updates}
        closed, still = [], []
        for app, pids in sorted(running.items()):
            if app in CLOSE_OK and close_procs([(x, None) for x in pids]):
                closed.append(app)
            else:
                still.append(app)
        cmd = ['flatpak', 'update', '-y', '--noninteractive']
        if still:
            cmd += sorted(updates - set(still))
        code, out = run_live(cmd, 3600) if not still or len(cmd) > 4 else (0, '')
        reopen([['flatpak', 'run', x] for x in closed])
        STATE['updates_um'] = time.time()
        save_state(STATE)
        if code == 0 and still:
            names = [flatpak_name(a) for a in still]
            return False, ', '.join(names) + (' ist' if len(names) == 1 else ' sind') + ' noch offen'
        return code == 0, out[-300:]
    return [Job('root', 'System wird aktualisiert', ['dnf-upgrade']), Job('user', 'Flatpak-Apps werden aktualisiert', flat)]


def chk_flathub():
    code, out = run(['flatpak', 'remotes', '--columns=name,options'], 20)
    for line in out.splitlines():
        parts = line.split()
        if parts and parts[0] == 'flathub' and 'disabled' not in line:
            return 'ok'
    return 'offen'


def chk_keymap():
    # nur wichtig, wenn beim Start ein Festplatten-Passwort abgefragt wird
    if not TEST:
        code, out = run(['lsblk', '-rno', 'TYPE'], 10)  # /etc/crypttab darf nur root lesen
        if code == 0 and 'crypt' not in out.split():
            return 'hide'
    km = read('/etc/vconsole.conf')
    if re.search(r'^KEYMAP="?de', km, re.M):
        return 'ok'
    if STATE.get('wahl', {}).get('tastatur') == 'englisch':
        return 'ok'
    return 'offen'


def chk_inter():
    if not rpm_ok('rsms-inter-fonts', 'rsms-inter-vf-fonts'):
        return 'offen'
    return 'ok' if (gget('org.gnome.desktop.interface', 'font-name') or '').startswith('Inter') else 'offen'


def job_inter():
    def fonts():
        gset('org.gnome.desktop.interface', 'font-name', "'Inter 11'")
        gset('org.gnome.desktop.interface', 'document-font-name', "'Inter 11'")
        return True, ''
    return [Job('root', 'Schrift Inter wird installiert', ['dnf-install', 'rsms-inter-fonts']),
            Job('user', 'Schrift wird eingestellt', fonts)]


def inter_undo():
    def w():
        run(['gsettings', 'reset', 'org.gnome.desktop.interface', 'font-name'], 10)
        run(['gsettings', 'reset', 'org.gnome.desktop.interface', 'document-font-name'], 10)
        return True, ''
    return [Job('user', 'Schrift wird zurückgestellt', w)]


POWER = 'org.gnome.settings-daemon.plugins.power'


def chk_power():
    if STATE.get('wahl', {}).get('energie'):
        return 'ok'  # selbst gewählte Zeiten
    ok = (gget(POWER, 'sleep-inactive-battery-type') == 'suspend' and
          (gget(POWER, 'sleep-inactive-battery-timeout') or '').endswith('1200') and
          gget(POWER, 'power-button-action') == 'suspend')
    return 'ok' if ok else 'offen'


def job_power():
    def w():
        gset(POWER, 'sleep-inactive-battery-type', "'suspend'")
        gset(POWER, 'sleep-inactive-battery-timeout', '1200')
        gset(POWER, 'sleep-inactive-ac-type', "'nothing'")
        gset(POWER, 'power-button-action', "'suspend'")
        return True, ''
    return [Job('user', 'Energiesparen wird eingestellt', w)]


POWER_CHOICES = [('10 Min.', 600), ('20 Min.', 1200), ('30 Min.', 1800), ('1 Stunde', 3600), ('Nie', 0)]


def power_now():
    def one(kind):
        if gget(POWER, f'sleep-inactive-{kind}-type') == "'nothing'":
            return 0
        try:
            return int((gget(POWER, f'sleep-inactive-{kind}-timeout') or '0').split()[-1])
        except ValueError:
            return 0
    return one('battery'), one('ac')


def power_set(bat, ac):
    for kind, secs in (('battery', bat), ('ac', ac)):
        gset(POWER, f'sleep-inactive-{kind}-type', "'suspend'" if secs else "'nothing'")
        if secs:
            gset(POWER, f'sleep-inactive-{kind}-timeout', str(secs))
    gset(POWER, 'power-button-action', "'suspend'")
    STATE.setdefault('wahl', {})['energie'] = {'akku': bat, 'strom': ac}
    save_state(STATE)


def power_text(secs):
    return next((n for n, v in POWER_CHOICES if v == secs), f'{secs // 60} Min.')


def chk_lid():
    code, out = run(['busctl', 'get-property', 'org.freedesktop.login1', '/org/freedesktop/login1',
                     'org.freedesktop.login1.Manager', 'HandleLidSwitchDocked'], 10)
    return 'ok' if '"ignore"' in out else 'offen'


def chk_wake():
    hubs = [d for d in glob.glob('/sys/bus/pci/devices/*') if read(d + '/class') == '0x0c0330']
    enabled = hubs and all(read(d + '/power/wakeup') == 'enabled' for d in hubs if os.path.exists(d + '/power/wakeup'))
    if not enabled:
        return 'offen'
    return 'ok'  # Einrichten reicht, kein Test nötig (Lia, 28.12.2026)


def chk_finger():
    code, out = run(['fprintd-list', USER], 15)
    if code != 0 and ('No devices' in out or 'Keine Geräte' in out or code == 127):
        return 'hide'
    if 'No devices' in out:
        return 'hide'
    return 'ok' if re.search(r'-\s*#\d|finger', out.split('Fingerprints for user')[-1] if 'Fingerprints' in out else '') else 'offen'


def face_models():
    return any(os.path.exists(os.path.join(d, USER + '.dat')) for d in
               ('/etc/howdy/models', '/usr/lib64/security/howdy/models', '/usr/lib/security/howdy/models', '/var/lib/howdy/models'))


def howdy_dark_ok():
    """dark_threshold mindestens 90 (sonst meldet Howdy bei wenig Licht oft „image too dark“)."""
    m = re.search(r'^\s*dark_threshold\s*=\s*(\d+)', read('/etc/howdy/config.ini'), re.M)
    return not m or int(m.group(1)) >= 90


def chk_face():
    if not rpm_ok('howdy') or not face_models():
        return 'offen'
    return 'ok' if howdy_dark_ok() else 'offen'


def chk_pm():
    """Passwortmanager gewählt und installiert. Ohne Wahl zählt ein installiertes Bitwarden."""
    name = STATE.get('wahl', {}).get('passwortmanager')
    if name is None:
        return 'ok' if flatpak_ok('com.bitwarden.desktop') or rpm_ok('bitwarden') else 'offen'
    if name == 'Keiner':
        return 'ok'
    if name == 'Bitwarden':
        return 'ok' if flatpak_ok('com.bitwarden.desktop') or rpm_ok('bitwarden') else 'offen'
    fp = {'1Password': 'com.onepassword.OnePassword', 'Proton Pass': 'me.proton.Pass', 'KeePassXC': 'org.keepassxc.KeePassXC'}.get(name)
    return 'ok' if fp and flatpak_ok(fp) else 'offen'


def chk_bitwarden():
    if STATE.get('wahl', {}).get('passwortmanager', 'Bitwarden') != 'Bitwarden':
        return 'hide'
    if not (flatpak_ok('com.bitwarden.desktop') or rpm_ok('bitwarden')):
        return 'offen'
    if not os.path.exists('/usr/share/polkit-1/actions/com.bitwarden.Bitwarden.policy'):
        return 'offen'
    return 'ok' if marked('bitwarden-biometrie') or STATE.get('bitwarden_alt') else 'offen'


def dir_readable(path, timeout=6):
    """Eingebunden UND lesbar (ein Mount mit falscher Anmeldung gibt nur E/A-Fehler). Hängt nie länger als timeout."""
    if not os.path.ismount(path):
        return False
    res = {}

    def probe():
        try:
            os.listdir(path)
            res['ok'] = True
        except OSError:
            res['ok'] = False
    t = threading.Thread(target=probe, daemon=True)
    t.start()
    t.join(timeout)
    return res.get('ok', False)


CLEANUP_DROPIN = 'feder-aufraeumen.conf'


def mount_connected(path):
    """Eingehängt? Eine tote Einhängung („Socket ist nicht verbunden“) zählt als nicht verbunden. Hängt nie."""
    try:
        return os.path.ismount(path)
    except OSError:
        return False


def cleanup_dropins():
    """Jeder rclone-Mount-Dienst löst vor dem Start und nach dem Ende eine hängengebliebene Einhängung
    (sonst startet rclone nach dem Abmelden nicht mehr: „directory already mounted“). Bestehende Dienste
    bekommen dafür eine Ergänzungsdatei; vorhandene eigene Aufräum-Zeilen werden dadurch nicht verdoppelt."""
    changed = False
    for _r, _path, unit, _sub, raw in mount_units():
        ufile = os.path.join(HOME, '.config/systemd/user', unit)
        text = read(ufile)
        if 'ExecStartPre=-/usr/bin/fusermount3 -uz' in text and 'ExecStopPost=' in text:
            continue  # neue Dienste des Assistant haben es schon
        pre = [l.strip() for l in text.splitlines() if l.strip().startswith('ExecStartPre=') and 'fusermount' not in l]
        q = '"' + raw.replace('"', '') + '"'
        body = ('# Feder Assistant: hängengebliebene Einhängung vor dem Start und nach dem Ende lösen\n[Service]\n'
                'ExecStartPre=\n' f'ExecStartPre=-/usr/bin/fusermount3 -uz {q}\n' + ''.join(l + '\n' for l in pre) +
                f'ExecStopPost=-/usr/bin/fusermount3 -uz {q}\n')
        d = ufile + '.d'
        f = os.path.join(d, CLEANUP_DROPIN)
        if read(f) == body.strip():
            continue
        try:
            os.makedirs(d, exist_ok=True)
            with open(f, 'w') as fh:
                fh.write(body)
            changed = True
        except OSError as e:
            log(f'Aufräumen für {unit}: {e}')
    if changed:
        run(['systemctl', '--user', 'daemon-reload'], 30)
    return changed


def cloud_offline():
    """Clouds (ohne Tresor), deren Dienst da ist, die aber nicht verbunden sind."""
    return [(r, path, unit) for r, path, unit, _sub in cloud_dirs() if not mount_connected(path)]


def cloud_reconnect(units=None):
    """Neu verbinden: tote Einhängung lösen und den Dienst neu starten. Gibt (ok, Grund) zurück."""
    bad = []
    for r, path, unit, _sub, _raw in mount_units():
        if units is not None and unit not in units:
            continue
        if r == 'tresor' and units is None:
            continue
        run(['fusermount3', '-uz', path], 20)
        run(['systemctl', '--user', 'reset-failed', unit], 20)
        run(['systemctl', '--user', 'restart', unit], 90)
        for _i in range(15):
            if dir_readable(path, 4):
                break
            time.sleep(1)
        else:
            bad.append(os.path.basename(path))
    return (not bad), ('Keine Verbindung zu ' + ', '.join(bad) if bad else '')


_CLEANUP_DONE = False


def chk_cloud():
    global _CLEANUP_DONE
    if not _CLEANUP_DONE:
        _CLEANUP_DONE = True
        try:
            cleanup_dropins()
        except Exception as e:  # nie die Prüfung stören
            log(f'Aufräumen: {e}')
    for remote, path, unit, sub in cloud_dirs():
        if dir_readable(path):
            return 'ok'
    return 'offen'


def chk_encrypt():
    return 'ok' if any(v.get('type') == 'crypt' for v in rclone_remotes().values()) else 'offen'


def chk_tresor_app():
    if has('feder-tresor') or os.path.exists(os.path.join(HOME, '.local/bin/feder-tresor')):
        return 'ok'
    return 'offen' if 'tresor' in rclone_remotes() else 'wartet'


ZEIGER_FASSUNG = '3'  # 28.12.2026: dünner, Punkt mit offenen Ecken


def chk_cursor():
    now = gget('org.gnome.desktop.interface', 'cursor-theme')
    if now in (None, 'Adwaita', 'default'):
        return 'offen'
    if now in [c[1] for c in CURSORS] and STATE.get('zeiger-fassung') != ZEIGER_FASSUNG:
        return 'update'  # eigener Zeiger in älterer Fassung: „Aktualisieren“
    return 'ok'


def cursor_job():
    now = gget('org.gnome.desktop.interface', 'cursor-theme')
    theme = now if now in [c[1] for c in CURSORS] else DEFAULT_CURSOR
    return [Job('user', 'Mauszeiger wird eingestellt', lambda: (cursor_activate(theme), ''))]


def chk_accent():
    return 'ok' if marked('hintergrund') or gget('org.gnome.desktop.interface', 'accent-color') not in (None, 'blue') else 'offen'


def lia_theme_inherits():
    try:
        for line in open(LIA_THEME_INDEX, encoding='utf-8'):
            if line.startswith('Inherits='):
                return line[9:].strip()
    except OSError:
        pass
    return ''


def chk_papirus():
    if lia_theme_active():  # eigene Symbole obendrauf, Papirus darunter
        return 'ok' if lia_theme_inherits().startswith('Papirus') else 'offen'
    return 'ok' if (gget('org.gnome.desktop.interface', 'icon-theme') or '').startswith('Papirus') else 'offen'


def set_papirus():
    if lia_theme_active():
        # Eigene Symbole bleiben vorne, Papirus kommt darunter (auch für „Zurück“ merken)
        lines = open(LIA_THEME_INDEX, encoding='utf-8').read().splitlines()
        lines = ['Inherits=Papirus,hicolor' if l.startswith('Inherits=') else l for l in lines]
        open(LIA_THEME_INDEX, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        open(os.path.join(SYMBOLE_STAND, 'thema-vorher'), 'w', encoding='utf-8').write('Papirus')
        gset('org.gnome.desktop.interface', 'icon-theme', "'Adwaita'")
        time.sleep(1)
        gset('org.gnome.desktop.interface', 'icon-theme', f"'{LIA_THEME}'")
    else:
        gset('org.gnome.desktop.interface', 'icon-theme', "'Papirus'")
    return True, ''


def papirus_undo():
    def w():
        if lia_theme_active():
            lines = open(LIA_THEME_INDEX, encoding='utf-8').read().splitlines()
            lines = ['Inherits=Adwaita,hicolor' if l.startswith('Inherits=') else l for l in lines]
            open(LIA_THEME_INDEX, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
            gset('org.gnome.desktop.interface', 'icon-theme', "'Adwaita'")
            time.sleep(1)
            gset('org.gnome.desktop.interface', 'icon-theme', f"'{LIA_THEME}'")
        else:
            run(['gsettings', 'reset', 'org.gnome.desktop.interface', 'icon-theme'], 10)
        return True, ''
    return [Job('user', 'Standard-Symbole werden eingestellt', w)]


def job_papirus():
    return [Job('root', 'Symbole werden installiert', ['dnf-install', 'papirus-icon-theme']),
            Job('user', 'Symbole werden eingestellt', set_papirus)]


def chk_clock():
    return 'ok' if gget('org.gnome.desktop.interface', 'clock-show-weekday') == 'true' else 'offen'


def job_clock():
    def w():
        gset('org.gnome.desktop.interface', 'clock-show-weekday', 'true')
        gset('org.gnome.desktop.interface', 'clock-show-seconds', 'true')
        return True, ''
    return [Job('user', 'Uhr wird eingestellt', w)]


# Arbeitsflächen nur auf dem Hauptbildschirm (Lia 28.12.): der zweite Monitor bleibt beim Wechsel stehen.
def chk_arbeitsflaechen():
    return 'ok' if gget('org.gnome.mutter', 'workspaces-only-on-primary') == 'true' else 'offen'


def job_arbeitsflaechen():
    def w():
        old = gget('org.gnome.mutter', 'workspaces-only-on-primary')
        if old in ('true', 'false') and 'arbeitsflaechen_vorher' not in STATE:
            STATE['arbeitsflaechen_vorher'] = old
            save_state(STATE)
        gset('org.gnome.mutter', 'workspaces-only-on-primary', 'true')
        return True, ''
    return [Job('user', 'Arbeitsflächen werden eingestellt', w)]


def arbeitsflaechen_undo():
    def w():
        old = STATE.pop('arbeitsflaechen_vorher', 'false')
        gset('org.gnome.mutter', 'workspaces-only-on-primary', 'false' if old == 'true' else old)
        save_state(STATE)
        return True, ''
    return [Job('user', 'Arbeitsflächen werden zurückgestellt', w)]


# Ton ohne Knistern (Lia 29.12.): Ausgang nie schlafen lassen, feste 48 kHz und größeres Quantum.
# Bei Lia hat das Knistern und dumpfen Klang behoben; wirkt ohne Neustart.
_CFG = os.environ.get('XDG_CONFIG_HOME') or os.path.join(HOME, '.config')
TON_WP = os.path.join(_CFG, 'wireplumber', 'wireplumber.conf.d', '10-kein-schlaf.conf')
TON_PW = os.path.join(_CFG, 'pipewire', 'pipewire.conf.d', '10-ton.conf')
TON_WP_TXT = """# Assistant: Ton ohne Knistern
monitor.alsa.rules = [
  {
    matches = [ { node.name = "~alsa_output.*" } ]
    actions = {
      update-props = {
        session.suspend-timeout-seconds = 0
        api.alsa.period-size = 1024
        api.alsa.headroom = 8192
        audio.rate = 48000
      }
    }
  }
]
"""
TON_PW_TXT = """# Assistant: Ton ohne Knistern
context.properties = {
  default.clock.rate = 48000
  default.clock.allowed-rates = [ 44100 48000 ]
  default.clock.min-quantum = 1024
}
"""


def chk_ton():
    return 'ok' if os.path.exists(TON_WP) and os.path.exists(TON_PW) else 'offen'


def _ton_restart():
    run(['systemctl', '--user', 'restart', 'pipewire', 'pipewire-pulse', 'wireplumber'], 60)


def ton_jobs():
    def w():
        for f, txt in ((TON_WP, TON_WP_TXT), (TON_PW, TON_PW_TXT)):
            if not os.path.exists(f):  # vorhandene Datei nicht anfassen
                os.makedirs(os.path.dirname(f), exist_ok=True)
                open(f, 'w', encoding='utf-8').write(txt)
        _ton_restart()
        return True, ''
    return [Job('user', 'Ton wird eingestellt', w)]


def _ton_body(txt):
    return [l.strip() for l in txt.splitlines() if l.strip() and not l.strip().startswith('#')]


def ton_undo():
    def w():
        for f, txt in ((TON_WP, TON_WP_TXT), (TON_PW, TON_PW_TXT)):
            # nur entfernen, was Assistant (oder Control, gleicher Inhalt) angelegt hat; geänderte Dateien bleiben
            if _ton_body(read(f)) == _ton_body(txt):
                try:
                    os.remove(f)
                except OSError:
                    pass
        _ton_restart()
        return True, ''
    return [Job('user', 'Ton wird zurückgestellt', w)]


def clock_undo():
    def w():
        gset('org.gnome.desktop.interface', 'clock-show-weekday', 'false')
        gset('org.gnome.desktop.interface', 'clock-show-seconds', 'false')
        return True, ''
    return [Job('user', 'Uhr wird zurückgestellt', w)]


def chk_avatar():
    return 'ok' if os.path.exists(f'/var/lib/AccountsService/icons/{USER}') or marked('profilbild') else 'offen'


def chk_cmd(*cmds):
    return lambda: 'ok' if any(has(c) or os.path.exists(os.path.join(HOME, '.local/bin', c)) for c in cmds) else 'offen'


def uinput_ok():
    # das prüft auch die Steam-Flatpak beim Start
    return not os.path.exists('/dev/uinput') or os.access('/dev/uinput', os.R_OK | os.W_OK)


def chk_steam():
    base = chk_app('com.valvesoftware.Steam', ('steam',))()
    if base == 'ok' and not (rpm_ok('steam-devices') and uinput_ok()):
        return 'update'  # Steam da, aber Controller-Regeln fehlen (Steam meldet das beim Start)
    return base


def steam_jobs():
    jobs = [] if rpm_ok('steam-devices') else [Job('root', 'Regeln für Controller werden installiert', ['dnf-install', 'steam-devices'])]
    if not uinput_ok():
        jobs.append(Job('root', 'Controller werden freigegeben', ['uinput-freigabe']))
    if chk_app('com.valvesoftware.Steam', ('steam',))() != 'ok':
        jobs += flatpak_job('com.valvesoftware.Steam', 'Steam')
    return jobs


def chk_app(flatpak=None, rpms=(), cmds=()):
    def c():
        if flatpak and flatpak_ok(flatpak):
            return 'ok'
        if rpms and rpm_ok(*rpms):
            return 'ok'
        if any(has(x) or os.path.exists(os.path.join(HOME, '.local/bin', x)) for x in cmds):
            return 'ok'
        return 'offen'
    return c


# --- Akku schonen (UPower-Ladegrenze, nur wenn das Gerät sie anbietet)

def battery_path():
    code, out = run(['upower', '-e'], 10)
    for line in out.split():
        if 'battery_BAT' in line:
            return line
    return None


def bat_prop(name):
    b = battery_path()
    if not b:
        return None
    code, out = run(['busctl', 'get-property', 'org.freedesktop.UPower', b, 'org.freedesktop.UPower.Device', name], 10)
    return out.strip() if code == 0 else None


def chk_akku():
    if bat_prop('ChargeThresholdSupported') != 'b true':
        return 'hide'
    return 'ok' if bat_prop('ChargeThresholdEnabled') == 'b true' else 'offen'


def job_akku():
    def w():
        code, out = run(['busctl', 'call', 'org.freedesktop.UPower', battery_path(), 'org.freedesktop.UPower.Device',
                         'EnableChargeThreshold', 'b', 'true'], 120)
        return code == 0, out[-300:]
    return [Job('user', 'Ladegrenze wird eingeschaltet', w)]


def akku_undo():
    def w():
        code, out = run(['busctl', 'call', 'org.freedesktop.UPower', battery_path(), 'org.freedesktop.UPower.Device',
                         'EnableChargeThreshold', 'b', 'false'], 120)
        return code == 0, out[-300:]
    return [Job('user', 'Ladegrenze wird ausgeschaltet', w)]


def chk_drucker():
    code, out = run(['lpstat', '-v'], 10)
    return 'ok' if code == 0 and 'device for' in out else ('ok' if marked('drucker') else 'offen')


RECOVERY_STAMP = os.path.join(STATE_DIR, 'wiederherstellung-bestaetigt')


def chk_recovery():
    code, out = run(['lsblk', '-rno', 'FSTYPE'], 10)
    if 'crypto_LUKS' not in out:
        return 'hide'
    # Haken nur, wenn der Schlüssel wirklich in der Festplatte steht (vom Terminal bzw. Helfer nach luksDump bestätigt)
    return 'ok' if os.path.exists(RECOVERY_STAMP) else 'offen'


SB_VAR = '/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d0-aa0d-00e098032b8c'


def secureboot_state():
    """True = an, False = aus, None = kein UEFI (dann gibt es nichts einzuschalten)."""
    if not os.path.isdir('/sys/firmware/efi'):
        return None
    try:
        return open(SB_VAR, 'rb').read()[-1] == 1
    except (OSError, IndexError):
        code, out = run(['mokutil', '--sb-state'], 10)
        return 'enabled' in out.lower() if code == 0 else False


def chk_secureboot():
    st = secureboot_state()
    return 'hide' if st is None else ('ok' if st else 'offen')


def secureboot_blockers():
    """Geladene Kernelmodule, die mit Secure Boot nicht mehr laden würden (fremd und nicht von Fedora signiert)."""
    bad = []
    try:
        mods = [l.split()[0] for l in open('/proc/modules')]
    except OSError:
        return bad
    for m in mods:
        try:
            taint = open(f'/sys/module/{m}/taint').read().strip()
        except OSError:
            taint = ''
        if 'O' in taint or 'E' in taint:  # O = fremdes Modul, E = unsigniert
            code, signer = run(['modinfo', '-F', 'signer', m], 10)
            if 'fedora' not in signer.lower():
                bad.append(m)
    return bad


KEYS = 'org.gnome.shell.keybindings'


def chk_recording():
    v = gget(KEYS, 'show-screen-recording-ui')
    if v is None:
        return 'hide'
    return 'ok' if '<Ctrl>Print' in v else 'offen'


def job_recording():
    def w():
        return gset(KEYS, 'show-screen-recording-ui', "['<Ctrl>Print', '<Ctrl><Shift><Alt>R']"), ''
    return [Job('user', 'Tastenkürzel wird eingerichtet', w)]


def chk_batpct():
    return 'ok' if gget('org.gnome.desktop.interface', 'show-battery-percentage') == 'true' else 'offen'


def job_batpct():
    return [Job('user', 'Akku in Prozent wird eingeschaltet',
                lambda: (gset('org.gnome.desktop.interface', 'show-battery-percentage', 'true'), ''))]


def batpct_undo():
    return [Job('user', 'Akku in Prozent wird ausgeschaltet',
                lambda: (gset('org.gnome.desktop.interface', 'show-battery-percentage', 'false'), ''))]


# --- Apps beim Anmelden: gleiche Einträge in ~/.config/autostart wie Control (Bereich Autostart)
AUTOSTART_DIR = os.path.join(HOME, '.config', 'autostart')
AUTOSTART_APPS = [  # angezeigter Name, mögliche .desktop-Dateien
    ('Bitwarden', ('com.bitwarden.desktop.desktop', 'bitwarden.desktop')),
    ('Brave', ('com.brave.Browser.desktop', 'brave-browser.desktop')),
    ('Claude', ('claude-desktop.desktop', 'Claude.desktop')),
    ('Discord', ('com.discordapp.Discord.desktop', 'discord.desktop')),
    ('Notes', ('io.github.lianehpixel.FederNote.desktop',)),
    ('Office', ('feder-office.desktop', 'io.github.lianehpixel.FederOffice.desktop')),
    ('Proton Mail', ('me.proton.Mail.desktop', 'proton-mail.desktop')),
    ('Steam', ('com.valvesoftware.Steam.desktop', 'steam.desktop')),
]
APP_DIRS = [os.path.join(HOME, '.local/share/applications'), os.path.join(HOME, '.local/share/flatpak/exports/share/applications'),
            '/var/lib/flatpak/exports/share/applications', '/usr/local/share/applications', '/usr/share/applications']


def autostart_candidates():
    """Installierte Apps aus der Liste: (Name, Quell-.desktop, Ziel in autostart, an?)."""
    out = []
    for name, ids in AUTOSTART_APPS:
        src = next((os.path.join(d, i) for i in ids for d in APP_DIRS if os.path.exists(os.path.join(d, i))), None)
        if not src:
            continue
        dst = os.path.join(AUTOSTART_DIR, os.path.basename(src))
        on = False
        if os.path.exists(dst):
            txt = read(dst) or ''
            on = 'Hidden=true' not in txt and 'X-GNOME-Autostart-enabled=false' not in txt
        out.append((name, src, dst, on))
    return out


def autostart_set(src, dst, on):
    os.makedirs(AUTOSTART_DIR, exist_ok=True)
    if not os.path.exists(dst):
        if not on:
            return
        shutil.copy(src, dst)
    kf = GLib.KeyFile()
    kf.load_from_file(dst, GLib.KeyFileFlags.KEEP_COMMENTS | GLib.KeyFileFlags.KEEP_TRANSLATIONS)
    kf.set_string('Desktop Entry', 'X-Feder-Autostart', 'true')  # wie Control 1.5.0
    kf.set_string('Desktop Entry', 'X-GNOME-Autostart-enabled', 'true' if on else 'false')
    if on:
        try:
            kf.remove_key('Desktop Entry', 'Hidden')
        except GLib.Error:
            pass
    kf.save_to_file(dst)


def chk_autostart():
    return 'ok' if marked('autostart') else 'offen'


def claude_job():
    def w():
        f = download('https://github.com/ajithakdev/claude-desktop-rpm/releases/latest/download/claude-desktop-rpm.sh',
                     'claude-desktop-rpm.sh')
        os.chmod(f, 0o755)
        code, out = run_live([f, 'install'], 1800, env=askpass_env(), detach=True)
        return code == 0, out[-300:]
    return [Job('root', 'Werkzeuge für Claude werden installiert', ['dnf-install', 'curl', 'gnupg2', 'binutils', 'tar']),
            Job('user', 'Claude wird installiert', w)]


FILES_VERSION = os.path.join(HOME, 'Feder-Files', 'version')
FILES_PATTERN = r'^files-([0-9.]+)-installieren\.sh$'


def chk_files():
    if not (rpm_ok('feder-files') or has('feder-files')):
        return 'offen'
    try:
        mine = open(FILES_VERSION).read().strip()
    except OSError:
        mine = ''  # ältere Fassung ohne Versionsdatei
    n = newest(APPS_REPO, 'dist', FILES_PATTERN)
    if n and (not mine or ver_tuple(n[0]) > ver_tuple(mine)):
        return 'update'
    return 'ok'


def files_job():
    # neueste Fassung aus GitHub (baut Files aus dem Fedora-Dateimanager, dauert einige Minuten);
    # nur wenn dort nichts zu finden ist, das alte Skript in ~/Feder-Files
    n = None
    try:
        n = newest(APPS_REPO, 'dist', FILES_PATTERN)
    except Exception as e:
        log(f'Files auf GitHub: {e}')
    local = os.path.join(HOME, 'Feder-Files', 'feder-files-installieren.sh')
    if not n and os.path.exists(local):
        return [Job('term', 'Files wird gebaut', lambda: f'bash "{local}"')]
    return feder_term_job('Files', FILES_PATTERN)


def open_flatpak(app_id):
    return ['flatpak', 'run', app_id]


# --- Feder-Hintergründe (liegen dem Assistant bei, hell und dunkel)
FEDER_BG_DIR = os.path.join(HOME, '.local', 'share', 'backgrounds', 'feder')
BACKGROUNDS = [('Schimmer', 'A-schimmer'), ('Seidenband', 'B-seidenband'), ('Feder', 'C-feder'), ('Wellen', 'D-wellen')]
DEFAULT_CURSOR = 'Tropfen'


def bg_paths(stem):
    return os.path.join(FEDER_BG_DIR, stem + '-hell.jpg'), os.path.join(FEDER_BG_DIR, stem + '-dunkel.jpg')


def chk_background():
    """Erledigt, sobald ein Hintergrund gewählt ist: Feder-Motiv, Diashow oder ein eigenes Bild."""
    uri = gget(BG, 'picture-uri') or ''
    if marked('hintergrund') or chk_diashow() == 'ok' or FEDER_BG_DIR in uri:
        return 'ok'
    if uri and '/usr/share/backgrounds' not in uri:
        return 'ok'  # eigenes Bild
    return 'offen'


def set_background(stem):
    light, dark = bg_paths(stem)
    if not os.path.exists(light):
        return False, 'Hintergrundbild fehlt, bitte Assistant neu installieren'
    gset(BG, 'picture-uri', f"'file://{light}'")
    gset(BG, 'picture-uri-dark', f"'file://{dark}'")
    gset(BG, 'picture-options', "'zoom'")
    gset('org.gnome.desktop.screensaver', 'picture-uri', f"'file://{light}'")
    STATE.setdefault('wahl', {})['hintergrund'] = stem
    save_state(STATE)
    mark('hintergrund')
    return True, ''


OWN_BG_DIR = os.path.join(HOME, '.local', 'share', 'backgrounds', 'feder-eigenes')


def set_own_background(src):
    """Selbst gewähltes Bild: lokal kopieren (klappt auch ohne Cloud), hell und dunkel gleich."""
    os.makedirs(OWN_BG_DIR, exist_ok=True)
    dst = os.path.join(OWN_BG_DIR, 'bild-' + str(int(time.time())) + os.path.splitext(src)[1].lower())
    shutil.copyfile(src, dst)
    for f in os.listdir(OWN_BG_DIR):
        if os.path.join(OWN_BG_DIR, f) != dst:
            os.remove(os.path.join(OWN_BG_DIR, f))
    for k in ('picture-uri', 'picture-uri-dark'):
        gset(BG, k, f"'file://{dst}'")
    gset(BG, 'picture-options', "'zoom'")
    gset('org.gnome.desktop.screensaver', 'picture-uri', f"'file://{dst}'")
    STATE.setdefault('wahl', {})['hintergrund'] = 'eigenes'
    save_state(STATE)
    mark('hintergrund')


def style_dark():
    return gget('org.gnome.desktop.interface', 'color-scheme') == "'prefer-dark'"


def set_style(dark):
    gset('org.gnome.desktop.interface', 'color-scheme', "'prefer-dark'" if dark else "'default'")


# Dock-Größe (Dash to Dock)
DOCK_SIZES = [('Klein', 32), ('Mittel', 40), ('Groß', 48), ('Sehr groß', 64)]


def dock_size():
    try:
        return int(run(['dconf', 'read', '/org/gnome/shell/extensions/dash-to-dock/dash-max-icon-size'], 10)[1].strip() or 48)
    except ValueError:
        return 48


def set_dock_size(px):
    run(['dconf', 'write', '/org/gnome/shell/extensions/dash-to-dock/dash-max-icon-size', str(int(px))], 10)


def feder_pictures(dark=False):
    return [bg_paths(stem)[1 if dark else 0] for _n, stem in BACKGROUNDS]


def background_jobs():
    # Lia 28.12.: Standard ist eine Diashow aus den vier Feder-Motiven (hell und dunkel), alle 15 Min.
    def mark_job():
        mark('hintergrund')
        return True, ''
    return diashow_jobs(feder_pictures(), 900, dark=feder_pictures(True)) + [Job('user', 'Hintergrund gemerkt', mark_job)]


# --- Gewählte Cloud für „System“ (Lia 28.12.): nur Assistant schreibt, Control/Notes/Tresor lesen
CLOUD_JSON = os.path.join(HOME, '.config', 'feder', 'cloud.json')
CLOUD_TYPES = {'hidrive': 'HiDrive', 'drive': 'Google Drive', 'onedrive': 'OneDrive', 'dropbox': 'Dropbox', 'webdav': 'WebDAV'}


def cloud_choice():
    """None = Datei fehlt; {'dir': None} = keine Cloud; sonst name/dir/unit."""
    try:
        d = json.load(open(CLOUD_JSON, encoding='utf-8'))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def cloud_choice_write(entry):
    d = {'version': 1, 'dir': None}
    if entry:
        d.update(entry)
    os.makedirs(os.path.dirname(CLOUD_JSON), exist_ok=True)
    tmp = CLOUD_JSON + '.neu'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, CLOUD_JSON)


def cloud_entries():
    """Eingebundene Clouds als Einträge für cloud.json (Name aus dem rclone-Typ)."""
    remotes = rclone_remotes()
    out = []
    for r, path, unit, _sub in cloud_dirs():
        v = remotes.get(r, {})
        name = CLOUD_TYPES.get(v.get('type', ''), os.path.basename(path))
        if v.get('type') == 'webdav' and v.get('vendor') == 'nextcloud':
            name = 'Nextcloud'
        out.append({'name': name, 'dir': path, 'unit': unit})
    return out


def cloud_choice_auto():
    """Beim ersten Start: genau eine eingebundene Cloud → eintragen. Sonst nichts (Apps wie bisher)."""
    if cloud_choice() is not None:
        return
    ents = [e for e in cloud_entries() if os.path.ismount(e['dir'])]
    if len(ents) == 1:
        cloud_choice_write(ents[0])


def system_dir():
    c = cloud_choice()
    if c and c.get('dir') and os.path.ismount(c['dir']):
        return os.path.join(c['dir'], 'System')
    return None


def system_copy_jobs(old_dir, new_entry):
    """„System“ in die neue Cloud kopieren: nichts überschreiben, danach vergleichen, alte Cloud bleibt.
    Erst nach geprüfter Kopie wird cloud.json umgestellt."""
    def work():
        src = os.path.join(old_dir, 'System')
        dst = os.path.join(new_entry['dir'], 'System')
        if not os.path.ismount(new_entry['dir']):
            return False, f"{new_entry['name']} ist nicht eingebunden"
        files, copied = [], []
        for root, _dirs, names in os.walk(src):
            for n in names:
                files.append(os.path.join(root, n))
        for i, s in enumerate(files, 1):
            if CANCEL[0]:
                return False, 'Abgebrochen, die alte Cloud bleibt eingestellt'
            d = os.path.join(dst, os.path.relpath(s, src))
            try:
                os.makedirs(os.path.dirname(d), exist_ok=True)
                if not os.path.exists(d):  # Vorhandenes nie überschreiben
                    shutil.copy2(s, d)
                    copied.append(s)
            except OSError as e:
                return False, f'Kopieren hat nicht geklappt: {e.strerror}, die alte Cloud bleibt eingestellt'
            if LINE_SINK[0]:
                LINE_SINK[0](f'[{i}/{len(files)}] {os.path.relpath(s, src)}')
        for root, dirs, _n in os.walk(src):  # leere Ordner mitnehmen
            for dn in dirs:
                os.makedirs(os.path.join(dst, os.path.relpath(os.path.join(root, dn), src)), exist_ok=True)
        bad = [s for s in copied if not os.path.exists(os.path.join(dst, os.path.relpath(s, src)))
               or os.path.getsize(os.path.join(dst, os.path.relpath(s, src))) != os.path.getsize(s)]
        if bad:
            return False, f'{len(bad)} Dateien weichen ab, die alte Cloud bleibt eingestellt'
        cloud_choice_write(new_entry)
        return True, f'{len(copied)} Dateien kopiert'
    return [Job('user', 'System wird kopiert', work)]


def chk_cloudsystem():
    """Erledigt: „Keine“ gewählt oder „System“ liegt schon in der gewählten Cloud."""
    c = cloud_choice()
    if c is None:
        return 'offen'
    if not c.get('dir') or os.path.isdir(os.path.join(c['dir'], 'System')):
        return 'ok'
    return 'offen'


def screens_to_cloud():
    """Feder-Bilder in die Cloud unter System/Screens legen (Lia 28.12.), nur bei eingebundener Cloud,
    einmal je Cloud, nie überschreiben oder löschen."""
    done = set(STATE.get('screens_kopiert', []))
    changed = False
    c = cloud_choice()
    for path in ([c['dir']] if c and c.get('dir') else []):
        if path in done or not os.path.ismount(path):
            continue
        target = os.path.join(path, 'System', 'Screens')
        try:
            os.makedirs(target, exist_ok=True)
            for name, stem in BACKGROUNDS:
                for src, art in zip(bg_paths(stem), ('hell', 'dunkel')):
                    dst = os.path.join(target, f'Feder {name} {art}.jpg')
                    if os.path.isfile(src) and not os.path.exists(dst):
                        shutil.copyfile(src, dst)
        except OSError:
            continue
        done.add(path)
        changed = True
    if changed:
        STATE['screens_kopiert'] = sorted(done)
        save_state(STATE)


def autostart_jobs():
    def w():
        for name, src, dst, on in autostart_candidates():
            if name == 'Proton Mail' or name == STATE.get('wahl', {}).get('passwortmanager', 'Bitwarden'):
                autostart_set(src, dst, True)
        mark('autostart')
        return True, ''
    return [Job('user', 'Apps beim Anmelden werden eingestellt', w)]


# --- Anzeige (Lia 28.12.): Skalierung 133 % am Laptop-Bildschirm, Barrierefreiheit aus
SCALE_TARGET = 1.32  # Lia: „Default 132 %“, GNOME bietet je Auflösung nur feste Stufen → nächste (meist 133 %)
_DC = ('org.gnome.Mutter.DisplayConfig', '/org/gnome/Mutter/DisplayConfig', 'org.gnome.Mutter.DisplayConfig')


def disp_state():
    """Monitore und ihre Anordnung von Mutter. None, wenn nicht erreichbar."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        r = bus.call_sync(_DC[0], _DC[1], _DC[2], 'GetCurrentState', None, None, Gio.DBusCallFlags.NONE, 5000, None).unpack()
    except GLib.Error:
        return None
    serial, monitors, logical, props = r
    mons = {}
    for (conn, vendor, product, mserial), modes, mprops in monitors:
        cur = next((m for m in modes if m[6].get('is-current')), None)
        if not cur:
            continue
        mons[conn] = {'conn': conn, 'name': mprops.get('display-name') or conn, 'builtin': bool(mprops.get('is-builtin')),
                      'mode': cur[0], 'w': cur[1], 'h': cur[2], 'preferred': cur[4], 'scales': list(cur[5]),
                      'props': {k: GLib.Variant('u', v) for k, v in mprops.items() if k == 'color-mode' and isinstance(v, int)}}
    lms = []
    for x, y, scale, transform, primary, lmons, lprops in logical:
        conns = [m[0] for m in lmons if m[0] in mons]
        if conns:
            lms.append({'x': x, 'y': y, 'scale': scale, 'transform': transform, 'primary': primary, 'conns': conns})
    return {'serial': serial, 'mons': mons, 'lms': lms, 'layout': props.get('layout-mode', 1),
            'global': bool(props.get('global-scale-required'))}


def nearest_scale(scales, want):
    return min(scales, key=lambda s: abs(s - want)) if scales else None


def _lm_size(st, lm, scale):
    m = st['mons'][lm['conns'][0]]
    w, h = (m['h'], m['w']) if lm['transform'] in (1, 3, 5, 7) else (m['w'], m['h'])
    if st['layout'] == 2:
        return w, h
    return round(w / scale), round(h / scale)


def disp_apply(new_scales, method=2):
    """new_scales: {connector: scale}. Ordnet die Bildschirme neu, damit sie lückenlos nebeneinander bleiben.
    method 2 = dauerhaft: GNOME fragt dann selbst „Änderungen beibehalten?“ und stellt nach Ablauf zurück."""
    st = disp_state()
    if not st:
        return False, 'Anzeige-Einstellungen nicht erreichbar'
    lms = st['lms']
    for lm in lms:
        lm['new'] = new_scales.get(lm['conns'][0], lm['scale'])
    changed = [lm for lm in lms if abs(lm['new'] - lm['scale']) > 0.001]
    if not changed:
        return True, ''
    if st['global']:  # alle Bildschirme müssen gleich skaliert sein: die geänderte Stufe gilt für alle
        g = changed[0]['new']
        for lm in lms:
            lm['new'] = g
    old = [_lm_size(st, lm, lm['scale']) for lm in lms]
    new = [_lm_size(st, lm, lm['new']) for lm in lms]
    if len(lms) > 1 and st['layout'] != 2:
        # Lage neu berechnen: wer am Nachbarn anlag, liegt wieder an ihm an; sonst bleibt der Versatz
        for ax, k in (('x', 0), ('y', 1)):
            oldpos = [lm[ax] for lm in lms]
            newpos = list(oldpos)
            for i in sorted(range(len(lms)), key=lambda i: oldpos[i]):
                nb = [j for j in range(len(lms)) if j != i and oldpos[j] + old[j][k] == oldpos[i]]
                if nb:
                    newpos[i] = max(newpos[j] + new[j][k] for j in nb)
            low = min(newpos)
            for lm, v in zip(lms, newpos):
                lm[ax] = v - low
    cfg = [(lm['x'], lm['y'], float(lm['new']), lm['transform'], lm['primary'],
            [(c, st['mons'][c]['mode'], st['mons'][c]['props']) for c in lm['conns']]) for lm in lms]
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync(_DC[0], _DC[1], _DC[2], 'ApplyMonitorsConfig',
                      GLib.Variant('(uua(iiduba(ssa{sv}))a{sv})', (st['serial'], method, cfg, {})),
                      None, Gio.DBusCallFlags.NONE, 10000, None)
    except GLib.Error as e:
        log(f'Skalierung abgelehnt: {e.message} · Anordnung {cfg}')
        return False, 'GNOME hat die Skalierung abgelehnt: ' + (e.message or '').split(':')[-1].strip()
    except Exception as e:  # nie hängen bleiben
        log(f'Skalierung: {e!r} · Anordnung {cfg}')
        return False, 'Skalierung ließ sich nicht setzen'
    return True, ''


def chk_skalierung():
    if TEST:
        return 'ok'
    st = disp_state()
    if not st:
        return 'passt-nicht'
    b = next((m for m in st['mons'].values() if m['builtin']), None)
    if not b:
        return 'ok' if marked('skalierung') else 'passt-nicht'
    lm = next((l for l in st['lms'] if b['conn'] in l['conns']), None)
    if not lm:  # Laptop zugeklappt am Monitor
        return 'ok' if marked('skalierung') else 'offen'
    want = nearest_scale(b['scales'], SCALE_TARGET)
    return 'ok' if marked('skalierung') or (want and abs(lm['scale'] - want) < 0.01) else 'offen'


def skalierung_jobs():
    def work():
        st = disp_state()
        if not st:
            return False, 'Anzeige-Einstellungen nicht erreichbar'
        b = next((m for m in st['mons'].values() if m['builtin']), None)
        lm = next((l for l in st['lms'] if b and b['conn'] in l['conns']), None)
        if not b or not lm:
            return True, 'Laptop-Bildschirm ist gerade aus'
        want = nearest_scale(b['scales'], SCALE_TARGET)
        # eine selbst gewählte Skalierung bleibt (nur GNOMEs Vorgabe oder 100 % wird ersetzt)
        if abs(lm['scale'] - b['preferred']) > 0.01 and abs(lm['scale'] - 1.0) > 0.01:
            mark('skalierung')
            return True, ''
        if not want or abs(lm['scale'] - want) < 0.01:
            mark('skalierung')
            return True, ''
        ok, msg = disp_apply({b['conn']: want})
        if ok:
            mark('skalierung')
        return ok, msg
    return [Job('user', 'Skalierung wird gesetzt', work)]


A11Y_KEYS = [
    ('org.gnome.desktop.a11y', 'always-show-universal-access-status', 'false'),
    ('org.gnome.desktop.a11y.applications', 'screen-reader-enabled', 'false'),
    ('org.gnome.desktop.a11y.applications', 'screen-keyboard-enabled', 'false'),
    ('org.gnome.desktop.a11y.applications', 'screen-magnifier-enabled', 'false'),
    ('org.gnome.desktop.a11y.interface', 'high-contrast', 'false'),
    ('org.gnome.desktop.a11y.interface', 'show-status-shapes', 'false'),
    ('org.gnome.desktop.interface', 'text-scaling-factor', '1.0'),
    ('org.gnome.desktop.interface', 'enable-animations', 'true'),
    ('org.gnome.desktop.interface', 'overlay-scrolling', 'true'),
    ('org.gnome.desktop.interface', 'locate-pointer', 'false'),
    ('org.gnome.desktop.a11y.keyboard', 'enable', 'false'),
    ('org.gnome.desktop.a11y.keyboard', 'stickykeys-enable', 'false'),
    ('org.gnome.desktop.a11y.keyboard', 'slowkeys-enable', 'false'),
    ('org.gnome.desktop.a11y.keyboard', 'bouncekeys-enable', 'false'),
    ('org.gnome.desktop.a11y.keyboard', 'mousekeys-enable', 'false'),
    ('org.gnome.desktop.a11y.keyboard', 'togglekeys-enable', 'false'),
    ('org.gnome.desktop.a11y.mouse', 'secondary-click-enabled', 'false'),
    ('org.gnome.desktop.a11y.mouse', 'dwell-click-enabled', 'false'),
    ('org.gnome.desktop.wm.preferences', 'visual-bell', 'false'),
]  # Zeigergröße bleibt (Lia: 48)
A11Y_STAND = os.path.join(STATE_DIR, 'barrierefreiheit-vorher.json')


def _graw(schema, key):
    code, out = run(['gsettings', 'get', schema, key], 10)
    return out.strip() if code == 0 else None


def _same(a, b):
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return a == b


def chk_a11y():
    if TEST:
        return 'offen'
    return 'ok' if all(_same(_graw(s, k), v) for s, k, v in A11Y_KEYS if _graw(s, k) is not None) else 'offen'


def a11y_jobs():
    def work():
        if not os.path.exists(A11Y_STAND):
            os.makedirs(STATE_DIR, exist_ok=True)
            json.dump({f'{s} {k}': _graw(s, k) for s, k, _ in A11Y_KEYS}, open(A11Y_STAND, 'w'))
        for s, k, v in A11Y_KEYS:
            if _graw(s, k) is not None:
                gset(s, k, v)
        return True, ''
    return [Job('user', 'Barrierefreiheit wird ausgeschaltet', work)]


def a11y_undo():
    def work():
        try:
            stand = json.load(open(A11Y_STAND))
        except (OSError, ValueError):
            return False, 'Kein gemerkter Zustand'
        for sk, v in stand.items():
            if v is not None:
                s, k = sk.split(' ', 1)
                gset(s, k, v)
        os.remove(A11Y_STAND)
        return True, ''
    return [Job('user', 'Barrierefreiheit wie vorher', work)]


# --- Schnellmenü (Lia 28.12.): eigene Erweiterung, Kacheln in Petrol, ein-/ausblenden, sortieren
QS_UUID = 'feder-schnellmenue@lianehpixel.github.io'
QS_SRC = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'schnellmenue')
QS_DIR = os.path.join(HOME, '.local', 'share', 'gnome-shell', 'extensions', QS_UUID)
QS_CONF = os.path.join(HOME, '.config', 'feder', 'schnellmenue.json')   # {"order": [...], "hidden": [...]}
QS_FOUND = os.path.join(STATE_DIR, 'schnellmenue-kacheln.json')        # schreibt die Erweiterung: [{"id","title","icon"}]
QST_UUID = 'quick-settings-tweaks@qwreey'
# Kachelfarbe (Lia 28.12.): Feder-Farben, dazu GNOME-Standard (None = Akzentfarbe aus den GNOME-Einstellungen)
QS_COLORS = [('Petrol', '#1B8C91'), ('Grün', '#23916A'), ('Himbeere', '#BE425F'), ('Ocker', '#B58118'), ('Standard', None)]
QS_GLYPH = {'NMWirelessToggle': 'wifi', 'NMWiredToggle': 'wifi', 'BluetoothToggle': 'bt', 'NMBluetoothToggle': 'bt',
            'PowerProfilesToggle': 'gauge', 'NightLightToggle': 'moon', 'DarkModeToggle': 'contrast',
            'DoNotDisturbToggle': 'belloff', 'KeyboardBrightnessToggle': 'keyboard', 'RfkillToggle': 'plane',
            'RotationToggle': 'rotate', 'BackgroundAppsToggle': 'apps', 'NMVpnToggle': 'shield', 'NMModemToggle': 'wifi'}
QS_LOCKED = {'NMWirelessToggle', 'NMWiredToggle'}                       # WLAN/LAN lassen sich nicht ausblenden
QS_TEST = [('NMWirelessToggle', 'WLAN', 'network-wireless-symbolic'), ('BluetoothToggle', 'Bluetooth', 'bluetooth-active-symbolic'),
           ('PowerProfilesToggle', 'Energie-Modus', 'power-profile-balanced-symbolic'),
           ('NightLightToggle', 'Nachtmodus', 'night-light-symbolic'), ('DarkModeToggle', 'Dunkler Stil', 'dark-mode-symbolic'),
           ('DoNotDisturbToggle', 'Nicht stören', 'notifications-disabled-symbolic'),
           ('KeyboardBrightnessToggle', 'Tastatur', 'keyboard-brightness-symbolic'),
           ('RfkillToggle', 'Flugzeugmodus', 'airplane-mode-symbolic'),
           ('BackgroundAppsToggle', 'Hintergrundanwendungen', 'application-x-executable-symbolic')]


def qs_found():
    if TEST:
        return [{'id': i, 'title': t, 'icon': ic} for i, t, ic in QS_TEST]
    try:
        return [x for x in json.load(open(QS_FOUND)) if isinstance(x, dict) and x.get('id')]
    except (OSError, ValueError):
        return []


def qs_conf():
    try:
        c = json.load(open(QS_CONF))
        return {'order': list(c.get('order') or []), 'hidden': list(c.get('hidden') or []),
                'color': c.get('color', QS_COLORS[0][1])}
    except (OSError, ValueError):
        return {'order': [], 'hidden': [], 'color': QS_COLORS[0][1]}


def qs_conf_write(order, hidden, color):
    os.makedirs(os.path.dirname(QS_CONF), exist_ok=True)
    tmp = QS_CONF + '.tmp'
    json.dump({'version': 1, 'order': order, 'hidden': [h for h in hidden if h not in QS_LOCKED], 'color': color},
              open(tmp, 'w'))
    os.replace(tmp, QS_CONF)


def ext_state(uuid):
    """Zustand der Erweiterung in der laufenden Shell (ACTIVE, INACTIVE, ERROR …), None wenn unbekannt."""
    code, out = run(['gnome-extensions', 'info', uuid], 10, dict(os.environ, LC_ALL='C'))
    m = re.search(r'State:\s*([A-Z_ ]+)', out)
    return m.group(1).strip() if code == 0 and m else None


def shell_started():
    """Startzeit der eigenen GNOME Shell (Sekunden seit 1970), None wenn keine läuft."""
    try:
        btime = int(next(x for x in open('/proc/stat') if x.startswith('btime')).split()[1])
        tick = os.sysconf('SC_CLK_TCK')
        for pid, _a in find_procs(('gnome-shell',)):
            return btime + int(open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()[19]) / tick
    except (OSError, StopIteration, ValueError, IndexError):
        pass
    return None


def qs_needs_relogin():
    """Die Shell läuft schon länger als die Datei da ist: sie kennt nur die alte Fassung (lädt neue erst nach dem Abmelden)."""
    t, f = shell_started(), os.path.join(QS_DIR, 'extension.js')
    return bool(t and os.path.exists(f) and os.stat(f).st_mtime > t)


def qs_enable_after_login():
    """Einmaliger Autostart: schaltet das Schnellmenü nach der nächsten Anmeldung ein (wie der Installer)."""
    sh = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'schnellmenue-einschalten.sh')
    auto = os.path.join(HOME, '.config', 'autostart', 'feder-schnellmenue-einschalten.desktop')
    os.makedirs(os.path.dirname(sh), exist_ok=True)
    os.makedirs(os.path.dirname(auto), exist_ok=True)
    open(sh, 'w').write(f'#!/bin/sh\nsleep 5\ngnome-extensions enable {QS_UUID}\nrm -f "$HOME/.config/autostart/feder-schnellmenue-einschalten.desktop"\n')
    os.chmod(sh, 0o755)
    open(auto, 'w').write(f'[Desktop Entry]\nType=Application\nName=Schnellmenü einschalten\nNoDisplay=true\nExec={sh}\n')


def qs_apply():
    """Nach „Übernehmen“: läuft die Erweiterung nicht, wieder einschalten. True = wirkt erst nach dem Ab- und Anmelden."""
    if TEST:
        return False
    st = ext_state(QS_UUID)
    if st == 'ACTIVE' or st == 'ENABLED':
        return qs_needs_relogin()
    if not os.path.exists(os.path.join(QS_DIR, 'extension.js')) or qs_needs_relogin():
        # alte Fassung evtl. noch geladen: jetzt einschalten könnte sie wieder starten → erst nach der Anmeldung
        if os.path.isdir(QS_SRC):
            shutil.rmtree(QS_DIR, ignore_errors=True)
            shutil.copytree(QS_SRC, QS_DIR)
        qs_enable_after_login()
        return True
    schnellmenue_jobs()[0].payload()
    return ext_state(QS_UUID) not in ('ACTIVE', 'ENABLED')


def chk_schnellmenue():
    if not os.path.isdir(QS_SRC) and not TEST:
        return 'passt-nicht'
    ok = os.path.exists(os.path.join(QS_DIR, 'extension.js')) and QS_UUID in _enabled_exts()
    if ok and QS_UUID in re.findall(r"'([^']+)'", gget('org.gnome.shell', 'disabled-extensions') or ''):
        ok = False  # per gnome-extensions disable ausgeschaltet
    if ok and not TEST and ext_state(QS_UUID) not in (None, 'ACTIVE', 'ENABLED'):
        ok = False  # eingetragen, läuft aber nicht (z. B. per gnome-extensions disable aus)
    if ok and (read(os.path.join(QS_DIR, 'extension.js')) != read(os.path.join(QS_SRC, 'extension.js'))
               or _graw('org.gnome.shell', 'always-show-log-out') == 'false'):
        return 'update'
    return 'ok' if ok else 'offen'


def schnellmenue_jobs():
    def work():
        shutil.rmtree(QS_DIR, ignore_errors=True)
        shutil.copytree(QS_SRC, QS_DIR)
        exts = _enabled_exts()
        if QST_UUID in exts:  # zwei Erweiterungen im selben Menü vertragen sich nicht; „Zurück“ schaltet sie wieder ein
            mark('qst-war-an')
            run(['gnome-extensions', 'disable', QST_UUID], 10)
            exts = [x for x in exts if x != QST_UUID]
            gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts) + ']')
        if QS_UUID not in exts:
            gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts + [QS_UUID]) + ']')
        run(['gnome-extensions', 'enable', QS_UUID], 10)
        # „Abmelden“ zeigt GNOME bei nur einem Konto sonst nicht an
        if marked('abmelden-vorher') is None:
            mark('abmelden-vorher', _graw('org.gnome.shell', 'always-show-log-out') or 'false')
        gset('org.gnome.shell', 'always-show-log-out', 'true')
        return True, ''
    return [Job('user', 'Schnellmenü wird eingerichtet', work)]


def schnellmenue_undo():
    def work():
        run(['gnome-extensions', 'disable', QS_UUID], 10)
        exts = [x for x in _enabled_exts() if x != QS_UUID]
        gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts) + ']')
        shutil.rmtree(QS_DIR, ignore_errors=True)
        for f in (QS_CONF, QS_FOUND):
            if os.path.exists(f):
                os.remove(f)
        if marked('abmelden-vorher') is not None:
            gset('org.gnome.shell', 'always-show-log-out', marked('abmelden-vorher'))
            STATE.get('erledigt', {}).pop('abmelden-vorher', None)
            save_state(STATE)
        if marked('qst-war-an') and ext_installed(QST_UUID):
            exts = _enabled_exts()
            if QST_UUID not in exts:
                gset('org.gnome.shell', 'enabled-extensions', '[' + ', '.join(f"'{x}'" for x in exts + [QST_UUID]) + ']')
            run(['gnome-extensions', 'enable', QST_UUID], 10)
            mark('qst-war-an', False)
        return True, ''
    return [Job('user', 'Schnellmenü wie vorher', work)]


# ---------------------------------------------------------------- Firefox im Feder-Design (Lia 28.12., Skript „Linie“ aus Projekt „Apps“)
# Theme „Linie“ (unsigniert, nur Fedora-Paket), aktiver Tab unterstrichen, Platz unter Lesezeichen, Konto-Symbol aus, Größe Standard.
# Eigene Abschnitte in userChrome.css und user.js stehen zwischen Markierungen; alles andere in den Dateien bleibt.
FF_DIR = '/usr/lib64/firefox'
FF_ID = 'linie@lia-themes'
FF_XPI = f'{FF_DIR}/browser/extensions/{FF_ID}.xpi'
FF_XPI_SRC = f'/usr/share/feder-assistant/firefox/{FF_ID}.xpi'
FF_SIZE = '1.0'  # fest 1 auf allen Bildschirmen (Lia 30.12.: „wieder auf 1“, auch auf dem Laptop mit 133 %)
FF_BLOCK_CSS = ('/* >>> Feinschliff (Firefox-Themes) */', '/* <<< Feinschliff (Firefox-Themes) */')
FF_BLOCK_JS = ('// >>> Feinschliff (Firefox-Themes)', '// <<< Feinschliff (Firefox-Themes)')
FF_CSS = '''/* Aktiver Tab nur unterstrichen */
.tabbrowser-tab > .tab-stack > .tab-background[selected]:not([multiselected]) {
  background: linear-gradient(#5CC3C7, #5CC3C7) center bottom / calc(100% - 16px) 2px no-repeat !important;
  outline-color: transparent !important;
  border-radius: 0 !important;
  box-shadow: none !important;
}
/* Platz unter der Lesezeichenleiste */
#PersonalToolbar:not([collapsed="true"]) {
  padding-bottom: 8px !important;
  max-height: none !important;
}
/* Konto-Symbol ausblenden (Anmeldung bleibt) */
#fxa-toolbar-menu-button { display: none !important; }
'''


def ff_profiles(with_prefs=True):
    """Alle Firefox-Profile (alter und neuer Speicherort)."""
    out = []
    for d in (os.path.join(HOME, '.mozilla', 'firefox'), os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.join(HOME, '.config'), 'mozilla', 'firefox')):
        ini = os.path.join(d, 'profiles.ini')
        for line in read(ini).replace('\r', '').splitlines():
            if line.startswith('Path='):
                p = line[5:].strip()
                p = p if p.startswith('/') else os.path.join(d, p)
                if os.path.isdir(p) and (not with_prefs or os.path.exists(os.path.join(p, 'prefs.js'))) and p not in out:
                    out.append(p)
    return out


def ff_main_procs():
    """Laufende Firefox-Hauptprozesse (ohne Inhaltsprozesse)."""
    return [(pid, a) for pid, a in find_procs(('firefox', 'firefox-bin')) if '-contentproc' not in a and '--headless' not in a]


def _ff_strip(text, block):
    """Eigene Abschnitte entfernen, Rest unverändert."""
    out, inside = [], False
    for line in text.splitlines(keepends=True):
        if line.startswith(block[0]):
            inside = True
        if not inside:
            out.append(line)
        if line.startswith(block[1]):
            inside = False
    return ''.join(out)


def _ff_has_block(path, block):
    t = read(path)
    return block[0] in t and block[1] in t


def _ff_write_block(path, block, body):
    rest = _ff_strip(read(path), block)
    if rest and not rest.endswith('\n'):
        rest += '\n'
    with open(path, 'w', encoding='utf-8') as f:
        f.write(rest + block[0] + '\n' + body + block[1] + '\n')


def _ff_remove_block(path, block):
    if not os.path.exists(path):
        return
    rest = _ff_strip(read(path), block)
    if rest.strip():
        open(path, 'w', encoding='utf-8').write(rest)
    else:
        os.remove(path)


def _ff_user_js(p):
    """user.js: Stildatei erlauben und Größe (FF_SIZE), aber nichts doppelt, was dort schon selbst steht."""
    u = os.path.join(p, 'user.js')
    own = _ff_strip(read(u), FF_BLOCK_JS)
    if '"layout.css.devPixelsPerPx"' in own:  # alte Größe 1.3 außerhalb des Abschnitts (Skript aus „Apps“) ersetzen
        txt = re.sub(r'^\s*user_pref\("layout\.css\.devPixelsPerPx",\s*"(1\.3|-1\.0)"\);\s*\n?', '', read(u), flags=re.M)
        open(u, 'w', encoding='utf-8').write(txt)
        own = _ff_strip(txt, FF_BLOCK_JS)
    lines = []
    if '"toolkit.legacyUserProfileCustomizations.stylesheets"' not in own:
        lines.append('user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);\n')
    if '"layout.css.devPixelsPerPx"' not in own:
        lines.append(f'user_pref("layout.css.devPixelsPerPx", "{FF_SIZE}");\n')
    if lines:
        _ff_write_block(u, FF_BLOCK_JS, ''.join(lines))
    else:
        _ff_remove_block(u, FF_BLOCK_JS)


def _ff_theme(p, ziel):
    """Theme im Profil auswählen (Firefox muss zu sein). True, wenn aktiv."""
    j = os.path.join(p, 'extensions.json')
    try:
        d = json.load(open(j, encoding='utf-8'))
    except (OSError, ValueError):
        return False
    t = [a for a in d.get('addons', []) if a.get('type') == 'theme']
    z = [a for a in t if a.get('id') == ziel]
    if not z and ziel == FF_ID and d.get('schemaVersion') == 37:  # für dieses Profil neu: eintragen (wie im Skript, Firefox 162 geprüft)
        n = int(time.time() * 1000)
        z = [dict(id=ziel, syncGUID='{%s}' % uuid.uuid4(), version='1.0', type='theme', loader=None, updateURL=None, installOrigins=None,
                  manifestVersion=2, optionsURL=None, optionsType=None, optionsBrowserStyle=True, aboutURL=None,
                  defaultLocale=dict(name='Linie', description='Ruhiges Anthrazit mit feiner Farblinie', creator=None, developers=None,
                                     translators=None, contributors=None),
                  visible=True, active=False, userDisabled=True, appDisabled=False, embedderDisabled=False, installDate=n, updateDate=n,
                  applyBackgroundUpdates=1, path=FF_XPI, skinnable=False, sourceURI=None, releaseNotesURI=None, softDisabled=False,
                  foreignInstall=True, strictCompatibility=True, locales=[],
                  targetApplications=[dict(id='toolkit@mozilla.org', minVersion='140.0', maxVersion=None)], targetPlatforms=[],
                  signedDate=None, seen=True, dependencies=[], userPermissions=None, optionalPermissions=None, requestedPermissions=None,
                  icons={}, iconURL=None, blocklistAttentionDismissed=False, blocklistState=0, blocklistURL=None, startupData=None,
                  hidden=False, installTelemetryInfo=dict(source='app-global', method='sideload'), recommendationState=None,
                  rootURI='jar:file://' + FF_XPI + '!/', location='app-global')]
        d['addons'] += z
        t += z
    if not z:
        return False
    if not all(a.get('active') for a in z):
        for a in t:
            on = a['id'] == ziel
            a['userDisabled'], a['active'] = not on, on
            if on:
                a['seen'] = True
        with open(j + '.neu', 'w', encoding='utf-8') as f:
            json.dump(d, f)
        os.replace(j + '.neu', j)
        c = os.path.join(p, 'addonStartup.json.lz4')
        if os.path.exists(c):
            os.remove(c)
    q = os.path.join(p, 'prefs.js')
    lines = [x for x in read(q).splitlines(keepends=True) if '"extensions.activeThemeID"' not in x]
    lines.append(f'user_pref("extensions.activeThemeID", "{ziel}");\n')
    open(q, 'w', encoding='utf-8').writelines(lines)
    return True


def _ff_theme_active(p):
    return f'user_pref("extensions.activeThemeID", "{FF_ID}");' in read(os.path.join(p, 'prefs.js'))


def ff_first_profile():
    """Frisches System: Firefox einmal unsichtbar starten, damit es sein Profil anlegt."""
    if ff_profiles():
        return True
    try:
        pr = subprocess.Popen([f'{FF_DIR}/firefox', '--headless', '--no-remote', 'about:blank'], stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd=HOME)
    except OSError as e:
        log(f'Firefox-Profil: {e}')
        return False
    end = time.time() + 40
    while time.time() < end and not any(os.path.exists(os.path.join(p, 'extensions.json')) for p in ff_profiles()):
        time.sleep(0.5)
    time.sleep(2)
    try:
        os.killpg(pr.pid, signal.SIGTERM)
        pr.wait(20)
    except (OSError, subprocess.SubprocessError):
        pass
    return bool(ff_profiles())


def chk_firefox():
    if not os.path.exists(f'{FF_DIR}/firefox'):
        return 'passt-nicht' if flatpak_ok('org.mozilla.firefox') else 'hide'
    profs = ff_profiles()
    try:
        same = not os.path.exists(FF_XPI_SRC) or open(FF_XPI, 'rb').read() == open(FF_XPI_SRC, 'rb').read()
    except OSError:
        same = False
    ok = (same and profs and all(
          _ff_has_block(os.path.join(p, 'chrome', 'userChrome.css'), FF_BLOCK_CSS) and _ff_theme_active(p)
          and not re.search(r'"layout\.css\.devPixelsPerPx", "(1\.3|-1\.0)"', read(os.path.join(p, 'user.js'))) for p in profs))
    if ok:
        return 'ok'
    if marked('firefox') and not fail_reason('firefox'):  # war eingerichtet, z. B. nach einem Firefox-Update kaputt
        fail_note('firefox', 'Design fehlt')
    return 'offen'


def firefox_jobs():
    held = {'argv': []}

    def close():
        procs = ff_main_procs()
        if not procs:
            return True, ''
        if 'firefox' not in CLOSE_OK:
            return False, 'Firefox ist noch offen'
        held['argv'] = [a for _p, a in procs]
        if not close_procs(procs, 30):
            held['argv'] = []
            return False, 'Firefox ist noch offen'
        return True, ''

    def work():
        if not ff_first_profile():
            return False, 'Kein Firefox-Profil'
        miss = []
        for p in ff_profiles():
            os.makedirs(os.path.join(p, 'chrome'), exist_ok=True)
            _ff_write_block(os.path.join(p, 'chrome', 'userChrome.css'), FF_BLOCK_CSS, FF_CSS)
            _ff_user_js(p)
            if not _ff_theme(p, FF_ID):
                miss.append(p)
        if miss:
            return False, 'Theme „Linie“ in Firefox einmal selbst wählen'
        mark('firefox')
        return True, ''

    def again():
        if held['argv']:
            for p in ff_profiles():  # offene Tabs beim Start wiederherstellen
                with open(os.path.join(p, 'prefs.js'), 'a', encoding='utf-8') as f:
                    f.write('user_pref("browser.sessionstore.resume_session_once", true);\n')
            reopen([a[:1] for a in held['argv']])  # ohne alte Start-Adressen, sonst doppelte Tabs
        return True, ''
    j = Job('user', 'Firefox wieder öffnen', again)
    j.always = True
    return [Job('root', 'Firefox-Design wird installiert', ['firefox-theme']), Job('user', 'Firefox wird geschlossen', close),
            Job('user', 'Firefox wird eingerichtet', work), j]


# Firefox als Standardbrowser (Lia 29.12., automatisch bei der Einrichtung)
BROWSER_MIMES = ('x-scheme-handler/http', 'x-scheme-handler/https', 'text/html', 'application/xhtml+xml')


def firefox_desktop():
    for d in ('firefox.desktop', 'org.mozilla.firefox.desktop'):
        for base in ('/usr/share/applications', '/var/lib/flatpak/exports/share/applications',
                     os.path.join(HOME, '.local', 'share', 'flatpak', 'exports', 'share', 'applications')):
            if os.path.exists(os.path.join(base, d)):
                return d
    return None


def default_browser():
    """Standard für https laut GNOME (gio), z. B. „org.mozilla.firefox.desktop“."""
    rc, out = run(['gio', 'mime', 'x-scheme-handler/https'], 10, env=dict(os.environ, LC_ALL='C'))
    m = re.search(r'^Default application for .*?:\s*(\S+\.desktop)\s*$', out, re.M) if rc == 0 else None
    return m.group(1) if m else ''


def chk_standardbrowser():
    ff = firefox_desktop()
    if not ff:
        return 'hide'
    return 'ok' if default_browser() == ff else 'offen'


def _set_browser(d):
    for m in BROWSER_MIMES:
        run(['gio', 'mime', m, d], 10)


def standardbrowser_jobs():
    def w():
        ff = firefox_desktop()
        if not ff:
            return False, 'Firefox fehlt'
        old = default_browser()
        if old and old != ff and 'browser_vorher' not in STATE:
            STATE['browser_vorher'] = old
            save_state(STATE)
        _set_browser(ff)
        return (True, '') if default_browser() == ff else (False, 'Konnte nicht gesetzt werden')
    return [Job('user', 'Firefox wird Standardbrowser', w)]


def standardbrowser_undo():
    def w():
        old = STATE.pop('browser_vorher', None)
        save_state(STATE)
        if old:
            _set_browser(old)
        return True, ''
    return [Job('user', 'Vorheriger Standardbrowser kommt zurück', w)]


def firefox_undo():
    held = {'argv': []}

    def close():
        procs = ff_main_procs()
        if procs:
            if 'firefox' not in CLOSE_OK:
                return False, 'Firefox ist noch offen'
            held['argv'] = [a for _p, a in procs]
            if not close_procs(procs, 30):
                held['argv'] = []
                return False, 'Firefox ist noch offen'
        return True, ''

    def work():
        for p in ff_profiles():
            _ff_theme(p, 'default-theme@mozilla.org')
            _ff_remove_block(os.path.join(p, 'chrome', 'userChrome.css'), FF_BLOCK_CSS)
            _ff_remove_block(os.path.join(p, 'user.js'), FF_BLOCK_JS)
            q = os.path.join(p, 'prefs.js')  # nur Werte, die user.js gesetzt hat; eigene in user.js setzt Firefox wieder
            keep = [x for x in read(q).splitlines(keepends=True)
                    if '"layout.css.devPixelsPerPx"' not in x and '"toolkit.legacyUserProfileCustomizations.stylesheets"' not in x]
            open(q, 'w', encoding='utf-8').writelines(keep)
        mark('firefox', False)
        STATE.get('gruende', {}).pop('firefox', None)
        save_state(STATE)
        return True, ''

    def again():
        reopen([a[:1] for a in held['argv']])
        return True, ''
    j = Job('user', 'Firefox wieder öffnen', again)
    j.always = True
    return [Job('user', 'Firefox wird geschlossen', close), Job('user', 'Firefox wie vorher', work),
            Job('root', 'Firefox-Design wird entfernt', ['firefox-theme-weg']), j]


def build_steps():
    S = []
    add = S.append
    # System
    add(Step('updates', 'System', 'Updates', 'A', 'Installiert alle Updates für Fedora und die Flatpak-Apps.', chk_updates, job_updates))
    add(Step('flathub', 'Apps', 'Flathub', 'A', 'Schaltet Flathub ein, die Quelle, aus der viele Apps kommen.', chk_flathub,
             lambda: [Job('root', 'Flathub wird eingeschaltet', ['flathub'])]))
    add(Step('tastatur', 'System', 'Tastatur beim Start', 'S',
             'Stellt die Tastatur für das Festplatten-Passwort auf Deutsch, vorher kommt eine Sicherheitsfrage.', chk_keymap, assist='tastatur'))
    add(Step('wiederherstellung', 'Anmeldung', 'Wiederherstellungsschlüssel', 'S',
             'Ein zweiter, langer Schlüssel für die Festplatte, falls du das Passwort vergisst. Du bewahrst ihn in deinem Passwortmanager auf.',
             chk_recovery, assist='wiederherstellung'))
    st = Step('startbildschirm', 'System', 'Startbildschirm', 'A',
              'Feder-Design für die Abfrage des Festplatten-Passworts beim Start. Ältere Einträge im Startmenü behalten das alte Bild.',
              chk_startbild, startbild_jobs)
    st.undo = startbild_undo
    add(st)
    add(Step('secureboot', 'System', 'Secure Boot', 'S',
             'Schützt den Start vor fremder Software. Einschalten geht nur im BIOS, Assistant prüft vorher und zeigt dir jeden Schritt.',
             chk_secureboot, assist='secureboot'))
    st = Step('inter', 'Design', 'Schrift Inter', 'A', 'Installiert die Schrift Inter, die alle Feder-Apps nutzen, und stellt sie ein.', chk_inter, job_inter)
    st.undo = inter_undo
    add(st)
    # nur Laptop
    if is_laptop():
        add(Step('energie', 'System', 'Energiesparen', 'A',
                 'Im Akkubetrieb nach 20 Minuten Bereitschaft, am Strom nie, und der Einschaltknopf schickt in Bereitschaft.',
                 chk_power, job_power, sub='Laptop'))
        st = Step('zuklappen', 'System', 'Zuklappen am Monitor', 'A',
                  'Am Monitor passiert beim Zuklappen nichts, unterwegs geht der Laptop in Bereitschaft.', chk_lid,
                  lambda: [Job('root', 'Zuklappen wird eingestellt', ['lid-docked'])], sub='Laptop')
        add(st)
        st = Step('wecken', 'System', 'Wecken am Dock', 'A',
                  'Weckt den zugeklappten Laptop, sobald du ihn am Dock ansteckst.', chk_wake,
                  lambda: [Job('root', 'Wecken am Dock wird eingeschaltet', ['usb-wakeup'])], sub='Laptop')
        st.undo = lambda: [Job('root', 'Wecken am Dock wird ausgeschaltet', ['usb-wakeup-weg'])]
        add(st)
        st = Step('akkuprozent', 'System', 'Akku in Prozent', 'A', 'Zeigt oben neben dem Akku-Symbol den Ladestand in Prozent.',
                  chk_batpct, job_batpct, sub='Laptop')
        st.undo = batpct_undo
        add(st)
        st = Step('akku', 'System', 'Akku schonen', 'A',
                  'Lädt den Akku nicht ganz voll, damit er länger hält. Nur, wenn dein Laptop das anbietet.', chk_akku, job_akku, sub='Laptop')
        st.undo = akku_undo
        add(st)
    # Anmeldung
    add(Step('finger', 'Anmeldung', 'Fingerabdruck', 'S', 'Nimmt deinen Fingerabdruck auf, nur wenn ein Leser da ist. Gilt am Sperrbildschirm und bei Bestätigungen, nach Neustart oder Abmelden nicht.', chk_finger, assist='finger'))
    add(Step('gesicht', 'Anmeldung', 'Gesicht', 'S',
             'Öffnet die Einrichtung in Feder FaceID und installiert die App vorher, falls sie fehlt.', chk_face, assist='gesicht'))
    # Anwendungen
    A = 'Apps'
    add(Step('passwortmanager', 'Anmeldung', 'Passwortmanager', 'S',
             'Welchen Passwortmanager du nutzt. Assistant installiert ihn und startet ihn beim Anmelden.', chk_pm, assist='passwortmanager'))
    add(Step('bitwarden', 'Anmeldung', 'Bitwarden', 'S',
             'Installiert Bitwarden und hilft dir, das Entsperren mit Gesicht und Finger einzuschalten.', chk_bitwarden,
             assist='bitwarden', open_cmd=open_flatpak('com.bitwarden.desktop')))
    st = Step('firefox', A, 'Firefox', 'A', 'Firefox im Feder-Design.', chk_firefox, firefox_jobs)
    st.undo = firefox_undo
    add(st)
    st = Step('standardbrowser', A, 'Firefox als Standardbrowser', 'A', 'Links öffnen sich in Firefox.',
              chk_standardbrowser, standardbrowser_jobs)
    st.undo = standardbrowser_undo
    add(st)
    add(Step('brave', A, 'Brave', 'L', 'Browser, auch für die Streaming-Apps.', chk_app('com.brave.Browser', ('brave-browser',)),
             lambda: [Job('root', 'Brave wird installiert', ['brave'])], open_cmd=['brave-browser']))
    add(Step('webapps', A, 'Web-Apps', 'A',
             'YouTube, Crunchyroll, Netflix, Prime Video und Google Maps als Apps mit Symbol, sie laufen in Brave.',
             chk_webapps, webapps_job))
    st = Step('bravehintergrund', A, 'Brave nicht im Hintergrund', 'A', 'Brave beendet sich ganz, wenn alle Fenster zu sind.',
              chk_bravehintergrund, lambda: _brave_bg_jobs(False))
    st.undo = lambda: _brave_bg_jobs(True)
    add(st)
    add(Step('claude', A, 'Claude', 'L', 'Desktop-App von Claude, installiert mit dem Skript claude-desktop-rpm.',
             chk_app(None, ('claude-desktop',), ('claude-desktop', 'claude-desktop-rpm')), claude_job, open_cmd=['claude-desktop']))
    add(Step('discord', A, 'Discord', 'L', 'Chat und Sprache.', chk_app('com.discordapp.Discord', ('discord',)),
             lambda: flatpak_job('com.discordapp.Discord', 'Discord'), open_cmd=open_flatpak('com.discordapp.Discord')))
    add(Step('capture', A, 'Capture', 'L',
             'Bildschirmfotos und Videos, mit Einzeichnen und Texterkennung. Kürzel: Strg+Alt+S Bereich, Strg+Alt+R Video, Strg+Alt+F Fenster.',
             with_update(chk_cmd('feder-capture'), r'^capture-([0-9.]+)-installieren\.sh$', cmd='feder-capture'), lambda: feder_term_job('Capture', r'^capture-([0-9.]+)-installieren\.sh$'),
             open_cmd=['feder-capture']))
    add(Step('control', A, 'Control', 'L',
             'Updates, Geräte, Rollback und dein Bitwarden-Server. Den Server richtest du später direkt in Control ein.',
             with_update(chk_cmd('feder-control'), r'^control-([0-9.]+)-installieren\.sh$', cmd='feder-control'), lambda: feder_term_job('Control', r'^control-([0-9.]+)-installieren\.sh$'),
             open_cmd=['feder-control']))
    add(Step('editor', A, 'Editor', 'L',
             'Einfacher Texteditor ohne Formatierung, öffnet Textdateien und Protokolle.',
             with_update(chk_cmd('feder-editor'), r'^editor-([0-9.]+)-installieren\.sh$', cmd='feder-editor'), lambda: feder_term_job('Editor', r'^editor-([0-9.]+)-installieren\.sh$'),
             open_cmd=['feder-editor']))
    add(Step('faceid', A, 'FaceID', 'L', 'Gesichtserkennung einrichten und testen.', with_update(chk_cmd('faceid'), r'^faceid-([0-9.]+)-installieren\.sh$', cmd='faceid'),
             lambda: feder_term_job('FaceID', r'^faceid-([0-9.]+)-installieren\.sh$'), open_cmd=['faceid']))
    add(Step('files', A, 'Files', 'L', 'Dateien mit deinen Ordnerbildern in der Leiste.', chk_files,
             files_job, open_cmd=['feder-files']))
    add(Step('notes', A, 'Notes', 'L', 'Aufgaben und Notizen, abgeglichen mit dem Handy.', with_update(chk_app(None, ('feder-note', 'feder-pad')), r'^feder-note-([0-9.]+)-\d+\.fc\d+\.noarch\.rpm$', rpm='feder-note'),
             lambda: feder_rpm_job('Notes', r'^feder-note-([0-9.]+)-\d+\.fc\d+\.noarch\.rpm$', 'dist', APPS_REPO),
             open_cmd=['feder-note']))
    add(Step('office', A, 'Office', 'L', 'Texte, Tabellen und Präsentationen.', with_update(chk_app(None, ('feder-office',)), r'feder-office-([0-9.]+)-linux-x86_64\.rpm$', rpm='feder-office', where='releases', repo=OFFICE_REPO),
             lambda: feder_rpm_job('Office', r'feder-office-([0-9.]+)-linux-x86_64\.rpm$', 'releases', OFFICE_REPO),
             open_cmd=['feder-office']))
    add(Step('printer', A, 'Printer', 'L', 'Drucken, Scannen und Tonerstand an einem Ort. Deinen Drucker verbindest du danach direkt in Printer.', with_update(chk_cmd('feder-printer'), r'^printer-([0-9.]+)-installieren\.sh$', cmd='feder-printer'),
             lambda: feder_term_job('Printer', r'^printer-([0-9.]+)-installieren\.sh$'), open_cmd=['feder-printer']))
    add(Step('tresor', A, 'Tresor', 'L',
             'Öffnet und schließt deinen verschlüsselten Ordner. Wartet, bis du unter Cloud einen Ordner verschlüsselt hast.',
             with_update(chk_tresor_app, r'^tresor-([0-9.]+)-installieren\.sh$', cmd='feder-tresor'), lambda: feder_term_job('Tresor', r'^tresor-([0-9.]+)-installieren\.sh$'),
             open_cmd=['feder-tresor']))
    add(Step('proton', A, 'Proton Mail', 'L', 'E-Mail-App von Proton.', chk_app('me.proton.Mail', ('proton-mail',)),
             lambda: flatpak_job('me.proton.Mail', 'Proton Mail'), open_cmd=open_flatpak('me.proton.Mail')))
    add(Step('steam', A, 'Steam', 'L', 'Spiele. Dazu kommen die Regeln für Controller (steam-devices).', chk_steam,
             steam_jobs, open_cmd=open_flatpak('com.valvesoftware.Steam')))
    add(Step('chiaki', A, 'PS5', 'L', 'PS5 Remote Play: deine PS5 übers Netzwerk am Rechner spielen, nur wenn du es brauchst.',
             chk_app('io.github.streetpea.Chiaki4deck'), lambda: flatpak_job('io.github.streetpea.Chiaki4deck', 'PS5'),
             open_cmd=open_flatpak('io.github.streetpea.Chiaki4deck'), optional=True))
    add(Step('autostart', A, 'Apps beim Anmelden', 'A', 'Startet Proton Mail und deinen Passwortmanager beim Anmelden. Ändern: Schalter je App.',
             chk_autostart, autostart_jobs, assist='autostart'))
    # Cloud
    add(Step('cloud', 'Cloud', 'Cloud einbinden', 'S', 'Verbindet deinen Cloud-Speicher und zeigt ihn als Ordner in Files. Den Anbieter wählst du selbst.',
             chk_cloud, assist='cloud'))
    add(Step('cloudsystem', 'Cloud', 'Cloud für System', 'S', 'In welcher Cloud „System“ liegt. Control, Notes und Tresor richten sich danach.',
             chk_cloudsystem, assist='cloudwahl'))
    add(Step('verschluesseln', 'Cloud', 'Tresor', 'S',
             'Legt in deiner Cloud einen verschlüsselten Ordner „Tresor“ an. Die zwei Passwörter bewahrst du in Bitwarden auf.',
             chk_encrypt, assist='verschluesseln'))
    # Aussehen
    st = Step('hintergrund', 'Design', 'Hintergrund', 'A', 'Feder-Hintergrund, hell und dunkel passend zum Stil. Ändern: anderes Motiv, Diashow oder eigenes Bild.',
              chk_background, background_jobs, assist='hintergrund')
    add(st)
    st = Step('diashow', 'Design', 'Diashow als Hintergrund', 'S',
              'Du wählst einen Ordner mit Bildern und wie oft der Hintergrund wechselt. Die Bilder werden kopiert, so klappt es auch, wenn die Cloud noch nicht verbunden ist.',
              chk_diashow, assist='diashow')
    st.undo = diashow_undo
    add(st)
    add(Step('mauszeiger', 'Design', 'Mauszeiger', 'A', 'Feder-Mauszeiger „Tropfen“. Ändern: anderer Zeiger oder einen neuen suchen.',
             chk_cursor, cursor_job, assist='mauszeiger'))
    st = Step('papirus', 'Design', 'Symbole Papirus', 'A', 'Tauscht die App-Symbole gegen das Papirus-Set.', chk_papirus, job_papirus)
    st.undo = papirus_undo
    add(st)
    add(ext_step('dock', 'Dash to Dock', 'dash-to-dock@micxgx.gmail.com', 'Zeigt die Apps dauerhaft in einem Dock.'))
    st = Step('dockhide', 'Design', 'Dock immer ausblenden', 'A',
              'Das Dock ist versteckt und kommt sofort, wenn du mit der Maus den unteren Rand berührst.',
              chk_dockhide, dockhide_jobs)
    st.undo = dockhide_undo
    add(st)
    st = Step('leiste', 'Design', 'Obere Leiste ausblenden', 'A',
              'Die Leiste oben ist versteckt wie das Dock und kommt, wenn du die Maus oben an den Rand schiebst.',
              chk_leiste, leiste_jobs)
    st.undo = leiste_undo
    add(st)
    st = Step('dockmulti', 'Design', 'Dock auf allen Bildschirmen', 'A',
              'Zeigt das Dock auf jedem Monitor, nicht nur auf dem Hauptbildschirm.', chk_dockmulti, dockmulti_jobs, optional=True)
    st.undo = lambda: dockmulti_jobs(False)
    add(st)
    st = Step('dockfarbe', 'Design', 'Dock passend zum Bild', 'A',
              'Bei hellem Hintergrundbild wird das Dock weiß durchscheinend, bei dunklem bleibt es, wie es ist. Wechselt auch mit der Diashow.',
              chk_dockfarbe, dockfarbe_jobs)
    st.undo = dockfarbe_undo
    add(st)
    st = Step('ordnen', 'Design', 'App-Übersicht ordnen', 'A',
              'Seite 1: was du im Alltag brauchst. Seite 2: Gelegentliches und Ordner nur für GNOME-Apps. Lange Namen werden gekürzt. Die alte Ordnung wird gesichert.',
              chk_ordnen, ordnen_jobs)
    st.undo = ordnen_undo
    add(st)
    st = Step('pfeiltasten', 'Design', 'Pfeiltasten in der Übersicht', 'A',
              'In der Fensterübersicht wechseln ← und → den Workspace. Suche und Apps bleiben unverändert. Wirkt nach dem Ab- und Anmelden.',
              chk_pfeil, pfeil_jobs)
    st.undo = pfeil_undo
    add(st)
    st = Step('vollbildruhe', 'Design', 'Ruhe im Vollbild', 'A',
              'Bei maximierten Fenstern und Vollbild öffnen Dock und Übersicht nicht per Maus, nur mit der Super-Taste. Wirkt nach dem Ab- und Anmelden.',
              chk_voll, voll_jobs)
    st.undo = voll_undo
    add(st)
    st = Step('uebersicht', 'Design', 'Ruhige App-Übersicht', 'A',
              'Zeichnet den Hintergrund nur in der App-Übersicht stark weich und dunkelt ihn ab, damit Symbole und Schrift gut lesbar sind. Dock, obere Leiste und Desktop bleiben, wie sie sind.',
              chk_uebersicht, uebersicht_jobs)
    st.undo = uebersicht_undo
    add(st)
    add(Step('dockgroesse', 'Design', 'Dock-Größe', 'A', 'Größe der Symbole im Dock.',
             lambda: 'ok' if ext_installed(DOCK_UUID) else 'wartet'))
    st = Step('dockzahlen', 'Design', 'Keine Zahlen am Dock', 'A',
              'Blendet die Zahlen-Blasen an den App-Symbolen im Dock aus. Benachrichtigungen kommen weiter.',
              chk_dock_badges, job_dock_badges)
    st.undo = dock_badges_undo
    add(st)
    add(ext_step('perfection', 'Just Perfection', 'just-perfection-desktop@just-perfection',
                 'Blendet Teile der Oberfläche aus, die du nicht brauchst.'))
    # 'quick' (Quick Settings Tweaks) entfällt: Schnellmenü macht die eigene Erweiterung
    add(ext_step('tiling', 'Tiling Shell', 'tilingshell@ferrarodomenico.com',
                 'Fenster rasten in festen Bereichen ein, zum Beispiel drei Spalten, nur wenn es passt.'))
    st = Step('uhr', 'Design', 'Uhr mit Wochentag', 'A', 'Zeigt oben Wochentag und Sekunden an.', chk_clock, job_clock)
    st.undo = clock_undo
    add(st)
    st = Step('ton', 'System', 'Ton ohne Knistern', 'A', 'Lautsprecher bleiben wach, gleichmäßiger Takt.', chk_ton, ton_jobs)
    st.undo = ton_undo
    add(st)
    st = Step('arbeitsflaechen', 'Design', 'Workspace nur am Hauptbildschirm', 'A',
              'Beim Wechsel des Workspace bleibt der zweite Bildschirm stehen.', chk_arbeitsflaechen, job_arbeitsflaechen)
    st.undo = arbeitsflaechen_undo
    add(st)
    st = manual_step('profilbild', 'Profilbild', 'Du wählst ein Bild für dein Benutzerkonto.', chk_avatar)
    st.cat = 'Anmeldung'
    add(st)
    st = Step('symbole', 'Design', 'Feder-Symbole', 'A',
              'Gibt typischen Apps wie Wetter, Kamera, Brave, Steam, Claude und den Web-Apps neue Symbole, dazu Papierkorb und Downloads. Mit „Zurück“ kommen die alten wieder.',
              chk_symbole, lambda: symbole_jobs())
    st.undo = lambda: symbole_jobs(True)
    add(st)
    # Lia 28.12.: ein Schalter statt der App GDM Settings (nur GDMs dconf-Einstellungen, Zurück = Originalzustand)
    st = Step('anmeldebild', 'Anmeldung', 'Anmeldebildschirm', 'A', 'Mauszeiger wie am Schreibtisch, Uhr mit Wochentag.',
              lambda: 'ok' if os.path.exists(GDM_FILE) else 'offen',
              lambda: [Job('root', 'Anmeldebildschirm wird eingerichtet',
                           ['anmeldebildschirm', gget('org.gnome.desktop.interface', 'cursor-theme') or 'Adwaita',
                            str(cursor_size_now() or 24)])])
    st.undo = lambda: [Job('root', 'Anmeldebildschirm wird zurückgestellt', ['anmeldebildschirm-weg'])]
    add(st)
    st = Step('schnellmenue', 'Design', 'Schnellmenü', 'A', 'Kacheln in Petrol, ein- und ausblenden, sortieren.',
              chk_schnellmenue, schnellmenue_jobs, assist='schnellmenue')
    st.undo = schnellmenue_undo
    add(st)
    add(Step('skalierung', 'System', 'Skalierung', 'A', 'Laptop-Bildschirm auf 133 %.', chk_skalierung, skalierung_jobs,
             assist='skalierung'))
    st = Step('barrierefreiheit', 'System', 'Barrierefreiheit aus', 'A', 'Alle Hilfen aus, auch große Schrift und das Symbol oben.',
              chk_a11y, a11y_jobs)
    st.undo = a11y_undo
    add(st)
    # Lia 28.12.: mehrere Schritte als eine Zeile (intern getrennt, der Schalter holt Fehlendes nach)
    def combo(sid, name, explain, ids):
        parts = [x for x in S if x.id in ids]
        done = ('ok', 'passt-nicht', 'hide')

        def chk():
            st = [x.check() for x in parts]
            if all(v in ('passt-nicht', 'hide') for v in st):
                return 'passt-nicht'
            # nur an, wenn alles da ist, was es auf diesem Rechner geben kann (passt-nicht = von extensions.gnome.org bestätigt)
            return 'ok' if all(v in done for v in st) else 'offen'

        def jobs():
            return [j for x in parts if x.check() not in done for j in x.jobs()]
        st = Step(sid, 'Design', name, 'A', explain, chk, jobs)
        st.undo = lambda: [j for x in parts if getattr(x, 'undo', None) for j in x.undo()]
        add(st)
    combo('symbolschrift', 'Symbol Optimierung', 'Papirus, Feder-Symbole und Inter.', SYMBOLSCHRIFT)
    combo('appuebersicht', 'App Übersicht Optimierung', 'Apps sortieren und weicher Hintergrund in der Übersicht.', APPUEBERSICHT)
    combo('designopt', 'Design Optimierung', 'Just Perfection und Tiling Shell.', DESIGNOPT)
    add(Step('anmeldehintergrund', 'Anmeldung', 'Anmeldebild', 'S', 'Hintergrundbild am Anmeldebildschirm.',
             lambda: 'ok' if os.path.exists(LOGIN_BG_DCONF) or marked('anmeldehintergrund') else 'offen', assist='anmeldehintergrund'))
    for x in S:  # Lia 28.12.: Namen, die man ohne Vorwissen versteht; alte Namen bleiben in der Suche
        if x.id in NEW_NAMES:
            OLD_NAMES[x.id] = x.name
            x.name = NEW_NAMES[x.id]
    return S


# Schritte, die auf einen anderen warten: Reiter, in dem es weitergeht
# Erledigte Schritte, die man später noch anpassen möchte: zeigen „Ändern“ statt nur einen Haken
CHANGEABLE = {'schnellmenue', 'skalierung', 'anmeldehintergrund', 'cloudsystem', 'passwortmanager', 'autostart', 'mauszeiger', 'diashow', 'cloud', 'hintergrund', 'profilbild',
              'energie', 'webapps', 'dockgroesse'}
# Was sich nicht sicher einstellen lässt (Start, Verschlüsselung), erscheint in den Einstellungen nur, wenn etwas zu tun ist
HIDE_WHEN_OK = {'flathub', 'tastatur', 'secureboot', 'wiederherstellung', 'zuklappen'}
NEW_NAMES = {
    'pfeiltasten': 'Workspace mit ← → wechseln', 'uebersicht': 'Hintergrund Optimierung',
    'ordnen': 'App Sortierung', 'dock': 'Dock', 'perfection': 'Oberfläche aufräumen',
    'tiling': 'Fenster in Bereiche einrasten', 'flathub': 'App-Quelle Flathub', 'wecken': 'Aufwachen beim Anstecken ans Dock',
    'zuklappen': 'Zuklappen am Monitor ohne Schlafen', 'dockfarbe': 'Dock-Farbe passend zum Bild',
    'anmeldebild': 'Zeiger und Uhr', 'anmeldehintergrund': 'Hintergrundbild', 'cloudsystem': 'Speicherort für System',
    'tastatur': 'Deutsche Tastatur beim Start', 'chiaki': 'PS5 Remote Play',
}
OLD_NAMES = {}
SYMBOLSCHRIFT = ('papirus', 'symbole', 'inter')
DESIGNOPT = ('perfection', 'tiling')
APPUEBERSICHT = ('ordnen', 'uebersicht')
HIDE_IN_SETTINGS = {'bitwarden', 'papirus', 'symbole', 'inter', 'perfection', 'tiling', 'dockzahlen', 'ordnen', 'uebersicht', 'profilbild', 'updates'}  # steckt in der Zeile Passwortmanager (Öffnen, Entsperren)
WAITS_FOR = {'tresor': 'Cloud', 'webapps': 'Apps', 'bravehintergrund': 'Apps', 'dockzahlen': 'Design', 'dockfarbe': 'Design', 'dockhide': 'Design', 'dockmulti': 'Design'}

CATS = ['Anmeldung', 'Design', 'Apps', 'Cloud', 'System']

# Anleitungen für die Schritte, die du selbst machst (Einstellungen öffnen, dann „Erledigt“)
def open_printer():
    exe = os.path.join(HOME, '.local/bin/feder-printer')
    if os.path.exists(exe) or has('feder-printer'):
        start([exe if os.path.exists(exe) else 'feder-printer'])
    else:
        settings_panel('printers')

MANUAL = {
    'hintergrund': ('Such dir ein Bild und eine Akzentfarbe aus', 'Einstellungen öffnen',
                    lambda: settings_panel('background', 'appearance')),
    'profilbild': ('Wähl in den Einstellungen ein Bild für dein Konto', 'Einstellungen öffnen',
                   lambda: settings_panel('users', 'system users')),
    'drucker': ('Verbinde deinen Drucker und druck eine Testseite', 'Printer öffnen', lambda: open_printer()),
}

# Mauszeiger, die Assistant anbietet: angezeigter Name, Themenordner, Installer in dist/
CURSORS = [('Punkt', 'Punkt'), ('Tropfen', 'Tropfen'), ('Zeiger', 'Zeiger'), ('Pfeil', 'Pfeil')]

# feste Werte nur für Bildschirmfotos (FEDER_ASSISTANT_TEST=1)
TEST_STATUS = {
    'firefox': 'offen',
    'passwortmanager': 'ok',
    'updates': 'offen', 'flathub': 'ok', 'tastatur': 'offen', 'inter': 'offen', 'energie': 'ok', 'zuklappen': 'offen',
    'wecken': 'testen', 'finger': 'ok', 'gesicht': 'ok', 'bitwarden': 'ok', 'brave': 'ok', 'claude': 'ok',
    'discord': 'ok', 'control': 'offen', 'faceid': 'offen', 'files': 'ok', 'notes': 'offen', 'office': 'offen',
    'tresor': 'wartet', 'proton': 'ok', 'steam': 'offen', 'chiaki': 'opt', 'cloud': 'ok', 'verschluesseln': 'offen',
    'hintergrund': 'ok', 'diashow': 'ok', 'mauszeiger': 'ok', 'papirus': 'offen', 'dock': 'offen',
    'perfection': 'offen', 'quick': 'offen', 'uhr': 'offen', 'arbeitsflaechen': 'offen', 'ton': 'offen', 'bravehintergrund': 'offen', 'standardbrowser': 'offen', 'profilbild': 'offen',
    'symbole': 'ok', 'anmeldebild': 'offen', 'schnellmenue': 'ok', 'skalierung': 'ok',
    'akku': 'offen', 'capture': 'offen', 'editor': 'offen', 'webapps': 'offen', 'dockzahlen': 'offen', 'uebersicht': 'offen', 'dockfarbe': 'offen', 'dockhide': 'offen', 'leiste': 'offen', 'autostart': 'offen', 'akkuprozent': 'offen', 'wiederherstellung': 'offen', 'secureboot': 'offen', 'startbildschirm': 'offen', 'ordnen': 'offen', 'pfeiltasten': 'offen', 'vollbildruhe': 'offen', 'printer': 'offen', 'tiling': 'offen'}
