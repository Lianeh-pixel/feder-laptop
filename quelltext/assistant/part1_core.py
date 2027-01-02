#!/usr/bin/python3
# Assistant (Feder Assistant): richtet den Rechner ein, per Knopfdruck oder Schritt für Schritt.
# Fedora Workstation mit GNOME. Prüft selbst, was schon erledigt ist. Speichert keine Passwörter.
import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
import gi, os, re, sys, signal, json, glob, shutil, threading, subprocess, urllib.request, urllib.parse, urllib.error, time, tarfile, tempfile, uuid
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GdkPixbuf, Graphene

APP_ID = 'io.github.lianehpixel.FederAssistant'
VERSION = '1.1.63'
HELPER = '/usr/libexec/feder-assistant-helper'
HOME = os.path.expanduser('~')
USER = os.environ.get('USER') or os.path.basename(HOME)
STATE_DIR = os.path.join(HOME, '.local', 'state', 'feder-assistant')
STATE_FILE = os.path.join(STATE_DIR, 'stand.json')
LOG_FILE = os.path.join(STATE_DIR, 'protokoll.txt')
CACHE = os.path.join(HOME, '.cache', 'feder-assistant')
APPS_REPO = 'Lianeh-pixel/feder-laptop'      # eigene Apps im Ordner dist/
OFFICE_REPO = 'Lianeh-pixel/feder'           # Office als Release
PROFILE_NAME = 'Assistant-Profil.json'
TEST = os.environ.get('FEDER_ASSISTANT_TEST')  # nur für Bildschirmfotos: feste Beispielwerte


# ---------------------------------------------------------------- Hilfen

def log(text):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(LOG_FILE, 'a') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + text.rstrip() + '\n')


