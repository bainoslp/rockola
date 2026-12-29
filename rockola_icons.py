"""Iconos vectoriales de Rockola (SVG 24×24, fondo transparente, trazo 1.8 redondeado).

Sustituyen a los símbolos Unicode/emoji de los CTkButton sin tocar la lógica ni el diseño:
el texto que la app pone y lee (`configure/cget("text")`) sigue siendo el de siempre.
En macOS con Tk 9 se dibujan con `image create nsimage` (vectorial, nítido en Retina, sin dependencias).
`python3 rockola_icons.py` exporta los SVG a la carpeta `icons/`.
"""
import hashlib
import os
import tempfile

STROKE = 1.8

# Trazos: heredan el color del texto del botón ({c}).
_F = 'fill="{c}"'
ICONS = {
    "play": f'<path {_F} d="M8 5.5v13l10.5-6.5z"/>',
    "pause": f'<rect {_F} x="7" y="5" width="3" height="14" rx="1"/><rect {_F} x="14" y="5" width="3" height="14" rx="1"/>',
    "playpause": f'<path {_F} d="M4 6v12l8-6z"/><path d="M16 6v12M20 6v12"/>',
    "prev": f'<path {_F} d="M19 6v12l-10-6z"/><path d="M5.5 6v12"/>',
    "next": f'<path {_F} d="M5 6v12l10-6z"/><path d="M18.5 6v12"/>',
    "stop": f'<rect {_F} x="6" y="6" width="12" height="12" rx="1.5"/>',
    "shuffle": '<path d="M16 4h4v4M4 19L20 4M20 16v4h-4M15 15l5 5M4 5l5 5"/>',
    "repeat": '<path d="M17 3l3 3-3 3M4 11V10a4 4 0 0 1 4-4h12M7 21l-3-3 3-3M20 13v1a4 4 0 0 1-4 4H4"/>',
    "loop": '<path d="M4 4v5h5M4.6 9a8 8 0 1 1-.6 5"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "heart": '<path d="M12 20s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7a4.3 4.3 0 0 1 7.500 2.8C19.5 15.4 12 20 12 20z"/>',
    "heart-fill": f'<path {_F} d="M12 20s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7a4.3 4.3 0 0 1 7.500 2.8C19.5 15.4 12 20 12 20z"/>',
    "star": '<path d="M12 3.8l2.5 5.1 5.6.8-4 3.9 1 5.6-5.1-2.7-5 2.7 1-5.6-4.100-3.9 5.6-.8z"/>',
    "star-fill": f'<path {_F} d="M12 3.8l2.5 5.1 5.6.8-4 3.9 1 5.6-5.1-2.7-5 2.7 1-5.6-4.100-3.9 5.6-.8z"/>',
    "list": f'<path d="M9 6h11M9 12h11M9 18h11"/><circle {_F} cx="4.5" cy="6" r=".6"/><circle {_F} cx="4.5" cy="12" r=".6"/><circle {_F} cx="4.5" cy="18" r=".6"/>',
    "showcase": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="6.5"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M18.7 5.3l-2.1 2.1M7.4 16.6l-2.1 2.1"/>',
    "chevron-down": '<path d="M6 9.5l6 6 6-6"/>',
    "chevron-up": '<path d="M6 14.5l6-6 6 6"/>',
    "chevron-right": '<path d="M9.5 6l6 6-6 6"/>',
    "chevron-left": '<path d="M14.5 6l-6 6 6 6"/>',
    "widen": '<path d="M3 12h18M7 8l-4 4 4 4M17 8l4 4-4 4"/>',
    "swap": '<path d="M4 8h15M15 4l4 4-4 4M20 16H5M9 12l-4 4 4 4"/>',
    "stopwatch": '<circle cx="12" cy="14" r="7"/><path d="M12 14v-3.5M9.5 3h5M12 3v4M17.5 8l1.5-1.5"/>',
    "wave": '<path d="M3 11v2M7 8v8M11 4v16M15 7v10M19 10v4"/>',
    "note": f'<path d="M10 18V5l9-2v13"/><ellipse {_F} cx="7.5" cy="18" rx="2.5" ry="2"/><ellipse {_F} cx="16.5" cy="16" rx="2.5" ry="2"/>',
    "equalizer": '<path d="M6 3v7M6 14v7M12 3v3M12 10v11M18 3v11M18 18v3M4 12h4M10 8h4M16 16h4"/>',
    "style": '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="8.5" cy="11" r="2"/><circle cx="15.5" cy="11" r="2"/><path d="M8 19l1.5-3h5L16 19"/>',
    "vu": '<path d="M3 17a9 9 0 0 1 18 0M12 17l4-6M3 20h18"/>',
    "guitar": '<circle cx="8.5" cy="15.5" r="5.5"/><circle cx="8.5" cy="15.5" r="1.5"/><path d="M12.5 11.5L19 5M17.5 3.5l3 3"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.500 4.5"/>',
    "cloud": '<path d="M7 18a4.500 4.500 0 0 1-.5-8.970A6 6 0 0 1 18 10.500 3.800 3.800 0 0 1 17.500 18z"/>',
    "pencil": '<path d="M4 20l1-4L16 5l3 3L8 19zM14 7l3 3"/>',
    "fullscreen": '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    "expand": '<path d="M9 5h10v10M19 5L5 19"/>',
    "mini": f'<rect x="3" y="5" width="18" height="14" rx="2"/><rect {_F} x="12" y="12" width="6" height="4" rx=".8"/>',
    "more": f'<circle {_F} cx="5" cy="12" r="1.2"/><circle {_F} cx="12" cy="12" r="1.2"/><circle {_F} cx="19" cy="12" r="1.2"/>',
    "dot": f'<circle {_F} cx="12" cy="12" r="4"/>',
    "radio": '<rect x="3" y="9" width="18" height="11" rx="2"/><path d="M6 9l11-5M13 13h5M13 16h5"/><circle cx="8" cy="14.500" r="2"/>',
    "metronome": '<path d="M9 4h6l4 16H5zM12 16l5-9M7 16h10"/>',
    "warning": f'<path d="M12 4l9 16H3zM12 10v4.5"/><circle {_F} cx="12" cy="17.2" r=".6"/>',
    "sparkle": '<path d="M12 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2z"/>',
}

