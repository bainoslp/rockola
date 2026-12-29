"""Columnas laterales de Lista de reproducción y Biblioteca para las vistas de reproductor (v94, estilo v95).

Las vistas dentro de la ventana principal usan las columnas reales de la app. El mini y la pantalla completa son
ventanas aparte y Tk no permite mover un widget de una ventana a otra: ahí se usa `SidePanel`, con el mismo aspecto
de tarjeta y filas de la ventana principal, sobre los mismos datos y las mismas acciones de la app.
"""
import tkinter as tk
import tkinter.font as tkfont

from PIL import Image, ImageDraw

import rockola_i18n as I18N
import rockola_mini_art as MiniArt

NAME = {"lib": "Biblioteca", "queue": "Lista"}


def round_rect(c, x0, y0, x1, y1, r, **kw):
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = (x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1,
           x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0)
    return c.create_polygon(pts, smooth=True, **kw)


def icon(c, kind, x, y, color, k=1.0):
    """Iconos de trazo: tres lomos (biblioteca), tres líneas (lista) o aspa (cerrar)."""
    kw = dict(fill=color, width=max(1.5, 1.7 * k), capstyle="round")
    if kind == "lib":
        c.create_line(x - 5 * k, y - 5 * k, x - 5 * k, y + 5 * k, **kw)
        c.create_line(x - 1 * k, y - 5 * k, x - 1 * k, y + 5 * k, **kw)
        c.create_line(x + 2.5 * k, y - 4.5 * k, x + 6 * k, y + 5 * k, **kw)
    elif kind == "queue":
        for i in (-1, 0, 1):
            c.create_line(x - 6 * k, y + i * 4.5 * k, x + 6 * k, y + i * 4.5 * k, **kw)
    else:
        c.create_line(x - 4 * k, y - 4 * k, x + 4 * k, y + 4 * k, **kw)
        c.create_line(x - 4 * k, y + 4 * k, x + 4 * k, y - 4 * k, **kw)


class Pill(tk.Canvas):
    """Botón píldora de las vistas de reproductor: con borde cuando está cerrado, relleno del acento cuando está abierto."""

    def __init__(self, master, app, text, kind, command, active=False, size=12):
        k = size / 12.0
        font = tkfont.Font(root=master, family="Helvetica", size=-round(size), weight="bold")
        w, h = font.measure(text) + round(44 * k), round(28 * k)
        super().__init__(master, width=w, height=h, bg=master["bg"], highlightthickness=0, borderwidth=0, cursor="hand2")
        self.app, self._data = app, (text, kind, active, font, w, h, k)
        self.bind("<ButtonRelease-1>", lambda _e: command())
        self.bind("<Enter>", lambda _e: self._draw(True))
        self.bind("<Leave>", lambda _e: self._draw(False))
        self._draw(False)

    def _draw(self, hover):
        s = self.app.skin
        text, kind, active, font, w, h, k = self._data
        fill = (s["accent_hover"] if hover else s["accent"]) if active else s["card_bg"]
        edge = fill if active else (s["accent"] if hover else s["sash_bg"])
        ink = "#ffffff" if active else (s["accent"] if hover else s["text_sub"])
        self.delete("all")
        round_rect(self, 1, 1, w - 1, h - 1, h / 2, fill=fill, outline=edge)
        icon(self, kind, 18 * k, h / 2, ink, k)
        self.create_text(30 * k, h / 2, text=text, anchor="w", fill=ink, font=font)


def toggle_label(parent, app, kind, is_open, command, font_size=12):
    return Pill(parent, app, I18N.tr(NAME[kind]), kind, command, is_open, font_size)


