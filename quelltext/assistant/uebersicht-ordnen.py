#!/usr/bin/env python3
"""App-Übersicht ordnen (Feder): häufig Genutztes vorn, Seltenes in Ordnern.

  python3 uebersicht-ordnen.py            ordnen (alte Ordnung wird vorher gesichert)
  python3 uebersicht-ordnen.py --zurueck  alte Ordnung wiederherstellen
  python3 uebersicht-ordnen.py --pruefen  Ausgabe 'ok' oder 'offen'

Fehlende Apps werden übersprungen, die Lücken rücken auf. Apps, die hier nicht
vorkommen, bleiben erhalten (GNOME hängt sie hinten an). Das Dock bleibt, wie es ist.
"""
import json
import os
import subprocess
import sys

HOME = os.path.expanduser('~')
STATE_DIR = os.path.join(HOME, '.local/state/feder-assistant')
BACKUP = os.path.join(STATE_DIR, 'uebersicht-ordnung-vorher.json')
MARK = os.path.join(STATE_DIR, 'uebersicht-ordnung')
FASSUNG = '1'
FOLDERS = '/org/gnome/desktop/app-folders/'

# (Name in der Übersicht, mögliche Kennungen) — gesucht wird nach Kennung, dann nach Name
FREIZEIT = [
    ('Netflix', ['feder-web-netflix']),
    ('YouTube', ['feder-web-youtube']),
    ('Prime Video', ['feder-web-prime', 'feder-web-primevideo']),
    ('Crunchyroll', ['feder-web-crunchyroll']),
    ('Steam', ['com.valvesoftware.Steam', 'steam']),
    ('PS5 Remote Play', ['io.github.streetpea.Chiaki4deck', 'chiaki']),
    ('Discord', ['com.discordapp.Discord', 'discord']),
    ('Pen&Paper', []),
]
ALLTAG = [
    ('Bitwarden', ['com.bitwarden.desktop', 'bitwarden']),
    ('Tresor', ['io.github.lianehpixel.FederTresor', 'feder-tresor']),
    ('Google Maps', ['feder-web-maps', 'feder-web-googlemaps']),
    ('Capture', ['io.github.lianehpixel.FederCapture', 'feder-capture']),
    ('Taschenrechner', ['org.gnome.Calculator']),
]
TOOLS = [
    ('Printer', ['io.github.lianehpixel.FederPrinter', 'feder-printer']),
    ('Editor', ['io.github.lianehpixel.FederEditor', 'feder-editor']),
    ('Brave', ['com.brave.Browser', 'brave-browser']),
    ('Terminal', ['org.gnome.Ptyxis', 'org.gnome.Terminal', 'org.gnome.Console']),
]
SYSTEM = [
    ('Assistant', ['io.github.lianehpixel.FederAssistant']),
    ('Control', ['io.github.lianehpixel.FederControl']),
    ('FaceID', ['io.github.lianehpixel.FaceID']),
]
TOOLS_ID = 'feder-tools'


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
        if n.strip().lower() == name.lower():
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


def arrange():
    if not gget('org.gnome.shell', 'app-picker-layout'):
        print('GNOME Shell nicht gefunden, nichts geändert.')
        return 1
    apps = installed_apps()
    backup()
    fl = folders()
    children = strlist(gget('org.gnome.desktop.app-folders', 'folder-children'))

    def pick(lst):
        found = []
        for name, ids in lst:
            aid = find(apps, name, ids)
            if aid and aid not in found:
                found.append(aid)
        return found
    tools = pick(TOOLS)
    system_add = pick(SYSTEM)

    # Ordner Tools anlegen bzw. ergänzen
    tid = find_folder(fl, TOOLS_ID, 'Tools')
    if not tid:
        tid = TOOLS_ID
        children.append(tid)
        gset('org.gnome.desktop.app-folders', 'folder-children', gv_list(children))
        gset('org.gnome.desktop.app-folders.folder', 'name', "'Tools'", folder_path(tid))
        fl[tid] = ('Tools', [])
    sid = find_folder(fl, 'System')
    gid = find_folder(fl, 'Gnome')
    targets = {tid: tools}
    if sid:
        targets[sid] = system_add
    moved = set(tools) | (set(system_add) if sid else set())
    for fid, (_n, fapps) in fl.items():
        p = folder_path(fid)
        new = [a for a in fapps if a not in moved or a in targets.get(fid, [])]
        for a in targets.get(fid, []):
            if a not in new:
                new.append(a)
        if new != fapps:
            gset('org.gnome.desktop.app-folders.folder', 'apps', gv_list(new), p)
        cats = strlist(gget('org.gnome.desktop.app-folders.folder', 'categories', p))
        if cats:  # Ordner nach Kategorie: verschobene Apps dort ausschließen
            ex = strlist(gget('org.gnome.desktop.app-folders.folder', 'excluded-apps', p))
            add = [a for a in moved if a not in targets.get(fid, []) and a not in ex]
            if add:
                gset('org.gnome.desktop.app-folders.folder', 'excluded-apps', gv_list(ex + add), p)

    # Seite 1: Freizeit, dann Alltag, dann die Ordner
    in_folder = set()
    for fid, (_n, fapps) in folders().items():
        in_folder |= set(fapps)
    order = [a for a in pick(FREIZEIT) + pick(ALLTAG) if a not in in_folder]
    order += [f for f in (tid, sid, gid) if f]
    page = ', '.join(f"'{i}': <{{'position': <{n}>}}>" for n, i in enumerate(order))
    gset('org.gnome.shell', 'app-picker-layout', f'[{{{page}}}]')
    with open(MARK, 'w') as f:
        f.write(FASSUNG + '\n')
    print(f'Geordnet: {len(order)} Plätze auf Seite 1, {len(tools)} Apps in Tools.')
    return 0


def restore():
    try:
        data = json.load(open(BACKUP, encoding='utf-8'))
    except (OSError, ValueError):
        print('Keine gesicherte Ordnung gefunden.')
        return 1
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