GLYPHS = {
    "▶": "play", "⏸": "pause", "⏯": "playpause", "⏮": "prev", "⏭": "next", "■": "stop", "⇄": "shuffle", "↻": "repeat",
    "⟲": "loop", "✕": "close", "♡": "heart", "♥": "heart-fill", "☆": "star", "★": "star-fill", "☰": "list", "≡": "list",
    "◈": "showcase", "⚙": "settings", "▾": "chevron-down", "▴": "chevron-up", "▸": "chevron-right", "◂": "chevron-left",
    "‹": "chevron-left", "›": "chevron-right", "⇔": "widen", "⏱": "stopwatch", "〰": "wave", "♪": "note", "♬": "note",
    "🎚": "equalizer", "🎞": "style", "📶": "vu", "🎸": "guitar", "🔍": "search", "⌕": "search", "☁": "cloud",
    "✎": "pencil", "⛶": "fullscreen", "↗": "expand", "◱": "mini", "⋯": "more", "●": "dot", "📻": "radio",
    "♩": "metronome", "⚠": "warning", "✦": "sparkle",
}

# Isotipo: rockola de arco, en los colores de marca que ya usa la app.
_BG, _BORDER, _INK, _TERRA, _MOSTAZA = "#F7F3EB", "#DCD3C2", "#1F1B18", "#C83E37", "#D99B26"