def run(cmd, timeout=120, env=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, (p.stdout or '') + (p.stderr or '')
    except FileNotFoundError:
        return 127, f'{cmd[0]} nicht gefunden'
    except subprocess.TimeoutExpired:
        return 124, 'Zeitüberschreitung'


def run_stream(cmd, on_line, env=None):
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
    except FileNotFoundError:
        on_line(f'{cmd[0]} nicht gefunden')
        return 127
    for line in p.stdout:
        on_line(line.rstrip())
    return p.wait()


LINE_SINK = [None]  # Fortschrittsanzeige hängt sich hier ein (Ausgabe-Zeile für Zeile)


ASKPASS_SOCK = os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', f'feder-assistant-{os.getuid()}.sock')


def askpass_client(prompt):
    """sudo fragt nach dem Passwort: zuerst im offenen Assistant-Fenster nachfragen.
    Antwort: Passwort, None (abgebrochen) oder False (kein Fenster da, eigenes Fenster nötig)."""
    import socket
    try:
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.connect(ASKPASS_SOCK)
    except OSError:
        return False
    with c:
        c.sendall((prompt.replace('\n', ' ') + '\n').encode())
        data = b''
        while not data.endswith(b'\n'):
            chunk = c.recv(4096)
            if not chunk:
                break
            data += chunk
    ans = data.decode(errors='replace').rstrip('\n')
    if ans == '\x00FENSTER':
        return False
    return ans[1:] if ans.startswith('=') else None


def askpass_env():
    """Umgebung für Installer, die selbst sudo aufrufen: ohne Terminal fragt sudo erst Gesicht/Finger,
    sonst öffnet sich das kleine Passwortfenster von Assistant (feder-assistant --askpass)."""
    path = os.path.join(HOME, '.local/share/feder-assistant/askpass.sh')
    me = os.path.abspath(sys.argv[0])
    body = f'#!/bin/sh\nexec python3 "{me}" --askpass "$1" 2>/dev/null\n'
    if read(path) != body.strip():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as f:
            f.write(body)
        os.chmod(path, 0o700)
    # sudo nimmt das Fenster nur mit -A: kleiner Vorschalter „sudo“ vorn im PATH.
    # Läuft eine Root-Sitzung, gehen sudo-Aufrufe der Installer ohne neue Abfrage dorthin.
    wrap_dir = os.path.join(HOME, '.local/share/feder-assistant/sudo-askpass')
    wrap = os.path.join(wrap_dir, 'sudo')
    wbody = f'#!/bin/sh\nexec python3 "{me}" --sudo "$@"\n'
    if read(wrap) != wbody.strip():
        os.makedirs(wrap_dir, exist_ok=True)
        with open(wrap, 'w') as f:
            f.write(wbody)
        os.chmod(wrap, 0o755)
    env = dict(os.environ, NO_COLOR='1', TERM='dumb', SUDO_ASKPASS=path, PATH=wrap_dir + ':' + os.environ.get('PATH', '/usr/bin:/bin'))
    env.pop('SUDO_PROMPT', None)
    return env


# ---- Root-Sitzung: eine Bestätigung für einen ganzen Lauf (gleiches Verfahren wie Control 1.7.0)
SUDO = '/usr/bin/sudo'
ROOTD = '/usr/libexec/feder-assistant-rootd'
ROOT_SOCK = f'/run/feder-assistant/{os.getuid()}.sock'


def rootd_exec(argv, fds, close_after_send=(), cwd=None):
    """Befehl über die laufende Root-Sitzung ausführen. Rückgabewert oder None, wenn keine Sitzung läuft."""
    import socket
    try:
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.connect(ROOT_SOCK)
    except OSError:
        return None
    with c:
        req = {'argv': list(argv), 'cwd': cwd or os.getcwd(), 'env': {k: os.environ[k] for k in ('LANG', 'LC_ALL', 'TERM') if k in os.environ}}
        socket.send_fds(c, [json.dumps(req).encode() + b'\n'], list(fds))
        for f in close_after_send:
            os.close(f)
        data = b''
        while not data.endswith(b'\n'):
            chunk = c.recv(256)
            if not chunk:
                return 1
            data += chunk
    m = re.match(rb'EXIT (\d+)', data)
    return int(m.group(1)) if m else 1


def rootd_stream(argv, on_line):
    r, w = os.pipe()
    dn = os.open(os.devnull, os.O_RDONLY)
    res = {}
    t = threading.Thread(target=lambda: res.setdefault('code', rootd_exec(argv, [dn, w, w], close_after_send=(w, dn))), daemon=True)
    t.start()
    with os.fdopen(r, 'r', errors='replace') as f:
        for line in f:
            on_line(line.rstrip())
    t.join()
    return res.get('code')


RELOGIN_STEPS = ('symbole', 'webapps', 'ordnen', 'papirus', 'pfeiltasten', 'vollbildruhe')  # wirken erst nach Ab- und Anmelden
AUTH_UI = {'begin': None, 'end': None, 'line': None}  # das Fenster hängt sich hier ein (Bestätigungs-Karte wie Control 1.7.3)
AUTH_NOISE = ('lecture', 'great power', 'think before', 'privacy of others', 'password you type', 'administrator')


class RootSession:
    """Startet die Root-Sitzung per sudo -A (Gesicht, Finger oder Passwort über die Karte im Fenster).
    Sie endet, sobald Assistant die Leitung schließt (close() oder App beendet), spätestens nach 3 Stunden."""
    proc = None

    @classmethod
    def active(cls):
        return cls.proc is not None and cls.proc.poll() is None and os.path.exists(ROOT_SOCK)

    @classmethod
    def cancel(cls):
        if cls.proc:
            try:
                cls.proc.terminate()
            except OSError:
                pass

    @classmethod
    def open(cls):
        if cls.active():
            return True
        if not os.path.exists(ROOTD) or not has('sudo'):
            return False
        if AUTH_UI['begin']:
            AUTH_UI['begin'](cls)
        try:
            return cls._open()
        finally:
            if AUTH_UI['end']:
                AUTH_UI['end'](cls)

    @classmethod
    def _open(cls):
        try:
            cls.proc = subprocess.Popen([SUDO, '-A', '-p', 'Passwort', ROOTD, str(os.getuid()), str(os.getpid())], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=askpass_env(),
                                        start_new_session=True, text=True, errors='replace')
        except OSError:
            return False
        for line in cls.proc.stdout:
            line = line.strip()
            if line == 'READY':
                return True
            if line and AUTH_UI['line'] and not any(n in line.lower() for n in AUTH_NOISE):
                AUTH_UI['line'](line)
        cls.proc.wait()
        cls.proc = None
        return False

    @classmethod
    def close(cls):
        if cls.proc:
            try:
                cls.proc.stdin.close()
                cls.proc.wait(timeout=10)
            except Exception:
                pass
            cls.proc = None


def sudo_shim(args):
    """„sudo“ in Installer-Skripten: läuft eine Root-Sitzung, ohne neue Abfrage dorthin, sonst normales sudo -A."""
    rest, i = list(args), 0
    fallback = False
    while i < len(rest) and rest[i].startswith('-'):
        a = rest[i]
        if a == '--':
            i += 1
            break
        if a in ('-p', '--prompt'):
            i += 2
            continue
        if a.startswith('--') or set(a[1:]) - set('EHnAS'):
            fallback = True
            break
        i += 1
    cmd = rest[i:]
    if not fallback and cmd and os.path.exists(ROOT_SOCK):
        code = rootd_exec(cmd, [0, 1, 2])
        if code is not None:
            return code
    os.execv(SUDO, [SUDO, '-A', *args])


CANCEL = [False]  # Abbrechen-Knopf der Fortschrittsseite


def run_live(cmd, timeout=7200, env=None, detach=False, killable=True):
    """Wie run(), gibt aber jede Ausgabezeile sofort an die Fortschrittsanzeige weiter.
    detach: ohne Terminal starten (sudo nimmt dann das Passwortfenster statt einer Terminal-Abfrage)."""
    lines = []

    def on(line):
        lines.append(line)
        if LINE_SINK[0]:
            LINE_SINK[0](line)
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True,
                             bufsize=1, env=env, start_new_session=detach, errors='replace')
    except FileNotFoundError:
        return 127, f'{cmd[0]} nicht gefunden'
    started = time.time()

    def watch():
        # Abbrechen-Knopf und Zeitlimit: Prozess (samt Kindern) beenden
        while p.poll() is None:
            if (killable and CANCEL[0]) or time.time() - started > timeout:
                try:
                    os.killpg(p.pid, 15) if detach else p.terminate()
                except OSError:
                    pass
                return
            time.sleep(0.3)
    threading.Thread(target=watch, daemon=True).start()
    for line in p.stdout:
        on(line.rstrip())
    code = p.wait()
    if killable and CANCEL[0]:
        return 130, 'Abgebrochen'
    if time.time() - started > timeout:
        return 124, 'Zeitüberschreitung'
    return code, '\n'.join(lines)


