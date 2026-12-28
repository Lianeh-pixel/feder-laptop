#!/usr/bin/env python3
"""App-Übersicht ordnen (Feder): Seite 1 Alltag, Seite 2 gelegentlich, Ordner nur für GNOME-Apps.

  python3 uebersicht-ordnen.py            ordnen (alte Ordnung wird vorher gesichert)
  python3 uebersicht-ordnen.py --zurueck  alte Ordnung wiederherstellen
  python3 uebersicht-ordnen.py --pruefen  Ausgabe 'ok' oder 'offen'

Fehlende Apps werden übersprungen, die Lücken rücken auf. Apps, die hier nicht
vorkommen, bleiben erhalten (GNOME hängt sie hinten an). Das Dock bleibt, wie es ist.
"""
import json
import warnings
import os
import subprocess
import sys

warnings.filterwarnings("ignore", category=DeprecationWarning)

HOME = os.path.expanduser('~')
STATE_DIR = os.path.join(HOME, '.local/state/feder-assistant')
BACKUP = os.path.join(STATE_DIR, 'uebersicht-ordnung-vorher.json')
MARK = os.path.join(STATE_DIR, 'uebersicht-ordnung')
FASSUNG = '3'
FOLDERS = '/org/gnome/desktop/app-folders/'

# (Name in der Übersicht, mögliche Kennungen) — gesucht wird nach Kennung, dann nach Name
ALLTAG = [
    ('Netflix', ['feder-web-netflix']),
    ('YouTube', ['feder-web-youtube']),
    ('Prime Video', ['feder-web-prime', 'feder-web-primevideo']),
    ('Crunchyroll', ['feder-web-crunchyroll']),
    ('Steam', ['com.valvesoftware.Steam', 'steam']),
    ('PS5 Remote Play', ['io.github.streetpea.Chiaki4deck', 'chiaki']),
    ('Discord', ['com.discordapp.Discord', 'discord']),
    ('Pen&Paper', []),
    ('Bitwarden', ['com.bitwarden.desktop', 'bitwarden']),
    ('Tresor', ['io.github.lianehpixel.FederTresor', 'feder-tresor']),
    ('Google Maps', ['feder-web-maps', 'feder-web-googlemaps']),
    ('Taschenrechner', ['org.gnome.Calculator']),
]
GELEGENTLICH = [
    ('Control', ['io.github.lianehpixel.FederControl']),
    ('Assistant', ['io.github.lianehpixel.FederAssistant']),
    ('FaceID', ['io.github.lianehpixel.FaceID']),
    ('Capture', ['io.github.lianehpixel.FederCapture', 'feder-capture']),
    ('Brave', ['com.brave.Browser', 'brave-browser']),
    ('Printer', ['io.github.lianehpixel.FederPrinter', 'feder-printer']),
    ('Editor', ['io.github.lianehpixel.FederEditor', 'feder-editor']),
    ('Terminal', ['org.gnome.Ptyxis', 'org.gnome.Terminal', 'org.gnome.Console']),
]
# GNOME-Apps für Formate (Videos, Bilder, Musik …) → Ordner „Gnome“, übrige GNOME-Apps → Ordner „System“
FORMAT_CATS = {'AudioVideo', 'Audio', 'Video', 'Graphics', 'Photography', 'Viewer', 'Office', 'TextEditor', 'Player'}
GNOME_EXTRA = {'yelp', 'nm-connection-editor', 'org.freedesktop.MalcontentControl', 'simple-scan',
               'org.fedoraproject.MediaWriter', 'gnome-system-monitor', 'org.freedesktop.GnomeAbrt', 'gnome-abrt',
               'system-config-printer', 'org.freedesktop.Piper', 'firewall-config', 'setroubleshoot',
               'org.gnome.Extensions', 'com.mattjakeman.ExtensionManager', 'ca.desrt.dconf-editor'}
