// Feder Assistant: Schnellmenü. Liest die Kacheln, die GNOME zeigt, und meldet sie an Assistant.
// Blendet Kacheln aus und sortiert sie nach ~/.config/feder/schnellmenue.json. WLAN/LAN bleiben immer sichtbar.
// Fehler werden abgefangen; ohne Datei oder bei Fehlern bleibt das Menü, wie GNOME es baut.
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import GObject from 'gi://GObject';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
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

// Aufbau nach Lias Skizze (28.12.): oben Akku · Einstellungen · Neustart · Abmelden, darunter groß Sperren und
// Ausschalten, Bereitschaft als breite Pille, dann Lautstärke (leise … laut) und Helligkeit, darunter die Kacheln.
const SKIZZE_CSS = `.feder-sk-row { spacing: 12px; padding: 6px 0 2px 0; }
.feder-sk-big-box { spacing: 0; }
.feder-sk-big { border-radius: 999px; width: 76px; height: 76px; background-color: rgba(127, 127, 127, 0.16); }
.feder-sk-big:hover, .feder-sk-big:focus { background-color: rgba(127, 127, 127, 0.26); }
.feder-sk-big:active { background-color: rgba(127, 127, 127, 0.34); }
.feder-sk-big StIcon { icon-size: 30px; }
.feder-sk-pill { border-radius: 999px; min-height: 44px; background-color: rgba(127, 127, 127, 0.16); font-weight: bold; }
.feder-sk-pill:hover, .feder-sk-pill:focus { background-color: rgba(127, 127, 127, 0.26); }
.feder-sk-pill:active { background-color: rgba(127, 127, 127, 0.34); }
.quick-settings .feder-sk-akku, .quick-settings .feder-sk-akku:hover, .quick-settings .feder-sk-akku:focus,
.quick-settings .feder-sk-akku:active, .quick-settings .feder-sk-akku:checked { background-color: transparent; box-shadow: none; border: none; padding-left: 0; }
.feder-sk-loud { padding: 0 6px 0 4px; icon-size: 16px; }
`;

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
        this._removeSkizze();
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
        GLib.file_set_contents(path, SKIZZE_CSS + (color ? cssFor(color) : ''));
        const file = Gio.File.new_for_path(path);
        this._css = this._cssFile = file;   // vor dem Laden setzen: das ausgelöste „changed“ erkennt dasselbe Thema
        this._theme = theme;
        theme.load_stylesheet(file);
    }

    // ---------- Aufbau nach Skizze. Alles wird beim Ausschalten zurückgestellt; bei einem Fehler bleibt GNOMEs Menü.
    _hide(item) {   // GNOME blendet manche Einträge per Bindung wieder ein → gleich wieder aus
        item.visible = false;
        this._sk.hidden.push([item, item.connect('notify::visible', () => item.visible && (item.visible = false))]);
    }

    _addSkizze() {
        if (this._sk)
            return;
        const qs = Main.panel.statusArea.quickSettings;
        const sysItem = qs?._system?._systemItem;
        const box = sysItem?.child;
        const menu = qs?.menu;
        if (!box || !menu?.insertItemBefore)
            return;
        const kids = box.get_children();
        if (kids.length !== 7)   // unbekannter Aufbau (andere GNOME-Version): nichts ändern
            return;
        const [, , shot, settings, , lock, shutdown] = kids;
        const actions = SystemActions.getDefault();
        this._sk = {hidden: [], added: [], bindings: [], icons: []};
        const run = f => () => {
            Main.panel.closeQuickSettings();
            f();
        };
        // Zeile oben: Bildschirmfoto, Schloss und Ein/Aus weg; Neustart und Abmelden neben die Einstellungen
        [shot, lock, shutdown].forEach(i => this._hide(i));
        // Akku ohne Pille, nur Symbol und Zahl (Lia 28.12.)
        sysItem.powerToggle?.add_style_class_name('feder-sk-akku');
        this._sk.akku = sysItem.powerToggle;
        if (this._sk.akku) {   // bündig mit den Reglern; verschiebt nur die Zeichnung, nicht den Aufbau
            const ctx = St.ThemeContext.get_for_stage(global.stage);
            const shift = () => this._sk?.akku && (this._sk.akku.translation_x = -11 * ctx.scale_factor);
            this._sk.scaleId = [ctx, ctx.connect('notify::scale-factor', shift)];
            shift();
        }
        let after = settings;
        for (const [name, iconName, prop, f] of [
            ['Neustart', 'view-refresh-symbolic', 'can-restart', () => actions.activateRestart()],
            ['Abmelden', 'system-log-out-symbolic', 'can-logout', () => actions.activateLogout()]]) {
            const b = new St.Button({style_class: 'icon-button', can_focus: true, accessible_name: name,
                child: new St.Icon({icon_name: iconName})});
            b.connect('clicked', run(f));
            this._sk.bindings.push(actions.bind_property(prop, b, 'visible', GObject.BindingFlags.SYNC_CREATE));
            box.insert_child_above(b, after);
            after = b;
            this._sk.added.push(b);
        }
        // Große Knöpfe und Bereitschaft als eigene Zeile über den Reglern
        const row = new St.BoxLayout({orientation: Clutter.Orientation.VERTICAL, style_class: 'feder-sk-row', x_expand: true});
        const big = new St.BoxLayout({style_class: 'feder-sk-big-box', x_expand: true});
        for (const [name, iconName, prop, f] of [
            ['Sperren', 'system-lock-screen-symbolic', 'can-lock-screen', () => actions.activateLockScreen()],
            ['Ausschalten', 'system-shutdown-symbolic', 'can-power-off', () => actions.activatePowerOff()]]) {
            const b = new St.Button({style_class: 'feder-sk-big', can_focus: true, accessible_name: name,
                child: new St.Icon({icon_name: iconName}), x_expand: true, x_align: Clutter.ActorAlign.CENTER});
            b.connect('clicked', run(f));
            this._sk.bindings.push(actions.bind_property(prop, b, 'visible', GObject.BindingFlags.SYNC_CREATE));
            big.add_child(b);
        }
        row.add_child(big);
        const pill = new St.Button({style_class: 'feder-sk-pill', label: 'Bereitschaft', can_focus: true, x_expand: true});
        pill.connect('clicked', run(() => actions.activateSuspend()));
        this._sk.bindings.push(actions.bind_property('can-suspend', pill, 'visible', GObject.BindingFlags.SYNC_CREATE));
        row.add_child(pill);
        // ohne einen sichtbaren Knopf (z. B. gesperrt am Rechner ohne Ausschalten/Bereitschaft) keine leere Zeile
        const rowVis = () => {
            row.visible = big.get_children().some(c => c.visible) || pill.visible;
        };
        for (const c of [...big.get_children(), pill])
            this._sk.bindings.push({unbind: (id => () => c.disconnect(id))(c.connect('notify::visible', rowVis))});
        rowVis();
        const items = menu._grid.get_children();
        const next = items[items.indexOf(sysItem) + 1];
        menu.insertItemBefore(row, next, 2);
        this._sk.row = row;
        // Lautstärke: links stumm, rechts laut; der rechte Knopf öffnet bei mehreren Ausgängen die Auswahl
        const vol = qs._volumeOutput?.quickSettingsItems?.[0];
        if (vol?._menuButton && vol._icon) {
            const setMute = () => vol._icon.icon_name !== 'audio-volume-muted-symbolic' && (vol._icon.icon_name = 'audio-volume-muted-symbolic');
            this._sk.volIcon = [vol._icon, vol._icon.icon_name, vol._icon.connect('notify::icon-name', setMute)];
            setMute();
            const mb = vol._menuButton;
            this._sk.menuIcon = [mb, mb.child];
            mb.child = new St.Icon({icon_name: 'audio-volume-high-symbolic'});
            const loud = new St.Icon({icon_name: 'audio-volume-high-symbolic', style_class: 'feder-sk-loud', y_align: Clutter.ActorAlign.CENTER});
            mb.get_parent().add_child(loud);
            this._sk.bindings.push(mb.bind_property('visible', loud, 'visible', GObject.BindingFlags.SYNC_CREATE | GObject.BindingFlags.INVERT_BOOLEAN));
            this._sk.added.push(loud);
        }
    }

    _removeSkizze() {
        if (!this._sk)
            return;
        const sk = this._sk;
        this._sk = null;
        sk.bindings.forEach(b => b.unbind());
        sk.hidden.forEach(([it, id]) => {
            it.disconnect(id);
            it.visible = true;   // GNOME-Bindungen setzen bei der nächsten Änderung wieder richtig
        });
        const actions = SystemActions.getDefault();
        sk.hidden.forEach(([it]) => {
            if (it.constructor.name === 'LockItem')
                it.visible = actions.canLockScreen;
        });
        if (sk.scaleId)
            sk.scaleId[0].disconnect(sk.scaleId[1]);
        if (sk.akku) {
            sk.akku.remove_style_class_name('feder-sk-akku');
            sk.akku.translation_x = 0;
        }
        sk.added.forEach(a => a.destroy());
        sk.row?.destroy();
        if (sk.volIcon) {
            const [ic, name, id] = sk.volIcon;
            ic.disconnect(id);
            ic.icon_name = name;
            const [mb, child] = sk.menuIcon;
            mb.child = child;
        }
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
            this._addSkizze();
        } catch (e) {
            logError(e, 'feder-schnellmenue: Skizze');
            this._removeSkizze();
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
