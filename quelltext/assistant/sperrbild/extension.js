// Feder Assistant: Sperrbildschirm zeigt das Anmeldebild (/usr/share/feder-assistant/anmeldebild.jpg),
// auf jedem Monitor voll, gleich und scharf. GNOMEs weichgezeichneter Hintergrund bleibt darunter liegen und
// wird nur überdeckt. Fehlt das Bild oder geht etwas schief, bleibt der Sperrbildschirm, wie GNOME ihn baut.
import St from 'gi://St';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const BILD = '/usr/share/feder-assistant/anmeldebild.jpg';

export default class FederSperrbild extends Extension {
    enable() {
        this._flaechen = [];
        this._group = Main.screenShield?._lockDialogGroup ?? null;
        if (!this._group)
            return;
        // erst nach dem Aufbau des Dialogs bzw. nach GNOMEs eigenem Neuaufbau (beides im selben Durchlauf)
        const later = () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
            this._safe();
            return GLib.SOURCE_REMOVE;
        });
        this._addId = this._group.connect('child-added', later);
        this._monId = Main.layoutManager.connect('monitors-changed', later);
        this._safe();
    }

    disable() {
        if (this._addId)
            this._group?.disconnect(this._addId);
        if (this._monId)
            Main.layoutManager.disconnect(this._monId);
        this._addId = this._monId = 0;
        this._clear();
        this._group = null;
    }

    _clear() {
        for (const f of this._flaechen ?? []) {
            if (!f._federWeg)
                f.destroy();
        }
        this._flaechen = [];
    }

    _safe() {
        try {
            this._build();
        } catch (e) {
            logError(e, 'feder-sperrbild');
            this._clear();
        }
    }

    _build() {
        this._clear();
        const dialog = Main.screenShield?._dialog;
        const bg = dialog?._backgroundGroup;
        if (!bg || !GLib.file_test(BILD, GLib.FileTest.EXISTS))
            return;
        for (const m of Main.layoutManager.monitors) {
            const f = new St.Widget({
                x: m.x, y: m.y, width: m.width, height: m.height, reactive: false,
                style: `background-color: #1d1d20; background-image: url("file://${BILD}"); background-size: cover; background-position: center;`,
            });
            // GNOME baut die Hintergründe bei Monitorwechsel neu und leert dabei die Gruppe
            f.connect('destroy', () => {
                f._federWeg = true;
            });
            bg.add_child(f);   // über GNOMEs weichgezeichneten Flächen
            this._flaechen.push(f);
        }
    }
}
