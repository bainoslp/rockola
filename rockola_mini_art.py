"""Arte del modo mini: tarjeta redondeada, vinilo, brazo y botones (PIL), mostrados con nsimage.

Coordenadas de diseño = píxeles de la referencia (tarjeta de 862×1148); `Art(width)` las escala a puntos.
Cada capa se dibuja a 4×, se reduce a 2× (bordes suaves) y Tk 9 la muestra nítida en Retina.
"""
import os
import shutil
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk

REF_W, REF_H = 862, 1148
DISC = (406, 377)          # centro del disco
DISC_R = 290
LABEL_R = 162
PIVOT = (704, 164)
PLAY = (276, 930, 492, 1062)
PREV, NEXT = (167, 996), (601, 996)
BTN_R = 58
EXPAND = (771, 996)
LIB_BTN, QUEUE_BTN = (86, 82), (776, 82)
PILL_BOX = (60, 892, 704, 1108)  # recorte de la barra de controles con su sombra
TITLE_Y, ARTIST_Y = 737, 831


def _rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(_rgb(a), _rgb(b)))


class Art:
    def __init__(self, widget, width=320):
        self.w = widget
        self.width, self.height = width, round(width * REF_H / REF_W)
        self.k = width / REF_W                      # puntos por px de diseño
        self.retina = widget.tk.call("info", "patchlevel").startswith("9") and widget.tk.call("tk", "windowingsystem") == "aqua"
        self._dir = tempfile.mkdtemp(prefix="rk_mini_")
        self._images = {}
        self._n = 0

    def close(self):
        for name in self._images.values():
            if isinstance(name, str):
                try:
                    self.w.tk.call("image", "delete", name)
                except Exception:
                    pass
        self._images.clear()
        shutil.rmtree(self._dir, ignore_errors=True)

    # ── capas ────────────────────────────────────────────────────────────────
    def _layer(self, box):
        """Lienzo transparente a 4× que cubre `box` (diseño). Devuelve imagen y función de coordenadas."""
        s = self.k * 4
        x0, y0, x1, y1 = box
        im = Image.new("RGBA", (max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))), (0, 0, 0, 0))

        def p(*v):
            return [(n - (x0 if i % 2 == 0 else y0)) * s for i, n in enumerate(v)]
        return im, p, s

    def _tk(self, key, im):
        """Imagen Tk del tamaño en puntos de la capa 4× (con el doble de píxeles en Retina)."""
        pw, ph = max(1, round(im.width / 4)), max(1, round(im.height / 4))
        if not self.retina:
            self._images[key] = ImageTk.PhotoImage(im.resize((pw, ph), Image.Resampling.LANCZOS), master=self.w)
            return self._images[key]
        self._n += 1
        path = os.path.join(self._dir, f"{self._n}.png")
        im.resize((pw * 2, ph * 2), Image.Resampling.LANCZOS).save(path)
        name = f"rkmini_{id(self)}_{self._n}"
        self.w.tk.call("image", "create", "nsimage", name, "-source", path, "-as", "file", "-width", pw, "-height", ph)
        self._images[key] = name
        return name

    @staticmethod
    def _shadow(im, draw_fn, alpha, blur):
        sh = Image.new("L", im.size, 0)
        draw_fn(ImageDraw.Draw(sh), alpha)
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        black = Image.new("RGBA", im.size, (0, 0, 0, 0))
        black.putalpha(sh)
        im.alpha_composite(black)

    def card(self, bg, accent, light, flat=False):
        """Tarjeta + disco + píldora de controles: todo lo que no cambia."""
        key = ("card", bg, accent, light, flat)
        if key in self._images:
            return self._images[key]
        im, p, s = self._layer((0, 0, REF_W, REF_H))
        d = ImageDraw.Draw(im)
        if flat:
            d.rectangle(p(0, 0, REF_W, REF_H), fill=bg)
        else:
            d.rounded_rectangle(p(1, 1, REF_W - 1, REF_H - 1), radius=92 * s, fill=bg,
                                outline=mix(bg, "#000000", 0.14) if light else mix(bg, "#ffffff", 0.16), width=max(1, round(3 * s)))

        def circle(dr, cx, cy, r, **kw):
            dr.ellipse(p(cx - r, cy - r, cx + r, cy + r), **kw)
        cx, cy = DISC
        self._shadow(im, lambda dr, a: circle(dr, cx, cy + 14, DISC_R, fill=a), 90 if light else 150, 14 * s)
        d = ImageDraw.Draw(im)
        circle(d, cx, cy, DISC_R, fill="#c9c7c6")                    # aro metálico
        circle(d, cx, cy, DISC_R - 7, fill=accent)
        circle(d, cx, cy, DISC_R - 14, fill="#0e0d0d")
        for i, r in enumerate(range(DISC_R - 26, LABEL_R + 8, -9)):  # surcos
            circle(d, cx, cy, r, outline="#2b2929" if i % 2 else "#1d1b1b", width=max(1, round(2 * s)))
        shine = Image.new("L", im.size, 0)                           # reflejos fijos
        ds = ImageDraw.Draw(shine)
        r = DISC_R - 16
        for start in (30, 210):
            for spread, a in ((20, 12), (12, 14), (5, 16)):
                ds.pieslice(p(cx - r, cy - r, cx + r, cy + r), start + 100 - spread, start + 100 + spread, fill=a * 2)
        circle(ds, cx, cy, LABEL_R + 6, fill=0)
        white = Image.new("RGBA", im.size, (255, 255, 255, 0))
        white.putalpha(shine.filter(ImageFilter.GaussianBlur(7 * s)))
        clip = Image.new("L", im.size, 0)
        circle(ImageDraw.Draw(clip), cx, cy, r, fill=255)
        white.putalpha(ImageChops.multiply(white.getchannel("A"), clip))
        im.alpha_composite(white)

        self._pill(im, p, s, bg, light)
        return self._tk(key, im)

    def _pill(self, im, p, s, bg, light):
        """Barra de controles con anterior y siguiente (la usan la tarjeta del mini y TransportPill)."""
        def circle(dr, cx, cy, r, **kw):
            dr.ellipse(p(cx - r, cy - r, cx + r, cy + r), **kw)
        d = ImageDraw.Draw(im)
        pill = (72, 902, 692, 1086)                                  # barra de controles
        self._shadow(im, lambda dr, a: dr.rounded_rectangle(p(72, 908, 692, 1094), radius=92 * s, fill=a), 40 if light else 110, 10 * s)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(p(*pill), radius=92 * s, fill=mix(bg, "#000000", 0.035) if light else mix(bg, "#000000", 0.18),
                            outline=mix(bg, "#000000", 0.10) if light else mix(bg, "#ffffff", 0.10), width=max(1, round(4 * s)))
        ink = "#161514" if light else "#f4f2ef"
        face = mix(bg, "#ffffff", 0.55) if light else mix(bg, "#ffffff", 0.08)
        for (bx, by), sign in ((PREV, -1), (NEXT, 1)):
            self._shadow(im, lambda dr, a: circle(dr, bx, by + 5, BTN_R, fill=a), 45 if light else 120, 6 * s)
            d = ImageDraw.Draw(im)
            circle(d, bx, by, BTN_R, fill=face, outline=mix(face, "#000000", 0.14), width=max(1, round(3 * s)))
            d.polygon(p(bx - sign * 17, by - 18, bx - sign * 17, by + 18, bx + sign * 11, by), fill=ink)
            d.rounded_rectangle(p(bx + sign * 15 - 4, by - 18, bx + sign * 15 + 4, by + 18), radius=3 * s, fill=ink)

    def pill(self, bg, light):
        key = ("pill", bg, light)
        if key not in self._images:
            im, p, s = self._layer(PILL_BOX)
            self._pill(im, p, s, bg, light)
            self._tk(key, im)
        return self._images[key]

    def play_button(self, accent, playing):
        key = ("play", accent, playing)
        if key in self._images:
            return self._images[key]
        x0, y0, x1, y1 = PLAY
        im, p, s = self._layer((x0 - 30, y0 - 30, x1 + 30, y1 + 30))
        self._shadow(im, lambda dr, a: dr.rounded_rectangle(p(x0, y0 + 10, x1, y1 + 10), radius=66 * s, fill=a), 70, 9 * s)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(p(*PLAY), radius=66 * s, fill=accent, outline=mix(accent, "#ffffff", 0.18), width=max(1, round(3 * s)))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if playing:
            for dx in (-17, 7):
                d.rounded_rectangle(p(cx + dx, cy - 23, cx + dx + 11, cy + 23), radius=4 * s, fill="#ffffff")
        else:
            d.polygon(p(cx - 14, cy - 24, cx - 14, cy + 24, cx + 24, cy), fill="#ffffff")
        return self._tk(key, im)

    def label(self, cover, cover_key, accent, frame):
        """Etiqueta central girada `frame`×6° (carátula o color del acento)."""
        key = ("label", cover_key, accent, frame)
        if key in self._images:
            return self._images[key]
        r = LABEL_R
        im, p, s = self._layer((DISC[0] - r, DISC[1] - r, DISC[0] + r, DISC[1] + r))
        n = im.width
        if cover is not None:
            base = cover.convert("RGBA").resize((n, n), Image.Resampling.LANCZOS)
        else:
            base = Image.new("RGBA", (n, n), accent)
            ImageDraw.Draw(base).ellipse((n * 0.72, n * 0.46, n * 0.80, n * 0.54), fill="#fef3c7")
        base = base.rotate(-frame * 6, resample=Image.Resampling.BILINEAR)
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, n - 1, n - 1), fill=255)
        im.paste(base, (0, 0), mask)
        return self._tk(key, im)

    def spindle(self):
        if "spindle" in self._images:
            return self._images["spindle"]
        cx, cy = DISC
        im, p, s = self._layer((cx - 28, cy - 28, cx + 28, cy + 28))
        d = ImageDraw.Draw(im)
        d.ellipse(p(cx - 22, cy - 22, cx + 22, cy + 22), fill="#8d8a88")
        d.ellipse(p(cx - 18, cy - 19, cx + 17, cy + 16), fill="#cfccca")
        d.ellipse(p(cx - 12, cy - 13, cx + 2, cy + 1), fill="#f7f6f5")
        return self._tk("spindle", im)

    def arm(self, accent, step):
        """Brazo: step 0 = en reposo (fuera del disco); 1..41 = del surco exterior al interior."""
        key = ("arm", accent, step)
        if key in self._images:
            return self._images[key]
        hx, hy = (662, 512) if step == 0 else (622 - 2.0 * (step - 1), 500 - 0.9 * (step - 1))
        box = (480, 110, 780, 580)
        im, p, s = self._layer(box)
        px, py = PIVOT

        def arm_line(dr, off, **kw):
            dr.line(p(px, py + off, hx, hy - 24 + off), **kw)
        self._shadow(im, lambda dr, a: arm_line(dr, 20, fill=a, width=round(18 * s)), 70, 6 * s)
        d = ImageDraw.Draw(im)
        for r, col in ((42, "#d7d5d3"), (32, accent), (25, "#e4e2e0")):
            d.ellipse(p(px - r, py - r, px + r, py + r), fill=col)
        arm_line(d, 0, fill="#8b8886", width=round(18 * s))
        arm_line(d, 0, fill="#d9d7d5", width=round(12 * s))
        arm_line(d, -2, fill="#ffffff", width=round(3 * s))
        d.ellipse(p(px - 13, py - 13, px + 13, py + 13), fill="#b4b1af")
        d.line(p(hx + 8, hy + 8, hx + 40, hy + 17), fill="#d9d7d5", width=round(7 * s))   # asa
        d.rectangle(p(hx - 9, hy + 22, hx + 7, hy + 38), fill=accent)                     # aguja
        d.rounded_rectangle(p(hx - 19, hy - 26, hx + 16, hy + 23), radius=6 * s, fill="#c9c7c5", outline="#7d7a78", width=max(1, round(3 * s)))
        return self._tk(key, im)

    def arm_origin(self):
        return (480 * self.k, 110 * self.k)