def logo_svg(tile: bool = True) -> str:
    plate = f'<rect x="1" y="1" width="22" height="22" rx="5.3" fill="{_BG}" stroke="{_BORDER}" stroke-width=".3"/>' if tile else ""
    body = (f'<g stroke="{_INK}" stroke-width=".6" stroke-linejoin="round" stroke-linecap="round">'
            f'<path fill="{_INK}" d="M6.6 19.2h2v1.7h-2zM15.4 19.2h2v1.7h-2z"/>'
            f'<path fill="{_MOSTAZA}" d="M5.3 19.4V9.6a6.7 6.7 0 0 1 13.4 0v9.8z"/>'
            f'<path fill="{_TERRA}" d="M7 19.4V9.6a5 5 0 0 1 10 0v9.8z"/>'
            f'<path fill="{_BG}" d="M8.6 11.6V9.7a3.4 3.4 0 0 1 6.8 0v1.9z"/>'
            f'<circle fill="{_INK}" cx="12" cy="9.5" r="1.9" stroke="none"/><circle fill="{_TERRA}" cx="12" cy="9.5" r=".65" stroke="none"/>'
            f'<rect fill="{_INK}" x="9" y="13.2" width="6" height="4.9" rx=".8"/>'
            f'<path stroke="{_MOSTAZA}" stroke-width=".55" d="M10.2 14.1v3.1M12 14.1v3.1M13.8 14.1v3.1"/></g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">{plate}{body}</svg>'


def svg(name: str, color: str = "currentColor") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{STROKE}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name].replace("{c}", color)}</svg>')


_DIR = os.path.join(tempfile.gettempdir(), f"rockola_icons_{os.getuid() if hasattr(os, 'getuid') else 0}")


def _file(text: str) -> str:
    os.makedirs(_DIR, exist_ok=True)
    path = os.path.join(_DIR, hashlib.sha1(text.encode()).hexdigest()[:16] + ".svg")
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return path


def tk_image(widget, text: str, px: int) -> str:
    """Imagen Tk vectorial (nsimage) de un SVG; se reutiliza por contenido y tamaño."""
    path = _file(text)
    name = f"rk_{os.path.basename(path)[:-4]}_{px}"
    if name not in widget.tk.splitlist(widget.tk.call("image", "names")):
        widget.tk.call("image", "create", "nsimage", name, "-source", path, "-as", "file", "-width", px, "-height", px)
    return name


def logo_pil(size: int = 1024, tile: bool = True):
    """Isotipo rasterizado a RGBA (para iconphoto, .icns y .ico)."""
    import io
    from AppKit import (NSBitmapImageRep, NSCalibratedRGBColorSpace, NSData, NSGraphicsContext, NSImage,
                        NSBitmapImageFileTypePNG)
    from PIL import Image
    raw = logo_svg(tile).encode()
    img = NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(raw, len(raw)))
    rep = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, size, size, 8, 4, True, False, NSCalibratedRGBColorSpace, 0, 0)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep))
    img.drawInRect_(((0, 0), (size, size)))
    NSGraphicsContext.restoreGraphicsState()
    png = rep.representationUsingType_properties_(NSBitmapImageFileTypePNG, {})
    return Image.open(io.BytesIO(bytes(png))).convert("RGBA")


def split_glyph(text: str):
    """(icono, resto, lado) para un texto que empieza o acaba con un símbolo conocido; None si no."""
    t = text.strip()
    if not t:
        return None
    if t[0] in GLYPHS:
        return GLYPHS[t[0]], t[1:].lstrip("️").strip(), "left"
    end = t.rstrip("️")
    if end and end[-1] in GLYPHS:
        return GLYPHS[end[-1]], end[:-1].strip(), "right"
    return None


