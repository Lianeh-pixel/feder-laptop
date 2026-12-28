// Feder Assistant: Hintergrund am Anmeldebildschirm.
// Das Bild steht ganz nur auf dem Monitor mit dem Anmeldefeld (Hauptmonitor), formatfüllend für genau diesen Monitor.
// Alle anderen Monitore zeigen dasselbe Bild weichgezeichnet und abgedunkelt (fertige Datei, nicht live gerechnet).
// Bei jeder Änderung der Monitore (Dock an/ab, anderer Hauptmonitor) wird neu aufgebaut.
// Jeder Fehler wird abgefangen: dann bleibt nur stylesheet.css (Bild über alles), die Anmeldung selbst ist nie betroffen.
import St from 'gi://St';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const DIR = '/usr/share/feder-assistant';
const SCHARF = `${DIR}/anmeldebild.jpg`;
const WEICH = `${DIR}/anmeldebild-weich.jpg`;

function findGroup() {
    const g = Main.screenShield?._lockDialogGroup;
    if (g)
        return g;
    const search = a => {
        for (const c of a.get_children()) {
            if (c.name === 'lockDialogGroup')
                return c;
            const r = search(c);
            if (r)
                return r;
        }
        return null;
    };
    return search(global.stage);
}

export default class FederAnmeldebild extends Extension {
    enable() {
        this._flaechen = [];
        this._safe();
        try {
            this._monId = Main.layoutManager.connect('monitors-changed', () => this._safe());
        } catch (e) {
            logError(e, 'feder-anmeldebild');
        }
    }

    disable() {
        if (this._monId) {
            Main.layoutManager.disconnect(this._monId);
            this._monId = 0;
        }
        this._clear();
    }

    _clear() {
        for (const f of this._flaechen ?? [])
            f.destroy();
        this._flaechen = [];
    }

    _safe() {
        try {
            this._build();
        } catch (e) {
            logError(e, 'feder-anmeldebild');
            this._clear();
        }
    }

    _build() {
        this._clear();
        const group = findGroup();
        const monitors = Main.layoutManager.monitors ?? [];
        if (!group || monitors.length === 0 || !GLib.file_test(SCHARF, GLib.FileTest.EXISTS))
            return;
        const primary = Main.layoutManager.primaryIndex;
        const weich = GLib.file_test(WEICH, GLib.FileTest.EXISTS) ? WEICH : null;
        monitors.forEach((m, i) => {
            const aktiv = i === primary;
            const bild = aktiv ? SCHARF : weich;
            const f = new St.Widget({
                x: m.x, y: m.y, width: m.width, height: m.height, reactive: false,
                style: bild
                    ? `background-color: #1d1d20; background-image: url("file://${bild}"); background-size: cover; background-position: center;`
                    : 'background-color: #1d1d20;',
            });
            group.insert_child_at_index(f, 0);
            this._flaechen.push(f);
        });
    }
}
