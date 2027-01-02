import configparser, glob, json, os, shutil, subprocess, sys, time

HOME = os.path.expanduser("~")
DATA = os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share"
THEME = "Lia-Symbole"  # eigenes Symbolthema, erbt alles Übrige vom bisher eingestellten
THEME_DIR = DATA + "/icons/" + THEME
STATE = DATA + "/lia-symbole"
MANIFEST = STATE + "/installiert.json"
PREVIOUS = STATE + "/thema-vorher"
SETTING = ["org.gnome.desktop.interface", "icon-theme"]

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
    "Bitwarden": ("Bitwarden", ["com.bitwarden.desktop", "bitwarden"], ["Bitwarden"]),
    "Brave": ("Brave", ["brave-browser", "com.brave.Browser", "brave"], ["Brave", "Brave Web Browser", "Brave Browser"]),
    "Firefox": ("Firefox", ["org.mozilla.firefox", "firefox"], ["Firefox", "Firefox Web Browser", "Firefox-Webbrowser"]),
    "Terminal": ("Terminal", ["org.gnome.Ptyxis", "org.gnome.Console", "org.gnome.Terminal"], ["Terminal", "Konsole", "Console"]),
    "Taschenrechner": ("Taschenrechner", ["org.gnome.Calculator"], ["Taschenrechner", "Calculator"]),
    "ProtonMail": ("Proton Mail", ["proton-mail", "protonmail-desktop", "me.proton.Mail"], ["Proton Mail", "ProtonMail", "Protonmail"]),
    "Steam": ("Steam", ["steam", "com.valvesoftware.Steam"], ["Steam"]),
    "Schriften": ("Schriften", ["org.gnome.font-viewer"], ["Schriften", "Schriftarten", "Fonts"]),
}
# Web-Apps: Kennung UND Name zählen, weil es dieselbe App auch direkt aus Brave geben kann
WEB = {
    "YouTube": ("YouTube", ["feder-web-youtube"], ["YouTube"]),
    "Crunchyroll": ("Crunchyroll", ["feder-web-crunchyroll"], ["Crunchyroll"]),
    "Netflix": ("Netflix", ["feder-web-netflix"], ["Netflix"]),
    "Prime Video": ("Prime Video", ["feder-web-primevideo"], ["Prime Video", "Amazon Prime Video", "Amazon Prime"]),
    "Google Maps": ("Google Maps", ["feder-web-googlemaps"], ["Google Maps"]),
    "WhatsApp": ("WhatsApp", ["feder-web-whatsapp", "feder-web-whatsappweb"], ["WhatsApp", "WhatsApp Web"]),
    "Discord": ("Discord", ["com.discordapp.Discord", "discord", "feder-web-discord"], ["Discord"]),
    "Claude": ("Claude", ["com.anthropic.Claude", "claude-desktop"], ["Claude"]),
}
APPS.update(WEB)
# Nur eintragen, falls vorhanden; das Fehlen wird nicht gemeldet
OPTIONAL = {"Download": ("Download", [], ["Download", "Downloads"])}
# Papierkorb und Downloads sind keine Programme; Dock und Dateien suchen sie unter diesen Namen
TRASH = {"Papierkorb": "user-trash", "Papierkorb-voll": "user-trash-full", "Download": "folder-download"}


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


def get_theme():
    out = subprocess.run(["gsettings", "get"] + SETTING, capture_output=True, text=True, check=True).stdout
    return out.strip().strip("'")


def set_theme(name):
    subprocess.run(["gsettings", "set"] + SETTING + [name], check=True)


def with_icon(lines, icon):
    result, main = [], False
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if main and (key == "Icon" or key.startswith("Icon[")):
            continue
        result.append(line)
        if line.startswith("["):
            main = line.strip() == "[Desktop Entry]"
            if main:
                result.append("Icon=" + icon)
    return result