OLD_FOLDERS = ('feder-tools', 'Tools')
PAGE = 16  # Plätze, die auf eine Seite sicher passen
# kurze Namen, damit sie in der Übersicht nicht abgeschnitten werden
KURZ = {'PS5 Remote Play': 'PS5', 'Google Maps': 'Maps', 'Taschenrechner': 'Rechner'}
KURZ_STAND = os.path.join(STATE_DIR, 'kurznamen.json')
USER_APPS = os.path.join(HOME, '.local/share/applications')


def run(cmd, inp=None):
    p = subprocess.run(cmd, capture_output=True, text=True, input=inp)
    return p.returncode, p.stdout


def gget(schema, key, path=None):
    s = f'{schema}:{path}' if path else schema
    code, out = run(['gsettings', 'get', s, key])
    return out.strip() if code == 0 else ''


def gset(schema, key, value, path=None):
    s = f'{schema}:{path}' if path else schema
    return run(['gsettings', 'set', s, key, value])[0] == 0


def strlist(txt):
    """GVariant-Textliste wie ['a', 'b'] oder @as [] in Python-Liste."""
    txt = txt.strip()
    if txt.startswith('@as'):
        txt = txt[3:].strip()
    try:
        import ast
        return list(ast.literal_eval(txt)) if txt else []
    except (ValueError, SyntaxError):
        return []


def gv_list(items):
    return '[' + ', '.join("'" + i.replace("'", "\\'") + "'" for i in items) + ']'


def installed_apps():
    """Kennung (xy.desktop) -> sichtbarer Name, nur Apps, die in der Übersicht erscheinen."""
    import gi
    gi.require_version('Gio', '2.0')
    from gi.repository import Gio
    apps = {}
    for a in Gio.AppInfo.get_all():
        if a.should_show() and a.get_id():
            apps[a.get_id()] = a.get_display_name() or a.get_name() or ''
    return apps


def find(apps, name, ids):
    for want in ids:  # Kennung genau, dann als Teil (Web-Apps über Flatpak-Brave haben Vorsilben)
        for aid in apps:
            if aid[:-8] == want:
                return aid
        for aid in apps:
            if want.lower() in aid.lower():
                return aid
    for aid, n in apps.items():
        if n.strip().lower() in (name.lower(), KURZ.get(name, '').lower()):
            return aid
    for aid, n in apps.items():
        if n.strip().lower().startswith(name.lower()):
            return aid
    return None


def folder_path(fid):
    return f'{FOLDERS}folders/{fid}/'


def folders():
    """Ordner-ID -> (Name, Apps)."""
    out = {}
    for fid in strlist(gget('org.gnome.desktop.app-folders', 'folder-children')):
        p = folder_path(fid)
        name = gget('org.gnome.desktop.app-folders.folder', 'name', p).strip("'")
        out[fid] = (name, strlist(gget('org.gnome.desktop.app-folders.folder', 'apps', p)))
    return out


def find_folder(fl, *names):
    for fid, (n, _a) in fl.items():
        if fid in names or n.lower() in [x.lower() for x in names]:
            return fid
    return None


def backup():
    if os.path.exists(BACKUP):
        return  # die allererste Ordnung bleibt gesichert
    os.makedirs(STATE_DIR, exist_ok=True)
    code, dump = run(['dconf', 'dump', FOLDERS])
    data = {'layout': gget('org.gnome.shell', 'app-picker-layout'), 'folders': dump if code == 0 else ''}
    with open(BACKUP, 'w', encoding='utf-8') as f:
        json.dump(data, f)


def is_gnome(aid):
    base = aid[:-8] if aid.endswith('.desktop') else aid
    return base.startswith('org.gnome.') or base.startswith('gnome-') or base in GNOME_EXTRA


def app_categories(aid):
    import gi
    gi.require_version('Gio', '2.0')
    from gi.repository import Gio
    try:
        info = Gio.DesktopAppInfo.new(aid)
    except TypeError:
        info = None
    return set((info.get_categories() or '').strip(';').split(';')) if info else set()


def ensure_folder(fl, children, name):
    fid = find_folder(fl, name)
    if fid:
        return fid
    fid = 'feder-' + name.lower()
    children.append(fid)
    gset('org.gnome.desktop.app-folders.folder', 'name', f"'{name}'", folder_path(fid))
    fl[fid] = (name, [])
    return fid


