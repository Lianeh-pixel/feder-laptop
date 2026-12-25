

    # ---------- 6 · Drucken
    def pick_file(self):
        d = Gtk.FileDialog(title='Datei zum Drucken wählen')
        f = Gtk.FileFilter()
        f.set_name('PDF, Bilder und Text')
        for m in ('application/pdf', 'image/*', 'text/plain'):
            f.add_mime_type(m)
        store = Gio.ListStore.new(Gtk.FileFilter)
        store.append(f)
        d.set_filters(store)
        docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
        if docs and os.path.isdir(docs):
            d.set_initial_folder(Gio.File.new_for_path(docs))

        def done(dlg, res):
            try:
                gf = dlg.open_finish(res)
            except GLib.Error:
                return
            if gf and gf.get_path():
                self.show_print(gf.get_path())
        d.open(self, None, done)

    def default_opts(self):
        o = {'copies': 1, 'pages': '', 'pages_label': 'Alle', 'nup': 1, 'color': True, 'quality': 'Normal', 'saver': False,
             'media': 'A4', 'media_type': 'Normal', 'landscape': False, 'scaling': 'Anpassen', 'sides': 'Aus'}
        o.update(self.conf.get('print', {}))
        o['copies'], o['pages'], o['pages_label'] = 1, '', 'Alle'
        return o

    def show_print(self, path, target=None):
        if not path or not os.path.exists(path):
            return self.show_home()
        self.doc = Document(path)
        if not hasattr(self, 'opts') or getattr(self, 'opts_path', None) != path:
            self.opts = self.default_opts()
            self.opts_path = path
            self.target = (self.cur['name'] if self.cur and self.cur['state'] != 'offline' else '__pdf__')
            if self.cur and self.cur['duplex'] and 'sides' not in self.conf.get('print', {}):
                self.opts['sides'] = 'Lange Seite'
        if target:
            self.target = target
        self.render_print()

    def render_print(self):
        o, doc = self.opts, self.doc
        prn = next((p for p in self.printers if p['name'] == self.target), None)
        if prn and 'state' not in prn and not TEST:
            printer_status(prn)
        is_pdf = self.target == '__pdf__'
        root = Gtk.Overlay()
        main = vbox(margin_top=70)
        main.append(label(doc.name, 'h1', ellipsize=Pango.EllipsizeMode.MIDDLE, max_width_chars=40))
        src = os.path.dirname(doc.path)
        n = doc.n_pages
        main.append(label(f'{n} Seite{"n" if n != 1 else ""} · aus {nice_dir(src) or "/"}', 'lead', margin_top=6))
        body = hbox(0, margin_top=26)
        left = vbox(margin_start=24)
        self.preview = Preview(doc, on_page=lambda i: setattr(self.dots, 'cur', i) or self.dots.queue_draw())
        left.append(self.preview)
        self.dots = Dots(n)
        self.dots.set_margin_top(4)
        left.append(self.dots)
        body.append(left)

        def upd(key, conv=None):
            def f(v):
                o[key] = conv(v) if conv else v
                self.conf['print'] = {k: o[k] for k in ('nup', 'color', 'quality', 'saver', 'media', 'media_type', 'landscape', 'scaling', 'sides')}
                save_conf(self.conf)
                self.render_print()
            return f
        # Drucker-Auswahl
        popts = []
        for p in self.printers:
            st = p.get('state')
            sub = (connection_of(p.get('uri')) + ' · ' + ('bereit' if st in ('idle', 'printing') else 'nicht verbunden' if st == 'offline' else 'bereit' if st is None else 'Problem')).strip(' ·')
            popts.append((p['info'], sub, 'printer', P, p['name']))
        popts.append(('Als PDF drucken', 'Speichert eine PDF-Datei', 'file', R, '__pdf__'))
        popts.append(('Drucker hinzufügen …', None, 'plus', '#5D6D6E', '__add__'))
        cur_label = 'Als PDF' if is_pdf else (prn['info'] if prn else '—')

        def pick_target(v):
            if v == '__add__':
                return self.show_connect(lambda: self.show_print(self.doc.path))
            self.target = v
            self.render_print()
        c1 = vbox(margin_start=16)
        c1.set_size_request(282, -1)
        c1.append(sec_label('Druck'))
        c1.append(opt_row('printer', P, 'Drucker', choice(popts, cur_label, pick_target)))
        c1.append(opt_row('copies', P, 'Kopien', choice([str(i) for i in range(1, 11)] + ['15', '20'], str(o['copies']), upd('copies', int))))
        c1.append(opt_row('pages', P, 'Seiten', self.pages_choice()))
        c1.append(opt_row('grid', P, 'Seiten pro Blatt', choice(['1', '2', '4', '6', '9'], str(o['nup']), upd('nup', int))))
        can_color = is_pdf or not prn or prn.get('color', True)
        c1.append(opt_row('palette', R, 'Farbe', choice(['Farbe', 'Schwarzweiß'], 'Farbe' if o['color'] and can_color else 'Schwarzweiß',
                                                        upd('color', lambda v: v == 'Farbe'), sensitive=can_color)))
        c1.append(opt_row('spark', O, 'Qualität', choice(list(QUALITY), 'Entwurf' if o['saver'] else o['quality'], upd('quality'), sensitive=not o['saver'])))
        c1.append(opt_row('leaf', P, 'Toner sparen', switch(o['saver'], upd('saver'), sensitive=not is_pdf)))
        body.append(c1)
        c2 = vbox(margin_start=36)
        c2.set_size_request(270, -1)
        c2.append(sec_label('Papier'))
        media = [m for m, kw in MEDIA if not prn or not prn.get('media') or kw in prn['media'] or m == 'A4']
        c2.append(opt_row('size', P, 'Papierformat', choice(media, o['media'], upd('media'))))
        mtypes = [m for m, kw in MEDIA_TYPES if not prn or not prn.get('media_types') or kw in prn['media_types'] or m == 'Normal']
        c2.append(opt_row('layers', P, 'Papierart', choice(mtypes, o['media_type'], upd('media_type'), sensitive=not is_pdf)))
        c2.append(opt_row('orient', P, 'Ausrichtung', choice(['Hoch', 'Quer'], 'Quer' if o['landscape'] else 'Hoch', upd('landscape', lambda v: v == 'Quer'))))
        c2.append(opt_row('scale', O, 'Skalierung', choice(list(SCALING), o['scaling'], upd('scaling'))))
        can_duplex = not is_pdf and (not prn or prn.get('duplex', True))
        c2.append(opt_row('duplex', R, 'Beidseitig', choice(list(SIDES), o['sides'] if can_duplex else 'Aus', upd('sides'), sensitive=can_duplex)))
        body.append(c2)
        main.append(body)
        root.set_child(main)
        btn = button('Als PDF speichern' if is_pdf else 'Drucken', 'main', 300, glyph='file' if is_pdf else 'printer')
        btn.connect('clicked', lambda *_: self.do_print())
        root.add_overlay(self.button_row([btn], halign=Gtk.Align.END, margin_end=48))
        self.show('print', root, back=self.show_home)

    def pages_choice(self):
        o = self.opts
        n = self.doc.n_pages
        opts = ['Alle', 'Diese Seite', 'Ungerade', 'Gerade', 'Eigene Auswahl …']
        mb = choice(opts, o['pages_label'], lambda v: self.set_pages(v))
        return mb

    def set_pages(self, v):
        o, n = self.opts, self.doc.n_pages
        if v == 'Alle':
            o['pages'], o['pages_label'] = '', 'Alle'
        elif v == 'Diese Seite':
            p = self.preview.page + 1
            o['pages'], o['pages_label'] = str(p), f'Seite {p}'
        elif v in ('Ungerade', 'Gerade'):
            start = 1 if v == 'Ungerade' else 2
            o['pages'], o['pages_label'] = ','.join(str(i) for i in range(start, n + 1, 2)) or '1', v
        else:
            d = Adw.AlertDialog(heading='Welche Seiten?', body=f'Zum Beispiel 1-3, 5 (das Dokument hat {n} Seiten)')
            e = Gtk.Entry(text=o['pages'])
            e.add_css_class('line')
            d.set_extra_child(e)
            d.add_response('no', 'Abbrechen')
            d.add_response('ok', 'Übernehmen')
            d.set_default_response('ok')

            def answered(dlg, res):
                t = re.sub(r'\s+', '', e.get_text())
                if res == 'ok' and re.fullmatch(r'\d+(-\d+)?(,\d+(-\d+)?)*', t):
                    o['pages'], o['pages_label'] = t, t
                self.render_print()
            d.connect('response', answered)
            d.present(self)
            return
        self.render_print()

    def do_print(self):
        o, doc = self.opts, self.doc
        if TEST:
            return
        if self.target == '__pdf__':
            d = Gtk.FileDialog(title='Als PDF speichern', initial_name=os.path.splitext(doc.name)[0] + '.pdf')
            docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
            if docs and os.path.isdir(docs):
                d.set_initial_folder(Gio.File.new_for_path(docs))

            def done(dlg, res):
                try:
                    gf = dlg.save_finish(res)
                except GLib.Error:
                    return
                ok, err = print_to_pdf(doc.path, o, gf.get_path())
                if ok:
                    self.toast('Als PDF gespeichert', nice_dir(gf.get_path()))
                    self.show_home()
                else:
                    self.toast('Speichern hat nicht geklappt', err.strip().splitlines()[-1] if err.strip() else '')
            d.save(self, None, done)
            return
        jid, out = submit(self.target, doc.path, o, doc.name)
        if not jid:
            return self.toast('Drucken hat nicht geklappt', out.strip().splitlines()[-1] if out.strip() else '')
        total = (len(self.pages_list(o['pages'], doc.n_pages)) if o['pages'] else doc.n_pages)
        total = math.ceil(total / o['nup']) * o['copies']
        self.show_printing(jid, doc.name, total)

    @staticmethod
    def pages_list(spec, n):
        res = []
        for part in spec.split(','):
            if '-' in part:
                a, b = part.split('-')
                res += list(range(int(a), min(int(b), n) + 1))
            elif part:
                res.append(int(part))
        return res

    # ---------- 7 · Druckt
    def show_printing(self, jid, title, total, done_pages=None, finished=False):
        self.watch_job = jid
        prn = jid.rsplit('-', 1)[0]
        if finished:
            ring = Ring(pct=100, child=icon('check', P, 56, 2))
            page = self.centered(ring, 'Fertig gedruckt', [title], top=96)
            self.show('printing', page, back=self.show_home)
            GLib.timeout_add_seconds(3, lambda: self.page == 'printing' and self.refresh(then=self.show_home) and False)
            return
        inner = vbox(valign=Gtk.Align.CENTER)
        if done_pages is not None and total:
            num = hbox(0, halign=Gtk.Align.CENTER)
            num.append(label(str(min(done_pages, total)), 'pct'))
            num.append(label(f' / {total}', 'pctsign', valign=Gtk.Align.END, margin_bottom=12))
            inner.append(num)
            inner.append(label('Seiten', 'small'))
            ring = Ring(pct=100 * min(done_pages, total) / total, colors=(P, '#B07D1A'), child=inner)
        else:
            ring = Ring(pct=None, spin=True, child=printer_picture(size=100))
        waiting = [j for j in (jobs(prn) if not TEST else [{'id': 'L-13', 'title': 'Rechnung_2026-12-25.pdf', 'active': False}]) if j['id'] != jid]
        extra = vbox(margin_top=22)
        for j in waiting[:3]:
            r = hbox(16, halign=Gtk.Align.CENTER)
            r.append(icon('file', 'muted', 22))
            tx = vbox(1)
            tx.append(label(j['title'], 'rowname', xalign=0))
            tx.append(label('Wartet', 'small', xalign=0))
            r.append(tx)
            extra.append(r)
        cancel = button('Abbrechen', 'second', 240)
        cancel.connect('clicked', lambda *_: (cancel_job(jid), self.refresh(then=self.show_home)))
        page = self.centered(ring, f'Druckt {title}', ['Wird gerade gedruckt'], [cancel], extra=extra, top=96)
        self.show('printing', page, back=self.show_home)
        if not TEST:
            GLib.timeout_add_seconds(2, self.check_job, jid, title, total, done_pages)

    def check_job(self, jid, title, total, last):
        if self.page != 'printing' or self.watch_job != jid:
            return False

        def work():
            state, done = job_progress(jid)
            GLib.idle_add(after, state, done)

        def after(state, done):
            if self.page != 'printing' or self.watch_job != jid:
                return False
            if state in ('completed', 'gone'):
                self.show_printing(jid, title, total, finished=True)
            elif state in ('canceled', 'aborted'):
                self.refresh(then=self.show_home)
            elif state == 'stopped':
                self.refresh(then=self.show_home)  # Startseite zeigt dann das Problem
            elif done != last:
                self.show_printing(jid, title, total, done)
            else:
                GLib.timeout_add_seconds(2, self.check_job, jid, title, total, last)
            return False
        threading.Thread(target=work, daemon=True).start()
        return False

    # ---------- 4 · Scannen
    def show_scan(self, scanning=False, status=None, pct=None):
        sc = self.scanner_list or []
        if not sc:
            return self.toast('Kein Scanner gefunden', 'Der Drucker muss eingeschaltet und im selben WLAN sein.')
        conf = self.conf.setdefault('scan', {'art': 'Dokument', 'farbe': 'Grau', 'ocr': True})
        dev = conf.get('dev') if conf.get('dev') in [s['dev'] for s in sc] else sc[0]['dev']
        root = Gtk.Overlay()
        body = hbox(0, margin_top=118, halign=Gtk.Align.CENTER)
        last = self.scan_pages[-1][0] if self.scan_pages else None
        prev = ScanPreview(last, scanning)
        prev.set_margin_end(80)
        prev.set_valign(Gtk.Align.START)
        body.append(prev)
        right = vbox()
        right.set_size_request(440, -1)
        right.append(label('Scannen', 'h1', xalign=0))
        n = len(self.scan_pages)
        right.append(label(status or (f'Seite {n + 1} wird gescannt …' if scanning else ('Lege das Blatt auf die Glasplatte.' if not n else f'{n} Seite{"n" if n > 1 else ""} gescannt, lege die nächste auf.')),
                           'lead', xalign=0, margin_top=8))
        rows = vbox(margin_top=18)

        def upd(k):
            def f(v):
                conf[k] = v
                save_conf(self.conf)
            return f
        if len(sc) > 1:
            rows.append(opt_row(None, None, 'Scanner', choice([(s['name'], None, None, None, s['dev']) for s in sc],
                                                              next(s['name'] for s in sc if s['dev'] == dev), lambda v: (upd('dev')(v), self.show_scan())), height=54))
        rows.append(opt_row(None, None, 'Art', seg(['Dokument', 'Foto'], conf['art'], upd('art')), height=54))
        rows.append(opt_row(None, None, 'Farbe', seg(['Farbe', 'Grau', 'S/W'], conf['farbe'], upd('farbe')), height=54))
        has_ocr = bool(shutil.which('ocrmypdf')) or TEST
        rows.append(opt_row(None, None, 'Text erkennen', switch(conf['ocr'] and has_ocr, upd('ocr'), sensitive=has_ocr), height=58,
                            sub='PDF wird durchsuchbar' if has_ocr else 'ocrmypdf ist nicht installiert'))
        folder = Gtk.Button()
        folder.add_css_class('value')
        fb = hbox(8)
        fb.append(icon('cloud' if (cloud_dir() or '~') in default_scan_dir() else 'folder', P, 18))
        fb.append(Gtk.Label(label=nice_dir(default_scan_dir()) if not TEST else 'Cloud / Scans'))
        fb.append(icon('chev', 'muted', 16))
        folder.set_child(fb)
        folder.connect('clicked', lambda *_: self.pick_scan_dir())
        rows.append(opt_row(None, None, 'Speichern in', folder, height=54))
        for r in rows:
            r.set_sensitive(not scanning)
        right.append(rows)
        if scanning and pct is not None:
            pb = Gtk.ProgressBar(fraction=pct / 100, margin_top=18)
            pb.add_css_class('thin')
            right.append(pb)
        body.append(right)
        root.set_child(body)
        if scanning:
            b = button('Abbrechen', 'second', 210)
            b.connect('clicked', lambda *_: self.cancel_scan())
            btns = [b]
        else:
            b = button('Scannen', 'main', 210, glyph='scan')
            b.connect('clicked', lambda *_: self.start_scan(dev))
            btns = [b]
            if self.scan_pages:
                b2 = button('Fertig', 'second', 210)
                b2.connect('clicked', lambda *_: self.show_scan_done())
                btns = [b2, b]
        row = self.button_row(btns, halign=Gtk.Align.START)
        row.set_margin_start(max(0, 500 - 60))
        root.add_overlay(row)
        self.show('scan', root, back=None if scanning else self.leave_scan)

    def leave_scan(self):
        if self.scan_pages:
            return self.show_scan_done()
        self.show_home()

    def pick_scan_dir(self):
        d = Gtk.FileDialog(title='Ordner für Scans')
        cur = default_scan_dir()
        if os.path.isdir(cur):
            d.set_initial_folder(Gio.File.new_for_path(cur))

        def done(dlg, res):
            try:
                gf = dlg.select_folder_finish(res)
            except GLib.Error:
                return
            self.conf['scan_dir'] = gf.get_path()
            save_conf(self.conf)
            self.show_scan()
        d.select_folder(self, None, done)

    def start_scan(self, dev):
        conf = self.conf['scan']
        mode = {'Farbe': 'Color', 'Grau': 'Gray', 'S/W': 'Lineart'}[conf['farbe']]
        dpi = 600 if conf['art'] == 'Foto' else 300
        out = os.path.join(self.scan_tmp, f'seite-{len(self.scan_pages) + 1:03d}-{int(time.time())}.png')
        self.scan_proc = []
        self.show_scan(scanning=True, pct=0)

        def prog(p):
            GLib.idle_add(lambda: self.page == 'scan' and self.show_scan(scanning=True, pct=p) and False)

        def work():
            code, err = scan_page(dev, mode, dpi, out, prog, self.scan_proc)
            GLib.idle_add(done, code, err)

        def done(code, err):
            if code == 0 and os.path.exists(out) and os.path.getsize(out) > 0:
                self.scan_pages.append((out, dpi))
                self.show_scan_done()
            else:
                self.show_scan()
                if self.scan_proc and self.scan_proc[0].returncode not in (-15,):
                    self.toast('Scannen hat nicht geklappt', err.splitlines()[-1] if err else 'Ist der Drucker an?')
            return False
        threading.Thread(target=work, daemon=True).start()

    def cancel_scan(self):
        for p in self.scan_proc:
            try:
                p.terminate()
            except Exception:
                pass

    # ---------- 5 · Scan fertig
    def show_scan_done(self, saving=None):
        pages = self.scan_pages
        if not pages:
            return self.show_scan()
        root = Gtk.Overlay()
        col = vbox(halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=96)
        n = len(pages)
        self.scan_name = getattr(self, 'scan_name', None) or datetime.datetime.now().strftime('Scan_%Y-%m-%d_%H-%M.pdf')
        col.append(label(f'{n} Seite{"n" if n > 1 else ""} gescannt', 'h1'))
        col.append(label(saving or self.scan_name, 'lead', margin_top=8))
        thumbs = hbox(34, halign=Gtk.Align.CENTER, margin_top=40)
        for i, (png, dpi) in enumerate(pages[-5:] if n > 5 else pages):
            idx = i + max(0, n - 5)
            t = vbox()
            pic = ScanPreview(png, False, w=118, h=162, thumb=True, selected=idx == n - 1)
            t.append(pic)
            t.append(label(f'Seite {idx + 1}', 'small', margin_top=12))
            self.thumb_menu(pic, idx)
            thumbs.append(t)
        add = Gtk.Button()
        add.add_css_class('tile')
        ab = vbox()
        dash = Gtk.DrawingArea()
        dash.set_size_request(118, 162)
        dash.set_draw_func(self.draw_dashed)
        ab.append(dash)
        ab.append(label('Seite dazu', 'small', margin_top=12))
        add.set_child(ab)
        add.connect('clicked', lambda *_: self.show_scan())
        add.set_sensitive(saving is None)
        thumbs.append(add)
        col.append(thumbs)
        col.append(label('Rechtsklick auf eine Seite zum Drehen oder Löschen', 'note', margin_top=26))
        root.set_child(col)
        b1 = button('Nochmal scannen', 'second', 240)
        b1.connect('clicked', lambda *_: self.discard_scan())
        b2 = button('Als PDF speichern', 'main', 240)
        b2.connect('clicked', lambda *_: self.save_scan())
        for b in (b1, b2):
            b.set_sensitive(saving is None)
        root.add_overlay(self.button_row([b1, b2]))
        self.show('scandone', root, back=None if saving else self.ask_discard)

    def draw_dashed(self, area, cr, w, h, *_):
        cr.set_source_rgb(*hexrgb('#C5D0CF'))
        cr.set_line_width(2)
        cr.set_dash([6, 5])
        cr.rectangle(1, 1, w - 2, h - 2)
        cr.stroke()
        cr.set_dash([])
        cr.set_source_rgb(*hexrgb('#5D6D6E'))
        cr.set_line_width(1.8)
        cr.move_to(w / 2 - 12, h / 2)
        cr.line_to(w / 2 + 12, h / 2)
        cr.move_to(w / 2, h / 2 - 12)
        cr.line_to(w / 2, h / 2 + 12)
        cr.stroke()

    def thumb_menu(self, widget, idx):
        pop = Gtk.Popover(has_arrow=False)
        pop.add_css_class('choices')
        col = vbox(2)
        for text, glyph, color, cb in (('Drehen', 'rotate', P, lambda: self.rotate_page(idx)), ('Löschen', 'trash', R, lambda: self.delete_page(idx))):
            b = Gtk.Button()
            b.add_css_class('choice')
            rr = hbox(12)
            rr.append(icon(glyph, color, 20))
            rr.append(label(text, 'optname', xalign=0))
            b.set_child(rr)
            b.connect('clicked', lambda *_x, cb=cb: (pop.popdown(), cb()))
            col.append(b)
        pop.set_child(col)
        pop.set_parent(widget)
        g = Gtk.GestureClick(button=3)
        g.connect('pressed', lambda *_: pop.popup())
        widget.add_controller(g)

    def rotate_page(self, idx):
        png, dpi = self.scan_pages[idx]
        pb = GdkPixbuf.Pixbuf.new_from_file(png).rotate_simple(GdkPixbuf.PixbufRotation.CLOCKWISE)
        pb.savev(png, 'png', [], [])
        self.show_scan_done()

    def delete_page(self, idx):
        png, dpi = self.scan_pages.pop(idx)
        try:
            os.remove(png)
        except OSError:
            pass
        self.show_scan_done() if self.scan_pages else self.show_scan()

    def ask_discard(self):
        d = Adw.AlertDialog(heading='Scan verwerfen?', body='Die gescannten Seiten sind noch nicht gespeichert.')
        d.add_response('no', 'Zurück')
        d.add_response('yes', 'Verwerfen')
        d.set_response_appearance('yes', Adw.ResponseAppearance.DESTRUCTIVE)
        d.connect('response', lambda dlg, res: res == 'yes' and (self.clear_scan(), self.show_home()))
        d.present(self)

    def clear_scan(self):
        for png, dpi in self.scan_pages:
            try:
                os.remove(png)
            except OSError:
                pass
        self.scan_pages = []
        self.scan_name = None

    def discard_scan(self):
        self.clear_scan()
        self.show_scan()

    def save_scan(self):
        folder = default_scan_dir()
        name = self.scan_name
        ocr = self.conf.get('scan', {}).get('ocr') and shutil.which('ocrmypdf')
        self.show_scan_done(saving='Wird gespeichert …' if not ocr else 'Text wird erkannt …')

        def work():
            try:
                os.makedirs(folder, exist_ok=True)
                out = os.path.join(folder, name)
                base, i = out[:-4], 2
                while os.path.exists(out):
                    out = f'{base}_{i}.pdf'
                    i += 1
                tmp = os.path.join(self.scan_tmp, 'scan.pdf')
                dpi = self.scan_pages[0][1]
                pages_to_pdf([p for p, d in self.scan_pages], dpi, tmp)
                if ocr:
                    ocr_pdf(tmp)
                shutil.copyfile(tmp, out)
                GLib.idle_add(done, out, None)
            except Exception as e:
                GLib.idle_add(done, None, str(e))

        def done(out, err):
            if out:
                self.clear_scan()
                self.show_home()
                d = Adw.AlertDialog(heading='Gespeichert', body=f'{os.path.basename(out)}\nin {nice_dir(os.path.dirname(out))}')
                d.add_response('ok', 'OK')
                d.add_response('open', 'Ordner öffnen')
                d.connect('response', lambda dlg, res: res == 'open' and Gio.AppInfo.launch_default_for_uri(GLib.filename_to_uri(os.path.dirname(out)), None))
                d.present(self)
            else:
                self.show_scan_done()
                self.toast('Speichern hat nicht geklappt', err)
            return False
        threading.Thread(target=work, daemon=True).start()

    # ---------- Testansichten für Bildschirmfotos
    def test_view(self):
        v = TEST
        sample = os.environ.get('FEDER_PRINTER_FILE', '')
        if v in ('scannen', 'scanfertig'):
            for i in range(3 if v == 'scanfertig' else 0):
                self.scan_pages.append((os.environ.get('FEDER_PRINTER_SCAN', ''), 300))
        {'start': self.show_home, 'ohne': self.show_home, 'aus': self.show_home, 'problem': self.show_home,
         'verbinden': lambda: self.show_connect(self.show_home), 'drucker': self.show_printers, 'toner': self.show_toner,
         'auftraege': self.show_jobs, 'drucken': lambda: self.show_print(sample),
         'druckt': lambda: self.show_printing('Laserdrucker-12', 'Bewerbung.pdf', 4, 2),
         'scannen': lambda: self.show_scan(scanning=True, pct=45),
         'scanfertig': self.show_scan_done}.get(v, self.show_home)()
        return False