class SidePanel(tk.Frame):
    """Tarjeta con filas dibujadas (solo las visibles): carátula, texto en dos líneas y resaltado de lo que suena."""

    def __init__(self, master, app, kind, width, k=1.0, margin=10):
        c = self.col = app._panel_style()
        super().__init__(master, bg=c["win"], width=width)
        self.app, self.kind, self.k, self.m = app, kind, k, margin
        self.pack_propagate(False)
        self.card = c["lib_card"] if kind == "lib" else c["queue_card"]
        self.rows, self._all = [], []
        self._sig, self._top, self._hover = None, 0, -1
        self._fonts, self._cut = {}, {}
        self.row_h = round((52 if kind == "lib" else 48) * k)
        self.bg = tk.Canvas(self, bg=c["win"], highlightthickness=0, borderwidth=0)
        self.bg.pack(fill="both", expand=True)
        self.list = tk.Canvas(self.bg, bg=self.card, highlightthickness=0, borderwidth=0)
        self.art = MiniArt.Art(self.list)
        self.entry = None
        if kind == "lib":
            self.entry = tk.Entry(self.bg, bg=c["row"], fg=c["txt"], insertbackground=c["txt"], bd=0, highlightthickness=0,
                                  font=self._font(12))
            self.entry.bind("<KeyRelease>", lambda _e: self._filter())
        self.bg.bind("<Configure>", lambda _e: self._layout())
        self.bg.bind("<Expose>", lambda _e: self.bg.move("damage", 0, 0))
        self.list.bind("<Configure>", lambda _e: self._draw())
        self.list.bind("<Expose>", lambda _e: self.list.move("damage", 0, 0))
        self.list.bind("<Motion>", self._motion)
        self.list.bind("<Leave>", lambda _e: self._set_hover(-1))
        self.list.bind("<Button-1>", self._click)
        self.list.bind("<Double-Button-1>", lambda e: self.activate(self._row_at(e.y)))
        self.list.bind("<MouseWheel>", lambda e: self._scroll(-e.delta * (self.row_h / 3 if abs(e.delta) < 40 else 0.4)))
        self.list.bind("<TouchpadScroll>", self._touchpad)
        for seq in ("<Button-2>", "<Button-3>", "<Control-Button-1>"):
            self.list.bind(seq, self._menu)
        self.bind("<Destroy>", lambda e: self.art.close() if e.widget is self else None)
        self._art_rows = app._panel_albums()
        self._covers = {a["id"]: a["cover_path"] for a in self._art_rows}
        if kind == "lib":
            self._all = self._art_rows
            self.rows = list(self._all)
        else:
            self._tick()

    # ── dibujo ───────────────────────────────────────────────────────────────
    def _font(self, size, bold=False, serif=False):
        key = (size, bold, serif)
        if key not in self._fonts:
            self._fonts[key] = tkfont.Font(root=self, family="Georgia" if serif else "Helvetica", size=-round(size * self.k),
                                           weight="bold" if bold else "normal")
        return self._fonts[key]

    def _fit(self, text, font, width):
        key = (text, str(font), int(width))
        if key not in self._cut:
            out = text
            if font.measure(out) > width:
                while len(out) > 1 and font.measure(out + "…") > width:
                    out = out[:-1]
                out = out.rstrip() + "…"
            self._cut[key] = out
        return self._cut[key]

    def _layout(self):
        c, col, m, k = self.bg, self.col, self.m, self.k
        w, h = c.winfo_width(), c.winfo_height()
        if w < 60 or h < 60:
            return
        c.delete("all")
        c.create_rectangle(0, 0, w, h, outline="", fill="", tags="damage")
        round_rect(c, m, m, w - m, h - m, 16, fill=self.card, outline=col["edge"])
        title = I18N.tr("Biblioteca" if self.kind == "lib" else "Lista de reproducción")
        font = self._font(16, True, True)
        c.create_text(m + 16, m + 24 * k, text=title, anchor="w", fill=col["head"], font=font)
        count = len(self.rows)
        c.create_text(w - m - 16, m + 25 * k, text=str(count) if count else "", anchor="e", fill=col["sub"], font=self._font(11), tags="count")
        top = m + round(46 * k)
        if self.entry is not None:
            eh = round(30 * k)
            round_rect(c, m + 12, top, w - m - 12, top + eh, eh / 2, fill=col["row"], outline=col["edge"])
            c.create_oval(m + 23, top + eh / 2 - 6, m + 31, top + eh / 2 + 2, outline=col["sub"], width=1.5)
            c.create_line(m + 30, top + eh / 2 + 1, m + 34, top + eh / 2 + 5, fill=col["sub"], width=1.5, capstyle="round")
            c.create_window(m + 40, top + eh / 2, window=self.entry, anchor="w", width=w - 2 * m - 66)
            top += eh + 8
        c.create_window(m + 6, top, window=self.list, anchor="nw", width=w - 2 * m - 12, height=max(40, h - m - top - 10))
        c.move("damage", 0, 0)

    def _thumb(self, album_id, size):
        key = ("th", album_id, size)
        if key not in self.art._images:
            n = size * 4
            try:
                base = Image.open(self._covers[album_id]).convert("RGBA")
                side = min(base.size)
                left, top = (base.width - side) // 2, (base.height - side) // 2
                base = base.crop((left, top, left + side, top + side)).resize((n, n), Image.Resampling.LANCZOS)
            except Exception:  # sin carátula: mosaico neutro con un disco
                base = Image.new("RGBA", (n, n), self.col["edge"])
                d = ImageDraw.Draw(base)
                d.ellipse((n * 0.22, n * 0.22, n * 0.78, n * 0.78), fill=self.col["sub"])
                d.ellipse((n * 0.44, n * 0.44, n * 0.56, n * 0.56), fill=self.col["edge"])
            mask = Image.new("L", (n, n), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, n - 1, n - 1), radius=n // 8, fill=255)
            im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            im.paste(base, (0, 0), mask)
            self.art._tk(key, im)
        return self.art._images[key]

    def _max_top(self):
        return max(0, len(self.rows) * self.row_h - self.list.winfo_height())

    def _draw(self):
        cv, col, k, h = self.list, self.col, self.k, self.row_h
        w, height = cv.winfo_width(), cv.winfo_height()
        if w < 40:
            return
        self._top = max(0, min(self._top, self._max_top()))
        cv.delete("all")
        cv.create_rectangle(0, 0, w, height, outline="", fill="", tags="damage")
        if not self.rows:
            msg = "La lista está vacía" if self.kind == "queue" else "Sin resultados"
            cv.create_text(w / 2, 40, text=I18N.tr(msg), fill=col["sub"], font=self._font(12))
        size = round((40 if self.kind == "lib" else 34) * k)
        first = int(self._top // h)
        for i in range(first, min(len(self.rows), first + int(height // h) + 2)):
            y = i * h - self._top
            mid = y + h / 2
            cur = self.kind == "queue" and i == self.app.queue_index
            if cur or i == self._hover:
                round_rect(cv, 2, y + 2, w - 2, y + h - 2, 9, fill=col["sel"] if cur else col["row"], outline="")
            if self.kind == "lib":
                a = self.rows[i]
                main, sub = a["artist"] or "—", a["title"] + (f"  ({a['year']})" if a["year"] else "")
                tx, tw = 10, w - size - 32
                cv.create_image(w - 8 - size, mid - size / 2, anchor="nw", image=self._thumb(a["id"], size))
                if i != self._hover and i + 1 < len(self.rows):
                    cv.create_line(10, y + h - 1, w - 8, y + h - 1, fill=col["edge"])
            else:
                t = self.rows[i]
                main, sub = t["title"], t.get("artist") or ""
                if cur:
                    cv.create_line(5, y + 11, 5, y + h - 11, fill=col["accent"], width=3, capstyle="round")
                cv.create_image(14, mid - size / 2, anchor="nw", image=self._thumb(t.get("album_id"), size))
                tx = 14 + size + 10
                tw = w - tx - 28
                if i == self._hover:
                    icon(cv, "close", w - 16, mid, col["sub"])
            f1, f2 = self._font(13 if self.kind == "lib" else 12, True), self._font(11)
            cv.create_text(tx, mid - 8 * k, text=self._fit(main, f1, tw), anchor="w", fill=col["accent"] if cur else col["txt"], font=f1)
            cv.create_text(tx, mid + 9 * k, text=self._fit(sub, f2, tw), anchor="w", fill=col["sub"], font=f2)
        total = len(self.rows) * h
        if total > height:  # indicador de desplazamiento fino
            bar = max(24, height * height / total)
            y = (height - bar) * self._top / max(1, total - height)
            cv.create_line(w - 2, y + 2, w - 2, y + bar - 2, fill=col["edge"], width=3, capstyle="round")
        cv.move("damage", 0, 0)

    # ── datos ────────────────────────────────────────────────────────────────
    def _filter(self):
        q = self.entry.get().strip().lower()
        self.rows = [a for a in self._all if not q or q in f"{a['title']} {a['artist']}".lower()]
        self._top = 0
        self.bg.itemconfigure("count", text=str(len(self.rows)))
        self._draw()

    def _tick(self):
        if not self.winfo_exists():
            return
        app = self.app
        sig = (app.queue_index, tuple((id(x), x.get("title")) for x in app.play_queue))
        if sig != self._sig:
            self._sig = sig
            self.rows = list(app.play_queue)
            y, h = app.queue_index * self.row_h, self.list.winfo_height()
            if h > 40 and not self._top <= y <= self._top + h - self.row_h:
                self._top = max(0, y - self.row_h)
            self.bg.itemconfigure("count", text=str(len(self.rows)) if self.rows else "")
            self._draw()
        self.after(400, self._tick)

    # ── interacción ──────────────────────────────────────────────────────────
    def _row_at(self, y):
        i = int((y + self._top) // self.row_h)
        return i if 0 <= i < len(self.rows) else -1

    def _set_hover(self, i):
        if i != self._hover:
            self._hover = i
            self._draw()

    def _motion(self, e):
        i = self._row_at(e.y)
        self.list.configure(cursor="hand2" if i >= 0 else "")
        self._set_hover(i)

    def _scroll(self, dy):
        top = max(0, min(self._top + dy, self._max_top()))
        if top != self._top:
            self._top = top
            self._draw()
        return "break"

    def _touchpad(self, e):
        _dx, dy = (int(v) for v in self.tk.call("tk::PreciseScrollDeltas", e.delta))
        return self._scroll(-dy) if dy else "break"

    def _click(self, e):
        i = self._row_at(e.y)
        if self.kind == "queue" and i >= 0 and e.x >= self.list.winfo_width() - 28:
            self.app._remove_from_queue(i)

    def activate(self, i):
        if not 0 <= i < len(self.rows):
            return
        if self.kind == "queue":
            self.app._play_queue_index(i)
        else:
            self.app.select_album(self.rows[i]["id"])
            self.app.play_entire_album()

    def _menu(self, e):
        i = self._row_at(e.y)
        if i < 0:
            return
        m = self.app._themed_menu(self)
        m.add_command(label="▶ Reproducir ahora", command=lambda: self.activate(i))
        if self.kind == "lib":
            m.add_command(label="+ Añadir a la lista", command=lambda a=self.rows[i]["id"]: self.app._panel_enqueue(a))
        else:
            m.add_command(label="✕ Quitar de la lista", command=lambda: self.app._remove_from_queue(i))
        m.tk_popup(e.x_root, e.y_root)
