import configparser, glob, json, os, shutil, sys

HOME = os.path.expanduser("~")
DATA = os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share"
THEME = DATA + "/icons/hicolor"
STATE = DATA + "/feder-symbole"
OLD_STATE = DATA + "/lia-symbole"  # frühere Fassung des Skripts
MANIFEST = STATE + "/installiert.json"

# Symbol: (Anzeigename, bekannte Programm-Kennungen, Namen als Ersatzsuche)
APPS = {
    "Audioplayer": ("Audioplayer", ["org.gnome.Decibels"], ["Audio-Player", "Audioplayer", "Audio Player"]),
    "Bildbetrachter": ("Bildbetrachter", ["org.gnome.Loupe", "org.gnome.eog"], ["Bildbetrachter", "Image Viewer"]),
    "chiaki-ng": ("chiaki-ng", ["io.github.streetpea.Chiaki4deck", "chiaki-ng", "chiaking", "chiaki"], ["chiaki-ng", "chiaki"]),
    "Festplattenbelegung": ("Festplattenbelegung", ["org.gnome.baobab"], ["Festplattenbelegung", "Festplattenbelegungsanalyse", "Disk Usage Analyzer"]),
    "Hauptmenue": ("Hauptmenü", ["alacarte"], ["Hauptmenü", "Main Menu"]),
    "Hilfe": ("Hilfe", ["org.gnome.Yelp", "yelp"], ["Hilfe", "Help"]),
    "Kamera": ("Kamera", ["org.gnome.Snapshot"], ["Kamera", "Camera"]),
    "Karten": ("Karten", ["org.gnome.Maps"], ["Karten", "Maps"]),
    "Laufwerke": ("Laufwerke", ["org.gnome.DiskUtility"], ["Laufwerke", "Disks"]),
    "Wetter": ("Wetter", ["org.gnome.Weather"], ["Wetter", "Weather"]),
    "Zeichen": ("Zeichen", ["org.gnome.Characters"], ["Zeichen", "Characters"]),
    "Videowiedergabe": ("Videowiedergabe", ["org.gnome.Showtime", "org.gnome.Totem"], ["Videowiedergabe", "Video Player", "Videos"]),
    "Verbindungen": ("Verbindungen", ["org.gnome.Connections"], ["Verbindungen", "Connections"]),
    "Software": ("Software", ["org.gnome.Software"], ["Software"]),
    "Systemueberwachung": ("Systemüberwachung", ["org.gnome.SystemMonitor", "gnome-system-monitor"], ["Systemüberwachung", "System Monitor"]),
    "Erweiterungen": ("Extension Manager", ["com.mattjakeman.ExtensionManager"], ["Extension Manager", "Erweiterungsverwaltung"]),
}


def desktop_entries():
    dirs = [DATA + "/applications", DATA + "/flatpak/exports/share/applications"]
    dirs += [d + "/applications" for d in os.environ.get("XDG_DATA_DIRS", "").split(":") if d]
    dirs += ["/var/lib/flatpak/exports/share/applications", "/usr/local/share/applications", "/usr/share/applications"]
    result = []
    for d in dict.fromkeys(os.path.normpath(d) for d in dirs):
        for path in sorted(glob.glob(d + "/*.desktop")):
            parser = configparser.RawConfigParser(strict=False, interpolation=None, delimiters=("=",))
            parser.optionxform = str
            try:
                parser.read(path, encoding="utf-8")
                entry = parser["Desktop Entry"]
            except (KeyError, OSError, UnicodeError, configparser.Error):
                continue
            result.append((os.path.basename(path)[:-8], {entry.get("Name"), entry.get("Name[de]")}, entry.get("Icon"), path))
    return result


def with_icon(lines, picture):
    result, main = [], False
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if main and (key == "Icon" or key.startswith("Icon[")):
            continue
        result.append(line)
        if line.startswith("["):
            main = line.strip() == "[Desktop Entry]"
            if main:
                result.append("Icon=" + picture)
    return result


def undo(state=STATE):
    manifest = state + "/installiert.json"
    if state == STATE and os.path.exists(OLD_STATE + "/installiert.json"):
        undo(OLD_STATE)
    if not os.path.exists(manifest):
        return False
    with open(manifest, encoding="utf-8") as f:
        items = json.load(f)
    for item in reversed(items):
        if os.path.exists(item["file"]):
            os.remove(item["file"])
        if item["backup"] and os.path.exists(item["backup"]):
            shutil.move(item["backup"], item["file"])
    shutil.rmtree(state)
    return True


def refresh():
    if os.path.isdir(THEME):
        os.utime(THEME)
        cache = THEME + "/icon-theme.cache"
        if os.path.exists(cache):  # GTK legt ihn bei Bedarf neu an
            os.remove(cache)


def install(source):
    undo()
    entries = desktop_entries()
    items, missing = [], []
    os.makedirs(STATE + "/vorher", exist_ok=True)

    def claim(target):
        backup = None
        if os.path.lexists(target):
            backup = "%s/vorher/%d" % (STATE, len(items))
            shutil.move(target, backup)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        items.append({"file": target, "backup": backup})
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(items, f)

    for key, (title, ids, names) in APPS.items():
        hits = [e for e in entries if e[0].lower() in [i.lower() for i in ids]]
        if not hits:
            hits = [e for e in entries if e[1] & set(names)]
        if not hits:
            missing.append(title)
            continue
        for icon in sorted({e[2] for e in hits if e[2] and not e[2].startswith("/")}):
            for name in os.listdir(source + "/" + key):
                size, ext = os.path.splitext(name)
                folder = size if size == "scalable" else size + "x" + size
                target = "%s/%s/apps/%s%s" % (THEME, folder, icon, ext)
                claim(target)
                shutil.copyfile(source + "/" + key + "/" + name, target)
        # Zusätzlich fest im Starter eintragen: gilt sofort und auch bei fremden Symbolthemen
        picture = STATE + "/" + key + ".svg"
        shutil.copyfile(source + "/" + key + "/scalable.svg", picture)
        done = set()
        for app_id, _, _, path in hits:
            if app_id in done:
                continue
            done.add(app_id)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            target = DATA + "/applications/" + app_id + ".desktop"
            claim(target)
            with open(target, "w", encoding="utf-8") as f:
                f.write("\n".join(with_icon(lines, picture)) + "\n")
        print("  ✓ " + title)
    print("\n%d von %d Programmen haben ihr neues Symbol." % (len(APPS) - len(missing), len(APPS)))
    if missing:
        print("Nicht gefunden: " + ", ".join(missing))


if sys.argv[2:] == ["--zurueck"]:
    print("Die alten Symbole sind wieder da." if undo() else "Es war nichts installiert.")
else:
    install(sys.argv[1])
refresh()
print("Falls du noch alte Symbole siehst: einmal abmelden und wieder anmelden.")
