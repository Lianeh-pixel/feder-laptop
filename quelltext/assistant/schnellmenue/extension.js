// Feder Assistant: Schnellmenü. Liest die Kacheln, die GNOME zeigt, und meldet sie an Assistant.
// Blendet Kacheln aus und sortiert sie nach ~/.config/feder/schnellmenue.json. WLAN/LAN bleiben immer sichtbar.
// Fehler werden abgefangen; ohne Datei oder bei Fehlern bleibt das Menü, wie GNOME es baut.
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {QuickToggle, QuickMenuToggle} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const CONF = GLib.build_filenamev([GLib.get_user_config_dir(), 'feder', 'schnellmenue.json']);
const FOUND = GLib.build_filenamev([GLib.get_user_state_dir(), 'feder-assistant', 'schnellmenue-kacheln.json']);
const CSS_DIR = GLib.build_filenamev([GLib.get_user_cache_dir(), 'feder-assistant']);

function shade(hex, f) {   // f > 0 heller, f < 0 dunkler
    const n = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
    const m = n.map(v => Math.round(f > 0 ? v + (255 - v) * f : v * (1 + f)));
    return '#' + m.map(v => v.toString(16).padStart(2, '0')).join('');
}

function cssFor(c) {
    const q = '.quick-settings';
    const n = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    const fg = 0.2126 * n[0] + 0.7152 * n[1] + 0.0722 * n[2] > 0.4 ? '#1F2B2D' : '#ffffff';   // helle Farbe → dunkle Schrift
    return `${q} .quick-toggle:checked, ${q} .quick-toggle-has-menu .quick-toggle:checked { background-color: ${c}; color: ${fg}; }
${q} .quick-toggle:checked:hover, ${q} .quick-toggle-has-menu .quick-toggle:checked:hover { background-color: ${shade(c, 0.12)}; }
${q} .quick-toggle:checked:active, ${q} .quick-toggle-has-menu .quick-toggle:checked:active { background-color: ${shade(c, -0.14)}; }
${q} .quick-toggle-has-menu .quick-toggle-menu-button:checked { background-color: ${shade(c, -0.1)}; color: ${fg}; }
${q} .quick-toggle-has-menu .quick-toggle-menu-button:checked:hover { background-color: ${shade(c, 0.06)}; }
${q} .quick-toggle-has-menu:checked .quick-toggle-separator { background-color: ${fg === '#ffffff' ? 'rgba(255, 255, 255, 0.22)' : 'rgba(31, 43, 45, 0.18)'}; }
${q} .slider { -barlevel-active-background-color: ${c}; }
.quick-toggle-menu .header .icon.active { background-color: ${c}; color: ${fg}; }
`;
}

const LOCKED = new Set(['NMWirelessToggle', 'NMWiredToggle']);

