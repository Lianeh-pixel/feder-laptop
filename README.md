# feder-laptop

Eigene Laptop-Apps für Fedora (GNOME). Die Dateien liegen im Ordner **dist**.
Control schaut dort jeden Abend nach und bietet neue Versionen als Update an.

| App | Datei in dist | Installation |
|---|---|---|
| Control (Updates, Geräte, Rollback, Autostart, Speicher) | `control-VERSION-installieren.sh` | `bash control-VERSION-installieren.sh` |
| Notes (Notizen und Aufgaben) | `feder-note-VERSION-1.fc45.noarch.rpm` | `sudo dnf install ./feder-note-….rpm` |
| Tresor (verschlüsselter Ordner mit rclone) | `tresor-VERSION-installieren.sh` | `bash tresor-VERSION-installieren.sh` |
| FaceID (Oberfläche für Howdy) | `faceid-VERSION-installieren.sh` | `bash faceid-VERSION-installieren.sh` |
| Assistant (richtet Fedora per Knopfdruck oder Schritt für Schritt ein) | `assistant-VERSION-installieren.sh` | `bash assistant-VERSION-installieren.sh` |
| Printer (Drucker verbinden, Toner, Scannen, Drucken) | `printer-VERSION-installieren.sh` | `bash printer-VERSION-installieren.sh` |
| Capture (Bildschirm als Bild oder Video, Einzeichnen, Text kopieren) | `capture-VERSION-installieren.sh` | `bash capture-VERSION-installieren.sh` |
| Files (Dateimanager mit eigenen Ordnerbildern, Startseite, Bildvorschau; Standard für andere Apps) | `files-VERSION-installieren.sh` | `bash files-VERSION-installieren.sh` (baut Files aus dem Fedora-Dateimanager, dauert ein paar Minuten; Entfernen: `sudo dnf remove feder-files`) |
| Editor (Textdateien öffnen und bearbeiten, ohne Formatierung) | `editor-VERSION-installieren.sh` | `bash editor-VERSION-installieren.sh` |

Die Installer fragen einmal nach dem Passwort (für die Teile, die Administratorrechte brauchen).
Entfernen geht jeweils mit `--entfernen`.

**Neue Datei in dist?** Danach `./versionen-aktualisieren.sh` ausführen und `dist/versionen.json` mit committen. Control liest diese Liste (ohne GitHub-API-Limit).


Quelltext von Assistant, Printer, Capture, Editor, FaceID und den mitgelieferten Mauszeigern liegt in **quelltext/** (Herkunft und Lizenz: `quelltext/mauszeiger/HERKUNFT.md`).