def read(path, default=''):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def has(cmd):
    return shutil.which(cmd) is not None


def rpm_ok(*names):
    return any(run(['rpm', '-q', n], 20)[0] == 0 for n in names)


_flatpaks = None


def flatpak_ok(app_id):
    global _flatpaks
    if _flatpaks is None:
        code, out = run(['flatpak', 'list', '--app', '--columns=application'], 30)
        _flatpaks = set(out.split()) if code == 0 else set()
    return app_id in _flatpaks


def gget(schema, key):
    code, out = run(['gsettings', 'get', schema, key], 10)
    return out.strip().strip("'") if code == 0 else None


def gset(schema, key, value):
    return run(['gsettings', 'set', schema, key, value], 10)[0] == 0


def is_laptop():
    if TEST:
        return True
    if glob.glob('/sys/class/power_supply/BAT*'):
        return True
    return read('/sys/class/dmi/id/chassis_type') in ('8', '9', '10', '14', '31', '32')


def open_url(url):
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except GLib.Error:
        subprocess.Popen(['xdg-open', url])


def start(cmd):
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


_PANELS = []


def settings_panel(*panels):
    """GNOME-Einstellungen genau bei der Seite öffnen. Die Namen wechseln je nach Version: zuerst einen
    Namen nehmen, den gnome-control-center --list kennt (sonst öffnet es nur die Startseite)."""
    if not _PANELS:
        code, out = run(['gnome-control-center', '--list'], 15)
        _PANELS.extend(w.split()[0] for w in out.splitlines() if w.strip() and code == 0)
    for p in panels:
        if (not _PANELS or p.split()[0] in _PANELS) and start(['gnome-control-center'] + p.split()):
            return
    start(['gnome-control-center'] + panels[0].split())