def install(tr=lambda s: s) -> bool:
    """Hace que todos los CTkButton cambien su símbolo por el icono vectorial. Devuelve False si no se puede."""
    import tkinter
    import warnings
    import customtkinter as ctk
    from PIL import Image

    if tkinter.TkVersion < 9 or os.uname().sysname != "Darwin":
        return False  # sin nsimage se quedan los símbolos de siempre
    warnings.filterwarnings("ignore", message=".*Given image is not CTkImage.*")

    class VectorImage(ctk.CTkImage):
        """CTkImage cuyo mapa de bits lo pone nsimage: vectorial, así que no se reescala ni se emborrona."""

        def __init__(self, widget, text, px):
            super().__init__(light_image=Image.new("RGBA", (1, 1)), size=(px, px))
            self._widget, self._svg, self._px = widget, text, px

        def create_scaled_photo_image(self, widget_scaling, appearance_mode):
            return tk_image(self._widget, self._svg, max(1, round(self._px * widget_scaling)))

    Button = ctk.CTkButton
    if getattr(Button, "_rk_icons", False):
        return True
    init, configure, cget = Button.__init__, Button.configure, Button.cget

    def color_of(b):
        c = cget(b, "text_color")
        if isinstance(c, (tuple, list)):
            c = c[0] if ctk.get_appearance_mode() == "Light" else c[-1]
        r, g, bl = (v // 257 for v in b.winfo_rgb(c))
        return f"#{r:02x}{g:02x}{bl:02x}"

    def decorate(b, raw):
        full = tr(raw)
        found = split_glyph(full)
        if not found:
            if b._rk_raw is not None:  # el texto nuevo ya no lleva símbolo
                b._rk_raw = None
                configure(b, image=None, text=full)
            else:
                configure(b, text=full)
            return
        name, rest, side = found
        b._rk_raw, b._rk_name = raw, name
        font = cget(b, "font")
        size = abs(font.cget("size") if hasattr(font, "cget") else font[1])
        px = max(12, min(22, int(size) + (0 if not rest else 2)))  # solo icono: como el símbolo, para no ensanchar el botón
        if rest:  # con texto: separación corta y, si el botón es estrecho, icono menor (no se cambia el tamaño del botón)
            b._image_label_spacing = 3
            try:
                need = b._font.measure(rest) if hasattr(b._font, "measure") else 0
                if need and need + px + 3 + 2 * max(cget(b, "corner_radius"), 1) > cget(b, "width"):
                    px = max(11, int(size) - 1)
            except Exception:
                pass
        configure(b, text=rest, compound=side, image=VectorImage(b, svg(name, color_of(b)), px))

    def new_init(self, *a, **kw):
        self._rk_raw = None
        init(self, *a, **kw)
        raw = kw.get("text")
        if isinstance(raw, str) and kw.get("image") is None and split_glyph(tr(raw)):
            try:
                decorate(self, raw)
            except Exception as e:
                print("icono:", e)

    def new_configure(self, require_redraw=False, **kw):
        raw = kw.get("text")
        mine = getattr(self, "_rk_raw", None)
        if isinstance(raw, str) and "image" not in kw and (mine is not None or cget(self, "image") is None):
            kw.pop("text")
            configure(self, require_redraw=require_redraw, **kw)
            decorate(self, raw)
            return
        configure(self, require_redraw=require_redraw, **kw)
        if mine is not None and "text_color" in kw:
            decorate(self, mine)  # mismo icono con el color nuevo

    def new_cget(self, attr):
        if attr == "text" and getattr(self, "_rk_raw", None) is not None:
            return self._rk_raw
        return cget(self, attr)

    Button.__init__, Button.configure, Button.cget = new_init, new_configure, new_cget
    Button._rk_icons = True
    return True


def export(folder: str) -> int:
    """Escribe cada SVG (color heredable) y el isotipo en `folder`."""
    os.makedirs(folder, exist_ok=True)
    files = {f"{n}.svg": svg(n) for n in ICONS}
    files["rockola-isotipo.svg"] = logo_svg(True)
    files["rockola-isotipo-sin-fondo.svg"] = logo_svg(False)
    for name, text in files.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text + "\n")
    return len(files)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    assert set(GLYPHS.values()) <= set(ICONS)
    print("SVG exportados:", export(os.path.join(here, "icons")))
