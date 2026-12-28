// Feder Assistant: Hintergrund am Anmeldebildschirm. Die Arbeit macht stylesheet.css,
// das GNOME Shell beim Einschalten selbst lädt und beim Ausschalten wieder entfernt.
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class FederAnmeldebild extends Extension {
    enable() {}
    disable() {}
}