def find_terminal():
    return next((t for t in ('ptyxis', 'kgx', 'gnome-terminal') if has(t)), None)


def terminal(inner):
    """Befehle in einem Terminal-Fenster ausführen (für Installer, die selbst nach dem Passwort fragen)."""
    t = find_terminal()
    if not t:
        return False
    cmd = {'ptyxis': ['ptyxis', '--new-window', '--', 'bash', '-c', inner],
           'kgx': ['kgx', '--', 'bash', '-c', inner]}.get(t, ['gnome-terminal', '--', 'bash', '-c', inner])
    return start(cmd)


# ---------------------------------------------------------------- Stand (was erledigt oder übersprungen ist)

def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(st):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = STATE_FILE + '.neu'
    with open(tmp, 'w') as f:
        json.dump(st, f, indent=2, ensure_ascii=False)
    os.replace(tmp, STATE_FILE)


STATE = load_state()


def mark(key, value=True):
    STATE.setdefault('erledigt', {})[key] = value
    save_state(STATE)
    save_profile()


def marked(key):
    return STATE.get('erledigt', {}).get(key)


# ---------------------------------------------------------------- Profil (nur lokal; Sichern/Laden nur auf Wunsch)

def mount_units():
    """Alle rclone-Mount-Dienste (auch Tresor): (remote, Ordner, Dienstname, Unterordner, Ordner wie in der Datei)."""
    found = []
    import shlex
    for unit in sorted(glob.glob(os.path.join(HOME, '.config/systemd/user/*-mount.service'))):
        line = next((l.split('=', 1)[1] for l in read(unit).splitlines() if l.strip().startswith('ExecStart=')), '')
        try:
            words = shlex.split(line)
        except ValueError:
            continue
        if 'mount' not in words:
            continue
        # nach „mount“: erstes Wort mit „remote:“ ist die Quelle, das nächste Nicht-Option-Wort der Ordner
        rest = words[words.index('mount') + 1:]
        spec = next((w for w in rest if not w.startswith('-') and re.match(r'^[\w.+@ -]+:', w)), None)
        if not spec:
            continue
        after = rest[rest.index(spec) + 1:]
        raw = next((w for w in after if not w.startswith('-')), None)
        remote, sub = spec.split(':', 1)
        if not raw:
            continue
        path = raw.replace('%h', HOME).replace('${HOME}', HOME).replace('$HOME', HOME)
        if path.startswith('~'):
            path = HOME + path[1:]
        found.append((remote, path, os.path.basename(unit), sub.strip('/'), raw))
    return found


def cloud_dirs():
    """Eingebundene Clouds: Ordner, die ein rclone-Mount-Dienst des Assistant oder von früher bereitstellt."""
    return [(r, path, unit, sub) for r, path, unit, sub, _raw in mount_units() if r != 'tresor']


def old_cloud_profile():
    """Profil, das Assistant bis 1.0.46 in <Cloud>/Assistant/ abgelegt hat. Wird nur gelesen, nie angelegt."""
    for remote, path, unit, sub in cloud_dirs():
        p = os.path.join(path, 'Assistant', PROFILE_NAME)
        if os.path.ismount(path) and os.path.isfile(p):
            return p
    return None


def save_profile():
    """Der Stand liegt nur noch lokal (stand.json). Assistant legt in der Cloud nichts mehr an (Lia, 27.12.2026)."""
    return


def profile_data():
    return {'version': 1, 'gespeichert': time.strftime('%Y-%m-%d %H:%M'),
            'erledigt': STATE.get('erledigt', {}), 'wahl': STATE.get('wahl', {})}


def export_profile(path):
    """Nur auf Wunsch: Profil (ohne Passwörter) an einen selbst gewählten Ort speichern."""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(profile_data(), f, indent=2, ensure_ascii=False)


