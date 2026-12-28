// Feder Assistant: Schnellmenü. Liest die Kacheln, die GNOME zeigt, und meldet sie an Assistant.
// Blendet Kacheln aus und sortiert sie nach ~/.config/feder/schnellmenue.json. WLAN/LAN bleiben immer sichtbar.
// Fehler werden abgefangen; ohne Datei oder bei Fehlern bleibt das Menü, wie GNOME es baut.
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import GObject from 'gi://GObject';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {QuickToggle, QuickMenuToggle} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import * as SystemActions from 'resource:///org/gnome/shell/misc/systemActions.js';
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

// Ein/Aus-Menü: Reihe mit vier runden Symbolknöpfen über Bereitschaft (Lias Wahl „B Symbolknöpfe“)
const POWER_CSS = `.feder-pw-row { padding: 6px 4px 10px 4px; }
.feder-pw-row:hover, .feder-pw-row:focus { background-color: transparent; }
.feder-pw-box { spacing: 4px; }
.feder-pw-btn { border-radius: 14px; padding: 6px 2px; min-width: 64px; }
.feder-pw-btn:hover, .feder-pw-btn:focus { background-color: rgba(127, 127, 127, 0.14); }
.feder-pw-btn:active { background-color: rgba(127, 127, 127, 0.24); }
.feder-pw-circle { border-radius: 999px; width: 40px; height: 40px; background-color: rgba(127, 127, 127, 0.18); }
.feder-pw-icon { icon-size: 18px; }
.feder-pw-label { font-size: 0.82em; padding-top: 5px; }
`;
const POWER = [   // Name, Symbol, SystemActions-Eigenschaft, Aufruf
    ['Neustart', 'system-reboot-symbolic', 'can-restart', a => a.activateRestart()],
    ['Aus', 'system-shutdown-symbolic', 'can-power-off', a => a.activatePowerOff()],
    ['Sperren', 'system-lock-screen-symbolic', 'can-lock-screen', a => a.activateLockScreen()],
    ['Abmelden', 'system-log-out-symbolic', 'can-logout', a => a.activateLogout()],
];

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
        // Achtung Schleife: load_stylesheet() löst selbst „changed“ aus. Nur reagieren, wenn GNOME wirklich ein
        // neues Thema gesetzt hat und unser Stylesheet darin fehlt (Main.loadTheme übernimmt es sonst selbst).
        this._themeId = this._themeCtx.connect('changed', () => {
            const theme = this._themeCtx.get_theme();
            if (!this._css || theme === this._theme)
                return;
            this._theme = theme;
            const has = (theme?.get_custom_stylesheets() ?? []).some(f => f.equal(this._css));
            if (!has) {
                this._css = null;
                this._color = undefined;
                this._schedule();
            }
        });
        try {
            this._mon = Gio.File.new_for_path(CONF).monitor_file(Gio.FileMonitorFlags.NONE, null);
            this._monId = this._mon.connect('changed', () => this._schedule());
        } catch (e) {
            this._mon = null;
        }
        // Tiling Shell: der Kachel-Editor (addChrome, Klasse „layout-editor“) liegt über der Leiste. Mit „Obere Leiste
        // ausblenden“ deckt er sie ab, das Speichern-Symbol ist dann nicht klickbar. Solange er offen ist: Leiste darüber.
        this._ui = Main.layoutManager.uiGroup;
        this._uiAddedId = this._ui.connect('child-added', (_g, child) => this._watchEditor(child));
        this._schedule();
    }

    _watchEditor(child) {
        if (!child.has_style_class_name?.('layout-editor'))
            return;
        const panel = Main.layoutManager.panelBox;
        if (!panel || panel.get_parent() !== this._ui)
            return;
        if (!this._panelNext) {   // ursprünglicher Platz der Leiste
            const kids = this._ui.get_children();
            this._panelNext = kids[kids.indexOf(panel) + 1] ?? null;
        }
        this._ui.set_child_above_sibling(panel, child);
        child.connect('destroy', () => {
            if (this._ui.get_children().some(c => c !== child && c.has_style_class_name?.('layout-editor')))
                return;
            const next = this._panelNext;
            this._panelNext = null;
            if (next && next.get_parent() === this._ui && panel.get_parent() === this._ui)
                this._ui.set_child_below_sibling(panel, next);
        });
    }

    disable() {
        if (this._uiAddedId) {
            this._ui.disconnect(this._uiAddedId);
            this._uiAddedId = 0;
        }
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
        this._removePower();
        this._unloadCss();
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

    _unloadCss() {
        if (this._css) {
            const theme = this._themeCtx.get_theme();
            this._css = null;   // vor dem Entladen, damit das ausgelöste „changed“ nichts tut
            theme?.unload_stylesheet(this._cssFile);
        }
        this._color = undefined;
    }

    _setColor(color) {   // color null = GNOME-Akzentfarbe, dann nur die Knopf-Reihe
        if (color === this._color)
            return;
        this._unloadCss();
        const theme = this._themeCtx.get_theme();
        this._color = color;
        if (!theme)
            return;
        GLib.mkdir_with_parents(CSS_DIR, 0o755);
        const path = GLib.build_filenamev([CSS_DIR, `schnellmenue-${color ? color.slice(1).toLowerCase() : 'std'}.css`]);
        GLib.file_set_contents(path, POWER_CSS + (color ? cssFor(color) : ''));
        const file = Gio.File.new_for_path(path);
        this._css = this._cssFile = file;   // vor dem Laden setzen: das ausgelöste „changed“ erkennt dasselbe Thema
        this._theme = theme;
        theme.load_stylesheet(file);
    }

    // Ein/Aus-Menü: oben eine Reihe Neustart · Aus · Sperren · Abmelden, die GNOME-Einträge dafür werden ausgeblendet.
    // GNOME baut: Bereitschaft, Neu starten…, Ausschalten…, Trennlinie, Abmelden…, Benutzer wechseln…
    _addPower() {
        if (this._pwRow)
            return;
        const menu = Main.panel.statusArea.quickSettings?._system?._systemItem?.menu;
        if (!menu?.addMenuItem || !menu._getMenuItems)
            return;
        const actions = SystemActions.getDefault();
        const items = menu._getMenuItems();
        const orig = items.length === 6 && items[3] instanceof PopupMenu.PopupSeparatorMenuItem
            ? [items[1], items[2], items[4]] : [];   // Neu starten, Ausschalten, Abmelden (nur bei bekanntem Aufbau)
        const row = new PopupMenu.PopupBaseMenuItem({reactive: false, can_focus: false, style_class: 'feder-pw-row'});
        const box = new St.BoxLayout({style_class: 'feder-pw-box', x_expand: true, x_align: Clutter.ActorAlign.CENTER});
        row.add_child(box);
        this._pwBindings = [];
        const btns = [];
        for (const [name, iconName, prop, run] of POWER) {
            const inner = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, x_align: Clutter.ActorAlign.CENTER});
            const circle = new St.Bin({style_class: 'feder-pw-circle', x_align: Clutter.ActorAlign.CENTER,
                child: new St.Icon({icon_name: iconName, style_class: 'feder-pw-icon', x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER})});
            inner.add_child(circle);
            inner.add_child(new St.Label({text: name, style_class: 'feder-pw-label', x_align: Clutter.ActorAlign.CENTER}));
            const b = new St.Button({style_class: 'feder-pw-btn', child: inner, can_focus: true, accessible_name: name});
            b.connect('clicked', () => {
                menu.close?.();
                Main.panel.closeQuickSettings();
                run(actions);
            });
            this._pwBindings.push(actions.bind_property(prop, b, 'visible', GObject.BindingFlags.SYNC_CREATE));
            box.add_child(b);
            btns.push(b);
        }
        const sync = () => {
            row.visible = btns.some(b => b.visible);
        };
        btns.forEach(b => b.connect('notify::visible', sync));
        sync();
        menu.addMenuItem(row, 0);
        const sep = new PopupMenu.PopupSeparatorMenuItem();
        menu.addMenuItem(sep, 1);
        this._pwRow = row;
        this._pwSep = sep;
        // GNOME-Einträge verstecken; GNOME blendet sie bei Änderungen wieder ein → gleich wieder aus
        this._pwHidden = orig.map(it => {
            it.visible = false;
            return [it, it.connect('notify::visible', () => it.visible && (it.visible = false))];
        });
    }

    _removePower() {
        if (!this._pwRow)
            return;
        this._pwBindings.forEach(b => b.unbind());
        const actions = SystemActions.getDefault();
        const props = ['can-restart', 'can-power-off', 'can-logout'];
        this._pwHidden.forEach(([it, id], i) => {
            it.disconnect(id);
            it.visible = actions[props[i].replace(/-(.)/g, (_m, c) => c.toUpperCase())] ?? true;
        });
        this._pwRow.destroy();
        this._pwSep.destroy();
        this._pwRow = this._pwSep = null;
        this._pwHidden = this._pwBindings = [];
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
            this._addPower();
        } catch (e) {
            logError(e, 'feder-schnellmenue: Ein/Aus');
        }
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