def restore_icon(path, backup):
    with open(backup, encoding="utf-8") as f:
        old = [l for l in f.read().splitlines() if l.startswith("Icon=") or l.startswith("Icon[")]
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    out, done, main = [], False, False
    for l in lines:
        if l.startswith("["):
            if main and not done:
                out += old
                done = True
            main = l.strip() == "[Desktop Entry]"
        if main and (l.startswith("Icon=") or l.startswith("Icon[")):
            if not done:
                out += old
                done = True
            continue
        out.append(l)
    if main and not done:
        out += old
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def undo():
    if not os.path.exists(MANIFEST):
        return False
    with open(MANIFEST, encoding="utf-8") as f:
        items = json.load(f)
    for item in reversed(items):
        if item["file"].endswith(".desktop") and os.path.exists(item["file"]):
            with open(item["file"], encoding="utf-8") as f:
                if not any(l.startswith("Icon=") and "lia-" in l for l in f):
                    continue  # inzwischen von einem anderen Programm neu geschrieben
        if item["file"].endswith(".desktop") and item["backup"] and os.path.exists(item["backup"]) \
                and os.path.exists(item["file"]):
            # Nur das Bild zurückstellen: alles andere im Starter kann inzwischen verbessert worden sein
            # (z. B. Fensterklasse der Web-Apps); die alte Kopie würde das sonst wieder zurückdrehen.
            restore_icon(item["file"], item["backup"])
            os.remove(item["backup"])
            continue
        if os.path.exists(item["file"]):
            os.remove(item["file"])
        if item["backup"] and os.path.exists(item["backup"]):
            shutil.move(item["backup"], item["file"])
    if os.path.exists(PREVIOUS):
        with open(PREVIOUS, encoding="utf-8") as f:
            previous = f.read()
        if get_theme() == THEME:
            set_theme(previous)
            time.sleep(1)
        shutil.rmtree(THEME_DIR, ignore_errors=True)
    shutil.rmtree(STATE)
    return True


def install(source):
    undo()
    entries = desktop_entries()
    previous = get_theme()
    items, missing = [], []
    os.makedirs(STATE + "/vorher", exist_ok=True)
    os.makedirs(THEME_DIR + "/scalable/apps", exist_ok=True)
    with open(PREVIOUS, "w", encoding="utf-8") as f:
        f.write(previous)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(items, f)
    with open(THEME_DIR + "/index.theme", "w", encoding="utf-8") as f:
        f.write("[Icon Theme]\nName=Feder Symbole\nComment=App-Symbole\nInherits=%s,hicolor\nDirectories=scalable/apps\n\n"
                "[scalable/apps]\nContext=Applications\nSize=128\nMinSize=8\nMaxSize=1024\nType=Scalable\n"
                % (previous,))

    def override(path, app_id, icon):
        """Starter mit festem Bildpfad: Kopie im Benutzerordner, die auf das Thema verweist."""
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        target = DATA + "/applications/" + app_id + ".desktop"
        backup = None
        if os.path.lexists(target):
            backup = "%s/vorher/%d" % (STATE, len(items))
            shutil.move(target, backup)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        items.append({"file": target, "backup": backup})
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(items, f)
        with open(target, "w", encoding="utf-8") as f:
            f.write("\n".join(with_icon(lines, icon)) + "\n")

    for key, (title, ids, names) in {**APPS, **OPTIONAL}.items():
        hits = [e for e in entries if e[0].lower() in [i.lower() for i in ids]]
        if not hits or key in WEB:
            hits += [e for e in entries if e[1] & set(names) and e not in hits]
        if not hits:
            if key in APPS:
                missing.append(title)
            continue
        done = set()
        for app_id, _, icon, path in hits:
            if not icon or app_id in done:
                continue
            done.add(app_id)
            if icon.startswith("/"):
                icon = "lia-" + key.replace(" ", "-")
                override(path, app_id, icon)
            shutil.copyfile(source + "/" + key + ".svg", THEME_DIR + "/scalable/apps/" + icon + ".svg")
        print("  ✓ " + title)
    for key, icon in TRASH.items():
        shutil.copyfile(source + "/" + key + ".svg", THEME_DIR + "/scalable/apps/" + icon + ".svg")
    print("  ✓ Papierkorb und Ordner Downloads")
    set_theme(THEME)
    print("\n%d von %d Programmen haben ihr neues Symbol, dazu Papierkorb und Downloads." % (len(APPS) - len(missing), len(APPS)))
    print("Symbolthema: %s (alles Übrige weiter aus %s)" % (get_theme(), previous))
    if missing:
        print("Nicht gefunden: " + ", ".join(missing))


if sys.argv[2:] == ["--zurueck"]:
    print("Die alten Symbole sind wieder da." if undo() else "Es war nichts installiert.")
else:
    install(sys.argv[1])