def app_file(aid):
    import gi
    gi.require_version('Gio', '2.0')
    from gi.repository import Gio
    try:
        info = Gio.DesktopAppInfo.new(aid)
    except TypeError:
        return None
    return info.get_filename() if info else None


def shorten(aid, short):
    """Sichtbaren Namen kürzen. Liegt der Starter nicht im eigenen Ordner, entsteht dort eine Kopie
    mit derselben Kennung: sie ersetzt das Original (keine doppelte App) und übersteht App-Updates."""
    src = app_file(aid)
    if not src:
        return
    dst = os.path.join(USER_APPS, aid)
    try:
        stand = json.load(open(KURZ_STAND, encoding='utf-8'))
    except (OSError, ValueError):
        stand = {}
    lines = open(src, encoding='utf-8').read().splitlines()
    main, old, new = False, [], []
    for line in lines:
        if line.startswith('['):
            main = line.strip() == '[Desktop Entry]'
            new.append(line)
            if main:
                new.append('Name=' + short)
            continue
        key = line.split('=', 1)[0].strip()
        if main and (key == 'Name' or key.startswith('Name[')):
            old.append(line)
            continue
        new.append(line)
    if aid not in stand:
        stand[aid] = {'kopie': os.path.abspath(src) != os.path.abspath(dst), 'namen': old}
    os.makedirs(USER_APPS, exist_ok=True)
    with open(dst, 'w', encoding='utf-8') as f:
        f.write('\n'.join(new) + '\n')
    os.makedirs(STATE_DIR, exist_ok=True)
    json.dump(stand, open(KURZ_STAND, 'w', encoding='utf-8'))


