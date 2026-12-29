"""Accesibilidad de un panel: escala de texto y contraste mínimo WCAG 4.5:1.

`apply(panel, k)` se puede llamar las veces que haga falta: guarda en cada widget su fuente y color
originales y solo reconfigura lo que difiere. `restore(panel)` los devuelve (antes de cambiar de skin).
No crea objetos `tkinter.font.Font` (su recolector puede llamar a Tk desde otro hilo).
"""
import tkinter as tk

import customtkinter as ctk

MIN_RATIO = 4.5
K_MIN, K_MAX, K_STEP = 0.9, 1.6, 0.1


def _hex(w, color):
    if isinstance(color, (tuple, list)):
        color = color[0] if ctk.get_appearance_mode() == "Light" else color[-1]
    color = str(color or "")
    if not color or color == "transparent":
        return None
    try:
        r, g, b = (v // 257 for v in w.winfo_rgb(color))
    except tk.TclError:
        return None
    return f"#{r:02x}{g:02x}{b:02x}"


def _lum(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def ratio(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def readable(fg, bg):
    """El mismo color, oscurecido o aclarado lo justo para llegar a 4.5:1 sobre `bg`."""
    if ratio(fg, bg) >= MIN_RATIO:
        return fg
    goal = max(("#000000", "#ffffff"), key=lambda c: ratio(c, bg))
    a = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(goal[i:i + 2], 16) for i in (1, 3, 5)]
    for step in range(1, 21):
        out = "#" + "".join(f"{round(x + (y - x) * step / 20):02x}" for x, y in zip(a, b))
        if ratio(out, bg) >= MIN_RATIO:
            return out
    return goal


def _background(w):
    while w is not None:
        try:
            if isinstance(w, (ctk.CTkFrame, ctk.CTkButton, ctk.CTkLabel, ctk.CTkOptionMenu, ctk.CTkTextbox, ctk.CTkEntry)):
                c = _hex(w, w.cget("fg_color"))
            else:
                c = _hex(w, w.cget("bg"))
            if c:
                return c
        except Exception:
            pass
        w = w.master
    return "#000000"


def _parts(w, font):
    """(familia, tamaño, estilos) de cualquier forma de fuente de Tk o CustomTkinter."""
    if isinstance(font, ctk.CTkFont):
        style = [font.cget("weight")] + (["italic"] if font.cget("slant") == "italic" else [])
        return font.cget("family"), int(font.cget("size")), " ".join(style)
    if isinstance(font, (tuple, list)):
        return font[0], int(font[1]), " ".join(str(x) for x in font[2:])
    a = w.tk.splitlist(w.tk.call("font", "actual", font))
    d = dict(zip(a[::2], a[1::2]))
    style = ([str(d.get("-weight", "normal"))] + (["italic"] if str(d.get("-slant")) == "italic" else []))
    return str(d["-family"]), int(d["-size"]), " ".join(style)


def _scaled(parts, k):
    family, size, style = parts
    new = max(8, round(abs(size) * k))
    return (family, -new if size < 0 else new, style or "normal")


def _sync(state, key, get, put, make):
    """Aplica `make(original)` recordando el original; si la app cambió el valor, ese es el nuevo original."""
    cur = get()
    rec = state.get(key)
    if rec is None or str(cur) != rec[1]:
        rec = [cur, str(cur)]
    target = make(rec[0])
    if target is not None and str(target) != str(cur):
        put(target)
        rec[1] = str(get())
    state[key] = rec


def _widget(w, k):
    state = w.__dict__.setdefault("_a11y", {})
    ctk_w = isinstance(w, (ctk.CTkLabel, ctk.CTkButton, ctk.CTkEntry, ctk.CTkOptionMenu, ctk.CTkSwitch, ctk.CTkCheckBox, ctk.CTkTextbox))
    color_opt = "text_color" if ctk_w else "fg"
    if k != 1 or "font" in state:
        _sync(state, "font", lambda: w.cget("font"), lambda v: w.configure(font=v),
              lambda base: base if k == 1 else _scaled(_parts(w, base), k))
    bg = _background(w)
    _sync(state, "fg", lambda: w.cget(color_opt), lambda v: w.configure(**{color_opt: v}),
          lambda base: (lambda h: base if h is None or readable(h, bg) == h else readable(h, bg))(_hex(w, base)))


def _text_tags(box, k, owner):
    state = owner.__dict__.setdefault("_a11y_tags", {})
    base_bg = _background(owner)
    for tag in box.tag_names():
        if tag == "sel":
            continue
        font = box.tag_cget(tag, "font")
        if font:
            _sync(state, (tag, "font"), lambda t=tag: box.tag_cget(t, "font"), lambda v, t=tag: box.tag_configure(t, font=v),
                  lambda base: base if k == 1 else _scaled(_parts(box, base), k))
        if box.tag_cget(tag, "foreground"):
            bg = _hex(box, box.tag_cget(tag, "background")) or base_bg
            _sync(state, (tag, "fg"), lambda t=tag: box.tag_cget(t, "foreground"), lambda v, t=tag: box.tag_configure(t, foreground=v),
                  lambda base, bg=bg: readable(_hex(box, base), bg))


def apply(w, k):
    if getattr(w, "_a11y_skip", False):
        return
    try:
        if isinstance(w, ctk.CTkTextbox):
            _widget(w, k)
            _text_tags(w._textbox, k, w)
            return
        if isinstance(w, (ctk.CTkLabel, ctk.CTkButton, ctk.CTkEntry, ctk.CTkOptionMenu, ctk.CTkSwitch, ctk.CTkCheckBox)):
            if not (isinstance(w, (ctk.CTkLabel, ctk.CTkButton)) and not w.cget("text")):
                _widget(w, k)
            return  # sus hijos son piezas internas
        if isinstance(w, tk.Text):
            _widget(w, k)
            _text_tags(w, k, w)
            return
        if isinstance(w, (tk.Label, tk.Button)) and w.cget("text"):
            _widget(w, k)
    except Exception as e:
        print("accesibilidad:", type(w).__name__, e)
    for child in w.winfo_children():
        apply(child, k)


def restore(w):
    state = w.__dict__.get("_a11y")
    try:
        if state:
            opt = "text_color" if isinstance(w, ctk.CTkBaseClass) else "fg"
            for key, (base, applied) in state.items():
                name = "font" if key == "font" else opt
                if str(w.cget(name)) == applied and str(base) != applied:
                    w.configure(**{name: base})
            state.clear()
        tags = w.__dict__.get("_a11y_tags")
        if tags:
            box = getattr(w, "_textbox", w)
            for (tag, key), (base, applied) in tags.items():
                name = "font" if key == "font" else "foreground"
                if box.tag_cget(tag, name) == applied:
                    box.tag_configure(tag, **{name: base})
            tags.clear()
    except Exception as e:
        print("accesibilidad:", e)
    for child in w.winfo_children():
        restore(child)


if __name__ == "__main__":
    assert ratio("#000000", "#ffffff") > 20
    assert ratio(readable("#999999", "#ffffff"), "#ffffff") >= MIN_RATIO
    assert ratio(readable("#555555", "#161616"), "#161616") >= MIN_RATIO
    print("ok")
