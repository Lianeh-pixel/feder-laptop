// Übersicht: Pfeiltasten – in der Fensterübersicht wechseln ← und → die Arbeitsfläche.
// Greift nur, wenn die Übersicht offen ist, die Fensteransicht zeigt und keine Suche läuft.
// Überall sonst (Apps, Suche, App-Übersicht) bleiben die Pfeiltasten unverändert.
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const WINDOW_PICKER = 1;
const MODS = Clutter.ModifierType.SHIFT_MASK | Clutter.ModifierType.CONTROL_MASK |
    Clutter.ModifierType.MOD1_MASK | Clutter.ModifierType.SUPER_MASK | Clutter.ModifierType.META_MASK;

export default class PfeiltastenExtension extends Extension {
    enable() {
        this._id = global.stage.connect('captured-event', (_actor, event) => this._onEvent(event));
    }

    disable() {
        if (this._id) {
            global.stage.disconnect(this._id);
            this._id = 0;
        }
    }

    _onEvent(event) {
        try {
            if (event.type() !== Clutter.EventType.KEY_PRESS || !Main.overview.visible)
                return Clutter.EVENT_PROPAGATE;
            const key = event.get_key_symbol();
            if (key !== Clutter.KEY_Left && key !== Clutter.KEY_Right)
                return Clutter.EVENT_PROPAGATE;
            if (event.get_state() & MODS)
                return Clutter.EVENT_PROPAGATE;
            const controls = Main.overview._overview?.controls;
            if (!controls || controls.searchController?.searchActive)
                return Clutter.EVENT_PROPAGATE;
            const state = controls._stateAdjustment?.value;
            if (state === undefined || Math.abs(state - WINDOW_PICKER) > 0.01)
                return Clutter.EVENT_PROPAGATE;
            const ws = global.workspace_manager.get_active_workspace();
            const dir = key === Clutter.KEY_Left ? Meta.MotionDirection.LEFT : Meta.MotionDirection.RIGHT;
            const next = ws.get_neighbor(dir);
            if (next && next !== ws)
                next.activate(global.get_current_time());
            return Clutter.EVENT_STOP;
        } catch (e) {
            return Clutter.EVENT_PROPAGATE;
        }
    }
}