function readConf() {
    try {
        const [ok, bytes] = GLib.file_get_contents(CONF);
        if (ok) {
            const c = JSON.parse(new TextDecoder().decode(bytes));
            const color = c.color === null ? null : (/^#[0-9A-Fa-f]{6}$/.test(c.color ?? '') ? c.color : '#1B8C91');  // null = GNOME-Akzentfarbe
            return {order: Array.isArray(c.order) ? c.order : [], hidden: new Set(Array.isArray(c.hidden) ? c.hidden : []), color};
        }
    } catch (e) {}
    return {order: [], hidden: new Set(), color: '#1B8C91'};
}

export default class FederSchnellmenue extends Extension {
    enable() {
        this._grid = Main.panel.statusArea.quickSettings?.menu?._grid ?? null;
        if (!this._grid)
            return;
        this._state = new Map();   // Kachel -> {natural, id}
        this._orig = null;         // ursprüngliche Reihenfolge
        this._lastFound = '';
        this._busy = false;
        this._addedId = this._grid.connect('child-added', () => this._schedule());
        this._css = null;
        this._color = undefined;
        this._themeCtx = St.ThemeContext.get_for_stage(global.stage);
        this._themeId = this._themeCtx.connect('changed', () => {   // neues Thema verwirft geladene Stylesheets
            this._css = null;
            this._color = undefined;
            this._schedule();
        });
        try {
            this._mon = Gio.File.new_for_path(CONF).monitor_file(Gio.FileMonitorFlags.NONE, null);
            this._monId = this._mon.connect('changed', () => this._schedule());
        } catch (e) {
            this._mon = null;
        }
        this._schedule();
    }

    disable() {
        if (this._timer)
            GLib.source_remove(this._timer);
        this._timer = 0;
        if (this._mon) {
            this._mon.disconnect(this._monId);
            this._mon.cancel();
            this._mon = null;
        }
        if (!this._grid)
            return;
        this._themeCtx.disconnect(this._themeId);
        this._setColor(null);
        this._grid.disconnect(this._addedId);
        this._busy = true;
        for (const [item, st] of this._state) {
            item.disconnect(st.handler);
            item.visible = st.natural;
        }
        if (this._orig)
            this._reorder(this._orig.filter(i => i.get_parent() === this._grid));
        this._busy = false;
        this._state = null;
        this._orig = null;
        this._grid = null;
    }

    _schedule() {
        if (this._timer)
            return;
        this._timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 300, () => {
            this._timer = 0;
            try {
                this._apply();
            } catch (e) {
                logError(e, 'feder-schnellmenue');
            }
            return GLib.SOURCE_REMOVE;
        });
    }

    _setColor(color) {
        if (color === this._color)
            return;
        const theme = this._themeCtx.get_theme();
        if (this._css) {
            theme?.unload_stylesheet(this._css);
            this._css = null;
        }
        this._color = color;
        if (!color || !theme)
            return;
        GLib.mkdir_with_parents(CSS_DIR, 0o755);
        const path = GLib.build_filenamev([CSS_DIR, `schnellmenue-${color.slice(1).toLowerCase()}.css`]);
        GLib.file_set_contents(path, cssFor(color));
        this._css = Gio.File.new_for_path(path);
        theme.load_stylesheet(this._css);
    }

    _toggles() {
        return this._grid.get_children().filter(c => c instanceof QuickToggle || c instanceof QuickMenuToggle);
    }

    _track(item) {
        if (this._state.has(item))
            return;
        const st = {natural: item.visible, id: item.constructor.name};
        st.handler = item.connect('notify::visible', () => {
            if (this._busy)
                return;
            st.natural = item.visible;   // GNOME selbst hat die Kachel ein- oder ausgeblendet
            this._schedule();
        });
        this._state.set(item, st);
    }

    _reorder(items) {
        const all = this._grid.get_children();
        const first = all.findIndex(c => items.includes(c));
        if (first < 0)
            return;
        let anchor = first > 0 ? all[first - 1] : null;
        for (const it of items) {
            if (anchor)
                this._grid.set_child_above_sibling(it, anchor);
            else
                this._grid.set_child_below_sibling(it, null);
            anchor = it;
        }
    }

    _apply() {
        if (!this._grid)
            return;
        const toggles = this._toggles();
        toggles.forEach(t => this._track(t));
        if (!this._orig)
            this._orig = toggles.slice();
        else
            toggles.forEach(t => !this._orig.includes(t) && this._orig.push(t));
        const conf = readConf();
        try {
            this._setColor(conf.color);
        } catch (e) {
            logError(e, 'feder-schnellmenue: Farbe');
        }

        this._busy = true;
        try {
            for (const t of toggles) {
                const st = this._state.get(t);
                const hide = conf.hidden.has(st.id) && !LOCKED.has(st.id);
                t.visible = hide ? false : st.natural;
            }
            const base = this._orig.filter(t => t.get_parent() === this._grid);
            const pos = new Map(conf.order.map((id, n) => [id, n]));
            const sorted = base.map((t, n) => [t, n]).sort((a, b) => {
                const pa = pos.get(this._state.get(a[0]).id) ?? 1000 + a[1];
                const pb = pos.get(this._state.get(b[0]).id) ?? 1000 + b[1];
                return pa - pb;
            }).map(x => x[0]);
            this._reorder(sorted);
        } finally {
            this._busy = false;
        }

        // vorhandene Kacheln für Assistant (nur, was GNOME auf diesem Gerät zeigen würde)
        const seen = new Set();
        const found = [];
        for (const t of this._orig) {
            const st = this._state.get(t);
            if (!st.natural || seen.has(st.id))
                continue;
            seen.add(st.id);
            found.push({id: st.id, title: t.title ?? '', icon: t.iconName ?? t.icon_name ?? ''});
        }
        const text = JSON.stringify(found);
        if (text !== this._lastFound) {
            this._lastFound = text;
            try {
                GLib.mkdir_with_parents(GLib.path_get_dirname(FOUND), 0o755);
                GLib.file_set_contents(FOUND, text);
            } catch (e) {}
        }
    }
}
