

# ---------------------------------------------------------------- App (bleibt im Hintergrund)
class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.conf = load_conf()
        self.main_window = None
        self.overlay = None
        self.portal = None
        self.recorder = None
        self.held = False
        self.hidden_for_shot = False

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS, len(CSS))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        for name, fn in [('bearbeiten', lambda p: self.window().open_editor(p)),
                         ('speichern', lambda p: self.save_as(p, None)),
                         ('text', lambda p: self.copy_text(p, None)),
                         ('ordner', lambda p: self.show_in_folder(p))]:
            a = Gio.SimpleAction.new(name, GLib.VariantType('s'))
            a.connect('activate', lambda _a, v, fn=fn: fn(v.unpack()))
            self.add_action(a)
        stop = Gio.SimpleAction.new('video-stop', None)
        stop.connect('activate', lambda *_: self.recorder and self.recorder.stop())
        self.add_action(stop)
        try:
            self.portal = Portal()
        except Exception as e:
            print('Portal nicht erreichbar:', e, file=sys.stderr)
        self.recorder = Recorder(self.portal, self.conf, self.on_video) if self.portal else None
        clean_cache()

    def do_command_line(self, cmdline):
        args = cmdline.get_arguments()[1:]
        if not self.held:
            self.hold()  # bleibt im Hintergrund: Kürzel sofort bereit, Zwischenablage bleibt erhalten
            self.held = True
        if TEST:
            GLib.idle_add(self.test_view)
            return 0
        if '--version' in args:
            cmdline.print_literal(f'Capture {VERSION}\n')
            return 0
        arg = next((a for a in args if a.startswith('--')), '')
        log('Befehl', arg or '(Fenster)')
        if arg == '--bearbeiten' and len(args) > 1:
            self.window().open_editor(args[args.index('--bearbeiten') + 1])
        elif arg == '--hintergrund':
            pass
        elif arg:
            self.command(arg)
        else:
            self.window().show_start()
            self.window().present()
        return 0

    def do_activate(self):
        self.window().show_start()
        self.window().present()

    def window(self):
        if not self.main_window:
            self.main_window = Window(self)
        return self.main_window

    def command(self, arg):
        if arg == '--einstellungen':
            self.window().show_settings()
        elif arg == '--bereich':
            self.start_capture('bild', 'bereich')
        elif arg == '--bildschirm':
            self.start_capture('bild', 'bildschirm')
        elif arg == '--fenster':
            self.start_capture('bild', 'fenster')
        elif arg == '--text':
            self.start_capture('text', 'bereich')
        elif arg == '--video':
            if self.recorder and self.recorder.running:
                self.recorder.stop()
            else:
                self.start_capture('video', 'bereich')

    def test_view(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        p = test_image(os.path.join(CACHE_DIR, 'Aufnahme 27.12.2026 12-15.png'))
        w = self.window()
        if TEST == 'start':
            for i in range(3):
                shutil.copy(p, os.path.join(CACHE_DIR, f'Aufnahme 26.12.2026 1{i}-00.png'))
            w.show_start()
        elif TEST in ('edit', 'edit-crop'):
            w.open_editor(p)
            c = w.canvas
            c.objs = [{'t': 'pix', 'c': '#BE425F', 'thick': 4, 'r': [60, 450, 420, 60]},
                      {'t': 'rect', 'c': '#BE425F', 'thick': 4, 'r': [455, 240, 300, 46]},
                      {'t': 'arrow', 'c': '#BE425F', 'thick': 4, 'p': [930, 110, 775, 245]},
                      {'t': 'mark', 'c': '#B07D1A', 'thick': 4, 'pts': [(470, 297), (760, 297)]},
                      {'t': 'text', 'c': '#BE425F', 'thick': 4, 'p': [800, 60], 's': 'Bis 15.1. zahlen'}]
            c.history = [('obj', None)] * 5
            if TEST == 'edit-crop':
                c.crop = (40, 90, 900, 450)
            c.queue_draw()
        elif TEST in ('settings', 'conflict'):
            w.show_settings()
            if TEST == 'conflict':
                GLib.timeout_add(300, lambda: (w.check_key('video', '<Control><Shift><Alt>r'), False)[1])
        elif TEST == 'overlay':
            big = test_image(os.path.join(CACHE_DIR, 'desk.png'), 2400, 1700)
            o = Overlay(self, big, 'bild', 'bereich', lambda *a: None)
            o.sel = (0, 330, 190, 520, 330)
            o.refresh_tools()
            return
        elif TEST == 'overlay-video':
            big = test_image(os.path.join(CACHE_DIR, 'desk.png'), 2400, 1700)
            o = Overlay(self, big, 'video', 'bereich', lambda *a: None)
            o.sel = (0, 330, 190, 520, 330)
            o.timer = 3
            o.refresh_tools()
            return
        w.present()

    # ---------- Aufnahme
    def hide_windows(self):
        w = self.main_window
        self.hidden_for_shot = bool(w and w.get_visible())
        if self.hidden_for_shot:
            w.set_visible(False)

    def restore_windows(self):
        if self.hidden_for_shot and self.main_window:
            self.main_window.set_visible(True)
            self.main_window.present()
        self.hidden_for_shot = False

    def start_capture(self, kind, area):
        if self.overlay or not self.portal:
            if not self.portal:
                self.notify('fehler', 'Aufnahme nicht möglich', 'Der Bildschirm-Dienst (Portal) antwortet nicht.')
            return
        self.hide_windows()
        if area == 'fenster':
            self.window_shot(0)
            return
        self.overlay = True  # Platzhalter gegen Doppelstart
        waiting = {'on': True}

        def no_answer():
            if waiting['on'] and self.overlay is True:
                waiting['on'] = False
                self.overlay = None
                self.restore_windows()
                self.notify('fehler', 'Aufnahme nicht möglich', 'GNOME hat nicht geantwortet. Bitte noch einmal versuchen.')
            return False
        GLib.timeout_add_seconds(20, no_answer)

        def got(path, err):
            if not waiting['on']:
                return
            waiting['on'] = False
            if not path:
                self.overlay = None
                if err == 'abgebrochen':
                    self.restore_windows()
                    return
                # GNOME gibt kein stilles Bildschirmbild heraus: dann GNOMEs eigene Auswahl benutzen
                log('Stilles Bildschirmbild abgelehnt:', err, '- nehme GNOME-Auswahl')
                self.overlay = True
                self.window_shot(0, text=(kind == 'text'))
                return
            self.shot = path
            self.overlay = Overlay(self, path, kind, area, self.on_selected)
        if kind == 'video':  # Video braucht kein Standbild: Bereich direkt über dem echten Bildschirm wählen
            waiting['on'] = False
            self.shot = None
            self.overlay = Overlay(self, None, kind, area, self.on_selected)
            return
        GLib.timeout_add(180 if self.hidden_for_shot else 0, lambda: (self.portal.screenshot(False, got), False)[1])

    def window_shot(self, delay, text=False):
        def got(path, err):
            self.overlay = None
            if not path:
                self.restore_windows()
                if err != 'abgebrochen':
                    self.notify('fehler', 'Aufnahme nicht möglich', f'GNOME hat kein Bild geliefert ({err}).')
                return
            dest = capture_path()
            shutil.copy(path, dest)
            self.remove_portal_file(path)
            if text:
                self.after_crop('text', dest, None)
            else:
                self.finish_image(dest, None)
        GLib.timeout_add(max(1, delay * 1000), lambda: (self.portal.screenshot(True, got), False)[1])

    def remove_portal_file(self, path):
        # Das Portal legt jede Aufnahme zusätzlich in „Bilder“ ab; die Kopie dort brauchen wir nicht.
        try:
            if path and os.path.basename(os.path.dirname(path)) in ('Bilder', 'Pictures', 'Screenshots', 'Bildschirmfotos'):
                os.remove(path)
        except OSError:
            pass

    def on_selected(self, res, overlay):
        self.overlay = None
        shot = getattr(self, 'shot', None)
        if res is None:
            self.remove_portal_file(shot)
            self.restore_windows()
            return
        if res.get('fenster'):
            self.remove_portal_file(shot)
            self.window_shot(res.get('timer', 0))
            return
        kind, timer = res['kind'], res['timer']
        if kind == 'video':
            overlay.close()
            self.remove_portal_file(shot)
            x, y, w, h = res['rect']
            mx, my, mw, mh = res['mon']
            GLib.timeout_add(max(1, timer * 1000), lambda: (self.recorder.start((x, y, w, h), (mw, mh)), False)[1])
            return
        if timer:
            overlay.close()
            self.remove_portal_file(shot)

            def later(path, err):
                if not path:
                    self.restore_windows()
                    return
                dest = crop_png(path, res['pixels'], capture_path())
                self.remove_portal_file(path)
                self.after_crop(kind, dest, None)
            GLib.timeout_add(timer * 1000, lambda: (self.portal.screenshot(False, later), False)[1])
            return
        dest = crop_png(shot, res['pixels'], capture_path())
        self.remove_portal_file(shot)
        self.after_crop(kind, dest, overlay)

    def after_crop(self, kind, path, overlay):
        if kind == 'text':
            if overlay:
                overlay.busy('Text wird erkannt …')

            def work():
                text = ocr(path)
                GLib.idle_add(done, text)

            def done(text):
                try:
                    os.remove(path)
                except OSError:
                    pass
                self.text_result(text, overlay)
                if overlay:
                    overlay.close()
                self.restore_windows()
            threading.Thread(target=work, daemon=True).start()
            return
        self.finish_image(path, overlay)

    def finish_image(self, path, overlay):
        if self.conf['zwischenablage']:
            self.clip_image(path)
        if overlay:
            GLib.timeout_add(120, lambda: (overlay.close(), False)[1])
        if self.conf['gleich_bearbeiten']:
            self.hidden_for_shot = False
            GLib.timeout_add(150, lambda: (self.window().open_editor(path), False)[1])
            return
        self.restore_windows()
        n = Gio.Notification.new('In der Zwischenablage' if self.conf['zwischenablage'] else 'Aufnahme fertig')
        n.set_body('Mit Strg + V in Files, Discord oder Mail einfügen' if self.conf['zwischenablage']
                   else 'Bearbeiten oder speichern')
        n.set_icon(Gio.FileIcon.new(Gio.File.new_for_path(path)))
        v = GLib.Variant('s', path)
        n.set_default_action_and_target('app.bearbeiten', v)
        n.add_button_with_target('Bearbeiten', 'app.bearbeiten', v)
        n.add_button_with_target('Speichern unter …', 'app.speichern', v)
        n.add_button_with_target('Text kopieren', 'app.text', v)
        self.send_notification('aufnahme', n)

    # ---------- Video
    def on_video(self, state, info):
        log('Video', state, info or '')
        if state == 'laeuft':
            n = Gio.Notification.new('Video läuft')
            keys = accel_text(self.conf['kuerzel'].get('video', ''))
            n.set_body(f'Zum Beenden {keys} drücken oder hier tippen' if self.conf['kuerzel'].get('video') else 'Zum Beenden hier tippen')
            n.set_priority(Gio.NotificationPriority.HIGH)
            n.set_default_action('app.video-stop')
            n.add_button('Beenden', 'app.video-stop')
            self.send_notification('video', n)
        elif state == 'fertig':
            self.withdraw_notification('video')
            if self.conf['zwischenablage']:
                self.with_focus(lambda: self.set_clip(file=info))
            n = Gio.Notification.new('Video in der Zwischenablage' if self.conf['zwischenablage'] else 'Video fertig')
            n.set_body('Mit Strg + V in Files einfügen' if self.conf['zwischenablage'] else os.path.basename(info))
            v = GLib.Variant('s', info)
            n.set_default_action_and_target('app.ordner', v)
            n.add_button_with_target('Speichern unter …', 'app.speichern', v)
            n.add_button_with_target('Im Ordner zeigen', 'app.ordner', v)
            self.send_notification('aufnahme', n)
            self.restore_windows()
        else:
            self.withdraw_notification('video')
            self.restore_windows()
            if info:
                self.notify('fehler', 'Video nicht möglich', info)

    # ---------- Zwischenablage
    def with_focus(self, fn):
        """Wayland nimmt Zwischenablage nur von Fenstern mit Fokus an. Hat Capture gerade keins,
        erscheint ganz kurz ein winziges Fenster."""
        for w in self.get_windows():
            if w.get_visible() and w.is_active():
                fn()
                return
        tiny = Gtk.Window(application=self, decorated=False, default_width=1, default_height=1, title='Capture')
        tiny.add_css_class('overlay')
        state = {'done': False}

        def go(*_):
            if state['done']:
                return False
            if tiny.is_active() or _ == ('timeout',):
                state['done'] = True
                fn()
                GLib.timeout_add(300, lambda: (tiny.destroy(), False)[1])
            return False
        tiny.connect('notify::is-active', go)
        tiny.present()
        GLib.timeout_add(1500, lambda: go('timeout'))

    def set_clip(self, image=None, file=None, text=None):
        clip = Gdk.Display.get_default().get_clipboard()
        if text is not None:
            clip.set(text)
            return
        provs = []
        path = image or file
        gfile = Gio.File.new_for_path(path)
        uri = gfile.get_uri()
        fl = GObject.Value(Gdk.FileList, Gdk.FileList.new_from_list([gfile]))
        provs.append(Gdk.ContentProvider.new_for_value(fl))
        provs.append(Gdk.ContentProvider.new_for_bytes('x-special/gnome-copied-files', GLib.Bytes.new(f'copy\n{uri}'.encode())))
        if image:
            tex = Gdk.Texture.new_from_filename(image)
            provs.append(Gdk.ContentProvider.new_for_value(GObject.Value(Gdk.Texture, tex)))
        provs.append(Gdk.ContentProvider.new_for_bytes('text/uri-list', GLib.Bytes.new(f'{uri}\r\n'.encode())))
        clip.set_content(Gdk.ContentProvider.new_union(provs))

    def clip_image(self, path, force=False):
        if path and (force or self.conf['zwischenablage']):
            self.with_focus(lambda: self.set_clip(image=path))

    def copy_text(self, path, win):
        def work():
            text = ocr(path)
            GLib.idle_add(self.text_result, text, None)
        threading.Thread(target=work, daemon=True).start()

    def text_result(self, text, overlay):
        if text is None:
            self.notify('text', 'Texterkennung fehlt', 'Bitte den Installer erneut ausführen (tesseract).')
        elif not text:
            self.notify('text', 'Kein Text gefunden', 'In der Aufnahme war kein lesbarer Text.')
        else:
            if overlay:
                self.set_clip(text=text)
            else:
                self.with_focus(lambda: self.set_clip(text=text))
            short = text.replace('\n', ' ')
            self.notify('text', 'Text kopiert', (short[:90] + ' …') if len(short) > 90 else short)

    # ---------- Speichern
    def folder_label(self):
        f = self.conf.get('letzter_ordner') or ''
        if f:
            return f.replace(HOME + '/', '').replace('/', ' / ')
        return 'HiDrive / Screenshots'

    def start_folder(self):
        f = self.conf.get('letzter_ordner')
        if self.conf.get('letzten_ordner') and f and os.path.isdir(f):
            return f
        for c in (os.path.join(HOME, 'HiDrive'), GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES), HOME):
            if c and os.path.isdir(c):
                return c
        return HOME

    def save_as(self, path, win):
        if not path or not os.path.exists(path):
            return
        d = Gtk.FileDialog(title='Speichern unter', modal=True)
        d.set_initial_folder(Gio.File.new_for_path(self.start_folder()))
        d.set_initial_name(os.path.basename(path))

        def done(dlg, res):
            try:
                f = dlg.save_finish(res)
            except GLib.Error:
                return
            dest = f.get_path()
            try:
                shutil.copyfile(path, dest)
            except OSError as e:
                self.notify('fehler', 'Speichern nicht möglich', str(e))
                return
            self.conf['letzter_ordner'] = os.path.dirname(dest)
            save_conf(self.conf)
            self.notify('gespeichert', 'Gespeichert', os.path.dirname(dest).replace(HOME + '/', '').replace('/', ' / '))
        d.save(win, None, done)

    def show_in_folder(self, path):
        try:
            Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SESSION, 0, None, 'org.freedesktop.FileManager1',
                                           '/org/freedesktop/FileManager1', 'org.freedesktop.FileManager1', None
                                           ).call_sync('ShowItems', GLib.Variant('(ass)', ([Gio.File.new_for_path(path).get_uri()], '')),
                                                       0, 3000, None)
        except Exception:
            Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(os.path.dirname(path)).get_uri(), None)

    def notify(self, nid, title, body):
        log('Meldung', title, '-', body)
        n = Gio.Notification.new(title)
        n.set_body(body)
        self.send_notification(nid, n)