def import_profile(path, replace=True):
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    for k, v in data.get('wahl', {}).items():
        if replace:
            STATE.setdefault('wahl', {})[k] = v
        else:
            STATE.setdefault('wahl', {}).setdefault(k, v)
    save_state(STATE)


def load_profile():
    """Einmalig: Wahl aus dem alten Cloud-Profil lokal übernehmen. Der Ordner bleibt unangetastet."""
    if STATE.get('cloud-profil-uebernommen'):
        return False
    p = old_cloud_profile()
    if not p:
        return False
    try:
        import_profile(p, replace=False)
    except (OSError, ValueError):
        return False
    STATE['cloud-profil-uebernommen'] = True
    save_state(STATE)
    log(f'Altes Profil aus der Cloud lokal übernommen: {p}')
    return True


# ---------------------------------------------------------------- Eigene Apps von GitHub

_files = {}


def _fetch(url, effective=False):
    if has('curl'):
        args = ['curl', '-fsSL', '--connect-timeout', '10', '--max-time', '30', '-A', 'feder-assistant']
        if effective:
            args += ['-o', '/dev/null', '-w', '%{url_effective}']
        code, out = run(args + [url], 40)
        if code != 0:
            raise RuntimeError(out.strip()[-200:] or f'curl {code}')
        return out
    req = urllib.request.Request(url, headers={'User-Agent': 'feder-assistant'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.geturl() if effective else r.read().decode('utf-8', 'replace')


def main_commit(repo):
    """Neuester Commit auf main über git info/refs (kein API-Limit), sonst „main“."""
    try:
        req = urllib.request.Request(f'https://github.com/{repo}.git/info/refs?service=git-upload-pack',
                                     headers={'User-Agent': 'git/2.0 feder-assistant'})
        with urllib.request.urlopen(req, timeout=20) as r:
            m = re.search(rb'([0-9a-f]{40}) refs/heads/main\b', r.read())
        if m:
            return m.group(1).decode()
    except Exception as e:
        log(f'main-Commit {repo}: {e}')
    return 'main'


def net_ok(host='github.com'):
    """Kurz prüfen, ob es überhaupt Internet gibt (für eine richtige Meldung statt „nichts gefunden“)."""
    import socket
    try:
        socket.create_connection((host, 443), 6).close()
        return True
    except OSError:
        return False


def gh_files_ohne_api(repo, where):
    """Ohne GitHub-API (kein Limit von 60 pro Stunde): dist/versionen.json bzw. Release-Seite (wie Control 1.7.10)."""
    if where == 'dist':
        # raw.githubusercontent.com löst „main“ bis zu 5 Min. verzögert auf: über den Commit laden (wie Control 1.7.15)
        raw = f'https://raw.githubusercontent.com/{repo}/{main_commit(repo)}/dist/'
        names = json.loads(_fetch(raw + 'versionen.json')).get('dateien', [])
        return [(n, raw + urllib.parse.quote(n)) for n in names]
    final = _fetch(f'https://github.com/{repo}/releases/latest', effective=True).strip()
    tag = final.rsplit('/tag/', 1)[1] if '/tag/' in final else ''
    if not tag:
        return []
    html = _fetch(f'https://github.com/{repo}/releases/expanded_assets/{tag}')
    out = []
    for href in sorted(set(re.findall(r'href="(/' + re.escape(repo) + r'/releases/download/[^"]+)"', html))):
        out.append((urllib.parse.unquote(href.rsplit('/', 1)[1]), 'https://github.com' + href))
    return out


def gh_files(repo, where):
    """(Name, Download-URL) aus dist/ bzw. aus den Releases."""
    key = (repo, where)
    if key in _files:
        return _files[key]
    files = []
    try:
        files = gh_files_ohne_api(repo, where)
    except Exception as e:
        log(f'GitHub ohne API {repo}: {e}')
    if files:
        _files[key] = files
        return files
    try:
        if where == 'dist':
            url = f'https://api.github.com/repos/{repo}/contents/dist'
        else:
            url = f'https://api.github.com/repos/{repo}/releases?per_page=20'
        if has('curl'):  # curl probiert IPv4 und IPv6 parallel, hängt nicht an einer kaputten Verbindung
            code, out = run(['curl', '-fsSL', '--connect-timeout', '10', '--max-time', '30', '-H', 'Accept: application/vnd.github+json',
                             '-A', 'feder-assistant', url], 40)
            if code != 0:
                raise RuntimeError(out.strip()[-200:] or f'curl {code}')
            data = json.loads(out)
        else:
            req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'feder-assistant'})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.load(r)
        if where == 'dist':
            files = [(f['name'], f['download_url']) for f in data if f.get('type') == 'file']
        else:
            for rel in data:
                files += [(a['name'], a['browser_download_url']) for a in rel.get('assets', [])]
    except Exception as e:  # kein Netz, Limit …
        log(f'GitHub {repo}: {e}')
    if files:  # Fehlschläge nicht merken, beim nächsten Versuch neu fragen
        _files[key] = files
    return files