JOB_TEST = '''{
 NAME "job"
 OPERATION Get-Job-Attributes
 GROUP operation-attributes-tag
 ATTR charset attributes-charset utf-8
 ATTR naturalLanguage attributes-natural-language en
 ATTR uri printer-uri $uri
 ATTR integer job-id $job_id
 ATTR keyword requested-attributes job-state,job-impressions-completed,job-media-sheets-completed
}
'''


def job_progress(jid):
    """(Zustand, fertige Seiten) eines Auftrags über IPP bei CUPS."""
    prn, num = jid.rsplit('-', 1)
    tf = os.path.join(tempfile.gettempdir(), 'feder-printer-job.test')
    try:
        open(tf, 'w').write(JOB_TEST)
    except OSError:
        pass
    code, out = run_out(['ipptool', '-tv', '-d', f'job_id={num}', f'ipp://localhost/printers/{prn}', tf], timeout=10)
    a = parse_ipptool(out)
    st = a.get('job-state', '')
    if not st:
        code, out = run_out(['lpstat', '-o', prn])
        return ('pending' if jid in out else 'gone'), None
    state = {'3': 'pending', '4': 'held', '5': 'processing', '6': 'stopped', '7': 'canceled', '8': 'aborted', '9': 'completed'}.get(st, st)
    done = a.get('job-impressions-completed') or a.get('job-media-sheets-completed')
    return state, int(done) if done and done.isdigit() and int(done) > 0 else None


