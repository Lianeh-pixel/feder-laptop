// Ruhe im Vollbild: Ist auf einem Monitor das oberste Fenster maximiert oder im Vollbild,
// blendet die Maus am unteren Rand dort kein Dock ein und keine heiße Ecke öffnet die Übersicht.
// Super-Taste (Übersicht) bleibt. Ohne maximiertes Fenster bleibt alles wie gewohnt.
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Layout from 'resource:///org/gnome/shell/ui/layout.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const DOCK_UUID = 'dash-to-dock@micxgx.gmail.com';

function isFull(w) {
    if (w.is_fullscreen())
        return true;
    if (typeof w.is_maximized === 'function')
        return w.is_maximized();
    return w.get_maximized() === Meta.MaximizeFlags.BOTH;
}

function overviewOpen() {
    return Main.overview.visible || Main.overview.visibleTarget;
}

// Oberstes sichtbares normales Fenster auf dem Monitor maximiert/Vollbild?
export function monitorBlocked(index) {
    if (index === undefined || index === null || index < 0)
        return false;
    const ws = global.workspace_manager.get_active_workspace();
    const wins = global.display.list_all_windows().filter(w =>
        w.get_monitor() === index &&
        w.window_type === Meta.WindowType.NORMAL &&
        !w.minimized &&
        w.located_on_workspace(ws) &&
        w.showing_on_its_workspace());
    if (!wins.length)
        return false;
    const top = global.display.sort_windows_by_stacking(wins).at(-1);
    return isFull(top);
}

function focusBlocked() {
    const f = global.display.focus_window;
    return !!f && f.window_type === Meta.WindowType.NORMAL && !f.minimized && isFull(f);
}

export default class VollbildRuheExtension extends Extension {
    enable() {
        this._patched = [];
        const hcProto = Layout.HotCorner.prototype;
        const origToggle = hcProto._toggleOverview;
        hcProto._toggleOverview = function (...args) {
            try {
                if (!overviewOpen() && (monitorBlocked(this._monitor?.index) || focusBlocked()))
                    return;
            } catch (e) {}
            return origToggle.apply(this, args);
        };
        this._patched.push([hcProto, '_toggleOverview', origToggle]);

        this._dockPatched = false;
        this._tryDock();
        // Dash to Dock kann nach uns starten oder neu geladen werden.
        this._extId = Main.extensionManager.connect('extension-state-changed', () => this._tryDock());
        this._tries = 0;
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 2, () => {
            this._tryDock();
            this._tries++;
            if (this._dockPatched || this._tries > 30) {
                this._timer = 0;
                return GLib.SOURCE_REMOVE;
            }
            return GLib.SOURCE_CONTINUE;
        });
    }

    _tryDock() {
        if (this._dockPatched || this._loading)
            return;
        const ext = Main.extensionManager.lookup(DOCK_UUID);
        if (!ext || !ext.path)
            return;
        this._loading = true;
        import(`file://${ext.path}/docking.js`).then(mod => {
            this._loading = false;
            if (this._dockPatched || !this._patched)
                return;
            const mgr = mod.DockManager?.getDefault?.();
            const dock = mgr?._allDocks?.[0];
            if (!dock)
                return;
            const proto = Object.getPrototypeOf(dock);
            const origShow = proto.showDock;
            const origPressure = proto._onPressureSensed;
            if (typeof origShow !== 'function' || typeof origPressure !== 'function')
                return;
            proto.showDock = function (...args) {
                try {
                    if (!overviewOpen() && monitorBlocked(this.monitorIndex))
                        return;
                } catch (e) {}
                return origShow.apply(this, args);
            };
            proto._onPressureSensed = function (...args) {
                try {
                    if (!overviewOpen() && monitorBlocked(this.monitorIndex))
                        return;
                } catch (e) {}
                return origPressure.apply(this, args);
            };
            this._patched.push([proto, 'showDock', origShow], [proto, '_onPressureSensed', origPressure]);
            this._dockPatched = true;
        }).catch(() => {
            this._loading = false;
        });
    }

    disable() {
        if (this._timer) {
            GLib.source_remove(this._timer);
            this._timer = 0;
        }
        if (this._extId) {
            Main.extensionManager.disconnect(this._extId);
            this._extId = 0;
        }
        for (const [obj, name, orig] of this._patched ?? [])
            obj[name] = orig;
        this._patched = null;
        this._dockPatched = false;
    }
}