def ver_tuple(v):
    return tuple(int(x) for x in re.findall(r'\d+', v or '0'))


def newest(repo, where, pattern):
    best = None
    for name, url in gh_files(repo, where):
        m = re.search(pattern, name)
        if m and (best is None or ver_tuple(m.group(1)) > ver_tuple(best[0])):
            best = (m.group(1), name, url)
    return best


def download(url, name):
    """Datei laden, mit Zeitlimit, Wiederholung und Abbrechen. Wirft RuntimeError mit verständlichem Grund."""
    os.makedirs(CACHE, exist_ok=True)
    dest = os.path.join(CACHE, name)
    part = dest + '.teil'
    if has('curl'):
        code, out = run_live(['curl', '-fL', '--connect-timeout', '15', '--max-time', '600', '--retry', '2',
                              '--speed-limit', '1000', '--speed-time', '30', '-sS', '-o', part, url], 660, detach=True)
        if code == 130:
            raise RuntimeError('Abgebrochen')
        if code != 0:
            raise RuntimeError(f'Download von {name} hat nicht geklappt: ' + (out.strip().splitlines() or [f'Fehler {code}'])[-1][:120])
    else:
        req = urllib.request.Request(url, headers={'User-Agent': 'feder-assistant'})
        with urllib.request.urlopen(req, timeout=20) as r, open(part, 'wb') as f:
            shutil.copyfileobj(r, f)
    os.replace(part, dest)
    return dest


# ---------------------------------------------------------------- GNOME-Erweiterungen

def shell_version():
    code, out = run(['gnome-shell', '--version'], 10)
    m = re.search(r'(\d+)', out)
    return m.group(1) if m else None


def ext_installed(uuid):
    code, out = run(['gnome-extensions', 'info', uuid], 10)
    return code == 0


def ext_enabled(uuid):
    if TEST:
        return False
    # Sprachunabhängig: Liste der eingeschalteten Erweiterungen (die Info-Ausgabe ist übersetzt)
    code, out = run(['env', 'LC_ALL=C', 'gnome-extensions', 'list', '--enabled'], 10)
    return code == 0 and uuid in out.split() and not ext_error(uuid)


def ext_error(uuid):
    """Eingeschaltet, aber hängt (z. B. nach unsauberem Aus- und Einschalten): hilft nur Ab- und Anmelden."""
    if TEST:
        return False
    code, out = run(['env', 'LC_ALL=C', 'gnome-extensions', 'info', uuid], 10)
    return code == 0 and re.search(r'State:\s*ERROR', out) is not None


def ext_available(uuid):
    """Gibt es die Erweiterung für diese GNOME-Version?"""
    v = shell_version()
    if not v:
        return True
    try:
        url = 'https://extensions.gnome.org/extension-info/?' + urllib.parse.urlencode({'uuid': uuid, 'shell_version': v})
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'feder-assistant'}), timeout=15) as r:
            return bool(json.load(r).get('download_url'))
    except urllib.error.HTTPError as e:
        return False if e.code == 404 else None  # 404 = keine Fassung für diese GNOME-Version
    except Exception:
        return None  # keine Verbindung: sagt nichts darüber, ob sie passt