def unshorten():
    try:
        stand = json.load(open(KURZ_STAND, encoding='utf-8'))
    except (OSError, ValueError):
        return
    for aid, info in stand.items():
        f = os.path.join(USER_APPS, aid)
        if not os.path.exists(f):
            continue
        if info.get('kopie'):
            os.remove(f)
            continue
        out, main = [], False
        for line in open(f, encoding='utf-8').read().splitlines():
            if line.startswith('['):
                main = line.strip() == '[Desktop Entry]'
                out.append(line)
                if main:
                    out += info.get('namen', [])
                continue
            key = line.split('=', 1)[0].strip()
            if main and (key == 'Name' or key.startswith('Name[')):
                continue
            out.append(line)
        open(f, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    os.remove(KURZ_STAND)


def arrange():
    if not gget('org.gnome.shell', 'app-picker-layout'):
        print('GNOME Shell nicht gefunden, nichts geändert.')
        return 1
    apps = installed_apps()
    backup()
    fl = folders()
    children = strlist(gget('org.gnome.desktop.app-folders', 'folder-children'))
    favs = set(strlist(gget('org.gnome.shell', 'favorite-apps')))

    def pick(lst):
        found = []
        for name, ids in lst:
            aid = find(apps, name, ids)
            if aid and aid not in found:
                found.append(aid)
        return found
    alltag = pick(ALLTAG)
    gelegentlich = pick(GELEGENTLICH)
    for name, ids in ALLTAG + GELEGENTLICH:
        aid = find(apps, name, ids)
        if aid and name in KURZ and apps[aid] != KURZ[name]:
            shorten(aid, KURZ[name])
            apps[aid] = KURZ[name]
    fixed = set(alltag) | set(gelegentlich)

    # alte Ordner wie „Tools“ auflösen
    for fid in [f for f in fl if f in OLD_FOLDERS or fl[f][0] in OLD_FOLDERS]:
        children.remove(fid) if fid in children else None
        run(['dconf', 'reset', '-f', folder_path(fid)])
        del fl[fid]
    gset('org.gnome.desktop.app-folders', 'folder-children', gv_list(children))

    sid = ensure_folder(fl, children, 'System')
    gid = ensure_folder(fl, children, 'Gnome')
    gset('org.gnome.desktop.app-folders', 'folder-children', gv_list(children))

    # Ordner enthalten nur GNOME-Apps; GNOME-Apps ohne Ordner kommen nach System bzw. Gnome
    in_folder = set()
    for _f, (_n, fa) in fl.items():
        in_folder |= set(fa)
    rest_gnome = [a for a in apps if is_gnome(a) and a not in fixed and a not in favs and a not in in_folder]
    add = {sid: [], gid: []}
    for a in sorted(rest_gnome, key=lambda x: apps[x].lower()):
        add[gid if app_categories(a) & FORMAT_CATS else sid].append(a)
    for fid, (_n, fapps) in list(fl.items()):
        p = folder_path(fid)
        new = [a for a in fapps if is_gnome(a) and a not in fixed] + [a for a in add.get(fid, []) if a not in fapps]
        if new != fapps:
            gset('org.gnome.desktop.app-folders.folder', 'apps', gv_list(new), p)
        cats = set(strlist(gget('org.gnome.desktop.app-folders.folder', 'categories', p)))
        if cats:  # Ordner nach Kategorie: eigene und fest platzierte Apps dort ausschließen
            ex = strlist(gget('org.gnome.desktop.app-folders.folder', 'excluded-apps', p))
            out = [a for a in apps if a not in ex and (not is_gnome(a) or a in fixed) and app_categories(a) & cats]
            if out:
                gset('org.gnome.desktop.app-folders.folder', 'excluded-apps', gv_list(ex + out), p)
        fl[fid] = (_n, new)

    # Seite 1 Alltag, Seite 2 Gelegentliches + alle übrigen eigenen Apps, dazu die beiden Ordner
    in_folder = set()
    for _f, (_n, fa) in fl.items():
        in_folder |= set(fa)
    page1 = [a for a in alltag if a not in favs]
    others = sorted((a for a in apps if a not in fixed and a not in favs and a not in in_folder and not is_gnome(a)),
                    key=lambda x: apps[x].lower())
    page2 = [a for a in gelegentlich if a not in favs] + others
    folders_ = [f for f in (sid, gid) if f]
    pages = [page1]
    if len(page2) + len(folders_) <= PAGE:
        pages.append(page2 + folders_)
    else:
        pages += [page2, folders_]
    # restliche Ordner (z. B. eigene von früher) ans Ende
    extra = [f for f in children if f not in folders_]
    pages[-1] += extra

    def page_txt(items):
        return '{' + ', '.join(f"'{i}': <{{'position': <{n}>}}>" for n, i in enumerate(items)) + '}'
    gset('org.gnome.shell', 'app-picker-layout', '[' + ', '.join(page_txt(p) for p in pages if p) + ']')
    with open(MARK, 'w') as f:
        f.write(FASSUNG + '\n')
    print(f'Geordnet: Seite 1 {len(page1)} Apps, Seite 2 {len(page2)} Apps, Ordner System und Gnome.')
    return 0


def restore():
    try:
        data = json.load(open(BACKUP, encoding='utf-8'))
    except (OSError, ValueError):
        print('Keine gesicherte Ordnung gefunden.')
        return 1
    unshorten()
    run(['dconf', 'reset', '-f', FOLDERS])
    if data.get('folders'):
        run(['dconf', 'load', FOLDERS], data['folders'])
    if data.get('layout'):
        gset('org.gnome.shell', 'app-picker-layout', data['layout'])
    else:
        run(['gsettings', 'reset', 'org.gnome.shell', 'app-picker-layout'])
    for f in (BACKUP, MARK):
        try:
            os.remove(f)
        except OSError:
            pass
    print('Alte Ordnung ist wieder da.')
    return 0


def check():
    try:
        return 'ok' if open(MARK).read().strip() == FASSUNG else 'offen'
    except OSError:
        return 'offen'


if __name__ == '__main__':
    if '--zurueck' in sys.argv:
        sys.exit(restore())
    if '--pruefen' in sys.argv:
        print(check())
        sys.exit(0)
    sys.exit(arrange())