class ScanPreview(Gtk.DrawingArea):
    """Gescannte Seite (oder leeres Blatt). Beim Scannen läuft eine Lichtlinie über das Blatt."""

    def __init__(self, png, scanning, w=230, h=316, thumb=False, selected=False):
        super().__init__()
        self.png, self.scanning, self.thumb, self.selected = png, scanning, thumb, selected
        self.pix = None
        if png and os.path.exists(png):
            try:
                self.pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(png, w * 2, h * 2, True)
            except GLib.Error:
                pass
        self.set_size_request(w + (12 if thumb else 0), h + 12)
        self.set_draw_func(self.draw)
        if scanning:
            self.add_tick_callback(lambda wd, clock: (self.queue_draw(), True)[1])

    def draw(self, area, cr, W, H, *_):
        w, h = W - (12 if self.thumb else 0), H - 12
        x, y = (W - w) / 2, 4
        for i in range(8, 0, -1):
            cr.set_source_rgba(.12, .17, .18, .014)
            cr.rectangle(x - i + 1, y - i + 6, w + 2 * i - 2, h + 2 * i - 2)
            cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(x, y, w, h)
        cr.fill()
        if self.pix and not self.scanning:
            s = min(w / self.pix.get_width(), h / self.pix.get_height())
            cr.save()
            cr.translate(x + (w - self.pix.get_width() * s) / 2, y + (h - self.pix.get_height() * s) / 2)
            cr.scale(s, s)
            Gdk.cairo_set_source_pixbuf(cr, self.pix, 0, 0)
            cr.paint()
            cr.restore()
        else:
            cr.set_source_rgba(*hexrgb(K), .85)
            cr.rectangle(x + w * .1, y + h * .08, w * .55, h * .03)
            cr.fill()
            cr.set_source_rgb(*hexrgb('#D5DCDB'))
            for i, ww in enumerate((40, 0, 100, 94, 98, 70, 0, 100, 88, 96, 60, 0, 100, 92, 45)):
                if ww:
                    cr.rectangle(x + w * .1, y + h * .15 + i * h * .05, w * .8 * ww / 100, h * .016)
                    cr.fill()
        if self.scanning:
            t = (time.monotonic() % 2.4) / 2.4
            ly = y + h * (t if t < .5 else 1 - t) * 2
            g = cairo.LinearGradient(0, ly - 14, 0, ly + 14)
            g.add_color_stop_rgba(0, .106, .549, .569, 0)
            g.add_color_stop_rgba(.5, .106, .549, .569, .45)
            g.add_color_stop_rgba(1, .106, .549, .569, 0)
            cr.set_source(g)
            cr.rectangle(x, ly - 14, w, 28)
            cr.fill()
            cr.set_source_rgb(*hexrgb('#1B8C91'))
            cr.rectangle(x, ly - 1.5, w, 3)
            cr.fill()
        if self.selected:
            cr.set_source_rgb(*hexrgb('#1B8C91'))
            cr.set_line_width(2.5)
            cr.rectangle(x - 5, y - 5, w + 10, h + 10)
            cr.stroke()


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_OPEN)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS, len(CSS))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)

    def do_activate(self):
        win = self.get_active_window() or Window(self)
        win.present()

    def do_open(self, files, n, hint):
        path = files[0].get_path() if files else None
        win = self.get_active_window()
        if win:
            win.show_print(path)
        else:
            win = Window(self, open_file=path)
        win.present()


if __name__ == '__main__':
    if '--version' in sys.argv:
        print('Printer', VERSION)
        sys.exit(0)
    sys.exit(App().run([a for a in sys.argv if a != '--version']))