def ext_passt_nicht(uuid):
    """Nur „passt nicht“, wenn extensions.gnome.org das gesagt hat und sie nicht doch installiert ist."""
    if not marked('ext-passt-nicht:' + uuid):
        return False
    if ext_installed(uuid):
        mark('ext-passt-nicht:' + uuid, False)
        return False
    return True


def ext_precheck(uuid, name):
    """Vor dem Installieren: None = weiter, sonst (False, Meldung)."""
    if ext_installed(uuid):
        return None
    a = ext_available(uuid)
    if a is None:
        return False, 'Keine Verbindung zu extensions.gnome.org'
    if a is False:
        mark('ext-passt-nicht:' + uuid)
        return False, f'{name} passt nicht zu deiner GNOME-Version'
    mark('ext-passt-nicht:' + uuid, False)
    return None


def ext_install(uuid):
    """Über GNOME selbst installieren: GNOME fragt einmal nach, danach läuft sie sofort, ohne Neuanmeldung.
    Klappt der Weg über GNOME nicht, wird die Erweiterung direkt von extensions.gnome.org geladen."""
    if ext_installed(uuid):
        # schon da: nur einschalten, nie neu installieren
        if ext_error(uuid):
            return False, 'Die Erweiterung hängt. Bitte einmal ab- und wieder anmelden.'
        run(['gnome-extensions', 'enable', uuid], 10)
        return (True, '') if ext_enabled(uuid) else (False, 'ließ sich nicht einschalten, bitte einmal ab- und wieder anmelden')
    # Direkt bei GNOME Shell fragen (der Zwischendienst org.gnome.Shell.Extensions beendet sich manchmal mittendrin)
    out = ''
    for dest, path in (('org.gnome.Shell', '/org/gnome/Shell'),
                       ('org.gnome.Shell.Extensions', '/org/gnome/Shell/Extensions')):
        code, out = run(['gdbus', 'call', '--session', '--timeout', '300', '--dest', dest,
                         '--object-path', path,
                         '--method', 'org.gnome.Shell.Extensions.InstallRemoteExtension', uuid], 320)
        if 'successful' in out or 'cancelled' in out or ext_enabled(uuid):
            break
    if 'cancelled' in out:
        return False, 'abgebrochen'
    # Oft ist sie trotz Fehlermeldung schon installiert: kurz nachsehen
    for _ in range(8):
        if 'successful' in out or ext_installed(uuid):
            run(['gnome-extensions', 'enable', uuid], 10)
            if ext_enabled(uuid):
                return True, ''
        time.sleep(1)
    log(f'Erweiterung {uuid} über GNOME: {out.strip()[:200]}')
    # Ausweg: Zip passend zur GNOME-Version laden und installieren
    ver = shell_version()
    if not ver:
        return False, out.strip()
    url = f'https://extensions.gnome.org/download-extension/{uuid}.shell-extension.zip?shell_version={ver}'
    try:
        z = download(url, f'{uuid}.zip')
    except Exception as e:
        return False, str(e)
    code, out2 = run(['gnome-extensions', 'install', '--force', z], 60)
    if code != 0:
        return False, out2.strip()[-200:]
    run(['gnome-extensions', 'enable', uuid], 10)
    if ext_enabled(uuid):
        return True, ''
    mark('ext-neu-anmelden:' + uuid)
    return True, 'installiert, wird nach dem nächsten Abmelden und Anmelden aktiv'


# ---------------------------------------------------------------- rclone

def rclone_remotes():
    if not has('rclone'):
        return {}
    code, out = run(['rclone', 'config', 'dump'], 20)
    try:
        return json.loads(out) if code == 0 else {}
    except ValueError:
        return {}


# ---------------------------------------------------------------- Mauszeiger (liegen dem Assistant bei)

ZEIGER_DIR = os.path.join(HOME, '.local', 'share', 'feder-assistant', 'zeiger')
ZEIGER_MERK = os.path.join(HOME, '.config', 'feder-zeiger-vorher')