def test_image(path, w=1100, h=700):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(s)
    cr.set_source_rgb(1, 1, 1)
    cr.paint()
    cr.set_source_rgb(.93, .95, .95)
    cr.rectangle(0, 0, w, 70)
    cr.fill()
    g = cairo.LinearGradient(60, 120, 420, 420)
    g.add_color_stop_rgb(0, .5, .72, .73)
    g.add_color_stop_rgb(1, .88, .73, .47)
    Overlay.round_rect(cr, 60, 120, 360, 270, 18)
    cr.set_source(g)
    cr.fill()
    cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(30)
    cr.set_source_rgb(.12, .17, .18)
    cr.move_to(470, 160)
    cr.show_text('Rechnung Dezember')
    cr.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(20)
    for i, t in enumerate(['Kundennummer 4471 2093', 'Betrag: 84,90 Euro', 'Fällig am 15. Januar', 'Danke für Ihren Einkauf!']):
        cr.move_to(470, 215 + i * 42)
        cr.show_text(t)
    cr.set_source_rgb(.93, .95, .95)
    Overlay.round_rect(cr, 60, 450, 420, 60, 12)
    cr.fill()
    cr.set_source_rgb(.36, .43, .43)
    cr.move_to(80, 488)
    cr.show_text('Passwort: Geheim123')
    for i, c in enumerate([(.85, .9, .89), (.94, .89, .8), (.93, .84, .87), (.85, .89, .93)]):
        cr.set_source_rgb(*c)
        Overlay.round_rect(cr, 60 + i * 250, 560, 230, 100, 14)
        cr.fill()
    s.write_to_png(path)
    return path


def first_run():
    """Beim ersten Start: Kürzel bei GNOME eintragen und Autostart anlegen."""
    if not os.path.exists(CONF_FILE):
        c = load_conf()
        save_conf(c)
        apply_all_shortcuts(c)
        set_autostart(True)


if __name__ == '__main__':
    if '--version' in sys.argv:
        print('Capture', VERSION)
        sys.exit(0)
    if '--einrichten' in sys.argv:  # vom Installer: Kürzel und Autostart setzen, nichts anzeigen
        fresh = not os.path.exists(CONF_FILE)
        c = load_conf()
        if fresh:  # Standard-Kürzel nur nehmen, wenn GNOME sie nicht schon benutzt
            for k, *_ in ACTIONS:
                if c['kuerzel'].get(k) and find_conflict(c['kuerzel'][k], k):
                    print(f'Kürzel {accel_text(c["kuerzel"][k])} ist schon belegt, bitte in Capture ein anderes wählen.')
                    c['kuerzel'][k] = ''
        save_conf(c)
        apply_all_shortcuts(c)
        set_autostart(True)
        sys.exit(0)
    if '--aufraeumen' in sys.argv:  # vom Installer beim Entfernen
        remove_all_shortcuts()
        set_autostart(False)
        sys.exit(0)
    if not TEST:
        setup_log()
        log('Start', VERSION, ' '.join(sys.argv[1:]))
        first_run()
    sys.exit(App().run(sys.argv))