def cursor_installed(theme):
    return os.path.isdir(os.path.join(HOME, '.local/share/icons', theme, 'cursors'))


CURSOR_SIZES = [('Klein', 24), ('Mittel', 36), ('Groß', 48), ('Sehr groß', 60), ('Riesig', 72), ('Maximal', 96)]  # alle vier Themen haben 72 und 96 scharf
DEFAULT_CURSOR_SIZE = 48


def cursor_size_user_set():
    """True, wenn die Zeigergröße schon jemand gesetzt hat (Wert steht in dconf)."""
    code, out = run(['dconf', 'read', '/org/gnome/desktop/interface/cursor-size'], 10)
    return code == 0 and out.strip() != ''


def cursor_size_now():
    try:
        return int(gget('org.gnome.desktop.interface', 'cursor-size') or 24)
    except ValueError:
        return 24


def cursor_set_size(size):
    gset('org.gnome.desktop.interface', 'cursor-size', str(int(size)))


def cursor_activate(theme, archive=None, size=None):
    """Thema nach ~/.local/share/icons entpacken (falls nötig) und einschalten. Merkt den vorherigen Zeiger.
    size: gewählte Größe; ohne Angabe nur dann Standard 48, wenn noch niemand eine Größe gesetzt hat."""
    now = gget('org.gnome.desktop.interface', 'cursor-theme') or 'Adwaita'
    if now not in [c[1] for c in CURSORS]:
        os.makedirs(os.path.dirname(ZEIGER_MERK), exist_ok=True)
        with open(ZEIGER_MERK, 'w') as f:
            f.write(now + '\n')
    icons = os.path.join(HOME, '.local/share/icons')
    os.makedirs(icons, exist_ok=True)
    archive = archive or os.path.join(ZEIGER_DIR, theme + '.tar.gz')
    if os.path.exists(archive):
        shutil.rmtree(os.path.join(icons, theme), ignore_errors=True)
        with tarfile.open(archive) as t:
            t.extractall(icons, filter='data')
    if not cursor_installed(theme):
        return False
    gset('org.gnome.desktop.interface', 'cursor-theme', f"'{theme}'")
    if size:
        cursor_set_size(size)
    elif not cursor_size_user_set():
        cursor_set_size(DEFAULT_CURSOR_SIZE)
    STATE['zeiger-fassung'] = ZEIGER_FASSUNG
    STATE.setdefault('wahl', {})['mauszeiger'] = theme
    save_state(STATE)
    save_profile()
    return True


def cursor_from_file(path):
    """Heruntergeladenes Mauszeiger-Archiv (gnome-look) einbinden. Gibt den Themennamen zurück."""
    icons = os.path.join(HOME, '.local/share/icons')
    tmp = tempfile.mkdtemp(prefix='zeiger-', dir=CACHE if os.path.isdir(CACHE) else None)
    try:
        if path.endswith('.zip'):
            import zipfile
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if n.startswith('/') or '..' in n.split('/'):
                        raise ValueError('ungültiges Archiv')
                z.extractall(tmp)
        else:
            with tarfile.open(path) as t:
                t.extractall(tmp, filter='data')
        themes = [os.path.dirname(c) for c in glob.glob(os.path.join(tmp, '**', 'cursors'), recursive=True)
                  if os.path.isdir(c)]
        if not themes:
            return None
        os.makedirs(icons, exist_ok=True)
        name = None
        for d in themes:
            n = os.path.basename(d)
            shutil.rmtree(os.path.join(icons, n), ignore_errors=True)
            shutil.copytree(d, os.path.join(icons, n), symlinks=True)
            name = name or n
        now = gget('org.gnome.desktop.interface', 'cursor-theme') or 'Adwaita'
        if not os.path.exists(ZEIGER_MERK) and now not in [c[1] for c in CURSORS]:
            with open(ZEIGER_MERK, 'w') as f:
                f.write(now + '\n')
        gset('org.gnome.desktop.interface', 'cursor-theme', f"'{name}'")
        STATE.setdefault('wahl', {})['mauszeiger'] = name
        save_state(STATE)
        return name
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
