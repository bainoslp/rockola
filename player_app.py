# SPDX-License-Identifier: GPL-3.0-or-later
import os
import json
import ctypes
import sys
import re
import math
import time
import random
import shutil
import sqlite3
import hashlib
import threading
import queue
import subprocess
import tempfile
import io
import html
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Optional

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont
from PIL import Image, ImageDraw, ImageOps, ImageTk
import mutagen
from mutagen.flac import FLAC, Picture
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4
import soundfile as sf
import numpy as np
from scipy.signal import lfilter, sosfilt
import sounddevice as sd
import requests
import imageio_ffmpeg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harmony_theory as HT
import showcase_art as SA
import rockola_icons as RI
import rockola_a11y as A11Y
import rockola_mini_art as MiniArt
import rockola_panels as Panels

try:
    import MediaPlayer
    from AppKit import NSImage
    HAS_MAC_MEDIA = True
except Exception:
    HAS_MAC_MEDIA = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

import rockola_paths
import rockola_notice as RNOTICE
import rockola_update as RU
import rockola_i18n as I18N
t = I18N.t
PATHS = rockola_paths.get_paths(None if getattr(sys, "frozen", False) else Path(__file__).resolve().parent)  # ~/Library/Application Support/Rockola
BASE_DIR = PATHS.root
APP_VERSION = RU.APP_VERSION
_APP = None


DB_PATH = BASE_DIR / "library_v2.db"
COVERS_DIR = BASE_DIR / "covers_cache"
COVERS_DIR.mkdir(exist_ok=True)

SUPPORTED_EXTS = {".flac", ".wav", ".aiff", ".aif", ".mp3", ".m4a", ".alac", ".ogg", ".opus", ".aac", ".ape", ".wv", ".dsf", ".dff", ".wma", ".iso"}
DIRECT_SF_EXTS = {".flac", ".wav", ".aiff", ".aif", ".ogg"}
DSD_EXTS = {".dsf", ".dff"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

GEMINI_MODEL_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"

AUDIOPHILE_RADIOS = [
    ("Radio Paradise — Main Mix (Eclectic Hi-Fi)", "http://stream.radioparadise.com/aac-320"),
    ("Radio Paradise — Mellow Mix (Chill / Acoustic)", "http://stream.radioparadise.com/mellow-320"),
    ("Radio Paradise — Rock Mix (Classic & Prog)", "http://stream.radioparadise.com/rock-320"),
    ("Linn Jazz UK (Audiophile Jazz)", "http://radio.linn.co.uk:8003/autodj"),
    ("Linn Classical UK (Orchestral Hi-Fi)", "http://radio.linn.co.uk:8004/autodj"),
    ("Jazz24 (24/7 Classic & Contemporary Jazz)", "https://live.amperwave.net/direct/ppm-jazz24aac-ibc1"),
    ("FIP Radio France (Eclectic Parisian Hi-Fi)", "http://direct.fipradio.fr/live/fip-hifi.aac"),
    ("SomaFM — Groove Salad (Ambient / Downtempo)", "http://ice1.somafm.com/groovesalad-256-mp3"),
    ("Venice Classic Radio Italia (Baroque & Chamber)", "http://174.36.206.197:8000/stream")
]

SKINS = {
    "Vinilo Retro (70s)": {
        "top_bg": "#1c1613",
        "bottom_bg": "#17110e",
        "col1_bg": "#140f0c",
        "col2_bg": "#1b1512",
        "col3_bg": "#110d0a",
        "card_bg": "#241c18",
        "card_sel": "#3d291a",
        "hdr_bg": "#2b1f17",
        "accent": "#d97706",
        "accent_hover": "#b45309",
        "accent_secondary": "#f59e0b",
        "text_main": "#fef3c7",
        "text_sub": "#d6c5b3",
        "sash_bg": "#3b2c22",
        "tree_bg": "#1b1512",
        "tree_sel": "#78350f",
        "spec_low": "#b45309",
        "spec_mid": "#f59e0b",
        "spec_high": "#ef4444",
        "vu_face": "#2b1b0e",
        "vu_glow": "#f59e0b",
        "vu_needle": "#fef3c7",
        "vu_red": "#ef4444",
        "wave_bg": "#3b2c22",
        "wave_fg": "#f59e0b",
        "vinyl_mode": True
    },
    "Studio Dark (McIntosh)": {
        "top_bg": "#11141a",
        "bottom_bg": "#11141a",
        "col1_bg": "#0e1116",
        "col2_bg": "#141820",
        "col3_bg": "#0a0c10",
        "card_bg": "#161b24",
        "card_sel": "#1e293b",
        "hdr_bg": "#18202c",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_secondary": "#38bdf8",
        "text_main": "#f3f4f6",
        "text_sub": "#9ca3af",
        "sash_bg": "#242934",
        "tree_bg": "#141820",
        "tree_sel": "#1e3a8a",
        "spec_low": "#2563eb",
        "spec_mid": "#38bdf8",
        "spec_high": "#10b981",
        "vu_face": "#081c3a",
        "vu_glow": "#38bdf8",
        "vu_needle": "#f8fafc",
        "vu_red": "#f43f5e",
        "wave_bg": "#263042",
        "wave_fg": "#38bdf8",
        "vinyl_mode": False
    },
    "OLED Pure Black": {
        "top_bg": "#050505",
        "bottom_bg": "#050505",
        "col1_bg": "#000000",
        "col2_bg": "#070707",
        "col3_bg": "#000000",
        "card_bg": "#0f0f12",
        "card_sel": "#1e1b4b",
        "hdr_bg": "#121218",
        "accent": "#6366f1",
        "accent_hover": "#4f46e5",
        "accent_secondary": "#a5b4fc",
        "text_main": "#ffffff",
        "text_sub": "#a1a1aa",
        "sash_bg": "#1f1f23",
        "tree_bg": "#070707",
        "tree_sel": "#312e81",
        "spec_low": "#4f46e5",
        "spec_mid": "#818cf8",
        "spec_high": "#22d3ee",
        "vu_face": "#110f29",
        "vu_glow": "#a5b4fc",
        "vu_needle": "#ffffff",
        "vu_red": "#fb7185",
        "wave_bg": "#23232e",
        "wave_fg": "#818cf8",
        "vinyl_mode": False
    }
}

def _make_skin(base, bg, panel, card, sel, accent, hover, sec, text, sub, spec, vu_face, vu_glow, wave_bg, tree_sel=None):
    d = dict(SKINS["OLED Pure Black"])
    d.update({
        "top_bg": base, "bottom_bg": base, "col1_bg": bg, "col2_bg": panel, "col3_bg": bg,
        "card_bg": card, "card_sel": sel, "hdr_bg": card, "accent": accent, "accent_hover": hover,
        "accent_secondary": sec, "text_main": text, "text_sub": sub, "sash_bg": card,
        "tree_bg": panel, "tree_sel": tree_sel or sel, "spec_low": spec[0], "spec_mid": spec[1],
        "spec_high": spec[2], "vu_face": vu_face, "vu_glow": vu_glow, "vu_needle": text,
        "wave_bg": wave_bg, "wave_fg": accent, "vinyl_mode": False,
    })
    return d

SKINS["Midnight Blue"] = _make_skin("#0b1220", "#0d1526", "#101a2e", "#16223b", "#1e3a6e", "#3b82f6", "#2563eb", "#93c5fd",
    "#f1f5f9", "#94a3b8", ("#2563eb", "#60a5fa", "#67e8f9"), "#0b1630", "#93c5fd", "#1c2a47")
SKINS["Nord Frost"] = _make_skin("#242933", "#2b303b", "#2e3440", "#3b4252", "#434c5e", "#88c0d0", "#81a1c1", "#8fbcbb",
    "#eceff4", "#a3adbf", ("#5e81ac", "#88c0d0", "#a3be8c"), "#232832", "#88c0d0", "#434c5e")
SKINS["Graphite Gold"] = _make_skin("#141414", "#181818", "#1c1c1c", "#262626", "#3a3220", "#d4af37", "#b8942c", "#f0d878",
    "#f5f1e6", "#a8a393", ("#b8942c", "#d4af37", "#f0d878"), "#1a1710", "#f0d878", "#2c2c2c")
SKINS["Sunset Amber"] = _make_skin("#1a1210", "#1f1512", "#241a16", "#2f211b", "#5a2d1a", "#f97316", "#ea580c", "#fdba74",
    "#fff7ed", "#b9a79a", ("#ea580c", "#fb923c", "#fde047"), "#26140c", "#fdba74", "#3a2820")
SKINS["Studio Light"] = _make_skin("#e8eaee", "#f1f3f6", "#f7f8fa", "#ffffff", "#dbe6fb", "#2563eb", "#1d4ed8", "#1e40af",
    "#111827", "#5b6472", ("#2563eb", "#60a5fa", "#06b6d4"), "#f4f6fb", "#2563eb", "#cfd6e2")

SKINS["Studio Light"]["light"] = True
SKINS["Día Claro"] = _make_skin("#f2efe9", "#f7f4ee", "#fbf9f5", "#ffffff", "#d7ece9", "#0f766e", "#115e59", "#0f766e",
    "#1c1917", "#57534e", ("#0f766e", "#14b8a6", "#f59e0b"), "#fdf6e3", "#b45309", "#e7e2d8")
SKINS["Día Claro"]["light"] = True
SKINS["Aluminio Cepillado"] = _make_skin("#cfd3d8", "#d9dce1", "#e4e6ea", "#f1f2f4", "#c3cbd6", "#c2410c", "#9a3412", "#9a3412",
    "#16181d", "#4b5160", ("#c2410c", "#ea580c", "#facc15"), "#f5ecd0", "#7c2d12", "#b9bec6")
SKINS["Aluminio Cepillado"]["light"] = True
SKINS["Nogal Hi-Fi"] = _make_skin("#2a1a10", "#2e1d12", "#34221a", "#40291a", "#6b3f1e", "#e0a030", "#c98a1c", "#f2c46a",
    "#f6ead6", "#c4a98a", ("#b45309", "#e0a030", "#fde68a"), "#3a2410", "#f2c46a", "#4a3020")

# ---- v51: cinco skins, inspiradas (sin copiar marcas) en las mejores apps de música; cada una con textura propia (PIL).
SKINS["Aurora"] = _make_skin("#161618", "#1a1a1d", "#1f1f23", "#2a2a2f", "#47222c", "#fa2d48", "#d91f3a", "#ff8a9c",
    "#f5f5f7", "#a1a1a8", ("#fa2d48", "#ff6b81", "#ffb3c0"), "#1d1215", "#ff8a9c", "#2c2c31")
SKINS["Club Verde"] = _make_skin("#0d0d0d", "#121212", "#161616", "#202020", "#1f3a2a", "#1ed760", "#1db954", "#5ee88f",
    "#ffffff", "#a7a7a7", ("#1db954", "#1ed760", "#b3f5c9"), "#0f1a13", "#5ee88f", "#262626")
SKINS["Sala de Escucha"] = _make_skin("#121019", "#15131e", "#1a1825", "#242133", "#352c5c", "#8b7bff", "#7462f0", "#c4bbff",
    "#f1efff", "#a29fbc", ("#6a5cff", "#8b7bff", "#e0b3ff"), "#17142a", "#c4bbff", "#2a2740")
SKINS["Estudio Blanco"] = _make_skin("#ececee", "#f4f4f6", "#fafafb", "#ffffff", "#fde0e5", "#e0213b", "#bf1a31", "#c41a33",
    "#111113", "#5f6068", ("#e0213b", "#ff6b81", "#ffb000"), "#f7f3ee", "#c41a33", "#dcdce0")
SKINS["Estudio Blanco"]["light"] = True
for _n, _t in (("Aurora", "aurora"), ("Club Verde", "verde"), ("Sala de Escucha", "sala"), ("Nogal Hi-Fi", "nogal"), ("Estudio Blanco", "blanco")):
    SKINS[_n]["texture"] = _t
# ---- v52: Rockola — Crema Marfil, Terracota & Madera de Vinilo (identidad de marca, skin principal)
ROCKOLA = dict(bg="#F7F3EB", surface="#EDE6D8", border="#DCD3C2", ink="#1F1B18", smoke="#6B6259", terracota="#C83E37", mostaza="#D99B26")
_R = ROCKOLA
SKINS["Rockola"] = _make_skin(_R["surface"], _R["surface"], _R["bg"], _R["bg"], "#f1dcd3", _R["terracota"], "#a9322c", _R["terracota"],
    _R["ink"], _R["smoke"], (_R["terracota"], _R["mostaza"], "#8a2a25"), "#f3ead8", _R["terracota"], _R["border"])
SKINS["Rockola"].update({"light": True, "texture": "rockola", "sash_bg": _R["border"], "hdr_bg": _R["surface"], "tree_bg": _R["bg"],
    "card_bg": "#fbf8f2", "vu_needle": _R["ink"], "vfd_bg": _R["ink"], "vfd_fg": _R["mostaza"], "vu_red": _R["terracota"], "wave_fg": _R["terracota"], "fav": _R["mostaza"],
    # textos/fondos auxiliares de la marca (sustituyen a la paleta clara genérica)
    "pal": dict(head=_R["terracota"], sub=_R["smoke"], txt=_R["ink"], dim=_R["smoke"], hi=_R["ink"], well=_R["surface"],
                row=_R["border"], btn_bg=_R["surface"], btn_hover=_R["border"])})
SKIN_ORDER = ["Rockola", "Aurora", "Club Verde", "Sala de Escucha", "Nogal Hi-Fi", "Estudio Blanco"]
SKIN_DEFAULT = "Rockola"
FONT_SERIF = "Georgia"          # logotipo y títulos (serif editorial disponible en todos los Mac)
FONT_SANS = "Helvetica Neue"    # listas, tiempos y controles (dígitos de ancho fijo)
# Las skins anteriores se conservan aquí (no se listan); para recuperar una: SKINS[nombre] = SKINS_ARCHIVO[nombre]
SKINS_ARCHIVO = {k: v for k, v in SKINS.items() if k not in SKIN_ORDER}
SKINS = {k: SKINS[k] for k in SKIN_ORDER}

_TEX_CACHE = {}


def rockola_icon(size=1024, tile=True):
    """Isotipo Rockola: rockola clásica (arco mostaza, cuerpo terracota, ventana marfil con disco y rejilla) sobre loseta marfil."""
    try:
        return RI.logo_pil(size, tile)
    except Exception:
        pass  # sin AppKit: dibujo con PIL
    from PIL import ImageDraw
    R = ROCKOLA
    S = 4 * size  # supermuestreo para bordes suaves
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = S / 100.0
    if tile:
        d.rounded_rectangle((4 * u, 4 * u, 96 * u, 96 * u), radius=22 * u, fill=R["bg"], outline=R["border"], width=int(1.2 * u))
    ink = R["ink"]

    def arch(x0, y0, x1, y1, fill, out=None, w=0):
        r = (x1 - x0) / 2
        d.pieslice((x0, y0, x1, y0 + 2 * r), 180, 360, fill=fill, outline=out, width=w)
        d.rectangle((x0, y0 + r, x1, y1), fill=fill, outline=None)
        if out:
            d.arc((x0, y0, x1, y0 + 2 * r), 180, 360, fill=out, width=w)
            d.line((x0, y0 + r, x0, y1), fill=out, width=w); d.line((x1, y0 + r, x1, y1), fill=out, width=w)
            d.line((x0, y1, x1, y1), fill=out, width=w)
    lw = int(2.2 * u)
    d.rounded_rectangle((27 * u, 80 * u, 35 * u, 88 * u), radius=2 * u, fill=ink)       # patas
    d.rounded_rectangle((65 * u, 80 * u, 73 * u, 88 * u), radius=2 * u, fill=ink)
    arch(22 * u, 12 * u, 78 * u, 82 * u, R["mostaza"], ink, lw)                            # marco mostaza
    arch(29 * u, 19 * u, 71 * u, 82 * u, R["terracota"], ink, lw)                          # cuerpo terracota
    arch(36 * u, 26 * u, 64 * u, 48 * u, R["bg"], ink, lw)                                 # ventana con disco
    d.ellipse((41 * u, 31 * u, 59 * u, 49 * u), fill=ink)
    d.ellipse((47 * u, 37 * u, 53 * u, 43 * u), fill=R["terracota"])
    d.rectangle((36 * u, 46 * u, 64 * u, 50 * u), fill=R["bg"], outline=ink, width=lw)
    # rejilla del altavoz: se dibuja en una capa aparte y se recorta con la forma de su marco
    box = (38 * u, 54 * u, 62 * u, 78 * u)
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.rectangle(box, fill="#2b2420")
    for i in range(-7, 8):
        x = 50 * u + i * 4 * u
        gd.line((x - 12 * u, 54 * u, x + 12 * u, 78 * u), fill=R["mostaza"], width=int(1.1 * u))
        gd.line((x + 12 * u, 54 * u, x - 12 * u, 78 * u), fill=R["mostaza"], width=int(1.1 * u))
    mk = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mk).rounded_rectangle(box, radius=3 * u, fill=255)
    im.paste(g, (0, 0), mk)
    d.rounded_rectangle(box, radius=3 * u, outline=ink, width=lw)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def skin_texture(kind, W, H, bg, edge="all"):
    """Textura de fondo de la skin, generada con PIL y fundida con el color del panel en los bordes (sin cortes visibles).
    edge: "all" (difumina los 4 lados) o "x" (solo izquierda/derecha, para barras)."""
    key = (kind, W, H, bg, edge)
    if key in _TEX_CACHE:
        return _TEX_CACHE[key]
    from PIL import ImageDraw, ImageFilter, ImageChops
    import random
    W, H = max(8, int(W)), max(8, int(H))
    rnd = random.Random(7)
    base = Image.new("RGB", (W, H), bg)

    def blobs(cols, alpha, blur):
        lay = base.copy()
        d = ImageDraw.Draw(lay)
        for (fx, fy, fr, col) in cols:
            r = fr * max(W, H)
            d.ellipse((fx * W - r, fy * H - r, fx * W + r, fy * H + r), fill=col)
        lay = lay.filter(ImageFilter.GaussianBlur(blur * max(W, H)))
        return Image.blend(base, lay, alpha)

    def grain(im, amt):
        n = Image.effect_noise((W, H), 40).convert("RGB")
        return Image.blend(im, ImageChops.overlay(im, n), amt)

    if kind == "aurora":  # degradado de malla rosa/violeta/naranja, como un fondo de pantalla de iPhone
        im = blobs([(0.22, 0.3, 0.34, "#fa2d48"), (0.78, 0.25, 0.30, "#8e44ff"), (0.6, 0.9, 0.32, "#ff9f0a")], 0.55, 0.14)
    elif kind == "verde":  # cabecera con degradado verde hacia el negro
        top = Image.new("RGB", (W, H), _mix(bg, "#1ed760", 0.30))
        m = Image.linear_gradient("L").resize((W, H))
        im = Image.composite(base, top, m)
    elif kind == "sala":  # luz de sala violeta con grano fino, cálida
        im = blobs([(0.5, 0.45, 0.42, "#6a5cff"), (0.15, 0.95, 0.25, "#e0b3ff")], 0.38, 0.16)
        im = grain(im, 0.10)
    elif kind == "nogal":  # vetas de madera de nogal
        im = Image.new("RGB", (W, H), "#3a2416")
        d = ImageDraw.Draw(im)
        for y in range(0, H, 2):
            off = math.sin(y * 0.045) * 6 + math.sin(y * 0.013 + 1.7) * 14
            shade = 0.5 + 0.5 * math.sin(y * 0.21 + math.sin(y * 0.05) * 2.2)
            col = _mix("#2b1a10", "#5a3a22", shade * 0.85)
            d.line((0 + off, y, W + off, y + rnd.uniform(-1.5, 1.5)), fill=col, width=2)
        im = im.filter(ImageFilter.GaussianBlur(0.8))
        im = grain(im, 0.08)
        im = Image.blend(base, im, 0.55)
    elif kind == "rockola":  # papel marfil con vetas muy suaves de madera clara y luz cálida terracota/mostaza
        im = blobs([(0.18, 0.25, 0.32, "#f3d9c9"), (0.85, 0.8, 0.30, "#f1dfb2")], 0.55, 0.16)
        d = ImageDraw.Draw(im)
        for y in range(0, H, 3):
            off = math.sin(y * 0.04) * 5
            d.line((off, y, W + off, y), fill=_mix(bg, "#c9a77c", 0.06 + 0.05 * (0.5 + 0.5 * math.sin(y * 0.17))), width=1)
        im = grain(im.filter(ImageFilter.GaussianBlur(0.6)), 0.04)
    elif kind == "blanco":  # papel con luz suave cálida a la izquierda y fría a la derecha
        im = blobs([(0.15, 0.2, 0.35, "#ffd9df"), (0.9, 0.8, 0.35, "#dfe7ff")], 0.6, 0.16)
        im = grain(im, 0.04)
    else:
        im = base
    # fundido con el color del panel en los bordes
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    mx = int(W * 0.12)
    my = int(H * 0.16) if edge == "all" else -10
    d.rectangle((mx, my, W - mx, H - my), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(3, min(W, H) * (0.08 if edge == "all" else 0.0) + (W * 0.04 if edge == "x" else 0))))
    out = ImageTk.PhotoImage(Image.composite(im, base, m))
    if len(_TEX_CACHE) > 24:
        _TEX_CACHE.clear()
    _TEX_CACHE[key] = out
    return out

# Tema de interfaz compartido (botones neutros, radios, tipografía). Solo afecta a la apariencia.
THEME = {
    "btn_bg": "#232834",
    "btn_hover": "#303746",
    "radius": 8,
    "font": "Helvetica Neue",
}


PAL_DARK = dict(head="#38bdf8", sub="#9ca3af", txt="#d1d5db", dim="#8b93a2", hi="#e5e7eb", well="#0b0d10", row="#161a22", btn_bg="#232834", btn_hover="#303746")
PAL_LIGHT = dict(head="#0369a1", sub="#4b5563", txt="#1f2937", dim="#6b7280", hi="#111827", well="#f3f4f6", row="#e5e9f0", btn_bg="#dde3ec", btn_hover="#c9d2e0")
PAL = dict(PAL_DARK)


def apply_palette(skin: dict):
    """Paleta de textos/fondos auxiliares según el skin (claro u oscuro) y modo de apariencia de CustomTkinter."""
    light = bool(skin.get("light"))
    PAL.clear(); PAL.update(PAL_LIGHT if light else PAL_DARK)
    PAL.update(skin.get("pal", {}))
    THEME["btn_bg"], THEME["btn_hover"] = PAL["btn_bg"], PAL["btn_hover"]
    ctk.set_appearance_mode("light" if light else "dark")


class AnalogKnob(tk.Canvas):
    """Perilla analógica (arrastrar arriba/abajo o con la rueda). Valor 0..1."""
    face = ("#2b2b2f", "#9ca3af", "#3a3a40", "#1f1f23", "#6b7280")  # aro, borde, cara, sombra, marcas

    def __init__(self, master, size=46, value=1.0, command=None, bg="#000000", accent="#f59e0b", face=None):
        super().__init__(master, width=size, height=size, bg=bg, highlightthickness=0, cursor="hand2")
        self.size, self.value, self.command, self.accent = size, value, command, accent
        if face:
            self.face = face
        self.bind("<B1-Motion>", self._drag); self.bind("<Button-1>", self._press)
        self.bind("<MouseWheel>", lambda e: self.set(self.value + (0.03 if e.delta > 0 else -0.03), True))
        self._y = 0
        self.redraw()

    def _press(self, e):
        self._y = e.y

    def _drag(self, e):
        self.set(self.value + (self._y - e.y) / 120.0, True)
        self._y = e.y

    def set(self, v, notify=False):
        self.value = max(0.0, min(1.0, float(v)))
        self.redraw()
        if notify and self.command:
            self.command(self.value)

    def redraw(self):
        c, s = self, self.size
        c.delete("all")
        cx = cy = s / 2
        r = s / 2 - 5
        for i in range(11):  # marcas
            a = math.radians(225 - i * 27)
            c.create_line(cx + math.cos(a) * (r + 1), cy - math.sin(a) * (r + 1), cx + math.cos(a) * (r + 4), cy - math.sin(a) * (r + 4), fill=self.face[4])
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=self.face[0], outline=self.face[1], width=2)
        c.create_oval(cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4, fill=self.face[2], outline=self.face[3])
        a = math.radians(225 - self.value * 270)
        c.create_line(cx, cy, cx + math.cos(a) * (r - 3), cy - math.sin(a) * (r - 3), fill=self.accent, width=3, capstyle="round")


class SideTabs(ctk.CTkFrame):
    """Pestañas en barra lateral (icono + nombre). Sustituye a CTkTabview para que las 8 pestañas
    quepan sin cortarse. API compatible: add(nombre, icono) -> frame, set(nombre), get()."""

    def __init__(self, master, bg: str, accent: str, nav_width: int = 148):
        super().__init__(master, fg_color=bg, corner_radius=12)
        self._accent = accent
        self._bg = bg
        self._frames: dict[str, ctk.CTkFrame] = {}
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._current: Optional[str] = None
        self._on_first_show: dict[str, callable] = {}
        self._nav = ctk.CTkFrame(self, fg_color=PAL["row"], corner_radius=16)  # barra de pestañas tipo píldora segmentada
        self._nav.pack(side="top", fill="x", padx=10, pady=(10, 4))
        self._content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self._content.pack(side="top", fill="both", expand=True, padx=6, pady=(2, 6))

    SHORT = {"Acordes / Tabs": "Acordes", "Exportar FLAC": "FLAC", "Info del álbum": "Info", "Reproducción": "Lista"}

    def add(self, name: str, icon: str = "•", nav: bool = True) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self._content, fg_color="transparent", corner_radius=0)
        self._frames[name] = frame
        if nav:  # las pestañas con nav=False (Herramientas/Opciones) se abren desde la barra superior
            btn = ctk.CTkButton(
                self._nav, text=f"{icon} {I18N.tr(self.SHORT.get(name, name))}", height=28, width=40, corner_radius=14,
                fg_color="transparent", hover_color=THEME["btn_hover"], text_color=PAL["txt"],
                font=ctk.CTkFont(size=12, weight="bold"), border_spacing=0, command=lambda n=name: self.set(n)
            )
            btn.pack(side="left", fill="x", expand=True, padx=2)
            self._buttons[name] = btn
        if self._current is None:
            self.set(name)
        return frame

    def set(self, name: str):
        if name not in self._frames:
            return
        if self._current in self._frames:
            self._frames[self._current].pack_forget()
            if self._current in self._buttons:
                self._buttons[self._current].configure(fg_color="transparent", text_color=PAL["txt"], border_width=0)
        self._current = name
        self._frames[name].pack(fill="both", expand=True)
        if name in self._buttons:
            self._style_active(name)
        builder = self._on_first_show.pop(name, None)
        if builder:
            builder()
            top = self.winfo_toplevel()
            if hasattr(top, "_fix_text_contrast"):
                top.after(60, top._fix_text_contrast)

    def _style_active(self, name):
        """Pestaña activa: píldora clara con borde y texto en el acento (como el selector de la referencia)."""
        try:
            card = self.winfo_toplevel().skin["card_bg"]
        except Exception:
            card = "#ffffff"
        self._buttons[name].configure(fg_color=card, text_color=self._accent, border_width=1, border_color=PAL["row"], hover_color=card)

    def get(self) -> Optional[str]:
        return self._current

    def restyle(self, bg: str, accent: str):
        self._bg, self._accent = bg, accent
        self.configure(fg_color=bg)
        try:
            self._nav.configure(fg_color=PAL["row"])
            for n, b in self._buttons.items():
                if n != self._current:
                    b.configure(fg_color="transparent", text_color=PAL["txt"], border_width=0)
        except Exception:
            pass
        if self._current in self._buttons:
            self._style_active(self._current)


def draw_analog_vu_meter(canvas: tk.Canvas, x0: int, y0: int, x1: int, y1: int, level: float, peak: float, channel_lbl: str, skin: dict, compact: bool = True, part: str = "all", tags=()):
    """Dibuja un vúmetro. part="static" dibuja solo la carátula fija, part="dynamic" solo aguja/LED,
    part="all" ambas. Separarlas permite dibujar la parte fija una sola vez."""
    w = x1 - x0
    h = y1 - y0
    if w < 30 or h < 20:
        return

    cx = (x0 + x1) / 2.0
    radius = h * 1.12
    if not compact:  # en cajas estrechas el arco se achica para que la escala (-20 … +3) quepa
        radius = min(radius, (w / 2.0 - 16) / 0.72 - 13)
    pivot_y = y0 + h * 0.24 + radius
    min_ang = -46.0
    max_ang = 46.0
    zero_db_ang = 24.0

    if part in ("all", "static"):
        canvas.create_rectangle(x0, y0, x1, y1, fill=skin["vu_face"], outline="#4b5563", width=2, tags=tags)
        canvas.create_rectangle(x0 + 2, y0 + 2, x1 - 2, y1 - 2, outline=skin["vu_glow"], width=1, tags=tags)

        if not compact:
            for sx in (x0 + 8, x1 - 8):
                for sy in (y0 + 8, y1 - 8):
                    canvas.create_oval(sx - 3, sy - 3, sx + 3, sy + 3, fill="#6b7280", outline="#1f2937", tags=tags)

        arc_box = (cx - radius, pivot_y - radius, cx + radius, pivot_y + radius)
        canvas.create_arc(*arc_box, start=90 - zero_db_ang, extent=(zero_db_ang - min_ang), style=tk.ARC, outline=skin["vu_glow"], width=2 if compact else 3, tags=tags)
        canvas.create_arc(*arc_box, start=90 - max_ang, extent=(max_ang - zero_db_ang), style=tk.ARC, outline=skin["vu_red"], width=2 if compact else 3, tags=tags)

        ticks = [(-46, "-20"), (-26, "-10"), (-10, "-5"), (8, "-2"), (24, "0"), (36, "+2"), (46, "+3")]
        for ang_deg, txt in ticks:
            rad = math.radians(ang_deg)
            r_in = radius - (6 if compact else 11)
            r_out = radius + 2
            tx0 = cx + math.sin(rad) * r_in
            ty0 = pivot_y - math.cos(rad) * r_in
            tx1 = cx + math.sin(rad) * r_out
            ty1 = pivot_y - math.cos(rad) * r_out
            t_col = skin["vu_red"] if ang_deg >= zero_db_ang else skin["vu_glow"]
            canvas.create_line(tx0, ty0, tx1, ty1, fill=t_col, width=1 if compact else 2, tags=tags)
            if not compact:
                lx = cx + math.sin(rad) * (radius + 13)
                ly = pivot_y - math.cos(rad) * (radius + 13)
                canvas.create_text(lx, ly, text=txt, fill=t_col, font=("Menlo", 9, "bold"), tags=tags)

        canvas.create_text(x0 + (14 if compact else 24), y0 + (12 if compact else 20), text=channel_lbl, fill=skin["vu_glow"], font=("Helvetica", 9 if compact else 13, "bold"), tags=tags)
        if not compact:
            canvas.create_text(cx, y0 + h * 0.56, text="VU   dB", fill=skin["vu_glow"], font=("Menlo", 11, "bold"), tags=tags)

    if part in ("all", "dynamic"):
        led_x = x1 - (12 if compact else 22)
        led_y = y0 + (11 if compact else 18)
        led_r = 3 if compact else 5
        is_peaking = (peak > 0.86)
        canvas.create_oval(led_x - led_r, led_y - led_r, led_x + led_r, led_y + led_r, fill=skin["vu_red"] if is_peaking else "#27272a", outline="#52525b", tags=tags)

        clamped_lvl = max(0.0, min(1.05, level))
        needle_ang = min_ang + clamped_lvl * (max_ang - min_ang)
        n_rad = math.radians(needle_ang)
        nx = cx + math.sin(n_rad) * (radius + 3)
        ny = pivot_y - math.cos(n_rad) * (radius + 3)

        # la aguja nace en el borde de la placa inferior: nunca se sale de la caja
        base_x, base_y = cx, pivot_y
        limit = y1 - (8 if compact else 14)
        if pivot_y > limit > ny:
            f = (pivot_y - limit) / (pivot_y - ny)
            base_x, base_y = cx + (nx - cx) * f, limit
        canvas.create_line(base_x + 2, base_y, nx + 2, ny, fill="#000000", width=2 if compact else 3, tags=tags)
        canvas.create_line(base_x, base_y, nx, ny, fill=skin["vu_needle"], width=2 if compact else 3, tags=tags)

        cap_h = 8 if compact else 14
        canvas.create_rectangle(x0 + 2, y1 - cap_h, x1 - 2, y1 - 2, fill="#111827", outline="", tags=tags)


def render_vu_pair(canvas: tk.Canvas, boxes, levels, peaks, labels, skin: dict, compact: bool, state: dict, force: bool = False):
    """Dibuja dos vúmetros reutilizando la parte fija. Solo redibuja agujas si cambiaron."""
    layout_key = (tuple(boxes), id(skin), compact, tuple(labels))
    vals_key = (round(levels[0], 3), round(levels[1], 3), peaks[0] > 0.86, peaks[1] > 0.86)
    if state.get("layout") != layout_key:
        canvas.delete("vu_static")
        for box, lbl in zip(boxes, labels):
            draw_analog_vu_meter(canvas, *box, 0.0, 0.0, lbl, skin, compact=compact, part="static", tags=("vu_static",))
        state["layout"] = layout_key
        state["vals"] = None
    if not force and state.get("vals") == vals_key:
        return
    canvas.delete("vu_dyn")
    for box, lvl, pk, lbl in zip(boxes, levels, peaks, labels):
        draw_analog_vu_meter(canvas, *box, lvl, pk, lbl, skin, compact=compact, part="dynamic", tags=("vu_dyn",))
    state["vals"] = vals_key


def render_led_vu(canvas: tk.Canvas, w: int, h: int, levels, peaks, skin: dict):
    """Vúmetro de LED: dos barras segmentadas (L/R), verde → ámbar → rojo, con marca de pico."""
    canvas.delete("vu_led")
    nseg = 22
    gap = 2
    bar_h = max(6, (h - 8) // 2 - 2)
    seg_w = max(2, (w - 22 - gap * (nseg - 1)) / nseg)
    for row, (lvl, pk, lbl) in enumerate(zip(levels, peaks, ("L", "R"))):
        y0 = 3 + row * (bar_h + 3)
        canvas.create_text(8, y0 + bar_h / 2, text=lbl, fill=skin.get("text_sub", "#9ca3af"), font=("Helvetica", 8, "bold"), tags="vu_led")
        lit = int(round(max(0.0, min(1.0, lvl)) * nseg))
        pk_i = min(nseg - 1, int(max(0.0, min(1.0, pk)) * nseg))
        for i in range(nseg):
            x0 = 18 + i * (seg_w + gap)
            col = "#22c55e" if i < nseg * 0.62 else ("#f59e0b" if i < nseg * 0.86 else "#ef4444")
            on = i < lit or i == pk_i
            canvas.create_rectangle(x0, y0, x0 + seg_w, y0 + bar_h, fill=col if on else "#1b1f27", outline="", tags="vu_led")


class SpectrumBars:
    """Barras de espectro persistentes: se crean una vez y luego solo se mueven (coords)."""

    def __init__(self, canvas: tk.Canvas, tag: str = "spec"):
        self.canvas = canvas
        self.tag = tag
        self.items: list[int] = []
        self.colors: list[str] = []
        self.key = None

    def draw(self, bars, x_start: float, x_end: float, y_bottom: float, max_h: float, gap: float, min_w: float, skin: dict):
        c = self.canvas
        num_b = len(bars)
        if num_b == 0:
            return
        key = (num_b, x_start, x_end, y_bottom, max_h, gap, id(skin))
        if key != self.key:
            c.delete(self.tag)
            self.items = [c.create_rectangle(0, 0, 0, 0, fill=skin["spec_low"], outline="", tags=(self.tag,)) for _ in range(num_b)]
            self.colors = [skin["spec_low"]] * num_b
            self.key = key
        bw = max(min_w, (x_end - x_start - (num_b - 1) * gap) / num_b)
        for i in range(num_b):
            val = float(bars[i])
            bx0 = x_start + i * (bw + gap)
            bh = max(2.0, val * max_h)
            c.coords(self.items[i], bx0, y_bottom - bh, bx0 + bw, y_bottom)
            col = skin["spec_high"] if val > 0.78 else (skin["spec_mid"] if val > 0.45 else skin["spec_low"])
            if col != self.colors[i]:
                c.itemconfigure(self.items[i], fill=col)
                self.colors[i] = col


PLACEHOLDER_WAVE_PEAKS = [0.22 + 0.18 * math.sin(i * 0.25) for i in range(120)]


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS albums (
            id TEXT PRIMARY KEY,
            title TEXT,
            artist TEXT,
            year TEXT,
            cover_path TEXT,
            folder_path TEXT,
            gemini_analysis TEXT DEFAULT '',
            bio_review TEXT DEFAULT '',
            is_favorite INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tracks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            album_id TEXT,
            disc_number INTEGER DEFAULT 1,
            track_number INTEGER,
            title TEXT,
            artist TEXT,
            duration REAL,
            file_path TEXT UNIQUE,
            codec TEXT,
            sample_rate INTEGER,
            bits_per_sample INTEGER,
            lyrics TEXT DEFAULT '',
            is_favorite INTEGER DEFAULT 0,
            play_count INTEGER DEFAULT 0,
            FOREIGN KEY(album_id) REFERENCES albums(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS play_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            track_title TEXT,
            artist TEXT,
            album_title TEXT,
            codec TEXT,
            played_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tabs (
            track_id INTEGER PRIMARY KEY,
            source TEXT,
            url TEXT,
            content TEXT,
            capo INTEGER DEFAULT 0,
            transpose INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS practice (
            file_path TEXT PRIMARY KEY,
            a REAL, b REAL, loop_on INTEGER DEFAULT 0,
            tempo REAL, pitch REAL, stretch_on INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS loops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            track_id INTEGER,
            name TEXT,
            start_sec REAL,
            end_sec REAL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS analysis_cache (
            key TEXT PRIMARY KEY,
            sig TEXT,
            value TEXT
        )
    """)
    alb_cols = [r["name"] for r in cur.execute("PRAGMA table_info(albums)").fetchall()]
    if "is_favorite" not in alb_cols:
        cur.execute("ALTER TABLE albums ADD COLUMN is_favorite INTEGER DEFAULT 0")

    tr_cols = [r["name"] for r in cur.execute("PRAGMA table_info(tracks)").fetchall()]
    if "disc_number" not in tr_cols:
        cur.execute("ALTER TABLE tracks ADD COLUMN disc_number INTEGER DEFAULT 1")
    if "is_favorite" not in tr_cols:
        cur.execute("ALTER TABLE tracks ADD COLUMN is_favorite INTEGER DEFAULT 0")
    if "play_count" not in tr_cols:
        cur.execute("ALTER TABLE tracks ADD COLUMN play_count INTEGER DEFAULT 0")
    for _c in ("composer", "work", "movement", "conductor", "orchestra", "performers", "recording_date"):
        if _c not in tr_cols:  # etiquetas clásica/jazz
            cur.execute(f"ALTER TABLE tracks ADD COLUMN {_c} TEXT DEFAULT ''")
    if "lyrics_synced" not in tr_cols:  # letra con marcas de tiempo (LRC) de lrclib
        cur.execute("ALTER TABLE tracks ADD COLUMN lyrics_synced TEXT DEFAULT ''")
    cur.execute("CREATE TABLE IF NOT EXISTS lyrics_tr (key TEXT PRIMARY KEY, text TEXT)")  # caché de traducciones
    if "file_mtime" not in tr_cols:  # caché incremental: el escaneo omite archivos sin cambios
        cur.execute("ALTER TABLE tracks ADD COLUMN file_mtime REAL DEFAULT 0")
    if "file_size" not in tr_cols:
        cur.execute("ALTER TABLE tracks ADD COLUMN file_size INTEGER DEFAULT 0")

    # Índices: abrir un álbum y los filtros (Favoritos / Hi-Res / SACD) dejan de recorrer toda la tabla.
    cur.execute("CREATE INDEX IF NOT EXISTS idx_tracks_album ON tracks(album_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_albums_artist ON albums(artist)")
    # WAL: el escaneo en segundo plano ya no bloquea las lecturas de la interfaz.
    try:
        cur.execute("PRAGMA journal_mode=WAL")
    except Exception:
        pass

    conn.commit()
    conn.close()


init_db()


def save_setting(key: str, value: str):
    conn = get_db()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()


def get_setting(key: str, default: str = "") -> str:
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default



def _file_sig(path: str) -> str:
    try:
        st = os.stat(path)
        return f"{int(st.st_mtime)}:{st.st_size}"
    except OSError:
        return ""


def cache_lookup(key: str, sig: str) -> Optional[str]:
    """Valor guardado en analysis_cache si la firma (mtime:tamaño) coincide; None si no existe o cambió."""
    if not sig:
        return None
    try:
        conn = get_db()
        row = conn.execute("SELECT sig, value FROM analysis_cache WHERE key = ?", (key,)).fetchone()
        conn.close()
        return row["value"] if row and row["sig"] == sig else None
    except Exception:
        return None


def cache_store(key: str, sig: str, value: str):
    if not sig:
        return
    try:
        conn = get_db()
        conn.execute("INSERT OR REPLACE INTO analysis_cache (key, sig, value) VALUES (?, ?, ?)", (key, sig, value))
        conn.commit()
        conn.close()
    except Exception:
        pass


def cached_analysis(kind: str, path: str, seg_start: float, seg_end: Optional[float], fn):
    """Resultado JSON de fn() cacheado por pista (invalida si cambia el archivo). fn debe devolver un dict serializable."""
    import json as _json
    key = f"{kind}:{path}:{seg_start}:{seg_end}"
    sig = _file_sig(path)
    hit = cache_lookup(key, sig)
    if hit is not None:
        try:
            return _json.loads(hit)
        except Exception:
            pass
    val = fn()
    cache_store(key, sig, _json.dumps(val))
    return val


NOTES_SHARP = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT_TO_SHARP = {
    "Db": "C#", "Eb": "D#", "Fb": "E", "Gb": "F#",
    "Ab": "G#", "Bb": "A#", "Cb": "B", "E#": "F", "B#": "C"
}
CHORD_LINE_RE = re.compile(
    r"(^|[\s|(/\[-])([A-G](?:#|b)?(?:m|maj|min|dim|aug|sus|add|M)?[0-9]*(?:\([^)]*\))?(?:\/[A-G](?:#|b)?)?)(?=$|[\s|)\]/,-])"
)


def shift_chord_note(note: str, semitones: int) -> str:
    clean = FLAT_TO_SHARP.get(note, note)
    if clean not in NOTES_SHARP:
        return note
    idx = NOTES_SHARP.index(clean)
    return NOTES_SHARP[(idx + semitones + 120) % 12]


def transpose_chord_sheet(text: str, semitones: int) -> str:
    if not text or semitones == 0:
        return text

    def repl(match):
        prefix, chord = match.group(1), match.group(2)
        parts = chord.split("/")
        m_root = re.match(r"^([A-G](?:#|b)?)(.*)$", parts[0])
        if not m_root:
            return match.group(0)
        new_chord = shift_chord_note(m_root.group(1), semitones) + m_root.group(2)
        if len(parts) == 2:
            m_bass = re.match(r"^([A-G](?:#|b)?)(.*)$", parts[1])
            if m_bass:
                new_chord += "/" + shift_chord_note(m_bass.group(1), semitones) + m_bass.group(2)
            else:
                new_chord += "/" + parts[1]
        return prefix + new_chord

    return "\n".join(CHORD_LINE_RE.sub(repl, line) for line in text.splitlines())


def clean_music_metadata(artist: str, title: str) -> tuple[str, str]:
    a = (artist or "").strip()
    t = (title or "").strip()

    # Quitar numeracion inicial tipo "01 - ", "01. ", "1 "
    t = re.sub(r"^\d{1,3}[\s.\-_]+", "", t).strip()
    # Si el titulo incluye "Artista - Cancion", extraer la cancion
    if " - " in t and a and a.lower() in t.split(" - ", 1)[0].lower():
        t = t.split(" - ", 1)[1].strip()

    # Quitar etiquetas entre parentesis/corchetes (Remastered, Live, En Vivo, Acoustic, etc.)
    t = re.sub(r"\s*[\(\[]\s*(?:remaster|live|en vivo|ac[uú]stic|versi[oó]n|demo|bonus|edit|mono|stereo|feat|ft).*?[\)\]]", "", t, flags=re.IGNORECASE).strip()
    t = re.sub(r"\s+-\s+(?:remaster|live|en vivo|ac[uú]stic|demo).*$", "", t, flags=re.IGNORECASE).strip()

    # Limpiar colaboraciones en artista ("Silvio Rodriguez feat. ...", "Artist1 & Artist2")
    a = re.split(r"\s+(?:feat\.?|ft\.?|con|with|vs\.?)\s+", a, flags=re.IGNORECASE)[0].strip()
    if "," in a and not a.lower().startswith("crosby"):
        a = a.split(",")[0].strip()

    return a, t


def _strip_accents(text: str) -> str:
    s = unicodedata.normalize("NFD", (text or "").lower().strip())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def slugify_lacuerda(text: str) -> str:
    s = _strip_accents(text)
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", "_", s.strip())


def slugify_cifraclub(text: str) -> str:
    s = _strip_accents(text)
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", "-", s.strip())


def _extract_pre_from_html(raw_html: str) -> str:
    # Buscar bloques <pre> y elegir el mas largo con contenido musical
    pres = re.findall(r"<pre[^>]*>(.*?)</pre>", raw_html, re.IGNORECASE | re.DOTALL)
    best = ""
    for block in pres:
        txt = re.sub(r"<br\s*/?>", "\n", block, flags=re.IGNORECASE)
        txt = re.sub(r"<[^>]+>", "", txt)
        txt = html.unescape(txt).strip("\r\n")
        if len(txt) > len(best):
            best = txt
    return best


def search_online_tabs(artist: str, title: str, use_ai: bool = False) -> tuple[str, str, str]:
    clean_artist, clean_title = clean_music_metadata(artist, title)
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept-Language": "es-CL,es;q=0.9,en;q=0.8"
    }

    a_slug = slugify_lacuerda(clean_artist)
    t_slug = slugify_lacuerda(clean_title)
    q_enc = urllib.parse.quote_plus(f"{clean_artist} {clean_title}".strip())
    lc_search_url = f"https://acordes.lacuerda.net/busca.php?canc={q_enc}"

    # Variantes de artista (LaCuerda suele quitar "los_", "las_", "el_", "la_")
    artist_slugs = []
    if a_slug:
        artist_slugs.append(a_slug)
        no_art = re.sub(r"^(los|las|el|la|the)_", "", a_slug)
        if no_art and no_art != a_slug:
            artist_slugs.append(no_art)

    # 1. Intento directo + variantes en LaCuerda.net
    for art_s in artist_slugs:
        if not t_slug:
            continue
        direct_urls = [
            f"https://acordes.lacuerda.net/{art_s}/{t_slug}.shtml",
            f"https://acordes.lacuerda.net/{art_s}/{t_slug}-1.shtml",
            f"https://acordes.lacuerda.net/{art_s}/{t_slug}-2.shtml",
            f"https://acordes.lacuerda.net/{art_s}/{t_slug}-3.shtml",
        ]
        for url in direct_urls:
            try:
                r = requests.get(url, headers=headers, timeout=5)
                if r.status_code == 200:
                    raw_html = r.content.decode("iso-8859-1", errors="ignore")
                    clean = _extract_pre_from_html(raw_html)
                    if len(clean) > 45:
                        return "LaCuerda.net", url, clean
            except Exception:
                pass

        # 1B. Rastreo del indice del artista en LaCuerda.net (fuzzy match sobre el catalogo real del artista)
        try:
            idx_url = f"https://acordes.lacuerda.net/{art_s}/"
            r_idx = requests.get(idx_url, headers=headers, timeout=5)
            if r_idx.status_code == 200:
                idx_html = r_idx.content.decode("iso-8859-1", errors="ignore")
                links = re.findall(r'href=["\']([a-z0-9_\-]+)\.shtml["\']', idx_html, re.IGNORECASE)
                target_words = set(w for w in t_slug.split("_") if len(w) > 2)
                best_link = None
                best_score = 0.0
                for lnk in set(links):
                    lnk_base = re.sub(r"-\d+$", "", lnk.lower())
                    if lnk_base == t_slug:
                        best_link = lnk
                        best_score = 1.0
                        break
                    lnk_words = set(w for w in lnk_base.split("_") if len(w) > 2)
                    if target_words and lnk_words:
                        overlap = len(target_words & lnk_words) / max(len(target_words), len(lnk_words))
                        if overlap > best_score and overlap >= 0.65:
                            best_score = overlap
                            best_link = lnk
                if best_link:
                    matched_url = f"https://acordes.lacuerda.net/{art_s}/{best_link}.shtml"
                    r_m = requests.get(matched_url, headers=headers, timeout=5)
                    if r_m.status_code == 200:
                        clean = _extract_pre_from_html(r_m.content.decode("iso-8859-1", errors="ignore"))
                        if len(clean) > 45:
                            return "LaCuerda.net", matched_url, clean
        except Exception:
            pass

    # 2. CifraClub (excelente cobertura en español, trova, rock latino e ingles)
    cc_art = slugify_cifraclub(clean_artist)
    cc_tit = slugify_cifraclub(clean_title)
    if cc_art and cc_tit:
        cc_url = f"https://www.cifraclub.com/{cc_art}/{cc_tit}/"
        try:
            r_cc = requests.get(cc_url, headers=headers, timeout=5)
            if r_cc.status_code == 200:
                clean = _extract_pre_from_html(r_cc.text)
                if len(clean) > 45:
                    return "CifraClub", cc_url, clean
        except Exception:
            pass

    # 3. Respaldo inteligente con Gemini API si esta configurada
    if use_ai:
        try:
            prompt = (
                f"Escribe la letra completa con los acordes de guitarra en notacion americana (C, D, E, F, G, A, B, Am, G7, etc.) "
                f"colocados exactamente encima de las silabas correspondientes para la cancion '{clean_title}' de '{clean_artist}'. "
                f"Indica al inicio si lleva cejilla (Capo). Devuelve unicamente la hoja de acordes en texto plano monoespaciado, sin saludos ni explicaciones."
            )
            g_txt = ai_generate(prompt, timeout=30)
            g_txt = re.sub(r"^```[a-zA-Z]*\n?|```$", "", g_txt.strip()).strip()
            if len(g_txt) > 50:
                return "IA (Acordes)", lc_search_url, g_txt
        except Exception:
            pass

    # 4. Songsterr API metadata fallback
    st_search_url = f"https://www.songsterr.com/?pattern={q_enc}"
    try:
        r_st = requests.get(f"https://www.songsterr.com/a/ra/songs.json?pattern={q_enc}", headers=headers, timeout=5)
        if r_st.status_code == 200:
            items = r_st.json()
            if items and isinstance(items, list):
                song = items[0]
                s_id = song.get("id")
                s_title = song.get("title", clean_title)
                s_artist = song.get("artist", {}).get("name", clean_artist)
                direct_st = f"https://www.songsterr.com/a/wsa/{slugify_cifraclub(s_artist)}-{slugify_cifraclub(s_title)}-tab-s{s_id}"
                tr_names = ", ".join(t.get("name", "Pista") for t in song.get("tracks", [])[:5])
                summary = (
                    f"[Tablatura detectada en Songsterr]\n"
                    f"Artista: {s_artist}\n"
                    f"Cancion: {s_title}\n"
                    f"Pistas:  {tr_names or 'Tablatura Guitar Pro'}\n\n"
                    f"Pulsa 'Web' arriba para abrirla en el navegador o 'Editar / Pegar' para guardar tus acordes offline."
                )
                return "Songsterr", direct_st, summary
    except Exception:
        pass

    return "Sin coincidencia", lc_search_url, ""


class TenBandEQ:
    FREQS = [31.5, 63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0]
    Q_VAL = 1.414

    def __init__(self):
        self.gains_db = [0.0] * 10
        self.preamp_db = 0.0
        self.enabled = False
        self.sample_rate = 44100
        self.filters = []
        # Las 10 bandas como una cascada SOS: un solo sosfilt para ambos canales.
        self._identity_sos = np.array([1.0, 0.0, 0.0, 1.0, 0.0, 0.0], dtype=np.float64)
        self.N_PEQ = 6  # bandas paramétricas extra (tipo, frecuencia, ganancia, Q)
        self.peq = [{"type": "Pico", "f": 1000.0, "gain": 0.0, "q": 1.0} for _ in range(self.N_PEQ)]
        self._has_filters = False
        self.sos = np.tile(self._identity_sos, (10 + self.N_PEQ, 1))
        self.zi = np.zeros((10 + self.N_PEQ, 2, 2), dtype=np.float64)

        self.crossfeed_enabled = False
        self.crossfeed_level = 0.32
        self.balance_lr = 0.0
        self._cf_delay_samples = 14
        self._cf_hist_l = np.zeros(self._cf_delay_samples, dtype=np.float32)
        self._cf_hist_r = np.zeros(self._cf_delay_samples, dtype=np.float32)
        self._cf_lp_b = np.array([0.1, 0.1], dtype=np.float32)
        self._cf_lp_a = np.array([1.0, -0.8], dtype=np.float32)
        self._cf_zi_l = np.zeros(1, dtype=np.float32)
        self._cf_zi_r = np.zeros(1, dtype=np.float32)

        self._recompute()

    def set_sample_rate(self, sr: int):
        if sr != self.sample_rate:
            self.sample_rate = sr
            self.zi.fill(0.0)
            self._cf_delay_samples = max(4, min(120, int(sr * 0.00032)))
            self._cf_hist_l = np.zeros(self._cf_delay_samples, dtype=np.float32)
            self._cf_hist_r = np.zeros(self._cf_delay_samples, dtype=np.float32)
            fc = 720.0
            w0 = 2.0 * math.pi * fc / max(8000.0, float(sr))
            alpha = w0 / (w0 + 1.0)
            self._cf_lp_b = np.array([alpha], dtype=np.float32)
            self._cf_lp_a = np.array([1.0, -(1.0 - alpha)], dtype=np.float32)
            self._cf_zi_l.fill(0.0)
            self._cf_zi_r.fill(0.0)
            self._recompute()

    def set_gains(self, gains_db: list[float], preamp_db: Optional[float] = None):
        self.gains_db = list(gains_db)
        if preamp_db is not None:
            self.preamp_db = float(preamp_db)
        self._recompute()

    def _recompute(self):
        new_filters = []
        new_sos = np.tile(self._identity_sos, (10 + self.N_PEQ, 1))
        fs = max(8000.0, float(self.sample_rate))
        for band, (f0, db) in enumerate(zip(self.FREQS, self.gains_db)):
            if abs(db) < 0.05 or f0 >= fs * 0.48:
                new_filters.append(None)
                continue
            A = 10.0 ** (db / 40.0)
            w0 = 2.0 * math.pi * f0 / fs
            alpha = math.sin(w0) / (2.0 * self.Q_VAL)
            cos_w0 = math.cos(w0)

            b0 = 1.0 + alpha * A
            b1 = -2.0 * cos_w0
            b2 = 1.0 - alpha * A
            a0 = 1.0 + alpha / A
            a1 = -2.0 * cos_w0
            a2 = 1.0 - alpha / A

            b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float32)
            a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float32)
            new_filters.append((b, a))
            new_sos[band] = [b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]
        # Bandas paramétricas (RBJ): pico, shelf grave, shelf agudo
        for k, band in enumerate(self.peq):
            db = float(band["gain"])
            f0 = float(band["f"])
            if abs(db) < 0.05 or f0 >= fs * 0.48 or f0 < 10:
                continue
            q = max(0.1, float(band["q"]))
            A = 10.0 ** (db / 40.0)
            w0 = 2.0 * math.pi * f0 / fs
            cw, sw = math.cos(w0), math.sin(w0)
            alpha = sw / (2.0 * q)
            t = band["type"]
            if t == "Shelf grave":
                sq = 2.0 * math.sqrt(A) * alpha
                b0 = A * ((A + 1) - (A - 1) * cw + sq); b1 = 2 * A * ((A - 1) - (A + 1) * cw); b2 = A * ((A + 1) - (A - 1) * cw - sq)
                a0 = (A + 1) + (A - 1) * cw + sq; a1 = -2 * ((A - 1) + (A + 1) * cw); a2 = (A + 1) + (A - 1) * cw - sq
            elif t == "Shelf agudo":
                sq = 2.0 * math.sqrt(A) * alpha
                b0 = A * ((A + 1) + (A - 1) * cw + sq); b1 = -2 * A * ((A - 1) + (A + 1) * cw); b2 = A * ((A + 1) + (A - 1) * cw - sq)
                a0 = (A + 1) - (A - 1) * cw + sq; a1 = 2 * ((A - 1) - (A + 1) * cw); a2 = (A + 1) - (A - 1) * cw - sq
            else:
                b0 = 1.0 + alpha * A; b1 = -2.0 * cw; b2 = 1.0 - alpha * A
                a0 = 1.0 + alpha / A; a1 = -2.0 * cw; a2 = 1.0 - alpha / A
            new_sos[10 + k] = [b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]
            new_filters.append((None, None))
        self._has_filters = any(f is not None for f in new_filters)
        self.filters = new_filters
        self.sos = new_sos

    def set_peq(self, bands: list):
        for k, b in enumerate(bands[:self.N_PEQ]):
            self.peq[k] = dict(b)
        self._recompute()

    def _apply_crossfeed(self, stereo: np.ndarray) -> np.ndarray:
        # Retardo vectorizado (antes era un bucle Python muestra por muestra dentro del callback de audio,
        # y con bloques de más de 128 muestras el anillo se sobrescribía y el retardo quedaba mal).
        n = stereo.shape[0]
        d = self._cf_delay_samples
        if self._cf_hist_l.shape[0] != d:
            self._cf_hist_l = np.zeros(d, dtype=np.float32)
            self._cf_hist_r = np.zeros(d, dtype=np.float32)

        l_in = stereo[:, 0]
        r_in = stereo[:, 1]
        buf_l = np.concatenate((self._cf_hist_l, l_in))
        buf_r = np.concatenate((self._cf_hist_r, r_in))
        del_l = buf_l[:n]
        del_r = buf_r[:n]
        self._cf_hist_l = buf_l[n:].copy()
        self._cf_hist_r = buf_r[n:].copy()

        lp_l, self._cf_zi_l = lfilter(self._cf_lp_b, self._cf_lp_a, del_l, zi=self._cf_zi_l)
        lp_r, self._cf_zi_r = lfilter(self._cf_lp_b, self._cf_lp_a, del_r, zi=self._cf_zi_r)

        feed = self.crossfeed_level
        direct = 1.0 - (feed * 0.35)
        out = np.empty_like(stereo)
        out[:, 0] = l_in * direct + lp_r * feed
        out[:, 1] = r_in * direct + lp_l * feed
        return out

    def process(self, block: np.ndarray) -> np.ndarray:
        out = block
        needs_copy = self.enabled or self.crossfeed_enabled or abs(self.balance_lr) > 0.01
        if needs_copy:
            out = out.copy()

        if self.enabled:
            if abs(self.preamp_db) > 0.05:
                out *= (10.0 ** (self.preamp_db / 20.0))
            if self._has_filters:
                filtered, self.zi = sosfilt(self.sos, out, axis=0, zi=self.zi)
                out = filtered.astype(np.float32, copy=False)

        if self.crossfeed_enabled:
            out = self._apply_crossfeed(out)

        if abs(self.balance_lr) > 0.01:
            bal = max(-1.0, min(1.0, self.balance_lr))
            gain_l = 1.0 if bal <= 0.0 else (1.0 - bal)
            gain_r = 1.0 if bal >= 0.0 else (1.0 + bal)
            out[:, 0] *= gain_l
            out[:, 1] *= gain_r

        if needs_copy and np.max(np.abs(out)) > 0.98:
            out = np.tanh(out)
        return out


class CoreAudioHog:
    """Modo exclusivo (Hog Mode) de CoreAudio vía ctypes: ningún otro programa puede usar el dispositivo mientras esté activo."""

    class _Addr(ctypes.Structure):
        _fields_ = [("sel", ctypes.c_uint32), ("scope", ctypes.c_uint32), ("elem", ctypes.c_uint32)]

    _ca = None
    _cf = None

    @staticmethod
    def _fcc(x: str) -> int:
        return int.from_bytes(x.encode("ascii"), "big")

    @classmethod
    def _init(cls):
        if cls._ca is None:
            cls._ca = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
            cls._cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
            cls._cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
            cls._cf.CFStringGetCString.restype = ctypes.c_bool
            cls._cf.CFRelease.argtypes = [ctypes.c_void_p]
            for fn in ("AudioObjectGetPropertyDataSize", "AudioObjectGetPropertyData", "AudioObjectSetPropertyData"):
                getattr(cls._ca, fn).restype = ctypes.c_int32

    @classmethod
    def _addr(cls, sel: str):
        return cls._Addr(cls._fcc(sel), cls._fcc("glob"), 0)

    @classmethod
    def device_ids(cls) -> list:
        cls._init()
        a = cls._addr("dev#")
        size = ctypes.c_uint32(0)
        if cls._ca.AudioObjectGetPropertyDataSize(1, ctypes.byref(a), 0, None, ctypes.byref(size)) != 0:
            return []
        n = size.value // 4
        arr = (ctypes.c_uint32 * n)()
        if cls._ca.AudioObjectGetPropertyData(1, ctypes.byref(a), 0, None, ctypes.byref(size), arr) != 0:
            return []
        return list(arr)

    @classmethod
    def device_name(cls, dev: int) -> str:
        cls._init()
        a = cls._addr("lnam")
        ref = ctypes.c_void_p()
        size = ctypes.c_uint32(ctypes.sizeof(ref))
        if cls._ca.AudioObjectGetPropertyData(dev, ctypes.byref(a), 0, None, ctypes.byref(size), ctypes.byref(ref)) != 0 or not ref.value:
            return ""
        buf = ctypes.create_string_buffer(256)
        ok = cls._cf.CFStringGetCString(ref, buf, 256, 0x08000100)
        cls._cf.CFRelease(ref)
        return buf.value.decode("utf-8", "ignore") if ok else ""

    @classmethod
    def find_device(cls, name: str) -> Optional[int]:
        for d in cls.device_ids():
            if cls.device_name(d) == name:
                return d
        return None

    @classmethod
    def owner(cls, dev: int) -> int:
        """pid propietario del modo exclusivo, o -1 si está libre."""
        cls._init()
        a = cls._addr("oink")
        pid = ctypes.c_int32(-1)
        size = ctypes.c_uint32(4)
        if cls._ca.AudioObjectGetPropertyData(dev, ctypes.byref(a), 0, None, ctypes.byref(size), ctypes.byref(pid)) != 0:
            return -2
        return pid.value

    @classmethod
    def _set(cls, dev: int, pid: int) -> int:
        cls._init()
        a = cls._addr("oink")
        v = ctypes.c_int32(pid)
        return cls._ca.AudioObjectSetPropertyData(dev, ctypes.byref(a), 0, None, 4, ctypes.byref(v))

    @classmethod
    def acquire(cls, dev: int) -> bool:
        cur = cls.owner(dev)
        if cur == os.getpid():
            return True
        if cur not in (-1, -2):
            return False
        cls._set(dev, os.getpid())
        return cls.owner(dev) == os.getpid()

    @classmethod
    def release(cls, dev: int):
        if cls.owner(dev) == os.getpid():
            cls._set(dev, -1)


class PartitionedConvolver:
    """Convolución estéreo en tiempo real por particiones uniformes (overlap-save con FFT). Latencia: un bloque."""

    def __init__(self, ir: np.ndarray, block: int = 1024):
        B = self.B = block
        L = len(ir)
        P = self.P = max(1, -(-L // B))
        irp = np.zeros((P * B, 2), dtype=np.float32)
        irp[:L] = ir
        self.H = np.fft.rfft(irp.reshape(P, B, 2), n=2 * B, axis=1).astype(np.complex64)
        self.X = np.zeros((P, B + 1, 2), dtype=np.complex64)
        self.idx = 0
        self.prev = np.zeros((B, 2), dtype=np.float32)
        self.inbuf = np.zeros((0, 2), dtype=np.float32)
        self.outbuf = np.zeros((B, 2), dtype=np.float32)

    def _block(self, blk: np.ndarray) -> np.ndarray:
        B, P = self.B, self.P
        Xn = np.fft.rfft(np.concatenate((self.prev, blk)), axis=0).astype(np.complex64)
        self.prev = blk.copy()
        self.idx = (self.idx - 1) % P
        self.X[self.idx] = Xn
        i = self.idx
        Y = (self.H[:P - i] * self.X[i:]).sum(axis=0)
        if i:
            Y += (self.H[P - i:] * self.X[:i]).sum(axis=0)
        return np.fft.irfft(Y, n=2 * B, axis=0)[B:].astype(np.float32)

    def process(self, stereo: np.ndarray) -> np.ndarray:
        n = stereo.shape[0]
        self.inbuf = np.concatenate((self.inbuf, stereo))
        while len(self.inbuf) >= self.B:
            blk = self.inbuf[:self.B]
            self.inbuf = self.inbuf[self.B:]
            self.outbuf = np.concatenate((self.outbuf, self._block(blk)))
        out = self.outbuf[:n]
        self.outbuf = self.outbuf[n:]
        return out

    @staticmethod
    def load_ir(path: str, target_sr: int, max_seconds: float = 2.0) -> np.ndarray:
        """Lee un WAV/FLAC de respuesta al impulso (p. ej. exportado de REW), lo pasa a target_sr y lo normaliza (|H| <= 1)."""
        from scipy.signal import resample_poly
        from math import gcd
        data, sr = sf.read(path, dtype="float32", always_2d=True)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        data = data[:, :2]
        if sr != target_sr:
            g = gcd(int(sr), int(target_sr))
            data = resample_poly(data, int(target_sr) // g, int(sr) // g, axis=0).astype(np.float32)
        data = data[:int(max_seconds * target_sr)]
        peak = float(np.abs(np.fft.rfft(data, axis=0)).max())
        if peak > 1.0:
            data = data / peak
        return np.ascontiguousarray(data, dtype=np.float32)


class RubberStretcher:
    """Time-stretch / pitch-shift en tiempo real con librubberband (ctypes, motor R3). None si no está instalada."""
    OPT = 0x00000001 | 0x10000000 | 0x20000000  # RealTime | ChannelsTogether | EngineFiner
    _lib = None

    @classmethod
    def available(cls) -> bool:
        return cls._load() is not None

    @classmethod
    def _load(cls):
        if cls._lib is not None:
            return cls._lib or None
        import ctypes, ctypes.util
        cands = []
        base = getattr(sys, "_MEIPASS", None)
        if base:
            cands.append(os.path.join(base, "librubberband.3.dylib"))
        cands += [ctypes.util.find_library("rubberband") or "", "/opt/homebrew/lib/librubberband.dylib", "/usr/local/lib/librubberband.dylib"]
        for c in cands:
            if not c:
                continue
            try:
                lib = ctypes.CDLL(c)
                lib.rubberband_new.restype = ctypes.c_void_p
                lib.rubberband_new.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_double, ctypes.c_double]
                lib.rubberband_delete.argtypes = [ctypes.c_void_p]
                lib.rubberband_reset.argtypes = [ctypes.c_void_p]
                lib.rubberband_set_time_ratio.argtypes = [ctypes.c_void_p, ctypes.c_double]
                lib.rubberband_set_pitch_scale.argtypes = [ctypes.c_void_p, ctypes.c_double]
                lib.rubberband_process.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_int]
                lib.rubberband_available.argtypes = [ctypes.c_void_p]
                lib.rubberband_available.restype = ctypes.c_int
                lib.rubberband_retrieve.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
                lib.rubberband_retrieve.restype = ctypes.c_uint
                cls._lib = lib
                return lib
            except Exception:
                continue
        cls._lib = False
        return None

    def __init__(self, sample_rate: int, tempo: float = 1.0, semitones: float = 0.0):
        import ctypes
        self._ct = ctypes
        self.lib = self._load()
        if not self.lib:
            raise RuntimeError("librubberband no disponible")
        self.sr = sample_rate
        self.h = self.lib.rubberband_new(sample_rate, 2, self.OPT, 1.0 / tempo, 2.0 ** (semitones / 12.0))

    def set_params(self, tempo: float, semitones: float):
        self.lib.rubberband_set_time_ratio(self.h, 1.0 / max(0.25, tempo))
        self.lib.rubberband_set_pitch_scale(self.h, 2.0 ** (semitones / 12.0))

    def reset(self):
        self.lib.rubberband_reset(self.h)

    def process(self, stereo: np.ndarray, final: bool = False):
        ct = self._ct
        n = stereo.shape[0]
        l = np.ascontiguousarray(stereo[:, 0], dtype=np.float32)
        r = np.ascontiguousarray(stereo[:, 1], dtype=np.float32)
        arr = (ct.c_void_p * 2)(l.ctypes.data, r.ctypes.data)
        self.lib.rubberband_process(self.h, arr, n, 1 if final else 0)

    def retrieve_all(self):
        """Devuelve una lista de bloques (n,2) float32 listos para el buffer."""
        ct = self._ct
        out = []
        while True:
            avail = self.lib.rubberband_available(self.h)
            if avail <= 0:
                break
            n = min(avail, 16384)
            l = np.empty(n, dtype=np.float32)
            r = np.empty(n, dtype=np.float32)
            arr = (ct.c_void_p * 2)(l.ctypes.data, r.ctypes.data)
            got = self.lib.rubberband_retrieve(self.h, arr, n)
            if got <= 0:
                break
            out.append(np.stack((l[:got], r[:got]), axis=1))
        return out

    def close(self):
        try:
            self.lib.rubberband_delete(self.h)
        except Exception:
            pass


def _safe_callback(fn):
    """Callback de audio a prueba de fallos: ante cualquier excepción deja silencio en el bloque y NO aborta el hilo de audio."""
    def wrapper(self, outdata, frames, time_info, status):
        try:
            if status:  # underflow/overflow/prellenado: solo se cuenta (se sigue sonando con normalidad)
                self._cb_status = getattr(self, "_cb_status", 0) + 1
            fn(self, outdata, frames, time_info, status)
            self._cb_errors = 0
        except Exception:
            self._cb_errors = getattr(self, "_cb_errors", 0) + 1
            try:
                outdata.fill(0)
            except Exception:
                pass
    wrapper.__name__ = fn.__name__
    return wrapper


def _smooth_mouse_wheel(self, event):
    """Scroll con trackpad/rueda en píxeles (sustituye al de CustomTkinter, que movía 'unidades' enteras y daba tirones)."""
    try:
        if not self._check_if_valid_scroll(event.widget):
            return
        cv = self._parent_canvas
        top, bottom = cv.yview()
        if top <= 0.0 and bottom >= 1.0:
            return
        bb = cv.bbox("all")
        H = max(1, (bb[3] - bb[1]) if bb else 1)
        d = event.delta if abs(event.delta) < 400 else (400 if event.delta > 0 else -400)
        px = d * 4.0 if abs(d) <= 3 else d * 1.6  # ruedas con saltos (±1..3) más amplias; trackpad ya viene en píxeles
        cv.yview_moveto(max(0.0, min(1.0 - (bottom - top), top - px / H)))
    except Exception:
        pass


ctk.CTkScrollableFrame._mouse_wheel_all = _smooth_mouse_wheel


def _mix(c1, c2, t):
    """Mezcla dos colores hex (t=0 → c1, t=1 → c2): simula relieve y translucidez sin transparencia real de Tk."""
    try:
        a = [int(c1.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        b = [int(c2.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))
    except Exception:
        return c1


def _relief_edge(bg, light):
    """Borde de relieve: un tono más claro que el fondo en skins oscuras (luz cenital) y más oscuro en las claras."""
    return _mix(bg, "#000000", 0.10) if light else _mix(bg, "#ffffff", 0.09)


def _touchpad_scroll(app, event):
    """Tk 9 en macOS envía el trackpad como <TouchpadScroll> (no <MouseWheel>): CustomTkinter no lo conoce, por eso no desplazaba."""
    try:
        w = event.widget
        while w is not None and not isinstance(w, ctk.CTkScrollableFrame):
            if isinstance(w, (ctk.CTkTextbox, tk.Text, tk.Listbox, ttk.Treeview)):
                return
            w = getattr(w, "master", None)
        if w is None:
            return
        dx, dy = (int(v) for v in app.tk.call("tk::PreciseScrollDeltas", event.delta))
        cv = w._parent_canvas
        top, bottom = cv.yview()
        if dy and not (top <= 0.0 and bottom >= 1.0):
            bb = cv.bbox("all")
            H = max(1, (bb[3] - bb[1]) if bb else 1)
            cv.yview_moveto(max(0.0, min(1.0 - (bottom - top), top - dy / H)))
        return "break"
    except Exception:
        pass


class ProAudioEngine:
    def __init__(self, on_track_end=None, on_analysis_ready=None, on_gapless_advance=None):
        self.stream: Optional[sd.OutputStream] = None
        self.sf_file: Optional[sf.SoundFile] = None
        self.next_sf_file: Optional[sf.SoundFile] = None
        self.next_track_queued: Optional[dict] = None
        self.next_seg_start: float = 0.0
        self.next_seg_end: Optional[float] = None
        self.next_readable_path: Optional[str] = None

        self.ffmpeg_proc: Optional[subprocess.Popen] = None
        self.temp_wav: Optional[str] = None
        self.cached_decoded_source: Optional[str] = None
        self.cached_decoded_wav: Optional[str] = None

        self.current_track: Optional[dict] = None
        self.is_playing = False
        self.is_paused = False
        self.is_stream_mode = False
        self.is_native_dsd_pipe = False
        self.volume = 1.0
        self.stretch_enabled = False   # tempo/tono (Rubberband): rompe bit-perfect mientras está activo
        self.tempo = 1.0
        self.pitch_semitones = 0.0
        self._stretcher = None
        self.sample_rate = 44100
        self.played_frames = 0
        self.seek_offset_sec = 0.0
        self.segment_start_sec = 0.0
        self.segment_end_sec: Optional[float] = None
        self.output_device_index: Optional[int] = None

        self.eq = TenBandEQ()
        self.replaygain_enabled = False
        self.replaygain_gain = 1.0
        self.conv = None               # PartitionedConvolver activo (None = bypass)
        self.conv_enabled = False
        self.conv_path = ""
        self._conv_ir_name = ""
        self.dither_enabled = False    # TPDF solo cuando el audio se modifica (volumen/DSP); apagado = bit-perfect
        self._dither_rng = np.random.default_rng()
        self.replaygain_mode = "pista"   # "pista" | "álbum"
        self._album_rg_cache = {}
        self.spectrum_bars = np.zeros(32, dtype=np.float32)

        self.waveform_peaks: list[float] = []
        self.dynamic_range_score: str = "—"
        self.integrated_lufs: str = "—"

        self.vu_levels = [0.0, 0.0]
        self.vu_peaks = [0.0, 0.0]

        self.lock = threading.Lock()
        self.on_track_end = on_track_end
        self.on_analysis_ready = on_analysis_ready
        self.on_gapless_advance = on_gapless_advance
        self._ended_flag = False

        # Buffer circular de lectura: el hilo lector llena, _audio_callback solo copia.
        self.RB_SECONDS = 2.0
        self.RB_CHUNK = 4096
        self._rb: Optional[np.ndarray] = None
        self._rb_cap = 0
        self._rb_read = 0
        self._rb_written = 0
        self._rb_eof = False
        self._rb_ended = False
        self._rb_events: list = []
        self._rb_lock = threading.Lock()
        self.state_lock = threading.RLock()
        self._reader_thread: Optional[threading.Thread] = None
        self._reader_stop: Optional[threading.Event] = None
        self._reader_seg_end: Optional[float] = None

        # Temporales de la precarga gapless (formatos convertidos / CUE)
        self.next_temp_wav: Optional[str] = None
        self.next_readable_source: Optional[str] = None
        self._preload_token = 0
        # Generaciones: invalidan avisos atrasados (fin de pista / gapless) tras un play() o stop.
        self.play_generation = 0
        self.gapless_generation = -1
        import atexit
        atexit.register(self._cleanup_temp_files)

    # ---------- Buffer circular + hilo lector ----------
    @property
    def stretch_active(self) -> bool:
        return (self.stretch_enabled and self._stretcher is not None and (abs(self.tempo - 1.0) > 1e-3 or abs(self.pitch_semitones) > 1e-3)
                and not self.is_native_dsd_pipe and not self.is_stream_mode)

    def set_stretch(self, enabled: bool, tempo: float, semitones: float):
        """Activa/ajusta tempo y tono. Reposiciona en el mismo punto para vaciar el buffer ya estirado."""
        tempo = max(0.5, min(2.0, tempo))
        semitones = max(-12.0, min(12.0, semitones))
        if enabled and not RubberStretcher.available():
            raise RuntimeError("Falta librubberband (brew install rubberband)")
        pos = self.get_position() if self.current_track else 0.0
        with self.state_lock:
            if enabled:
                if self._stretcher is None or self._stretcher.sr != self.sample_rate:
                    if self._stretcher is not None:
                        self._stretcher.close()
                    self._stretcher = RubberStretcher(self.sample_rate, tempo, semitones)
                self._stretcher.set_params(tempo, semitones)
                self._stretcher.reset()
            self.stretch_enabled = enabled
            self.tempo = tempo
            self.pitch_semitones = semitones
        if self.current_track and not self.is_stream_mode:
            self.seek(pos, smooth=True)

    def _stretch_reset(self):
        if self._stretcher is not None:
            try:
                self._stretcher.reset()
            except Exception:
                pass

    def _rb_reset(self, sample_rate: int):
        if self._stretcher is not None and self._stretcher.sr != sample_rate:
            self._stretcher.close()
            self._stretcher = RubberStretcher(sample_rate, self.tempo, self.pitch_semitones) if self.stretch_enabled else None
        self._stretch_reset()
        cap = max(self.RB_CHUNK * 4, int(sample_rate * self.RB_SECONDS))
        with self._rb_lock:
            if self._rb is None or self._rb_cap != cap:
                self._rb = np.zeros((cap, 2), dtype=np.float32)
                self._rb_cap = cap
            self._rb_read = 0
            self._rb_written = 0
            self._rb_eof = False
            self._rb_ended = False
            self._rb_events = []

    def _rb_write(self, data: np.ndarray):
        """Copia frames estéreo al buffer. Llamar con _rb_lock tomado."""
        n = data.shape[0]
        cap = self._rb_cap
        w = self._rb_written % cap
        first = min(n, cap - w)
        self._rb[w:w + first] = data[:first]
        if n > first:
            self._rb[:n - first] = data[first:]
        self._rb_written += n

    def _rb_read_into(self, out: np.ndarray, n: int):
        """Copia n frames del buffer a out. Llamar con _rb_lock tomado."""
        cap = self._rb_cap
        r = self._rb_read % cap
        first = min(n, cap - r)
        out[:first] = self._rb[r:r + first]
        if n > first:
            out[first:n] = self._rb[:n - first]
        self._rb_read += n

    def _reader_step(self) -> str:
        """Lee un bloque del disco al buffer. Devuelve 'ok', 'full', 'eof' o 'idle'."""
        with self.state_lock:
            f = self.sf_file
            if f is None or self._rb is None:
                return "idle"
            with self._rb_lock:
                free = self._rb_cap - (self._rb_written - self._rb_read)
                ended = self._rb_ended
            if ended:
                return "idle"
            if free < self.RB_CHUNK * (3 if self.stretch_active else 1):
                return "full"

            want = self.RB_CHUNK
            reached_end = False
            if self._reader_seg_end is not None:
                rem = int(self._reader_seg_end * self.sample_rate) - f.tell()
                if rem <= 0:
                    want = 0
                    reached_end = True
                elif rem <= want:
                    want = rem
                    reached_end = True

            if want > 0:
                data = f.read(want, dtype="float32", always_2d=True)
                got = data.shape[0]
                if got < want:
                    reached_end = True
                if got > 0:
                    stereo = np.repeat(data, 2, axis=1) if data.shape[1] == 1 else data[:, :2]
                    st = self._stretcher if self.stretch_active else None
                    if st is not None:
                        st.process(stereo)
                        for blk in st.retrieve_all():
                            with self._rb_lock:
                                self._rb_write(blk)
                    else:
                        with self._rb_lock:
                            self._rb_write(stereo)
            if reached_end and self.stretch_active and self._stretcher is not None and not (self.next_sf_file is not None and self.next_track_queued is not None):
                self._stretcher.process(np.zeros((0, 2), dtype=np.float32), final=True)
                for blk in self._stretcher.retrieve_all():
                    with self._rb_lock:
                        self._rb_write(blk)
            if not reached_end:
                return "ok"

            # Fin del archivo/segmento: transición gapless si hay siguiente precargada.
            if self.next_sf_file is not None and self.next_track_queued is not None:
                info = (self.next_track_queued, self.next_seg_start, self.next_seg_end, self.next_readable_path)
                with self._rb_lock:
                    if self._rb_ended:
                        return "idle"
                    self._rb_events.append((self._rb_written, info))
                    self._rb_eof = False
                try:
                    f.close()
                except Exception:
                    pass
                self.sf_file = self.next_sf_file
                self.next_sf_file = None
                self.next_track_queued = None
                self._reader_seg_end = info[2]
                # El .wav de la pista que termina ya no se usa: borrarlo y heredar el de la siguiente.
                if self.temp_wav:
                    self._remove_temp(self.temp_wav)
                    self.temp_wav = None
                if self.next_temp_wav:
                    old_wav = self.cached_decoded_wav
                    self.cached_decoded_source = self.next_readable_source
                    self.cached_decoded_wav = self.next_temp_wav
                    if old_wav and old_wav != self.cached_decoded_wav:
                        self._remove_temp(old_wav)
                self.next_temp_wav = None
                self.next_readable_source = None
                return "ok"

            with self._rb_lock:
                self._rb_eof = True
            return "eof"

    def _reader_loop(self, stop_evt: threading.Event):
        while not stop_evt.is_set():
            try:
                st = self._reader_step()
            except Exception:
                with self._rb_lock:
                    self._rb_eof = True
                st = "eof"
            if st == "ok":
                continue
            stop_evt.wait(0.01 if st == "full" else 0.02)

    def _fire_track_end(self, generation: int):
        if generation == self.play_generation and self.on_track_end:
            self.on_track_end()

    def _start_reader(self):
        stop_evt = threading.Event()
        self._reader_stop = stop_evt
        self._reader_thread = threading.Thread(target=self._reader_loop, args=(stop_evt,), daemon=True)
        self._reader_thread.start()

    def _stop_reader(self):
        if self._reader_stop is not None:
            self._reader_stop.set()
        t = self._reader_thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=1.0)
        self._reader_thread = None
        self._reader_stop = None

    def _apply_gapless_event(self, info):
        """Cambio de pista al cruzar la frontera gapless. Llamar con _rb_lock tomado (solo asignaciones)."""
        advanced_track, seg_start, seg_end, _rpath = info
        self.segment_start_sec = seg_start
        self.segment_end_sec = seg_end
        self.current_track = advanced_track
        self.seek_offset_sec = 0.0
        self.gapless_generation = self.play_generation

    def _notify_gapless(self, info):
        advanced_track, seg_start, seg_end, rpath = info
        if rpath:
            threading.Thread(
                target=self._analyze_waveform_and_dr,
                args=(rpath, seg_start, seg_end, advanced_track["id"]),
                daemon=True
            ).start()
        if self.on_gapless_advance:
            threading.Thread(target=self.on_gapless_advance, args=(advanced_track,), daemon=True).start()

    def _remove_temp(self, path: Optional[str]):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

    def _discard_next_unlocked(self):
        """Cierra la precarga gapless y borra su .wav temporal (llamar con state_lock)."""
        if self.next_sf_file:
            try:
                self.next_sf_file.close()
            except Exception:
                pass
            self.next_sf_file = None
        self.next_track_queued = None
        self.next_readable_path = None
        if self.next_temp_wav and self.next_temp_wav != self.cached_decoded_wav:
            self._remove_temp(self.next_temp_wav)
        self.next_temp_wav = None
        self.next_readable_source = None

    def _cleanup_temp_files(self):
        for p in (self.cached_decoded_wav, self.next_temp_wav, self.temp_wav):
            self._remove_temp(p)

    def prepare_gapless_next(self, next_track: Optional[dict]):
        """Precarga silenciosamente el archivo de la siguiente pista para transición de 0 ms."""
        with self.state_lock:
            self._preload_token += 1
            token = self._preload_token
            self._discard_next_unlocked()
        if not next_track:
            return

        def worker():
            r_path = None
            created = False
            cand_sf = None
            try:
                fpath = next_track["file_path"]
                if "::" in fpath and fpath.split("::")[0].lower().endswith(".iso"):
                    return
                real_path = fpath.split("::")[0]
                if Path(real_path).suffix.lower() in DSD_EXTS:
                    return
                if not os.path.exists(real_path):
                    return

                seg_start = 0.0
                seg_end = None
                is_cue = "::cue::" in fpath
                if is_cue:
                    parts = fpath.split("::cue::")[1].split("::")
                    seg_start = float(parts[0])
                    seg_end = float(parts[1]) if parts[1] != "None" else None

                r_path, created = self._resolve_readable_only(fpath, is_cue)
                cand_sf = sf.SoundFile(r_path, mode="r")
                with self.state_lock:
                    if token == self._preload_token and cand_sf.samplerate == self.sample_rate:
                        cand_sf.seek(min(int(seg_start * cand_sf.samplerate), max(0, len(cand_sf) - 1)))
                        self.next_sf_file = cand_sf
                        self.next_track_queued = next_track
                        self.next_seg_start = seg_start
                        self.next_seg_end = seg_end
                        self.next_readable_path = r_path
                        self.next_readable_source = real_path
                        self.next_temp_wav = r_path if created else None
                        return
                cand_sf.close()
                if created:
                    self._remove_temp(r_path)
            except Exception:
                if cand_sf is not None:
                    try:
                        cand_sf.close()
                    except Exception:
                        pass
                if created:
                    self._remove_temp(r_path)

        threading.Thread(target=worker, daemon=True).start()

    def _resolve_readable_only(self, fpath: str, is_cue_segment: bool = False) -> tuple:
        """Devuelve (ruta_legible, creado_temporal). Si creado_temporal, quien llama debe borrarlo."""
        real_path = fpath.split("::cue::")[0] if "::cue::" in fpath else fpath
        ext = Path(real_path).suffix.lower()
        if ext in DIRECT_SF_EXTS and not is_cue_segment:
            return real_path, False
        if self.cached_decoded_source == real_path and self.cached_decoded_wav and os.path.exists(self.cached_decoded_wav):
            return self.cached_decoded_wav, False
        fd, tmp_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            if ext in {".m4a", ".alac", ".mp3", ".aac"}:
                subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI24", real_path, tmp_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
                subprocess.run([ffmpeg_bin, "-y", "-i", real_path, "-c:a", "pcm_s24le", tmp_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            self._remove_temp(tmp_path)
            raise
        return tmp_path, True

    def _analyze_waveform_and_dr(self, readable_path: str, seg_start: float, seg_end: Optional[float], track_id: int):
        try:
            with sf.SoundFile(readable_path, mode="r") as f:
                sr = f.samplerate
                start_f = int(seg_start * sr)
                end_f = int(seg_end * sr) if seg_end is not None else len(f)
                total_f = max(1, end_f - start_f)

                num_bins = 420  # el cálculo de DR usa 1 de cada 3 (como antes: 140); la onda dibujada usa las 420
                step = max(1, total_f // num_bins)
                peaks = []
                rms_list = []
                rms_all = []

                for b in range(num_bins):
                    pos = start_f + b * step
                    if pos >= end_f:
                        break
                    f.seek(pos)
                    read_len = min(step, 4096, end_f - pos)
                    if read_len <= 0:
                        break
                    chunk = f.read(read_len, dtype="float32", always_2d=True)
                    if chunk.size == 0:
                        break
                    pk = float(np.max(np.abs(chunk)))
                    rms = float(np.sqrt(np.mean(np.square(chunk))))
                    peaks.append(pk)
                    rms_all.append(rms)
                    if len(peaks) % 3 == 1 and rms > 1e-5:
                        rms_list.append(rms)

                if not peaks:
                    return

                # Onda dibujada: mezcla de pico y RMS (se parece más a la envolvente que se oye), normalizada por el percentil 97
                # y con una curva suave para que los pasajes flojos no queden planos y se vea el dibujo de la canción.
                mix = [0.45 * pk_ + 0.55 * min(1.0, rms_ * 1.7) for pk_, rms_ in zip(peaks, rms_all)]
                ref_v = sorted(mix)[int(0.97 * (len(mix) - 1))] or 1.0
                norm_peaks = [min(1.0, max(0.04, (m / ref_v) ** 0.85)) for m in mix]
                peaks = peaks[0::3]

                sorted_pks = sorted(peaks, reverse=True)
                ref_pk = sorted_pks[1] if len(sorted_pks) > 1 else sorted_pks[0]
                if rms_list:
                    sorted_rms = sorted(rms_list, reverse=True)
                    top_20 = sorted_rms[:max(1, len(sorted_rms) // 5)]
                    mean_rms = float(np.sqrt(np.mean(np.square(top_20))))
                    dr_val = int(round(20.0 * math.log10((ref_pk + 1e-6) / (mean_rms + 1e-6))))
                    dr_val = max(3, min(22, dr_val))
                    overall_rms = float(np.sqrt(np.mean(np.square(rms_list))))
                    lufs_approx = -0.691 + 20.0 * math.log10(overall_rms + 1e-6)
                    dr_str = f"DR{dr_val}"
                    lufs_str = f"{lufs_approx:.1f} LUFS"
                else:
                    dr_str = "—"
                    lufs_str = "—"

                if self.current_track and self.current_track.get("id") == track_id:
                    self.waveform_peaks = norm_peaks
                    self.dynamic_range_score = dr_str
                    self.integrated_lufs = lufs_str
                    if self.on_analysis_ready:
                        self.on_analysis_ready()
        except Exception:
            pass

    def play_dsd_native_pipe(self, track: dict, seek_seconds: float = 0.0):
        """Reproduce DSD (.dsf/.dff) directamente en memoria mediante tubería DXD 176.4 kHz Float32 sin archivos temporales."""
        with self.lock:
            self._stop_unlocked()
            fpath = track["file_path"]
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [ffmpeg_bin]
            if seek_seconds > 0.0:
                cmd.extend(["-ss", str(seek_seconds)])
            cmd.extend([
                "-i", fpath,
                "-f", "f32le",
                "-acodec", "pcm_f32le",
                "-ar", "176400",
                "-ac", "2",
                "pipe:1"
            ])
            self.ffmpeg_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=131072)
            self.sample_rate = 176400
            self.eq.set_sample_rate(176400)
            self.played_frames = 0
            self.seek_offset_sec = seek_seconds
            self.is_stream_mode = False
            self.is_native_dsd_pipe = True
            self.waveform_peaks = [0.35 + 0.25 * math.sin(i * 0.18) for i in range(140)]
            self.dynamic_range_score = "DSD-DIRECT"
            self.integrated_lufs = "1-BIT->DXD"
            with self._rb_lock:
                self.current_track = track
            self.is_playing = True
            self.is_paused = False
            self._ended_flag = False

            stream_kwargs = {
                "samplerate": 176400,
                "channels": 2,
                "dtype": "float32",
                "callback": self._dsd_pipe_callback,
                "blocksize": 4096
            }
            if self.output_device_index is not None:
                stream_kwargs["device"] = self.output_device_index

            self.stream = sd.OutputStream(**stream_kwargs)
            self.stream.start()

    @_safe_callback
    def _dsd_pipe_callback(self, outdata, frames, time_info, status):
        if self.is_paused or not self.is_playing or not self.ffmpeg_proc or not self.ffmpeg_proc.stdout:
            outdata.fill(0)
            self._decay_meters()
            return

        bytes_needed = frames * 2 * 4
        raw = self.ffmpeg_proc.stdout.read(bytes_needed)
        if not raw:
            outdata.fill(0)
            if not self._ended_flag:
                self._ended_flag = True
                self.is_playing = False
                if self.on_track_end:
                    threading.Thread(target=self._fire_track_end, args=(self.play_generation,), daemon=True).start()
            return

        valid_samples = len(raw) // 8
        stereo = np.frombuffer(raw[:valid_samples * 8], dtype=np.float32).reshape(-1, 2)
        stereo = self.eq.process(stereo)
        processed = stereo * self.volume
        outdata[:valid_samples] = processed
        if valid_samples < frames:
            outdata[valid_samples:] = 0
        self.played_frames += valid_samples
        self._compute_meters(processed)

    def play_stream_url(self, title: str, stream_url: str):
        with self.lock:
            self._stop_unlocked()
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_bin,
                "-reconnect", "1",
                "-reconnect_streamed", "1",
                "-reconnect_delay_max", "5",
                "-i", stream_url,
                "-f", "f32le",
                "-acodec", "pcm_f32le",
                "-ar", "44100",
                "-ac", "2",
                "pipe:1"
            ]
            self.ffmpeg_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=65536)
            self.sample_rate = 44100
            self.eq.set_sample_rate(44100)
            self.played_frames = 0
            self.seek_offset_sec = 0.0
            self.is_stream_mode = True
            self.is_native_dsd_pipe = False
            self.waveform_peaks = []
            self.dynamic_range_score = "LIVE"
            self.integrated_lufs = "STREAM"
            stream_track = {
                "id": -1,
                "album_id": "",
                "title": title,
                "artist": "Radio Hi-Fi Streaming",
                "codec": "STREAM",
                "bits_per_sample": 24,
                "duration": 0.0,
                "file_path": stream_url
            }
            with self._rb_lock:
                self.current_track = stream_track
            self.is_playing = True
            self.is_paused = False
            self._ended_flag = False

            stream_kwargs = {
                "samplerate": 44100,
                "channels": 2,
                "dtype": "float32",
                "callback": self._stream_audio_callback,
                "blocksize": 2048
            }
            if self.output_device_index is not None:
                stream_kwargs["device"] = self.output_device_index

            self.stream = sd.OutputStream(**stream_kwargs)
            self.stream.start()

    @_safe_callback
    def _stream_audio_callback(self, outdata, frames, time_info, status):
        if self.is_paused or not self.is_playing or not self.ffmpeg_proc or not self.ffmpeg_proc.stdout:
            outdata.fill(0)
            self._decay_meters()
            return

        bytes_needed = frames * 2 * 4
        raw = self.ffmpeg_proc.stdout.read(bytes_needed)
        if not raw or len(raw) < bytes_needed:
            outdata.fill(0)
            self._decay_meters()
            return

        stereo = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
        stereo = self.eq.process(stereo)
        processed = stereo * self.volume
        outdata[:] = processed
        self.played_frames += frames
        self._compute_meters(processed)

    def _conv_rebuild(self):
        """(Re)crea el convolvedor a la frecuencia actual a partir del archivo de respuesta cargado."""
        if not (self.conv_enabled and self.conv_path):
            self.conv = None
            return
        try:
            ir = PartitionedConvolver.load_ir(self.conv_path, self.sample_rate)
            self.conv = PartitionedConvolver(ir)
        except Exception as e:
            print(f"Convolución desactivada: {e}")
            self.conv = None
            self.conv_enabled = False

    def set_convolution(self, enabled: bool, path: Optional[str] = None):
        if path is not None:
            self.conv_path = path
            self._conv_ir_name = os.path.basename(path)
        self.conv_enabled = bool(enabled and self.conv_path)
        self._conv_rebuild()

    def apply_album_gain(self, track: Optional[dict]):
        """Modo álbum: misma ganancia para todo el disco (se conservan las diferencias de volumen entre pistas)."""
        aid = (track or {}).get("album_id")
        if not aid or self.replaygain_mode != "álbum":
            return
        if aid in self._album_rg_cache:
            self.replaygain_gain = self._album_rg_cache[aid]
            return

        def work():
            g = self._compute_album_gain(aid)
            self._album_rg_cache[aid] = g
            cur = self.current_track
            if self.replaygain_mode == "álbum" and cur and cur.get("album_id") == aid:
                self.replaygain_gain = g
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _compute_album_gain(album_id: str) -> float:
        """Con caché en analysis_cache; se invalida si cambia el nº de pistas o alguna fecha de modificación."""
        try:
            conn = get_db()
            r = conn.execute("SELECT COUNT(*) n, COALESCE(SUM(file_mtime), 0) m FROM tracks WHERE album_id=?", (album_id,)).fetchone()
            conn.close()
            sig, key = f"{r['n']}:{int(r['m'])}", f"rgalbum:{album_id}"
            hit = cache_lookup(key, sig)
            if hit is not None:
                return float(hit)
            g = ProAudioEngine._compute_album_gain_uncached(album_id)
            cache_store(key, sig, repr(g))
            return g
        except Exception:
            return ProAudioEngine._compute_album_gain_uncached(album_id)

    @staticmethod
    def _compute_album_gain_uncached(album_id: str) -> float:
        """RMS conjunto de 8 s centrales de cada pista del álbum (solo archivos directos)."""
        try:
            conn = get_db()
            paths = [r["file_path"] for r in conn.execute("SELECT file_path FROM tracks WHERE album_id=?", (album_id,)).fetchall()]
            conn.close()
            tot, cnt = 0.0, 0
            for fp in paths:
                if "::" in fp or Path(fp).suffix.lower() not in DIRECT_SF_EXTS or not os.path.exists(fp):
                    continue
                with sf.SoundFile(fp) as f:
                    n = min(len(f), f.samplerate * 8)
                    f.seek(max(0, (len(f) - n) // 2))
                    d = f.read(n, dtype="float32", always_2d=True)
                if d.size:
                    tot += float(np.sum(np.square(d, dtype=np.float64)))
                    cnt += d.size
                time.sleep(0.01)
            rms = (tot / cnt) ** 0.5 if cnt else 0.0
            return float(np.clip(0.14 / rms, 0.35, 1.85)) if rms > 1e-5 else 1.0
        except Exception:
            return 1.0

    def _compute_replaygain_for_file(self, readable_path: str, seg_start: float):
        try:
            with sf.SoundFile(readable_path, mode="r") as f:
                sr = f.samplerate
                start_f = int(seg_start * sr)
                f.seek(min(start_f, max(0, len(f) - 1)))
                sample_frames = min(len(f) - f.tell(), sr * 12)
                if sample_frames <= 0:
                    self.replaygain_gain = 1.0
                    return
                data = f.read(sample_frames, dtype="float32", always_2d=True)
                rms = float(np.sqrt(np.mean(np.square(data))))
                if rms > 1e-5:
                    target_rms = 0.14
                    self.replaygain_gain = float(np.clip(target_rms / rms, 0.35, 1.85))
                else:
                    self.replaygain_gain = 1.0
        except Exception:
            self.replaygain_gain = 1.0

    def _prepare_readable_path(self, fpath: str, is_cue_segment: bool = False) -> str:
        if "::" in fpath and fpath.split("::")[0].lower().endswith(".iso"):
            iso_file, track_num_str = fpath.split("::", 1)
            tmp_dir = tempfile.mkdtemp()
            subprocess.run(
                ["sacd_extract", "-2", "-s", "-t", track_num_str, "-i", iso_file, "-o", tmp_dir],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            dsf_files = list(Path(tmp_dir).rglob("*.dsf"))
            if not dsf_files:
                raise RuntimeError("No se pudo extraer la pista DSD del archivo ISO.")
            fd, tmp_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            self.temp_wav = tmp_path
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(dsf_files[0]), "-ar", "88200", "-c:a", "pcm_s24le", tmp_path],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return tmp_path

        real_path = fpath.split("::cue::")[0] if "::cue::" in fpath else fpath
        ext = Path(real_path).suffix.lower()

        if ext in DIRECT_SF_EXTS and not is_cue_segment:
            return real_path

        if self.cached_decoded_source == real_path and self.cached_decoded_wav and os.path.exists(self.cached_decoded_wav):
            return self.cached_decoded_wav

        if self.cached_decoded_wav and os.path.exists(self.cached_decoded_wav):
            try:
                os.remove(self.cached_decoded_wav)
            except Exception:
                pass

        fd, tmp_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        if ext in {".m4a", ".alac", ".mp3", ".aac"}:
            subprocess.run(
                ["afconvert", "-f", "WAVE", "-d", "LEI24", real_path, tmp_path],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        else:
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", real_path, "-c:a", "pcm_s24le", tmp_path],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        self.cached_decoded_source = real_path
        self.cached_decoded_wav = tmp_path
        return tmp_path

    def play(self, track: dict, seek_seconds: float = 0.0):
        fpath = track["file_path"]
        real_path = fpath.split("::")[0]
        if not os.path.exists(real_path):
            raise FileNotFoundError(f"No se encuentra el archivo: {real_path}")

        if Path(real_path).suffix.lower() in DSD_EXTS:
            self.play_dsd_native_pipe(track, seek_seconds)
            return

        with self.lock:
            with self.state_lock:
                nq = self.next_track_queued
                if nq is not None and nq.get("id") == track.get("id") and self.next_temp_wav:
                    old_wav = self.cached_decoded_wav
                    self.cached_decoded_source = self.next_readable_source
                    self.cached_decoded_wav = self.next_temp_wav
                    self.next_temp_wav = None
                    if old_wav and old_wav != self.cached_decoded_wav:
                        self._remove_temp(old_wav)
            self._stop_unlocked()
            self.is_stream_mode = False
            self.is_native_dsd_pipe = False

            seg_start = 0.0
            seg_end = None
            is_cue = "::cue::" in fpath
            if is_cue:
                parts = fpath.split("::cue::")[1].split("::")
                seg_start = float(parts[0])
                seg_end = float(parts[1]) if parts[1] != "None" else None

            readable_path = self._prepare_readable_path(fpath, is_cue_segment=is_cue)
            self._compute_replaygain_for_file(readable_path, seg_start)
            self.apply_album_gain(track)

            new_sf = sf.SoundFile(readable_path, mode="r")
            with self.state_lock:
                self.sf_file = new_sf
            self.sample_rate = new_sf.samplerate
            self.eq.set_sample_rate(self.sample_rate)
            self._conv_rebuild()

            self.segment_start_sec = seg_start
            self.segment_end_sec = seg_end

            abs_start = seg_start + seek_seconds
            start_frame = int(abs_start * self.sample_rate)
            start_frame = min(start_frame, max(0, len(new_sf) - 1))
            new_sf.seek(start_frame)

            with self._rb_lock:
                self.played_frames = 0
                self.seek_offset_sec = seek_seconds
                self.current_track = track
            self.is_playing = True
            self.is_paused = False
            self._ended_flag = False

            # Prellenado corto del buffer (~0,4 s) antes de abrir el stream.
            self._reader_seg_end = seg_end
            self._rb_reset(self.sample_rate)
            for _ in range(4):
                if self._reader_step() != "ok":
                    break

            if seek_seconds == 0.0:
                self.waveform_peaks = []
                self.dynamic_range_score = "..."
                self.integrated_lufs = "..."
                threading.Thread(
                    target=self._analyze_waveform_and_dr,
                    args=(readable_path, seg_start, seg_end, track["id"]),
                    daemon=True
                ).start()

            stream_kwargs = {
                "samplerate": self.sample_rate,
                "channels": 2,
                "dtype": "float32",
                "callback": self._audio_callback,
                "blocksize": 2048
            }
            if self.output_device_index is not None:
                stream_kwargs["device"] = self.output_device_index
            # CoreAudio: ajustar la frecuencia del DAC a la del archivo (evita que macOS remuestree).
            try:
                stream_kwargs["extra_settings"] = sd.CoreAudioSettings(change_device_parameters=True)
            except Exception as _e:
                print(f"[Rockola] No se pudo configurar CoreAudio (frecuencia del DAC): {_e!r}", file=sys.stderr)

            try:
                self.stream = sd.OutputStream(**stream_kwargs)
            except Exception as _e:
                print(f"[Rockola] Abrir el stream con ajuste de frecuencia del DAC falló; se abre sin él: {_e!r}", file=sys.stderr)
                stream_kwargs.pop("extra_settings", None)
                self.stream = sd.OutputStream(**stream_kwargs)
            self.stream.start()
            self._start_reader()

    def _decay_meters(self):
        self.spectrum_bars *= 0.85
        self.vu_levels[0] *= 0.82
        self.vu_levels[1] *= 0.82
        self.vu_peaks[0] = max(0.0, self.vu_peaks[0] - 0.015)
        self.vu_peaks[1] = max(0.0, self.vu_peaks[1] - 0.015)

    def _spectrum_plan(self, n: int):
        """Ventana y límites de banda precalculados (antes se recalculaban en cada bloque de audio)."""
        key = (n, self.sample_rate)
        if getattr(self, "_spec_key", None) != key:
            freqs = np.fft.rfftfreq(n, d=1.0 / self.sample_rate)
            edges = np.geomspace(32.0, min(16000.0, self.sample_rate * 0.48), 33)
            lo = np.searchsorted(freqs, edges[:-1], side="left")
            hi = np.searchsorted(freqs, edges[1:], side="left")
            valid = hi > lo
            self._spec_win = np.hanning(n).astype(np.float32)
            self._spec_valid = valid
            self._spec_lo = lo[valid]
            self._spec_end = int(hi[valid][-1]) if valid.any() else 0
            self._spec_key = key
        return self._spec_win, self._spec_valid, self._spec_lo, self._spec_end

    def _compute_meters(self, stereo_block: np.ndarray):
        rms_ch = np.sqrt(np.mean(np.square(stereo_block), axis=0))
        for ch in range(2):
            rms = float(rms_ch[ch])
            db = 20.0 * math.log10(rms + 1e-6)
            target = min(1.05, max(0.0, (db + 42.0) / 42.0))
            cur = self.vu_levels[ch]
            if target > cur:
                self.vu_levels[ch] = cur + (target - cur) * 0.58
            else:
                self.vu_levels[ch] = cur * 0.84 + target * 0.16

            if target >= self.vu_peaks[ch]:
                self.vu_peaks[ch] = target
            else:
                self.vu_peaks[ch] = max(0.0, self.vu_peaks[ch] - 0.012)

        n = stereo_block.shape[0]
        if n < 256:
            return
        win, valid, lo, end = self._spectrum_plan(n)
        if end <= 0:
            return
        mono = (stereo_block[:, 0] + stereo_block[:, 1]) * 0.5
        fft_mag = np.abs(np.fft.rfft(mono * win)) / n
        band_max = np.maximum.reduceat(fft_mag[:end], lo)
        norm = np.clip((20.0 * np.log10(band_max + 1e-6) + 68.0) / 56.0, 0.0, 1.0)
        new_bars = np.zeros(32, dtype=np.float32)
        new_bars[valid] = norm
        self.spectrum_bars = np.maximum(new_bars, self.spectrum_bars * 0.72)

    @_safe_callback
    def _audio_callback(self, outdata, frames, time_info, status):
        # Hilo de audio: solo copia del buffer circular + DSP en memoria. Sin E/S de disco.
        if self.is_paused or not self.is_playing or self._rb is None:
            outdata.fill(0)
            self._decay_meters()
            return

        events = None
        finished = False
        data = None
        with self._rb_lock:
            r0 = self._rb_read
            avail = self._rb_written - r0
            n = frames if avail >= frames else avail
            if n > 0:
                data = np.empty((n, 2), dtype=np.float32)
                self._rb_read_into(data, n)
            if self._rb_events and self._rb_events[0][0] <= r0 + n:
                events = []
                while self._rb_events and self._rb_events[0][0] <= r0 + n:
                    events.append(self._rb_events.pop(0))
                for _pos, info in events:
                    self._apply_gapless_event(info)
                self.played_frames = (r0 + n) - events[-1][0]
            else:
                self.played_frames += n
            if n < frames and self._rb_eof and self._rb_written == self._rb_read:
                self._rb_ended = True
                finished = True

        if events:
            for _pos, info in events:
                self._notify_gapless(info)

        if n > 0:
            stereo = self.eq.process(data)
            cv = self.conv
            if cv is not None:
                try:
                    stereo = cv.process(stereo)
                except Exception:
                    self.conv = None
            gain = self.volume * (self.replaygain_gain if self.replaygain_enabled else 1.0)
            processed = stereo * gain
            if self.dither_enabled and (abs(gain - 1.0) > 1e-6 or self.eq.enabled or self.eq.crossfeed_enabled or abs(self.eq.balance_lr) >= 0.01 or self.stretch_active or self.conv is not None):
                tr = self.current_track
                try:
                    bits = int((tr or {}).get("bits_per_sample") or 16)
                except Exception:
                    bits = 16
                lsb = 2.0 ** -(min(24, max(16, bits)) - 1)
                rng = self._dither_rng
                noise = (rng.random(processed.shape, dtype=np.float32) - rng.random(processed.shape, dtype=np.float32)) * lsb
                processed = processed + noise
            # Limitador suave solo si la señal fue modificada (ganancia/DSP); en ruta pura no se toca ni una muestra.
            _modified = (abs(gain - 1.0) > 1e-6 or self.eq.enabled or self.eq.crossfeed_enabled or abs(self.eq.balance_lr) >= 0.01 or self.stretch_active or self.conv is not None)
            if _modified and np.max(np.abs(processed)) > 0.99:
                processed = np.tanh(processed)
            fi = getattr(self, "_fade_in", 0)
            if fi > 0:  # fundido corto tras un salto A-B / cambio de tempo: sin chasquido
                total = getattr(self, "_fade_total", 1) or 1
                k = min(n, fi)
                ramp = (1.0 - (fi - np.arange(k, dtype=np.float32)) / total).clip(0.0, 1.0)
                processed = np.array(processed, dtype=np.float32)
                processed[:k] *= ramp[:, None]
                self._fade_in = fi - k
            outdata[:n] = processed
            self._compute_meters(processed)

        if n < frames:
            outdata[n:] = 0
            if finished and not self._ended_flag:
                self._ended_flag = True
                self.is_playing = False
                if self.on_track_end:
                    threading.Thread(target=self._fire_track_end, args=(self.play_generation,), daemon=True).start()

    def pause_resume(self):
        if not self.current_track:
            return
        self.is_paused = not self.is_paused

    def seek(self, seconds: float, smooth: bool = False):
        """Mueve el puntero del archivo en el mismo stream (sin reabrir ni recalcular ReplayGain)."""
        if not self.current_track or self.is_stream_mode:
            return
        seconds = max(0.0, seconds)
        if smooth:
            self._fade_total = self._fade_in = max(64, int(self.sample_rate * 0.008))
        if self.is_native_dsd_pipe or self.stream is None or self._rb is None:
            self.play(self.current_track, seconds)
            return
        fallback_next = None
        with self.lock:
            with self.state_lock:
                with self._rb_lock:
                    pending = bool(self._rb_events)
                    if pending:
                        # El lector ya pasó a la pista siguiente: hay que reabrir la actual.
                        fallback_next = self._rb_events[0][1][0]
                f = self.sf_file
                if not pending and f is not None:
                    target = int((self.segment_start_sec + seconds) * self.sample_rate)
                    if self.segment_end_sec is not None:
                        target = min(target, int(self.segment_end_sec * self.sample_rate))
                    target = min(target, max(0, len(f) - 1))
                    f.seek(target)
                    self._stretch_reset()
                    if self.conv is not None:
                        self._conv_rebuild()
                    self._reader_seg_end = self.segment_end_sec
                    with self._rb_lock:
                        self._rb_read = self._rb_written
                        self._rb_events = []
                        self._rb_eof = False
                        self._rb_ended = False
                        self.played_frames = 0
                        self.seek_offset_sec = seconds
                        self._ended_flag = False
                        self.is_playing = True
                    return
        self.play(self.current_track, seconds)
        if fallback_next is not None:
            self.prepare_gapless_next(fallback_next)

    def set_volume(self, vol: float):
        self.volume = max(0.0, min(1.0, vol))

    def stream_died(self) -> bool:
        """True si debería estar sonando pero el stream se paró (cambio de dispositivo/Continuity/iPhone) o el callback falla en bucle."""
        try:
            if not (self.is_playing and not self.is_paused and self.current_track) or self.is_stream_mode:
                self._dead_ticks = 0
                return False
            st = self.stream
            dead = (st is not None and not st.active) or getattr(self, "_cb_errors", 0) >= 20  # stream None = play() en curso
            self._dead_ticks = (getattr(self, "_dead_ticks", 0) + 1) if dead else 0
            return self._dead_ticks >= 2  # dos comprobaciones seguidas (≈0,4 s) para no confundir con el final de pista
        except Exception:
            return False

    def _recover_audio_stream(self):
        """Cierra el stream anterior y lo reabre en la posición actual (misma frecuencia de la pista). Hilo aparte; máx. 4 intentos por minuto."""
        now = time.time()
        if getattr(self, "_recovering", False):
            return False
        hist = [t for t in getattr(self, "_recover_hist", []) if now - t < 60]
        if len(hist) >= 4:
            return False
        self._recover_hist = hist + [now]
        track, pos, gen = self.current_track, self.get_position(), self.play_generation
        self._recovering = True
        self._dead_ticks = 0
        self._cb_errors = 0

        def work():
            try:
                if self.play_generation == gen and self.is_playing and track is not None:
                    self.play(track, pos)
            except Exception as e:
                print("recuperación de audio falló:", e)
            finally:
                self._recovering = False
        threading.Thread(target=work, daemon=True).start()
        return True

    def get_position(self) -> float:
        if not self.current_track:
            return 0.0
        eff = self.tempo if self.stretch_active else 1.0
        return self.seek_offset_sec + (self.played_frames / max(1, self.sample_rate)) * eff

    def _stop_unlocked(self):
        self.is_playing = False
        self.play_generation += 1
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None
        self._stop_reader()
        if self.ffmpeg_proc:
            try:
                self.ffmpeg_proc.kill()
            except Exception:
                pass
            self.ffmpeg_proc = None
        with self.state_lock:
            if self.sf_file:
                try:
                    self.sf_file.close()
                except Exception:
                    pass
                self.sf_file = None
            self._discard_next_unlocked()
        with self._rb_lock:
            self._rb_events = []
            self._rb_eof = False
        if self.temp_wav and os.path.exists(self.temp_wav):
            try:
                os.remove(self.temp_wav)
            except Exception:
                pass
            self.temp_wav = None


def analyze_bpm_key(path: str, seg_start: float = 0.0, seg_end: Optional[float] = None) -> dict:
    """Estima BPM (autocorrelación del flujo espectral) y tonalidad (cromagrama + perfiles Krumhansl). Solo lectura."""
    from scipy.signal import stft, resample_poly
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        a = int(seg_start * sr)
        b = min(len(f), int(seg_end * sr)) if seg_end else len(f)
        n = min(b - a, int(75 * sr))
        f.seek(a + max(0, (b - a - n) // 2))
        x = f.read(n, dtype="float32", always_2d=True).mean(axis=1)
    if len(x) < sr * 8:
        raise ValueError("Pista demasiado corta")
    q = max(1, int(round(sr / 22050)))
    x = resample_poly(x, 1, q).astype(np.float32) if q > 1 else x
    fs = sr / q
    # --- tempo ---
    hop = 512
    _, _, Z = stft(x, fs=fs, nperseg=1024, noverlap=1024 - hop, boundary=None)
    mag = np.log1p(10 * np.abs(Z))
    flux = np.maximum(0, np.diff(mag, axis=1)).sum(axis=0)
    flux = flux - np.convolve(flux, np.ones(43) / 43, mode="same")
    flux = np.maximum(flux, 0)
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    fps = fs / hop
    lags = np.arange(len(ac))
    bpm_axis = 60.0 * fps / np.maximum(lags, 1)
    ok = (bpm_axis >= 60) & (bpm_axis <= 200)
    w = np.exp(-0.5 * (np.log2(bpm_axis / 120.0) / 0.9) ** 2)  # sesgo hacia 120 BPM (evita octavas)
    score = np.where(ok, ac * w, 0)
    bpm = float(bpm_axis[int(np.argmax(score))])
    # --- tonalidad ---
    Zk, = (np.abs(stft(x, fs=fs, nperseg=8192, noverlap=4096, boundary=None)[2]),)
    freqs = np.fft.rfftfreq(8192, 1 / fs)
    sel = (freqs >= 65) & (freqs <= 2000)
    pc = (np.round(12 * np.log2(freqs[sel] / 440.0)).astype(int) + 9) % 12  # 0 = Do
    chroma = np.zeros(12)
    for k in range(12):
        chroma[k] = (Zk[sel][pc == k] ** 2).sum()
    chroma = np.sqrt(chroma / (chroma.sum() + 1e-12))
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best, best_c, scores = None, -2, []
    names = ["Do", "Do♯", "Re", "Re♯", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "La♯", "Si"]
    for tonic in range(12):
        for prof, mode in ((maj, "mayor"), (mnr, "menor")):
            c = float(np.corrcoef(chroma, np.roll(prof, tonic))[0, 1])
            scores.append(c)
            if c > best_c:
                best_c, best = c, f"{names[tonic]} {mode}"
    return {"bpm": bpm, "key": best, "confidence": max(0.0, min(1.0, best_c))}


def analyze_fake_hires(path: str, seg_start: float = 0.0, seg_end: Optional[float] = None) -> dict:
    """Detecta falso hi-res: frecuencia de corte del espectro y bits efectivos. Solo lectura."""
    from scipy.signal import welch
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        total = len(f)
        a = int(seg_start * sr)
        b = min(total, int(seg_end * sr)) if seg_end else total
        span = max(1, b - a)
        seg = min(span, int(6 * sr))
        starts = [a + int(span * r) - seg // 2 for r in (0.25, 0.5, 0.75)] if span > 3 * seg else [a]
        psds, eff16 = [], True
        for st in starts:
            f.seek(max(a, min(st, b - seg)))
            x = f.read(seg, dtype="int32", always_2d=True)
            if x.size == 0:
                continue
            if np.any((x & 0xFFFF) != 0):
                eff16 = False
            mono = x.astype(np.float64).mean(axis=1) / 2147483648.0
            freqs, pxx = welch(mono, fs=sr, nperseg=8192)
            psds.append(pxx)
    if not psds:
        raise ValueError("Sin datos de audio")
    db = 10 * np.log10(np.mean(psds, axis=0) + 1e-20)
    k = 9
    db = np.convolve(db, np.ones(k) / k, mode="same")
    nyq = sr / 2
    floor = float(np.median(db[freqs > nyq * 0.95]))
    above = np.where(db > floor + 10)[0]
    cutoff = float(freqs[above[-1]]) if len(above) else 0.0
    bits = 24
    try:
        bits = {"PCM_16": 16, "PCM_24": 24, "PCM_32": 32, "FLOAT": 32}.get(sf.info(path).subtype, 24)
    except Exception:
        pass
    notes = []
    verdict = "Parece genuino"
    if eff16 and bits > 16:
        notes.append(f"Contenido de solo 16 bits efectivos dentro de un contenedor de {bits} bits.")
        verdict = "Posible falso hi-res (profundidad)"
    if sr > 48000 and cutoff < 23000:
        notes.append(f"El espectro se corta en ≈{cutoff / 1000:.1f} kHz con muestreo de {sr / 1000:.1f} kHz (típico de un CD reescalado).")
        verdict = "Probable falso hi-res (frecuencia)"
    elif cutoff and cutoff < 20500 and sr >= 44100:
        notes.append(f"Corte en ≈{cutoff / 1000:.1f} kHz: puede indicar origen con pérdida (MP3/AAC) o un filtro del master.")
        if verdict == "Parece genuino":
            verdict = "Sospechoso (origen con pérdida)"
    if not notes:
        notes.append(f"Contenido hasta ≈{cutoff / 1000:.1f} kHz de {nyq / 1000:.1f} kHz posibles.")
    return {"verdict": verdict, "cutoff": cutoff, "sr": sr, "bits": bits, "eff16": eff16, "notes": notes}


class SignalPathDialog(ctk.CTkToplevel):
    def __init__(self, master, engine: ProAudioEngine, output_device_name: str):
        super().__init__(master)
        self.title("Signal Path Inspector — Telemetría Bit-Perfect")
        self.geometry("460x480")
        self.resizable(False, False)

        tr = engine.current_track
        is_pure = (not engine.stretch_active and engine.conv is None and not engine.eq.enabled and not engine.replaygain_enabled and not engine.eq.crossfeed_enabled and abs(engine.eq.balance_lr) < 0.01)
        # Solo es bit-perfect si el archivo se lee directo (sin ffmpeg/DSD/ISO/CUE convertido ni streaming) y no hay dither.
        _fp = str((tr or {}).get("file_path") or "")
        _direct = bool(tr) and "::" not in _fp and Path(_fp).suffix.lower() in DIRECT_SF_EXTS and Path(_fp).suffix.lower() != ".ogg" and not engine.is_native_dsd_pipe and not getattr(engine, "is_stream_mode", False)
        is_pure = is_pure and _direct and not engine.dither_enabled
        status_color = "#8b5cf6" if is_pure else "#10b981"
        if is_pure and abs(engine.volume - 1.0) < 1e-6:
            status_title = "★ RUTA LOSSLESS BIT-PERFECT"
        elif is_pure:
            status_title = "● RUTA SIN DSP (VOLUMEN DIGITAL ACTIVO)"
        elif not _direct and not engine.stretch_active and engine.conv is None and not engine.eq.enabled and not engine.eq.crossfeed_enabled:
            status_title = "● SIN DSP, PERO NO BIT-PERFECT (FORMATO CONVERTIDO/COMPRIMIDO)"
        else:
            status_title = "✦ RUTA DSP DE ALTA PRECISIÓN (FLOAT 32-BIT; EQ EN 64-BIT)"

        hdr = ctk.CTkFrame(self, fg_color="#12151b", corner_radius=0)
        hdr.pack(fill="x")
        ctk.CTkLabel(hdr, text=status_title, font=ctk.CTkFont(size=13, weight="bold"), text_color=status_color).pack(pady=12)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=18, pady=10)

        if not tr:
            ctk.CTkLabel(body, text="No hay ninguna pista reproduciéndose actualmente.", text_color=PAL["sub"]).pack(pady=40)
            return

        src_desc = f"{tr['codec']}  •  {engine.sample_rate / 1000:.1f} kHz  •  {tr['bits_per_sample']}-bit"
        if engine.is_native_dsd_pipe:
            src_desc += " (Tubería Directa DXD en Memoria)"

        steps = [
            ("1. Fuente Original", src_desc),
            ("2. Análisis Dinámico & Gapless", f"Dinámica: {engine.dynamic_range_score}  |  Buffer Gapless: {'Precargado (0ms)' if engine.next_track_queued else 'Estándar'}"),
            ("3. Normalización ReplayGain", f"Activo ({engine.replaygain_gain:.2f}x)" if engine.replaygain_enabled else "Bypass (Sin alteración)"),
            ("4. Ecualizador Paramétrico DSP", "Activo (10 Bandas IIR Biquad Float32)" if engine.eq.enabled else "Bypass (Respuesta plana)"),
            ("5. Crossfeed Binaural & Balance", f"Crossfeed: {'ON (' + str(int(engine.eq.crossfeed_level * 100)) + '%)' if engine.eq.crossfeed_enabled else 'OFF'}  |  Balance: {engine.eq.balance_lr:+.2f}"),
            ("6. Interfaz de Salida / DAC", f"{output_device_name}  ({engine.sample_rate / 1000:.1f} kHz)")
        ]

        for title_s, desc_s in steps:
            card = ctk.CTkFrame(body, fg_color=PAL["row"], corner_radius=6)
            card.pack(fill="x", pady=3)
            ctk.CTkLabel(card, text=title_s, font=ctk.CTkFont(size=11, weight="bold"), text_color=PAL["head"], anchor="w").pack(fill="x", padx=12, pady=(5, 0))
            ctk.CTkLabel(card, text=desc_s, font=ctk.CTkFont(family="Menlo", size=11), text_color=PAL["hi"], anchor="w").pack(fill="x", padx=12, pady=(0, 5))


REF_CX = MiniArt.REF_W / 2      # eje de la tarjeta del mini


class MiniPlayerWindow(tk.Toplevel):
    """Mini reproductor: tarjeta redondeada con vinilo y brazo, título, artista y barra de controles.
    Todo va en un canvas; el arte está en rockola_mini_art (coordenadas de la referencia)."""

    def __init__(self, master, app_ref):
        super().__init__(master)
        self.app = app_ref
        self.title("Rockola Mini")
        self.art = MiniArt.Art(self)
        W, H = self.art.width, self.art.height
        self.geometry(f"{W}x{H}")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._expand_back)
        self.cv = tk.Canvas(self, width=W, height=H, highlightthickness=0, borderwidth=0, bg=app_ref.skin["col2_bg"])
        self.cv.pack()
        self.cv.bind("<Expose>", lambda _e: self.cv.move(self._damage, 0, 0))
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<B1-Motion>", self._drag_move)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.cv.bind("<Motion>", lambda e: self.cv.configure(cursor="hand2" if self._hit(e.x, e.y) else ""))
        for seq in ("<Escape>", "<Command-w>"):
            self.bind(seq, lambda _e: self._expand_back())
        self.bind("<space>", lambda e: None if isinstance(e.widget, tk.Entry) else self.app.toggle_pause())
        self.bind("<Destroy>", lambda e: self.art.close() if e.widget is self else None)
        self._angle = 0.0
        self._panels: dict = {}
        self._items: dict = {}
        self._shown: dict = {}
        self._drag = None
        self._dragged = False
        self._build()
        self.after(60, self._hide_titlebar)
        self.after(16, self._sync_loop)

    def _build(self):
        """Crea los elementos del canvas (se rehace si cambia la skin)."""
        a, s = self.art, self.app.skin
        k = a.k
        light = bool(s.get("light"))
        self._skin_key = (s["col2_bg"], s["accent"], light)
        c = self.cv
        c.delete("all")
        self._shown.clear()
        flat = bool(self._panels)  # con columnas, la tarjeta no lleva esquinas propias (las recorta la ventana)
        c.create_image(0, 0, anchor="nw", image=a.card(s["col2_bg"], s["accent"], light, flat))
        cx, cy = MiniArt.DISC[0] * k, MiniArt.DISC[1] * k
        px0, py0, px1, py1 = MiniArt.PLAY
        # Rectángulo invisible del tamaño de la tarjeta: «moverlo» obliga a repintar todo el canvas. Tk 9 dibuja mal
        # las nsimage cuando solo repinta un trozo (la tarjeta salía desplazada).
        self._damage = c.create_rectangle(0, 0, a.width, a.height, outline="", fill="")
        self._items = {
            "label": c.create_image(cx, cy),
            "spindle": c.create_image(cx, cy, image=a.spindle()),
            "arm": c.create_image(*a.arm_origin(), anchor="nw"),
            "title": c.create_text(REF_CX * k, MiniArt.TITLE_Y * k, fill=s["text_main"], font=(FONT_SANS, -round(52 * k), "bold")),
            "artist": c.create_text(REF_CX * k, MiniArt.ARTIST_Y * k, fill=s["text_sub"], font=(FONT_SANS, -round(39 * k))),
            "play": c.create_image((px0 + px1) / 2 * k, (py0 + py1) / 2 * k),
        }
        # botones sutiles de las columnas (arriba a cada lado)
        for name, (bx, by) in (("lib", MiniArt.LIB_BTN), ("queue", MiniArt.QUEUE_BTN)):
            on = bool(self._panels.get(name))
            x, y, r = bx * k, by * k, 36 * k
            c.create_oval(x - r, y - r, x + r, y + r, fill=s["accent"] if on else s["card_bg"], outline=s["accent"] if on else s["sash_bg"])
            Panels.icon(c, name, x, y, "#ffffff" if on else s["text_sub"], 0.95)
        ex, ey = MiniArt.EXPAND[0] * k, MiniArt.EXPAND[1] * k
        d = 16 * k
        for pts in ((ex - d, ey + d, ex + d, ey - d), (ex - d * 0.5, ey - d, ex + d, ey - d, ex + d, ey + d * 0.5)):
            c.create_line(*pts, fill=s["text_sub"], width=2, capstyle="round", joinstyle="round")

    def _hit(self, x, y):
        """Nombre del control bajo el punto (coordenadas del canvas), o None."""
        k = self.art.k
        x, y = x / k, y / k
        x0, y0, x1, y1 = MiniArt.PLAY
        if x0 <= x <= x1 and y0 <= y <= y1:
            return "play"
        for name, (bx, by), r in (("prev", MiniArt.PREV, MiniArt.BTN_R), ("next", MiniArt.NEXT, MiniArt.BTN_R),
                                  ("expand", MiniArt.EXPAND, 50), ("lib", MiniArt.LIB_BTN, 46), ("queue", MiniArt.QUEUE_BTN, 46),
                                  ("disc", MiniArt.DISC, MiniArt.DISC_R)):
            if (x - bx) ** 2 + (y - by) ** 2 <= r * r:
                return name
        return None

    def _hide_titlebar(self):
        """Ventana sin barra de título ni botones del sistema, con esquinas transparentes. Se hace con Tk 9
        (no con AppKit desde un callback, que puede cerrar la app: ver CLAUDE §32)."""
        try:
            self.attributes("-stylemask", ())
            self.lift()
            self.focus_force()
        except Exception as e:  # Tk anterior: queda la ventana normal
            print("mini sin barra:", e)
        try:
            self.attributes("-transparent", True)
            self.configure(bg="systemTransparent")
            self.cv.configure(bg="systemTransparent")
        except Exception as e:  # sin transparencia: esquinas del color del panel
            print("mini sin transparencia:", e)
        self._round_corners()

    def _round_corners(self):
        """Recorta la ventana a la tarjeta: -transparent de Tk deja negras las esquinas de un canvas. Aquí solo se
        cambia opacidad, fondo y capa (no el estilo de la ventana, que es lo que cerraba la app: CLAUDE §32)."""
        try:
            from AppKit import NSApp, NSColor
            self.update_idletasks()
            for win in NSApp.windows():
                if win.title() == self.title():
                    win.setOpaque_(False)
                    win.setBackgroundColor_(NSColor.clearColor())
                    view = win.contentView()
                    view.setWantsLayer_(True)
                    view.layer().setCornerRadius_(92 * self.art.k)   # radio de la tarjeta en la referencia
                    view.layer().setMasksToBounds_(True)
                    win.invalidateShadow()
        except Exception as e:
            print("mini sin esquinas redondas:", e)

    def _press(self, e):
        self._down = self._hit(e.x, e.y)
        self._drag = (e.x_root, e.y_root, self.winfo_x(), self.winfo_y())
        self._dragged = False

    def _drag_move(self, e):
        if not self._drag or self._down in ("play", "prev", "next", "expand", "lib", "queue"):
            return
        x0, y0, wx, wy = self._drag
        dx, dy = e.x_root - x0, e.y_root - y0
        if self._dragged or abs(dx) + abs(dy) > 4:
            self._dragged = True
            self.geometry(f"+{wx + dx}+{wy + dy}")

    def _release(self, e):
        hit, self._drag = self._hit(e.x, e.y), None
        if self._dragged or hit is None or hit != self._down:
            return
        if hit == "expand":
            self._expand_back()
        elif hit in ("lib", "queue"):
            self.toggle_panel(hit)
        elif hit == "prev":
            self.app.prev_track()
        elif hit == "next":
            self.app.next_track()
        else:  # play o disco
            self.app.toggle_pause()

    def _expand_back(self):
        self.app.exit_mini_mode()

    PANEL_W = 250

    def toggle_panel(self, kind):
        """Abre o cierra la columna al costado; la tarjeta no se mueve de su sitio."""
        W, H = self.art.width, self.art.height
        x, y = self.winfo_x(), self.winfo_y()
        if "lib" in self._panels:
            x += self.PANEL_W
        panel = self._panels.pop(kind, None)
        if panel is not None:
            panel.destroy()
        else:
            self._panels[kind] = Panels.SidePanel(self, self.app, kind, self.PANEL_W, k=0.92)
            self._panels[kind].configure(height=H)
        left = self.PANEL_W if "lib" in self._panels else 0
        total = W + self.PANEL_W * len(self._panels)
        self.cv.pack_forget()
        for p in self._panels.values():
            p.pack_forget()
        if "lib" in self._panels:
            self._panels["lib"].pack(side="left", fill="y")
        self.cv.pack(side="left")
        if "queue" in self._panels:
            self._panels["queue"].pack(side="left", fill="y")
        x = max(0, min(x - left, self.winfo_screenwidth() - total))
        self.geometry(f"{total}x{H}+{x}+{y}")
        try:
            self.cv.configure(bg=self.app.skin["col2_bg"] if self._panels else "systemTransparent")
        except Exception:
            pass
        self._build()
        self.after(30, self._round_corners)

    def _set(self, item, option, value):
        if self._shown.get((item, option)) != value:
            self._shown[(item, option)] = value
            self.cv.itemconfigure(self._items[item], **{option: value})
            self.cv.move(self._damage, 0, 0)

    def _fit(self, text: str, size: int, bold: bool) -> str:
        """Recorta con «…» para que quepa en la tarjeta."""
        key = (text, size, bold)
        if key not in self._shown:
            f = tkfont.Font(root=self, family=FONT_SANS, size=-size, weight="bold" if bold else "normal")
            out, maxw = text, self.art.width - 36
            while len(out) > 1 and f.measure(out if out == text else out + "…") > maxw:
                out = out[:-1]
            self._shown[key] = out if out == text else out.rstrip() + "…"
        return self._shown[key]

    def _sync_loop(self):
        if not self.winfo_exists():
            return
        app, a, s = self.app, self.art, self.app.skin
        if self._skin_key != (s["col2_bg"], s["accent"], bool(s.get("light"))):
            self._build()
        tr = app.engine.current_track
        playing = bool(app.engine.is_playing and not app.engine.is_paused)
        if playing:
            self._angle = (self._angle + 2.2) % 360.0
        k = a.k
        self._set("title", "text", self._fit(tr["title"] if tr else I18N.tr("En espera"), round(52 * k), True))
        self._set("artist", "text", self._fit(tr["artist"] if tr else "", round(39 * k), False))
        self._set("play", "image", a.play_button(s["accent"], playing))
        self._set("label", "image", a.label(app.current_cover_pil, app.disc_album_id, s["accent"], int(self._angle // 6)))
        step = 0
        if playing:
            try:
                dur = float(app.current_track_duration or 0)
                prog = max(0.0, min(1.0, app.engine.get_position() / dur)) if dur > 0 else 0.0
            except Exception:
                prog = 0.0
            step = 1 + int(prog * 40)
        self._set("arm", "image", a.arm(s["accent"], step))
        self.after(16, self._sync_loop)


class TransportPill(tk.Canvas):
    """Anterior, reproducir/pausa y siguiente con el aspecto de los botones del mini."""

    def __init__(self, master, app_ref, height, color_key="card_bg"):
        x0, y0, x1, y1 = MiniArt.PILL_BOX
        k = height / (y1 - y0)
        self.app, self._key = app_ref, color_key
        self.art = MiniArt.Art(master, k * MiniArt.REF_W)
        super().__init__(master, width=round((x1 - x0) * k), height=height, highlightthickness=0, borderwidth=0, cursor="hand2")
        self._state = None
        self.bind("<ButtonRelease-1>", self._click)
        self.bind("<Expose>", lambda _e: self.move("damage", 0, 0))
        self.bind("<Destroy>", lambda _e: self.art.close())
        self._tick()

    def _tick(self):
        if not self.winfo_exists():
            return
        app, a, s = self.app, self.art, self.app.skin
        playing = bool(app.engine.is_playing and not app.engine.is_paused)
        state = (s[self._key], s["accent"], bool(s.get("light")), playing)
        if state != self._state:
            self._state = state
            x0, y0 = MiniArt.PILL_BOX[:2]
            px0, py0, px1, py1 = MiniArt.PLAY
            self.configure(bg=state[0])
            self.delete("all")
            self.create_rectangle(0, 0, int(self.cget("width")), int(self.cget("height")), outline="", fill="", tags="damage")
            self.create_image(0, 0, anchor="nw", image=a.pill(state[0], state[2]))
            self.create_image(((px0 + px1) / 2 - x0) * a.k, ((py0 + py1) / 2 - y0) * a.k, image=a.play_button(state[1], playing))
        self.after(100, self._tick)

    def _click(self, e):
        if not (0 <= e.y <= int(self.cget("height"))):
            return
        x = e.x / self.art.k + MiniArt.PILL_BOX[0]   # a coordenadas de la referencia
        px0, _, px1, _ = MiniArt.PLAY
        if x < MiniArt.PREV[0] + MiniArt.BTN_R + 10:
            self.app.prev_track()
        elif px0 <= x <= px1:
            self.app.toggle_pause()
        elif x > MiniArt.NEXT[0] - MiniArt.BTN_R - 10:
            self.app.next_track()


class GiantVUMeterWindow(ctk.CTkToplevel):
    def __init__(self, master, app_ref):
        super().__init__(master)
        self.app = app_ref
        self.title("Rockola — Vúmetros")
        self.geometry("780x400")
        self.minsize(640, 340)

        self.canvas = tk.Canvas(self, bg="#0b0d10", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self._frame_key = None
        self._vu_state: dict = {}
        self._spec = SpectrumBars(self.canvas, tag="xl_spec")
        self.after(30, self._render_loop)

    def _render_loop(self):
        if not self.winfo_exists():
            return
        c = self.canvas
        w = c.winfo_width()
        h = c.winfo_height()
        s = self.app.skin

        if w > 100 and h > 100:
            tr = self.app.engine.current_track
            title_txt = f"{tr['artist']}  —  {tr['title']}" if tr else "EN ESPERA DE SEÑAL"
            tech_txt = f"{tr['codec']}  |  {self.app.engine.sample_rate / 1000:.1f} kHz  |  {tr['bits_per_sample']}-bit  |  {self.app.engine.dynamic_range_score}" if tr else "MOTOR DSP LISTO"

            # Fondo y textos: solo se redibujan si cambia el tamaño, la skin o la pista.
            frame_key = (w, h, id(s), title_txt, tech_txt)
            if frame_key != self._frame_key:
                self._frame_key = frame_key
                c.configure(bg=s["bottom_bg"])
                c.delete("xl_frame")
                c.create_rectangle(10, 10, w - 10, h - 10, fill=s["col1_bg"], outline=s["sash_bg"], width=3, tags=("xl_frame",))
                c.create_text(w / 2, 32, text=title_txt, fill=s["text_main"], font=("Helvetica", 15, "bold"), tags=("xl_frame",))
                c.create_text(w / 2, 54, text=tech_txt, fill=s["accent_secondary"], font=("Menlo", 11), tags=("xl_frame",))
                c.tag_lower("xl_frame")

            meter_top = 74
            meter_bot = h - 75
            gap = 24
            meter_w = (w - 60 - gap) / 2.0

            render_vu_pair(
                c,
                [(30, meter_top, 30 + meter_w, meter_bot), (30 + meter_w + gap, meter_top, 30 + 2 * meter_w + gap, meter_bot)],
                self.app.engine.vu_levels, self.app.engine.vu_peaks, ("CANAL L", "CANAL R"), s, False, self._vu_state
            )

            spec_y0 = meter_bot + 14
            spec_y1 = h - 22
            self._spec.draw(self.app.engine.spectrum_bars, 30, w - 30, spec_y1, spec_y1 - spec_y0, 3, 3.0, s)

        self.after(30, self._render_loop)


def infer_artist_album_from_folder(folder: Path, root: Path):
    parent_name = folder.name
    if re.match(r"^(cd|disc|disco)\s*\d+$", parent_name, re.IGNORECASE) and folder.parent != root:
        folder = folder.parent
        parent_name = folder.name

    clean_p = re.sub(r"^\([^)]+\)\s*", "", parent_name).strip()
    clean_p = re.sub(r"^\d{4}\s*[-–]?\s*", "", clean_p).strip()
    if " - " in clean_p:
        parts = clean_p.split(" - ", 1)
        return parts[0].strip(), parts[1].strip()

    if folder.parent != root and folder.parent.name.lower() not in {"music", "musica", "música", "flac", "lossless", "downloads"}:
        return folder.parent.name.strip(), parent_name.strip()

    return "Artista Desconocido", parent_name.strip()


def resolve_cue_audio_file(cue_path: Path, declared_fname: str) -> Optional[Path]:
    folder = cue_path.parent
    candidate = folder / declared_fname
    if candidate.exists():
        return candidate

    for ext in (".flac", ".ape", ".wav", ".wv", ".m4a", ".aiff"):
        alt = folder / (Path(declared_fname).stem + ext)
        if alt.exists():
            return alt

    for ext in (".flac", ".ape", ".wav", ".wv", ".m4a"):
        alt = folder / (cue_path.stem + ext)
        if alt.exists():
            return alt

    audio_candidates = [
        f for f in folder.iterdir()
        if f.is_file() and not f.name.startswith("._") and f.suffix.lower() in {".flac", ".ape", ".wav", ".wv", ".m4a"}
    ]
    if len(audio_candidates) == 1:
        return audio_candidates[0]
    if audio_candidates:
        audio_candidates.sort(key=lambda x: x.stat().st_size, reverse=True)
        return audio_candidates[0]
    return None


def parse_cue_sheet(cue_path: Path, root: Path):
    raw = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            raw = cue_path.read_text(encoding=enc)
            break
        except Exception:
            continue
    if not raw:
        return None

    inferred_artist, inferred_album = infer_artist_album_from_folder(cue_path.parent, root)
    album_title = ""
    album_artist = ""
    year = ""
    current_audio_file = None
    tracks = []
    cur_track = None

    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("REM DATE"):
            m = re.search(r"(\d{4})", s)
            if m:
                year = m.group(1)
        elif s.startswith("PERFORMER ") and cur_track is None:
            album_artist = s.split("PERFORMER ", 1)[1].strip().strip('"')
        elif s.startswith("TITLE ") and cur_track is None:
            album_title = s.split("TITLE ", 1)[1].strip().strip('"')
        elif s.startswith("FILE "):
            m = re.match(r'^FILE\s+"(.+?)"', s)
            fname = m.group(1) if m else s.split()[1].strip('"')
            current_audio_file = resolve_cue_audio_file(cue_path, fname)
        elif s.startswith("TRACK ") and "AUDIO" in s:
            if cur_track:
                tracks.append(cur_track)
            num = int(s.split()[1])
            cur_track = {
                "track_number": num,
                "title": f"Pista {num:02d}",
                "artist": album_artist or inferred_artist,
                "file": current_audio_file,
                "start_sec": 0.0
            }
        elif cur_track is not None:
            if s.startswith("TITLE "):
                cur_track["title"] = s.split("TITLE ", 1)[1].strip().strip('"')
            elif s.startswith("PERFORMER "):
                cur_track["artist"] = s.split("PERFORMER ", 1)[1].strip().strip('"')
            elif s.startswith("INDEX 01 "):
                t_str = s.split("INDEX 01 ", 1)[1].strip()
                parts = t_str.split(":")
                if len(parts) == 3:
                    mins, secs, frames = int(parts[0]), int(parts[1]), int(parts[2])
                    cur_track["start_sec"] = mins * 60.0 + secs + (frames / 75.0)

    if cur_track:
        tracks.append(cur_track)

    valid_tracks = [t for t in tracks if t["file"] and t["file"].exists()]
    if not valid_tracks:
        return None

    referenced_files = set()
    for i, tr in enumerate(valid_tracks):
        referenced_files.add(tr["file"])
        total_dur = get_exact_duration(tr["file"])
        if i + 1 < len(valid_tracks) and valid_tracks[i + 1]["file"] == tr["file"]:
            end_sec = valid_tracks[i + 1]["start_sec"]
            dur = max(0.0, end_sec - tr["start_sec"])
        else:
            end_sec = None
            dur = max(0.0, total_dur - tr["start_sec"]) if total_dur > 0 else 0.0
        tr["end_sec"] = end_sec
        tr["duration"] = dur

    return {
        "title": album_title or inferred_album,
        "artist": album_artist or inferred_artist,
        "year": year,
        "tracks": valid_tracks,
        "referenced_files": referenced_files
    }


def parse_sacd_iso(iso_path: Path):
    try:
        out = subprocess.check_output(
            ["sacd_extract", "-P", "-i", str(iso_path)],
            stderr=subprocess.DEVNULL,
            timeout=15
        ).decode("utf-8", errors="ignore")
    except Exception:
        return None

    album_title = iso_path.stem
    album_artist = "Artista Desconocido"
    year = ""
    tracks = []

    for line in out.splitlines():
        line_s = line.strip()
        if line_s.startswith("Album Title:"):
            val = line_s.split(":", 1)[1].strip()
            if val:
                album_title = val
        elif line_s.startswith("Album Artist:"):
            val = line_s.split(":", 1)[1].strip()
            if val:
                album_artist = val
        elif line_s.startswith("Release Date:"):
            val = line_s.split(":", 1)[1].strip()
            if len(val) >= 4:
                year = val[:4]
        else:
            m = re.match(r"^Track\s+(\d+)\s*:\s*(.+?)(?:\s+\[(\d+):(\d+)\])?$", line_s)
            if m:
                t_num = int(m.group(1))
                t_title = m.group(2).strip()
                mins = int(m.group(3)) if m.group(3) else 0
                secs = int(m.group(4)) if m.group(4) else 0
                dur = float(mins * 60 + secs)
                tracks.append({"track_number": t_num, "title": t_title, "duration": dur})

    if not tracks:
        return None
    return {"title": album_title, "artist": album_artist, "year": year, "tracks": tracks}


def get_exact_duration(fpath: Path) -> float:
    try:
        info = sf.info(str(fpath))
        if info.duration > 0:
            return float(info.duration)
    except Exception:
        pass
    try:
        ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
        proc = subprocess.run([ffmpeg_bin, "-i", str(fpath)], capture_output=True, text=True, timeout=8)
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def save_cover_bytes(raw_bytes: bytes, cover_dest: Path) -> Optional[str]:
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((700, 700), Image.Resampling.LANCZOS)
        img.save(cover_dest, "JPEG", quality=92)
        return str(cover_dest)
    except Exception:
        return None


def find_folder_image(folder_path: Path) -> Optional[bytes]:
    candidates = []
    search_dirs = [folder_path]
    if folder_path.exists():
        for p in folder_path.iterdir():
            if p.is_dir() and p.name.lower() in {"artwork", "covers", "scans", "art", "images"}:
                search_dirs.append(p)

    priority_words = ["cover", "folder", "front", "caratula", "portada", "album", "art"]

    for d in search_dirs:
        try:
            for item in d.iterdir():
                if item.is_file() and not item.name.startswith("._") and item.suffix.lower() in IMAGE_EXTS:
                    name_low = item.stem.lower()
                    score = 0
                    for idx, w in enumerate(priority_words):
                        if w in name_low:
                            score = 100 - idx
                            break
                    size_kb = item.stat().st_size / 1024.0
                    candidates.append((score, size_kb, item))
        except Exception:
            pass

    if not candidates:
        return None

    candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
    try:
        return candidates[0][2].read_bytes()
    except Exception:
        return None


def extract_cover(audio_file, folder_path: Path, album_id: str) -> Optional[str]:
    cover_dest = COVERS_DIR / f"{album_id}.jpg"
    if cover_dest.exists() and cover_dest.stat().st_size > 1000:
        return str(cover_dest)

    raw_bytes = None
    try:
        if isinstance(audio_file, FLAC) and audio_file.pictures:
            front = [p for p in audio_file.pictures if p.type == 3]
            raw_bytes = front[0].data if front else audio_file.pictures[0].data
        elif isinstance(audio_file, MP3) and audio_file.tags:
            for tag in audio_file.tags.values():
                if getattr(tag, "FrameID", "") == "APIC":
                    raw_bytes = tag.data
                    if getattr(tag, "type", 0) == 3:
                        break
        elif isinstance(audio_file, MP4) and audio_file.tags and "covr" in audio_file.tags:
            raw_bytes = bytes(audio_file.tags["covr"][0])
        elif audio_file and hasattr(audio_file, "tags") and audio_file.tags:
            if "metadata_block_picture" in audio_file.tags:
                import base64
                pic = Picture(base64.b64decode(audio_file.tags["metadata_block_picture"][0]))
                raw_bytes = pic.data
    except Exception:
        pass

    if not raw_bytes:
        raw_bytes = find_folder_image(folder_path)

    if raw_bytes:
        return save_cover_bytes(raw_bytes, cover_dest)
    return None


def parse_number_tag(val, fallback_name: str = "", default: int = 0) -> int:
    if val:
        s = str(val[0]) if isinstance(val, list) else str(val)
        try:
            num = int(s.split("/")[0].strip())
            if num > 0:
                return num
        except ValueError:
            pass
    if fallback_name:
        m = re.match(r"^(\d{1,2})[\s\.\-_]+", fallback_name)
        if m:
            return int(m.group(1))
    return default


def parse_disc_number(tags, folder_name: str) -> int:
    if tags:
        for k in ["discnumber", "DiscNumber", "TPOS", "disk"]:
            if k in tags and tags[k]:
                val = tags[k]
                if isinstance(val, list) and isinstance(val[0], tuple):
                    return max(1, int(val[0][0]))
                s = str(val[0]) if isinstance(val, list) else str(val)
                try:
                    return max(1, int(s.split("/")[0].strip()))
                except ValueError:
                    pass
    m = re.search(r"(?:cd|disc|disco)\s*(\d+)", folder_name, re.IGNORECASE)
    if m:
        return max(1, int(m.group(1)))
    return 1


def get_tag_str(tags, keys, default=""):
    if not tags:
        return default
    for k in keys:
        if k in tags and tags[k]:
            val = tags[k]
            res = str(val[0]) if isinstance(val, list) else str(val)
            res = res.strip()
            if res:
                return res
    return default


_EDITION_RE = re.compile(
    r"[\(\[]([^\)\]]*?(?:remaster|deluxe|anniversary|expanded|edition|reissue|bonus|mono|stereo|legacy|collector|super|sacd|\bmix\b)[^\)\]]*?)[\)\]]"
    r"|\s[-–]\s([^-–]*(?:remaster|deluxe|expanded|legacy|edition|anniversary|reissue)[^-–]*)$"
    r"|\s(\d+(?:st|nd|rd|th)\s+anniversary(?:\s+edition)?)\s*$", re.I)


_LRC_RE = re.compile(r"\[(\d+):(\d+(?:[.,]\d+)?)\]")
_ES_WORDS = set("el la los las de que y en un una es por con no se lo me mi te tu su al del para como mas pero ya yo tu esta este son soy estoy cuando donde quiero amor corazon vida noche".split())
_EN_WORDS = set("the and you i to a of in it is that me my your for on with be are not this but we they love baby oh yeah just all know when don't can't i'm what like".split())


def parse_lrc(text: str):
    """Letra LRC → lista [(segundos, frase)] ordenada. Vacía si no hay marcas de tiempo."""
    out = []
    for ln in (text or "").splitlines():
        marks = _LRC_RE.findall(ln)
        if not marks:
            continue
        phrase = _LRC_RE.sub("", ln).strip()
        for mm, ss in marks:
            out.append((int(mm) * 60 + float(ss.replace(",", ".")), phrase))
    out.sort(key=lambda x: x[0])
    return out


def detect_lyrics_lang(text: str):
    """'es' | 'en' | None (heurística simple por palabras frecuentes; no hace falta red)."""
    if len(re.findall(r"[\u3040-\u30ff]", text or "")) >= 8:
        return "ja"
    words = re.findall(r"[a-záéíóúñü']+", (text or "").lower())
    if len(words) < 8:
        return None
    es = sum(1 for w in words if w in _ES_WORDS) + 2 * sum(1 for w in words if re.search(r"[ñáéíóú¿¡]", w))
    en = sum(1 for w in words if w in _EN_WORDS)
    if es >= 1.3 * en and es >= 3:
        return "es"
    if en >= 1.3 * es and en >= 3:
        return "en"
    return None


def mymemory_translate(text: str, src: str, dst: str, timeout: float = 8.0) -> str:
    """Traduce con MyMemory (gratis, sin cuenta). Solo se envía el texto de la letra. Lanza excepción si falla o se agota la cuota."""
    r = requests.get("https://api.mymemory.translated.net/get", params={"q": text, "langpair": f"{src}|{dst}"}, timeout=timeout)
    if r.status_code == 429:
        raise RuntimeError("cuota")
    r.raise_for_status()
    d = r.json()
    if str(d.get("responseStatus")) == "429" or "QUERY LENGTH" in str(d.get("responseDetails", "")).upper():
        raise RuntimeError("cuota")
    tr = (d.get("responseData") or {}).get("translatedText") or ""
    if "MYMEMORY WARNING" in tr.upper():
        raise RuntimeError("cuota")
    return tr


def split_edition(title: str):
    """('Título base', 'Remastered 2011') a partir de un título de álbum; edición vacía si no hay marca."""
    t = title or ""
    eds = [(m.group(1) or m.group(2) or m.group(3)).strip() for m in _EDITION_RE.finditer(t)]
    base = _EDITION_RE.sub("", t)
    base = re.sub(r"\s+", " ", base).strip(" -–")
    return (base or t.strip()), " · ".join(eds)


def get_tag_multi(tags, keys, sep="; "):
    """Como get_tag_str pero une todos los valores (etiquetas multivalor: varios solistas, compositores...)."""
    if not tags:
        return ""
    out = []
    for k in keys:
        try:
            if k in tags and tags[k]:
                val = tags[k]
                vals = val if isinstance(val, (list, tuple)) else getattr(val, "text", [val])
                for v in vals:
                    v = str(v).strip()
                    if v and v not in out:
                        out.append(v)
        except Exception:
            continue
    return sep.join(out)


def read_classical_tags(tags) -> dict:
    """Compositor, obra, movimiento, director, orquesta, solistas y fecha de grabación (FLAC/ID3/MP4)."""
    if not tags:
        return {}
    perf = get_tag_multi(tags, ["performer", "PERFORMER", "TXXX:PERFORMER", "TMCL"])
    return {
        "composer": get_tag_multi(tags, ["composer", "COMPOSER", "TCOM", "\xa9wrt"]),
        "work": get_tag_multi(tags, ["work", "WORK", "TXXX:WORK", "TIT1", "\xa9wrk", "grouping"]),
        "movement": get_tag_multi(tags, ["movementname", "MOVEMENTNAME", "MVNM", "\xa9mvn"]),
        "conductor": get_tag_multi(tags, ["conductor", "CONDUCTOR", "TPE3"]),
        "orchestra": get_tag_multi(tags, ["orchestra", "ORCHESTRA", "ensemble", "TXXX:ORCHESTRA", "TXXX:ENSEMBLE"]),
        "performers": perf,
        "recording_date": get_tag_str(tags, ["recordingdate", "RECORDINGDATE", "TXXX:RECORDINGDATE", "TDRC"], ""),
    }


def download_itunes_cover(artist: str, album: str, album_id: str) -> Optional[str]:
    try:
        r = requests.get(
            "https://itunes.apple.com/search",
            params={"term": f"{artist} {album}", "entity": "album", "limit": 3},
            timeout=6
        ).json()
        results = r.get("results", [])
        if not results:
            return None
        art_url = results[0].get("artworkUrl100", "").replace("100x100bb", "600x600bb")
        img_bytes = requests.get(art_url, timeout=8).content
        cover_dest = COVERS_DIR / f"{album_id}.jpg"
        return save_cover_bytes(img_bytes, cover_dest)
    except Exception:
        return None


# ===================== Capa de IA (varios proveedores, clave del usuario en el Llavero de macOS) =====================
class AIError(Exception):
    pass


AI_PROVIDERS = {
    "gemini": {"label": "Google Gemini (con capa gratuita)", "model": GEMINI_MODEL_ENDPOINT.rsplit("/", 1)[-1].split(":")[0], "base": "https://generativelanguage.googleapis.com/v1beta",
               "url": "https://aistudio.google.com/apikey",
               "help": "1. Entra a aistudio.google.com/apikey con tu cuenta de Google.\n2. Pulsa «Crear clave de API».\n3. Copia la clave y pégala aquí.\nTiene capa gratuita (con límites diarios); no hace falta tarjeta."},
    "openai": {"label": "OpenAI (ChatGPT)", "model": "gpt-4o-mini", "base": "https://api.openai.com/v1", "url": "https://platform.openai.com/api-keys",
               "help": "1. Entra a platform.openai.com/api-keys e inicia sesión.\n2. Pulsa «Create new secret key» y cópiala.\n3. Pégala aquí.\nOjo: la API se paga aparte y no se incluye con la suscripción ChatGPT Plus."},
    "anthropic": {"label": "Anthropic (Claude)", "model": "claude-haiku-5-5", "base": "https://api.anthropic.com/v1", "url": "https://console.anthropic.com/settings/keys",
                  "help": "1. Entra a console.anthropic.com/settings/keys e inicia sesión.\n2. Pulsa «Create Key» y cópiala.\n3. Pégala aquí.\nLa API usa crédito de la cuenta, aparte de la suscripción de Claude."},
    "deepseek": {"label": "DeepSeek (muy económico)", "model": "deepseek-flash", "base": "https://api.deepseek.com", "url": "https://platform.deepseek.com/api_keys",
                 "help": "1. Crea una cuenta en platform.deepseek.com e inicia sesión.\n2. Entra a «API keys», pulsa «Create new API key» y cópiala.\n3. Pégala aquí.\nNo es gratuita: se paga por uso con saldo de la cuenta, pero es muy barata (a la fecha, ≈0,15 USD por millón de tokens de entrada y 0,6 de salida; analizar un disco cuesta una fracción de centavo). La página oficial no indica créditos de regalo: revisa platform.deepseek.com por si hay saldo de bienvenida."},
    "compat": {"label": "Compatible con OpenAI (OpenRouter, Groq, Ollama…)", "model": "", "base": "", "url": "https://openrouter.ai/keys",
               "help": "Sirve cualquier servicio con API estilo OpenAI. Escribe la URL base y el modelo:\n• OpenRouter: https://openrouter.ai/api/v1 (clave en openrouter.ai/keys; hay modelos gratuitos)\n• Groq: https://api.groq.com/openai/v1 (clave en console.groq.com/keys; capa gratuita)\n• Ollama en tu Mac: http://localhost:11434/v1 (sin clave, modelo p. ej. llama3.2)"},
}
_KC_SERVICE = os.environ.get("ROCKOLA_KEYCHAIN_SERVICE", "Rockola IA")
_KEY_OK = re.compile(r"^[\x21-\x7e]+$")


def keychain_set(account: str, secret: str) -> None:
    """Guarda la clave en el Llavero de macOS (no en archivos). El secreto viaja por stdin, no por la línea de comandos."""
    if not _KEY_OK.match(secret) or '"' in secret or "\\" in secret:
        raise AIError("La clave contiene caracteres no válidos (espacios o comillas). Cópiala de nuevo.")
    r = subprocess.run(["/usr/bin/security", "-i"], input=f'add-generic-password -U -s "{_KC_SERVICE}" -a "{account}" -w "{secret}"\n',
                       capture_output=True, text=True, timeout=15)
    if r.returncode != 0 or "error" in (r.stderr or "").lower():
        raise AIError("No pude guardar la clave en el Llavero de macOS.")


def keychain_get(account: str) -> str:
    try:
        r = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", _KC_SERVICE, "-a", account, "-w"], capture_output=True, text=True, timeout=15)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def keychain_delete(account: str) -> None:
    try:
        subprocess.run(["/usr/bin/security", "delete-generic-password", "-s", _KC_SERVICE, "-a", account], capture_output=True, text=True, timeout=15)
    except Exception:
        pass


def ai_provider() -> str:
    p = get_setting("ai_provider", "gemini")
    return p if p in AI_PROVIDERS else "gemini"


def ai_model(prov: str = None) -> str:
    prov = prov or ai_provider()
    return get_setting(f"ai_model_{prov}", "").strip() or AI_PROVIDERS[prov]["model"]


def ai_base(prov: str = None) -> str:
    prov = prov or ai_provider()
    if prov == "compat":
        return get_setting("ai_base_compat", "").strip().rstrip("/")
    return AI_PROVIDERS[prov]["base"]


def ai_key(prov: str = None) -> str:
    return keychain_get("ai-" + (prov or ai_provider()))


def ai_configured() -> bool:
    prov = ai_provider()
    if prov == "compat":
        base = ai_base(prov)
        local = base.startswith(("http://localhost", "http://127.0.0.1"))
        return bool(base and ai_model(prov) and (local or ai_key(prov)))
    return bool(ai_key(prov))


def ai_status_text() -> str:
    if ai_configured():
        return f"Activa: {AI_PROVIDERS[ai_provider()]['label'].split(' (')[0]} · {ai_model()}"
    return "Apagada: añade tu clave para activar el análisis de discos, similares y acordes con IA."


def _ai_http_error(code: int, body: str) -> AIError:
    if code in (401, 403):
        return AIError("El proveedor rechazó la clave (401/403). Revisa que sea correcta y que tenga permiso o saldo.")
    if code == 429:
        return AIError("Se agotó la cuota o hay demasiadas peticiones (429). Espera un poco o revisa tu plan.")
    if code == 404:
        return AIError("Modelo o dirección no encontrados (404). Revisa el nombre del modelo y la URL base.")
    return AIError(f"El proveedor respondió con error {code}: {body[:160]}")


def ai_generate(prompt: str, timeout: float = 45.0, max_tokens: int = 4096) -> str:
    """Pide texto al proveedor elegido en Opciones. Lanza AIError con un mensaje claro. La clave solo va en cabeceras HTTPS (nunca en la URL)."""
    prov = ai_provider()
    if not ai_configured():
        raise AIError("La IA está apagada: añade tu clave en Opciones › Inteligencia artificial.")
    key, model, base = ai_key(prov), ai_model(prov), ai_base(prov)
    try:
        if prov == "gemini":
            r = requests.post(f"{base}/models/{model}:generateContent", headers={"x-goog-api-key": key},
                              json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=timeout)
        elif prov == "anthropic":
            r = requests.post(f"{base}/messages", headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                              json={"model": model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}, timeout=timeout)
        else:  # openai y compatibles
            hdr = {"Authorization": f"Bearer {key}"} if key else {}
            r = requests.post(f"{base}/chat/completions", headers=hdr,
                              json={"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens}, timeout=timeout)
    except requests.exceptions.RequestException:
        raise AIError("No pude conectar con el proveedor (¿sin internet o URL incorrecta?).")
    if r.status_code != 200:
        raise _ai_http_error(r.status_code, r.text)
    try:
        d = r.json()
        if prov == "gemini":
            return d["candidates"][0]["content"]["parts"][0]["text"]
        if prov == "anthropic":
            return "".join(x.get("text", "") for x in d["content"])
        return d["choices"][0]["message"]["content"]
    except Exception:
        raise AIError("La respuesta del proveedor no tiene el formato esperado.")


def ai_migrate_legacy_key() -> None:
    """Versiones anteriores guardaban la clave de Gemini en la base de datos: pasarla al Llavero y borrarla de la base."""
    old = get_setting("gemini_api_key", "").strip()
    if not old:
        return
    try:
        if not keychain_get("ai-gemini"):
            keychain_set("ai-gemini", old)
        if keychain_get("ai-gemini"):
            save_setting("gemini_api_key", "")
    except AIError:
        pass


class AISettingsDialog(ctk.CTkToplevel):
    """Ajustes de IA: proveedor, clave (Llavero), modelo y URL base, con instrucciones para conseguir la clave."""
    def __init__(self, master):
        super().__init__(master)
        self.app = master
        self.title("Inteligencia artificial")
        self.geometry("560x600")
        self.resizable(False, False)
        ctk.CTkLabel(self, text="Inteligencia artificial (opcional)", font=ctk.CTkFont(family=FONT_SERIF, size=18, weight="bold")).pack(pady=(16, 2))
        ctk.CTkLabel(self, text="Rockola funciona completo sin IA. Si añades tu propia clave, activa el análisis de discos,\nlos álbumes afines y los acordes automáticos. Tu clave se guarda en el Llavero de macOS,\nnunca en archivos ni dentro de la app.",
                     font=ctk.CTkFont(size=12), text_color=PAL["sub"], justify="center").pack(padx=18, pady=(0, 10))
        self.prov_var = ctk.StringVar(value=AI_PROVIDERS[ai_provider()]["label"])
        ctk.CTkOptionMenu(self, values=[v["label"] for v in AI_PROVIDERS.values()], variable=self.prov_var, command=self._on_provider, width=420).pack(pady=4)
        self.help_lbl = ctk.CTkLabel(self, text="", justify="left", anchor="w", wraplength=500, font=ctk.CTkFont(size=12), text_color=PAL["txt"])
        self.help_lbl.pack(padx=24, pady=(8, 2), fill="x")
        self.link_btn = ctk.CTkButton(self, text="Abrir la página para conseguir la clave", height=28, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"], command=self._open_link)
        self.link_btn.pack(pady=(2, 8))
        ctk.CTkLabel(self, text="Clave", anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(padx=24, fill="x")
        self.key_ent = ctk.CTkEntry(self, width=500, show="•")
        self.key_ent.pack(pady=(2, 6))
        ctk.CTkLabel(self, text="Modelo", anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(padx=24, fill="x")
        self.model_ent = ctk.CTkEntry(self, width=500)
        self.model_ent.pack(pady=(2, 6))
        self.base_lbl = ctk.CTkLabel(self, text="URL base (solo para «Compatible con OpenAI»)", anchor="w", font=ctk.CTkFont(size=12, weight="bold"))
        self.base_lbl.pack(padx=24, fill="x")
        self.base_ent = ctk.CTkEntry(self, width=500, placeholder_text="https://openrouter.ai/api/v1")
        self.base_ent.pack(pady=(2, 8))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(pady=4)
        ctk.CTkButton(row, text="Probar clave", width=110, command=self._test, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"]).pack(side="left", padx=4)
        ctk.CTkButton(row, text="Guardar", width=110, command=self._save, fg_color=app_accent(master)).pack(side="left", padx=4)
        ctk.CTkButton(row, text="Borrar clave", width=110, command=self._clear, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"]).pack(side="left", padx=4)
        self.status = ctk.CTkLabel(self, text="", wraplength=500, justify="left", font=ctk.CTkFont(size=12), text_color=PAL["sub"])
        self.status.pack(padx=24, pady=8, fill="x")
        self._on_provider(self.prov_var.get())

    def _prov(self):
        for k, v in AI_PROVIDERS.items():
            if v["label"] == self.prov_var.get():
                return k
        return "gemini"

    def _on_provider(self, _lbl=None):
        k = self._prov()
        info = AI_PROVIDERS[k]
        self.help_lbl.configure(text=info["help"])
        self.key_ent.delete(0, "end")
        if ai_key(k):
            self.key_ent.insert(0, ai_key(k))
        self.model_ent.delete(0, "end")
        self.model_ent.insert(0, ai_model(k))
        self.base_ent.configure(state="normal")
        self.base_ent.delete(0, "end")
        if k == "compat":
            self.base_ent.insert(0, get_setting("ai_base_compat", ""))
        else:
            self.base_ent.insert(0, info["base"])
            self.base_ent.configure(state="disabled")
        self.status.configure(text="")

    def _open_link(self):
        import webbrowser
        webbrowser.open(AI_PROVIDERS[self._prov()]["url"])

    def _persist(self):
        k = self._prov()
        key = self.key_ent.get().strip()
        save_setting("ai_provider", k)
        save_setting(f"ai_model_{k}", self.model_ent.get().strip())
        if k == "compat":
            save_setting("ai_base_compat", self.base_ent.get().strip().rstrip("/"))
        if key:
            keychain_set("ai-" + k, key)

    def _save(self):
        try:
            self._persist()
        except AIError as e:
            self.status.configure(text=str(e), text_color="#b91c1c")
            return
        self.status.configure(text=I18N.tr("Guardado. ") + I18N.tr(ai_status_text()), text_color=PAL["sub"])
        try:
            self.app._refresh_ai_status()
        except Exception:
            pass

    def _clear(self):
        keychain_delete("ai-" + self._prov())
        self.key_ent.delete(0, "end")
        self.status.configure(text="Clave borrada del Llavero. La IA queda apagada para este proveedor.", text_color=PAL["sub"])
        try:
            self.app._refresh_ai_status()
        except Exception:
            pass

    def _test(self):
        try:
            self._persist()
        except AIError as e:
            self.status.configure(text=str(e), text_color="#b91c1c")
            return
        self.status.configure(text="Probando…", text_color=PAL["sub"])

        def worker():
            try:
                out = ai_generate("Responde solo con la palabra OK.", timeout=25, max_tokens=16)
                msg, col = f"✔ La clave funciona (respuesta: {out.strip()[:30]}).", "#15803d"
            except AIError as e:
                msg, col = f"✖ {e}", "#b91c1c"
            try:
                self.after(0, lambda: (self.status.configure(text=msg, text_color=col), self.app._refresh_ai_status()))
            except Exception:
                pass
        threading.Thread(target=worker, daemon=True).start()


def app_accent(app):
    try:
        return app.skin["accent"]
    except Exception:
        return "#C83E37"


GeminiApiKeyDialog = AISettingsDialog  # nombre antiguo (lo usa el botón «API Key» y los avisos)


class TunerWindow(ctk.CTkToplevel):
    """Afinador cromático (YIN). Stream de entrada propio: solo abierto mientras la ventana está activa."""
    PRESETS = {
        "Cromático": None,
        "Guitarra (EADGBE)": [("E2", 82.41), ("A2", 110.0), ("D3", 146.83), ("G3", 196.0), ("B3", 246.94), ("E4", 329.63)],
        "Bajo (EADG)": [("E1", 41.20), ("A1", 55.0), ("D2", 73.42), ("G2", 98.0)],
        "Ukelele (GCEA)": [("G4", 392.0), ("C4", 261.63), ("E4", 329.63), ("A4", 440.0)],
    }
    NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

    def __init__(self, master, accent="#4da3ff"):
        super().__init__(master)
        self.title("🎸 Afinador")
        self.geometry("460x440")
        self.resizable(False, False)
        self.accent = accent
        self.a4 = 440.0
        self.sr = 44100
        self._buf = np.zeros(4096, dtype=np.float32)
        self._lock = threading.Lock()
        self._stream = None
        self._smooth = None
        self._last_ok = 0.0
        self._closed = False

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(12, 4))
        self.preset_var = ctk.StringVar(value="Cromático")
        ctk.CTkOptionMenu(top, values=list(self.PRESETS), variable=self.preset_var, width=170,
                          fg_color=THEME["btn_bg"], button_color=THEME["btn_hover"],
                          command=lambda _v: self._refresh_strings()).pack(side="left")
        ctk.CTkButton(top, text="−", width=30, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"],
                      command=lambda: self._set_a4(self.a4 - 1)).pack(side="right")
        self.a4_label = ctk.CTkLabel(top, text="A4 = 440 Hz", width=90)
        self.a4_label.pack(side="right", padx=4)
        ctk.CTkButton(top, text="+", width=30, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"],
                      command=lambda: self._set_a4(self.a4 + 1)).pack(side="right")

        self.note_label = ctk.CTkLabel(self, text="—", font=ctk.CTkFont(size=72, weight="bold"))
        self.note_label.pack(pady=(10, 0))
        self.info_label = ctk.CTkLabel(self, text="Toca una nota…", text_color="#9aa4b2")
        self.info_label.pack()
        self.meter = tk.Canvas(self, width=420, height=120, bg="#12151b", highlightthickness=0)
        self.meter.pack(pady=10)
        self.strings_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.strings_frame.pack(pady=4)
        self.status = ctk.CTkLabel(self, text="", text_color="#e0a050", wraplength=420)
        self.status.pack(pady=4)
        self._string_btns = []
        self._target = None
        self._refresh_strings()
        self._draw_meter(None)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._start()
        self.after(60, self._tick)

    def _set_a4(self, v):
        self.a4 = float(min(450, max(430, v)))
        self.a4_label.configure(text=f"A4 = {self.a4:.0f} Hz")

    def _refresh_strings(self):
        for b in self._string_btns:
            b.destroy()
        self._string_btns = []
        self._target = None
        strings = self.PRESETS[self.preset_var.get()]
        for name, _f in strings or []:
            b = ctk.CTkButton(self.strings_frame, text=name, width=52, fg_color=THEME["btn_bg"],
                              hover_color=THEME["btn_hover"], state="disabled")
            b.pack(side="left", padx=3)
            self._string_btns.append(b)

    def _start(self):
        try:
            self._stream = sd.InputStream(samplerate=self.sr, channels=1, dtype="float32",
                                          blocksize=1024, callback=self._cb)
            self._stream.start()
        except Exception as e:
            self._stream = None
            self.status.configure(text="No se pudo abrir la entrada de audio. Concede permiso de Micrófono en "
                                       "Ajustes > Privacidad y seguridad > Micrófono y revisa la entrada. "
                                       f"({str(e)[:80]})")

    def _cb(self, indata, frames, t, status):
        x = indata[:, 0]
        with self._lock:
            n = len(x)
            self._buf = np.concatenate((self._buf[n:], x))[-4096:]

    @staticmethod
    def _yin(x, sr, fmin=30.0, fmax=1200.0, thr=0.15):
        n = len(x)
        tau_max = min(int(sr / fmin), n // 2)
        tau_min = max(2, int(sr / fmax))
        w = n - tau_max
        # diferencia por FFT
        xs = x[:w + tau_max]
        size = 1 << (len(xs) * 2 - 1).bit_length()
        acf = np.fft.irfft(np.fft.rfft(xs, size) * np.conj(np.fft.rfft(xs[:w], size)), size)[:tau_max]
        cs = np.concatenate(([0.0], np.cumsum(xs ** 2)))
        d = np.zeros(tau_max)
        for_t = np.arange(1, tau_max)
        e0 = cs[w] - cs[0]
        et = cs[w + for_t] - cs[for_t]
        d[1:] = e0 + et - 2 * acf[1:tau_max]
        cm = np.cumsum(d[1:])
        cmnd = np.ones(tau_max)
        cmnd[1:] = d[1:] * np.arange(1, tau_max) / np.maximum(cm, 1e-12)
        tau = None
        for t in range(tau_min, tau_max - 1):
            if cmnd[t] < thr:
                while t + 1 < tau_max - 1 and cmnd[t + 1] < cmnd[t]:
                    t += 1
                tau = t
                break
        if tau is None:
            return None
        a, b, c = cmnd[tau - 1], cmnd[tau], cmnd[tau + 1]
        den = a - 2 * b + c
        shift = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
        return sr / (tau + shift)

    def _tick(self):
        if self._closed:
            return
        freq = None
        if self._stream is not None:
            with self._lock:
                x = self._buf.copy()
            if float(np.sqrt(np.mean(x ** 2))) > 0.008:
                try:
                    freq = self._yin(x - np.mean(x), self.sr)
                except Exception:
                    freq = None
        now = time.time()
        if freq:
            self._smooth = freq if self._smooth is None or abs(np.log2(freq / self._smooth)) > 0.05 \
                else self._smooth * 0.6 + freq * 0.4
            self._last_ok = now
            self._show(self._smooth)
        elif now - self._last_ok > 0.8:
            self._smooth = None
            self.note_label.configure(text="—")
            self.info_label.configure(text="Toca una nota…" if self._stream else "Sin entrada de audio")
            self._draw_meter(None)
        self.after(60, self._tick)

    def _show(self, f):
        strings = self.PRESETS[self.preset_var.get()]
        if strings:
            name, tf = min(strings, key=lambda s: abs(np.log2(f / (s[1] * self.a4 / 440.0))))
            tf *= self.a4 / 440.0
            cents = 1200 * np.log2(f / tf)
            label = name
            for b in self._string_btns:
                b.configure(fg_color=self.accent if b.cget("text") == name else THEME["btn_bg"])
        else:
            midi = 69 + 12 * np.log2(f / self.a4)
            m = int(round(midi))
            cents = (midi - m) * 100
            label = f"{self.NOTES[m % 12]}{m // 12 - 1}"
            tf = self.a4 * 2 ** ((m - 69) / 12)
        cents = float(max(-50, min(50, cents)))
        ok = abs(cents) <= 5
        self.note_label.configure(text=label, text_color="#4cd964" if ok else "#ffffff")
        self.info_label.configure(text=f"{f:.1f} Hz · objetivo {tf:.1f} Hz · {cents:+.0f} cents")
        self._draw_meter(cents)

    def _draw_meter(self, cents):
        c = self.meter
        c.delete("all")
        w, h = 420, 120
        for i in range(-50, 51, 10):
            x = w / 2 + i * (w - 40) / 100
            c.create_line(x, 70, x, 86 if i else 96, fill="#5a6270")
        c.create_rectangle(w / 2 - 20 * (w - 40) / 100 * 0.25, 60, w / 2 + 20 * (w - 40) / 100 * 0.25, 64,
                           fill="#2c6b3a", outline="")
        c.create_text(20, 106, text="♭", fill="#9aa4b2", font=("Helvetica", 14))
        c.create_text(w - 20, 106, text="♯", fill="#9aa4b2", font=("Helvetica", 14))
        if cents is not None:
            x = w / 2 + cents * (w - 40) / 100
            col = "#4cd964" if abs(cents) <= 5 else (self.accent if abs(cents) <= 20 else "#ff6b5e")
            c.create_line(w / 2, 100, x, 20, fill=col, width=4, capstyle="round")
            c.create_oval(x - 6, 14, x + 6, 26, fill=col, outline="")

    def close(self):
        self._closed = True
        st, self._stream = self._stream, None
        if st is not None:
            try:
                st.stop()
                st.close()
            except Exception:
                pass
        self.destroy()


class Metronome:
    """Click por un stream de salida propio (independiente del motor). No toca la ruta de audio de la música."""

    def __init__(self, device=None):
        self.bpm = 100.0
        self.beats = 4
        self.vol = 0.5
        self.device = device
        self.stream = None
        self.sr = 44100
        self._pos = 0
        self._beat = 0
        self.beats_played = 0

    def _mk(self, freq):
        n = int(self.sr * 0.03)
        t = np.arange(n) / self.sr
        return (np.sin(2 * np.pi * freq * t) * np.exp(-t * 150)).astype(np.float32)

    def start(self):
        if self.stream is not None:
            return
        try:
            dev = self.device if self.device is not None else sd.default.device[1]
            self.sr = int(sd.query_devices(dev)["default_samplerate"])
        except Exception:
            self.sr = 44100
        self._hi, self._lo = self._mk(1600), self._mk(1000)
        self._pos = self._beat = self.beats_played = 0
        self.stream = sd.OutputStream(samplerate=self.sr, channels=2, dtype="float32", device=self.device, callback=self._cb)
        self.stream.start()

    def stop(self):
        st, self.stream = self.stream, None
        if st is not None:
            try:
                st.stop()
                st.close()
            except Exception:
                pass

    @_safe_callback
    def _cb(self, outdata, frames, _t, _s):
        outdata.fill(0)
        spb = max(1, int(self.sr * 60.0 / max(20.0, self.bpm)))
        i = 0
        while i < frames:
            click = self._hi if (self._beat % max(1, self.beats)) == 0 else self._lo
            if self._pos < len(click):
                m = min(len(click) - self._pos, frames - i)
                outdata[i:i + m, :] = (click[self._pos:self._pos + m] * self.vol)[:, None]
            step = min(spb - self._pos, frames - i)
            self._pos += step
            i += step
            if self._pos >= spb:
                self._pos = 0
                self._beat += 1
                self.beats_played += 1


def draw_chord_diagram(canvas, frets, fg, bg, dot, w=120, h=150):
    """Diagrama de acorde (6 cuerdas × 5 trastes). frets: cuerda 6→1, None = no tocar, 0 = al aire."""
    canvas.delete("all")
    left, right, top, bottom = 24, 12, 30, 12
    sx = (w - left - right) / 5.0
    fy = (h - top - bottom) / 5.0
    pos = [f for f in frets if f]
    mx = max(pos) if pos else 0
    base = 1 if (not pos or mx <= 5) else min(pos)
    for i in range(6):
        x = left + i * sx
        canvas.create_line(x, top, x, h - bottom, fill=fg, width=1)
    for j in range(6):
        y = top + j * fy
        canvas.create_line(left, y, w - right, y, fill=fg, width=3 if (j == 0 and base == 1) else 1)
    if base > 1:
        canvas.create_text(8, top + fy / 2, text=f"{base}", fill=fg, font=("Helvetica", 10, "bold"))
    for i, f in enumerate(frets):
        x = left + i * sx
        if f is None:
            canvas.create_text(x, top - 11, text="×", fill=fg, font=("Helvetica", 11, "bold"))
        elif f == 0:
            canvas.create_oval(x - 4, top - 15, x + 4, top - 7, outline=fg, width=1)
    # cejilla: el traste más bajo se repite en ≥3 cuerdas seguidas (sin huecos)
    if pos:
        m = min(pos)
        idx = [i for i, f in enumerate(frets) if f == m]
        if len(idx) >= 3 and all(frets[i] is not None and frets[i] >= m for i in range(idx[0], idx[-1] + 1)) \
                and all((frets[i] or 0) > 0 for i in range(idx[0], idx[-1] + 1)):
            y = top + (m - base + 0.5) * fy
            canvas.create_line(left + idx[0] * sx, y, left + idx[-1] * sx, y, fill=dot, width=10, capstyle="round")
    for i, f in enumerate(frets):
        if f:
            x = left + i * sx
            y = top + (f - base + 0.5) * fy
            canvas.create_oval(x - 6, y - 6, x + 6, y + 6, fill=dot, outline=dot)


class ChordBuilderWindow(ctk.CTkToplevel):
    """Constructor armónico: escribes (o tomas de la pestaña Tabs) acordes o notas y construye tonalidad, escala,
    progresión en números romanos, siguientes acordes habituales, cejilla y diagramas de mástil (abierta + CAGED)."""
    FUNC_COL = {"T": "#22c55e", "S": "#38bdf8", "D": "#f97316", "N": "#a78bfa"}

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Constructor armónico")
        self.geometry("1020x760")
        self.minsize(900, 640)
        self.chords, self.pcs, self.keys, self.key_idx, self.capo = [], [], [], 0, 0
        self.voice_idx = {}
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(12, 4))
        self.mode_btn = ctk.CTkSegmentedButton(top, values=["Acordes", "Notas"], command=lambda _v: self._placeholder())
        self.mode_btn.set("Acordes")
        self.mode_btn.pack(side="left")
        self.entry = ctk.CTkEntry(top, width=430, placeholder_text="Am F C G   (separa con espacios; admite 7, m7, maj7, sus4, /bajo…)")
        self.entry.pack(side="left", padx=8)
        self.entry.bind("<Return>", lambda _e: self.analyze())
        ctk.CTkButton(top, text="Construir", width=84, command=self.analyze).pack(side="left", padx=2)
        ctk.CTkButton(top, text="Tomar de Tabs", width=104, fg_color=THEME["btn_bg"], command=self.from_tabs).pack(side="left", padx=2)
        ctk.CTkButton(top, text="Limpiar", width=70, fg_color=THEME["btn_bg"], command=self.clear).pack(side="left", padx=2)
        self.msg = ctk.CTkLabel(self, text="Escribe los acordes (o las notas) que ves en el archivo y pulsa Construir.", text_color=PAL["sub"], anchor="w", justify="left", wraplength=980)
        self.msg.pack(fill="x", padx=14, pady=(2, 4))

        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="x", padx=12)
        self.keys_box = ctk.CTkFrame(mid, fg_color="transparent")
        self.keys_box.pack(side="left", anchor="n")
        self.info = ctk.CTkLabel(mid, text="", anchor="w", justify="left", wraplength=560, font=ctk.CTkFont(size=12))
        self.info.pack(side="left", fill="x", expand=True, padx=14, anchor="n")

        self.table = ctk.CTkScrollableFrame(self, height=170, fg_color=PAL["well"])
        self.table.pack(fill="x", padx=12, pady=6)

        cap = ctk.CTkFrame(self, fg_color="transparent")
        cap.pack(fill="x", padx=12)
        ctk.CTkLabel(cap, text="Cejilla:").pack(side="left")
        self.capo_menu = ctk.CTkOptionMenu(cap, values=[str(i) for i in range(10)], width=64, fg_color=THEME["btn_bg"], command=self._set_capo)
        self.capo_menu.set("0")
        self.capo_menu.pack(side="left", padx=6)
        ctk.CTkButton(cap, text="Mejor cejilla", width=100, fg_color=THEME["btn_bg"], command=self._best_capo).pack(side="left", padx=2)
        self.capo_lbl = ctk.CTkLabel(cap, text="", text_color=PAL["sub"], anchor="w", justify="left", wraplength=640)
        self.capo_lbl.pack(side="left", padx=10)

        self.diag_area = ctk.CTkScrollableFrame(self, orientation="horizontal", height=250, fg_color="transparent")
        self.diag_area.pack(fill="both", expand=True, padx=12, pady=(6, 10))
        self.after(150, getattr(app, "_fix_text_contrast", lambda: None))

    # ---- entrada
    def _placeholder(self):
        self.entry.configure(placeholder_text="A C D E G   (notas separadas por espacios)" if self.mode_btn.get() == "Notas"
                             else "Am F C G   (separa con espacios; admite 7, m7, maj7, sus4, /bajo…)")

    def clear(self):
        self.entry.delete(0, "end")
        self.chords, self.pcs, self.keys = [], [], []
        self._render()

    def from_tabs(self):
        try:
            txt = self.app.tabs_textbox.get("1.0", "end")
        except Exception:
            txt = ""
        found = HT.extract_chords_from_sheet(txt)
        if not found:
            self.msg.configure(text="No encontré acordes en la pestaña Acordes/Tabs. Busca una tablatura allí primero (o escríbelos aquí).")
            return
        self.mode_btn.set("Acordes")
        self.entry.delete(0, "end")
        self.entry.insert(0, " ".join(c["text"] for c in found))
        self.analyze()

    def analyze(self):
        text = self.entry.get().strip()
        self.chords, self.pcs, self.keys, self.key_idx, self.voice_idx = [], [], [], 0, {}
        if self.mode_btn.get() == "Notas":
            self.pcs, bad = HT.parse_notes(text)
            self.keys = HT.rank_keys_from_notes(self.pcs)
        else:
            self.chords, bad = HT.parse_chords(text)
            self.keys = HT.rank_keys_from_chords(self.chords)
        warn = f"  (no entendí: {', '.join(bad)})" if bad else ""
        if not self.keys:
            self.msg.configure(text="Nada que analizar." + warn if not (self.chords or self.pcs) else "Ninguna escala encaja con esas notas." + warn)
        else:
            self.msg.configure(text=("Acordes" if self.chords else "Notas") + f": {len(self.chords) or len(self.pcs)} leídos." + warn)
        self.capo = 0
        self.capo_menu.set("0")
        self._render()

    def _select_key(self, i):
        self.key_idx = i
        self._render()

    def _set_capo(self, v):
        self.capo = int(v)
        self._render_capo_and_diagrams()

    def _best_capo(self):
        if not self.chords:
            return
        best = HT.capo_suggestions(self.chords)[0]
        self.capo = best["capo"]
        self.capo_menu.set(str(self.capo))
        self._render_capo_and_diagrams()

    # ---- dibujo
    def _render(self):
        for w in self.keys_box.winfo_children():
            w.destroy()
        for w in self.table.winfo_children():
            w.destroy()
        for i, k in enumerate(self.keys[:6]):
            sel = (i == self.key_idx)
            ctk.CTkButton(self.keys_box, text=f"{HT.key_label(k)}   ({k['diatonic']}/{k['n']})", width=290, height=26, anchor="w",
                          fg_color=self.app.skin["accent"] if sel else THEME["btn_bg"], hover_color=self.app.skin["accent"],
                          command=lambda i=i: self._select_key(i)).pack(pady=1)
        if not self.keys:
            self.info.configure(text="")
            self._render_capo_and_diagrams()
            return
        k = self.keys[self.key_idx]
        notes = HT.key_notes(k)
        txt = f"Escala: {HT.key_label(k)}\nNotas: {'  '.join(notes)}"
        minor = k["scale"].startswith(("menor", "dórico", "frigio", "locrio"))
        if self.chords:
            rows = HT.analyze_progression(self.chords, k)
            romans = [r["roman"] for r in rows]
            loop = HT.find_loop(romans)
            txt += I18N.tr("\nProgresión:  | ") + " | ".join(romans) + " |"
            if loop:
                txt += f"\nBucle detectado: {' – '.join(loop)}"
            top2 = self.keys[:2]
            if len(top2) == 2 and abs(top2[0]["score"] - top2[1]["score"]) < 0.06 and sorted(
                    set(HT.scale_pcs(top2[0]["tonic"], HT.SCALES[top2[0]["scale"]][0]))) == sorted(set(HT.scale_pcs(top2[1]["tonic"], HT.SCALES[top2[1]["scale"]][0]))):
                txt += I18N.tr("\n⚠ Ambigua: mayor y su relativa menor usan las mismas notas; elige a oído cuál suena a «casa».")
            sug = HT.suggest_next(romans[-1], k["tonic"], minor)
            if sug:
                txt += "\nSuelen seguir:  " + "   ".join(f"{n} ({r})" for r, n in sug[:5])
            hdr = ["Acorde", "Grado", "Función", "Notas", "Comentario"]
            for c, t in enumerate(hdr):
                ctk.CTkLabel(self.table, text=t, font=ctk.CTkFont(size=11, weight="bold"), text_color=PAL["sub"], anchor="w").grid(row=0, column=c, sticky="w", padx=8)
            for r, row in enumerate(rows, start=1):
                col = self.FUNC_COL.get(row["func"], "#a78bfa")
                ctk.CTkLabel(self.table, text=row["chord"], font=ctk.CTkFont(size=13, weight="bold"), anchor="w").grid(row=r, column=0, sticky="w", padx=8)
                ctk.CTkLabel(self.table, text=row["roman"], font=ctk.CTkFont(size=13, weight="bold"), text_color=col, anchor="w").grid(row=r, column=1, sticky="w", padx=8)
                ctk.CTkLabel(self.table, text=HT.FUNC_NAMES.get(row["func"], ""), text_color=col, anchor="w").grid(row=r, column=2, sticky="w", padx=8)
                ctk.CTkLabel(self.table, text=" ".join(row["notes"]), anchor="w").grid(row=r, column=3, sticky="w", padx=8)
                ctk.CTkLabel(self.table, text=row["note"], text_color=PAL["sub"], anchor="w").grid(row=r, column=4, sticky="w", padx=8)
        else:
            byr = HT.diatonic_chords(k["tonic"], minor)
            txt += I18N.tr("\nAcordes de la tonalidad:  ") + "   ".join(f"{c['roman']} {c['name']}" for c in byr)
        self.info.configure(text=txt)
        self._render_capo_and_diagrams()

    def _shifted(self, c):
        s = dict(c)
        s["root"] = (c["root"] - self.capo) % 12
        s["bass"] = None if c["bass"] is None else (c["bass"] - self.capo) % 12
        s["tones"] = {(s["root"] + i) % 12 for i in HT.QUAL_TONES[c["q"]]}
        return s

    def _render_capo_and_diagrams(self):
        for w in self.diag_area.winfo_children():
            w.destroy()
        if not self.chords:
            self.capo_lbl.configure(text="")
            return
        sug = HT.capo_suggestions(self.chords)[:3]
        self.capo_lbl.configure(text=I18N.tr("Sugerencias: ") + "   ·   ".join(
            f"cejilla {r['capo']}: {r['open']}/{r['total']} formas abiertas ({' '.join(r['shapes'][:4])}…)" for r in sug))
        seen = []
        for c in self.chords:
            if c["text"] not in [x["text"] for x in seen]:
                seen.append(c)
        fg, bg, dot = PAL["txt"], PAL["well"], self.app.skin["accent"]
        for c in seen:
            sh = self._shifted(c) if self.capo else c
            vs = HT.chord_voicings(sh)
            if not vs:
                continue
            i = self.voice_idx.get(c["text"], 0) % len(vs)
            v = vs[i]
            box = ctk.CTkFrame(self.diag_area, corner_radius=8)
            box.pack(side="left", padx=5, pady=2)
            title = c["text"] + (f"  →  forma {HT.note_name(sh['root'])}{HT.QUAL_SUFFIX[c['q']]}" if self.capo else "")
            ctk.CTkLabel(box, text=title, font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(6, 0))
            cv = tk.Canvas(box, width=120, height=150, bg=bg, highlightthickness=0)
            cv.pack(padx=8, pady=4)
            draw_chord_diagram(cv, v["frets"], fg, bg, dot)
            lab = v["name"] + (f" · traste {v['pos']}" if v.get("kind") == "CAGED" and v.get("pos") else "")
            if v.get("simplified"):
                lab += " (simplificado)"
            ctk.CTkLabel(box, text=lab, text_color=PAL["sub"], font=ctk.CTkFont(size=10)).pack()
            nav = ctk.CTkFrame(box, fg_color="transparent")
            nav.pack(pady=(0, 6))
            ctk.CTkButton(nav, text="‹", width=28, height=22, fg_color=THEME["btn_bg"], command=lambda t=c["text"]: self._cycle(t, -1)).pack(side="left", padx=2)
            ctk.CTkLabel(nav, text=f"{i + 1}/{len(vs)}", font=ctk.CTkFont(size=10)).pack(side="left", padx=4)
            ctk.CTkButton(nav, text="›", width=28, height=22, fg_color=THEME["btn_bg"], command=lambda t=c["text"]: self._cycle(t, 1)).pack(side="left", padx=2)

    def _cycle(self, text, d):
        self.voice_idx[text] = self.voice_idx.get(text, 0) + d
        self._render_capo_and_diagrams()


class MetronomeWindow(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Metrónomo y cuenta atrás")
        self.geometry("380x360")
        self.resizable(False, False)
        self.met = Metronome(app.engine.output_device_index)
        self._taps = []
        self.bpm_lbl = ctk.CTkLabel(self, text="100 BPM", font=ctk.CTkFont(size=26, weight="bold"))
        self.bpm_lbl.pack(pady=(14, 0))
        self.bpm_sl = ctk.CTkSlider(self, from_=30, to=240, number_of_steps=210, command=self._set_bpm)
        self.bpm_sl.set(100)
        self.bpm_sl.pack(fill="x", padx=24, pady=6)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(pady=2)
        ctk.CTkButton(row, text="Tap", width=60, fg_color=THEME["btn_bg"], command=self._tap).pack(side="left", padx=3)
        ctk.CTkButton(row, text="BPM de la pista", width=120, fg_color=THEME["btn_bg"], command=self._track_bpm).pack(side="left", padx=3)
        self.beats_menu = ctk.CTkOptionMenu(row, values=["2", "3", "4", "6"], width=56, fg_color=THEME["btn_bg"],
                                            command=lambda v: setattr(self.met, "beats", int(v)))
        self.beats_menu.set("4")
        self.beats_menu.pack(side="left", padx=3)
        ctk.CTkLabel(self, text="Volumen del click").pack(pady=(10, 0))
        vs = ctk.CTkSlider(self, from_=0, to=1, command=lambda v: setattr(self.met, "vol", float(v)))
        vs.set(0.5)
        vs.pack(fill="x", padx=24)
        self.go_btn = ctk.CTkButton(self, text="▶ Iniciar metrónomo", command=self._toggle)
        self.go_btn.pack(pady=12)
        ctk.CTkButton(self, text="Cuenta de 4 y reproducir (desde A si hay bucle)", fg_color=THEME["btn_bg"], command=self._count_in).pack(pady=2)
        self.info = ctk.CTkLabel(self, text="", text_color=PAL["sub"], font=ctk.CTkFont(size=11), wraplength=330)
        self.info.pack(pady=8)
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _set_bpm(self, v):
        self.met.bpm = float(v)
        self.bpm_lbl.configure(text=f"{float(v):.0f} BPM")

    def _tap(self):
        now = time.time()
        self._taps = [t for t in self._taps if now - t < 2.5] + [now]
        if len(self._taps) >= 3:
            d = np.diff(self._taps)
            self.bpm_sl.set(float(np.clip(60.0 / d.mean(), 30, 240)))
            self._set_bpm(self.bpm_sl.get())

    def _track_bpm(self):
        tgt = self.app._analysis_target("Metrónomo")
        if not tgt:
            return
        fp, s0, s1, _t = tgt
        self.info.configure(text="Analizando el tempo de la pista…")

        def work():
            try:
                r = cached_analysis("bpm", fp, s0, s1, lambda: analyze_bpm_key(fp, s0, s1))
                self.after(0, lambda: (self.bpm_sl.set(float(np.clip(r["bpm"], 30, 240))), self._set_bpm(self.bpm_sl.get()),
                                       self.info.configure(text="Estimación automática: ajústala de oído (a veces sale el doble o la mitad).")))
            except Exception as e:
                self.after(0, lambda: self.info.configure(text=f"No se pudo analizar: {e}"))
        threading.Thread(target=work, daemon=True).start()

    def _toggle(self):
        if self.met.stream is None:
            try:
                self.met.start()
            except Exception as e:
                return self.info.configure(text=f"No se pudo abrir la salida: {e} (¿modo exclusivo activo?)")
            self.go_btn.configure(text="■ Detener metrónomo")
        else:
            self.met.stop()
            self.go_btn.configure(text="▶ Iniciar metrónomo")

    def _count_in(self):
        eng = self.app.engine
        if self.met.stream is not None:
            self._toggle()
        was_playing = eng.is_playing and not eng.is_paused
        if was_playing:
            eng.pause_resume()
        a = self.app.ab_a if (self.app.ab_a is not None and self.app.ab_on) else None
        try:
            self.met.beats = 4
            self.met.start()
        except Exception as e:
            return self.info.configure(text=f"No se pudo abrir la salida: {e}")

        def poll():
            if self.met.beats_played < 4:
                self.after(15, poll)
                return
            self.met.stop()
            if a is not None:
                eng.seek(a)
            if eng.current_track and (eng.is_paused or not eng.is_playing):
                if eng.is_paused:
                    eng.pause_resume()
        self.info.configure(text="Cuenta: 1 · 2 · 3 · 4 …")
        self.after(15, poll)

    def _close(self):
        self.met.stop()
        self.destroy()


class WaveZoomWindow(ctk.CTkToplevel):
    """Forma de onda con zoom que sigue al cursor (picos cada 10 ms). Clic = saltar; muestra el bucle A-B."""
    PPS = 100  # picos por segundo

    def __init__(self, app, fp: str, seg_start: float, seg_end: Optional[float], title: str):
        super().__init__(app)
        self.app = app
        self.title(f"Forma de onda — {title}")
        self.geometry("900x230")
        self.peaks = None
        self.win_sec = 15.0
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(8, 2))
        ctk.CTkLabel(bar, text="Zoom:").pack(side="left")
        self.zoom_menu = ctk.CTkOptionMenu(bar, values=["4 s", "8 s", "15 s", "30 s", "60 s", "120 s"], width=80, height=26,
                                           command=lambda v: setattr(self, "win_sec", float(v.split()[0])))
        self.zoom_menu.set("15 s")
        self.zoom_menu.pack(side="left", padx=6)
        self.info = ctk.CTkLabel(bar, text="Calculando…", text_color=PAL["dim"])
        self.info.pack(side="left", padx=10)
        self.cv = tk.Canvas(self, bg="#0b0d10", highlightthickness=0, cursor="hand2")
        self.cv.pack(fill="both", expand=True, padx=10, pady=(2, 10))
        self.cv.bind("<Button-1>", self._click)
        self.cv.bind("<MouseWheel>", self._wheel)
        threading.Thread(target=self._compute, args=(fp, seg_start, seg_end), daemon=True).start()
        self.after(80, self._tick)

    def _compute(self, fp, s0, s1):
        import base64
        ckey, csig = f"peaks:{fp}:{s0}:{s1}", _file_sig(fp)
        hit = cache_lookup(ckey, csig)
        if hit:
            try:
                self.peaks = np.frombuffer(base64.b64decode(hit), dtype=np.float16).astype(np.float32)
                return
            except Exception:
                pass
        try:
            with sf.SoundFile(fp) as f:
                sr = f.samplerate
                a = int(s0 * sr)
                b = min(len(f), int(s1 * sr)) if s1 else len(f)
                f.seek(a)
                step = max(1, sr // self.PPS)
                out, left = [], b - a
                while left > 0:
                    n = min(left, step * 200)
                    x = f.read(n, dtype="float32", always_2d=True)
                    if x.shape[0] == 0:
                        break
                    left -= x.shape[0]
                    m = np.abs(x).max(axis=1)
                    k = (len(m) // step) * step
                    if k:
                        out.append(m[:k].reshape(-1, step).max(axis=1))
                    if len(m) > k:
                        out.append(np.array([m[k:].max()], dtype=np.float32))
                    if left > 0 and x.shape[0] < n:
                        break
            pk = np.concatenate(out) if out else np.zeros(1, dtype=np.float32)
            top = float(np.percentile(pk, 99.5)) or 1.0
            self.peaks = np.minimum(1.0, pk / top)
            cache_store(ckey, csig, base64.b64encode(self.peaks.astype(np.float16).tobytes()).decode("ascii"))
        except Exception as e:
            self.peaks = np.zeros(1, dtype=np.float32)
            self.after(0, lambda: self.info.configure(text=f"Error: {e}"))

    def _pos(self):
        e = self.app.engine
        return e.get_position() if e.current_track and not e.is_stream_mode else 0.0

    def _t0(self, w):
        return self._pos() - self.win_sec / 2.0

    def _click(self, ev):
        e = self.app.engine
        if not e.current_track or e.is_stream_mode:
            return
        w = max(1, self.cv.winfo_width())
        e.seek(max(0.0, self._t0(w) + ev.x / w * self.win_sec))

    def _wheel(self, ev):
        vals = [4, 8, 15, 30, 60, 120]
        i = min(range(len(vals)), key=lambda k: abs(vals[k] - self.win_sec))
        i = max(0, min(len(vals) - 1, i + (1 if ev.delta < 0 else -1)))
        self.win_sec = float(vals[i])
        self.zoom_menu.set(f"{vals[i]} s")

    def _tick(self):
        if not self.winfo_exists():
            return
        try:
            self._draw()
        finally:
            self.after(60, self._tick)

    def _draw(self):
        cv = self.cv
        w, h = cv.winfo_width(), cv.winfo_height()
        cv.delete("all")
        if self.peaks is None or w < 20:
            return
        self.info.configure(text="")
        pk = self.peaks
        t0 = self._t0(w)
        pos = self._pos()
        mid = h / 2.0
        a, b = self.app.ab_a, self.app.ab_b
        if a is not None:
            xa = (a - t0) / self.win_sec * w
            xb = (b - t0) / self.win_sec * w if b is not None else xa
            cv.create_rectangle(max(0, xa), 0, min(w, xb), h, fill="#1c2a44", outline="")
            cv.create_line(xa, 0, xa, h, fill="#4da3ff")
            if b is not None:
                cv.create_line(xb, 0, xb, h, fill="#4da3ff")
        # un píxel = un grupo de picos
        xs = np.arange(0, w, 2)
        idx0 = ((t0 + xs / w * self.win_sec) * self.PPS).astype(int)
        idx1 = ((t0 + (xs + 2) / w * self.win_sec) * self.PPS).astype(int) + 1
        for x, i0, i1 in zip(xs, idx0, idx1):
            if i1 <= 0 or i0 >= len(pk):
                continue
            v = float(pk[max(0, i0):min(len(pk), i1)].max())
            bh = max(1.0, v * (h - 10))
            t = t0 + x / w * self.win_sec
            cv.create_line(x, mid - bh / 2, x, mid + bh / 2, fill="#38bdf8" if t <= pos else "#4b5563", width=2)
        # marcas de segundos
        step = 1 if self.win_sec <= 15 else (5 if self.win_sec <= 60 else 10)
        t = math.ceil(t0 / step) * step
        while t < t0 + self.win_sec:
            x = (t - t0) / self.win_sec * w
            if t >= 0:
                cv.create_line(x, h - 8, x, h, fill="#6b7280")
                cv.create_text(x + 2, h - 14, text=f"{int(t // 60)}:{int(t % 60):02d}", fill="#6b7280", anchor="w", font=("Menlo", 8))
            t += step
        cv.create_line(w / 2, 0, w / 2, h, fill="#ffffff", width=2)


class ParametricEQWindow(ctk.CTkToplevel):
    """EQ paramétrico de 6 bandas (pico / shelf grave / shelf agudo) en cascada con el EQ de 10 bandas."""
    TYPES = ["Pico", "Shelf grave", "Shelf agudo"]

    def __init__(self, master, eq: TenBandEQ, on_state_change=None):
        super().__init__(master)
        self.title("EQ paramétrico — 6 bandas")
        self.geometry("720x400")
        self.resizable(False, False)
        self.eq = eq
        self.cb = on_state_change
        self.rows = []
        top = ctk.CTkFrame(self, fg_color=PAL["row"], corner_radius=0)
        top.pack(fill="x")
        self.sw = ctk.CTkSwitch(top, text="Activar EQ (comparte interruptor con el de 10 bandas)", text_color=PAL["txt"], command=self._toggle)
        if eq.enabled:
            self.sw.select()
        self.sw.pack(side="left", padx=16, pady=12)
        ctk.CTkButton(top, text="Restablecer", width=90, height=28, fg_color=THEME["btn_bg"], text_color=PAL["txt"], command=self._reset).pack(side="right", padx=16)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14, pady=8)
        hdr = ctk.CTkFrame(body, fg_color="transparent")
        hdr.pack(fill="x")
        for txt, wd in (("Tipo", 110), ("Frecuencia", 190), ("Ganancia", 190), ("Q", 150)):
            ctk.CTkLabel(hdr, text=txt, width=wd, anchor="w", text_color=PAL["dim"], font=ctk.CTkFont(size=11)).pack(side="left", padx=4)
        for k in range(eq.N_PEQ):
            b = eq.peq[k]
            row = ctk.CTkFrame(body, fg_color=PAL["row"], corner_radius=6)
            row.pack(fill="x", pady=3)
            tm = ctk.CTkOptionMenu(row, values=self.TYPES, width=104, height=26, fg_color=THEME["btn_bg"], text_color=PAL["txt"], button_color=THEME["btn_hover"], dropdown_text_color=PAL["txt"], dropdown_fg_color=PAL["row"], command=lambda v, i=k: self._chg(i))
            tm.set(b["type"])
            tm.pack(side="left", padx=6, pady=6)
            fl = ctk.CTkLabel(row, text="", width=58, anchor="e", font=ctk.CTkFont(size=11))
            fsl = ctk.CTkSlider(row, from_=math.log10(20), to=math.log10(20000), width=120, command=lambda v, i=k: self._chg(i))
            fsl.set(math.log10(max(20.0, b["f"])))
            fsl.pack(side="left", padx=(6, 0)); fl.pack(side="left")
            gl = ctk.CTkLabel(row, text="", width=52, anchor="e", font=ctk.CTkFont(size=11))
            gsl = ctk.CTkSlider(row, from_=-12, to=12, width=120, command=lambda v, i=k: self._chg(i))
            gsl.set(b["gain"])
            gsl.pack(side="left", padx=(14, 0)); gl.pack(side="left")
            ql = ctk.CTkLabel(row, text="", width=40, anchor="e", font=ctk.CTkFont(size=11))
            qsl = ctk.CTkSlider(row, from_=math.log10(0.2), to=math.log10(10), width=90, command=lambda v, i=k: self._chg(i))
            qsl.set(math.log10(max(0.2, b["q"])))
            qsl.pack(side="left", padx=(14, 0)); ql.pack(side="left")
            self.rows.append((tm, fsl, gsl, qsl, fl, gl, ql))
        self._chg(None)

    def _chg(self, _i):
        bands = []
        for tm, fsl, gsl, qsl, fl, gl, ql in self.rows:
            f, g, q = 10 ** fsl.get(), round(gsl.get() * 2) / 2.0, 10 ** qsl.get()
            fl.configure(text=f"{f:.0f} Hz" if f < 1000 else f"{f / 1000:.1f} kHz")
            gl.configure(text=f"{g:+.1f} dB")
            ql.configure(text=f"{q:.1f}")
            bands.append({"type": tm.get(), "f": f, "gain": g, "q": q})
        self.eq.set_peq(bands)
        try:
            import json as _json
            save_setting("peq_bands", _json.dumps(bands))
        except Exception:
            pass
        if self.cb:
            self.cb()

    def _toggle(self):
        self.eq.enabled = bool(self.sw.get())
        if self.cb:
            self.cb()

    def _reset(self):
        for tm, fsl, gsl, qsl, *_ in self.rows:
            gsl.set(0)
        self._chg(None)


def SA_split(title: str) -> str:
    """Título base sin «(Deluxe Edition)», «(Remastered)», etc., para buscar en MusicBrainz."""
    try:
        return split_edition(title)[0]
    except Exception:
        return title


class ShowcaseWindow(ctk.CTkToplevel):
    """Vitrina del álbum: funda en 3D, disco, contraportada y librito. Usa imágenes de la carpeta si existen
    (back/cd/spine/booklet…) y genera las que faltan; nada se escribe en las carpetas de música."""
    VIEWS = ("Funda 3D", "Disco", "Contraportada", "Librito", "Extras")

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Vitrina del álbum")
        self.geometry("920x700")
        self.minsize(560, 460)
        self._view = "Funda 3D"
        self._aid = None
        self._cover = None
        self._art = {}
        self._tracks = []
        self._meta = ("", "", "")
        self._page = 0
        self._angle = 0.0
        self._spin = True
        self._vinyl = False
        self._cache = {}
        self._tkimg = None
        self._resize_job = None
        self._busy_online = False
        self._dl_aid, self._dl_text = None, ""  # progreso de la descarga en curso
        bg = app.skin["col2_bg"]
        self.configure(fg_color=bg)
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 4))
        self._btns = {}
        for v in self.VIEWS:
            b = ctk.CTkButton(top, text=v, width=96, height=28, corner_radius=14, font=ctk.CTkFont(size=12, weight="bold"),
                              fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"], command=lambda x=v: self.set_view(x))
            b.pack(side="left", padx=3)
            self._btns[v] = b
        self.opt_btn = ctk.CTkButton(top, text="", width=110, height=28, corner_radius=14, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"], command=self._opt)
        self.opt_btn.pack(side="right", padx=3)
        self._dtype = "auto"  # tipo de disco generado: auto / cd / vinilo
        self.type_btn = ctk.CTkButton(top, text="Disco: auto", width=96, height=28, corner_radius=14, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"], command=self._cycle_type)
        self.type_btn.pack(side="right", padx=3)
        self.online_btn = ctk.CTkButton(top, text="☁ Buscar online", width=118, height=28, corner_radius=14, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"], command=self._online)
        self.online_btn.pack(side="right", padx=3)
        self.cv = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.cv.pack(fill="both", expand=True, padx=8, pady=4)
        self.info = ctk.CTkLabel(self, text="", text_color=PAL["sub"], font=ctk.CTkFont(size=11))
        self.info.pack(fill="x", padx=14, pady=(0, 8))
        self.bind("<Configure>", self._on_cfg)
        self.bind("<Left>", lambda e: self._turn(-1))
        self.bind("<Right>", lambda e: self._turn(1))
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._alive = True
        self.after(30, self._tick)
        self.after(50, self.set_view, "Funda 3D")

    def _close(self):
        self._alive = False
        self.destroy()

    def _on_cfg(self, e):
        if e.widget is self:
            if self._resize_job:
                self.after_cancel(self._resize_job)
            self._resize_job = self.after(160, self._render)

    def _load_album(self):
        aid = self.app.selected_album_id
        if aid == self._aid:
            return
        self._aid, self._cache, self._page = aid, {}, 0
        self._cover, self._art, self._tracks = None, {}, []
        if not aid:
            return
        conn = get_db()
        row = conn.execute("SELECT title, artist, year, cover_path, folder_path FROM albums WHERE id = ?", (aid,)).fetchone()
        conn.close()
        if not row:
            return
        self._meta = (row["title"] or "", row["artist"] or "", str(row["year"] or ""))
        self._folder = row["folder_path"]
        try:
            self._tracks = self.app._album_tracks_db(aid)
        except Exception:
            self._tracks = []
        cp = row["cover_path"]
        try:
            if cp and os.path.exists(cp):
                self._cover = Image.open(cp).convert("RGB")
        except Exception:
            self._cover = None
        try:
            self._art = SA.find_album_art(row["folder_path"], extra_dir=self._art_cache_dir())
        except Exception:
            self._art = {}
        if self._cover is None:  # sin carátula local: usa la «front» descargada si existe
            fr = next((x for x in self._art.get("extras", []) if os.path.basename(x).startswith("front-")), None)
            self._cover = self._img(fr) or Image.new("RGB", (600, 600), (40, 40, 46))
        self._vinyl = False

    def _img(self, path):
        try:
            if path and os.path.exists(path):
                return Image.open(path).convert("RGB")
        except Exception:
            pass
        return None

    def set_view(self, v):
        self._view = v
        for n, b in self._btns.items():
            on = (n == v)
            b.configure(fg_color=self.app.skin["accent"] if on else THEME["btn_bg"], text_color="#ffffff" if on else PAL["txt"])
        self.opt_btn.configure(text={"Disco": "Girar: sí", "Librito": "‹  ›", "Extras": "‹  ›"}.get(v, ""), state="normal" if v in ("Disco", "Librito", "Extras") else "disabled")
        if v == "Disco":
            self.opt_btn.configure(text="Girar: sí" if self._spin else "Girar: no")
        self._render()

    def _opt(self):
        if self._view == "Disco":
            self._spin = not self._spin
            self.opt_btn.configure(text="Girar: sí" if self._spin else "Girar: no")
        elif self._view in ("Librito", "Extras"):
            self._turn(1)

    def _is_vinyl(self):
        if self._dtype != "auto":
            return self._dtype == "vinilo"
        txt = " ".join([self._meta[0], str(getattr(self, "_folder", "") or "")]).lower()
        return bool(re.search(r"vinyl|vinilo|\blp\b|\b33\s*rpm|\bvinyl\s*rip|\b24[-_ ]?(?:bit)?[-_ ]?(?:96|192).*(?:vinyl|lp)", txt))

    def _cycle_type(self):
        order = ["auto", "cd", "vinilo"]
        self._dtype = order[(order.index(self._dtype) + 1) % 3]
        self.type_btn.configure(text={"auto": "Disco: auto", "cd": "Disco: CD", "vinilo": "Disco: vinilo"}[self._dtype])
        self._cache = {k: v for k, v in self._cache.items() if k[0] != "disc"}
        self._render()

    def _art_cache_dir(self):
        return str(BASE_DIR / "art_cache" / str(self._aid))

    def _online(self):
        """Descarga OPCIONAL de contraportada/disco/lomo/librito (MusicBrainz + Cover Art Archive) a la caché local de la app."""
        if not self._aid or self._busy_online:
            return
        if get_setting("online_art_ok", "0") != "1":
            if not messagebox.askyesno("Recursos online (opcional)",
                                       "Rockola puede buscar en internet la contraportada, el disco y el librito de este álbum.\n\n"
                                       "• Sitios: musicbrainz.org y coverartarchive.org (gratis, sin cuenta).\n"
                                       "• Solo se envía el título y el artista del álbum.\n"
                                       "• Las imágenes se guardan en la caché de la app, no en tus carpetas de música.\n"
                                       "• Solo ocurre cuando pulsas este botón.\n\n¿Permitirlo?", parent=self):
                return
            save_setting("online_art_ok", "1")
        title, artist = self._meta[0], self._meta[1]
        if (not artist.strip() or "desconocido" in artist.lower()) and re.search(r"\s[–-]\s", title):  # «Artista – Álbum» en el título
            artist, title = [x.strip() for x in re.split(r"\s[–-]\s", title, maxsplit=1)]
        title = SA_split(title)
        dest = self._art_cache_dir()
        self._busy_online = True
        self.online_btn.configure(text="Buscando…", state="disabled")
        self._dl_aid = self._aid
        self._dl_text = I18N.tr("Consultando MusicBrainz y Cover Art Archive… (puede tardar unos segundos)")
        self.info.configure(text=self._dl_text)

        def progress(i, total):
            def show():
                if self._alive and self._busy_online:
                    self._dl_text = I18N.tr("Descargando imágenes…") + f" {i}/{total}"
                    self.online_btn.configure(text=f"{i}/{total}")
                    if self._aid == self._dl_aid:
                        self.info.configure(text=self._dl_text)
            self.app.after(0, show)

        def work():
            res = SA.fetch_online_art(title, artist, dest, prefer_vinyl=self._is_vinyl(), progress=progress,
                                      on_image=lambda _n: self.app.after(0, self._reload_art))
            def done():
                self._busy_online = False
                if not self._alive:
                    return
                self.online_btn.configure(text="☁ Buscar online", state="normal")
                self._aid = None  # fuerza recargar las imágenes
                self._render()
                self.info.configure(text=res[1])
            self.app.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    def _turn(self, d):
        key = "booklet" if self._view == "Librito" else "extras"
        if self._view in ("Librito", "Extras") and self._art.get(key):
            self._page = (self._page + d) % len(self._art[key])
            self._render()

    def _show(self, img, note):
        self._tkimg = ImageTk.PhotoImage(img)
        self.cv.delete("all")
        self.cv.create_image(self.cv.winfo_width() // 2, self.cv.winfo_height() // 2, image=self._tkimg)
        self._set_info(note)

    def _set_info(self, note):
        if self._busy_online and self._aid == self._dl_aid:
            note = f"{self._dl_text}  ·  {note}" if note else self._dl_text
        self.info.configure(text=note)

    def _reload_art(self):
        """Llegó una imagen: se relee el arte del álbum sin perder la vista ni la página."""
        if not self._alive or self._aid != self._dl_aid:
            return
        try:
            self._art = SA.find_album_art(self._folder, extra_dir=self._art_cache_dir())
        except Exception:
            return
        self._cache = {}
        self._render()

    def _render(self, spin_only=False):
        self._resize_job = None
        self._load_album()
        W, H = max(200, self.cv.winfo_width()), max(200, self.cv.winfo_height())
        if self._cover is None:
            self.cv.delete("all")
            self.cv.create_text(W // 2, H // 2, text="Selecciona un álbum en la biblioteca", fill=PAL["sub"], font=("Helvetica", 14))
            return
        title, artist, year = self._meta
        bgc = tuple(int(self.app.skin["col2_bg"][i:i + 2], 16) for i in (1, 3, 5))
        v = self._view
        if v == "Funda 3D":
            key = ("case", W, H)
            if key not in self._cache:
                sp = self._img(self._art.get("spine"))
                front = self._img(self._art.get("front")) or self._cover
                self._cache[key] = SA.render_case(front, sp, title, artist, W, H, bgc)
            self._show(self._cache[key], I18N.tr("Funda en pseudo-3D · lomo ") + I18N.tr("de tu carpeta o descargado" if self._art.get("spine") else "generado") + f" · {title}")
        elif v == "Disco":
            sz = int(min(W, H) * 0.86)
            dimg = self._img(self._art.get("disc"))
            key = ("disc", sz, int(self._angle) // 3 if self._spin else 0, self._is_vinyl())
            if key not in self._cache:
                if len(self._cache) > 160:
                    self._cache.clear()
                self._cache[key] = SA.render_disc(self._cover, dimg, sz, self._angle if self._spin else 0.0, self._is_vinyl())
            d = self._cache[key]
            base = Image.new("RGB", (W, H), bgc)
            base.paste(d, ((W - sz) // 2, (H - sz) // 2), d)
            self._show(base, ("Disco (tu carpeta o descargado)" if dimg else ("Vinilo generado con la carátula" if self._is_vinyl() else "CD generado con la carátula")) + f" · {title}")
        elif v == "Contraportada":
            key = ("back", W, H)
            if key not in self._cache:
                bk = self._img(self._art.get("back"))
                s = min(W, int(H * 0.95))
                self._cache[key] = ImageOps.contain(bk, (W - 20, H - 20)) if bk else SA.render_back(self._cover, title, artist, year, self._tracks, SA.tech_line(self._tracks), min(W - 20, 560), H - 20)
            self._show(self._cache[key], "Contraportada (tu carpeta o descargada)" if self._art.get("back") else "Contraportada generada con la lista de pistas")
        else:
            extras = (v == "Extras")
            pages = self._art.get("extras" if extras else "booklet") or []
            if not pages:
                self.cv.delete("all")
                self.cv.create_text(W // 2, H // 2, justify="center", fill=PAL["sub"], font=("Helvetica", 13),
                                    text="Aún no hay extras. Pulsa «☁ Buscar online» para traer bandejas, discos extra, láminas y más." if extras else "Este álbum no tiene librito.\nGuarda sus páginas (JPG/PNG) en una subcarpeta «booklet» o «scans»\ndel álbum, o con nombres como booklet-01.jpg.")
                self._set_info("")
                return
            key = ("page", v, self._page, W, H)
            if key not in self._cache:
                im = self._img(pages[self._page])
                self._cache[key] = ImageOps.contain(im, (W - 20, H - 20)) if im else Image.new("RGB", (W, H), bgc)
            self._show(self._cache[key], (f"Extra {self._page + 1} de {len(pages)} · {os.path.basename(pages[self._page])} · ← → para pasar" if extras else f"Página {self._page + 1} de {len(pages)} · ← → para pasar"))

    def _tick(self):
        if not self._alive:
            return
        try:
            if self.app.selected_album_id != self._aid:
                self._render()
            elif self._view == "Disco" and self._spin and self.app.engine.is_playing and not self.app.engine.is_paused:
                self._angle = (self._angle + 3.0) % 360.0
                self._render()
        except Exception:
            pass
        self.after(60, self._tick)


class EqualizerWindow(ctk.CTkToplevel):
    PRESETS = {
        "Plano (Bit-Perfect)": [0.0] * 10,
        "Calidez Analógica (Válvulas)": [4.0, 3.0, 1.5, 0.5, -0.5, -0.5, 0.5, 1.5, 2.5, 3.0],
        "Acústico & Voces": [-1.5, -0.5, 0.5, 1.5, 2.5, 3.0, 2.5, 1.5, 1.0, 0.5],
        "Graves Profundos": [6.0, 4.5, 2.5, 0.5, 0.0, 0.0, 0.5, 1.0, 1.5, 2.0],
        "Rock / Jazz Club": [3.5, 2.5, 1.0, -0.5, -1.0, 0.0, 1.5, 2.5, 3.5, 3.0],
        "Brillo Audiófilo": [1.0, 0.5, 0.0, 0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 4.5]
    }

    def __init__(self, master, eq_engine: TenBandEQ, on_state_change=None):
        super().__init__(master)
        self.title("Consola DSP — EQ 10 Bandas, Crossfeed Binaural y Balance")
        self.geometry("700x430")
        self.resizable(False, False)
        self.eq = eq_engine
        self.on_state_change = on_state_change
        self.sliders = []
        self.val_labels = []

        top = ctk.CTkFrame(self, fg_color=PAL["row"], corner_radius=0)
        top.pack(fill="x")

        self.active_switch = ctk.CTkSwitch(top, text="Activar EQ 10B", text_color=PAL["txt"], command=self._toggle_eq)
        if self.eq.enabled:
            self.active_switch.select()
        self.active_switch.pack(side="left", padx=16, pady=12)

        ctk.CTkButton(top, text="Paramétrico…", width=95, height=28, fg_color=THEME["btn_bg"], text_color=PAL["txt"], command=lambda: master.open_peq()).pack(side="left", padx=4)
        ctk.CTkButton(top, text="Resetear Todo", width=95, height=28, fg_color=THEME["btn_bg"], text_color=PAL["txt"], command=self._reset_all_dsp).pack(side="left", padx=4)

        self.preset_var = ctk.StringVar(value="Plano (Bit-Perfect)")
        preset_menu = ctk.CTkOptionMenu(
            top,
            values=list(self.PRESETS.keys()),
            variable=self.preset_var,
            command=self._apply_preset,
            width=215,
            fg_color=THEME["btn_bg"], text_color=PAL["txt"], button_color=THEME["btn_hover"], dropdown_text_color=PAL["txt"], dropdown_fg_color=PAL["row"]
        )
        preset_menu.pack(side="right", padx=16, pady=12)

        bands_frame = ctk.CTkFrame(self, fg_color=PAL["well"])
        bands_frame.pack(fill="both", expand=True, padx=14, pady=(10, 6))

        labels = ["Pre", "31", "63", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"]
        for i, lbl in enumerate(labels):
            col = ctk.CTkFrame(bands_frame, fg_color=PAL["row"] if i == 0 else "transparent", corner_radius=6)
            col.pack(side="left", fill="both", expand=True, padx=2)

            init_val = self.eq.preamp_db if i == 0 else self.eq.gains_db[i - 1]
            val_lbl = ctk.CTkLabel(col, text=f"{init_val:+.1f}", font=ctk.CTkFont(size=10), text_color=PAL["head"] if i == 0 else getattr(master, "skin", {}).get("accent", "#60a5fa"))
            val_lbl.pack(pady=(6, 2))
            self.val_labels.append(val_lbl)

            sl = ctk.CTkSlider(
                col,
                from_=-12.0,
                to=12.0,
                orientation="vertical",
                height=165,
                command=lambda v, idx=i: self._on_slider(idx, float(v))
            )
            sl.set(init_val)
            sl.pack(pady=4)
            self.sliders.append(sl)

            ctk.CTkLabel(col, text=lbl, font=ctk.CTkFont(size=11, weight="bold"), text_color=PAL["txt"]).pack(pady=(4, 6))

        binaural_box = ctk.CTkFrame(self, fg_color=PAL["row"], corner_radius=8)
        binaural_box.pack(fill="x", padx=14, pady=(4, 12))

        self.cf_switch = ctk.CTkSwitch(binaural_box, text="Crossfeed Binaural (Audífonos)", text_color=PAL["txt"], command=self._toggle_cf)
        if self.eq.crossfeed_enabled:
            self.cf_switch.select()
        self.cf_switch.pack(side="left", padx=14, pady=12)

        self.cf_slider = ctk.CTkSlider(binaural_box, from_=0.10, to=0.60, width=130, command=self._on_cf_level)
        self.cf_slider.set(self.eq.crossfeed_level)
        self.cf_slider.pack(side="left", padx=6)

        ctk.CTkLabel(binaural_box, text="Balance L/R:", font=ctk.CTkFont(size=11, weight="bold"), text_color=PAL["sub"]).pack(side="left", padx=(18, 6))
        self.bal_slider = ctk.CTkSlider(binaural_box, from_=-1.0, to=1.0, width=130, command=self._on_balance)
        self.bal_slider.set(self.eq.balance_lr)
        self.bal_slider.pack(side="left", padx=6)

        self.bal_lbl = ctk.CTkLabel(binaural_box, text=f"{self.eq.balance_lr:+.2f}", font=ctk.CTkFont(family="Menlo", size=11), width=42)
        self.bal_lbl.pack(side="left", padx=(4, 10))

    def _toggle_cf(self):
        self.eq.crossfeed_enabled = bool(self.cf_switch.get())
        if self.on_state_change:
            self.on_state_change()

    def _on_cf_level(self, val: float):
        self.eq.crossfeed_level = float(val)
        if not self.eq.crossfeed_enabled:
            self.eq.crossfeed_enabled = True
            self.cf_switch.select()
        if self.on_state_change:
            self.on_state_change()

    def _on_balance(self, val: float):
        v = 0.0 if abs(val) < 0.04 else float(val)
        self.eq.balance_lr = v
        self.bal_lbl.configure(text=f"{v:+.2f}")
        if self.on_state_change:
            self.on_state_change()

    def _reset_all_dsp(self):
        self._apply_preset("Plano (Bit-Perfect)")
        self.eq.crossfeed_enabled = False
        self.cf_switch.deselect()
        self.eq.balance_lr = 0.0
        self.bal_slider.set(0.0)
        self.bal_lbl.configure(text="+0.00")
        if self.on_state_change:
            self.on_state_change()

    def _toggle_eq(self):
        self.eq.enabled = bool(self.active_switch.get())
        if self.on_state_change:
            self.on_state_change()

    def _on_slider(self, idx: int, val: float):
        if not self.eq.enabled:
            self.eq.enabled = True
            self.active_switch.select()
            if self.on_state_change:
                self.on_state_change()

        self.val_labels[idx].configure(text=f"{val:+.1f}")
        if idx == 0:
            self.eq.set_gains(self.eq.gains_db, preamp_db=val)
        else:
            gains = list(self.eq.gains_db)
            gains[idx - 1] = val
            self.eq.set_gains(gains)

    def _apply_preset(self, choice: str):
        gains = self.PRESETS[choice]
        is_flat = (choice == "Plano (Bit-Perfect)")
        self.eq.enabled = not is_flat
        if self.eq.enabled:
            self.active_switch.select()
        else:
            self.active_switch.deselect()

        self.eq.set_gains(gains, preamp_db=0.0)
        self.sliders[0].set(0.0)
        self.val_labels[0].configure(text="+0.0")
        for i, g in enumerate(gains):
            self.sliders[i + 1].set(g)
            self.val_labels[i + 1].configure(text=f"{g:+.1f}")
        if self.on_state_change:
            self.on_state_change()


class EditAlbumDialog(ctk.CTkToplevel):
    def __init__(self, master, alb_data: dict, on_saved):
        super().__init__(master)
        self.title("Editar Metadatos del Álbum")
        self.geometry("430x290")
        self.resizable(False, False)
        self.alb_id = alb_data["id"]
        self.on_saved = on_saved

        pad = {"padx": 20, "pady": (10, 2)}
        ctk.CTkLabel(self, text="Artista del Álbum:", anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(fill="x", **pad)
        self.artist_ent = ctk.CTkEntry(self)
        self.artist_ent.insert(0, alb_data["artist"] or "")
        self.artist_ent.pack(fill="x", padx=20)

        ctk.CTkLabel(self, text="Título del Álbum:", anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(fill="x", **pad)
        self.title_ent = ctk.CTkEntry(self)
        self.title_ent.insert(0, alb_data["title"] or "")
        self.title_ent.pack(fill="x", padx=20)

        ctk.CTkLabel(self, text="Año:", anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(fill="x", **pad)
        self.year_ent = ctk.CTkEntry(self, width=100)
        self.year_ent.insert(0, alb_data["year"] or "")
        self.year_ent.pack(anchor="w", padx=20)

        ctk.CTkButton(self, text="Guardar Cambios", fg_color="#2563eb", command=self._save).pack(pady=20)

    def _save(self):
        new_artist = self.artist_ent.get().strip() or "Artista Desconocido"
        new_title = self.title_ent.get().strip() or "Álbum Sin Título"
        new_year = self.year_ent.get().strip()[:4]

        conn = get_db()
        conn.execute("UPDATE albums SET artist = ?, title = ?, year = ? WHERE id = ?", (new_artist, new_title, new_year, self.alb_id))
        conn.execute("UPDATE tracks SET artist = ? WHERE album_id = ?", (new_artist, self.alb_id))
        conn.commit()
        conn.close()
        self.on_saved()
        self.destroy()


# Ayudas al pasar el ratón (Ajustes y Herramientas)
SETTINGS_TIPS = {
    'Skin': 'Cambia los colores y la textura de toda la app.',
    'Tamaño': 'Agranda el disco y la barra de reproducción.',
    'Estilo de reproductor': 'Cómo se dibuja lo que suena: vinilo, carátula fija o cassette.',
    'Barra de tiempo': 'Onda de la canción o una línea sutil. Las columnas del espectro se ven siempre.',
    'Vúmetros': 'Medidores de nivel con aguja o con barras LED.',
    'Vista de álbumes': 'Cómo se muestra la biblioteca: lista, compacta, detallada o cuadrícula.',
    'Personalizar accesos directos…': 'Elige los botones que aparecen bajo lo que suena.',
    'Crossfeed (auriculares)': 'Mezcla un poco los canales para escuchar con auriculares. Altera la señal.',
    'ReplayGain (cicla pista / álbum)': 'Iguala el volumen entre pistas o entre álbumes. Altera la señal.',
    'Dither TPDF': 'Ruido mínimo que evita distorsión cuando el volumen o el DSP cambian la señal.',
    'Modo exclusivo (Hog Mode)': 'Reserva la salida de audio solo para Rockola.',
    'Carpeta de música…': 'Elige la carpeta donde está tu música.',
    'Re-escanear última carpeta': 'Busca archivos nuevos o modificados.',
    'Forzar re-escaneo completo': 'Vuelve a leer todos los archivos. Tarda más.',
    'Buscar carátulas faltantes': 'Busca carátula para los álbumes que no tienen.',
    'Vigilar carpeta (cada 10 min)': 'Revisa la carpeta cada 10 minutos y añade lo nuevo.',
    'Configurar IA…': 'Elige el proveedor de IA y guarda tu clave en el Llavero.',
    'Traducir letras a': 'Idioma al que se traducen las letras.',
    'Traducir letras (online, opcional)': 'Muestra la traducción bajo cada frase. Envía la letra a un servicio en internet.',
    'Idioma': 'Idioma de la interfaz. Se aplica al reiniciar.',
    'Licencia / Rockola Pro…': 'Ver o activar tu licencia.',
}
TOOL_TIPS = {
    'Sonido': 'Ecualizadores, corrección de sala, vúmetros y ruta de la señal.',
    'Músico': 'Afinador, metrónomo, acordes, tempo y bucles.',
    'Análisis del álbum': 'Comprobar la calidad del audio y consultar datos de la edición.',
    'Guía de herramientas…': 'Explica qué hace cada herramienta.',
    'Ecualizador de 10 bandas': 'Ajusta graves, medios y agudos.',
    'Ecualizador paramétrico': '6 bandas con frecuencia, ganancia y ancho libres.',
    'Convolución (corrección de sala)…': 'Carga un filtro de sala (WAV). Elígelo otra vez para quitarlo.',
    'Vúmetros grandes (VU XL)': 'Vúmetros en una ventana grande.',
    'Ruta de la señal': 'Muestra si el audio llega bit-perfect y qué lo modifica.',
    'Afinador': 'Afina tu instrumento con el micrófono.',
    'Metrónomo': 'Click con el tempo que elijas o el de la pista.',
    'Constructor armónico (acordes)': 'Tonalidad, escala, progresión y diagramas a partir de acordes.',
    'Tempo y tono': 'Cambia la velocidad o el tono por separado.',
    'Bucle A-B  (activar / desactivar)': 'Repite el tramo marcado entre A y B.',
    'Exportar bucle A-B…': 'Guarda el tramo A-B en un archivo WAV nuevo.',
    'Forma de onda con zoom': 'Onda ampliada para ubicar un punto exacto.',
    'BPM y tonalidad': 'Estima el tempo y la tonalidad de la pista.',
    'Detector de falso hi-res': 'Avisa si un archivo hi-res parece un CD reescalado.',
    'Consultar MusicBrainz': 'Sello, fecha y otras ediciones del álbum. No cambia tus archivos.',
}
TOOL_ALIASES = {
    'Motor Bit-Perfect': 'Ruta de la señal',
    'EQ paramétrico': 'Ecualizador paramétrico',
    'Convolución (corrección de sala)': 'Convolución (corrección de sala)…',
    '📊 VU XL': 'Vúmetros grandes (VU XL)',
    'MusicBrainz': 'Consultar MusicBrainz',
    'Metrónomo y cuenta atrás': 'Metrónomo',
    'Exportar bucle A-B': 'Exportar bucle A-B…',
    'Constructor armónico': 'Constructor armónico (acordes)',
}


class AudiophileApp(ctk.CTk):
    # --- after() seguro entre hilos ---
    # Llamar a Tk desde hilos de audio/escaneo mientras la ventana se mueve o cambia de monitor (bucle modal de Cocoa)
    # puede abortar la app. Las llamadas desde hilos se encolan y las ejecuta el hilo principal.
    def after(self, ms, func=None, *args):
        q = self.__dict__.get("_ui_q")
        if q is not None and threading.current_thread() is not threading.main_thread():
            q.put((ms, func, args))
            return None
        return super().after(ms, func, *args)

    def _post_ui(self, func):
        """Para callbacks NATIVOS (MediaPlayer, CoreAudio…): MacOS puede llamarlos en el hilo principal DENTRO del bucle de Tcl;
        tocar tkinter ahí deja tcl_tstate a NULL y el siguiente evento aborta la app (PyEval_RestoreThread). Solo se encola; _ui_pump lo ejecuta."""
        try:
            self._ui_q.put((0, func, ()))
        except Exception:
            pass

    def _ui_pump(self):
        if getattr(self, "_closing", False):
            return
        try:
            for _ in range(200):
                ms, func, args = self._ui_q.get_nowait()
                if func is None:
                    continue
                if ms and ms > 0:
                    super().after(ms, func, *args)
                else:
                    try:
                        func(*args)
                    except Exception as e:
                        print("ui_call error:", e)
        except queue.Empty:
            pass
        except Exception:
            pass
        super().after(25, self._ui_pump)

    def _monitor_rect(self):
        """Rectángulo (x, y, ancho, alto) del monitor donde está la ventana principal (coordenadas de Tk)."""
        try:
            from AppKit import NSScreen
            screens = list(NSScreen.screens())
            main_h = screens[0].frame().size.height
            cx = self.winfo_rootx() + self.winfo_width() // 2
            cy = self.winfo_rooty() + self.winfo_height() // 2
            for sc in screens:
                f = sc.frame()
                x, y = int(f.origin.x), int(main_h - (f.origin.y + f.size.height))
                w, h = int(f.size.width), int(f.size.height)
                if x <= cx < x + w and y <= cy < y + h:
                    return x, y, w, h
        except Exception:
            pass
        return 0, 0, self.winfo_screenwidth(), self.winfo_screenheight()

    def __init__(self):
        self._ui_q = queue.Queue()
        super().__init__()
        super().after(25, self._ui_pump)
        self.title("Rockola")
        try:
            self._win_icon = ImageTk.PhotoImage(rockola_icon(256))
            self.iconphoto(True, self._win_icon)
        except Exception:
            pass
        self.geometry("1580x950")
        self.minsize(1240, 680)

        saved_skin = get_setting("active_skin", SKIN_DEFAULT)
        self.current_skin_name = saved_skin if saved_skin in SKINS else SKIN_DEFAULT  # skins retiradas → Aurora
        self.skin = SKINS[self.current_skin_name]
        apply_palette(self.skin)

        self.engine = ProAudioEngine(
            on_track_end=self._handle_track_end,
            on_analysis_ready=lambda: self.after(0, self._on_track_telemetry_ready),
            on_gapless_advance=lambda tr: self.after(0, lambda: self._on_gapless_track_changed(tr))
        )
        try:  # bandas del EQ paramétrico guardadas (el interruptor del EQ sigue apagado al abrir)
            import json as _json
            _pb = get_setting("peq_bands", "")
            if _pb:
                self.engine.eq.set_peq(_json.loads(_pb))
        except Exception:
            pass
        self.selected_album_id: Optional[str] = None
        self.current_album_tracks: list[dict] = []
        self.play_queue: list[dict] = []
        self.queue_index: int = -1
        self.track_row_map: dict[str, dict] = {}
        self.shuffle_mode = False
        self.repeat_album = False
        self.thumb_refs = []
        self.view_mode = "list"
        self.eq_win: Optional[EqualizerWindow] = None
        self.vu_xl_win: Optional[GiantVUMeterWindow] = None
        self.mini_win: Optional[MiniPlayerWindow] = None
        self.output_devices_map = self._get_output_devices()

        self.vinyl_angle = 0.0
        self.pm_win = None
        self._auto_k = 1.0
        self._rescale_job = None
        self.player_style = get_setting("player_style", "vinilo")
        self.vu_style = get_setting("vu_style", "aguja")
        self.current_cover_pil: Optional[Image.Image] = None
        self.disc_album_id: Optional[str] = None  # álbum cuya carátula muestra el disco (el que suena; si no suena nada, el seleccionado)
        self.current_track_duration: float = 0.0
        self._ctk_thumb_cache: dict[str, ctk.CTkImage] = {}
        self._vinyl_frames_cache: list[ImageTk.PhotoImage] = []
        self._vinyl_cache_album_id: Optional[str] = None
        self._vu_state: dict = {}
        self._wave_state: dict = {}
        self.collapsed_artists: set[str] = set()
        self.sidebar_collapsed: bool = False
        self._saved_sidebar_width: int = 345

        global _APP
        _APP = self
        self._update_bar = None
        self._configure_treeview_style()
        ai_migrate_legacy_key()  # clave antigua en la base de datos → Llavero
        self._build_ui()
        self.after(150, self._fix_text_contrast)
        self.after(500, self._install_help_and_menus)
        self.bind("<Configure>", self._on_main_configure, add="+")
        self._spec_bars = SpectrumBars(self.spec_canvas, tag="spec")
        self._apply_skin_colors()
        if os.environ.get("AUDIOPHILE_START_TAB"):
            self.tabs.set(os.environ["AUDIOPHILE_START_TAB"])
        self._bind_shortcuts()
        self._build_edge_handles()
        self._setup_macos_media_keys()
        self.load_albums()
        self._refresh_history_view()
        self.after(6000, self._auto_rescan)
        self.after(600000, self._watch_tick)
        self.title(f"Rockola {APP_VERSION}")
        RU.UpdateChecker(lambda info: self._post_ui(lambda: self._show_update_bar(info))).start()   # a los 3 s, en silencio
        self.after(30, self._visual_loop)
        self.after(250, self._update_loop)

    def _setup_macos_media_keys(self):
        if not HAS_MAC_MEDIA:
            return
        try:
            cmd_center = MediaPlayer.MPRemoteCommandCenter.sharedCommandCenter()

            def _safe_cmd(action):
                def handler(_event):
                    try:
                        action()  # corre en un hilo de MediaPlayer: after() lo encola al hilo principal
                    except BaseException:
                        pass
                    try:
                        return MediaPlayer.MPRemoteCommandHandlerStatusSuccess
                    except BaseException:
                        return 0
                return handler

            on_play = _safe_cmd(lambda: self._post_ui(self.toggle_pause) if self.engine.is_paused else None)
            on_pause = _safe_cmd(lambda: self._post_ui(self.toggle_pause) if not self.engine.is_paused else None)
            on_toggle = _safe_cmd(lambda: self._post_ui(self.toggle_pause))
            on_next = _safe_cmd(lambda: self._post_ui(self.next_track))
            on_prev = _safe_cmd(lambda: self._post_ui(self.prev_track))

            cmd_center.playCommand().addTargetWithHandler_(on_play)
            cmd_center.pauseCommand().addTargetWithHandler_(on_pause)
            cmd_center.togglePlayPauseCommand().addTargetWithHandler_(on_toggle)
            cmd_center.nextTrackCommand().addTargetWithHandler_(on_next)
            cmd_center.previousTrackCommand().addTargetWithHandler_(on_prev)
        except Exception:
            pass

    def _publish_macos_now_playing(self, track: dict, cover_path: Optional[str]):
        if not HAS_MAC_MEDIA:
            return
        try:
            info_center = MediaPlayer.MPNowPlayingInfoCenter.defaultCenter()
            now_info = {
                MediaPlayer.MPMediaItemPropertyTitle: str(track.get("title", "")),
                MediaPlayer.MPMediaItemPropertyArtist: str(track.get("artist", "")),
                MediaPlayer.MPMediaItemPropertyPlaybackDuration: float(track.get("duration") or 0.0),
                MediaPlayer.MPNowPlayingInfoPropertyElapsedPlaybackTime: float(self.engine.get_position()),
                MediaPlayer.MPNowPlayingInfoPropertyPlaybackRate: 0.0 if self.engine.is_paused else 1.0
            }
            if cover_path and os.path.exists(cover_path):
                ns_img = NSImage.alloc().initWithContentsOfFile_(cover_path)
                if ns_img:
                    artwork = MediaPlayer.MPMediaItemArtwork.alloc().initWithBoundsSize_requestHandler_(
                        ns_img.size(),
                        lambda _size, img=ns_img: img
                    )
                    now_info[MediaPlayer.MPMediaItemPropertyArtwork] = artwork
            info_center.setNowPlayingInfo_(now_info)
        except Exception:
            pass

    def _on_app_close(self):
        """Cierre limpio: sin esto Tk ejecutaba callbacks de Python ya finalizado y la app abortaba (SIGABRT) al salir."""
        if getattr(self, "_closing", False):
            return
        self._closing = True
        try:
            if getattr(self, "_hog_dev", None) is not None:
                CoreAudioHog.release(self._hog_dev)
        except Exception:
            pass
        try:
            self.engine.stop()
        except Exception:
            pass
        try:
            self.engine._stop_reader()
        except Exception:
            pass
        try:
            self.withdraw()
            self.quit()
        except Exception:
            pass

    def _hide_to_dock(self):
        self.withdraw()

    def _reopen_from_dock(self):
        if getattr(self, "_closing", False):
            return
        if self.mini_win is not None and self.mini_win.winfo_exists():
            self.mini_win.lift()
            self.mini_win.focus_force()
            return
        if self.state() in ("withdrawn", "iconic"):
            self.deiconify()
        self.lift()
        self.focus_force()

    def _bind_shortcuts(self):
        # v87: la cruz roja solo oculta (la música sigue); se vuelve desde el Dock. Salir: ⌘Q o menú Rockola > Salir.
        self.protocol("WM_DELETE_WINDOW", self._hide_to_dock)
        try:
            self.createcommand("::tk::mac::Quit", self._on_app_close)
            self.createcommand("::tk::mac::ReopenApplication", self._reopen_from_dock)
        except Exception:
            pass
        self.bind("<space>", self._on_spacebar)
        self.bind("<Left>", lambda e: self._skip_relative(-10) if e.widget.winfo_class() not in ("Entry", "Text") else None)
        self.bind("<Right>", lambda e: self._skip_relative(10) if e.widget.winfo_class() not in ("Entry", "Text") else None)
        self.bind("<Command-f>", lambda _e: self.search_entry.focus_set())
        self.bind("<Command-m>", lambda _e: self.enter_mini_mode())
        _nt = lambda f: (lambda e: f() if e.widget.winfo_class() not in ("Entry", "Text") else None)
        self.bind("<bracketleft>", _nt(self.ab_set_a))
        self.bind("<bracketright>", _nt(self.ab_set_b))
        self.bind("<backslash>", _nt(self.ab_toggle))
        self.bind("<F11>", lambda _e: self.open_player_mode())
        self.bind("<Command-Shift-P>", lambda _e: self.open_player_mode())
        self.bind("<Command-Shift-V>", lambda _e: self.open_player_view())
        self.bind("<Command-comma>", lambda _e: self.tabs.set("Opciones"))
        self.bind("<Command-Shift-T>", lambda _e: self.tabs.set("Herramientas"))
        self.bind("<Command-l>", lambda _e: self.toggle_sidebar_panel())
        self.bind("<Command-Shift-L>", lambda _e: self.toggle_right_panel())
        self.bind("<Command-Shift-M>", lambda _e: self.open_minimal_view())

    # ---- Bucle A-B ----
    # ---- Tempo / tono (Rubberband) y modo práctica ----
    def _practice_step(self):
        """Al cerrar cada vuelta del bucle A-B, sube el tempo en pasos hasta el objetivo."""
        if not getattr(self, "practice_on", False) or not self.engine.stretch_enabled:
            return
        tgt = getattr(self, "practice_target", 1.0)
        new = min(tgt, self.engine.tempo + getattr(self, "practice_step", 5) / 100.0)
        if new > self.engine.tempo + 1e-6:
            try:
                self.engine.set_stretch(True, new, self.engine.pitch_semitones)
            except Exception:
                return
            self._stretch_sync_ui()

    def _stretch_sync_ui(self):
        self._update_signal_path_label()
        w = getattr(self, "_stretch_win", None)
        if w is not None and w.winfo_exists():
            self._st_tempo_sl.set(self.engine.tempo * 100)
            self._st_tempo_lbl.configure(text=f"Tempo: {self.engine.tempo * 100:.0f} %")

    def _stretch_save_for_track(self):
        import json as _json
        tr = self.engine.current_track
        if not tr:
            return messagebox.showinfo("Tempo y tono", "Reproduce una pista primero.")
        eng = self.engine
        save_setting(f"stretch_track:{tr.get('id')}", _json.dumps({"tempo": eng.tempo, "pitch": eng.pitch_semitones}))
        messagebox.showinfo("Tempo y tono", "Guardado: esta pista se abrirá con este tempo y tono (activos, no bit-perfect).")

    def _stretch_forget_for_track(self):
        tr = self.engine.current_track
        if tr:
            save_setting(f"stretch_track:{tr.get('id')}", "")

    def _stretch_apply_saved(self, track: dict):
        import json as _json
        try:
            raw = get_setting(f"stretch_track:{track.get('id')}", "")
            if raw and RubberStretcher.available():
                d = _json.loads(raw)
                self.engine.set_stretch(True, float(d["tempo"]), float(d["pitch"]))
                self._stretch_sync_ui()
        except Exception:
            pass

    def open_stretch(self):
        w = getattr(self, "_stretch_win", None)
        if w is not None and w.winfo_exists():
            w.lift()
            return
        if not RubberStretcher.available():
            return messagebox.showinfo("Tempo y tono", "Falta librubberband.\nInstálala con: brew install rubberband")
        eng = self.engine
        w = ctk.CTkToplevel(self)
        self._stretch_win = w
        w.title("Tempo y tono")
        w.geometry("380x440")
        w.resizable(False, False)
        self._st_apply_job = None

        def apply(*_):
            self._st_apply_job = None
            try:
                eng.set_stretch(self._st_on.get() == 1, self._st_tempo_sl.get() / 100.0, self._st_pitch_sl.get())
            except Exception as e:
                self._st_on.set(0)
                messagebox.showerror("Tempo y tono", str(e))
            self._update_signal_path_label()

        def schedule(_v=None):
            self._st_tempo_lbl.configure(text=f"Tempo: {self._st_tempo_sl.get():.0f} %")
            p = self._st_pitch_sl.get()
            self._st_pitch_lbl.configure(text=f"Tono: {p:+.1f} semitonos")
            if self._st_apply_job:
                self.after_cancel(self._st_apply_job)
            if self._st_on.get() == 1:
                self._st_apply_job = self.after(350, apply)

        def reset():
            self._st_tempo_sl.set(100)
            self._st_pitch_sl.set(0)
            schedule()

        self._st_on = ctk.IntVar(value=1 if eng.stretch_enabled else 0)
        ctk.CTkSwitch(w, text="Activar tempo/tono (Rubberband)", variable=self._st_on, command=apply).pack(anchor="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(w, text="⚠ Mientras esté activo la ruta deja de ser bit-perfect.\nApagado, el audio sale intacto.", text_color="#f59e0b",
                     justify="left", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=18, pady=(0, 10))
        self._st_tempo_lbl = ctk.CTkLabel(w, text=f"Tempo: {eng.tempo * 100:.0f} %")
        self._st_tempo_lbl.pack(anchor="w", padx=18)
        self._st_tempo_sl = ctk.CTkSlider(w, from_=50, to=150, number_of_steps=100, command=schedule)
        self._st_tempo_sl.set(eng.tempo * 100)
        self._st_tempo_sl.pack(fill="x", padx=18, pady=(2, 10))
        self._st_pitch_lbl = ctk.CTkLabel(w, text=f"Tono: {eng.pitch_semitones:+.1f} semitonos")
        self._st_pitch_lbl.pack(anchor="w", padx=18)
        self._st_pitch_sl = ctk.CTkSlider(w, from_=-12, to=12, number_of_steps=48, command=schedule)
        self._st_pitch_sl.set(eng.pitch_semitones)
        self._st_pitch_sl.pack(fill="x", padx=18, pady=(2, 10))
        brow = ctk.CTkFrame(w, fg_color="transparent")
        brow.pack(anchor="w", padx=18, pady=(0, 14))
        ctk.CTkButton(brow, text="Restablecer", width=96, fg_color=THEME["btn_bg"], command=reset).pack(side="left")
        ctk.CTkButton(brow, text="Guardar en esta pista", width=140, fg_color=THEME["btn_bg"], command=self._stretch_save_for_track).pack(side="left", padx=6)
        ctk.CTkButton(brow, text="Olvidar", width=70, fg_color=THEME["btn_bg"], command=self._stretch_forget_for_track).pack(side="left")

        ctk.CTkLabel(w, text="Modo práctica (con bucle A-B)", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=18)
        ctk.CTkLabel(w, text="Cada vuelta del bucle sube el tempo hasta el objetivo.\nEmpieza con el tempo que fijes arriba (p. ej. 60 %).",
                     justify="left", text_color=PAL["dim"], font=ctk.CTkFont(size=11)).pack(anchor="w", padx=18, pady=(0, 6))
        self._st_prac = ctk.IntVar(value=1 if getattr(self, "practice_on", False) else 0)

        def prac_toggle():
            self.practice_on = self._st_prac.get() == 1
            if self.practice_on and self._st_on.get() == 0:
                self._st_on.set(1)
                apply()
        row = ctk.CTkFrame(w, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=4)
        ctk.CTkSwitch(row, text="Activar", variable=self._st_prac, command=prac_toggle, width=90).pack(side="left")
        step_m = ctk.CTkOptionMenu(row, values=["+2 %", "+5 %", "+10 %"], width=72, height=26, fg_color=THEME["btn_bg"],
                                   command=lambda v: setattr(self, "practice_step", int(v.strip("+ %"))))
        step_m.set(f"+{getattr(self, 'practice_step', 5)} %")
        step_m.pack(side="left", padx=(10, 4))
        tgt_m = ctk.CTkOptionMenu(row, values=["hasta 90 %", "hasta 100 %", "hasta 110 %"], width=104, height=26, fg_color=THEME["btn_bg"],
                                  command=lambda v: setattr(self, "practice_target", int(v.split()[1]) / 100.0))
        tgt_m.set(f"hasta {int(getattr(self, 'practice_target', 1.0) * 100)} %")
        tgt_m.pack(side="left", padx=4)
        self.practice_step = getattr(self, "practice_step", 5)
        self.practice_target = getattr(self, "practice_target", 1.0)

    def ab_set_a(self):
        if not self.engine.current_track or self.engine.is_stream_mode:
            return
        self.ab_a = self.engine.get_position()
        if self.ab_b is not None and self.ab_b <= self.ab_a:
            self.ab_b = None
            self.ab_on = False
        self._ab_refresh()

    def ab_set_b(self):
        if not self.engine.current_track or self.engine.is_stream_mode:
            return
        pos = self.engine.get_position()
        if self.ab_a is None or pos <= self.ab_a + 0.2:
            return
        self.ab_b = pos
        self.ab_on = True
        self._ab_refresh()
        self.engine.seek(self.ab_a, smooth=True)
        self._practice_save()

    def ab_toggle(self):
        if self.ab_a is not None and self.ab_b is not None:
            self.ab_on = not self.ab_on
        else:
            self.ab_a = self.ab_b = None
            self.ab_on = False
        self._ab_refresh()

    def ab_clear(self):
        self._ab_selecting = False
        self._ab_drag = None
        self.ab_a = self.ab_b = None
        self.ab_on = False
        self._ab_refresh()

    def _ab_refresh(self):
        on = self.ab_on
        acc = self.skin["accent"]
        if self.ab_a is not None and self.ab_b is not None:
            self.ab_range_btn.configure(text="✕ Quitar tramo", fg_color=THEME["btn_bg"])
        elif self._ab_selecting:
            self.ab_range_btn.configure(text="Cancelar", fg_color=acc)
        else:
            self.ab_range_btn.configure(text="⟲ Repetir tramo", fg_color=THEME["btn_bg"])
        self.ab_a_btn.configure(fg_color=acc if self.ab_a is not None else THEME["btn_bg"])
        self.ab_b_btn.configure(fg_color=acc if self.ab_b is not None else THEME["btn_bg"])
        self.ab_loop_btn.configure(fg_color=acc if on else THEME["btn_bg"])

    def _practice_snapshot(self):
        e = self.engine
        return (self.ab_a, self.ab_b, bool(self.ab_on), round(e.tempo, 3), round(e.pitch_semitones, 2), bool(e.stretch_enabled))

    def _practice_save(self):
        """Guarda A-B y tempo/tono ligados al archivo de audio (solo con licencia; sin ventanas)."""
        tr = self.engine.current_track
        if not tr or self.engine.is_stream_mode or not tr.get("file_path"):
            return
        snap = self._practice_snapshot()
        self._pr_last = snap
        a, b, on, tempo, pitch, st = snap
        try:
            conn = get_db()
            if a is None and b is None and not st:
                conn.execute("DELETE FROM practice WHERE file_path=?", (tr["file_path"],))
            else:
                conn.execute("INSERT OR REPLACE INTO practice(file_path,a,b,loop_on,tempo,pitch,stretch_on) VALUES(?,?,?,?,?,?,?)",
                             (tr["file_path"], a, b, int(on), tempo, pitch, int(st)))
            conn.commit()
            conn.close()
        except Exception:
            pass

    def _practice_load(self, track):
        """Restaura A-B y tempo/tono guardados de esta pista (al empezar a sonar)."""
        self._pr_last = None
        try:
            if not track.get("file_path"):
                self._pr_last = self._practice_snapshot()
                return
            conn = get_db()
            r = conn.execute("SELECT a,b,loop_on,tempo,pitch,stretch_on FROM practice WHERE file_path=?", (track["file_path"],)).fetchone()
            conn.close()
            if r:
                self.ab_a, self.ab_b = r["a"], r["b"]
                self.ab_on = bool(r["loop_on"]) and r["a"] is not None and r["b"] is not None
                if r["stretch_on"] and RubberStretcher.available():
                    self.engine.set_stretch(True, float(r["tempo"]), float(r["pitch"]))
                    self._stretch_sync_ui()
                self._ab_refresh()
            self._pr_last = self._practice_snapshot()
        except Exception:
            self._pr_last = self._practice_snapshot()

    def _ab_tick(self):
        try:
            snap = self._practice_snapshot()
            if getattr(self, "_pr_last", None) is not None and snap != self._pr_last:
                if snap != getattr(self, "_pr_pend", None):
                    self._pr_pend, self._pr_pend_t = snap, time.time()
                elif time.time() - self._pr_pend_t > 0.6:
                    self._practice_save()
                    self._pr_pend = None
        except Exception:
            pass
        if self.ab_on and not self._ab_drag and self.ab_b is not None and self.engine.is_playing and not self.engine.is_paused:
            if self.engine.get_position() >= self.ab_b:
                self._practice_step()
                self.engine.seek(self.ab_a, smooth=True)
        self.after(12, self._ab_tick)

    @staticmethod
    def _ab_fmt(t):
        return f"{int(t // 60)}:{t % 60:04.1f}"

    def _ab_load_saved(self, track_id):
        """Carga los bucles guardados de la pista y reinicia el A-B activo."""
        self.ab_clear()
        conn = get_db()
        rows = conn.execute("SELECT id, name, start_sec, end_sec FROM loops WHERE track_id=? ORDER BY start_sec", (track_id,)).fetchall()
        conn.close()
        self._ab_saved = [dict(r) for r in rows]
        vals = [I18N.tr("Bucles…"), I18N.tr("＋ Guardar A-B actual")] + [f"{r['name']}  {self._ab_fmt(r['start_sec'])}–{self._ab_fmt(r['end_sec'])}" for r in self._ab_saved]
        if self._ab_saved:
            vals.append(I18N.tr("✕ Borrar bucles de la pista"))
        self.ab_menu.configure(values=vals)
        self.ab_menu.set(I18N.tr("Bucles…"))

    def _ab_menu_pick(self, choice):
        tr = self.engine.current_track
        self.ab_menu.set(I18N.tr("Bucles…"))
        if not tr or choice == I18N.tr("Bucles…"):
            return
        tid = tr.get("id")
        if choice.startswith("＋"):
            if self.ab_a is None or self.ab_b is None:
                return messagebox.showinfo("Bucle A-B", "Marca A y B primero (teclas [ y ]).")
            name = f"Bucle {len(self._ab_saved) + 1}"
            try:
                got = ctk.CTkInputDialog(text="Nombre del bucle (estrofa, solo, puente…):", title="Guardar bucle").get_input()
                if got is None:
                    return
                name = got.strip() or name
            except Exception:
                pass
            conn = get_db()
            conn.execute("INSERT INTO loops (track_id, name, start_sec, end_sec) VALUES (?,?,?,?)", (tid, name, self.ab_a, self.ab_b))
            conn.commit()
            conn.close()
            a, b = self.ab_a, self.ab_b
            self._ab_load_saved(tid)
            self.ab_a, self.ab_b, self.ab_on = a, b, True
            self._ab_refresh()
        elif choice.startswith("✕"):
            conn = get_db()
            conn.execute("DELETE FROM loops WHERE track_id=?", (tid,))
            conn.commit()
            conn.close()
            self._ab_load_saved(tid)
        else:
            idx = self.ab_menu.cget("values").index(choice) - 2
            if 0 <= idx < len(self._ab_saved):
                r = self._ab_saved[idx]
                self.ab_a, self.ab_b, self.ab_on = r["start_sec"], r["end_sec"], True
                self._ab_refresh()
                self.engine.seek(self.ab_a)

    def _skip_relative(self, delta: float):
        if self.engine.current_track and not self.engine.is_stream_mode:
            new_pos = max(0.0, self.engine.get_position() + delta)
            self.engine.seek(new_pos)

    def _configure_treeview_style(self):
        s = self.skin
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Audiophile.Treeview",
            background=s["tree_bg"],
            foreground=s["text_main"],
            fieldbackground=s["tree_bg"],
            borderwidth=0,
            rowheight=int(32 * self._auto_k),
            font=("Helvetica", max(9, int(12 * self._auto_k)))
        )
        style.configure(
            "Audiophile.Treeview.Heading",
            background=s["hdr_bg"],
            foreground=s["text_sub"],
            borderwidth=0,
            font=("Helvetica", max(8, int(11 * self._auto_k)), "bold")
        )
        style.configure("Vertical.TScrollbar", background=THEME["btn_bg"], troughcolor=s["tree_bg"], bordercolor=s["tree_bg"], arrowcolor=s["text_sub"], gripcount=0, relief="flat")
        style.map("Vertical.TScrollbar", background=[("active", THEME["btn_hover"])])
        style.map(
            "Audiophile.Treeview",
            background=[("selected", s["accent"])],
            foreground=[("selected", "#ffffff")]
        )

    def _get_output_devices(self) -> dict[str, int]:
        devices = {}
        try:
            for idx, dev in enumerate(sd.query_devices()):
                if dev["max_output_channels"] > 0:
                    devices[f"{dev['name']}"] = idx
        except Exception:
            pass
        return devices

    def _on_spacebar(self, event):
        if event.widget.winfo_class() in ("Entry", "Text"):
            return
        self.toggle_pause()

    def _on_track_telemetry_ready(self):
        if not self.engine.current_track:
            return
        tr = self.engine.current_track
        khz = f"{self.engine.sample_rate / 1000:.1f}".replace(".0", "")
        self.np_tech.configure(
            text=f"{tr['codec']} | {khz}kHz/{tr['bits_per_sample']}b | {self.engine.dynamic_range_score}"
        )
        self._update_signal_path_label()

    def _update_signal_path_label(self):
        if not self.engine.current_track:
            self.signal_path_btn.configure(text="● En espera", text_color=PAL["sub"])
            return
        self._label_volume = self.engine.volume
        no_dsp = (not self.engine.stretch_active and self.engine.conv is None and not self.engine.replaygain_enabled and not self.engine.eq.enabled and not self.engine.eq.crossfeed_enabled and abs(self.engine.eq.balance_lr) < 0.01)
        if no_dsp and abs(self.engine.volume - 1.0) < 1e-6:
            self.signal_path_btn.configure(text="★ Bit-Perfect (Ver Ruta)", text_color="#a78bfa")
        elif no_dsp:
            self.signal_path_btn.configure(text=f"⚠ No bit-perfect: volumen {int(self.engine.volume * 100)}%", text_color="#f59e0b")
        else:
            stages = []
            if self.engine.stretch_active:
                stages.append("TEMPO/TONO")
            if self.engine.conv is not None:
                stages.append("CONV")
            if self.engine.replaygain_enabled:
                stages.append("RG")
            if self.engine.eq.enabled:
                stages.append("EQ")
            if self.engine.eq.crossfeed_enabled:
                stages.append("XF")
            if abs(self.engine.eq.balance_lr) >= 0.01:
                stages.append("BAL")
            if abs(self.engine.volume - 1.0) >= 1e-6:
                stages.append(f"VOL {int(self.engine.volume * 100)}%")
            self.signal_path_btn.configure(text=f"⚠ No bit-perfect: {'+'.join(stages)}", text_color="#f59e0b")

    def open_signal_path(self):
        SignalPathDialog(self, self.engine, self.device_var.get())

    def _update_dsp_buttons_style(self):
        if self.engine.eq.enabled:
            self.eq_btn.configure(fg_color="#10b981", text="EQ ON")
        else:
            self.eq_btn.configure(fg_color=THEME["btn_bg"], text="EQ")

        if self.engine.eq.crossfeed_enabled:
            self.xf_btn.configure(fg_color="#10b981", text="XF ON")
        else:
            self.xf_btn.configure(fg_color=THEME["btn_bg"], text="XF")

        self._update_signal_path_label()

    def toggle_crossfeed_quick(self):
        self.engine.eq.crossfeed_enabled = not self.engine.eq.crossfeed_enabled
        self._update_dsp_buttons_style()

    def toggle_dither(self):
        self.engine.dither_enabled = not self.engine.dither_enabled
        messagebox.showinfo("Dither TPDF", "Dither TPDF " + ("ACTIVADO: se añade solo cuando el volumen o el DSP modifican la señal (a 16 o 24 bits según la pista)." if self.engine.dither_enabled else "APAGADO: sin ruido añadido; la ruta bit-perfect no cambia."))

    def toggle_replaygain(self):
        """Cicla: apagado → por pista → por álbum → apagado."""
        eng = self.engine
        if not eng.replaygain_enabled:
            eng.replaygain_enabled, eng.replaygain_mode = True, "pista"
        elif eng.replaygain_mode == "pista":
            eng.replaygain_mode = "álbum"
            eng.apply_album_gain(eng.current_track)
        else:
            eng.replaygain_enabled, eng.replaygain_mode = False, "pista"
        if eng.replaygain_enabled:
            self.rg_btn.configure(fg_color="#10b981", text="RG ÁLB" if eng.replaygain_mode == "álbum" else "RG PISTA")
        else:
            self.rg_btn.configure(fg_color=THEME["btn_bg"], text="RG")
        self._update_signal_path_label()

    def _current_output_name(self) -> str:
        try:
            idx = self.engine.output_device_index
            if idx is None:
                idx = sd.default.device[1]
            return sd.query_devices(idx)["name"]
        except Exception:
            return ""

    def toggle_hog(self):
        """Modo exclusivo (Hog Mode) sobre el dispositivo de salida actual. Apagado por defecto."""
        if getattr(self, "_hog_dev", None) is not None:
            CoreAudioHog.release(self._hog_dev)
            self._hog_dev = None
            return messagebox.showinfo("Modo exclusivo", "Modo exclusivo DESACTIVADO: otros programas vuelven a poder usar el DAC.")
        name = self._current_output_name()
        dev = CoreAudioHog.find_device(name) if name else None
        if dev is None:
            return messagebox.showerror("Modo exclusivo", f"No se encontró el dispositivo «{name or '?'}» en CoreAudio.")
        if not CoreAudioHog.acquire(dev):
            owner = CoreAudioHog.owner(dev)
            return messagebox.showerror("Modo exclusivo", f"No se pudo tomar «{name}»" + (f" (lo usa el proceso {owner} en exclusiva)." if owner > 0 else "."))
        self._hog_dev = dev
        import atexit
        atexit.register(lambda d=dev: CoreAudioHog.release(d))
        messagebox.showinfo("Modo exclusivo", f"Modo exclusivo ACTIVADO en «{name}».\nOtros programas no podrán sonar por este DAC hasta que lo desactives o cierres la app.")

    def open_convolution(self):
        """Carga/activa un filtro de convolución (WAV/FLAC de respuesta al impulso, p. ej. de REW)."""
        eng = self.engine
        if eng.conv is not None:
            if messagebox.askyesno("Convolución", f"Activo: {eng._conv_ir_name}\n\n¿Desactivarla (volver a bit-perfect)?"):
                eng.set_convolution(False)
                self._update_signal_path_label()
                return
        path = filedialog.askopenfilename(title="Respuesta al impulso (WAV/FLAC)", filetypes=[("Audio", "*.wav *.flac *.aif *.aiff")])
        if not path:
            return
        try:
            eng.set_convolution(True, path)
        except Exception as e:
            return messagebox.showerror("Convolución", str(e))
        if eng.conv is None:
            return messagebox.showerror("Convolución", "No se pudo cargar ese archivo.")
        self._update_signal_path_label()
        messagebox.showinfo("Convolución", f"Activa: {eng._conv_ir_name}\nSe aplica a la frecuencia de cada pista (≤2 s de filtro). Añade ~23 ms de latencia y rompe el bit-perfect mientras esté activa.")

    def open_peq(self):
        w = getattr(self, "peq_win", None)
        if w is None or not w.winfo_exists():
            self.peq_win = ParametricEQWindow(self, self.engine.eq, on_state_change=self._update_dsp_buttons_style)
        else:
            w.focus()

    def open_eq(self):
        if self.eq_win is None or not self.eq_win.winfo_exists():
            self.eq_win = EqualizerWindow(self, self.engine.eq, on_state_change=self._update_dsp_buttons_style)
        else:
            self.eq_win.focus()

    def open_tuner(self):
        w = getattr(self, "_tuner_win", None)
        if w is not None and w.winfo_exists():
            w.lift()
            return
        self._tuner_win = TunerWindow(self, accent=self.skin.get("accent", "#4da3ff") if isinstance(getattr(self, "skin", None), dict) else "#4da3ff")

    def _analysis_target(self, titulo: str):
        """(ruta, inicio, fin, título) de la pista sonando o seleccionada, o None tras avisar."""
        tr = self.engine.current_track
        if not tr:
            sel = self.tracks_tree.selection()
            tr = self.track_row_map.get(sel[0]) if sel else None
        if not tr:
            messagebox.showinfo(titulo, "Reproduce o selecciona una pista primero.")
            return None
        fp = tr.get("file_path", "")
        seg_start, seg_end = 0.0, None
        if "::cue::" in fp:
            parts = fp.split("::cue::")
            try:
                fp = parts[0]
                inicio, fin = parts[1].split("::")
                seg_start, seg_end = float(inicio), float(fin)
            except Exception:
                messagebox.showinfo(titulo, "Segmento CUE no analizable.")
                return None
        if Path(fp).suffix.lower() not in DIRECT_SF_EXTS or not os.path.exists(fp):
            messagebox.showinfo(titulo, "Solo se analizan archivos FLAC/WAV/AIFF accesibles.")
            return None
        return fp, seg_start, seg_end, tr.get("title", "")

    def open_chord_builder(self):
        w = getattr(self, "_chord_win", None)
        if w is not None and w.winfo_exists():
            return w.lift()
        self._chord_win = ChordBuilderWindow(self)

    def open_showcase(self):
        w = getattr(self, "_showcase_win", None)
        if w is not None and w.winfo_exists():
            return w.lift()
        self._showcase_win = ShowcaseWindow(self)

    def open_metronome(self):
        w = getattr(self, "_metro_win", None)
        if w is not None and w.winfo_exists():
            return w.lift()
        self._metro_win = MetronomeWindow(self)

    def export_loop(self):
        """Exporta el tramo A-B (con el tempo/tono activos) a un WAV NUEVO de 24 bits; no toca el original."""
        if self.ab_a is None or self.ab_b is None:
            return messagebox.showinfo("Exportar bucle", "Marca primero A y B (teclas [ y ]).")
        tgt = self._analysis_target("Exportar bucle")
        if not tgt:
            return
        fp, s0, s1, title = tgt
        a, b = self.ab_a, self.ab_b
        eng = self.engine
        tempo, semis = (eng.tempo, eng.pitch_semitones) if eng.stretch_active else (1.0, 0.0)
        out = filedialog.asksaveasfilename(title="Guardar bucle como", defaultextension=".wav", initialfile=f"{title} - bucle.wav",
                                           filetypes=[("WAV 24 bits", "*.wav")])
        if not out:
            return

        def work():
            try:
                with sf.SoundFile(fp) as f:
                    sr = f.samplerate
                    f.seek(int((s0 + a) * sr))
                    data = f.read(int((b - a) * sr), dtype="float32", always_2d=True)
                if data.shape[1] == 1:
                    data = np.repeat(data, 2, axis=1)
                data = data[:, :2]
                if abs(tempo - 1.0) > 1e-3 or abs(semis) > 1e-3:
                    st = RubberStretcher(sr, tempo, semis)
                    blocks = []
                    for k in range(0, len(data), 4096):
                        st.process(data[k:k + 4096])
                        blocks += st.retrieve_all()
                    st.process(np.zeros((0, 2), dtype=np.float32), final=True)
                    blocks += st.retrieve_all()
                    st.close()
                    data = np.concatenate(blocks) if blocks else data
                sf.write(out, data, sr, subtype="PCM_24")
                msg = f"Bucle guardado ({len(data) / sr:.1f} s, tempo {tempo * 100:.0f} %, tono {semis:+.1f}):\n{out}"
            except Exception as e:
                msg = f"No se pudo exportar: {e}"
            self.after(0, lambda: messagebox.showinfo("Exportar bucle", msg))
        threading.Thread(target=work, daemon=True).start()

    def open_wave_zoom(self):
        w = getattr(self, "_wavezoom_win", None)
        if w is not None and w.winfo_exists():
            w.destroy()
        tgt = self._analysis_target("Forma de onda con zoom")
        if not tgt:
            return
        fp, s0, s1, title = tgt
        self._wavezoom_win = WaveZoomWindow(self, fp, s0, s1, title)

    def open_bpm_key(self):
        tgt = self._analysis_target("BPM y tonalidad")
        if not tgt:
            return
        fp, seg_start, seg_end, title = tgt

        def work():
            try:
                r = cached_analysis("bpm", fp, seg_start, seg_end, lambda: analyze_bpm_key(fp, seg_start, seg_end))
                msg = f"{title}\n\nTempo: ≈{r['bpm']:.0f} BPM\nTonalidad: {r['key']} (confianza {r['confidence']:.0%})\n\nEstimación automática: revísala de oído."
            except Exception as e:
                msg = f"No se pudo analizar: {e}"
            self.after(0, lambda: messagebox.showinfo("BPM y tonalidad", msg))

        threading.Thread(target=work, daemon=True).start()

    def open_fake_hires(self):
        """Analiza la pista en reproducción (o la seleccionada) en un hilo y muestra el veredicto."""
        tgt = self._analysis_target("Detector de falso hi-res")
        if not tgt:
            return
        fp, seg_start, seg_end, title = tgt

        def work():
            try:
                r = cached_analysis("fakehires", fp, seg_start, seg_end, lambda: analyze_fake_hires(fp, seg_start, seg_end))
                msg = f"{title}\n{r['sr'] / 1000:.1f} kHz / {r['bits']} bit\n\n{r['verdict']}\n\n" + "\n".join(r["notes"])
            except Exception as e:
                msg = f"No se pudo analizar: {e}"
            self.after(0, lambda: messagebox.showinfo("Detector de falso hi-res", msg))

        threading.Thread(target=work, daemon=True).start()

    def open_vu_xl(self):
        if self.vu_xl_win is None or not self.vu_xl_win.winfo_exists():
            self.vu_xl_win = GiantVUMeterWindow(self, self)
        else:
            self.vu_xl_win.focus()

    def enter_mini_mode(self):
        if self.mini_win is None or not self.mini_win.winfo_exists():
            self.withdraw()
            self.mini_win = MiniPlayerWindow(self, self)
        else:
            self.mini_win.focus()

    def exit_mini_mode(self):
        if self.mini_win and self.mini_win.winfo_exists():
            self.mini_win.destroy()
        self.mini_win = None
        self.deiconify()
        self.lift()

    def _change_skin(self, skin_name: str):
        if skin_name not in SKINS:
            return
        A11Y.restore(self.col3_frame)  # colores originales antes de repintar
        self.after(400, self._a11y_apply)
        self.current_skin_name = skin_name
        self.skin = SKINS[skin_name]
        save_setting("active_skin", skin_name)
        self._live_theme_switch()  # v88: también entre dos skins claras u oscuras (cada una tiene sus colores)
        self._configure_treeview_style()
        self._apply_skin_colors()
        self.load_albums()
        if self.selected_album_id:
            self.select_album(self.selected_album_id)
        self.after(20, self._rebuild_skin_tabs)
        self.after(120, self._restyle_right_column)

    def _rebuild_skin_tabs(self):
        if self.pm_win is not None and getattr(self, "_pm_embed", False):
            self._pm_reopen()
        """Herramientas y Opciones usan widgets tk con el fondo del skin: si ya se construyeron, se rehacen con los colores nuevos."""
        for name, attr, fn in (("Herramientas", "tab_tools", self._build_tools_tab), ("Opciones", "tab_options", self._build_options_tab)):
            host = getattr(self, attr, None)
            if host is None or name in self.tabs._on_first_show:
                continue
            try:
                for w in host.winfo_children():
                    w.destroy()
                fn()
                self._fix_text_contrast() if self.skin.get("light") else None
            except Exception as e:
                print("rehacer pestaña", name, e)

    def _live_theme_switch(self):
        """Cambio claro<->oscuro en vivo: recolorea los widgets que guardan colores fijos de PAL/THEME (sin reiniciar ni tocar el audio)."""
        old = dict(PAL)
        try:
            apply_palette(self.skin)
        except Exception:
            return
        cmap = {str(old[k]).lower(): PAL[k] for k in old if k in PAL and str(old[k]).lower() != str(PAL[k]).lower()}
        light = bool(self.skin.get("light"))
        opts = ("fg_color", "text_color", "border_color", "button_color", "button_hover_color", "hover_color", "progress_color",
                "selected_color", "unselected_color", "selected_hover_color", "unselected_hover_color", "scrollbar_button_color",
                "scrollbar_button_hover_color", "dropdown_fg_color", "dropdown_hover_color", "dropdown_text_color")
        textual = (ctk.CTkButton, ctk.CTkOptionMenu, ctk.CTkComboBox, ctk.CTkSegmentedButton)

        def walk(w):
            try:
                if isinstance(w, ctk.windows.widgets.core_widget_classes.CTkBaseClass):
                    changes = {}
                    for o in opts:
                        try:
                            v = w.cget(o)
                        except Exception:
                            continue
                        if isinstance(v, str) and v.lower() in cmap:
                            changes[o] = cmap[v.lower()]
                    if isinstance(w, textual):
                        try:  # quita los textos fijados por _fix_text_contrast: se recalculan abajo
                            cur = w.cget("text_color")
                            cur = cur[0] if isinstance(cur, (tuple, list)) else cur
                            if cur in ("#111827", "#ffffff") and not light:
                                changes["text_color"] = ctk.ThemeManager.theme[w.__class__.__name__]["text_color"]
                        except Exception:
                            pass
                        if hasattr(w, "_tc_done"):
                            w._tc_done = False
                    if changes:
                        w.configure(**changes)
                elif type(w) is tk.Canvas:
                    bg = str(w.cget("bg")).lower()
                    if bg in cmap:
                        w.configure(bg=cmap[bg])
            except Exception:
                pass
            for ch in w.winfo_children():
                walk(ch)
        walk(self)
        for name in ("review_textbox", "lyrics_textbox", "gemini_textbox", "pm_text"):
            tb = getattr(self, name, None)
            try:
                if tb is not None:
                    self._configure_rich_text(tb)
            except Exception:
                pass
        try:
            self.tabs_textbox._textbox.tag_configure("chord", foreground="#b45309" if light else "#f59e0b")
        except Exception:
            pass
        self._fix_text_contrast()

    def _draw_brand(self):
        """Logotipo: isotipo de rockola + «ROCK◉LA» en serif editorial, con la O como disco de vinilo."""
        try:
            s = self.skin
            c = self.brand_cv
            c.delete("all")
            c.configure(bg=s["top_bg"])
            if not hasattr(self, "_brand_icon"):
                try:  # vectorial: nítido en Retina
                    self._brand_icon = RI.tk_image(c, RI.logo_svg(False), 32)
                except Exception:
                    self._brand_icon = ImageTk.PhotoImage(rockola_icon(30, tile=False))
            c.create_image(15, 17, image=self._brand_icon)
            ink = s["text_main"]
            f = (FONT_SERIF, 19, "bold")
            x = 34
            t = c.create_text(x, 18, text="ROCK", font=f, fill=ink, anchor="w")
            x = c.bbox(t)[2] + 1
            r = 8
            cx = x + r
            c.create_oval(cx - r, 18 - r, cx + r, 18 + r, fill=ink, outline="")
            for rr in (6.2, 4.6):
                c.create_oval(cx - rr, 18 - rr, cx + rr, 18 + rr, outline=_mix(ink, "#ffffff", 0.25), width=1)
            c.create_oval(cx - 2.6, 18 - 2.6, cx + 2.6, 18 + 2.6, fill=s["accent"], outline="")
            c.create_oval(cx - 0.8, 18 - 0.8, cx + 0.8, 18 + 0.8, fill=s["top_bg"], outline="")
            t2 = c.create_text(cx + r + 1, 18, text="LA", font=f, fill=ink, anchor="w")
            c.configure(width=c.bbox(t2)[2] + 4)
        except Exception as e:
            print("logotipo:", e)

    @staticmethod
    def _pad_panes(pw, padx, pady):
        orig = pw.add

        def add(w, **kw):
            kw.setdefault("padx", padx)
            kw.setdefault("pady", pady)
            return orig(w, **kw)
        pw.add = add

    def _pane_card_colors(self):
        s = self.skin
        return _mix(s["sash_bg"], s["text_sub"], 0.18)

    def _style_cards(self):
        """Columnas como tarjetas redondeadas sobre el fondo de la ventana (v60): esquinas, borde fino y separación entre columnas."""
        s = self.skin
        edge = self._pane_card_colors()
        for w in (self.col1_frame, self.col3_frame, self.album_top_panel, self.tracks_panel):
            try:
                w.configure(corner_radius=14, border_width=1, border_color=edge, bg_color=s["sash_bg"])
            except Exception:
                pass

    def _apply_skin_colors(self):
        try:  # índice A–Z (widgets tk): mismo fondo que la lista y letras secundarias del skin
            _b = self.skin.get("col1_bg", "#161a22")
            self.letter_bar.configure(bg=_b)
            for _l in self.letter_bar.winfo_children():
                _l.configure(bg=_b, fg=self.skin["text_sub"])
        except Exception:
            pass
        s = self.skin
        self.top_bar.configure(fg_color=s["top_bg"])
        self.bottom_bar.configure(fg_color=s["bottom_bg"])
        self.main_paned.configure(bg=s["sash_bg"])
        self.col2_paned.configure(bg=s["sash_bg"])
        self._style_cards()
        self.col1_frame.configure(fg_color=s["col1_bg"])
        if getattr(self, "_lib_wide", False):
            self.after(30, self._apply_lib_glass)
        try:  # el lienzo interno del scroll de álbumes conservaba el color anterior (franjas claras entre filas)
            self.albums_scroll.configure(fg_color=s["col1_bg"])
            for _m, _c in getattr(self, "_album_widgets", {}).items():  # esquinas de las filas guardadas en caché
                for _ent in _c.values():
                    try:
                        _ent["root"].configure(bg_color=s["col1_bg"])
                    except Exception:
                        pass
            self.albums_scroll._parent_canvas.configure(bg=s["col1_bg"])
        except Exception:
            pass
        self.album_top_panel.configure(fg_color=s["col2_bg"])
        self.tracks_panel.configure(fg_color=s["col2_bg"])
        self.col3_frame.configure(fg_color=s["col3_bg"])
        self.brand_lbl.configure(text_color=s["accent_secondary"])
        if hasattr(self, "brand_cv"):
            self._draw_brand()
        for _c in getattr(self, "_bb_cards", []):
            try:
                _c.configure(fg_color=s["card_bg"], border_color=s["sash_bg"])
            except Exception:
                pass
        try:
            self._np_sep.configure(bg=s["sash_bg"])
            self.wave_canvas.configure(bg=s["card_bg"])
            self.vol_knob.configure(bg=s["card_bg"])
        except Exception:
            pass
        for _t in (getattr(self, "cur_time_lbl", None), getattr(self, "tot_time_lbl", None)):
            if _t is not None:
                _t.configure(text_color=s["text_sub"], fg_color="transparent")
        self.lib_header_lbl.configure(text_color=s["accent_secondary"])
        self.sel_album_title.configure(text_color=s["text_main"])
        self.sel_album_artist.configure(text_color=s["text_sub"])
        self.sel_album_year.configure(text_color=s["accent_secondary"])
        self.np_title.configure(text_color=s["text_main"])
        self.np_artist.configure(text_color=s["text_sub"])
        self.np_tech.configure(text_color=s["accent_secondary"])
        self.play_btn.configure(fg_color=s["accent"], hover_color=s["accent_hover"], text_color=self._on_color(s["accent"]))
        try:
            self.play_all_btn.configure(fg_color=s["accent"], hover_color=s["accent_hover"], text_color=self._on_color(s["accent"]))
            self.vol_slider.configure(progress_color=s["accent"], button_color=s["accent"], button_hover_color=s["accent_hover"])
            for _b in (self.musician_btn, self.settings_btn, self.scan_btn):
                _b.configure(fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], border_width=1, border_color=s["sash_bg"])
        except Exception:
            pass
        self.scan_btn.configure(fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"])
        try:
            self.pm_top_btn.configure(fg_color=s["accent"], hover_color=s["accent_hover"], text_color=self._on_color(s["accent"]))
        except Exception:
            pass
        if hasattr(self, "online_cover_btn"):
            self.online_cover_btn.configure(fg_color=s["accent"], hover_color=s["accent_hover"])
        self.tabs.restyle(s["top_bg"], s["accent"])
        if hasattr(self, "shortcuts_bar"):
            self._build_shortcuts_bar()
        self.tracks_tree.tag_configure("disc_hdr", foreground=s["accent_secondary"], background=s["hdr_bg"], font=("Helvetica", 11, "bold"))
        self.tracks_tree.tag_configure("playing", foreground="#ffffff", background=s["accent"], font=("Helvetica", 12, "bold"))
        self.vinyl_canvas.configure(bg=s["col2_bg"])
        self.spec_canvas.configure(bg=s["card_bg"])
        self.vu_canvas.configure(bg=s["card_bg"])
        self.wave_canvas.configure(bg=s["card_bg"])

    def _set_visual_mode(self, label):
        """Estilo de la barra de tiempo: "onda" (por defecto) o "linea". Las columnas van siempre."""
        self.visual_mode = "linea" if label == "Línea" else "onda"
        save_setting("visual_mode", self.visual_mode)
        self._wave_state.pop("key", None)
        self.after(80, self._draw_waveform_seekbar)

    def _build_ui(self):
        s = self.skin
        self.visual_mode = "linea" if get_setting("visual_mode", "onda") == "linea" else "onda"
        self.top_bar = ctk.CTkFrame(self, height=52, corner_radius=0, fg_color=s["top_bg"])
        self.top_bar.pack(fill="x", side="top")

        self.toggle_lib_btn = ctk.CTkButton(self.top_bar, text="◂", width=28, height=28, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], command=self.toggle_sidebar_panel)
        self.toggle_lib_btn.pack(side="left", padx=(8, 8), pady=8)

        self.brand_cv = tk.Canvas(self.top_bar, width=150, height=34, highlightthickness=0, bg=s["top_bg"], cursor="arrow")
        self.brand_cv.pack(side="left", padx=(0, 16))
        self._draw_brand()
        self.brand_lbl = ctk.CTkLabel(self.top_bar, text="ROCKOLA", font=ctk.CTkFont(size=15, weight="bold"), text_color=s["accent_secondary"])
        # (brand_lbl ya no se empaqueta: el logotipo es brand_cv; se conserva por compatibilidad)


        self.skin_var = ctk.StringVar(value=self.current_skin_name)
        _tbkw = dict(height=30, corner_radius=15, font=ctk.CTkFont(size=12, weight="bold"))
        self.pm_top_btn = ctk.CTkButton(self.top_bar, text="Vistas  ▾", width=96, fg_color=s["accent"], hover_color=s["accent_hover"],
                                        text_color=self._on_color(s["accent"]), command=lambda: self._popup_menu("views", self.pm_top_btn), **_tbkw)
        self.pm_top_btn.pack(side="left", padx=(0, 4))
        self.musician_btn = ctk.CTkButton(self.top_bar, text="Herramientas  ▾", width=132, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"],
                                          command=lambda: self._popup_menu("tools", self.musician_btn), **_tbkw)
        self.musician_btn.pack(side="left", padx=4)
        self.settings_btn = ctk.CTkButton(self.top_bar, text="⚙  Ajustes", width=96, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"],
                                          command=lambda: self.tabs.set("Opciones"), **_tbkw)
        self.settings_btn.pack(side="left", padx=4)
        self._tip(self.pm_top_btn, "Cambiar de vista: pantalla completa, en la ventana, minimalista, mini o vitrina")
        self._tip(self.musician_btn, "Sonido, músico y análisis de biblioteca")
        self._tip(self.settings_btn, "Ajustes  (⌘,)")
        self._tip(self.toggle_lib_btn, "Mostrar u ocultar la Biblioteca  (⌘L)")

        self.scan_status = ctk.CTkLabel(self.top_bar, text="", text_color=PAL["dim"], font=ctk.CTkFont(size=11))
        self.scan_status.pack(side="right", padx=10)

        self.scan_btn = ctk.CTkButton(self.top_bar, text="Añadir música", command=self.choose_and_scan, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], width=110, height=30, corner_radius=15)
        self.scan_btn.pack(side="right", padx=5)
        self._tip(self.scan_btn, "Elegir la carpeta de música")
        self._last_folder = get_setting("music_folder")  # sin os.path.exists: evita el aviso de permisos del disco externo

        # --- Barra inferior en tres tarjetas (v59): [ahora suena + accesos] [transporte + espectro + onda] [monitoreo]
        kbb = self._bar_k()
        self._bb_cards = []

        def _card(parent, **kw):
            c = ctk.CTkFrame(parent, fg_color=s["card_bg"], corner_radius=14, border_width=1, border_color=s["sash_bg"], **kw)
            self._bb_cards.append(c)
            return c

        self.bottom_bar = ctk.CTkFrame(self, height=int(188 * max(1.0, kbb)), corner_radius=0, fg_color=s["bottom_bg"])
        self.bottom_bar.pack(fill="x", side="bottom")
        self.bottom_bar.pack_propagate(False)

        # tarjeta izquierda: carátula, título, artista, insignias y fila de accesos (Vistas, EQ, A-B, Estilo)
        np_frame = _card(self.bottom_bar, width=int(364 * (1 + (kbb - 1) * 0.6)))
        np_frame.pack(side="left", fill="y", padx=(10, 5), pady=8)
        self.np_frame = np_frame
        np_frame.pack_propagate(False)
        self.shortcuts_bar = ctk.CTkFrame(np_frame, height=36, corner_radius=0, fg_color="transparent")
        self.shortcuts_bar.pack(fill="x", side="bottom", padx=8, pady=(0, 6))
        self.shortcuts_bar.pack_propagate(False)
        self._sc_last_w = 0

        def _sc_cfg(e):
            if abs(e.width - self._sc_last_w) > 6:
                self._sc_last_w = e.width
                self.after(60, self._reflow)
        self.shortcuts_bar.bind("<Configure>", _sc_cfg)
        self._np_sep = tk.Frame(np_frame, height=1, bg=s["sash_bg"])
        self._np_sep.pack(fill="x", side="bottom", padx=10)
        self._build_shortcuts_bar()

        np_top = ctk.CTkFrame(np_frame, fg_color="transparent")
        np_top.pack(side="top", fill="both", expand=True, padx=10, pady=(8, 4))
        self.np_cover_label = ctk.CTkLabel(np_top, text="♪", width=int(100 * kbb), height=int(100 * kbb), fg_color=THEME["btn_bg"], corner_radius=8)
        self.np_cover_label.pack(side="left", padx=(0, 10))

        np_text = ctk.CTkFrame(np_top, fg_color="transparent")
        np_text.pack(side="left", fill="both", expand=True)
        title_row = ctk.CTkFrame(np_text, fg_color="transparent")
        title_row.pack(fill="x")
        self.quick_fav_btn = ctk.CTkButton(title_row, text="♡", width=30, height=28, corner_radius=9, fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"],
                                           font=ctk.CTkFont(size=15), command=self._quick_fav)
        self.quick_fav_btn.pack(side="right", padx=(4, 0))
        self._tip(self.quick_fav_btn, "Marcar la pista como favorita")
        self.np_title = ctk.CTkLabel(title_row, text="Sin reproducción", font=ctk.CTkFont(family=FONT_SERIF, size=16, weight="bold"), anchor="w", width=10)
        self.np_title.pack(side="left", fill="x", expand=True)
        self.np_artist = ctk.CTkLabel(np_text, text="—", text_color=PAL["sub"], font=ctk.CTkFont(size=12), anchor="w")
        self.np_artist.pack(fill="x")
        self.np_tech = ctk.CTkLabel(np_text, text="", text_color=s["accent_secondary"], font=ctk.CTkFont(family="Menlo", size=10), anchor="w")
        self.np_tech.pack(fill="x", pady=(2, 0))
        self.signal_path_btn = ctk.CTkButton(np_text, text="● En espera", height=20, fg_color=PAL["row"], hover_color=THEME["btn_bg"], text_color=PAL["sub"],
                                             font=ctk.CTkFont(size=10, weight="bold"), anchor="w", command=self.open_signal_path)
        self.signal_path_btn.pack(fill="x", pady=(3, 0))

        # tarjeta derecha: monitoreo (vúmetros, salida, volumen y accesos rápidos)
        right_ctrl = _card(self.bottom_bar, width=int(344 * (1 + (kbb - 1) * 0.6)))
        right_ctrl.pack(side="right", fill="y", padx=(5, 10), pady=8)
        self.right_ctrl = right_ctrl
        right_ctrl.pack_propagate(False)

        mon_hdr = ctk.CTkFrame(right_ctrl, fg_color="transparent")
        mon_hdr.pack(fill="x", padx=10, pady=(7, 0))
        ctk.CTkLabel(mon_hdr, text="MONITOREO", font=ctk.CTkFont(size=10, weight="bold"), text_color=PAL["dim"]).pack(side="left")
        _chip = dict(width=34, height=18, corner_radius=9, font=ctk.CTkFont(size=9, weight="bold"), fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"])
        self.xf_btn = ctk.CTkButton(mon_hdr, text="XF", command=self.toggle_crossfeed_quick, **_chip)
        self.xf_btn.pack(side="right", padx=(3, 0))
        self.rg_btn = ctk.CTkButton(mon_hdr, text="RG", command=self.toggle_replaygain, **_chip)
        self.rg_btn.pack(side="right", padx=(3, 0))
        self.eq_btn = ctk.CTkButton(mon_hdr, text="EQ", command=self.open_eq, **_chip)  # (oculto: solo guarda el estado ON/OFF)
        self._tip(self.xf_btn, "Crossfeed (mezcla suave L/R para auriculares)")
        self._tip(self.rg_btn, "ReplayGain: iguala el volumen entre pistas o álbumes")

        self.vu_canvas = tk.Canvas(right_ctrl, height=int(60 * max(1.0, kbb)), bg=s["card_bg"], highlightthickness=0, cursor="hand2")
        self.vu_canvas.pack(fill="x", padx=10, pady=(3, 4))
        self.vu_canvas.bind("<Double-Button-1>", lambda _e: self.open_vu_xl())
        self._tip(self.vu_canvas, "Doble clic: vúmetros grandes")

        dev_row = ctk.CTkFrame(right_ctrl, fg_color="transparent")
        dev_row.pack(fill="x", padx=10, pady=(0, 3))
        dev_names = list(self.output_devices_map.keys()) or ["Salida Predeterminada"]
        self.device_var = ctk.StringVar(value=dev_names[0])
        dev_menu = self.device_menu = ctk.CTkOptionMenu(dev_row, values=dev_names, variable=self.device_var, command=self._change_output_device, width=120, height=24,
                                     font=ctk.CTkFont(size=11), fg_color=THEME["btn_bg"], button_color=THEME["btn_hover"])
        dev_menu.pack(side="left")
        ctk.CTkLabel(dev_row, text="Vol", font=ctk.CTkFont(size=11), text_color=PAL["dim"]).pack(side="left", padx=(8, 4))

        def _vol_from_slider(v):
            self.engine.set_volume(float(v)); self.vol_knob.set(float(v))
        def _vol_from_knob(v):
            self.vol_slider.set(v); self.engine.set_volume(float(v))
        self.vol_slider = ctk.CTkSlider(dev_row, from_=0, to=1, width=90, command=_vol_from_slider)
        self.vol_slider.set(1.0)
        self.vol_slider.pack(side="left", fill="x", expand=True)
        self.vol_knob = AnalogKnob(right_ctrl, size=46, value=1.0, command=_vol_from_knob, bg=s["card_bg"], accent=s["accent"])  # sin empaquetar: se mantiene sincronizada

        # centro: tarjeta de transporte + espectro, y debajo la onda grande con los tiempos a los lados
        ctrl_frame = ctk.CTkFrame(self.bottom_bar, fg_color="transparent")
        ctrl_frame.pack(side="left", fill="both", expand=True, padx=5, pady=8)

        top_ctrl_row = ctk.CTkFrame(ctrl_frame, fg_color="transparent")
        top_ctrl_row.pack(fill="x")
        btns_card = _card(top_ctrl_row)
        btns_card.pack(side="left")
        btns = ctk.CTkFrame(btns_card, fg_color="transparent")
        btns.pack(padx=10, pady=6)
        self.shuffle_btn = ctk.CTkButton(btns, text="⇄", width=36, height=34, command=self.toggle_shuffle, fg_color=THEME["btn_bg"])
        self.shuffle_btn.pack(side="left", padx=2)
        self.transport_pill = TransportPill(btns, self, 46)
        self.transport_pill.pack(side="left", padx=2)
        self.play_btn = ctk.CTkButton(btns, text="▶", width=60, height=38, corner_radius=19, command=self.toggle_pause, fg_color=s["accent"])
        self.repeat_btn = ctk.CTkButton(btns, text="↻", width=36, height=34, command=self.toggle_repeat, fg_color=THEME["btn_bg"])
        self.repeat_btn.pack(side="left", padx=2)

        # Bucle A-B: [ = A, ] = B, \\ = activar/desactivar
        self.ab_a = None
        self.ab_b = None
        self.ab_on = False
        self._ab_saved = []
        ab = ctk.CTkFrame(btns, fg_color="transparent")
        ab.pack(side="left", padx=(8, 0))
        self.ab_a_btn = ctk.CTkButton(ab, text="A", width=30, height=30, command=self.ab_set_a, fg_color=THEME["btn_bg"])
        self.ab_b_btn = ctk.CTkButton(ab, text="B", width=30, height=30, command=self.ab_set_b, fg_color=THEME["btn_bg"])
        self.ab_loop_btn = ctk.CTkButton(ab, text="⟲ A-B", width=54, height=30, command=self.ab_toggle, fg_color=THEME["btn_bg"])
        self.ab_range_btn = ctk.CTkButton(ab, text="⟲ Repetir tramo", width=124, height=30, command=self.ab_select_start, fg_color=THEME["btn_bg"])
        self.ab_range_btn.pack(side="left", padx=1)
        self._tip(self.ab_range_btn, "Pulsa y arrastra sobre la barra de progreso. Los bordes se pueden mover.")
        _wz = ctk.CTkButton(ab, text="〰", width=32, height=30, command=self.open_wave_zoom, fg_color=THEME["btn_bg"])
        _st = ctk.CTkButton(ab, text="⏱", width=32, height=30, command=self.open_stretch, fg_color=THEME["btn_bg"])
        _st.pack(side="left", padx=1)
        self._tip(_wz, "Forma de onda con zoom")
        self._tip(_st, "Tempo y tono")
        self._tip(self.ab_a_btn, "Marcar inicio A  ( [ )")
        self._tip(self.ab_b_btn, "Marcar fin B  ( ] )")
        self.ab_menu = ctk.CTkOptionMenu(ab, values=[I18N.tr("Bucles…")], width=92, height=30, font=ctk.CTkFont(size=12),
                                         fg_color=THEME["btn_bg"], button_color=THEME["btn_hover"], command=self._ab_menu_pick)
        self.ab_menu.set(I18N.tr("Bucles…"))
        self.ab_menu.pack(side="left", padx=1)

        spec_card = self.spec_card = _card(top_ctrl_row)
        spec_card.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.spec_canvas = tk.Canvas(spec_card, height=int(52 * kbb), bg=s["card_bg"], highlightthickness=0)
        self.spec_canvas.pack(fill="both", expand=True, padx=6, pady=4)

        prog_card = _card(ctrl_frame)
        prog_card.pack(fill="both", expand=True, pady=(6, 0))
        prog = ctk.CTkFrame(prog_card, fg_color="transparent")
        prog.pack(fill="both", expand=True, padx=12, pady=6)
        self.cur_time_lbl = ctk.CTkLabel(prog, text="0:00", font=ctk.CTkFont(family="Menlo", size=12), text_color=s["text_sub"], fg_color="transparent", corner_radius=0, width=44)
        self.cur_time_lbl.pack(side="left")
        self.wave_canvas = tk.Canvas(prog, height=int(44 * self._bar_kt()), bg=s["card_bg"], highlightthickness=0, cursor="hand2")
        self.wave_canvas.pack(side="left", fill="both", expand=True, padx=8)
        self.wave_canvas.bind("<Button-1>", self._wave_press)
        self.wave_canvas.bind("<B1-Motion>", self._wave_drag)
        self.wave_canvas.bind("<ButtonRelease-1>", self._wave_release)
        self.wave_canvas.bind("<Motion>", self._wave_hover)
        self.tot_time_lbl = ctk.CTkLabel(prog, text="0:00", font=ctk.CTkFont(family="Menlo", size=12), text_color=s["text_sub"], fg_color="transparent", corner_radius=0, width=44)
        self.tot_time_lbl.pack(side="left")

        self.main_paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg=s["sash_bg"], sashwidth=5, sashpad=1, opaqueresize=False, sashrelief=tk.FLAT, bd=0)
        self.main_paned.pack(fill="both", expand=True)

        self.col1_frame = ctk.CTkFrame(self.main_paned, fg_color=s["col1_bg"], corner_radius=0)
        lib_hdr_row = ctk.CTkFrame(self.col1_frame, fg_color="transparent")
        lib_hdr_row.pack(fill="x", padx=8, pady=(8, 8))

        self.lib_header_lbl = ctk.CTkLabel(lib_hdr_row, text="Biblioteca", font=ctk.CTkFont(family=FONT_SERIF, size=15, weight="bold"), text_color=s["accent_secondary"])
        self.lib_header_lbl.pack(side="left", padx=(4, 0))

        self.collapse_all_btn = ctk.CTkButton(
            lib_hdr_row,
            text="▸",
            width=30,
            height=22,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=THEME["btn_bg"],
            hover_color=THEME["btn_hover"],
            command=self.toggle_collapse_all_artists
        )
        self.collapse_all_btn.pack(side="right")
        self.wide_lib_btn = ctk.CTkButton(lib_hdr_row, text="⇔", width=30, height=22, font=ctk.CTkFont(size=13, weight="bold"),
                                          fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], command=self.toggle_wide_library)
        self.wide_lib_btn.pack(side="right", padx=(0, 4))
        self._lib_wide = False

        # Filtros de la biblioteca: buscador a todo el ancho de la lista y tres selectores iguales debajo.
        flt = ctk.CTkFrame(self.col1_frame, fg_color="transparent")
        flt.pack(fill="x", padx=8, pady=(0, 8))
        self.lib_filters = flt
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._debounced_search())
        self.search_entry = ctk.CTkEntry(flt, placeholder_text="🔍  Buscar álbum o artista (⌘F)", height=30, corner_radius=15)
        self.search_entry.pack(fill="x", pady=(0, 8))
        def _sync_search(_e=None):
            v = self.search_entry.get()
            if v != self.search_var.get():
                self.search_var.set(v)
        for _ev in ("<KeyRelease>", "<<Paste>>", "<<Cut>>"):
            self.search_entry.bind(_ev, lambda _e: self.after(10, _sync_search), add="+")
        row = ctk.CTkFrame(flt, fg_color="transparent")
        row.pack(fill="x")
        for ci in range(3):
            row.grid_columnconfigure(ci, weight=1, uniform="flt")
        _mk = lambda col, var, vals, cmd: ctk.CTkOptionMenu(
            row, values=[I18N.tr(v) for v in vals], variable=var, command=cmd, height=28, width=60, dynamic_resizing=False,
            font=ctk.CTkFont(size=11), dropdown_font=ctk.CTkFont(size=12),
            fg_color=THEME["btn_bg"], button_color=THEME["btn_hover"])
        self.filter_var = ctk.StringVar(value=I18N.tr("Todos"))
        self.filter_menu = _mk(0, self.filter_var, ["Todos", "★ Favoritos", "Hi-Res (24-bit)", "SACD / CUE"], lambda _: self.load_albums())
        self.sort_var = ctk.StringVar(value=I18N.tr("Artista (Agrupado)"))
        self.sort_menu = _mk(1, self.sort_var, ["Artista (Agrupado)", "Artista (A-Z)", "Álbum (A-Z)", "Año (Recientes)"], lambda _: self.load_albums())
        self.view_var = ctk.StringVar(value=I18N.tr(self.VIEW_NAMES[self.view_mode]))
        self.view_btn = _mk(2, self.view_var, list(self.VIEW_NAMES.values()), self._set_view_from_menu)
        for ci, wd in enumerate((self.filter_menu, self.sort_menu, self.view_btn)):
            wd.grid(row=0, column=ci, sticky="ew", padx=(0 if ci == 0 else 4, 0 if ci == 2 else 4))

        self.letter_bar = tk.Frame(self.col1_frame, bg=s["col1_bg"] if "col1_bg" in s else "#161a22")
        self.letter_bar.pack(side="right", fill="y", padx=(0, 4), pady=4)
        for _i, _ch in enumerate(["#"] + [chr(c) for c in range(65, 91)]):
            _l = tk.Label(self.letter_bar, text=_ch, font=("Helvetica", 9), fg=s["text_sub"], bg=self.letter_bar["bg"], cursor="hand2", padx=0)
            _l.pack(side="top", fill="both", expand=True)
            _l.bind("<Button-1>", lambda _e, c=_ch: self._jump_to_letter(c))
        self.albums_scroll = ctk.CTkScrollableFrame(self.col1_frame, fg_color="transparent")
        self.albums_scroll.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=4)
        self._install_smooth_scroll(self.albums_scroll)
        self.albums_scroll._parent_canvas.bind("<Configure>", self._on_lib_resize, add="+")
        self.bind_all("<TouchpadScroll>", lambda e: _touchpad_scroll(self, e), add="+")
        self._pad_panes(self.main_paned, 6, 8)  # las columnas son tarjetas con margen (todos los add() posteriores lo heredan)
        self.main_paned.add(self.col1_frame, minsize=220, width=345)

        self.col2_paned = tk.PanedWindow(self.main_paned, orient=tk.VERTICAL, bg=s["sash_bg"], sashwidth=5, sashpad=1, opaqueresize=False, sashrelief=tk.FLAT, bd=0)
        self.main_paned.add(self.col2_paned, minsize=350, width=475)

        self.album_top_panel = ctk.CTkFrame(self.col2_paned, fg_color=s["col2_bg"], corner_radius=0)
        self.album_header_frame = ctk.CTkFrame(self.album_top_panel, fg_color="transparent")
        self.album_header_frame.pack(fill="both", expand=True, padx=14, pady=12)

        cover_col = ctk.CTkFrame(self.album_header_frame, fg_color="transparent")
        cover_col.pack(side="left", padx=(0, 12))

        self.vinyl_canvas = tk.Canvas(cover_col, width=int(164 * self._disc_k()), height=int(150 * self._disc_k()), bg=s["col2_bg"], highlightthickness=0)
        self.vinyl_canvas.pack()
        self._vin_hover = False
        self.vinyl_canvas.bind("<Motion>", self._vinyl_motion)
        self.vinyl_canvas.bind("<Leave>", lambda _e: self._vinyl_set_hover(False))
        self.vinyl_canvas.bind("<Button-1>", lambda _e: self.toggle_pause() if self._vin_hover and self.engine.current_track else None)

        cover_btns = ctk.CTkFrame(cover_col, fg_color="transparent")
        cover_btns.pack(pady=(4, 0))
        self.online_cover_btn = ctk.CTkButton(cover_btns, text="Buscar Online", width=76, height=22, font=ctk.CTkFont(size=10), fg_color=s["accent"], hover_color=s["accent_hover"], command=self._on_playing(self.fetch_online_cover))
        self.online_cover_btn.pack(side="left", padx=(0, 4))
        ctk.CTkButton(cover_btns, text="Archivo", width=72, height=22, font=ctk.CTkFont(size=10), fg_color=THEME["btn_bg"], command=self._on_playing(self.change_album_cover)).pack(side="left")

        meta_box = ctk.CTkFrame(self.album_header_frame, fg_color="transparent")
        meta_box.pack(side="left", fill="both", expand=True)

        title_fav_row = ctk.CTkFrame(meta_box, fg_color="transparent")
        title_fav_row.pack(fill="x", pady=(2, 4))
        self.sel_album_title = ctk.CTkLabel(title_fav_row, text="Tu Biblioteca", font=ctk.CTkFont(family=FONT_SERIF, size=19, weight="bold"), wraplength=205, justify="left", anchor="w")
        self.sel_album_title.pack(side="left", fill="x", expand=True)
        self.fav_album_btn = ctk.CTkButton(title_fav_row, text="☆", width=30, height=26, fg_color=THEME["btn_bg"], font=ctk.CTkFont(size=14), command=self._on_playing(self.toggle_album_favorite))
        self.fav_album_btn.pack(side="right", padx=(4, 0))

        self.sel_album_artist = ctk.CTkLabel(meta_box, text="Elige un álbum a la izquierda", text_color=PAL["sub"], font=ctk.CTkFont(size=13), wraplength=235, justify="left", anchor="w")
        self.sel_album_artist.pack(fill="x")
        self.sel_album_year = ctk.CTkLabel(meta_box, text="", text_color=self.skin["accent_secondary"], font=ctk.CTkFont(size=12), anchor="w", justify="left", wraplength=205)
        self.sel_album_year.pack(fill="x", pady=(4, 8))

        action_row = ctk.CTkFrame(meta_box, fg_color="transparent")
        action_row.pack(fill="x", pady=(2, 0))
        self.play_all_btn = ctk.CTkButton(action_row, text="▶ Todo", width=58, height=24, font=ctk.CTkFont(size=11, weight="bold"), fg_color=s["accent"], command=self._on_playing(self.play_entire_album))
        self.play_all_btn.pack(side="left", padx=(0, 4))
        ctk.CTkButton(action_row, text="+ Lista", width=56, height=24, font=ctk.CTkFont(size=11), fg_color=THEME["btn_bg"], command=self._on_playing(self.enqueue_entire_album)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(action_row, text="Editar", width=50, height=24, font=ctk.CTkFont(size=11), fg_color=THEME["btn_bg"], command=self._on_playing(self.open_edit_album)).pack(side="left", padx=(0, 4))
        action_row2 = ctk.CTkFrame(meta_box, fg_color="transparent")  # segunda fila: cabe en el ancho de la cabecera
        action_row2.pack(fill="x", pady=(4, 0))
        ctk.CTkButton(action_row2, text="Finder", width=50, height=24, font=ctk.CTkFont(size=11), fg_color=THEME["btn_bg"], command=self._on_playing(self.reveal_in_finder)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(action_row2, text="☰ Pistas", width=58, height=24, font=ctk.CTkFont(size=11), fg_color=THEME["btn_bg"], command=self._toggle_tracks_panel).pack(side="left", padx=(0, 4))
        ctk.CTkButton(action_row2, text="◈ Vitrina", width=62, height=24, font=ctk.CTkFont(size=11), fg_color=THEME["btn_bg"], command=self._on_playing(self.open_showcase)).pack(side="left")

        self._pad_panes(self.col2_paned, 0, 6)
        self.col2_paned.add(self.album_top_panel, minsize=195, height=int(70 + 150 * self._disc_k()))

        self.tracks_panel = ctk.CTkFrame(self.col2_paned, fg_color=s["col2_bg"], corner_radius=0)
        tree_wrap = tk.Frame(self.tracks_panel, bg=s["col2_bg"])
        tree_wrap.pack(fill="both", expand=True, padx=6, pady=6)

        self.tracks_tree = ttk.Treeview(
            tree_wrap,
            columns=("num", "title", "dur", "fmt"),
            show="headings",
            style="Audiophile.Treeview",
            selectmode="browse"
        )
        self.tracks_tree.heading("num", text="#", anchor="center")
        self.tracks_tree.heading("title", text="Título", anchor="w")
        self.tracks_tree.heading("dur", text="Duración", anchor="e")
        self.tracks_tree.heading("fmt", text="Formato", anchor="e")

        self.tracks_tree.column("num", width=40, minwidth=35, stretch=False, anchor="center")
        self.tracks_tree.column("title", width=245, minwidth=140, stretch=True, anchor="w")
        self.tracks_tree.column("dur", width=80, minwidth=70, stretch=False, anchor="e")
        self.tracks_tree.column("fmt", width=82, minwidth=65, stretch=False, anchor="e")

        tree_scroll = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tracks_tree.yview)
        self.tracks_tree.configure(yscrollcommand=tree_scroll.set)

        self.tracks_tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        self.tracks_tree.bind("<Double-1>", self._on_track_activate)
        self.tracks_tree.bind("<Return>", self._on_track_activate)
        self.tracks_tree.bind("<Button-2>", self._on_track_right_click)
        self.tracks_tree.bind("<Button-3>", self._on_track_right_click)
        self._bind_queue_drag((self.tracks_tree,), lambda: [self.track_row_map[i] for i in self.tracks_tree.selection() if i in self.track_row_map])

        self.col2_paned.add(self.tracks_panel, minsize=200)

        self.col3_frame = ctk.CTkFrame(self.main_paned, fg_color=s["col3_bg"], corner_radius=0)
        self.main_paned.add(self.col3_frame, minsize=380)

        self.tabs = SideTabs(self.col3_frame, bg=s["top_bg"], accent=s["accent"])
        self._init_text_size()
        self.tabs.pack(fill="both", expand=True, padx=10, pady=8)

        self._pane_alias = {}
        self._pane_groups = {}
        self._make_pane_group("Reproducción", "▶", [("Cola & Historial", "tab_queue", "Lista de reproducción"),
                                                    ("Radio Hi-Fi", "tab_radio", "Radio Hi-Fi")])
        self._make_pane_group("Info del álbum", "✦", [("Análisis Gemini", "tab_gemini", "Gemini"),
                                                      ("Reseña", "tab_review", "Reseña"),
                                                      ("Letra", "tab_lyrics", "Letra")])
        _orig_set = self.tabs.set

        def _set_tab(name, _o=_orig_set):
            if name in self._pane_alias:
                group, label = self._pane_alias[name]
                _o(group)
                self._pane_groups[group].set(label)
            else:
                _o(name)
        self.tabs.set = _set_tab
        self.tab_tabs = self.tabs.add("Acordes / Tabs", "♬")
        self.tab_tools = self.tabs.add("Herramientas", "⚙", nav=False)
        self.tab_options = self.tabs.add("Opciones", "☰", nav=False)

        g_bar = ctk.CTkFrame(self.tab_gemini, fg_color="transparent")
        g_bar.pack(fill="x", padx=8, pady=6)

        self.gemini_auto_btn = ctk.CTkButton(
            g_bar,
            text="Analizar Disco (IA)",
            command=self.run_gemini_api_analysis,
            fg_color=s["accent"],
            hover_color=s["accent_hover"],
            height=30,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.gemini_auto_btn.pack(side="left", padx=(0, 5))

        self.gemini_sim_btn = ctk.CTkButton(
            g_bar,
            text="Similares",
            command=self.run_gemini_similar_albums,
            fg_color=THEME["btn_bg"],
            width=76,
            height=30
        )
        self.gemini_sim_btn.pack(side="left", padx=(0, 5))

        ctk.CTkButton(g_bar, text="API Key", command=lambda: GeminiApiKeyDialog(self), fg_color=THEME["btn_bg"], width=66, height=30).pack(side="left", padx=(0, 5))
        ctk.CTkButton(g_bar, text="Guardar", command=self.save_gemini_analysis, fg_color="#374151", width=66, height=30).pack(side="left")

        self.gemini_textbox = ctk.CTkTextbox(self.tab_gemini, font=ctk.CTkFont(size=13), wrap="word", fg_color=PAL["well"], border_width=1, border_color="#262b36")
        self.gemini_textbox.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._configure_rich_text(self.gemini_textbox)

        self._build_guitar_tabs_tab()
        self._build_queue_and_history_tab()
        self._build_radio_tab()

        r_bar = ctk.CTkFrame(self.tab_review, fg_color="transparent")
        r_bar.pack(fill="x", padx=8, pady=6)
        ctk.CTkButton(r_bar, text="Actualizar Reseña Wikipedia", command=lambda: self.fetch_wikipedia_review(force=True), fg_color=THEME["btn_bg"], height=30).pack(side="left")

        self.review_textbox = ctk.CTkTextbox(self.tab_review, font=ctk.CTkFont(size=13), wrap="word", fg_color=PAL["well"])
        self.review_textbox.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._configure_rich_text(self.review_textbox)

        l_bar = ctk.CTkFrame(self.tab_lyrics, fg_color="transparent")
        l_bar.pack(fill="x", padx=8, pady=6)
        ctk.CTkButton(l_bar, text="Actualizar Letra (LRCLIB)", command=lambda: self.fetch_lyrics(force=True), fg_color=THEME["btn_bg"], height=30).pack(side="left")
        self.ly_status_lbl = ctk.CTkLabel(l_bar, text="", text_color=PAL["dim"], font=ctk.CTkFont(size=11))
        self.ly_status_lbl.pack(side="left", padx=8)

        self.lyrics_textbox = ctk.CTkTextbox(self.tab_lyrics, font=ctk.CTkFont(size=14), wrap="word", fg_color=PAL["well"])
        self.lyrics_textbox.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.tabs._on_first_show["Herramientas"] = self._build_tools_tab
        self.tabs._on_first_show["Opciones"] = self._build_options_tab
        self._build_menubar()
        self.after(300, self._install_menu_tips)
        self.vol_slider.configure(progress_color=s["accent"], button_color=s["accent"], button_hover_color=s["accent_hover"])
        for _b in (self.musician_btn, self.settings_btn, self.scan_btn):
            _b.configure(border_width=1, border_color=s["sash_bg"])

    def _build_tools_tab(self):
        """Pestaña 'Herramientas': catálogo de las funciones de la app, con botón para abrirlas."""
        tabs = self.tabs
        catalog = [
            ("Reproducción", [
                ("Motor Bit-Perfect", "Salida sin DSP ni cambios de volumen cuando todo está en plano.", "", lambda: self.open_signal_path(), "Ver ruta"),
                ("Gapless", "Pasa de una pista a la siguiente sin cortes ni silencios.", "", None, ""),
                ("Lista de reproducción y favoritos", "Lista de reproducción, historial y álbumes/pistas favoritas.", "", lambda: tabs.set("Cola & Historial"), "Abrir"),
                ("Mini reproductor", "Ventana compacta con controles y carátula.", "⌘M", lambda: self.enter_mini_mode(), "Abrir"),
                ("Salto ±10 s", "Avanza o retrocede 10 segundos en la pista.", "← →", None, ""),
                ("Teclas multimedia", "Play/pausa, siguiente y anterior desde el teclado y 'Ahora suena' de macOS.", "", None, ""),
            ]),
            ("DSP y sonido", [
                ("Ecualizador de 10 bandas", "Presets y ajuste fino por banda; 'Plano' mantiene el sonido original.", "", lambda: self.open_eq(), "Abrir"),
                ("Convolución (corrección de sala)", "Aplica un filtro de respuesta al impulso (WAV de REW/Dirac). Apagado por defecto; elegir otra vez para desactivar.", "", lambda: self.open_convolution(), "Cargar / quitar"),
                ("EQ paramétrico", "6 bandas con tipo, frecuencia, ganancia y Q libres (pico y shelves), en cascada con el EQ de 10 bandas.", "", lambda: self.open_peq(), "Abrir"),
                ("Crossfeed", "Mezcla suave entre canales para escuchar con auriculares.", "", lambda: self.toggle_crossfeed_quick(), "Alternar"),
                ("ReplayGain", "Iguala el volumen entre pistas sin comprimir.", "", lambda: self.toggle_replaygain(), "Alternar"),
                ("Dither TPDF", "Evita la distorsión de cuantización cuando el volumen o el DSP modifican la señal. Apagado por defecto; con volumen 100 % y sin DSP nunca actúa.", "", lambda: self.toggle_dither(), "Alternar"),
                ("Balance L/R", "Ajusta el balance entre canal izquierdo y derecho (en el ecualizador).", "", lambda: self.open_eq(), "Abrir"),
                ("Modo exclusivo (Hog Mode)", "Reserva el DAC actual solo para esta app (CoreAudio). Apagado por defecto; vuelve a pulsar para soltarlo.", "", lambda: self.toggle_hog(), "Alternar"),
                ("Selector de salida", "Elige el DAC o dispositivo de audio (barra inferior).", "", None, ""),
            ]),
            ("Visualización", [
                ("Forma de onda", "Barra de progreso con la forma de onda; clic para saltar.", "", None, ""),
                ("Espectro y vúmetros", "Analizador de espectro y vúmetros en tiempo real.", "", None, ""),
                ("📊 VU XL", "Vúmetro analógico gigante en ventana propia.", "", lambda: self.open_vu_xl(), "Abrir"),
                ("Vinilo / carátula", "Disco de vinilo giratorio o carátula según el skin.", "", None, ""),
                ("Skins", "Temas claros y oscuros (pestaña Opciones).", "", None, ""),
                ("Rango dinámico (DR)", "Puntuación de rango dinámico de cada pista, junto a los datos técnicos.", "", None, ""),
            ]),
            ("Biblioteca", [
                ("Escaneo de carpetas", "Importa tu música: FLAC, WAV, AIFF, MP3, M4A, APE, WV, DSD, CUE e ISO (SACD).", "", lambda: self.choose_and_scan(), "Elegir carpeta"),
                ("Carátulas", "Busca las carátulas que faltan en iTunes y en la carpeta del álbum.", "", lambda: self.batch_fetch_missing_covers(), "Buscar"),
                ("Lista / Cuadrícula", "Cambia la forma de ver tus álbumes.", "", lambda: self.toggle_view_mode(), "Cambiar"),
                ("Búsqueda y filtros", "Busca por texto y filtra por favoritos, Hi-Res o SACD/CUE.", "⌘F", lambda: self.search_entry.focus_set(), "Ir a buscar"),
                ("Editar álbum", "Cambia artista, título y año.", "", None, ""),
                ("MusicBrainz", "Consulta (solo lectura, bajo demanda) sello, fechas, país y otras ediciones del álbum seleccionado. No modifica nada.", "", lambda: self.open_musicbrainz(), "Consultar"),
                ("Detector de falso hi-res", "Analiza el espectro de la pista actual y avisa si parece un CD reescalado o con pérdida.", "", lambda: self.open_fake_hires(), "Analizar"),
            ]),
            ("Online e IA", [
                ("Análisis Gemini", "Ficha técnica y guía de escucha generadas con IA.", "", lambda: tabs.set("Análisis Gemini"), "Abrir"),
                ("Reseña Wikipedia", "Reseña del álbum desde Wikipedia.", "", lambda: tabs.set("Reseña"), "Abrir"),
                ("Letras", "Letras desde LRCLIB.", "", lambda: tabs.set("Letra"), "Abrir"),
                ("Acordes / Tabs", "Busca tablaturas, transpón y desplaza automáticamente.", "", lambda: tabs.set("Acordes / Tabs"), "Abrir"),
                ("Radio Hi-Fi", "Emisoras de alta calidad en directo.", "", lambda: tabs.set("Radio Hi-Fi"), "Abrir"),
            ]),
            ("Músicos", [
                ("Tempo y tono", "Cambia el tempo sin alterar el tono (y al revés) con Rubberband, más modo práctica con bucle A-B. Apagado por defecto: no afecta al bit-perfect.", "", lambda: self.open_stretch(), "Abrir"),
                ("Forma de onda con zoom", "Ventana con la onda ampliada que sigue al cursor (4–120 s), clic para saltar y muestra el bucle A-B.", "", lambda: self.open_wave_zoom(), "Abrir"),
                ("Metrónomo y cuenta atrás", "Click con el BPM de la pista (o tap), compás 2/3/4/6 y cuenta de 4 antes de reproducir desde A.", "", lambda: self.open_metronome(), "Abrir"),
                ("Exportar bucle A-B", "Guarda el tramo A-B (con el tempo/tono activos) en un WAV nuevo de 24 bits; no modifica el original.", "", lambda: self.export_loop(), "Exportar"),
                ("BPM y tonalidad", "Estima el tempo y la tonalidad de la pista sonando o seleccionada (análisis local, sin conexión).", "", lambda: self.open_bpm_key(), "Analizar"),
                ("Constructor armónico", "Escribe (o toma de la pestaña Tabs) los acordes o notas del archivo y construye la tonalidad, la escala, la progresión en números romanos, los siguientes acordes habituales, la cejilla y los diagramas de mástil (abiertos y CAGED).", "", lambda: self.open_chord_builder(), "Abrir"),
                ("Afinador", "Afinador cromático con micrófono o entrada de línea: nota, cents, A4 ajustable y presets de guitarra, bajo y ukelele.", "", lambda: self.open_tuner(), "Abrir"),
            ]),
            ("Exportar", [
            ]),
        ]

        scroll = ctk.CTkScrollableFrame(self.tab_tools, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=4)
        self._install_smooth_scroll(scroll)

        ctk.CTkLabel(scroll, text="Guía de herramientas", font=ctk.CTkFont(family=FONT_SERIF, size=18, weight="bold"), text_color=PAL["txt"], anchor="w").pack(fill="x", padx=8, pady=(4, 0))
        ctk.CTkLabel(scroll, text="Qué hace cada herramienta. Haz clic en una para abrirla.", text_color=PAL["sub"], font=ctk.CTkFont(size=12), anchor="w", wraplength=330, justify="left").pack(fill="x", padx=6, pady=(0, 6))

        # Solo herramientas que ABREN algo (los ajustes viven en la pestaña Opciones). Widgets tk ligeros: carga rápida.
        skip = {"Lista de reproducción y favoritos", "Crossfeed", "ReplayGain", "Dither TPDF", "Modo exclusivo (Hog Mode)", "Escaneo de carpetas",
                "Lista / Cuadrícula", "Búsqueda y filtros", "Análisis Gemini", "Reseña Wikipedia", "Letras", "Acordes / Tabs",
                "Radio Hi-Fi", "Exportar FLAC sin pérdida", "Balance L/R", "Mini reproductor"}
        s = self.skin
        for cat, items in catalog:
            items = [i for i in items if i[3] and i[0] not in skip]
            if not items:
                continue
            tk.Label(scroll, text=I18N.tr(cat).upper(), font=("Helvetica", 11, "bold"), fg=PAL["sub"], bg=s["col3_bg"], anchor="w").pack(fill="x", padx=8, pady=(16, 4))
            for name, desc, shortcut, action, btn_text in items:
                # filas planas (sin caja): título, descripción y separador fino; resalta al pasar el ratón
                row = tk.Frame(scroll, bg=s["col3_bg"], cursor="hand2")
                row.pack(fill="x", padx=0, pady=0)
                tk.Label(row, text=I18N.tr(name) + (f"   {shortcut}" if shortcut else ""), font=("Helvetica", 13, "bold"), fg=PAL["txt"], bg=s["col3_bg"], anchor="w").pack(fill="x", padx=8, pady=(8, 0))
                tk.Label(row, text=I18N.tr(desc), font=("Helvetica", 11), fg=PAL["sub"], bg=s["col3_bg"], anchor="w", justify="left", wraplength=300).pack(fill="x", padx=8, pady=(0, 8))
                tk.Frame(row, height=1, bg=PAL["row"]).pack(fill="x", padx=8)
                kids = (row,) + tuple(row.winfo_children())
                for w in kids:
                    w.bind("<Button-1>", lambda e, a=action: a())
                    w.bind("<Enter>", lambda e, k=kids: [x.configure(bg=PAL["row"]) for x in k[:3]])
                    w.bind("<Leave>", lambda e, k=kids, b=s["col3_bg"]: [x.configure(bg=b) for x in k[:3]])
                    self._tip(w, TOOL_TIPS.get(TOOL_ALIASES.get(name, name), "Haz clic para abrir."))

    def _build_options_tab(self):
        """Ajustes por secciones. Único lugar de las preferencias (antes repartidas entre «⋯ Más», Opciones y «Avanzado»)."""
        s = self.skin
        scroll = ctk.CTkScrollableFrame(self.tab_options, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=4)
        self._install_smooth_scroll(scroll)

        def section(txt):
            ctk.CTkLabel(scroll, text=I18N.tr(txt), font=ctk.CTkFont(family=FONT_SERIF, size=14, weight="bold"), text_color=PAL["head"], anchor="w").pack(fill="x", padx=12, pady=(14, 4))

        def menu(txt, values, cur, cmd):
            fr = ctk.CTkFrame(scroll, fg_color="transparent"); fr.pack(fill="x", padx=12, pady=3)
            lb = ctk.CTkLabel(fr, text=txt, text_color=PAL["txt"], font=ctk.CTkFont(size=13))
            lb.pack(side="left")
            shown = {I18N.tr(v): v for v in values}  # se muestra traducido; la lógica recibe el valor original
            om = ctk.CTkOptionMenu(fr, values=list(shown), command=lambda v: cmd(shown.get(v, v)), width=150, height=30, fg_color=THEME["btn_bg"], button_color=THEME["btn_hover"])
            om.set(I18N.tr(cur)); om.pack(side="right")
            tip = SETTINGS_TIPS.get(txt, SETTINGS_TIPS["Idioma"])  # la única etiqueta con clave t() es la de idioma
            for w in (lb, om):
                self._tip(w, tip)

        def switch(txt, value, cmd):
            sw = ctk.CTkSwitch(scroll, text=txt, command=cmd, progress_color=s["accent"], text_color=PAL["txt"])
            if value:
                sw.select()
            sw.pack(anchor="w", padx=12, pady=5)
            self._tip(sw, SETTINGS_TIPS[txt])
            return sw

        def button(txt, cmd):
            b = ctk.CTkButton(scroll, text=txt, command=cmd, height=30, anchor="w", fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], text_color=PAL["txt"])
            b.pack(fill="x", padx=12, pady=3)
            self._tip(b, SETTINGS_TIPS[txt])

        section("Apariencia")
        menu("Skin", list(SKINS), self.current_skin_name, self._change_skin)
        menu("Tamaño", ["Normal", "Grande", "Enorme"], self._size_label(), self._set_size_preset)
        menu("Estilo de reproductor", ["Vinilo", "Carátula", "Cassette"], {"vinilo": "Vinilo", "caratula": "Carátula", "cassette": "Cassette"}.get(self.player_style, "Vinilo"), self._set_player_style)
        menu("Barra de tiempo", ["Onda", "Línea"], "Onda" if self.visual_mode == "onda" else "Línea", self._set_visual_mode)
        menu("Vúmetros", ["Aguja", "LED"], "LED" if self.vu_style == "led" else "Aguja", self._set_vu_style)
        menu("Vista de álbumes", list(self.VIEW_NAMES.values()), self.VIEW_NAMES.get(self.view_mode, "Lista"), self._set_view_from_menu)
        button("Personalizar accesos directos…", self._customize_shortcuts)

        section("Sonido")
        eng = self.engine
        switch("Crossfeed (auriculares)", eng.eq.crossfeed_enabled, self.toggle_crossfeed_quick)
        switch("ReplayGain (cicla pista / álbum)", eng.replaygain_enabled, self.toggle_replaygain)
        switch("Dither TPDF", eng.dither_enabled, self.toggle_dither)
        switch("Modo exclusivo (Hog Mode)", getattr(self, "_hog_dev", None) is not None, self.toggle_hog)

        section("Biblioteca")
        button("Carpeta de música…", self.choose_and_scan)
        button("Re-escanear última carpeta", lambda: self.start_scan(self._last_folder) if self._last_folder else None)
        button("Forzar re-escaneo completo", self.force_full_rescan)
        button("Buscar carátulas faltantes", self.batch_fetch_missing_covers)
        switch("Vigilar carpeta (cada 10 min)", get_setting("watch_folder", "0") == "1", self.toggle_watch_folder)

        section("Letras e inteligencia artificial")
        self.ai_status_lbl = ctk.CTkLabel(scroll, text=ai_status_text(), text_color=PAL["sub"], font=ctk.CTkFont(size=12), anchor="w", justify="left", wraplength=300)
        self.ai_status_lbl.pack(fill="x", padx=12)
        button("Configurar IA…", lambda: AISettingsDialog(self))
        menu("Traducir letras a", list(self.LYRICS_LANGS), next((n for n, c in self.LYRICS_LANGS.items() if c == self._lyrics_target()), "Español"), self._set_lyrics_target)
        _tsw = switch("Traducir letras (online, opcional)", get_setting("lyrics_translate", "0") == "1", None)
        _tsw.configure(command=lambda: self._toggle_lyrics_translate(_tsw))

        section("Idioma y licencia")
        _langs = {name: code for code, name in I18N.LANGS.items()}
        menu(t("menu.lang"), list(_langs), I18N.LANGS[I18N.get_lang()], lambda v: self._set_ui_language(_langs[v]))
        self.after(60, self._fix_text_contrast)

    def _size_label(self):
        d = int(get_setting("disc_scale", "140"))
        return "Normal" if d <= 100 else ("Enorme" if d >= 180 else "Grande")

    def _set_size_preset(self, name):
        d, b = {"Normal": (100, 100), "Grande": (140, 120), "Enorme": (180, 145)}[name]
        save_setting("disc_scale", str(d)); save_setting("bar_scale", str(b))
        self._style_cards()
        self._apply_size_settings()

    # Accesos sin duplicados: las vistas viven en «Vistas ▾» (arriba) y el bucle A-B en la tarjeta de transporte.
    SHORTCUT_DEFAULT = ["eq", "style"]
    SHORTCUT_TIPS = {"views": "Cambiar de vista: minimalista, reproductor, pantalla completa o mini", "eq": "Ecualizador de 10 bandas", "stretch": "Tempo y tono sin cambiar el otro",
                     "ab": "Repetir un tramo A-B  ( [  ]  \\ )", "metronome": "Metrónomo", "tuner": "Afinador cromático", "style": "Estilo del reproductor: vinilo, carátula o cassette",
                     "wavezoom": "Forma de onda con zoom", "chords": "Constructor armónico", "vuxl": "Vúmetros grandes", "playermode": "Modo reproductor a pantalla completa  (F11)",
                     "playerview": "Vista reproductor en la ventana  (⌘⇧V)", "minimal": "Vista minimalista: biblioteca + disco  (⌘⇧M)"}

    def _tip(self, widget, text):
        """Ayuda al dejar el ratón sobre un control (600 ms). Colores invertidos respecto a la skin: siempre legible."""
        if getattr(widget, "_tip_set", False):
            widget._tip_text = text
            return
        widget._tip_set = True
        widget._tip_text = text
        st = {"job": None, "win": None}

        def hide(_e=None):
            if st["job"]:
                try:
                    widget.after_cancel(st["job"])
                except Exception:
                    pass
                st["job"] = None
            if st["win"] is not None:
                try:
                    st["win"].destroy()
                except Exception:
                    pass
                st["win"] = None

        def show():
            st["job"] = None
            try:
                if not widget.winfo_exists() or not widget.winfo_ismapped():
                    return
                bg, fg = PAL["txt"], self.skin["card_bg"]
                w = tk.Toplevel(widget)
                w.wm_overrideredirect(True)
                w.attributes("-topmost", True)
                fr = tk.Frame(w, bg=bg, highlightthickness=1, highlightbackground=_mix(bg, fg, 0.35))
                fr.pack()
                tk.Label(fr, text=I18N.tr(widget._tip_text), bg=bg, fg=fg, font=(FONT_SANS, 11), padx=9, pady=5, justify="left", wraplength=280).pack()
                w.update_idletasks()
                x = widget.winfo_rootx()
                y = widget.winfo_rooty() + widget.winfo_height() + 6
                if y + w.winfo_reqheight() > widget.winfo_screenheight() - 8:
                    y = widget.winfo_rooty() - w.winfo_reqheight() - 6
                x = max(4, min(x, widget.winfo_screenwidth() - w.winfo_reqwidth() - 4))
                w.wm_geometry(f"+{x}+{y}")
                w.lift()
                w.attributes("-topmost", True)
                st["win"] = w
            except Exception:
                pass

        widget._tip_show = show
        widget._tip_hide = hide
        widget.bind("<Enter>", lambda _e: (hide(), st.__setitem__("job", widget.after(600, show))), add="+")
        widget.bind("<Leave>", hide, add="+")
        widget.bind("<Button-1>", hide, add="+")
        widget.bind("<Destroy>", hide, add="+")

    # ---- menús contextuales (clic derecho) y ayudas por defecto ----
    def _themed_menu(self, parent=None):
        sk = self.skin
        return tk.Menu(parent or self, tearoff=0, bg=PAL["row"], fg=PAL["txt"], activebackground=sk["accent"], activeforeground="#ffffff",
                       disabledforeground=PAL["dim"], font=(FONT_SANS, 12))

    def _ctx(self, widgets, builder):
        """Enlaza clic derecho (y Ctrl+clic) en los widgets; builder(event) → tk.Menu o None."""
        def handler(e):
            try:
                m = builder(e)
                if m is not None:
                    try:
                        m.tk_popup(e.x_root, e.y_root)
                    finally:
                        m.grab_release()
            except Exception as ex:
                print("menú contextual:", ex)
            return "break"
        for w in widgets:
            for seq in ("<Button-2>", "<Button-3>", "<Control-Button-1>"):
                w.bind(seq, handler, add="+")

    def _ctx_album(self, aid):
        self.select_album(aid)
        m = self._themed_menu()
        m.add_command(label="▶  Reproducir álbum", command=self.play_entire_album)
        m.add_command(label="+  Añadir al final de la lista", command=lambda: (self.play_queue.extend(self._album_tracks_db(aid)), self._refresh_queue_view(), self._schedule_gapless_preload(), self.tabs.set("Cola & Historial")))
        m.add_separator()
        m.add_command(label="★  Favorito (sí/no)", command=self.toggle_album_favorite)
        m.add_command(label="◈  Vitrina del álbum", command=self.open_showcase)
        m.add_command(label="⌕  Buscar carátula online", command=self.fetch_online_cover)
        m.add_separator()
        m.add_command(label="Mostrar en Finder", command=self.reveal_in_finder)
        m.add_command(label="Editar datos…", command=self.open_edit_album)
        return m

    def _ctx_queue(self, idx):
        tr = self.play_queue[idx]
        m = self._themed_menu()
        m.add_command(label="▶  Reproducir ahora", command=lambda: self._play_queue_index(idx))
        m.add_command(label="↳  Reproducir a continuación", command=lambda: self._move_in_queue_next(idx))
        m.add_command(label="✕  Quitar de la lista", command=lambda: self._remove_from_queue(idx))
        m.add_separator()
        m.add_command(label="☆  Favorita (sí/no)", command=lambda: self._toggle_track_favorite(tr))
        if tr.get("album_id") is not None:
            m.add_command(label="Ir al álbum en la biblioteca", command=lambda: self.select_album(tr["album_id"]))
        return m

    def _move_in_queue_next(self, idx):
        if idx < 0 or idx >= len(self.play_queue) or idx == self.queue_index:
            return
        tr = self.play_queue.pop(idx)
        if idx < self.queue_index:
            self.queue_index -= 1
        self.play_queue.insert(max(0, self.queue_index + 1), tr)
        self._refresh_queue_view()
        self._schedule_gapless_preload()

    def _go_playing_album(self, showcase=False):
        aid = self.disc_album_id
        if aid is None:
            return
        self.select_album(aid)
        if showcase:
            self.open_showcase()

    def _reveal_current_track(self):
        tr = self.engine.current_track
        fp = (tr or {}).get("file_path", "")
        fp = fp.split("::")[0]
        if fp and os.path.exists(fp):
            subprocess.run(["open", "-R", fp])

    def _ctx_playing(self, _e=None):
        """Menú para el disco y la tarjeta «ahora suena»."""
        m = self._themed_menu()
        has = bool(self.engine.current_track)
        m.add_command(label="⏯  Reproducir / pausar", command=self.toggle_pause)
        m.add_command(label="⏮  Anterior", command=self.prev_track)
        m.add_command(label="⏭  Siguiente", command=self.next_track)
        m.add_separator()
        m.add_command(label="♡  Pista favorita (sí/no)", command=self._quick_fav, state="normal" if has else "disabled")
        m.add_command(label="Ir al álbum que suena", command=self._go_playing_album, state="normal" if has else "disabled")
        m.add_command(label="◈  Vitrina del álbum que suena", command=lambda: self._go_playing_album(True), state="normal" if has else "disabled")
        m.add_command(label="Mostrar archivo en Finder", command=self._reveal_current_track, state="normal" if has else "disabled")
        m.add_separator()
        st = self._themed_menu(m)
        for lab in ("Vinilo", "Carátula", "Cassette"):
            st.add_command(label=lab, command=lambda l=lab: self._set_player_style(l))
        m.add_cascade(label="Estilo del reproductor", menu=st)
        m.add_command(label="⛶  Modo reproductor (pantalla completa)", command=self.open_player_mode)
        m.add_command(label="◱  Mini reproductor", command=self.enter_mini_mode)
        return m

    def _ctx_wave(self, _e=None):
        m = self._themed_menu()
        m.add_command(label="⟲  Elegir tramo arrastrando", command=self.ab_select_start)
        m.add_command(label="Barra como línea" if self.visual_mode == "onda" else "Barra como onda",
                      command=lambda: self._set_visual_mode("Línea" if self.visual_mode == "onda" else "Onda"))
        m.add_separator()
        m.add_command(label="Marcar A aquí (posición actual)", command=self.ab_set_a)
        m.add_command(label="Marcar B aquí (posición actual)", command=self.ab_set_b)
        m.add_command(label="⟲  Activar / desactivar bucle A-B", command=self.ab_toggle)
        m.add_command(label="Quitar bucle", command=self.ab_clear)
        m.add_separator()
        m.add_command(label="〰  Onda con zoom", command=self.open_wave_zoom)
        m.add_command(label="BPM y tonalidad", command=self.open_bpm_key)
        m.add_command(label="⏱  Tempo y tono", command=self.open_stretch)
        return m

    def _ctx_vu(self, _e=None):
        m = self._themed_menu()
        m.add_command(label="Vúmetros grandes (VU XL)", command=self.open_vu_xl)
        m.add_command(label="Estilo: aguja", command=lambda: self._set_vu_style("Aguja"))
        m.add_command(label="Estilo: LED", command=lambda: self._set_vu_style("LED"))
        m.add_separator()
        m.add_command(label="Ruta de la señal", command=self.open_signal_path)
        m.add_command(label="Crossfeed (sí/no)", command=self.toggle_crossfeed_quick)
        m.add_command(label="ReplayGain (cicla)", command=self.toggle_replaygain)
        return m

    def _ctx_spec(self, _e=None):
        m = self._themed_menu()
        m.add_command(label="🎚  Ecualizador", command=self.open_eq)
        m.add_command(label="Ecualizador paramétrico", command=self.open_peq)
        m.add_command(label="Ruta de la señal", command=self.open_signal_path)
        return m

    TIP_BY_TEXT = {
        "⇄": "Aleatorio", "⏮": "Pista anterior", "⏭": "Pista siguiente", "↻": "Repetir (apagado / lista / pista)",
        "A": "Marcar inicio A del bucle  ( [ )", "B": "Marcar fin B del bucle  ( ] )", "⟲ A-B": "Activar o quitar el bucle A-B  ( \\ )",
        "〰": "Forma de onda con zoom", "⏱": "Tempo y tono sin cambiar el otro",
        "▶ Todo": "Reproducir el álbum completo", "+ Lista": "Añadir el álbum al final de la lista de reproducción",
        "Editar": "Editar título, artista, año y carátula", "Finder": "Mostrar la carpeta del álbum en Finder",
        "☰ Pistas": "Mostrar u ocultar la tabla de pistas", "◈ Vitrina": "Vitrina: funda 3D, disco, contraportada y librito",
        "Buscar Online": "Buscar la carátula en internet (iTunes)", "Archivo": "Elegir la carátula desde un archivo",
        "Carpeta": "Elegir la carpeta de música y escanearla", "⇔": "Ensanchar la biblioteca / volver", "▸": "Colapsar o expandir a todos los artistas",
        "◂": "Mostrar u ocultar la biblioteca", "🛠": "Herramientas", "⚙": "Opciones", "★": "Álbum favorito (sí/no)", "☆": "Álbum favorito (sí/no)",
        "Limpiar lista": "Vaciar la lista de reproducción", "XF": "Crossfeed (mezcla suave L/R para auriculares)", "RG": "ReplayGain (nivela el volumen)",
        "⋯ Más": "Más acciones: mini, carátulas, re-escaneo, skin…", "⛶ Reproductor": "Modo reproductor a pantalla completa  (F11)",
    }

    def _install_help_and_menus(self):
        """Ayudas por defecto (por texto del botón) y menús de clic derecho en los controles principales."""
        try:
            def walk(w):
                try:
                    if isinstance(w, ctk.CTkButton) and not getattr(w, "_tip_set", False):
                        t = str(w.cget("text")).strip()
                        tip = self.TIP_BY_TEXT.get(t) or self.TIP_BY_TEXT.get(t.replace("  ", " "))
                        if tip:
                            self._tip(w, tip)
                except Exception:
                    pass
                for ch in w.winfo_children():
                    walk(ch)
            walk(self)
            for attr, tip in (("play_btn", "Reproducir / pausar  (espacio)"), ("vol_slider", "Volumen"), ("device_menu", "Salida de audio"),
                              ("search_entry", "Buscar por álbum, artista, compositor… (⌘F)"), ("wave_canvas", "Clic o arrastre para saltar en la canción · clic derecho: bucles y análisis"),
                              ("spec_canvas", "Espectro de frecuencias · clic derecho: ecualizador y ruta"), ("np_cover_label", "Carátula de lo que suena · clic derecho: acciones"),
                              ("signal_path_btn", "Ruta de la señal: pulsa para ver el detalle"), ("fav_album_btn", "Álbum favorito (sí/no)"),
                              ("vinyl_canvas", "Clic: reproducir / pausar · clic derecho: acciones del disco")):
                w = getattr(self, attr, None)
                if w is not None:
                    self._tip(w, tip)
            if getattr(self, "_ctx_done", False):
                return
            self._ctx_done = True
            self._ctx((self.vinyl_canvas, self.np_cover_label, self.np_title, self.np_artist, self.np_frame), self._ctx_playing)
            self._ctx((self.wave_canvas,), self._ctx_wave)
            self._ctx((self.vu_canvas,), self._ctx_vu)
            self._ctx((self.spec_canvas,), self._ctx_spec)
        except Exception as e:
            print("ayudas/menús:", e)

    def _shortcut_catalog(self):
        cat = self._shortcut_catalog_raw()
        for k, f in ("eq", "eq_adv"), ("peq", "eq_adv"), ("stretch", "stretch"), ("ab", "ab_loop"), ("vuxl", "vu_analog"), ("chords", "chords"):
            pass
        return cat

    def _shortcut_catalog_raw(self):
        return {
            "eq": ("🎚 Ecualizador", self.open_eq), "style": ("🎞 Estilo ▾", lambda: self._popup_menu("style")),
            "vu": ("📶 Vúmetros ▾", lambda: self._popup_menu("vu")), "stretch": ("⏱ Tempo/Tono", self.open_stretch),
            "tuner": ("Afinador", self.open_tuner), "metronome": ("♩ Metrónomo", self.open_metronome),
            "chords": ("♯ Acordes", self.open_chord_builder), "wavezoom": ("〰 Onda zoom", self.open_wave_zoom),
            "bpm": ("BPM/Tono", self.open_bpm_key), "peq": ("EQ param.", self.open_peq), "vuxl": ("VU XL", self.open_vu_xl),
            "signal": ("Ruta señal", self.open_signal_path), "skin": ("🎨 Skin ▾", lambda: self._popup_menu("skin")),
        }

    # ---- v79: una sola definición de menús para los botones superiores y la barra de menús de macOS
    def _menu_items(self, kind):
        """Lista de (texto, comando); None = separador; (texto, [items]) = submenú."""
        if kind == "views":
            return [("Pantalla completa  (F11)", self.open_player_mode), ("Reproductor en la ventana  (⌘⇧V)", self.open_player_view),
                    ("Minimalista  (⌘⇧M)", self.open_minimal_view), ("Mini reproductor  (⌘M)", self.enter_mini_mode), None,
                    ("Vitrina del álbum (funda 3D, disco…)", self._on_playing(self.open_showcase))]
        if kind == "sound":
            return [("Ecualizador de 10 bandas", self.open_eq), ("Ecualizador paramétrico", self.open_peq),
                    ("Convolución (corrección de sala)…", self.open_convolution), ("Vúmetros grandes (VU XL)", self.open_vu_xl), None,
                    ("Ruta de la señal", self.open_signal_path)]
        if kind == "musician":
            return [("Afinador", self.open_tuner), ("Metrónomo", self.open_metronome), ("Constructor armónico (acordes)", self.open_chord_builder), None,
                    ("Tempo y tono", self.open_stretch), ("Bucle A-B  (activar / desactivar)", self.ab_toggle), ("Exportar bucle A-B…", self.export_loop), None,
                    ("Forma de onda con zoom", self.open_wave_zoom), ("BPM y tonalidad", self.open_bpm_key)]
        if kind == "analysis":
            return [("Detector de falso hi-res", self.open_fake_hires), ("Consultar MusicBrainz", self.open_musicbrainz)]
        if kind == "tools":
            return [("Sonido", self._menu_items("sound")), ("Músico", self._menu_items("musician")),
                    ("Análisis del álbum", self._menu_items("analysis")), None,
                    ("Guía de herramientas…", lambda: self.tabs.set("Herramientas"))]
        if kind == "file":
            return [("Carpeta de música…", self.choose_and_scan),
                    ("Re-escanear última carpeta", lambda: self.start_scan(self._last_folder) if self._last_folder else None),
                    ("Forzar re-escaneo completo", self.force_full_rescan), ("Vigilar carpeta (sí/no)", self.toggle_watch_folder), None,
                    ("Buscar carátulas faltantes", self.batch_fetch_missing_covers)]
        if kind == "playback":
            return [("Reproducir / pausar  (espacio)", self.toggle_pause), ("Anterior", self.prev_track), ("Siguiente", self.next_track),
                    ("Pista favorita (sí/no)", self._quick_fav), None,
                    ("Aleatorio (sí/no)", self.toggle_shuffle), ("Repetir (cicla)", self.toggle_repeat), None,
                    ("Marcar A aquí  ( [ )", self.ab_set_a), ("Marcar B aquí  ( ] )", self.ab_set_b),
                    ("Elegir tramo arrastrando", self.ab_select_start),
                    ("Activar / desactivar bucle A-B", self.ab_toggle), ("Quitar bucle", self.ab_clear), None,
                    ("Crossfeed (sí/no)", self.toggle_crossfeed_quick), ("ReplayGain (cicla)", self.toggle_replaygain),
                    ("Dither TPDF (sí/no)", self.toggle_dither), ("Modo exclusivo (sí/no)", self.toggle_hog)]
        if kind == "window":
            return self._menu_items("views") + [None, ("Biblioteca: mostrar u ocultar  (⌘L)", self.toggle_sidebar_panel),
                    ("Columna derecha: mostrar u ocultar  (⌘⇧L)", self.toggle_right_panel), None,
                    ("Lista de reproducción", lambda: self.tabs.set("Cola & Historial")), ("Radio Hi-Fi", lambda: self.tabs.set("Radio Hi-Fi")),
                    ("Información del álbum", lambda: self.tabs.set("Análisis Gemini")), ("Letra", lambda: self.tabs.set("Letra")),
                    ("Acordes / Tabs", lambda: self.tabs.set("Acordes / Tabs")), None,
                    ("Ajustes…  (⌘,)", lambda: self.tabs.set("Opciones"))]
        if kind == "skin":
            return [(n, lambda n=n: self._change_skin(n)) for n in SKINS]
        if kind == "style":
            return [(n, lambda n=n: self._set_player_style(n)) for n in ("Vinilo", "Carátula", "Cassette")]
        if kind == "vu":
            return [(n, lambda n=n: self._set_vu_style(n)) for n in ("Aguja", "LED")]
        return []

    def _fill_menu(self, menu, items):
        for it in items:
            if it is None:
                menu.add_separator()
            elif isinstance(it[1], list):
                sub = tk.Menu(menu, tearoff=0)
                self._fill_menu(sub, it[1])
                menu.add_cascade(label=it[0], menu=sub)
            else:
                menu.add_command(label=it[0], command=it[1])

    def _popup_menu(self, kind, anchor=None):
        m = tk.Menu(self, tearoff=0)
        self._fill_menu(m, self._menu_items(kind))
        try:
            if anchor is not None:
                m.tk_popup(anchor.winfo_rootx(), anchor.winfo_rooty() + anchor.winfo_height() + 2)
            else:
                m.tk_popup(self.winfo_pointerx(), self.winfo_pointery() - 10)
        finally:
            m.grab_release()

    # ---- v88: tamaño de texto y contraste de la columna derecha ----
    def _init_text_size(self):
        try:
            self.col3_k = max(A11Y.K_MIN, min(A11Y.K_MAX, float(get_setting("col3_text_scale", "1.0"))))
        except ValueError:
            self.col3_k = 1.0
        nav = self.tabs._nav
        first = nav.winfo_children()[0] if nav.winfo_children() else None
        for text, step, tip in (("A+", 1, "Texto más grande (⌘+)"), ("A−", -1, "Texto más pequeño (⌘−)")):
            b = ctk.CTkButton(nav, text=text, width=26, height=26, corner_radius=8, fg_color="transparent",
                              hover_color=THEME["btn_hover"], text_color=PAL["txt"], font=ctk.CTkFont(size=12, weight="bold"),
                              border_spacing=0, command=lambda st=step: self._set_text_size(st))
            b.pack(side="right", padx=(0, 2), **({"before": first} if first else {}))
            self._tip(b, tip)
        for seq, step in (("<Command-plus>", 1), ("<Command-equal>", 1), ("<Command-minus>", -1), ("<Command-0>", 0)):
            self.bind_all(seq, lambda _e, st=step: self._set_text_size(st))
        self.after(900, self._a11y_tick)

    def _set_text_size(self, step: int):
        k = 1.0 if step == 0 else round(self.col3_k + step * A11Y.K_STEP, 2)
        k = max(A11Y.K_MIN, min(A11Y.K_MAX, k))
        changed, self.col3_k = k != self.col3_k, k
        self._show_text_size()  # respuesta inmediata; el texto se aplica una sola vez al dejar de pulsar
        if not changed:
            return
        if getattr(self, "_size_job", None):
            self.after_cancel(self._size_job)
        self._size_job = self.after(220, self._apply_text_size)

    def _show_text_size(self):
        lbl = getattr(self, "_size_hint", None)
        if lbl is None or not lbl.winfo_exists():
            lbl = self._size_hint = tk.Label(self.col3_frame, font=("Helvetica", 13, "bold"), padx=10, pady=4, bd=0)
            lbl._a11y_skip = True
        lbl.configure(text=f"Aa  {round(self.col3_k * 100)}%", bg=PAL["txt"], fg=self.skin["card_bg"])
        lbl.place(relx=1.0, x=-14, y=54, anchor="ne")
        lbl.lift()
        if getattr(self, "_hint_job", None):
            self.after_cancel(self._hint_job)
        self._hint_job = self.after(1400, lbl.place_forget)

    def _apply_text_size(self):
        self._size_job = None
        save_setting("col3_text_scale", str(self.col3_k))
        for row, _lbl in getattr(self, "_q_rows", []):
            if row.winfo_exists():
                row.configure(height=self._queue_row_h())
        sc = getattr(self, "radio_scroll", None)
        if sc is not None and sc.winfo_exists():
            for row in sc.winfo_children():
                if isinstance(row, ctk.CTkFrame):
                    row.configure(height=round(42 * max(1.0, self.col3_k)))
        self._a11y_apply()

    def _queue_row_h(self):
        return round(46 * max(1.0, self.col3_k))

    def _a11y_apply(self):
        A11Y.apply(self.col3_frame, self.col3_k)

    def _a11y_tick(self):
        """Repasa la columna derecha: las listas y pestañas se crean sobre la marcha."""
        if getattr(self, "_closing", False):
            return
        try:
            if self.col3_frame.winfo_ismapped():
                self._a11y_apply()
        except Exception as e:
            print("accesibilidad:", e)
        self.after(600, self._a11y_tick)

    def _build_menubar(self):
        """Barra de menús de macOS: todo alcanzable con teclado y VoiceOver."""
        try:
            bar = tk.Menu(self)
            for title, kind in (("Archivo", "file"), ("Reproducción", "playback"), ("Vista", "window"), ("Herramientas", "tools")):
                m = tk.Menu(bar, tearoff=0)
                self._fill_menu(m, self._menu_items(kind))
                bar.add_cascade(label=title, menu=m)
            tk.Tk.configure(self, menu=bar)
            self.createcommand("::tk::mac::ShowPreferences", lambda: self.tabs.set("Opciones"))
        except Exception as e:
            print("barra de menús:", e)

    def _install_menu_tips(self):
        try:
            from AppKit import NSApp, NSMenuDidBeginTrackingNotification
            from Foundation import NSNotificationCenter
            tips = {I18N.tr(k): I18N.tr(v) for k, v in TOOL_TIPS.items()}

            def apply(menu):
                for it in menu.itemArray():
                    tip = tips.get(str(it.title()))
                    if tip:
                        it.setToolTip_(tip)
                    if it.submenu() is not None:
                        apply(it.submenu())

            def on_open(note):
                try:
                    apply(note.object())
                except Exception:
                    pass
            self._menu_tip_obs = NSNotificationCenter.defaultCenter().addObserverForName_object_queue_usingBlock_(
                NSMenuDidBeginTrackingNotification, None, None, on_open)
            apply(NSApp.mainMenu())
        except Exception as e:
            print("ayudas de menú:", e)

    def _on_color(self, bg):
        """Texto (tinta o blanco) con más contraste WCAG sobre un color de fondo."""
        try:
            lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 65535.0 for v in self.winfo_rgb(bg))]
            lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        except Exception:
            return "#ffffff"
        return "#ffffff" if 1.05 / (lum + 0.05) >= (lum + 0.05) / 0.059 else "#111827"

    def _fix_text_contrast(self, widget=None):
        """En skins claros el tema de CustomTkinter deja texto blanco en botones/selectores: lo ajusta según el fondo."""
        light = bool(self.skin.get("light"))
        root = widget or self
        accent = self.skin["accent"]

        def lum(col):
            try:
                r, g, b = [v / 65535.0 for v in self.winfo_rgb(col)]
                return 0.299 * r + 0.587 * g + 0.114 * b
            except Exception:
                return 0.0

        def walk(w):
            try:
                if isinstance(w, (ctk.CTkButton, ctk.CTkOptionMenu, ctk.CTkComboBox)):
                    fg = w.cget("fg_color")
                    if isinstance(fg, (tuple, list)):
                        fg = fg[0]
                    dark = "#111827"
                    if fg == accent:
                        want = self._on_color(accent)
                    elif light:
                        want = dark if (fg == "transparent" or lum(fg) > 0.55) else "#ffffff"
                    else:
                        want = None
                    cur = w.cget("text_color")
                    if isinstance(cur, (tuple, list)):
                        cur = cur[0]
                    if want and cur != want:  # configure() redibuja el widget: solo si hace falta (antes tardaba >15 s al arrancar)
                        w.configure(text_color=want)
                elif light and isinstance(w, ctk.CTkSegmentedButton):
                    if not getattr(w, "_tc_done", False):
                        w.configure(selected_color=self.skin["card_sel"], selected_hover_color=self.skin["card_sel"], text_color="#111827")
                        w._tc_done = True
            except Exception:
                pass
            for ch in w.winfo_children():
                walk(ch)
        walk(root)

    def _build_shortcuts_bar(self):
        for w in self.shortcuts_bar.winfo_children():
            w.destroy()
        try:
            keys = json.loads(get_setting("shortcuts", "")) or self.SHORTCUT_DEFAULT
        except Exception:
            keys = self.SHORTCUT_DEFAULT
        cat = self._shortcut_catalog()
        self._sc_buttons = []
        for k in keys:
            if k in cat:
                lbl, cmd = cat[k]
                self._sc_buttons.append(ctk.CTkButton(self.shortcuts_bar, text=lbl, width=46, height=26, corner_radius=13, font=ctk.CTkFont(size=11, weight="bold"),
                              fg_color=THEME["btn_bg"], hover_color=self.skin["accent"], border_width=1, border_color=self.skin["accent"], command=cmd))
                self._sc_buttons[-1].pack(side="left", padx=2, pady=3)
                if k in self.SHORTCUT_TIPS:
                    self._tip(self._sc_buttons[-1], self.SHORTCUT_TIPS[k])
        _ed = ctk.CTkButton(self.shortcuts_bar, text="✎", width=28, height=24, fg_color="transparent", hover_color=THEME["btn_hover"],
                            command=self._customize_shortcuts)
        _ed.pack(side="right", padx=6, pady=3)
        self._tip(_ed, "Personalizar accesos directos")
        self.after(30, self._fix_text_contrast)
        self.after(80, self._reflow)

    def _customize_shortcuts(self):
        try:
            cur = json.loads(get_setting("shortcuts", "")) or self.SHORTCUT_DEFAULT
        except Exception:
            cur = self.SHORTCUT_DEFAULT
        win = ctk.CTkToplevel(self); win.title("Accesos directos"); win.geometry("260x420"); win.attributes("-topmost", True)
        vars_ = {}
        for k, (lbl, _c) in self._shortcut_catalog().items():
            v = tk.BooleanVar(value=k in cur); vars_[k] = v
            ctk.CTkCheckBox(win, text=lbl.replace(" ▾", ""), variable=v).pack(anchor="w", padx=16, pady=3)
        def ok():
            order = list(self._shortcut_catalog())
            save_setting("shortcuts", json.dumps([k for k in order if vars_[k].get()]))
            self._build_shortcuts_bar(); win.destroy()
        ctk.CTkButton(win, text="Guardar", command=ok).pack(pady=10)

    def _make_pane_group(self, group_name, icon, items):
        """Una pestaña lateral que agrupa varios paneles con un selector segmentado arriba.
        items: [(nombre_original, atributo_frame, etiqueta_corta)]. self.<atributo> pasa a ser el frame interno."""
        host = self.tabs.add(group_name, icon)
        frames = {}
        seg = ctk.CTkSegmentedButton(host, values=[i[2] for i in items], height=30, selected_color=self.skin["card_sel"], selected_hover_color=self.skin["card_sel"],
                                     fg_color=THEME["btn_bg"], unselected_color=THEME["btn_bg"],
                                     unselected_hover_color=THEME["btn_hover"])
        seg.pack(fill="x", padx=8, pady=(6, 2))
        self.__dict__.setdefault("_pane_segs", []).append(seg)
        self._style_pane_seg(seg)
        body = ctk.CTkFrame(host, fg_color="transparent")
        body.pack(fill="both", expand=True)
        for orig, attr, label in items:
            fr = ctk.CTkFrame(body, fg_color="transparent")
            frames[label] = fr
            setattr(self, attr, fr)
            self._pane_alias[orig] = (group_name, label)

        class _Group:
            def set(_s, label):
                for k, f in frames.items():
                    f.pack_forget()
                frames[label].pack(fill="both", expand=True)
                seg.set(label)
        g = _Group()
        seg.configure(command=g.set)
        self._pane_groups[group_name] = g
        g.set(items[0][2])

    def _style_pane_seg(self, seg):
        sel = self.skin["card_sel"]
        seg.configure(fg_color=THEME["btn_bg"], unselected_color=THEME["btn_bg"], unselected_hover_color=THEME["btn_hover"],
                      selected_color=sel, selected_hover_color=sel, text_color=A11Y.readable(PAL["txt"], sel))

    def _restyle_right_column(self):
        """v88: colores que se fijan al crear el widget y deben seguir a la skin (lista, radio, selectores)."""
        for seg in getattr(self, "_pane_segs", []):
            if seg.winfo_exists():
                self._style_pane_seg(seg)
        for name in ("queue_scroll", "radio_scroll"):
            sc = getattr(self, name, None)
            if sc is not None and sc.winfo_exists():
                sc.configure(fg_color=PAL["well"])
        if hasattr(self, "queue_scroll"):
            self._refresh_queue_view()

    def _build_queue_and_history_tab(self):
        wrap = ctk.CTkFrame(self.tab_queue, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=8, pady=6)

        q_hdr = ctk.CTkFrame(wrap, fg_color="transparent")
        q_hdr.pack(fill="x", pady=(2, 4))
        ctk.CTkLabel(q_hdr, text="Lista de reproducción", font=ctk.CTkFont(family=FONT_SERIF, size=15, weight="bold"), text_color=PAL["head"]).pack(side="left")
        ctk.CTkButton(q_hdr, text="Limpiar lista", width=92, height=24, fg_color=THEME["btn_bg"], command=self._clear_queue).pack(side="right")

        self.queue_scroll = ctk.CTkScrollableFrame(wrap, fg_color=PAL["well"], height=300)
        self.queue_scroll.pack(fill="both", expand=True, pady=(0, 10))
        self._install_smooth_scroll(self.queue_scroll)

        # Historial plegable (cerrado por defecto para no ocupar espacio)
        self._hist_open = False
        h_hdr = ctk.CTkFrame(wrap, fg_color="transparent")
        h_hdr.pack(fill="x", pady=(2, 4))
        self._hist_btn = ctk.CTkButton(h_hdr, text="▸ Historial", width=96, height=24, anchor="w", fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"], command=self._toggle_history)
        self._hist_btn.pack(side="left")
        self._hist_clear_btn = ctk.CTkButton(h_hdr, text="Borrar", width=60, height=24, fg_color=THEME["btn_bg"], command=self._clear_history)
        self.history_textbox = ctk.CTkTextbox(wrap, font=ctk.CTkFont(family="Menlo", size=11), fg_color=PAL["well"], height=110)

    def _toggle_tracks_panel(self):
        """Oculta/muestra la lista de pistas del álbum (la cola de la derecha queda como única lista)."""
        if str(self.tracks_panel) in self.col2_paned.panes():
            self.col2_paned.forget(self.tracks_panel)
        else:
            self.col2_paned.add(self.tracks_panel, minsize=200)

    def _toggle_history(self):
        self._hist_open = not self._hist_open
        self._hist_btn.configure(text=("▾ Historial" if self._hist_open else "▸ Historial"))
        if self._hist_open:
            self._hist_clear_btn.pack(side="right")
            self.history_textbox.pack(fill="x")
        else:
            self._hist_clear_btn.pack_forget()
            self.history_textbox.pack_forget()

    def _album_tracks_db(self, album_id):
        conn = get_db()
        rows = [dict(r) for r in conn.execute("SELECT * FROM tracks WHERE album_id = ? ORDER BY disc_number ASC, track_number ASC, title ASC", (album_id,)).fetchall()]
        conn.close()
        return rows

    def _bind_queue_drag(self, widgets, payload):
        """Arrastrar un álbum/pista y soltar sobre la columna derecha lo añade al final de la cola."""
        st = {"drag": False}
        def motion(_e):
            if not st["drag"]:
                st["drag"] = True
                self.configure(cursor="plus")
        def release(e):
            was, st["drag"] = st["drag"], False
            self.configure(cursor="")
            if not was:
                return
            f = self.col3_frame
            if f.winfo_rootx() <= e.x_root < f.winfo_rootx() + f.winfo_width() and f.winfo_rooty() <= e.y_root < f.winfo_rooty() + f.winfo_height():
                tr = payload()
                if tr:
                    self.play_queue.extend(tr)
                    self._refresh_queue_view()
                    self._schedule_gapless_preload()
                    self.tabs.set("Cola & Historial")
        for w in widgets:
            w.bind("<B1-Motion>", motion, add="+")
            w.bind("<ButtonRelease-1>", release, add="+")

    def _queue_mark_current(self):
        """Cambio de canción: solo se tocan la fila que deja de sonar y la nueva (rehacer la lista congelaba la app)."""
        old, new = self._q_cur, self.queue_index
        for i in {old, new}:
            if not 0 <= i < len(self._q_rows):
                continue
            row, lbl = self._q_rows[i]
            is_cur, tr = i == new, self.play_queue[i]
            row.configure(fg_color=self.skin["card_sel"] if is_cur else PAL["row"])
            prefix = "▶ " if is_cur else f"{i + 1:02d}. "
            lbl.configure(text=f"{prefix}{tr['title']} — {tr['artist']}", font=ctk.CTkFont(size=11, weight="bold" if is_cur else "normal"))
            A11Y.apply(row, self.col3_k)
        self._q_cur = new

    def _refresh_queue_view(self):
        sig = (self.current_skin_name, PAL["row"], tuple((id(t), t.get("title"), t.get("artist")) for t in self.play_queue))
        rows = getattr(self, "_q_rows", [])
        if self.play_queue and sig == getattr(self, "_q_sig", None) and rows and all(r.winfo_exists() for r, _l in rows):
            if self.queue_index != self._q_cur:
                self._queue_mark_current()
            return
        self._q_sig, self._q_rows, self._q_cur = sig, [], self.queue_index
        for w in self.queue_scroll.winfo_children():
            w.destroy()
        if not self.play_queue:
            ctk.CTkLabel(self.queue_scroll, text="La lista de reproducción está vacía. Haz doble clic en cualquier canción o presiona '▶ Todo'.", text_color=PAL["sub"], font=ctk.CTkFont(size=12)).pack(pady=24)
            return

        for idx, tr in enumerate(self.play_queue):
            is_cur = (idx == self.queue_index)
            row = ctk.CTkFrame(self.queue_scroll, fg_color=self.skin["card_sel"] if is_cur else PAL["row"], corner_radius=8, height=self._queue_row_h())
            row.pack(fill="x", pady=2, padx=4)
            row.pack_propagate(False)
            th = self._queue_thumb(tr)
            if th is not None:
                tl = ctk.CTkLabel(row, text="", image=th, width=36, height=36)
                tl.pack(side="left", padx=(6, 0))
                tl.bind("<Double-1>", lambda _e, i=idx: self._play_queue_index(i))

            prefix = "▶ " if is_cur else f"{idx + 1:02d}. "
            lbl = ctk.CTkLabel(row, text=f"{prefix}{tr['title']} — {tr['artist']}", font=ctk.CTkFont(size=11, weight="bold" if is_cur else "normal"), anchor="w")
            lbl.pack(side="left", padx=8, fill="x", expand=True)
            lbl.bind("<Double-1>", lambda _e, i=idx: self._play_queue_index(i))
            self._q_rows.append((row, lbl))
            self._ctx((row, lbl) + ((tl,) if th is not None else ()), lambda e, i=idx: self._ctx_queue(i))

            ctk.CTkButton(row, text="✕", width=26, height=22, fg_color="transparent", text_color=PAL["sub"], hover_color="#374151", command=lambda i=idx: self._remove_from_queue(i)).pack(side="right", padx=6)
        A11Y.apply(self.queue_scroll, self.col3_k)  # las filas nacen ya con el tamaño elegido

    def _queue_thumb(self, tr):
        """Miniatura redondeada (36 px) de la carátula del álbum de una pista de la lista."""
        aid = tr.get("album_id")
        if aid is None:
            return None
        cp = getattr(self, "_qcover_paths", None)
        if cp is None:
            cp = self._qcover_paths = {}
        if aid not in cp:
            try:
                conn = get_db()
                r = conn.execute("SELECT cover_path FROM albums WHERE id = ?", (aid,)).fetchone()
                conn.close()
                cp[aid] = r[0] if r else None
            except Exception:
                cp[aid] = None
        return self._get_cached_ctk_thumb(f"q{aid}", cp[aid], (36, 36))

    def _clear_queue(self):
        self.play_queue.clear()
        self.queue_index = -1
        self._refresh_queue_view()

    def _remove_from_queue(self, idx: int):
        if 0 <= idx < len(self.play_queue):
            self.play_queue.pop(idx)
            if idx < self.queue_index:
                self.queue_index -= 1
            elif idx == self.queue_index:
                self.queue_index = min(self.queue_index, len(self.play_queue) - 1)
            self._refresh_queue_view()
            self._schedule_gapless_preload()

    def _play_queue_index(self, idx: int):
        if 0 <= idx < len(self.play_queue):
            self.queue_index = idx
            self.play_track(self.play_queue[idx], replace_queue=False)

    def _on_playing(self, fn):
        """Los botones de la cabecera actúan SIEMPRE sobre el álbum que suena (si hay uno): se coloca la selección en él primero."""
        def run():
            if self.engine.current_track and self.disc_album_id is not None and self.disc_album_id != self.selected_album_id:
                self.select_album(self.disc_album_id)
            return fn()
        return run

    def play_entire_album(self):
        if not self.current_album_tracks:
            return
        self.play_queue = list(self.current_album_tracks)
        self.queue_index = 0
        self.play_track(self.play_queue[0], replace_queue=False)

    def enqueue_entire_album(self):
        if not self.current_album_tracks:
            return
        self.play_queue.extend(self.current_album_tracks)
        self._refresh_queue_view()
        self._schedule_gapless_preload()
        messagebox.showinfo("Lista actualizada", f"Se añadieron {len(self.current_album_tracks)} pistas a la lista de reproducción.")

    def _on_track_right_click(self, event):
        row_id = self.tracks_tree.identify_row(event.y)
        if not row_id:
            return
        self.tracks_tree.selection_set(row_id)
        tr = self.track_row_map.get(row_id)
        if not tr:
            return

        menu = self._themed_menu()
        menu.add_command(label="▶ Reproducir ahora", command=lambda: self.play_track(tr, tr.get("_cover_path")))
        menu.add_command(label="↳ Reproducir a continuación", command=lambda: self._insert_next_in_queue(tr))
        menu.add_command(label="+ Añadir al final de la lista de reproducción", command=lambda: self._append_to_queue(tr))
        fav_lbl = "★ Quitar de Favoritos" if tr.get("is_favorite") else "☆ Marcar Pista Favorita"
        menu.add_command(label=fav_lbl, command=lambda: self._toggle_track_favorite(tr))
        menu.add_separator()
        menu.add_command(label="Mostrar archivo en Finder", command=lambda: subprocess.run(["open", "-R", str(tr.get("file_path", "")).split("::")[0]]))
        menu.tk_popup(event.x_root, event.y_root)

    def _insert_next_in_queue(self, tr: dict):
        insert_pos = max(0, self.queue_index + 1)
        self.play_queue.insert(insert_pos, tr)
        self._refresh_queue_view()
        self._schedule_gapless_preload()

    def _append_to_queue(self, tr: dict):
        self.play_queue.append(tr)
        self._refresh_queue_view()
        self._schedule_gapless_preload()

    def _quick_fav(self):
        """Marca o desmarca como favorita la pista que suena (botón ♡/♥ de la barra de progreso)."""
        tr = self.engine.current_track
        if not tr or not tr.get("id"):
            return
        conn = get_db()
        cur = conn.execute("SELECT is_favorite FROM tracks WHERE id = ?", (tr["id"],)).fetchone()
        new_val = 0 if (cur and cur[0]) else 1
        conn.execute("UPDATE tracks SET is_favorite = ? WHERE id = ?", (new_val, tr["id"]))
        conn.commit()
        conn.close()
        self.quick_fav_btn.configure(text="♥" if new_val else "♡")
        if self.selected_album_id:
            self.select_album(self.selected_album_id)

    def _toggle_track_favorite(self, tr: dict):
        new_val = 0 if tr.get("is_favorite") else 1
        conn = get_db()
        conn.execute("UPDATE tracks SET is_favorite = ? WHERE id = ?", (new_val, tr["id"]))
        conn.commit()
        conn.close()
        if self.selected_album_id:
            self.select_album(self.selected_album_id)

    def toggle_album_favorite(self):
        if not self.selected_album_id:
            return
        conn = get_db()
        row = conn.execute("SELECT is_favorite FROM albums WHERE id = ?", (self.selected_album_id,)).fetchone()
        new_val = 0 if (row and row["is_favorite"]) else 1
        conn.execute("UPDATE albums SET is_favorite = ? WHERE id = ?", (new_val, self.selected_album_id))
        conn.commit()
        conn.close()
        self.fav_album_btn.configure(text="★" if new_val else "☆", text_color="#fbbf24" if new_val else "#ffffff")
        self.load_albums()

    def _log_play_history(self, track: dict):
        try:
            conn = get_db()
            alb_row = conn.execute("SELECT title FROM albums WHERE id = ?", (track.get("album_id", ""),)).fetchone()
            alb_title = alb_row["title"] if alb_row else "Single / Radio"
            now_str = time.strftime("%Y-%m-%d %H:%M")
            conn.execute(
                "INSERT INTO play_history (track_title, artist, album_title, codec, played_at) VALUES (?, ?, ?, ?, ?)",
                (track["title"], track["artist"], alb_title, track["codec"], now_str)
            )
            if track.get("id", -1) > 0:
                conn.execute("UPDATE tracks SET play_count = play_count + 1 WHERE id = ?", (track["id"],))
            conn.commit()
            conn.close()
            self._refresh_history_view()
        except Exception:
            pass

    def _refresh_history_view(self):
        conn = get_db()
        rows = conn.execute("SELECT * FROM play_history ORDER BY id DESC LIMIT 30").fetchall()
        conn.close()
        self.history_textbox.delete("1.0", "end")
        if not rows:
            self.history_textbox.insert("1.0", "Aún no hay reproducciones registradas.")
            return
        for r in rows:
            self.history_textbox.insert("end", f"[{r['played_at']}]  {r['artist']} — {r['track_title']}  ({r['codec']})\n")

    def _clear_history(self):
        conn = get_db()
        conn.execute("DELETE FROM play_history")
        conn.commit()
        conn.close()
        self._refresh_history_view()

    def _build_radio_tab(self):
        wrap = ctk.CTkFrame(self.tab_radio, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=10, pady=8)

        ctk.CTkLabel(
            wrap,
            text="EMISORAS AUDIÓFILAS EN VIVO (CON DSP Y VÚMETROS)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=PAL["head"],
            anchor="w"
        ).pack(fill="x", pady=(2, 6))

        url_row = ctk.CTkFrame(wrap, fg_color="transparent")
        url_row.pack(fill="x", pady=(0, 8))
        self.custom_radio_ent = ctk.CTkEntry(url_row, placeholder_text="Pegar URL de streaming directo (MP3/AAC/FLAC)...")
        self.custom_radio_ent.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(url_row, text="Sintonizar URL", width=110, fg_color="#2563eb", command=self._play_custom_radio).pack(side="right")

        radio_scroll = self.radio_scroll = ctk.CTkScrollableFrame(wrap, fg_color=PAL["well"])
        radio_scroll.pack(fill="both", expand=True)

        for st_name, st_url in AUDIOPHILE_RADIOS:
            row = ctk.CTkFrame(radio_scroll, fg_color=PAL["row"], corner_radius=6, height=42)
            row.pack(fill="x", pady=3, padx=4)
            row.pack_propagate(False)

            ctk.CTkButton(
                row,
                text="▶ Escuchar",
                width=85,
                height=26,
                fg_color="#059669",
                hover_color="#047857",
                command=lambda n=st_name, u=st_url: self.start_radio_station(n, u)
            ).pack(side="right", padx=8)
            ctk.CTkLabel(row, text=f"📻  {st_name}", font=ctk.CTkFont(size=12, weight="bold"), anchor="w").pack(side="left", padx=12, fill="x", expand=True)

    def _play_custom_radio(self):
        url = self.custom_radio_ent.get().strip()
        if not url:
            return
        self.start_radio_station("Radio Personalizada", url)

    def start_radio_station(self, name: str, url: str):
        try:
            self.engine.play_stream_url(name, url)
            self.np_title.configure(text=name)
            self.np_artist.configure(text="Transmisión en Vivo (Internet Hi-Fi)")
            self.np_tech.configure(text="STREAM | 44.1 kHz | 24-bit | LIVE")
            self._update_signal_path_label()
            self.play_btn.configure(text="⏸")
            self.tot_time_lbl.configure(text="LIVE")
            self.np_cover_label.configure(image=None, text="📻")
            self._log_play_history(self.engine.current_track)
            self._publish_macos_now_playing(self.engine.current_track, None)
        except Exception as e:
            messagebox.showerror("Error de Streaming", f"No se pudo conectar a la emisora:\n{e}")

    def _disc_k(self):
        """Tamaño del disco = preferencia del usuario × escala automática de la ventana (canvas tk: no lo escala CustomTkinter)."""
        try:
            user = max(0.8, min(2.2, int(get_setting("disc_scale", "140")) / 100.0))
        except Exception:
            user = 1.4
        return user * self._auto_k

    def _bar_k(self):
        """Barra inferior: preferencia del usuario × escala automática (se aplica a mano a widgets CTk y canvas)."""
        try:
            user = max(0.9, min(1.6, int(get_setting("bar_scale", "120")) / 100.0))
        except Exception:
            user = 1.2
        return user * self._auto_k

    def _bar_kt(self):
        return self._bar_k()

    def _on_main_configure(self, e):
        if e.widget is not self:
            return
        if self._rescale_job is not None:
            try:
                self.after_cancel(self._rescale_job)
            except Exception:
                pass
        self._rescale_job = self.after(220, self._rescale)

    def _reflow(self):
        """Reflujo según el ancho: oculta los accesos directos que no caben y, en ventanas estrechas, Orden y Vista de la barra superior."""
        try:
            w = self.winfo_width()
            if w < 300:
                return
            avail = max(120, self.shortcuts_bar.winfo_width() - 34)
            used = 0
            for b in getattr(self, "_sc_buttons", []):
                b.pack_forget()
            for b in getattr(self, "_sc_buttons", []):
                need = int(b.winfo_reqwidth()) + 6
                if used + need > avail:
                    break
                b.pack(side="left", padx=2, pady=3)
                used += need
        except Exception:
            pass

    def _rescale(self):
        """Escala automática según el tamaño real de la ventana (1.0 = 1580×950), con debounce y pasos de 0,05."""
        self._rescale_job = None
        if self.pm_win is not None or getattr(self, "_closing", False):
            return
        w, h = self.winfo_width(), self.winfo_height()
        if w < 300 or h < 200:
            return
        self._reflow()
        auto = round(max(0.8, min(1.5, min(w / 1580.0, h / 950.0))) * 20) / 20.0
        if abs(auto - self._auto_k) < 0.01:
            return
        self._auto_k = auto
        try:
            # (no usamos ctk.set_widget_scaling: con CTkScrollableFrame provoca recursión infinita en CTkScrollbar._draw)
            self._configure_treeview_style()
            self._apply_size_settings()
        except Exception as ex:
            print("rescale error:", ex)

    def _vinyl_motion(self, e):
        k = self._disc_k()
        cxo = (74 + 94) * k  # el disco está desplazado a la derecha de la funda
        inside = ((e.x - cxo) ** 2 + (e.y - 75 * k) ** 2) <= (70 * k) ** 2 and self.player_style == "vinilo"
        self._vinyl_set_hover(inside)

    def _vinyl_set_hover(self, on: bool):
        if on == getattr(self, "_vin_hover", False):
            return
        self._vin_hover = on
        try:
            self.vinyl_canvas.configure(cursor="hand2" if on else "")
            self._draw_vinyl_or_cover()
        except Exception:
            pass

    def _draw_vinyl_or_cover(self, canvas=None, k=None):
        """Disco girando en TODAS las skins; el acento de la skin colorea el borde, el brazo y la etiqueta.
        canvas/k opcionales: el Modo reproductor lo dibuja en grande en su propio canvas."""
        c = canvas or self.vinyl_canvas
        k = k or self._disc_k()
        # estilo vinilo en la ventana principal: el canvas es más ancho para mostrar la funda (carátula) a la izquierda del disco
        sleeve_on = (c is self.vinyl_canvas and self.player_style == "vinilo")
        SH = 94.0 * k if sleeve_on else 0.0  # desplazamiento a la derecha de disco y brazo
        if c is self.vinyl_canvas:
            want_w = int(164 * k + SH)
            if int(c.cget("width")) != want_w:
                c.configure(width=want_w)
        c.delete("all")
        tex_id = None
        tex = self.skin.get("texture")
        if tex:
            try:
                W, H = int(c.cget("width")), int(c.cget("height"))
                c._skin_tex = skin_texture(tex, W, H, str(c.cget("bg")))
                tex_id = c.create_image(W / 2, H / 2, image=c._skin_tex)
            except Exception:
                pass
        S = lambda v: v * k
        acc = self.skin.get("accent", "#f59e0b")
        if self.player_style == "cassette":
            return self._draw_cassette(c, k, acc)
        if self.player_style == "caratula":
            w, h = int(c.cget("width")), int(c.cget("height"))
            if self.current_cover_pil:
                sz = int(142 * k)
                self._tk_cover_ref = ImageTk.PhotoImage(self.current_cover_pil.resize((sz, sz), Image.Resampling.LANCZOS))
                c.create_image(w // 2, h // 2, image=self._tk_cover_ref)
            else:
                c.create_rectangle(S(11), S(4), S(153), S(146), fill=THEME["btn_bg"], outline="#374151")
                c.create_text(w // 2, h // 2, text="Sin\nCarátula", fill=PAL["sub"], font=("Helvetica", int(12 * k)))
            return
        cx, cy = S(74), S(75)
        r_outer = S(68)

        hover = bool(getattr(self, "_vin_hover", False)) and c is self.vinyl_canvas

        def _shade(hexc, f):
            try:
                r, g, b = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
                return "#%02x%02x%02x" % (max(0, min(255, int(r * f))), max(0, min(255, int(g * f))), max(0, min(255, int(b * f))))
            except Exception:
                return "#000000"
        bg_col = self.skin.get("col2_bg", "#161a22")
        # sombra proyectada bajo el disco (más suave y más cerca si el ratón está encima)
        for i, f in enumerate((0.80, 0.68, 0.55)):
            d = S(5 - i - (1 if hover else 0))
            c.create_oval(cx - r_outer - S(3) + S(2), cy - r_outer - S(3) + d, cx + r_outer + S(3) + S(2), cy + r_outer + S(3) + d, fill=_shade(bg_col, f), outline="")
        if hover:  # halo del acento al pasar el ratón
            c.create_oval(cx - r_outer - S(6), cy - r_outer - S(6), cx + r_outer + S(6), cy + r_outer + S(6), outline=acc, width=2)
            c.create_oval(cx - r_outer - S(8), cy - r_outer - S(8), cx + r_outer + S(8), cy + r_outer + S(8), outline=_shade(acc, 0.5), width=1)
        c.create_oval(cx - r_outer - S(3), cy - r_outer - S(3), cx + r_outer + S(3), cy + r_outer + S(3), fill="#17151a", outline=acc, width=2)
        c.create_oval(cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer, fill="#0c0a09", outline="#4a4542", width=1)
        # surcos finos y zonas lisas entre pistas
        for r_g in range(64, 41, -3):
            c.create_oval(cx - S(r_g), cy - S(r_g), cx + S(r_g), cy + S(r_g), outline="#1f1c1a" if r_g % 2 else "#272321", width=1)
        for r_g in (53, 47):
            c.create_oval(cx - S(r_g), cy - S(r_g), cx + S(r_g), cy + S(r_g), outline="#3a3532", width=1)
        # reflejo fijo de la luz (no gira): dos cuñas brillantes opuestas
        for st in (38, 218):
            c.create_arc(cx - r_outer + S(2), cy - r_outer + S(2), cx + r_outer - S(2), cy + r_outer - S(2), start=st, extent=22, fill="#242020", outline="")
            c.create_arc(cx - r_outer + S(10), cy - r_outer + S(10), cx + r_outer - S(10), cy + r_outer - S(10), start=st + 4, extent=14, fill="#2d2826", outline="")

        ang_rad = math.radians(self.vinyl_angle)
        for offset in (0, 180):
            c.create_arc(cx - r_outer + S(3), cy - r_outer + S(3), cx + r_outer - S(3), cy + r_outer - S(3),
                         start=self.vinyl_angle + offset, extent=28, fill="#2e2a28", outline="")

        r_label = int(S(40))  # etiqueta mayor: la carátula dentro del disco se ve más grande
        key = (self.disc_album_id, r_label)
        if self.current_cover_pil:
            if self._vinyl_cache_album_id != key or not self._vinyl_frames_cache:
                self._vinyl_cache_album_id = key
                self._vinyl_frames_cache.clear()
                lbl_size = r_label * 2
                base_sq = self.current_cover_pil.resize((lbl_size, lbl_size), Image.Resampling.LANCZOS).convert("RGBA")
                mask = Image.new("L", (lbl_size, lbl_size), 0)
                ImageDraw.Draw(mask).ellipse((0, 0, lbl_size - 1, lbl_size - 1), fill=255)
                for deg in range(0, 360, 6):
                    rot = base_sq.rotate(-deg, resample=Image.Resampling.BILINEAR)
                    out_rgba = Image.new("RGBA", (lbl_size, lbl_size), (0, 0, 0, 0))
                    out_rgba.paste(rot, (0, 0), mask=mask)
                    self._vinyl_frames_cache.append(ImageTk.PhotoImage(out_rgba))
            frame_idx = int((self.vinyl_angle % 360.0) // 6) % len(self._vinyl_frames_cache)
            c.create_image(cx, cy, image=self._vinyl_frames_cache[frame_idx])
        else:
            c.create_oval(cx - r_label, cy - r_label, cx + r_label, cy + r_label, fill=acc, outline="#000000", width=1)
            mx = cx + math.cos(ang_rad) * r_label * 0.6
            my = cy + math.sin(ang_rad) * r_label * 0.6
            c.create_oval(mx - 3, my - 3, mx + 3, my + 3, fill="#fef3c7", outline="")
        c.create_oval(cx - r_label - S(1), cy - r_label - S(1), cx + r_label + S(1), cy + r_label + S(1), outline="#000000", width=2)
        c.create_oval(cx - S(5), cy - S(5), cx + S(5), cy + S(5), fill="#d4d4d8", outline="#000000")
        c.create_oval(cx - S(2.5), cy - S(3), cx + S(1), cy + S(0.5), fill="#ffffff", outline="")  # brillo del eje
        if hover:  # icono de play/pausa al pasar el ratón (clic = reproducir/pausar)
            c.create_oval(cx - S(17), cy - S(17), cx + S(17), cy + S(17), fill="#000000", outline=acc, width=2)
            if self.engine.is_playing and not self.engine.is_paused:
                for dx in (-5, 2):
                    c.create_rectangle(cx + S(dx), cy - S(7), cx + S(dx + 3.5), cy + S(7), fill=acc, outline="")
            else:
                c.create_polygon(cx - S(5), cy - S(8), cx - S(5), cy + S(8), cx + S(9), cy, fill=acc, outline="")

        if sleeve_on:  # funda con la carátula, delante del disco (a la izquierda), con sombra
            sx1, sy0, sy1 = S(40), S(12), S(138)
            sx0 = sx1 - (sy1 - sy0)
            for i, f in enumerate((0.82, 0.70, 0.58)):
                c.create_rectangle(sx0 + S(3), sy0 + S(4 - i), sx1 + S(5 - i), sy1 + S(6 - i), fill=_shade(bg_col, f), outline="")
            if self.current_cover_pil:
                sz = int(sy1 - sy0)
                skey = (self.disc_album_id, sz)
                if getattr(self, "_sleeve_key", None) != skey:
                    self._sleeve_key = skey
                    self._sleeve_img = ImageTk.PhotoImage(self.current_cover_pil.convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS))
                c.create_image((sx0 + sx1) / 2, (sy0 + sy1) / 2, image=self._sleeve_img)
            else:
                c.create_rectangle(sx0, sy0, sx1, sy1, fill="#1c1a19", outline="#3a3532")
                c.create_text((sx0 + sx1) / 2, (sy0 + sy1) / 2, text="Sin\ncarátula", fill="#9a948d", font=("Helvetica", max(8, int(11 * k))))
            c.create_rectangle(sx0, sy0, sx1, sy1, outline="#00000055" if False else "#000000", width=1)
            c.create_line(sx1 - 1, sy0, sx1 - 1, sy1, fill="#ffffff", width=1, stipple="gray25")  # canto de luz
        pivot_x, pivot_y = S(148), S(22)
        c.create_oval(pivot_x - S(11), pivot_y - S(9), pivot_x + S(11), pivot_y + S(13), fill=_shade(bg_col, 0.7), outline="")  # sombra de la base
        c.create_oval(pivot_x - S(10), pivot_y - S(10), pivot_x + S(10), pivot_y + S(10), fill="#3a3a3f", outline="#18181b", width=1)
        c.create_oval(pivot_x - S(8), pivot_y - S(8), pivot_x + S(8), pivot_y + S(8), fill="#2b2b2b", outline=acc, width=2)
        c.create_oval(pivot_x - S(4), pivot_y - S(5), pivot_x + S(1), pivot_y, fill="#6b6b73", outline="")
        playing = bool(self.engine.is_playing and not self.engine.is_paused)
        # la aguja avanza del surco exterior al interior según el progreso de la pista
        try:
            dur = float(self.current_track_duration or 0)
            prog = max(0.0, min(1.0, self.engine.get_position() / dur)) if dur > 0 else 0.0
        except Exception:
            prog = 0.0
        r_tip = 61.0 - 17.0 * prog
        L = 87.0
        dx, dy = 74.0 - 148.0, 75.0 - 22.0
        dd = math.hypot(dx, dy)
        aa = (L * L - r_tip * r_tip + dd * dd) / (2 * dd)
        hh = math.sqrt(max(0.0, L * L - aa * aa))
        ux, uy = dx / dd, dy / dd
        tx_, ty_ = 148 + ux * aa + uy * hh, 22 + uy * aa - ux * hh  # punto del lado derecho del disco
        if tx_ < 74:  # elige la intersección más cercana al lado del brazo
            tx_, ty_ = 148 + ux * aa - uy * hh, 22 + uy * aa + ux * hh
        # entrada/salida suave: 0 = brazo en reposo, 1 = aguja en el surco
        tgt = 1.0 if (playing and c is self.vinyl_canvas) else (1.0 if (playing and canvas) else 0.0)
        cur_t = getattr(self, "_needle_t", 0.0)
        if c is self.vinyl_canvas:
            if abs(cur_t - tgt) > 0.01:
                cur_t += 0.10 if tgt > cur_t else -0.10
                cur_t = max(0.0, min(1.0, cur_t))
                self._needle_t = cur_t
                if not (playing and self.player_style == "vinilo"):
                    self.after(16, self._draw_vinyl_or_cover)  # el bucle no redibuja en pausa: completa la animación
            else:
                cur_t = tgt
        else:
            cur_t = tgt
        e_t = cur_t * cur_t * (3 - 2 * cur_t)
        needle_x = S(148 + (tx_ - 148) * e_t + (0) * (1 - e_t))
        needle_y = S(122 + (ty_ - 122) * e_t)
        needle_x = S(148) + (S(tx_) - S(148)) * e_t
        c.create_line(pivot_x + S(2), pivot_y + S(4), needle_x + S(2), needle_y + S(5), fill=_shade(bg_col, 0.65), width=3)  # sombra del brazo
        c.create_line(pivot_x, pivot_y, needle_x, needle_y, fill="#d6d3d1", width=3)
        c.create_line(pivot_x - 1, pivot_y - 1, needle_x - 1, needle_y - 1, fill="#ffffff", width=1)  # brillo metálico
        c.create_rectangle(needle_x - S(4), needle_y - S(5), needle_x + S(4), needle_y + S(5), fill=acc, outline="#000000")
        c.create_line(needle_x, needle_y + S(5), needle_x, needle_y + S(8), fill="#d6d3d1", width=2)  # aguja
        if SH:  # desplaza disco, funda y brazo a la derecha; la textura de fondo se queda
            for it in c.find_all():
                if it != tex_id:
                    c.move(it, SH, 0)

    def _draw_cassette(self, c, k, acc):
        """Cassette con carcasa, tornillos, etiqueta con la carátula, ventana con carretes dentados y cinta según el progreso."""
        S = lambda v: v * k
        light = bool(self.skin.get("light"))
        body = "#cdc8b8" if light else "#2a2a30"
        edge = "#8f8a78" if light else "#0c0c10"
        hi = "#ebe7d8" if light else "#44444c"
        try:
            dur = float(self.current_track_duration or 0)
            prog = max(0.0, min(1.0, self.engine.get_position() / dur)) if dur > 0 else 0.0
        except Exception:
            prog = 0.0

        def rrect(x0, y0, x1, y1, r, **kw):
            pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
            return c.create_polygon(*pts, smooth=True, **kw)

        # sombra, carcasa y brillo superior
        rrect(S(6), S(29), S(162), S(130), S(8), fill="#000000" if not light else "#9a9788", outline="")
        rrect(S(3), S(24), S(159), S(125), S(8), fill=body, outline=edge, width=2)
        c.create_line(S(10), S(27), S(152), S(27), fill=hi, width=2)
        c.create_rectangle(S(3 + 8), S(24 + 2), S(159 - 8), S(24 + 7), fill=acc, outline="")

        # tornillos
        for sx, sy in ((11, 37), (151, 37), (11, 113), (151, 113)):
            c.create_oval(S(sx - 3.5), S(sy - 3.5), S(sx + 3.5), S(sy + 3.5), fill="#b6bac2", outline="#575b63")
            c.create_line(S(sx - 2.2), S(sy - 2.2), S(sx + 2.2), S(sy + 2.2), fill="#474b53")

        # etiqueta de papel con carátula + texto
        lx0, ly0, lx1, ly1 = 20, 33, 146, 76
        c.create_rectangle(S(lx0), S(ly0), S(lx1), S(ly1), fill="#f3ead2", outline="#b8ad90")
        c.create_rectangle(S(lx0), S(ly1 - 5), S(lx1), S(ly1), fill=acc, outline="")
        cs = int(S(36))
        if self.current_cover_pil:
            key = (id(self.current_cover_pil), cs)
            if getattr(self, "_cass_key", None) != key:
                self._cass_key = key
                self._cass_img = ImageTk.PhotoImage(self.current_cover_pil.resize((cs, cs), Image.Resampling.LANCZOS))
            c.create_image(S(lx0 + 3) + cs / 2, S(ly0 + 2) + cs / 2, image=self._cass_img)
            c.create_rectangle(S(lx0 + 3), S(ly0 + 2), S(lx0 + 3) + cs, S(ly0 + 2) + cs, outline="#6b6552")
        else:
            c.create_rectangle(S(lx0 + 3), S(ly0 + 2), S(lx0 + 3) + cs, S(ly0 + 2) + cs, fill="#d8cfb4", outline="#6b6552")
            c.create_text(S(lx0 + 3) + cs / 2, S(ly0 + 2) + cs / 2, text="♪", fill="#6b6552", font=("Helvetica", max(8, int(16 * k))))
        tx = S(lx0 + 8) + cs
        title = self.np_title.cget("text") or "Sin reproducción"
        artist = self.np_artist.cget("text") or ""
        c.create_text(tx, S(46), text=title[:36], anchor="w", width=S(lx1 - lx0 - 50), fill="#1f2937", font=("Helvetica", max(7, int(8.5 * k)), "bold"))
        c.create_text(tx, S(63), text=artist[:34], anchor="w", width=S(lx1 - lx0 - 50), fill="#4b5563", font=("Helvetica", max(6, int(7.5 * k))))

        # ventana transparente con los carretes
        c.create_polygon(S(46), S(126), S(54), S(113), S(112), S(113), S(120), S(126), fill="#1d1d22" if not light else "#aaa58f", outline=edge)
        rrect(S(34), S(80), S(132), S(113), S(6), fill="#0e0e12", outline="#6b6f78", width=1)
        c.create_line(S(40), S(83), S(70), S(83), fill="#5b5f68")  # reflejo del cristal
        for cx, frac in ((S(62), 1.0 - prog), (S(104), prog)):
            cy = S(96.5)
            r_tape = S(7.5 + 7 * frac)
            c.create_oval(cx - r_tape, cy - r_tape, cx + r_tape, cy + r_tape, fill="#4a2f1d", outline="#2a1a10")
            c.create_oval(cx - r_tape + 2, cy - r_tape + 2, cx + r_tape - 2, cy + r_tape - 2, outline="#5e3d27")
            r_hub = S(7)
            c.create_oval(cx - r_hub, cy - r_hub, cx + r_hub, cy + r_hub, fill="#e7e9ee", outline="#7c828d", width=1)
            c.create_oval(cx - S(3.4), cy - S(3.4), cx + S(3.4), cy + S(3.4), fill="#0e0e12", outline="")
            for j in range(6):  # dientes del carrete
                a = math.radians(self.vinyl_angle + j * 60)
                c.create_line(cx + math.cos(a) * S(3.4), cy + math.sin(a) * S(3.4), cx + math.cos(a) * S(6.4), cy + math.sin(a) * S(6.4), fill="#0e0e12", width=max(2, int(1.6 * k)))
        # cinta hacia el cabezal
        c.create_line(S(62), S(96.5) + S(7.5 + 7 * (1.0 - prog)), S(58), S(113), fill="#4a2f1d", width=2)
        c.create_line(S(104), S(96.5) + S(7.5 + 7 * prog), S(108), S(113), fill="#4a2f1d", width=2)
        c.create_line(S(58), S(113), S(108), S(113), fill="#4a2f1d", width=2)
        for hx in (58, 83, 108):
            c.create_oval(S(hx - 2.5), S(119 - 2.5), S(hx + 2.5), S(119 + 2.5), fill="#0e0e12", outline=edge)

    def _set_player_style(self, label):
        self.player_style = {"Vinilo": "vinilo", "Carátula": "caratula", "Cassette": "cassette"}.get(label, "vinilo")
        save_setting("player_style", self.player_style)
        self._vinyl_cache_album_id = None
        self._draw_vinyl_or_cover()

    def _set_vu_style(self, label):
        self.vu_style = "led" if label == "LED" else "aguja"
        save_setting("vu_style", self.vu_style)
        self.vu_canvas.delete("all")
        self._vu_state.clear()

    # ---- Modo reproductor (pantalla completa) ----
    def open_player_view(self):
        """Vista reproductor integrada: el mismo diseño del Modo reproductor, dentro de la ventana normal (sustituye al panel
        de tres columnas, deja visibles la barra superior, los controles inferiores y los accesos) y escala con la ventana."""
        if self.pm_win is not None:
            return self._pm_close()
        self._pm_lib_mode = False
        return self.open_player_mode(embed=True)

    def open_minimal_view(self):
        """Vista tradicional minimalista: Biblioteca a la izquierda y, en lugar de álbum + pestañas, el disco, el título y los
        botones (mezcla del Mini y el Modo reproductor). Los controles inferiores se mantienen."""
        if self.pm_win is not None:
            return self._pm_close()
        self._pm_lib_mode = True
        return self.open_player_mode(embed=True)

    def _pm_toggle_text(self):
        self._pm_hide_text = not getattr(self, "_pm_hide_text", False)
        if getattr(self, "_pm_embed", False):
            self._pm_reopen()
        else:
            w = self.pm_win
            if w is None:
                return
            rect = getattr(self, "_pm_rect_used", None)
            self.pm_win = None
            for ch in w.winfo_children():
                ch.destroy()
            self.open_player_mode(rect=rect, existing=w)

    def _pm_reopen(self):
        """Rehace la vista integrada con el tamaño actual de la ventana o con el skin nuevo (mismo código del Modo reproductor)."""
        w = self.pm_win
        if w is None or not getattr(self, "_pm_embed", False):
            return
        panel = getattr(self, "_pm_panel", "Letra")
        self.pm_win = None
        try:
            self.main_paned.forget(w)
        except Exception:
            pass
        try:
            w.destroy()
        except Exception:
            pass
        self.open_player_mode(embed=True)
        if panel == "Lista" and self._view_open("player", "queue"):
            panel = "Letra"
        try:
            self._pm_seg.set(panel)
            self._pm_set_panel(panel)
        except Exception:
            pass

    def _pm_on_configure(self, e):
        if e.widget is not self.pm_win:
            return
        size = (e.width, e.height)
        if size == getattr(self, "_pm_embed_size", None):
            return
        self._pm_embed_size = size
        if getattr(self, "_pm_cfg_job", None):
            try:
                self.after_cancel(self._pm_cfg_job)
            except Exception:
                pass
        self._pm_cfg_job = self.after(220, self._pm_reopen)

    def open_player_mode(self, rect=None, embed=False, existing=None):
        """Pantalla completa en el monitor de la app. Diseño proporcional a la pantalla; horizontal o vertical según su relación de aspecto.
        rect=(x, y, ancho, alto) solo para pruebas (ventana normal de ese tamaño)."""
        if self.pm_win is not None and existing is None:
            return self._pm_close()
        s = self.skin
        if embed:
            self._pm_embed = True
            if existing is None:
                win = tk.Frame(self.main_paned, bg=s["col2_bg"])
                self._view_add_player(win)
                win.bind("<Configure>", self._pm_on_configure)
            else:
                win = existing
                win.configure(bg=s["col2_bg"])
            win.update_idletasks()
            sw, sh = max(400, win.winfo_width()), max(300, win.winfo_height())
            self._pm_embed_size = (win.winfo_width(), win.winfo_height())
            mx = my = 0
        elif existing is not None:  # reconstrucción en el mismo Toplevel (no se destruye: en pantalla completa macOS minimizaba la app)
            self._pm_embed = False
            win = existing
            win.update_idletasks()
            sw, sh = win.winfo_width(), win.winfo_height()
            mx = my = 0
        else:
            self._pm_embed = False
            mx, my, sw, sh = rect or self._monitor_rect()
            win = tk.Toplevel(self)
            win.withdraw()
            win.configure(bg=s["col2_bg"])
            win.geometry(f"{sw}x{sh}+{mx}+{my}")  # en el monitor donde está la app
            win.update_idletasks()
            win.deiconify()
        if rect is not None and not embed and existing is None:  # prueba en ventana: usa el tamaño real que concede el sistema (no puede superar la pantalla)
            win.update()
            if win.winfo_width() > 100 and win.winfo_height() > 100:
                sw, sh = win.winfo_width(), win.winfo_height()
        if rect is None and not embed and existing is None:
            try:
                win.attributes("-fullscreen", True)
            except Exception:
                pass
        self.pm_win = win
        self._pm_last_key = None
        self._pm_text_key = None
        self._pm_ticks = 0
        self._pm_motion = time.time()
        self._pm_ctrl_visible = True
        self._pm_vu_state = {}
        if not embed:
            win.protocol("WM_DELETE_WINDOW", self._pm_close)
            win.bind("<Escape>", lambda _e: self._pm_close())
            win.bind("<space>", lambda e: None if isinstance(e.widget, tk.Entry) else self.toggle_pause())
            win.bind("<Left>", lambda _e: self._skip_relative(-10))
            win.bind("<Right>", lambda _e: self._skip_relative(10))
            win.bind("<Motion>", lambda _e: setattr(self, "_pm_motion", time.time()))
        bg = s["col2_bg"]

        side_w = pw = 0
        if not embed:  # pantalla completa: columnas propias (otra ventana no puede alojar los widgets de la principal)
            pw = max(260, min(380, int(sw * 0.2)))
            for kind, edge in (("lib", "left"), ("queue", "right")):
                if self._view_open("full", kind):
                    Panels.SidePanel(win, self, kind, pw, k=max(1.0, min(1.5, sh / 1000.0))).pack(side=edge, fill="y")
                    side_w += pw
        full_w, sw = sw, sw - side_w
        # escala proporcional a la pantalla (1.0 = 1920x1080) y diseño según relación de aspecto
        u = max(0.7, min(2.0, min(sw / 1920.0, sh / 1080.0)))
        horizontal = (sw / float(sh)) >= 1.25
        self._pm_u = u
        lib_mode = bool(embed and getattr(self, "_pm_lib_mode", False))
        hide_txt = bool(getattr(self, "_pm_hide_text", False)) or lib_mode
        # con columnas abiertas y poco ancho, la letra deja sitio al disco
        cramped = sw < 1000 and (side_w > 0 or (embed and any(self._view_open("player", n) for n in ("lib", "queue"))))
        hide_txt = hide_txt or cramped
        self._pm_rect_used = rect
        left_w = (sw if hide_txt else sw * 0.66) if horizontal else sw
        left_h = sh if (horizontal or hide_txt) else sh * 0.66
        F = lambda n: max(8, int(n * u))

        right = tk.Frame(win, bg=s["col3_bg"])
        if horizontal:
            right.configure(width=int(sw * 0.34))
            if not hide_txt:
                right.pack(side="right", fill="y")
        else:
            right.configure(height=int(sh * 0.32))
            if not hide_txt:
                right.pack(side="bottom", fill="x")
        right.pack_propagate(False)
        left = tk.Frame(win, bg=bg)
        left.pack(side="left" if horizontal else "top", fill="both", expand=True)

        # disco / carátula / cassette en grande
        self._pm_k = max(0.8, min(left_h * (0.56 if embed else 0.40) / 150.0, left_w * (0.66 if embed else 0.48) / 164.0))
        self.pm_disc = tk.Canvas(left, width=int(164 * self._pm_k), height=int(155 * self._pm_k), bg=bg, highlightthickness=0)
        self.pm_disc.pack(pady=(int(left_h * 0.03), 4))
        self.pm_disc.bind("<Double-Button-1>", lambda _e: self._pm_close())
        self._pm_wrap = int(left_w * 0.9)
        tk.Label(left, text="A H O R A   S U E N A", bg=bg, fg=s["accent"], font=(FONT_SANS, F(13 if embed else 11), "bold")).pack(pady=(F(4), F(2)))
        self.pm_title = tk.Label(left, text="", bg=bg, fg=s["text_main"], font=(FONT_SERIF, F(46 if embed else 34), "bold"))
        self.pm_title.pack()
        self.pm_artist = tk.Label(left, text="", bg=bg, fg=s["text_sub"], font=(FONT_SERIF, F(26 if embed else 18), "italic"))
        self.pm_artist.pack(pady=(F(2), F(14)))

        # fila analógica: vúmetros de aguja + VFD + perilla
        row = tk.Frame(left, bg=bg)
        if not embed:  # en la vista integrada vúmetros, tiempo y espectro sobran: ya están en la barra principal
            row.pack(pady=6)
        vu_w = int(left_w * 0.36)
        self.pm_vu = tk.Canvas(row, width=vu_w, height=int(min(left_h * 0.17, vu_w * 0.45)), bg=bg, highlightthickness=0)
        mid = tk.Frame(row, bg=bg)
        if not embed:
            self.pm_vu.pack(side="left", padx=F(10))
            mid.pack(side="left", padx=F(14))
        self.pm_time = tk.Label(mid, text="0:00 / 0:00", bg=bg, fg=s["text_main"], font=("Menlo", F(30), "bold"), padx=F(16), pady=F(6))
        if not embed:
            self.pm_time.pack()
        self.pm_tech = tk.Label(mid, text="", bg=bg, fg=s["text_sub"], font=(FONT_SANS, F(12)))
        if not embed:
            self.pm_tech.pack(pady=(F(8), 0))
        _kf = (s["card_bg"], s["sash_bg"], s["bg"] if "bg" in s else s["col2_bg"], s["sash_bg"], s["text_sub"]) if s.get("light") else None
        self.pm_knob = AnalogKnob(row, size=F(100), value=self.vol_slider.get(), command=lambda v: (self.vol_slider.set(v), self.engine.set_volume(float(v)), self.vol_knob.set(v)), bg=bg, accent=s["accent"], face=_kf)
        if not embed:
            self.pm_knob.pack(side="left", padx=F(10))
        self.pm_spec = tk.Canvas(left, height=int(left_h * 0.08), bg=bg, highlightthickness=0)
        if not embed:
            self.pm_spec.pack(fill="x", padx=int(left_w * 0.12), pady=(F(14), 0))
        self._pm_spec_bars = SpectrumBars(self.pm_spec, tag="spec_pm")

        # panel de texto
        self._pm_panel = "Letra"
        seg = ctk.CTkSegmentedButton(right, values=["Letra", "Acordes", "Reseña"] + ([] if self._view_open("full" if not embed else "player", "queue") else ["Lista"]), command=self._pm_set_panel, height=F(34),
                                     font=ctk.CTkFont(family=FONT_SANS, size=F(13), weight="bold"), corner_radius=F(17),
                                     fg_color=s["col3_bg"], selected_color=s["accent"], selected_hover_color=s["accent_hover"],
                                     unselected_color=s["col3_bg"], unselected_hover_color=s["sash_bg"], text_color=s["text_main"])
        seg.set("Letra")
        self._pm_seg = seg
        seg.pack(fill="x", padx=F(28), pady=(max(50, F(56)), F(10)))  # deja libre «Ocultar letra», que tapaba «Lista»
        tk.Frame(right, height=1, bg=s["sash_bg"]).pack(fill="x", padx=F(28))
        self.pm_text = ctk.CTkTextbox(right, font=ctk.CTkFont(family=FONT_SERIF, size=F(19)), wrap="word", fg_color=s["col3_bg"],
                                      text_color=s["text_main"], corner_radius=0, border_spacing=F(8))
        self.pm_text.pack(fill="both", expand=True, padx=F(20), pady=(F(10), F(20)))
        self.pm_text._textbox.configure(spacing1=F(1), spacing3=F(1))
        self.pm_text._textbox.tag_configure("cur", foreground=s["accent"], font=(FONT_SERIF, F(19), "bold"))

        # botón para ocultar/mostrar el panel de letra (arriba a la derecha)
        self._pm_txt_btn = Panels.Pill(win, self, I18N.tr("Mostrar letra" if hide_txt else "Ocultar letra"),
                                       "queue" if hide_txt else "close", self._pm_toggle_text, size=F(12))
        # botones de las columnas laterales, arriba a cada lado
        view = "full" if not embed else ("minimal" if lib_mode else "player")
        host = left if not embed else win
        btn_lib = Panels.toggle_label(host, self, "lib", self._view_open(view, "lib"), lambda: self._view_toggle("lib"), F(12))
        btn_lib.place(x=14, rely=0.012, anchor="nw")
        btn_queue = Panels.toggle_label(win, self, "queue", self._view_open(view, "queue"), lambda: self._view_toggle("queue"), F(12))
        btn_queue.place(relx=1.0, x=-(10 + (pw if not embed and self._view_open("full", "queue") else 0)), rely=0.012, anchor="ne")
        if not lib_mode and not cramped:
            win.update_idletasks()
            gap = btn_queue.winfo_reqwidth() + 14 + (pw if not embed and self._view_open("full", "queue") else 0)
            self._pm_txt_btn.place(relx=1.0, x=-gap, rely=0.012, anchor="ne")
            tk.Misc.tkraise(self._pm_txt_btn)
        tk.Misc.tkraise(self._pm_txt_btn)

        # controles mínimos (se atenúan solos)
        lib_w = pw if not embed and self._view_open("full", "lib") else 0
        self._pm_ctrl_relx = (lib_w + left_w / 2.0) / full_w
        self._pm_ctrl_rely = 0.975 if horizontal else (left_h / sh) - 0.01
        self.pm_ctrl = ctk.CTkFrame(win, fg_color=s["card_bg"], corner_radius=F(26), border_width=1, border_color=s["sash_bg"])
        if not embed:  # en la vista integrada los controles ya están en la barra inferior de la ventana
            self.pm_ctrl.place(relx=self._pm_ctrl_relx, rely=self._pm_ctrl_rely, anchor="s")
        else:
            self._pm_ctrl_visible = False
        bkw = dict(width=F(54), height=F(40), corner_radius=F(20), font=ctk.CTkFont(size=F(18)), fg_color=THEME["btn_bg"], hover_color=THEME["btn_hover"])
        TransportPill(self.pm_ctrl, self, F(56)).pack(side="left", padx=(12, 4), pady=8)
        self.pm_play = ctk.CTkButton(self.pm_ctrl, text="▶", command=self.toggle_pause, **dict(bkw, width=F(64), fg_color=s["accent"], hover_color=s["accent_hover"]))
        self.pm_prog = tk.Canvas(self.pm_ctrl, width=int(left_w * 0.28), height=18, bg=s["card_bg"], highlightthickness=0, cursor="hand2")
        self.pm_prog.pack(side="left", padx=12)
        self.pm_prog.bind("<Button-1>", self._pm_seek)
        self.pm_prog.bind("<B1-Motion>", self._pm_seek)
        ctk.CTkButton(self.pm_ctrl, text="✕ Salir", command=self._pm_close, **dict(bkw, width=F(80), font=ctk.CTkFont(size=F(13)))).pack(side="left", padx=(4, 12), pady=8)
        self._fix_text_contrast(win)
        win.focus_force()
        self._pm_refresh_text(force=True)
        self._pm_tick()

    def _pm_close(self):
        w = self.pm_win
        self.pm_win = None
        if w is not None:
            if getattr(self, "_pm_embed", False):
                try:
                    self.main_paned.forget(w)
                except Exception:
                    pass
            try:
                w.destroy()
            except Exception:
                pass
        if getattr(self, "_pm_embed", False):
            self._pm_embed = False
            self._view_restore_panes()
        self._pm_lib_mode = False
        self._vinyl_cache_album_id = None
        self._draw_vinyl_or_cover()

    # ── columnas laterales de las vistas de reproductor (v94) ──
    def _view_open(self, view, kind):
        """¿Está abierta la columna `kind` ("lib" | "queue") en la vista? En Minimalista la Biblioteca viene abierta."""
        if view == "minimal" and kind == "lib":
            return not self.sidebar_collapsed
        return (view, kind) in self.__dict__.setdefault("_view_cols", set())

    def _view_toggle(self, kind):
        if getattr(self, "_pm_embed", False):
            view = "minimal" if getattr(self, "_pm_lib_mode", False) else "player"
        else:
            view = "full"
        if view == "minimal" and kind == "lib":
            self.toggle_sidebar_panel()
        else:
            self.__dict__.setdefault("_view_cols", set()).symmetric_difference_update({(view, kind)})
        if view == "full":
            w, rect = self.pm_win, getattr(self, "_pm_rect_used", None)
            self.pm_win = None
            for ch in w.winfo_children():
                ch.destroy()
            self.open_player_mode(rect=rect, existing=w)
        else:
            self._pm_reopen()

    def _view_add_player(self, win):
        """Coloca el reproductor como columna central del main_paned, con las columnas reales a los lados si están abiertas."""
        pm = self.main_paned
        view = "minimal" if getattr(self, "_pm_lib_mode", False) else "player"
        if not getattr(self, "_ml_active", False):
            self._ml_saved = (self.col1_frame.winfo_width(), self.col2_paned.winfo_width(), self.col3_frame.winfo_width())
            self._ml_active = True
        for pane in (self.col1_frame, self.col2_paned, self.col3_frame):
            pm.forget(pane)
        w1, _w2, w3 = self._ml_saved
        lib, queue = self._view_open(view, "lib"), self._view_open(view, "queue")
        if lib:
            pm.add(self.col1_frame, minsize=220, width=max(260, min(345, w1)), stretch="never")
        pm.add(win, minsize=360, stretch="always", **({} if view == "minimal" or lib or queue else {"padx": 0, "pady": 0}))
        if queue:
            pm.add(self.col3_frame, minsize=380, width=max(380, min(440, w3)), stretch="never")
            self.tabs.set("Cola & Historial")

    def _view_restore_panes(self):
        """Vuelve a la vista normal con las columnas y anchos que había."""
        if not getattr(self, "_ml_active", False):
            return
        self._ml_active = False
        pm = self.main_paned
        w1, w2, w3 = self._ml_saved
        for pane in (self.col1_frame, self.col2_paned, self.col3_frame):
            pm.forget(pane)
        if not self.sidebar_collapsed:
            pm.add(self.col1_frame, minsize=220, width=w1 if w1 > 1 else 345, stretch="last")
        pm.add(self.col2_paned, minsize=350, width=w2 if w2 > 1 else 475)
        if not getattr(self, "col3_hidden", False):
            pm.add(self.col3_frame, minsize=380, width=w3 if w3 > 1 else 480, stretch="last")

    def _panel_albums(self):
        conn = get_db()
        rows = conn.execute("SELECT id, title, artist, year, cover_path FROM albums ORDER BY artist COLLATE NOCASE, year, title COLLATE NOCASE").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def _panel_style(self):
        """Colores de las columnas del mini y la pantalla completa: los mismos de las tarjetas de la ventana principal."""
        s = self.skin
        return {"win": s["col2_bg"], "lib_card": s["col1_bg"], "queue_card": s["col3_bg"], "edge": self._pane_card_colors(),
                "row": s["card_bg"], "txt": s["text_main"], "sub": s["text_sub"], "accent": s["accent"], "sel": s["card_sel"],
                "head": s["accent_secondary"]}

    def _panel_enqueue(self, album_id):
        self.play_queue.extend(self._album_tracks_db(album_id))
        self._refresh_queue_view()
        self._schedule_gapless_preload()

    def _pm_set_panel(self, name):
        self._pm_panel = name
        self._pm_refresh_text(force=True)

    def _pm_seek(self, e):
        w = max(1, self.pm_prog.winfo_width())
        if self.current_track_duration:
            self.engine.seek(max(0.0, min(1.0, e.x / w)) * self.current_track_duration)

    def _pm_refresh_text(self, force=False):
        try:
            p = self._pm_panel
            if p == "Lista":
                cur = self.queue_index
                txt = "\n".join(f"{'▶ ' if i == cur else f'{i + 1:02d}. '}{tr['title']} — {tr['artist']}" for i, tr in enumerate(self.play_queue)) or "La lista de reproducción está vacía."
            else:
                src = {"Letra": self.lyrics_textbox, "Acordes": self.tabs_textbox, "Reseña": self.review_textbox}[p]
                txt = src.get("1.0", "end").strip() or f"Sin {p.lower()} para esta pista. Ábrela en la ventana principal para cargarla."
            key = (p, txt)
            if force or key != self._pm_text_key:
                self._pm_text_key = key
                tb = self.pm_text
                tb.configure(state="normal")
                tb.delete("1.0", "end")
                tb.insert("1.0", txt)
                if p == "Lista" and self.queue_index >= 0:
                    tb._textbox.tag_add("cur", f"{self.queue_index + 1}.0", f"{self.queue_index + 1}.end")
                tb.configure(state="disabled")
        except Exception:
            pass

    @staticmethod
    def _pm_fmt(sec):
        sec = int(max(0, sec or 0))
        return f"{sec // 60}:{sec % 60:02d}"

    def _pm_tick(self):
        w = self.pm_win
        if w is None:
            return
        try:
            if not w.winfo_viewable():
                return
        except Exception:
            return
        s = self.skin
        eng = self.engine
        playing = eng.is_playing and not eng.is_paused
        self._pm_ticks += 1
        title, artist = self.np_title.cget("text"), self.np_artist.cget("text")
        key = (title, self.selected_album_id, self.player_style)
        if playing or key != self._pm_last_key:
            self._pm_last_key = key
            self._draw_vinyl_or_cover(self.pm_disc, self._pm_k)
        if self.pm_title.cget("text") != title:
            cap = max(12, int(self._pm_wrap / ((46 if getattr(self, "_pm_embed", False) else 26) * self._pm_u * 0.55)))
            self.pm_title.configure(text=(title if len(title) <= cap else title[:cap - 1] + "…"))
            self.pm_artist.configure(text=(artist if len(artist) <= cap + 8 else artist[:cap + 7] + "…"))
            self.pm_tech.configure(text=self.np_tech.cget("text"))
        # vúmetros (agujas L/R o LED)
        vw, vh = self.pm_vu.winfo_width(), self.pm_vu.winfo_height()
        if vw > 40 and vh > 20:
            if self.vu_style == "led":
                render_led_vu(self.pm_vu, vw, vh, eng.vu_levels, eng.vu_peaks, s)
            else:
                m = vw // 2
                render_vu_pair(self.pm_vu, [(4, 4, m - 4, vh - 4), (m + 4, 4, vw - 4, vh - 4)], eng.vu_levels, eng.vu_peaks, ("L", "R"), s, False, self._pm_vu_state)
        sw_, sh_ = self.pm_spec.winfo_width(), self.pm_spec.winfo_height()
        if sw_ > 20 and sh_ > 10:
            self._pm_spec_bars.draw(eng.spectrum_bars, 2, sw_ - 2, sh_ - 3, sh_ - 6, 2, 2.0, s)
        pos = eng.get_position() if (eng.is_playing) else 0.0
        dur = self.current_track_duration or 0.0
        self.pm_time.configure(text=f"{self._pm_fmt(pos)} / {self._pm_fmt(dur)}")
        self.pm_play.configure(text="⏸" if playing else "▶")
        pw, ph = self.pm_prog.winfo_width(), 18
        self.pm_prog.delete("all")
        self.pm_prog.create_rectangle(0, 7, pw, 11, fill=s["wave_bg"], outline="")
        if dur > 0:
            self.pm_prog.create_rectangle(0, 7, pw * max(0.0, min(1.0, pos / dur)), 11, fill=s["accent"], outline="")
        if self._pm_ticks % 40 == 0:
            self._pm_refresh_text()
        # controles que se atenúan solos
        idle = time.time() - self._pm_motion > 4.0
        if getattr(self, "_pm_embed", False):
            pass  # vista integrada: sin controles flotantes ni cursor oculto
        elif idle and self._pm_ctrl_visible:
            self.pm_ctrl.place_forget(); self._pm_ctrl_visible = False
            w.configure(cursor="none")
        elif not idle and not self._pm_ctrl_visible:
            self.pm_ctrl.place(relx=self._pm_ctrl_relx, rely=self._pm_ctrl_rely, anchor="s"); self._pm_ctrl_visible = True
            w.configure(cursor="")

    def _apply_size_settings(self):
        """Aplica tamaños del disco y de la barra inferior (ajustables desde ⋯ Más → Tamaño)."""
        kd, kb = self._disc_k(), self._bar_k()
        self.vinyl_canvas.configure(width=int(164 * kd), height=int(150 * kd))
        self.bottom_bar.configure(height=int(188 * max(1.0, kb)))
        self.np_cover_label.configure(width=int(100 * kb), height=int(100 * kb))
        self.wave_canvas.configure(height=int(44 * self._bar_kt()))
        self.np_frame.configure(width=int(364 * (1 + (kb - 1) * 0.6)))
        self.right_ctrl.configure(width=int(344 * (1 + (kb - 1) * 0.6)))
        self.np_title.configure(font=ctk.CTkFont(size=int(13 * kb), weight="bold"))
        self.np_artist.configure(font=ctk.CTkFont(size=int(12 * kb)))
        kt = self._bar_kt()
        self.spec_canvas.configure(height=int(52 * kt))
        self.vu_canvas.configure(height=int(60 * max(1.0, kt)))
        self._vinyl_cache_album_id = None
        self._vinyl_frames_cache.clear()
        self._draw_vinyl_or_cover()

    def _set_size(self, key, val):
        save_setting(key, str(val))
        self._apply_size_settings()

    def _build_export_tab(self):
        wrap = ctk.CTkFrame(self.tab_export, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=14, pady=12)

        ctk.CTkLabel(
            wrap,
            text="EXTRACTOR Y CONVERSOR AUDIÓFILO (FLAC SIN PÉRDIDA)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=PAL["head"],
            anchor="w"
        ).pack(fill="x", pady=(4, 6))

        desc = (
            "Separa discos de imagen única (.flac / .ape / .wav con .cue o .iso SACD) en canciones individuales FLAC puras:\n"
            "• Conserva la tasa de muestreo y bits originales (Bit-Perfect).\n"
            "• Incrusta metadatos y carátula en cada archivo dentro de 'Tracks_FLAC' y re-indexa."
        )
        ctk.CTkLabel(wrap, text=desc, font=ctk.CTkFont(size=12), text_color=PAL["txt"], justify="left", wraplength=500, anchor="w").pack(fill="x", pady=(0, 12))

        self.export_info_lbl = ctk.CTkLabel(
            wrap,
            text="Selecciona un álbum en la biblioteca para inspeccionar su formato.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#fbbf24",
            anchor="w"
        )
        self.export_info_lbl.pack(fill="x", pady=(0, 12))

        btn_row = ctk.CTkFrame(wrap, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 12))

        self.export_btn = ctk.CTkButton(
            btn_row,
            text="Separar y Exportar Pistas en FLAC (Mejor Calidad)",
            fg_color="#059669",
            hover_color="#047857",
            height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.run_lossless_split_export
        )
        self.export_btn.pack(side="left")

        self.export_log = ctk.CTkTextbox(wrap, font=ctk.CTkFont(family="Menlo", size=11), fg_color=PAL["well"], border_width=1, border_color="#262b36")
        self.export_log.pack(fill="both", expand=True)

    def _log_export(self, msg: str):
        self.after(0, lambda: (self.export_log.insert("end", msg + "\n"), self.export_log.see("end")))

    def run_lossless_split_export(self):
        if not self.selected_album_id or not self.current_album_tracks:
            return messagebox.showinfo("Aviso", "Selecciona primero un álbum en la biblioteca.")

        conn = get_db()
        alb = dict(conn.execute("SELECT * FROM albums WHERE id = ?", (self.selected_album_id,)).fetchone())
        conn.close()

        tracks = list(self.current_album_tracks)
        folder = Path(alb["folder_path"])
        out_dir = folder / "Tracks_FLAC"
        cover_path = alb.get("cover_path")

        self.export_btn.configure(state="disabled")
        self.export_log.delete("1.0", "end")
        self._log_export(f"Iniciando exportación Bit-Perfect para: {alb['artist']} - {alb['title']}")
        self._log_export(f"Carpeta destino: {out_dir}\n")

        def worker():
            try:
                out_dir.mkdir(exist_ok=True)
                ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
                exported = 0

                for tr in tracks:
                    fpath = tr["file_path"]
                    t_num = tr.get("track_number") or (exported + 1)
                    safe_title = re.sub(r'[\\/*?:"<>|]', "_", tr["title"]).strip()
                    out_file = out_dir / f"{t_num:02d} - {safe_title}.flac"

                    self._log_export(f"[{t_num:02d}/{len(tracks):02d}] Exportando: {tr['title']}...")

                    if "::cue::" in fpath:
                        src_audio, rest = fpath.split("::cue::", 1)
                        start_s, end_s = rest.split("::", 1)
                        cmd = [ffmpeg_bin, "-y", "-ss", start_s]
                        if end_s != "None":
                            cmd.extend(["-to", end_s])
                        cmd.extend([
                            "-i", src_audio,
                            "-c:a", "flac",
                            "-compression_level", "8",
                            "-metadata", f"title={tr['title']}",
                            "-metadata", f"artist={tr['artist']}",
                            "-metadata", f"album={alb['title']}",
                            "-metadata", f"album_artist={alb['artist']}",
                            "-metadata", f"track={t_num}",
                            str(out_file)
                        ])
                        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                    elif "::" in fpath and fpath.split("::")[0].lower().endswith(".iso"):
                        iso_file, track_num_str = fpath.split("::", 1)
                        tmp_dir = tempfile.mkdtemp()
                        subprocess.run(
                            ["sacd_extract", "-2", "-s", "-t", track_num_str, "-i", iso_file, "-o", tmp_dir],
                            check=True,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                        dsf_files = list(Path(tmp_dir).rglob("*.dsf"))
                        if not dsf_files:
                            raise RuntimeError(f"No se pudo extraer pista {track_num_str} desde ISO.")
                        subprocess.run([
                            ffmpeg_bin, "-y",
                            "-i", str(dsf_files[0]),
                            "-ar", "88200",
                            "-sample_fmt", "s32",
                            "-c:a", "flac",
                            "-compression_level", "8",
                            "-metadata", f"title={tr['title']}",
                            "-metadata", f"artist={tr['artist']}",
                            "-metadata", f"album={alb['title']}",
                            "-metadata", f"album_artist={alb['artist']}",
                            "-metadata", f"track={t_num}",
                            str(out_file)
                        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        shutil.rmtree(tmp_dir, ignore_errors=True)

                    else:
                        subprocess.run([
                            ffmpeg_bin, "-y",
                            "-i", fpath,
                            "-c:a", "flac",
                            "-compression_level", "8",
                            "-metadata", f"title={tr['title']}",
                            "-metadata", f"artist={tr['artist']}",
                            "-metadata", f"album={alb['title']}",
                            "-metadata", f"album_artist={alb['artist']}",
                            "-metadata", f"track={t_num}",
                            str(out_file)
                        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                    if cover_path and os.path.exists(cover_path) and out_file.exists():
                        try:
                            flac_audio = FLAC(str(out_file))
                            pic = Picture()
                            pic.type = 3
                            pic.mime = "image/jpeg"
                            pic.desc = "Front Cover"
                            pic.data = Path(cover_path).read_bytes()
                            flac_audio.add_picture(pic)
                            flac_audio.save()
                        except Exception:
                            pass

                    exported += 1

                self._log_export(f"\nExportación completada: {exported} pistas FLAC guardadas en {out_dir}")
                root_music = get_setting("music_folder")
                if root_music and os.path.exists(root_music):
                    self._log_export("Actualizando índice de biblioteca...")
                    self._scan_worker(root_music)
            except Exception as e:
                self._log_export(f"\nERROR durante la exportación: {e}")
            finally:
                self.after(0, lambda: self.export_btn.configure(state="normal"))

        threading.Thread(target=worker, daemon=True).start()

    def open_edit_album(self):
        if not self.selected_album_id:
            return messagebox.showinfo("Aviso", "Selecciona primero un álbum.")
        conn = get_db()
        alb = dict(conn.execute("SELECT * FROM albums WHERE id = ?", (self.selected_album_id,)).fetchone())
        conn.close()
        EditAlbumDialog(self, alb, on_saved=lambda: (self.load_albums(), self.select_album(self.selected_album_id)))

    def reveal_in_finder(self):
        if not self.selected_album_id:
            return
        conn = get_db()
        row = conn.execute("SELECT folder_path FROM albums WHERE id = ?", (self.selected_album_id,)).fetchone()
        conn.close()
        if row and row["folder_path"] and os.path.exists(row["folder_path"]):
            subprocess.run(["open", row["folder_path"]])

    # ---- v81: tramo A-B con el ratón sobre la barra de progreso ----
    _ab_selecting = False
    _ab_drag = None      # None | "nuevo" | "a" | "b"
    _ab_anchor = 0.0

    def _wave_t(self, x):
        w = max(1, self.wave_canvas.winfo_width())
        return max(0.0, min(1.0, x / w)) * self.current_track_duration

    def _wave_ready(self):
        return bool(self.engine.current_track) and not self.engine.is_stream_mode and self.current_track_duration > 0

    def _wave_handle_at(self, x):
        if self.ab_a is None or self.ab_b is None or not self._wave_ready():
            return None
        w = max(1, self.wave_canvas.winfo_width())
        d, k = min((abs(x - v / self.current_track_duration * w), k) for v, k in ((self.ab_a, "a"), (self.ab_b, "b")))
        return k if d <= 9 else None

    def _wave_hover(self, event):
        cur = "sb_h_double_arrow" if self._wave_handle_at(event.x) else ("crosshair" if self._ab_selecting else "hand2")
        self.wave_canvas.configure(cursor=cur)

    def ab_select_start(self):
        """Botón «Repetir tramo»: sin tramo, se elige arrastrando; con tramo, lo quita."""
        if self.ab_a is not None and self.ab_b is not None:
            self.ab_clear()
        elif self._ab_selecting:
            self._ab_selecting = False
            self._ab_refresh()
        elif self._wave_ready():
            self.ab_clear()
            self._ab_selecting = True
            self._ab_refresh()
        self._draw_waveform_seekbar()

    def _wave_press(self, event):
        if not self._wave_ready():
            return
        h = self._wave_handle_at(event.x)
        if self._ab_selecting:
            self._ab_drag, self._ab_anchor = "nuevo", self._wave_t(event.x)
        elif h:
            self._ab_drag = h
        else:
            self._on_waveform_click(event)

    def _wave_drag(self, event):
        if not self._wave_ready():
            return
        t = self._wave_t(event.x)
        if self._ab_drag == "nuevo":
            self.ab_a, self.ab_b = sorted((self._ab_anchor, t))
        elif self._ab_drag == "a" and self.ab_b is not None:
            self.ab_a = min(t, self.ab_b - 0.5)
        elif self._ab_drag == "b" and self.ab_a is not None:
            self.ab_b = max(t, self.ab_a + 0.5)
        else:
            self._on_waveform_click(event)
            return
        self._draw_waveform_seekbar()

    def _wave_release(self, _event=None):
        kind, self._ab_drag = self._ab_drag, None
        if not kind:
            return
        if self.ab_a is None or self.ab_b is None or self.ab_b - self.ab_a < 0.5:
            self.ab_a = self.ab_b = None  # solo un clic: se sigue esperando el arrastre
        else:
            if kind == "nuevo":
                self._ab_selecting = False
                self.ab_on = True
            pos = self.engine.get_position()
            if self.ab_on and (kind == "nuevo" or not self.ab_a <= pos < self.ab_b):
                self.engine.seek(self.ab_a, smooth=True)
            self._practice_save()
        self._ab_refresh()
        self._draw_waveform_seekbar()

    def _draw_ab_overlay(self, wc, w, h):
        """Banda y tiradores del tramo A-B (solo se redibuja si cambia)."""
        key = (w, h, self.ab_a, self.ab_b, self.ab_on, self._ab_selecting, self.current_track_duration, self.skin["accent"], self._wave_state.get("key"))
        if self._wave_state.get("ab") == key:
            return
        self._wave_state["ab"] = key
        wc.delete("ab")
        s = self.skin
        if self._ab_selecting and self.ab_b is None:
            wc.create_text(w / 2, 8, text=I18N.tr("Arrastra sobre la barra para elegir el tramo"), fill=s["text_main"], font=(FONT_SANS, 11, "bold"), tags="ab")
        if self.ab_a is None or self.current_track_duration <= 0:
            return
        xa = self.ab_a / self.current_track_duration * w
        xb = xa if self.ab_b is None else self.ab_b / self.current_track_duration * w
        col = s["accent"] if (self.ab_on or self._ab_drag) else s["text_sub"]
        band = wc.create_rectangle(xa, 0, xb, h, fill=_mix(s["card_bg"], col, 0.22), outline="", tags="ab")
        wc.tag_lower(band)
        for x, t, left in ((xa, self.ab_a, True), (xb, self.ab_b, False)):
            if t is None:
                continue
            wc.create_line(x, 0, x, h, fill=col, width=3, tags="ab")
            wc.create_rectangle(x - 5, h - 12, x + 5, h, fill=col, outline="", tags="ab")
            wc.create_text(min(max(x, 22), w - 22), 7, text=self._ab_fmt(t), fill=s["text_main"], font=(FONT_SANS, 10, "bold"), tags="ab")

    def _on_waveform_click(self, event):
        if self.engine.is_stream_mode or not self.engine.current_track or self.current_track_duration <= 0:
            return
        w = max(1, self.wave_canvas.winfo_width())
        ratio = max(0.0, min(1.0, event.x / w))
        self.engine.seek(ratio * self.current_track_duration)

    def _draw_waveform_seekbar(self):
        """Barras de la forma de onda creadas una vez por pista; en cada tick solo cambia el color
        de las barras recién reproducidas y se mueve el cursor."""
        wc = self.wave_canvas
        w = wc.winfo_width()
        h = wc.winfo_height()
        if w < 20 or h < 8:
            return
        s = self.skin

        src = self.engine.waveform_peaks or PLACEHOLDER_WAVE_PEAKS
        nb = max(48, int(w / 4.0))  # una barra cada ~4 px (fina, como en la referencia)
        if len(src) != nb:  # re-muestreo por máximo de cada tramo: conserva los picos
            m = len(src)
            peaks = [max(src[int(i * m / nb): max(int(i * m / nb) + 1, int((i + 1) * m / nb))]) for i in range(nb)]
        else:
            peaks = src
        num_p = len(peaks)
        st = self._wave_state
        onda = self.visual_mode == "onda"
        key = (w, h, num_p, id(s), onda)
        # Se compara la lista por identidad guardando la referencia (evita reutilización de id()).
        if st.get("key") != key or st.get("peaks_ref") is not src:
            wc.configure(bg=s["card_bg"])
            wc.delete("all")
            st["unplayed"] = _mix(s["card_bg"], s["text_sub"], 0.55)  # barras por reproducir: gris legible sobre la tarjeta
            pitch = w / float(num_p)
            bar_w = max(1.2, pitch * 0.5)
            gap = pitch - bar_w
            mid_y = h / 2.0
            wc.create_line(0, mid_y, w, mid_y, fill=_mix(s["card_bg"], s["text_sub"], 0.18), width=1)  # línea central sutil
            if not onda:  # barra de progreso lisa: segmentos contiguos de la misma altura
                bar_w, gap = pitch, 0.0
            items = []
            for i, pk in enumerate(peaks):
                x0 = i * (bar_w + gap)
                bh = max(2.0, pk * (h - 10) * 0.64) if onda else 7.0  # onda más contenida: deja aire arriba y abajo
                items.append(wc.create_rectangle(x0, mid_y - bh / 2.0, x0 + bar_w, mid_y + bh / 2.0, fill=st["unplayed"], outline=""))
            st.update(key=key, peaks_ref=src, items=items, played=0,
                      line=wc.create_line(0, 1, 0, h - 1, fill=s["text_main"], width=2, state="hidden"))

        pos = self.engine.get_position() if (self.engine.current_track and not self.engine.is_stream_mode) else 0.0
        prog_ratio = max(0.0, min(1.0, pos / max(0.1, self.current_track_duration))) if self.current_track_duration > 0 else 0.0

        # Barras "reproducidas": las i con i/num_p <= prog_ratio (igual que antes).
        played = min(num_p, int(math.floor(prog_ratio * num_p)) + 1)
        prev = st["played"]
        if played != prev:
            lo, hi = (prev, played) if played > prev else (played, prev)
            col = s["wave_fg"] if played > prev else st["unplayed"]
            for i in range(lo, hi):
                wc.itemconfigure(st["items"][i], fill=col)
            st["played"] = played

        if self.current_track_duration > 0 and not self.engine.is_stream_mode:
            cx = prog_ratio * w
            wc.coords(st["line"], cx, 1 if onda else h / 2 - 9, cx, h - 1 if onda else h / 2 + 9)
            wc.itemconfigure(st["line"], state="normal")
        else:
            wc.itemconfigure(st["line"], state="hidden")
        self._draw_ab_overlay(wc, w, h)

    def _visual_loop(self):
        try:
            self._visual_loop_body()
        except Exception as e:
            print("visual_loop error:", e)
            if not getattr(self, "_closing", False):
                self.after(200, self._visual_loop)

    def _visual_loop_body(self):
        # Ventana minimizada: no hay nada que dibujar.
        if self.state() == "iconic" or (self.state() == "withdrawn" and self.pm_win is None and self.mini_win is None):  # oculta: no se dibuja
            self.after(200, self._visual_loop)
            return
        s = self.skin
        self._vf = getattr(self, "_vf", 0) + 1
        heavy = (self._vf % 2 == 0)  # espectro/VU a ~30 fps; el disco gira a ~60 fps
        c = self.spec_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if heavy and self.pm_win is None and w > 20 and h > 10:
            self._spec_bars.draw(self.engine.spectrum_bars, 2, w - 2, h - 3, h - 6, 2, 2.0, s)

        vc = self.vu_canvas
        vw = vc.winfo_width()
        vh = vc.winfo_height()
        if heavy and self.pm_win is None and vw > 40 and vh > 20:
            mid = vw // 2
            if self.vu_style == "led":
                render_led_vu(vc, vw, vh, self.engine.vu_levels, self.engine.vu_peaks, s)
            else:
                render_vu_pair(
                    vc, [(3, 3, mid - 4, vh - 3), (mid + 4, 3, vw - 4, vh - 3)],
                    self.engine.vu_levels, self.engine.vu_peaks, ("L", "R"), s, True, self._vu_state
                )

        if self.player_style != "caratula" and self.engine.is_playing and not self.engine.is_paused:
            self.vinyl_angle = (self.vinyl_angle + 2.2) % 360.0
            if self.pm_win is None and not (self.mini_win is not None):
                self._draw_vinyl_or_cover()
        if self.pm_win is not None:
            self._pm_tick()

        self.after(16, self._visual_loop)

    def _configure_rich_text(self, textbox: ctk.CTkTextbox):
        textbox._textbox.tag_configure("heading", foreground=PAL["head"], font=("Helvetica", 15, "bold"), spacing1=8, spacing3=4)
        textbox._textbox.tag_configure("bold_inline", foreground=PAL["hi"], font=("Helvetica", 13, "bold"))

    def _insert_formatted_text(self, textbox: ctk.CTkTextbox, raw_text: str):
        textbox.delete("1.0", "end")
        if not raw_text:
            return
        for line in raw_text.splitlines():
            clean_line = line.strip()
            if re.match(r"^(\d+\.\s+\*\*|#{1,3}\s+|---\s+)", clean_line):
                display_line = clean_line.replace("**", "").replace("### ", "").replace("## ", "")
                textbox._textbox.insert("end", display_line + "\n", "heading")
            else:
                parts = re.split(r"(\*\*.*?\*\*)", line)
                for p in parts:
                    if p.startswith("**") and p.endswith("**") and len(p) > 4:
                        textbox._textbox.insert("end", p[2:-2], "bold_inline")
                    else:
                        textbox._textbox.insert("end", p)
                textbox._textbox.insert("end", "\n")

    def _change_output_device(self, choice: str):
        if getattr(self, "_hog_dev", None) is not None:  # el modo exclusivo es del dispositivo anterior: soltarlo
            CoreAudioHog.release(self._hog_dev)
            self._hog_dev = None
            messagebox.showinfo("Modo exclusivo", "Cambiaste de salida: el modo exclusivo se desactivó. Vuelve a activarlo si lo quieres en este dispositivo.")
        dev_idx = self.output_devices_map.get(choice)
        self.engine.output_device_index = dev_idx
        if self.engine.current_track and self.engine.is_playing and not self.engine.is_stream_mode:
            pos = self.engine.get_position()
            self.engine.play(self.engine.current_track, pos)

    def toggle_shuffle(self):
        self.shuffle_mode = not self.shuffle_mode
        self.shuffle_btn.configure(fg_color=self.skin["accent"] if self.shuffle_mode else THEME["btn_bg"])
        self._schedule_gapless_preload()

    def toggle_repeat(self):
        self.repeat_album = not self.repeat_album
        self.repeat_btn.configure(fg_color=self.skin["accent"] if self.repeat_album else THEME["btn_bg"])
        self._schedule_gapless_preload()

    # ---------- licencias y actualizaciones ----------
    def _show_update_bar(self, info):
        if self._update_bar is not None or get_setting("update_dismissed", "") == info["version"]:
            return
        def close():
            save_setting("update_dismissed", info["version"])
            self._update_bar.destroy(); self._update_bar = None
        self._update_bar = RNOTICE.TopNotice(self, info, close)
        self._update_bar.pack(fill="x", side="top", before=self.top_bar)

    def _set_ui_language(self, code):
        """Guarda el idioma y ofrece reiniciar (los textos se leen al construir la interfaz)."""
        if code == I18N.get_lang():
            return
        old = I18N.get_lang()
        I18N.set_lang(code)
        I18N._lang = code  # el aviso ya sale en el idioma elegido
        if not messagebox.askyesno(t("lang.restart_title"), t("lang.restart_msg")):
            I18N._lang = old  # queda guardado para el próximo arranque
            return
        try:
            self._on_app_close()
        except Exception:
            pass
        os.execv(sys.executable, [sys.executable] + sys.argv)

    def toggle_view_mode(self):
        order = ["list", "compact", "detail", "grid"]
        self.view_mode = order[(order.index(self.view_mode) + 1) % len(order)] if self.view_mode in order else "list"
        self.view_var.set(I18N.tr(self.VIEW_NAMES[self.view_mode]))
        self.load_albums()

    VIEW_NAMES = {"list": "Lista", "compact": "Lista compacta", "detail": "Lista detallada", "grid": "Cuadrícula"}

    def _set_view_from_menu(self, label):
        self.view_mode = {x: k for k, v in self.VIEW_NAMES.items() for x in (v, I18N.tr(v))}[label]
        self.load_albums()

    def choose_and_scan(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta raíz de tu biblioteca musical")
        if not folder:
            return
        save_setting("music_folder", folder)
        self.start_scan(folder)

    def start_scan(self, folder: str):
        self.scan_status.configure(text="Escaneando...")
        threading.Thread(target=self._scan_worker, args=(folder,), daemon=True).start()

    def _debounced_search(self):
        if getattr(self, "_search_job", None):
            self.after_cancel(self._search_job)
        self._search_job = self.after(150, self.load_albums)

    def _jump_to_letter(self, letter: str):
        self._finish_album_render()
        by_album = (I18N.es(self.sort_var.get()) == "Álbum (A-Z)")
        cache = self._album_cache("list")
        for alb in getattr(self, "_last_album_rows", []):
            txt = (alb["title"] if by_album else alb["artist"]) or ""
            ch = txt.strip()[:1].upper()
            if not ch.isalpha():
                ch = "#"
            if ch != letter:
                continue
            for mode_cache in self._album_widgets.values():
                ent = mode_cache.get(("alb", alb["id"]))
                if ent and (ent["root"].winfo_ismapped() or ent["root"] in getattr(self, "_v_pos", {})):
                    self.albums_scroll.update_idletasks()
                    inner = self.albums_scroll._parent_canvas.bbox("all")
                    total = (inner[3] - inner[1]) if inner else 0
                    ypos = self._v_pos.get(ent["root"]) if getattr(self, "_v_kind", None) else None
                    if ypos is None:
                        ypos = ent["root"].winfo_y()
                    if total:
                        self.albums_scroll._parent_canvas.yview_moveto(max(0, (ypos - 30) / total))
                    return
        return

    def open_musicbrainz(self):
        """Consulta MusicBrainz (solo lectura) del álbum seleccionado y muestra sello, fechas, país y otras ediciones."""
        if not self.selected_album_id:
            return messagebox.showinfo("MusicBrainz", "Selecciona primero un álbum.")
        conn = get_db()
        alb = conn.execute("SELECT title, artist FROM albums WHERE id=?", (self.selected_album_id,)).fetchone()
        conn.close()
        if not alb:
            return
        title, artist = alb["title"], alb["artist"]
        base = split_edition(title)[0]
        win = ctk.CTkToplevel(self)
        win.title(f"MusicBrainz — {title}")
        win.geometry("560x460")
        box = ctk.CTkTextbox(win, wrap="word")
        box.pack(fill="both", expand=True, padx=10, pady=10)
        box.insert("end", "Consultando MusicBrainz…\n(solo lectura; no se modifica ningún archivo ni tu biblioteca)")

        def work():
            hdr = {"User-Agent": "AudiophileMaster/1.0 (reproductor local)"}
            try:
                def q(s_):
                    return s_.replace('"', " ")

                def mb_get(url, **kw):
                    for intento in range(3):  # MusicBrainz responde 503 si se le pide demasiado rápido
                        try:
                            resp = requests.get(url, headers=hdr, timeout=30, **kw)
                        except (requests.ConnectionError, requests.Timeout):  # cortes de conexión por momentos
                            if intento == 2:
                                raise
                            time.sleep(2.5)
                            continue
                        if resp.status_code == 200:
                            return resp.json()
                        if resp.status_code in (429, 503) and intento < 2:
                            time.sleep(2.5)
                            continue
                        raise RuntimeError(f"MusicBrainz respondió HTTP {resp.status_code}")
                rels = mb_get("https://musicbrainz.org/ws/2/release/",
                              params={"query": f'release:"{q(base)}" AND artist:"{q(artist)}"', "fmt": "json", "limit": 5}).get("releases", [])
                if not rels:
                    out = "Sin coincidencias en MusicBrainz para este álbum."
                else:
                    top = rels[0]
                    time.sleep(1.1)  # MusicBrainz pide ≤1 petición/s
                    d = mb_get(f"https://musicbrainz.org/ws/2/release/{top['id']}",
                               params={"inc": "labels+artist-credits+release-groups+recordings", "fmt": "json"})
                    lines = [f"{d.get('title', '')} — {', '.join(a['name'] for a in [c['artist'] for c in d.get('artist-credit', [])])}",
                             f"Fecha: {d.get('date', '?')}   País: {d.get('country', '?')}   Estado: {d.get('status', '?')}",
                             f"Código de barras: {d.get('barcode') or '—'}"]
                    for li in d.get("label-info", []):
                        lines.append(f"Sello: {(li.get('label') or {}).get('name', '?')}   Catálogo: {li.get('catalog-number') or '—'}")
                    media = d.get("media", [])
                    lines.append(f"Medios: {len(media)}   Pistas: {sum(m.get('track-count', 0) for m in media)}")
                    rg = d.get("release-group", {})
                    lines.append(f"Tipo: {rg.get('primary-type', '?')}   Primera edición: {rg.get('first-release-date', '?')}")
                    lines.append(f"https://musicbrainz.org/release/{d['id']}")
                    if rg.get("id"):
                        time.sleep(1.1)
                        o = mb_get("https://musicbrainz.org/ws/2/release/",
                                   params={"release-group": rg["id"], "fmt": "json", "limit": 25}).get("releases", [])
                        if o:
                            lines.append("\nOtras ediciones de este disco:")
                            for x in o:
                                lines.append(f" • {(x.get('date') or '?'):<10} {(x.get('country') or '??'):<3} {x.get('title') or ''}")
                    out = "\n".join(lines)
            except Exception as e:
                out = f"No se pudo consultar MusicBrainz: {e}"
            def show():
                if win.winfo_exists():
                    box.delete("1.0", "end")
                    box.insert("end", out)
            self.after(0, show)

        threading.Thread(target=work, daemon=True).start()

    def _watch_tick(self):
        """Carpeta vigilada: re-escaneo incremental cada 10 min si está activado (apagado por defecto)."""
        if get_setting("watch_folder", "0") == "1" and not getattr(self, "_scanning", False):
            self._auto_rescan()
        self.after(600000, self._watch_tick)

    def toggle_watch_folder(self):
        on = get_setting("watch_folder", "0") != "1"
        save_setting("watch_folder", "1" if on else "0")
        messagebox.showinfo("Carpeta vigilada", "ACTIVADA: cada 10 minutos se buscan archivos nuevos o cambiados en la carpeta de música (sin tocar tus archivos)." if on else "DESACTIVADA.")

    def _auto_rescan(self):
        """Re-escaneo incremental silencioso al abrir: la lista ya se mostró desde SQLite."""
        if self._last_folder and not getattr(self, "_scanning", False):
            self._scanning = True
            threading.Thread(target=self._scan_worker, args=(self._last_folder, False, True), daemon=True).start()

    def force_full_rescan(self):
        if self._last_folder and not getattr(self, "_scanning", False):
            self._scanning = True
            self.scan_status.configure(text="Re-escaneo completo...")
            threading.Thread(target=self._scan_worker, args=(self._last_folder, True), daemon=True).start()

    def _scan_worker(self, root_path: str, force: bool = False, quiet: bool = False):
        self._scanning = True
        root = Path(root_path)
        conn = get_db()
        cur = conn.cursor()
        known = {} if force else {r["file_path"]: (r["file_mtime"], r["file_size"]) for r in
                                  cur.execute("SELECT file_path, file_mtime, file_size FROM tracks").fetchall()}
        seen: set = set()
        changed = 0

        saved_notes = {}
        for row in cur.execute("SELECT id, gemini_analysis, bio_review, cover_path, is_favorite FROM albums").fetchall():
            saved_notes[row["id"]] = (row["gemini_analysis"], row["bio_review"], row["cover_path"], row["is_favorite"])

        saved_tracks_meta = {}
        for row in cur.execute("SELECT file_path, is_favorite, play_count, lyrics FROM tracks").fetchall():
            saved_tracks_meta[row["file_path"]] = (row["is_favorite"], row["play_count"], row["lyrics"])

        count = 0
        for dirpath, _, filenames in os.walk(root):
            folder = Path(dirpath)
            clean_files = [f for f in filenames if not f.startswith("._") and not f.startswith(".")]

            cue_files = [folder / f for f in clean_files if f.lower().endswith(".cue")]
            skip_audio_files = set()

            for cue_f in sorted(cue_files):
                cue_data = parse_cue_sheet(cue_f, root)
                if cue_data:
                    skip_audio_files.update(cue_data["referenced_files"])
                    album_key = f"{cue_data['artist'].lower().strip()}::{cue_data['title'].lower().strip()}"
                    album_id = hashlib.md5(album_key.encode("utf-8")).hexdigest()
                    prev_gemini, prev_bio, prev_cover, prev_fav = saved_notes.get(album_id, ("", "", None, 0))
                    cover_path = prev_cover if (prev_cover and os.path.exists(prev_cover)) else extract_cover(None, folder, album_id)

                    cur.execute("""
                        INSERT OR IGNORE INTO albums (id, title, artist, year, cover_path, folder_path, gemini_analysis, bio_review, is_favorite)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (album_id, cue_data["title"], cue_data["artist"], cue_data["year"], cover_path, str(folder), prev_gemini, prev_bio, prev_fav))

                    for tr in cue_data["tracks"]:
                        src_file = tr["file"]
                        codec = src_file.suffix.replace(".", "").upper() + "-CUE"
                        virtual_path = f"{src_file}::cue::{tr['start_sec']}::{tr['end_sec']}"
                        seen.add(virtual_path)
                        t_fav, t_cnt, t_lyr = saved_tracks_meta.get(virtual_path, (0, 0, ""))
                        cur.execute("""
                            INSERT OR REPLACE INTO tracks
                            (album_id, disc_number, track_number, title, artist, duration, file_path, codec, sample_rate, bits_per_sample, lyrics, is_favorite, play_count)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (album_id, 1, tr["track_number"], tr["title"], tr["artist"], tr["duration"], virtual_path, codec, 44100, 16, t_lyr, t_fav, t_cnt))
                        count += 1

            audio_files = [f for f in clean_files if Path(f).suffix.lower() in SUPPORTED_EXTS]
            for fname in sorted(audio_files):
                fpath = folder / fname
                if fpath in skip_audio_files:
                    continue

                if fpath.suffix.lower() == ".iso":
                    iso_data = parse_sacd_iso(fpath)
                    if iso_data:
                        album_key = f"{iso_data['artist'].lower().strip()}::{iso_data['title'].lower().strip()}"
                        album_id = hashlib.md5(album_key.encode("utf-8")).hexdigest()
                        prev_gemini, prev_bio, prev_cover, prev_fav = saved_notes.get(album_id, ("", "", None, 0))
                        cover_path = prev_cover if (prev_cover and os.path.exists(prev_cover)) else extract_cover(None, folder, album_id)
                        cur.execute("""
                            INSERT OR IGNORE INTO albums (id, title, artist, year, cover_path, folder_path, gemini_analysis, bio_review, is_favorite)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (album_id, iso_data["title"], iso_data["artist"], iso_data["year"], cover_path, str(folder), prev_gemini, prev_bio, prev_fav))
                        for t_item in iso_data["tracks"]:
                            virtual_path = f"{fpath}::{t_item['track_number']}"
                            seen.add(virtual_path)
                            t_fav, t_cnt, t_lyr = saved_tracks_meta.get(virtual_path, (0, 0, ""))
                            cur.execute("""
                                INSERT OR REPLACE INTO tracks
                                (album_id, disc_number, track_number, title, artist, duration, file_path, codec, sample_rate, bits_per_sample, lyrics, is_favorite, play_count)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (album_id, 1, t_item["track_number"], t_item["title"], iso_data["artist"], t_item["duration"], virtual_path, "SACD-ISO", 88200, 24, t_lyr, t_fav, t_cnt))
                            count += 1
                    continue

                try:
                    st = fpath.stat()
                    sig = (st.st_mtime, st.st_size)
                except OSError:
                    continue
                seen.add(str(fpath))
                if known.get(str(fpath)) == sig:
                    count += 1
                    continue
                changed += 1
                time.sleep(0.003)  # cede CPU: sin tirones durante la reproducción
                if not quiet and changed % 40 == 0:
                    self.after(0, lambda n=changed: self.scan_status.configure(text=f"Escaneando... {n}"))
                try:
                    audio = None
                    try:
                        audio = mutagen.File(fpath)
                    except Exception:
                        audio = None

                    tags = audio.tags if (audio and audio.tags) else {}
                    inferred_artist, inferred_album = infer_artist_album_from_folder(folder, root)

                    title = get_tag_str(tags, ["title", "Title", "TIT2", "\xa9nam"], fpath.stem)
                    artist = get_tag_str(tags, ["artist", "Artist", "TPE1", "\xa9ART"], inferred_artist)
                    album_artist = get_tag_str(tags, ["albumartist", "Album Artist", "AlbumArtist", "TPE2", "aART"], artist)
                    album = get_tag_str(tags, ["album", "Album", "TALB", "\xa9alb"], inferred_album)
                    year = get_tag_str(tags, ["date", "Date", "Year", "TDRC", "\xa9day"], "")[:4]
                    track_num = parse_number_tag(tags.get("tracknumber", tags.get("Track", tags.get("TRCK", tags.get("trkn", None)))), fname, 0)
                    disc_num = parse_disc_number(tags, folder.name)

                    album_key = f"{album_artist.lower().strip()}::{album.lower().strip()}"
                    album_id = hashlib.md5(album_key.encode("utf-8")).hexdigest()

                    prev_gemini, prev_bio, prev_cover, prev_fav = saved_notes.get(album_id, ("", "", None, 0))
                    cover_path = prev_cover if (prev_cover and os.path.exists(prev_cover)) else extract_cover(audio, folder, album_id)

                    cur.execute("""
                        INSERT OR IGNORE INTO albums (id, title, artist, year, cover_path, folder_path, gemini_analysis, bio_review, is_favorite)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (album_id, album, album_artist, year, cover_path, str(folder), prev_gemini, prev_bio, prev_fav))

                    if cover_path:
                        cur.execute("UPDATE albums SET cover_path = ? WHERE id = ? AND (cover_path IS NULL OR cover_path = '')", (cover_path, album_id))

                    codec = fpath.suffix.replace(".", "").upper()
                    is_dsd = fpath.suffix.lower() in DSD_EXTS
                    sr = 176400 if is_dsd else (getattr(audio.info, "sample_rate", 44100) if (audio and audio.info) else 44100)
                    bits = 1 if is_dsd else (getattr(audio.info, "bits_per_sample", 16) if (audio and audio.info) else 16)
                    dur = getattr(audio.info, "length", 0.0) if (audio and audio.info) else 0.0
                    if not dur or dur <= 0.1:
                        dur = get_exact_duration(fpath)

                    t_fav, t_cnt, t_lyr = saved_tracks_meta.get(str(fpath), (0, 0, ""))
                    cur.execute("""
                        INSERT OR REPLACE INTO tracks
                        (album_id, disc_number, track_number, title, artist, duration, file_path, codec, sample_rate, bits_per_sample, lyrics, is_favorite, play_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (album_id, disc_num, track_num, title, artist, dur, str(fpath), codec, sr, bits, t_lyr, t_fav, t_cnt))
                    cur.execute("UPDATE tracks SET file_mtime = ?, file_size = ? WHERE file_path = ?", (sig[0], sig[1], str(fpath)))
                    ct = read_classical_tags(tags)
                    if any(ct.values()):
                        cur.execute("UPDATE tracks SET composer=?, work=?, movement=?, conductor=?, orchestra=?, performers=?, recording_date=? WHERE file_path = ?",
                                    (ct["composer"], ct["work"], ct["movement"], ct["conductor"], ct["orchestra"], ct["performers"], ct["recording_date"], str(fpath)))
                    count += 1
                except Exception as e:
                    print(f"Error con {fpath}: {e}")

        # Limpieza de pistas/álbumes desaparecidos (solo si la carpeta es accesible y el escaneo encontró algo)
        if seen and root.exists():
            gone = [(r["file_path"],) for r in cur.execute("SELECT file_path FROM tracks").fetchall() if r["file_path"] not in seen]
            if gone:
                cur.executemany("DELETE FROM tracks WHERE file_path = ?", gone)
                changed += len(gone)
            cur.execute("DELETE FROM albums WHERE id NOT IN (SELECT DISTINCT album_id FROM tracks)")
        conn.commit()
        conn.close()
        self._scanning = False
        self.after(0, lambda: self._on_scan_done(count, changed, quiet))

    def _on_scan_done(self, count: int, changed: int = 1, quiet: bool = False):
        self.scan_status.configure(text=f"{count} " + I18N.tr("pistas"))
        if changed or not quiet:
            self.load_albums()
            if self.selected_album_id:
                self.select_album(self.selected_album_id)

    def batch_fetch_missing_covers(self):
        conn = get_db()
        missing = [dict(r) for r in conn.execute("SELECT id, artist, title FROM albums WHERE cover_path IS NULL OR cover_path = ''").fetchall()]
        conn.close()
        if not missing:
            return messagebox.showinfo("Biblioteca Completa", "Todos tus álbumes ya tienen carátula.")

        self.scan_status.configure(text=f"Buscando {len(missing)} covers...")

        def worker():
            found = 0
            for idx, alb in enumerate(missing, 1):
                saved = download_itunes_cover(alb["artist"], alb["title"], alb["id"])
                if saved:
                    conn_w = get_db()
                    conn_w.execute("UPDATE albums SET cover_path = ? WHERE id = ?", (saved, alb["id"]))
                    conn_w.commit()
                    conn_w.close()
                    found += 1
                self.after(0, lambda i=idx, tot=len(missing): self.scan_status.configure(text=f"Covers: {i}/{tot}..."))

            self.after(0, lambda: (
                self.scan_status.configure(text=f"{found} covers"),
                self.load_albums(),
                self.select_album(self.selected_album_id) if self.selected_album_id else None
            ))

        threading.Thread(target=worker, daemon=True).start()

    def load_albums(self):
        q = self.search_var.get().strip().lower()
        sort_choice = I18N.es(self.sort_var.get())
        filt_choice = I18N.es(self.filter_var.get())

        if sort_choice == "Álbum (A-Z)":
            order_sql = "ORDER BY a.title COLLATE NOCASE ASC, a.artist COLLATE NOCASE ASC"
        elif sort_choice == "Año (Recientes)":
            order_sql = "ORDER BY a.year DESC, a.artist COLLATE NOCASE ASC, a.title COLLATE NOCASE ASC"
        else:
            order_sql = "ORDER BY a.artist COLLATE NOCASE ASC, a.year ASC, a.title COLLATE NOCASE ASC"

        where_clauses = []
        params = []

        if q:
            where_clauses.append("(lower(a.title) LIKE ? OR lower(a.artist) LIKE ? OR a.year LIKE ? OR EXISTS (SELECT 1 FROM tracks t WHERE t.album_id = a.id AND (lower(t.composer) LIKE ? OR lower(t.conductor) LIKE ? OR lower(t.work) LIKE ? OR lower(t.orchestra) LIKE ? OR lower(t.performers) LIKE ?)))")
            params.extend([f"%{q}%"] * 8)

        if filt_choice == "★ Favoritos":
            where_clauses.append("(a.is_favorite = 1 OR EXISTS (SELECT 1 FROM tracks t WHERE t.album_id = a.id AND t.is_favorite = 1))")
        elif filt_choice == "Hi-Res (24-bit)":
            where_clauses.append("EXISTS (SELECT 1 FROM tracks t WHERE t.album_id = a.id AND (t.bits_per_sample >= 24 OR t.sample_rate > 48000))")
        elif filt_choice == "SACD / CUE":
            where_clauses.append("EXISTS (SELECT 1 FROM tracks t WHERE t.album_id = a.id AND (t.codec LIKE '%ISO%' OR t.codec LIKE '%CUE%' OR t.codec IN ('DSF', 'DFF')))")

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        conn = get_db()
        rows = conn.execute(f"SELECT a.* FROM albums a {where_sql} {order_sql}", params).fetchall()
        conn.close()

        self.lib_header_lbl.configure(text=f"{I18N.tr('Biblioteca')} · {len(rows)} {I18N.tr('álbumes')}")
        if not self.selected_album_id:
            try:
                _c = get_db()
                _n, _d = _c.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN duration < 86400 THEN duration ELSE 0 END), 0) FROM tracks").fetchone()
                _c.close()
                self.sel_album_year.configure(text=f"{_n} pistas  ·  {_d / 3600:.0f} h de música")
            except Exception:
                pass
        self._last_album_rows = rows
        self._prune_album_widget_cache(rows, filtered=bool(where_clauses))
        self._render_current_albums(rows)

    # ---------- Lista de álbumes: widgets reutilizables (no se destruyen al filtrar/ordenar/colapsar) ----------
    def _album_cache(self, mode: str) -> dict:
        if not hasattr(self, "_album_widgets"):
            self._album_widgets = {"group": {}, "list": {}, "grid": {}, "compact": {}, "detail": {}}
            self._album_packed = []
            self._album_grid_container = None
            self._album_fonts = {
                "hdr": ctk.CTkFont(size=12, weight="bold"),
                "b13": ctk.CTkFont(size=13, weight="bold"),
                "m13": ctk.CTkFont(size=13),
                "b14": ctk.CTkFont(size=14, weight="bold"),
                "b12": ctk.CTkFont(size=12, weight="bold"),
                "r11": ctk.CTkFont(size=11),
            }
        return self._album_widgets[mode]

    def _prune_album_widget_cache(self, rows, filtered: bool):
        """Sin filtro ni búsqueda, rows es la biblioteca completa: destruir widgets de álbumes borrados."""
        self._album_cache("list")
        if filtered:
            return
        alive = {r["id"] for r in rows}
        for mode, cache in self._album_widgets.items():
            for key in [k for k in cache if k[0] == "alb" and k[1] not in alive]:
                try:
                    cache[key]["root"].destroy()
                except Exception:
                    pass
                del cache[key]

    # ---- Virtualización de la lista/cuadrícula: solo las filas cercanas a la vista quedan en pantalla.
    # Medido: cada paso de scroll costaba 220 ms con 154 filas empaquetadas (Tk recoloca/redibuja todos los widgets) y 63 ms con 30.
    def _virt_reset(self):
        for sp in getattr(self, "_v_spacers", ()):
            try:
                sp.destroy()
            except Exception:
                pass
        self._v_spacers = []
        self._v_items = []
        self._v_cards = []
        self._v_range = None
        self._v_pos = {}
        self._v_total = 0
        self._v_kind = None

    def _virt_hook(self):
        if getattr(self, "_v_hooked", False):
            return
        self._v_hooked = True
        cv, sb = self.albums_scroll._parent_canvas, self.albums_scroll._scrollbar

        def ysc(a, b):
            sb.set(a, b)
            self._virt_sync()
        cv.configure(yscrollcommand=ysc)

    def _virtualize(self):
        """Se llama al terminar el render por lotes: mide las filas y deja empaquetadas solo las de la ventana visible."""
        try:
            self._virt_reset()
            self._virt_hook()
            if self.view_mode == "grid":
                gc = self._album_grid_container
                cards = [(c, c.grid_info()) for c in gc.grid_slaves()]
                cards = [(c, int(i["row"]), int(i["column"])) for c, i in cards]
                if len(cards) < 24:
                    return
                for r in range(max(r for _c, r, _k in cards) + 1):
                    gc.grid_rowconfigure(r, minsize=215)
                self._v_cards = cards
                self._v_pos = {c: r * 215 for c, r, _k in cards}
                self._v_total = (max(r for _c, r, _k in cards) + 1) * 215
                self._v_kind = "grid"
                self._virt_sync(force=True)
                return
            items = [w for w in self._album_packed if w.winfo_manager() == "pack"]
            if len(items) < 40:
                return
            self.update_idletasks()
            y = 0
            rec = []
            for w in items:
                info = w.pack_info()
                pad = info.get("pady", 0)
                if isinstance(pad, (tuple, list)):
                    pt, pb = tk.getint(pad[0]), tk.getint(pad[-1])
                else:
                    pt = pb = tk.getint(pad)
                h = w.winfo_reqheight() + pt + pb
                kw = {k: v for k, v in info.items() if k != "in"}
                rec.append((w, kw, h, y))
                self._v_pos[w] = y
                y += h
            self._v_items, self._v_total, self._v_kind = rec, y, "pack"
            bg = self.skin.get("col1_bg", "#161a22")
            top = tk.Frame(self.albums_scroll, height=1, bd=0, highlightthickness=0, bg=bg)
            bot = tk.Frame(self.albums_scroll, height=1, bd=0, highlightthickness=0, bg=bg)
            top.pack(fill="x", before=items[0])
            bot.pack(fill="x", after=items[-1])
            self._v_spacers = [top, bot]
            self._v_range = (0, len(rec) - 1)
            self._virt_sync(force=True)
        except Exception as e:
            print("virtualización:", e)

    def _virt_sync(self, force=False):
        kind = getattr(self, "_v_kind", None)
        if not kind:
            return
        try:
            cv = self.albums_scroll._parent_canvas
            vt = cv.canvasy(0)
            vb = vt + max(200, cv.winfo_height())
            M = 450
            if kind == "grid":
                gy = self._album_grid_container.winfo_y()
                r0, r1 = max(0, int((vt - gy - M) // 215)), int((vb - gy + M) // 215)
                if not force and getattr(self, "_v_range", None) == (r0, r1):
                    return
                if not force and self._v_range and self._v_range[0] <= r0 + 1 and r1 - 1 <= self._v_range[1] and r0 >= self._v_range[0] and r1 <= self._v_range[1]:
                    return
                self._v_range = (r0, r1)
                for c, r, k in self._v_cards:
                    if r0 <= r <= r1:
                        if c.winfo_manager() != "grid":
                            c.grid(row=r, column=k, padx=5, pady=5, sticky="nsew")
                    elif c.winfo_manager() == "grid":
                        c.grid_remove()
                return
            items = self._v_items
            n = len(items)
            c0, c1 = self._v_range
            edge = 160
            if not force and not ((vt < items[c0][3] + edge and c0 > 0) or (vb > items[c1][3] + items[c1][2] - edge and c1 < n - 1)
                                  or vt > items[c1][3] or vb < items[c0][3]):
                return
            lo, hi = vt - M, vb + M
            i0 = 0
            while i0 < n - 1 and items[i0][3] + items[i0][2] < lo:
                i0 += 1
            i1 = i0
            while i1 < n - 1 and items[i1 + 1][3] < hi:
                i1 += 1
            if (i0, i1) == (c0, c1) and not force:
                return
            top, bot = self._v_spacers
            for i in range(c0, c1 + 1):
                if i < i0 or i > i1:
                    items[i][0].pack_forget()
            ov0, ov1 = max(c0, i0), min(c1, i1)
            kept = set(range(ov0, ov1 + 1)) if ov0 <= ov1 else set()
            # entran por arriba (en orden inverso, justo tras el separador superior) y por abajo (en orden, antes del inferior)
            first_kept = min(kept) if kept else i1 + 1
            for i in range(first_kept - 1, i0 - 1, -1):
                items[i][0].pack(after=top, **items[i][1])
            start_below = (max(kept) + 1) if kept else first_kept
            for i in range(start_below, i1 + 1):
                items[i][0].pack(before=bot, **items[i][1])
            top.configure(height=max(1, int(items[i0][3])))
            bot.configure(height=max(1, int(self._v_total - (items[i1][3] + items[i1][2]))))
            self._v_range = (i0, i1)
        except Exception as e:
            print("virt_sync:", e)

    def _render_current_albums(self, rows):
        self._virt_reset()
        self._album_cache("list")
        for w in self._album_packed:
            try:
                if w.winfo_manager() == "pack":
                    w.pack_forget()
            except Exception:
                pass
        self._album_packed = []
        if self.view_mode == "grid":
            gen = self._render_albums_grid(rows)
        elif I18N.es(self.sort_var.get()) == "Artista (Agrupado)":
            gen = self._render_albums_grouped_by_artist(rows)
        elif self.view_mode == "compact":
            gen = self._render_albums_list(rows, "compact", 28, 38, 2)
        elif self.view_mode == "detail":
            gen = self._render_albums_list(rows, "detail", 72, 90, 14)
        else:
            gen = self._render_albums_list(rows)
        # Render por lotes: las primeras filas salen al instante y el resto se crea en segundo plano
        self._render_gen = gen
        self._render_step(gen, 14)

    def _render_step(self, gen, n):
        if gen is not getattr(self, "_render_gen", None):
            return  # un render más nuevo lo sustituyó
        try:
            for _ in range(n):
                next(gen)
        except StopIteration:
            self._render_gen = None
            self.after(30, self._virtualize)
            return
        self.after(6, lambda: self._render_step(gen, 10))

    def _finish_album_render(self):
        """Termina de golpe el render por lotes (p. ej. antes de saltar a una letra)."""
        gen = getattr(self, "_render_gen", None)
        if gen is not None:
            self._render_gen = None
            for _ in gen:
                pass
            self._virtualize()

    def _album_row_widget(self, mode: str, alb_dict: dict, thumb: int, height: int, text_pady: int,
                          primary: str, secondary: str, selected: bool):
        s = self.skin
        _cut = lambda t, n: t if len(t) <= n else t[:n - 1].rstrip() + "…"
        primary, secondary = _cut(primary, 27), _cut(secondary, 42)
        cache = self._album_cache(mode)
        key = ("alb", alb_dict["id"])
        ent = cache.get(key)
        if ent is None:
            row_frame = ctk.CTkFrame(self.albums_scroll, corner_radius=0, height=height, fg_color="transparent")
            row_frame.pack_propagate(False)
            ctk.CTkFrame(row_frame, height=1, corner_radius=0, fg_color=PAL["row"]).pack(side="bottom", fill="x", padx=(12, 6))
            cover_lbl = ctk.CTkLabel(row_frame, text="", width=thumb, height=thumb, fg_color="#232936", corner_radius=4)
            cover_lbl.pack(side="right", padx=(8, 12), pady=6)  # carátula a la derecha: el nombre queda alineado a la izquierda
            text_box = ctk.CTkFrame(row_frame, fg_color="transparent")
            text_box.pack(side="left", fill="both", expand=True, pady=text_pady, padx=(12, 4))
            lbl1 = ctk.CTkLabel(text_box, text="", font=self._album_fonts["b14"], anchor="w")
            lbl1.pack(fill="x")
            lbl2 = ctk.CTkLabel(text_box, text="", font=self._album_fonts["r11"], anchor="w")
            lbl2.pack(fill="x")
            for widget in (row_frame, cover_lbl, text_box, lbl1, lbl2):
                widget.bind("<Button-1>", lambda _e, a=alb_dict["id"]: self.select_album(a))
            self._bind_queue_drag((row_frame, cover_lbl, text_box, lbl1, lbl2), lambda a=alb_dict["id"]: self._album_tracks_db(a))
            self._ctx((row_frame, cover_lbl, text_box, lbl1, lbl2), lambda e, a=alb_dict["id"]: self._ctx_album(a))
            ent = {"root": row_frame, "cover": cover_lbl, "l1": lbl1, "l2": lbl2, "sig": None, "img": None, "sel": False}
            cache[key] = ent

            def _hov(_e, e=ent, on=True):
                if not e["sel"]:
                    e["root"].configure(fg_color=PAL["row"] if on else "transparent")

            def _leave(_e, e=ent, r=row_frame):
                try:
                    w = r.winfo_containing(_e.x_root, _e.y_root)
                    while w is not None:
                        if w is r:
                            return
                        w = w.master
                except Exception:
                    pass
                _hov(_e, e, False)
            for widget in (row_frame, cover_lbl, text_box, lbl1, lbl2):
                widget.bind("<Enter>", _hov, add="+")
            row_frame.bind("<Leave>", _leave, add="+")

        thumb_img = self._get_cached_ctk_thumb(alb_dict["id"], alb_dict["cover_path"], (thumb, thumb))
        bg = s["card_sel"] if selected else "transparent"
        ent["sel"] = selected
        sig = (primary, secondary, bg, s["text_main"], s["text_sub"])
        if ent["sig"] != sig:
            ent["root"].configure(fg_color=bg, corner_radius=6 if selected else 0)
            ent["l1"].configure(text=primary, text_color=s["text_main"])
            ent["l2"].configure(text=secondary, text_color=s["text_sub"])
            ent["sig"] = sig
        if ent["img"] is not thumb_img or ent["sig"] is None:
            ent["cover"].configure(image=thumb_img, text="♪" if not thumb_img else "")
            ent["img"] = thumb_img
        return ent["root"]

    def _cover_stack(self, paths):
        """Hasta 3 carátulas (48 px) escalonadas hacia el lado, como discos asomando; sin carátulas devuelve None."""
        paths = [p_ if (p_ and os.path.exists(p_)) else None for p_ in paths][:3]
        if not paths:
            return None
        ck = ("stack",) + tuple(paths)
        cache = getattr(self, "_stack_cache", None)
        if cache is None:
            cache = self._stack_cache = {}
        if ck in cache:
            return cache[ck]
        T, off = 48, 14  # mismo tamaño que la carátula de una fila simple
        S2 = 2  # nitidez Retina
        W = T + off * (len(paths) - 1)
        comp = Image.new("RGBA", (W * S2, T * S2), (0, 0, 0, 0))
        for i, p_ in reversed(list(enumerate(paths))):  # la primera queda delante, a la derecha
            try:
                if p_ is None:
                    th = Image.new("RGBA", (T * S2, T * S2), (44, 49, 62, 255))
                    d_ = ImageDraw.Draw(th)
                    d_.ellipse((T * S2 * 0.2, T * S2 * 0.2, T * S2 * 0.8, T * S2 * 0.8), outline=(120, 128, 146, 255), width=S2 * 2)
                    d_.ellipse((T * S2 * 0.43, T * S2 * 0.43, T * S2 * 0.57, T * S2 * 0.57), fill=(120, 128, 146, 255))
                else:
                    with Image.open(p_) as im:
                        im.draft("RGB", (T * S2 * 2, T * S2 * 2))
                        th = ImageOps.fit(im.convert("RGB"), (T * S2, T * S2), Image.Resampling.LANCZOS).convert("RGBA")
            except Exception:
                continue
            x = (len(paths) - 1 - i) * off * S2
            ImageDraw.Draw(th).rectangle((0, 0, T * S2 - 1, T * S2 - 1), outline=(0, 0, 0, 110), width=S2)
            comp.alpha_composite(th, (x, 0))
        img = ctk.CTkImage(comp, size=(W, T))
        img._size = (W, T)
        cache[ck] = img
        return img

    def _install_smooth_scroll(self, scrollable_frame: ctk.CTkScrollableFrame):
        canvas = scrollable_frame._parent_canvas

        def _on_smooth_wheel(event):
            try:
                top, bottom = canvas.yview()
                if top <= 0.0 and bottom >= 1.0:
                    return "break"
                delta = event.delta
                if delta == 0:
                    return "break"
                step = -delta * 0.0028
                if abs(step) < 0.004:
                    step = -0.004 if delta > 0 else 0.004
                step = max(-0.08, min(0.08, step))
                new_top = max(0.0, min(1.0 - (bottom - top), top + step))
                canvas.yview_moveto(new_top)
            except Exception:
                pass
            return "break"

        pass  # el scroll lo gestiona _smooth_mouse_wheel (CTkScrollableFrame._mouse_wheel_all)

    def _apply_lib_glass(self):
        """Biblioteca ancha: panel tipo vidrio (fondo mezclado con el acento y con la barra superior) y borde de luz.
        Se aplica con las filas desempaquetadas, así el cambio de color es inmediato."""
        s = self.skin
        base = s.get("col1_bg", "#161a22")
        if getattr(self, "_lib_wide", False):
            bg = _mix(_mix(base, s.get("top_bg", base), 0.35), s["accent"], 0.04)
            edge = _relief_edge(bg, s.get("light"))
            self.col1_frame.configure(fg_color=bg, border_width=1, border_color=edge, corner_radius=12)
        else:
            bg = base
            self.col1_frame.configure(fg_color=bg, border_width=0, corner_radius=0)
        try:
            self.letter_bar.configure(bg=bg)
            for _l in self.letter_bar.winfo_children():
                _l.configure(bg=bg)
        except Exception:
            pass

    def toggle_wide_library(self):
        """⇔ Biblioteca ancha: oculta el panel central (álbum + pistas) y la lista ocupa ese espacio junto a la cola; otro clic restaura."""
        try:
            self._render_gen = None
            self._virt_reset()
            for w in self._album_packed:  # sin filas empaquetadas el cambio de ancho es instantáneo (antes: 5–10 s de relayout)
                try:
                    if w.winfo_manager() == "pack":
                        w.pack_forget()
                except Exception:
                    pass
            self._album_packed = []
            if not self._lib_wide:
                if self.sidebar_collapsed:
                    self.toggle_sidebar_panel()
                self._wide_saved = (self.col1_frame.winfo_width(), self.col2_paned.winfo_width())
                self.main_paned.forget(self.col2_paned)
                self.main_paned.paneconfigure(self.col1_frame, width=sum(self._wide_saved))
                self._lib_wide = True
                self.wide_lib_btn.configure(text="⇄", fg_color=self.skin["accent"])
                self._apply_lib_glass()
            else:
                w1, w2 = getattr(self, "_wide_saved", (345, 475))
                self.main_paned.add(self.col2_paned, after=self.col1_frame, minsize=350, width=w2)
                self.main_paned.paneconfigure(self.col1_frame, width=w1)
                self._lib_wide = False
                self.wide_lib_btn.configure(text="⇔", fg_color=THEME["btn_bg"])
                self._apply_lib_glass()
            self.update_idletasks()
            # la vista ancha está pensada para la cuadrícula: la activa al expandir y devuelve la vista anterior al achicar
            if self._lib_wide and self.view_mode != "grid":
                self._pre_wide_view = self.view_mode
                self.view_mode = "grid"
                self.view_var.set(I18N.tr(self.VIEW_NAMES["grid"]))
            elif not self._lib_wide and getattr(self, "_pre_wide_view", None):
                self.view_mode = self._pre_wide_view
                self.view_var.set(I18N.tr(self.VIEW_NAMES[self.view_mode]))
                self._pre_wide_view = None
            self._render_current_albums(getattr(self, "_last_album_rows", []))
        except Exception as e:
            print("biblioteca ancha:", e)

    def _animate_pane(self, frame, show, width, minsize, before_first, on_done=None):
        """Pliega o despliega una columna del main_paned de golpe. Sin animación: cada paso de ancho obligaba a Tk a recolocar
        cientos de widgets de la lista (segundos); al quitar/añadir el panel con su ancho guardado no hay reflujo."""
        pm = self.main_paned
        try:
            if show:
                panes = pm.panes()
                if before_first and panes:
                    pm.add(frame, before=panes[0], minsize=minsize, width=width)
                else:
                    pm.add(frame, minsize=minsize, width=width)
            else:
                pm.forget(frame)
        except Exception as e:
            print("panel lateral:", e)
        if on_done:
            on_done()

    def toggle_sidebar_panel(self):
        if getattr(self, "_pane_anim", False):
            return
        if not self.sidebar_collapsed:
            try:
                self._saved_sidebar_width = max(240, self.col1_frame.winfo_width())
            except Exception:
                self._saved_sidebar_width = 345
            self.sidebar_collapsed = True
            self.toggle_lib_btn.configure(text="▸")
            self._animate_pane(self.col1_frame, False, self._saved_sidebar_width, 220, True, self._sync_edge_handles)
        else:
            self.sidebar_collapsed = False
            self.toggle_lib_btn.configure(text="◂")
            self._animate_pane(self.col1_frame, True, self._saved_sidebar_width, 220, True, self._sync_edge_handles)

    def toggle_right_panel(self):
        """Oculta o muestra la columna derecha (pestañas / Lista de reproducción) desde el borde derecho."""
        if getattr(self, "_pane_anim", False) or getattr(self, "_ml_active", False):
            return
        if not getattr(self, "col3_hidden", False):
            try:
                self._saved_col3_width = max(380, self.col3_frame.winfo_width())
            except Exception:
                self._saved_col3_width = 480
            self.col3_hidden = True
            self._animate_pane(self.col3_frame, False, self._saved_col3_width, 380, False, self._sync_edge_handles)
        else:
            self.col3_hidden = False
            self._animate_pane(self.col3_frame, True, getattr(self, "_saved_col3_width", 480), 380, False, self._sync_edge_handles)

    def _build_edge_handles(self):
        """Tiradores en los bordes izquierdo y derecho de la ventana para plegar la Biblioteca y la Lista de reproducción."""
        self.col3_hidden = False
        self._pane_anim = False
        self._edge_btns = {}
        for side in ("left", "right"):
            b = tk.Label(self, text="", cursor="hand2", font=(FONT_SANS, 13, "bold"), width=1, pady=18)
            b.bind("<Button-1>", lambda _e, sd=side: self.toggle_sidebar_panel() if sd == "left" else self.toggle_right_panel())
            self._tip(b, "Mostrar u ocultar la Biblioteca  (⌘L)" if side == "left" else "Mostrar u ocultar la Lista de reproducción y las pestañas  (⌘⇧L)")
            b.bind("<Enter>", lambda _e, bb=b: bb.configure(fg=self.skin["accent"]), add="+")
            b.bind("<Leave>", lambda _e, bb=b: bb.configure(fg=self.skin["text_sub"]))
            self._edge_btns[side] = b
        self._sync_edge_handles()

    def _sync_edge_handles(self):
        self._sync_edge_handles_once()
        if not getattr(self, "_edge_loop", False):
            self._edge_loop = True
            self._edge_tick()

    def _sync_edge_handles_once(self):
        if getattr(self, "_closing", False):
            return
        try:
            s = self.skin
            embed_full = getattr(self, "_pm_embed", False) and not getattr(self, "_pm_lib_mode", False)
            L, R = self._edge_btns["left"], self._edge_btns["right"]
            for b in (L, R):
                b.configure(bg=s["sash_bg"], fg=s["text_sub"])
            L.configure(text="›" if self.sidebar_collapsed else "‹")
            R.configure(text="‹" if self.col3_hidden else "›")
            if embed_full:
                L.place_forget(); R.place_forget()
            else:
                L.place(relx=0.0, rely=0.45, anchor="w")
                if getattr(self, "_ml_active", False):
                    R.place_forget()
                else:
                    R.place(relx=1.0, rely=0.45, anchor="e")
                L.lift(); R.lift()
        except Exception:
            pass

    def _edge_tick(self):
        self._sync_edge_handles_once()
        self.after(500, self._edge_tick)

    def toggle_artist_collapse(self, artist_key: str):
        if artist_key in self.collapsed_artists:
            self.collapsed_artists.remove(artist_key)
        else:
            self.collapsed_artists.add(artist_key)
        rows = getattr(self, "_last_album_rows", None)
        if rows is None:
            self.load_albums()
        else:
            self._render_current_albums(rows)

    def toggle_collapse_all_artists(self):
        conn = get_db()
        rows = conn.execute("SELECT artist FROM albums").fetchall()
        conn.close()
        counts = {}
        for r in rows:
            k = (r["artist"] or "").strip().lower()
            counts[k] = counts.get(k, 0) + 1
        multi_keys = {k for k, c in counts.items() if c > 1}
        if not multi_keys:
            return
        if len(self.collapsed_artists) >= len(multi_keys):
            self.collapsed_artists.clear()
            self.collapse_all_btn.configure(text="▸")
        else:
            self.collapsed_artists = set(multi_keys)
            self.collapse_all_btn.configure(text="▾")
        self.load_albums()

    def _get_cached_ctk_thumb(self, album_id: str, cover_path: Optional[str], size: tuple[int, int]) -> Optional[ctk.CTkImage]:
        if not cover_path or not os.path.exists(cover_path):
            return None
        try:
            mtime = os.path.getmtime(cover_path)
        except OSError:
            mtime = 0
        cache_key = f"{album_id}_{size[0]}x{size[1]}_{cover_path}_{mtime}"
        cached = self._ctk_thumb_cache.get(cache_key)
        if cached is not None:
            return cached
        try:
            # Se guarda una miniatura (x2 para pantallas Retina), no la carátula completa:
            # algunas pesan >2 MB y CTk las re-escala en cada redibujo.
            with Image.open(cover_path) as im:
                im.draft("RGB", (size[0] * 2, size[1] * 2))
                im_copy = im.convert("RGB")
            im_copy.thumbnail((size[0] * 2, size[1] * 2), Image.Resampling.LANCZOS)
            ctk_im = ctk.CTkImage(im_copy, size=size)
            self._ctk_thumb_cache[cache_key] = ctk_im
            return ctk_im
        except Exception:
            return None

    def _render_albums_grouped_by_artist(self, rows):
        s = self.skin
        cache = self._album_cache("group")
        artist_counts = {}
        artist_covers = {}
        for r in rows:
            a_key = r["artist"].strip().lower()
            artist_counts[a_key] = artist_counts.get(a_key, 0) + 1
            if len(artist_covers.setdefault(a_key, [])) < 3:
                artist_covers[a_key].append(r["cover_path"])  # None = sin carátula (se dibuja un mosaico neutro del mismo tamaño)

        is_searching = bool(self.search_var.get().strip())
        current_artist_key = ""
        self._grp_letter = None
        if not getattr(self, "_collapse_init", False) and not is_searching:
            # primera vez: los artistas con varios álbumes arrancan plegados → toda la lista tiene el mismo patrón (una fila por artista)
            self._collapse_init = True
            self.collapsed_artists = {k for k, c in artist_counts.items() if c > 1}

        for alb in rows:
            alb_dict = dict(alb)
            a_key = alb_dict["artist"].strip().lower()
            total_discs = artist_counts.get(a_key, 1)
            is_collapsed = (total_discs > 1) and (a_key in self.collapsed_artists) and (not is_searching)

            _ch = (alb_dict["artist"].strip()[:1] or "#").upper()
            _ch = _ch if _ch.isalpha() else "#"
            if _ch != getattr(self, "_grp_letter", None):
                self._grp_letter = _ch
                skey = ("sep", _ch)
                sent = cache.get(skey)
                if sent is None:
                    sent = {"root": ctk.CTkLabel(self.albums_scroll, text=f"  {_ch}", font=self._album_fonts["hdr"], anchor="w"), "sig": None}
                    cache[skey] = sent
                if sent["sig"] != s["accent_secondary"]:
                    sent["root"].configure(text_color=s["accent_secondary"])
                    sent["sig"] = s["accent_secondary"]
                sent["root"].pack(fill="x", pady=(10, 2))
                self._album_packed.append(sent["root"])

            if total_discs > 1 and a_key != current_artist_key:
                current_artist_key = a_key
                arrow = "▸" if is_collapsed else "▾"
                hkey = ("hdr", a_key)
                ent = cache.get(hkey)
                if ent is None:
                    # misma estructura que una fila simple (_album_row_widget): texto a la izquierda en dos líneas, carátula/pila en la columna derecha
                    hdr = ctk.CTkFrame(self.albums_scroll, corner_radius=0, height=60, cursor="hand2", fg_color="transparent")
                    hdr.pack_propagate(False)
                    sep_ = ctk.CTkFrame(hdr, height=1, corner_radius=0, fg_color=PAL["row"])
                    sep_.pack(side="bottom", fill="x", padx=(12, 6))
                    mos_lbl = ctk.CTkLabel(hdr, text="", width=48, height=48)
                    mos_lbl.pack(side="right", padx=(8, 12), pady=6)
                    tb_ = ctk.CTkFrame(hdr, fg_color="transparent")
                    tb_.pack(side="left", fill="both", expand=True, pady=7, padx=(12, 4))
                    hdr_lbl = ctk.CTkLabel(tb_, text="", font=self._album_fonts["b14"], anchor="w")
                    hdr_lbl.pack(fill="x")
                    cnt_lbl = ctk.CTkLabel(tb_, text="", font=self._album_fonts["r11"], anchor="w")
                    cnt_lbl.pack(fill="x")
                    for w_ in (hdr, tb_, hdr_lbl, cnt_lbl, mos_lbl):
                        w_.bind("<Button-1>", lambda _e, k=a_key: self.toggle_artist_collapse(k))
                    ent = {"root": hdr, "lbl": hdr_lbl, "cnt": cnt_lbl, "mos": mos_lbl, "sep": sep_, "sig": None, "mkey": None}
                    cache[hkey] = ent
                txt = alb_dict["artist"] if len(alb_dict["artist"]) <= 27 else alb_dict["artist"][:26].rstrip() + "…"
                ctxt = f"{arrow}  {total_discs} " + I18N.tr("álbumes")
                sig = (txt, ctxt, s["text_main"], s["text_sub"], PAL["row"])
                if ent["sig"] != sig:
                    ent["root"].configure(fg_color="transparent")
                    ent["lbl"].configure(text=txt, text_color=s["text_main"])
                    ent["cnt"].configure(text=ctxt, text_color=s["text_sub"])
                    ent["sep"].configure(fg_color=PAL["row"])
                    ent["sig"] = sig
                mk = tuple(artist_covers.get(a_key, ()))
                if ent["mkey"] != mk:
                    ent["mkey"] = mk
                    img_ = self._cover_stack(mk)
                    ent["mos"].configure(image=img_, text="" if img_ else "♪", width=(img_._size[0] if img_ else 48), height=48)
                    ent["mos_img"] = img_
                ent["root"].pack(fill="x", pady=0)
                self._album_packed.append(ent["root"])

            if is_collapsed:
                continue

            star_prefix = "★ " if alb_dict.get("is_favorite") else ""
            if total_discs > 1:
                primary_txt = star_prefix + alb_dict["title"]
                secondary_txt = f"Año: {alb_dict['year']}" if alb_dict["year"] else ""
            else:
                primary_txt = star_prefix + alb_dict["artist"]
                secondary_txt = f"{alb_dict['title']}" + (f" ({alb_dict['year']})" if alb_dict["year"] else "")

            row = self._album_row_widget("group", alb_dict, 46, 60, 7, primary_txt, secondary_txt,
                                         alb_dict["id"] == self.selected_album_id)
            row.pack(fill="x", padx=(22 if total_discs > 1 else 0, 0), pady=0)
            self._album_packed.append(row)
            yield

    def _render_albums_list(self, rows, mode="list", thumb=48, height=62, tpady=8):
        s = self.skin
        cache = self._album_cache(mode)
        current_letter = ""
        sort_by_album = (I18N.es(self.sort_var.get()) == "Álbum (A-Z)")

        for alb in rows:
            alb_dict = dict(alb)
            key_text = alb_dict["title"] if sort_by_album else alb_dict["artist"]
            first_char = key_text.strip()[:1].upper() if key_text else "#"
            if not first_char.isalpha():
                first_char = "#"

            if first_char != current_letter:
                current_letter = first_char
                skey = ("sep", current_letter)
                ent = cache.get(skey)
                if ent is None:
                    sep = ctk.CTkLabel(self.albums_scroll, text=f"  {current_letter}", font=self._album_fonts["hdr"], anchor="w")
                    ent = {"root": sep, "sig": None}
                    cache[skey] = ent
                if ent["sig"] != s["accent_secondary"]:
                    ent["root"].configure(text_color=s["accent_secondary"])
                    ent["sig"] = s["accent_secondary"]
                ent["root"].pack(fill="x", pady=0)
                self._album_packed.append(ent["root"])

            star_prefix = "★ " if alb_dict.get("is_favorite") else ""
            primary_txt = star_prefix + (alb_dict["title"] if (sort_by_album and mode == "compact") else alb_dict["artist"])
            secondary_txt = alb_dict["artist"] if (sort_by_album and mode == "compact") else f"{alb_dict['title']}" + (f" ({alb_dict['year']})" if alb_dict["year"] else "")

            if mode == "compact":
                secondary_txt = ""
            row = self._album_row_widget(mode, alb_dict, thumb, height, tpady, primary_txt, secondary_txt,
                                         alb_dict["id"] == self.selected_album_id)
            row.pack(fill="x", pady=0)
            self._album_packed.append(row)
            yield

    def _grid_cols(self):
        try:
            w = self.albums_scroll._parent_canvas.winfo_width()
        except Exception:
            w = 0
        return max(2, min(12, (w - 14) // 168)) if w > 50 else 2

    def _on_lib_resize(self, _e=None):
        """En cuadrícula: reflujo de columnas al cambiar el ancho de la biblioteca (con retardo para no recalcular en cada píxel)."""
        if self.view_mode != "grid":
            return
        if getattr(self, "_lib_resize_job", None):
            try:
                self.after_cancel(self._lib_resize_job)
            except Exception:
                pass
        def go():
            self._lib_resize_job = None
            if self.view_mode == "grid" and self._grid_cols() != getattr(self, "_grid_cols_used", 2):
                self._render_current_albums(getattr(self, "_last_album_rows", []))
        self._lib_resize_job = self.after(260, go)

    def _render_albums_grid(self, rows):
        s = self.skin
        cache = self._album_cache("grid")
        gc = self._album_grid_container
        if gc is None:
            gc = ctk.CTkFrame(self.albums_scroll, fg_color="transparent")
            self._album_grid_container = gc
        for w in gc.grid_slaves():
            w.grid_forget()
        gc.pack(fill="both", expand=True)
        self._album_packed.append(gc)

        cols = self._grid_cols()
        self._grid_cols_used = cols
        for ci in range(12):
            gc.grid_columnconfigure(ci, weight=1 if ci < cols else 0, uniform="g" if ci < cols else "")
        for idx, alb in enumerate(rows):
            alb_dict = dict(alb)
            r, c = divmod(idx, cols)
            key = ("alb", alb_dict["id"])
            ent = cache.get(key)
            if ent is None:
                card = ctk.CTkFrame(gc, corner_radius=10, width=155, height=205, border_width=1)
                card.pack_propagate(False)
                cov = ctk.CTkLabel(card, text="", width=135, height=135, fg_color="#232936", corner_radius=6)
                cov.pack(pady=(10, 6))
                t_lbl = ctk.CTkLabel(card, text="", font=self._album_fonts["b14"], anchor="w", width=135)
                t_lbl.pack()
                a_lbl = ctk.CTkLabel(card, text="", font=self._album_fonts["r11"], anchor="w", width=135)
                a_lbl.pack()
                for widget in (card, cov, t_lbl, a_lbl):
                    widget.bind("<Button-1>", lambda _e, a=alb_dict["id"]: self.select_album(a))

                def _lift(_e, c=card, on=True):
                    # elevación al pasar el ratón: fondo un poco más claro y borde teñido del acento (un solo configure)
                    sk = self.skin
                    bg = sk["card_bg"]
                    if on:
                        c.configure(fg_color=_mix(bg, "#ffffff" if not sk.get("light") else "#000000", 0.05),
                                    border_color=_mix(bg, sk["accent"], 0.55))
                    else:
                        try:
                            w = c.winfo_containing(_e.x_root, _e.y_root)
                            while w is not None:
                                if w is c:
                                    return
                                w = w.master
                        except Exception:
                            pass
                        c.configure(fg_color=bg, border_color=_relief_edge(bg, sk.get("light")))
                for widget in (card, cov, t_lbl, a_lbl):
                    widget.bind("<Enter>", _lift, add="+")
                card.bind("<Leave>", lambda e, f=_lift: f(e, on=False), add="+")
                self._bind_queue_drag((card, cov, t_lbl, a_lbl), lambda a=alb_dict["id"]: self._album_tracks_db(a))
                self._ctx((card, cov, t_lbl, a_lbl), lambda e, a=alb_dict["id"]: self._ctx_album(a))
                ent = {"root": card, "cover": cov, "l1": t_lbl, "l2": a_lbl, "sig": None, "img": None, "new": True}
                cache[key] = ent

            thumb_img = self._get_cached_ctk_thumb(alb_dict["id"], alb_dict["cover_path"], (135, 135))
            star_prefix = "★ " if alb_dict.get("is_favorite") else ""
            sig = (star_prefix + alb_dict["artist"], alb_dict["title"], s["card_bg"], s["text_main"], s["text_sub"])
            if ent["sig"] != sig:
                ent["root"].configure(fg_color=s["card_bg"], border_color=_relief_edge(s["card_bg"], s.get("light")))
                _ct = lambda t, n: t if len(t) <= n else t[:n - 1].rstrip() + "…"
                ent["l1"].configure(text=_ct(sig[0], 15), text_color=s["text_main"])
                ent["l2"].configure(text=_ct(sig[1], 22), text_color=s["text_sub"])
                ent["sig"] = sig
            if ent["img"] is not thumb_img or ent.pop("new", False):
                ent["cover"].configure(image=thumb_img, text="Sin Cover" if not thumb_img else "")
                ent["img"] = thumb_img
            ent["root"].grid(row=r, column=c, padx=5, pady=5, sticky="nsew")
            yield

    def _set_album_header(self, album_id, alb=None, tracks=None):
        """Título, artista, año/formato y estrella de la tarjeta junto al disco."""
        if alb is None:
            conn = get_db()
            r = conn.execute("SELECT * FROM albums WHERE id = ?", (album_id,)).fetchone()
            if r is None:
                conn.close(); return
            alb = dict(r)
            tracks = [dict(x) for x in conn.execute("SELECT * FROM tracks WHERE album_id = ?", (album_id,)).fetchall()]
            conn.close()
        self.sel_album_title.configure(text=alb["title"])
        self.sel_album_artist.configure(text=alb["artist"])
        _fmt = sorted(set(t.get("codec") or "" for t in tracks) - {""})
        _srs = [t.get("sample_rate") or 0 for t in tracks]
        _bits = [t.get("bits_per_sample") or 0 for t in tracks]
        _chips = [str(alb["year"])] if alb["year"] else []
        _chips += [" / ".join(_fmt[:2])] if _fmt else []
        if _srs and max(_srs) and max(_bits):
            _chips.append(f"{max(_bits)}-bit / {max(_srs) / 1000:g} kHz")
        if tracks:
            _chips.append(f"{len(tracks)} " + I18N.tr("pista" if len(tracks) == 1 else "pistas"))
        _base, _ed = split_edition(alb["title"])
        if _ed:
            _chips.append(f"{I18N.tr('Edición')}: {_ed}")
        try:
            _c = get_db()
            _others = [r["title"] for r in _c.execute("SELECT title FROM albums WHERE artist = ? AND id != ?", (alb["artist"], album_id)).fetchall()
                       if split_edition(r["title"])[0].lower() == _base.lower()]
            _c.close()
            if _others:
                _lab = "; ".join((split_edition(t)[1] or "estándar") for t in _others[:2])
                _chips.append(f"⧉ {len(_others)} versión(es) más: {_lab}")
        except Exception:
            pass
        self.sel_album_year.configure(text="  ·  ".join(_chips))

        is_fav = bool(alb.get("is_favorite"))
        self.fav_album_btn.configure(text="★" if is_fav else "☆", text_color="#fbbf24" if is_fav else "#ffffff")


    def select_album(self, album_id: str):
        self.selected_album_id = album_id
        conn = get_db()
        alb = dict(conn.execute("SELECT * FROM albums WHERE id = ?", (album_id,)).fetchone())
        tracks = [dict(r) for r in conn.execute("SELECT * FROM tracks WHERE album_id = ? ORDER BY disc_number ASC, track_number ASC, title ASC", (album_id,)).fetchall()]
        conn.close()

        self.current_album_tracks = tracks
        # la cabecera (título, artista, datos) sigue a lo que suena; si no suena nada, al álbum seleccionado
        _hid = self.disc_album_id if (self.engine.current_track and self.disc_album_id) else album_id
        self._set_album_header(_hid if _hid != album_id else album_id, alb if _hid == album_id else None, tracks if _hid == album_id else None)

        # el disco solo muestra lo que suena: recorrer la biblioteca no lo cambia (salvo que no haya nada cargado o sea el mismo álbum)
        if not self.engine.current_track or album_id == self.disc_album_id:
            self._set_disc_cover(album_id, alb["cover_path"])

        if alb.get("gemini_analysis"):
            self._insert_formatted_text(self.gemini_textbox, alb["gemini_analysis"])
        else:
            self.gemini_textbox.delete("1.0", "end")
            self.gemini_textbox.insert("1.0", "Presiona 'Analizar Disco (IA)' (necesita tu clave en Opciones › Inteligencia artificial) para generar automáticamente la ficha técnica y guía de escucha audiófila, o 'Similares' para descubrir obras afines.")

        if alb.get("bio_review"):
            self._insert_formatted_text(self.review_textbox, alb["bio_review"])
        else:
            self.review_textbox.delete("1.0", "end")
            self.fetch_wikipedia_review(force=False)

        self.tracks_tree.delete(*self.tracks_tree.get_children())
        self.track_row_map.clear()

        distinct_discs = sorted(set(t.get("disc_number") or 1 for t in tracks))
        show_disc_headers = len(distinct_discs) > 1
        current_disc = None
        cur_id = self.engine.current_track["id"] if self.engine.current_track else None

        for t in tracks:
            d_num = t.get("disc_number") or 1
            if show_disc_headers and d_num != current_disc:
                current_disc = d_num
                self.tracks_tree.insert("", "end", values=("", f"DISCO {current_disc}", "", ""), tags=("disc_hdr",))

            mins = int(t["duration"] // 60)
            secs = int(t["duration"] % 60)
            num_str = f"{t['track_number']:02d}" if t["track_number"] else "—"
            dur_str = f"{mins}:{secs:02d}"
            title_disp = ("★ " if t.get("is_favorite") else "") + t["title"]
            _extra = " · ".join(x for x in (t.get("composer"), t.get("conductor") or t.get("orchestra")) if x)
            if _extra:
                title_disp += f"   — {_extra}"
            is_active = (t["id"] == cur_id)

            item_id = self.tracks_tree.insert(
                "",
                "end",
                values=(num_str, title_disp, dur_str, t["codec"]),
                tags=("playing",) if is_active else ()
            )
            t["_cover_path"] = alb.get("cover_path")
            self.track_row_map[item_id] = t
            if is_active:
                self.tracks_tree.selection_set(item_id)
                self.tracks_tree.see(item_id)

    def _on_track_activate(self, _event):
        sel = self.tracks_tree.selection()
        if not sel:
            return
        tr = self.track_row_map.get(sel[0])
        if tr:
            self.play_track(tr, tr.get("_cover_path"), replace_queue=True)

    def fetch_online_cover(self):
        if not self.selected_album_id:
            return messagebox.showinfo("Aviso", "Selecciona primero un álbum.")
        artist = self.sel_album_artist.cget("text")
        album = self.sel_album_title.cget("text")
        alb_id = self.selected_album_id

        def worker():
            saved = download_itunes_cover(artist, album, alb_id)
            if saved:
                conn = get_db()
                conn.execute("UPDATE albums SET cover_path = ? WHERE id = ?", (saved, alb_id))
                conn.commit()
                conn.close()
                self.after(0, lambda: (self.select_album(alb_id), self.load_albums()))
            else:
                self.after(0, lambda: messagebox.showinfo("Sin resultados", "No se encontró carátula online para este disco."))

        threading.Thread(target=worker, daemon=True).start()

    def change_album_cover(self):
        if not self.selected_album_id:
            return messagebox.showinfo("Aviso", "Selecciona primero un álbum.")
        img_path = filedialog.askopenfilename(
            title="Selecciona una imagen para la carátula",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.webp")]
        )
        if not img_path:
            return
        cover_dest = COVERS_DIR / f"{self.selected_album_id}.jpg"
        saved = save_cover_bytes(Path(img_path).read_bytes(), cover_dest)
        if saved:
            conn = get_db()
            conn.execute("UPDATE albums SET cover_path = ? WHERE id = ?", (saved, self.selected_album_id))
            conn.commit()
            conn.close()
            self.select_album(self.selected_album_id)
            self.load_albums()

    def _schedule_gapless_preload(self):
        if self.shuffle_mode or not self.play_queue:
            self.engine.prepare_gapless_next(None)
            return
        if self.queue_index + 1 < len(self.play_queue):
            self.engine.prepare_gapless_next(self.play_queue[self.queue_index + 1])
        elif self.repeat_album and self.play_queue:
            self.engine.prepare_gapless_next(self.play_queue[0])
        else:
            self.engine.prepare_gapless_next(None)

    def _on_gapless_track_changed(self, track: dict):
        """Actualiza UI, cola, historial y macOS Now Playing cuando el buffer gapless cruza de pista sin cortes."""
        # Aviso atrasado: el usuario ya cambió de pista (play() nuevo) o la cola ya se sincronizó.
        if self.engine.gapless_generation != self.engine.play_generation:
            return
        if self.play_queue and 0 <= self.queue_index < len(self.play_queue) and self.play_queue[self.queue_index]["id"] == track["id"]:
            self._refresh_queue_view()
            self._update_now_playing_ui(track, None)
            self._schedule_gapless_preload()
            return
        if self.queue_index + 1 < len(self.play_queue) and self.play_queue[self.queue_index + 1]["id"] == track["id"]:
            self.queue_index += 1
        elif self.repeat_album and self.play_queue and self.play_queue[0]["id"] == track["id"]:
            self.queue_index = 0
        self._refresh_queue_view()
        self._update_now_playing_ui(track, None)
        self._schedule_gapless_preload()

    def _set_disc_cover(self, album_id, cover_path):
        """Fija la carátula del disco/cassette/carátula (panel central y Modo reproductor) y lo redibuja."""
        pil = None
        if cover_path and os.path.exists(cover_path):
            try:
                with Image.open(cover_path) as im:
                    im.draft("RGB", (600, 600))
                    pil = im.convert("RGB")
                pil.thumbnail((600, 600), Image.Resampling.LANCZOS)
            except Exception:
                pil = None
        self.current_cover_pil = pil
        self.disc_album_id = album_id
        self._vinyl_cache_album_id = None
        self._sleeve_key = None
        self._draw_vinyl_or_cover()

    def _update_now_playing_ui(self, track: dict, cover_path: Optional[str] = None):
        self._log_play_history(track)
        try:
            self._ab_load_saved(track.get("id"))
        except Exception:
            pass
        self._stretch_apply_saved(track)
        self._practice_load(track)
        self.np_title.configure(text=track["title"])
        self.np_artist.configure(text=track["artist"])
        khz = f"{self.engine.sample_rate / 1000:.1f}".replace(".0", "")
        bits_lbl = "DSD-1b" if self.engine.is_native_dsd_pipe else f"{track['bits_per_sample']}b"
        self.np_tech.configure(text=f"{track['codec']} · {khz}k/{bits_lbl} · {self.engine.dynamic_range_score}")
        self._update_signal_path_label()
        self.play_btn.configure(text="⏸")

        dur = track["duration"] if track["duration"] > 0 else 1.0
        self.current_track_duration = float(dur)
        tot_m, tot_s = int(dur // 60), int(dur % 60)
        self.tot_time_lbl.configure(text=f"{tot_m}:{tot_s:02d}")

        if not cover_path:
            conn = get_db()
            row = conn.execute("SELECT cover_path FROM albums WHERE id = ?", (track["album_id"],)).fetchone()
            conn.close()
            if row:
                cover_path = row["cover_path"]

        self._set_disc_cover(track.get("album_id"), cover_path)
        if track.get("album_id") is not None:
            self._set_album_header(track.get("album_id"))
        img = self._get_cached_ctk_thumb(track.get("album_id") or "np", cover_path, (int(108 * self._bar_k()),) * 2) if cover_path else None
        if img is not None:
            self.np_cover_label.configure(image=img, text="")
        else:
            self.np_cover_label.configure(image=None, text="♪")

        self._publish_macos_now_playing(track, cover_path)

        self._render_lyrics(track)
        if not track.get("lyrics") or (track.get("lyrics_synced", None) == ""):  # sin letra, o letra antigua sin comprobar la versión sincronizada
            self.fetch_lyrics(force=False)

        self._load_guitar_tabs_for_track(track)

        for item_id in self.tracks_tree.tag_has("playing"):
            self.tracks_tree.item(item_id, tags=())
        for item_id, tr_data in self.track_row_map.items():
            if tr_data["id"] == track["id"]:
                self.tracks_tree.item(item_id, tags=("playing",))
                self.tracks_tree.selection_set(item_id)
                self.tracks_tree.see(item_id)
                break

    def play_track(self, track: dict, cover_path: Optional[str] = None, replace_queue: bool = False):
        if replace_queue and self.current_album_tracks:
            self.play_queue = list(self.current_album_tracks)
            for idx, q_item in enumerate(self.play_queue):
                if q_item["id"] == track["id"]:
                    self.queue_index = idx
                    break
        elif not self.play_queue:
            self.play_queue = [track]
            self.queue_index = 0

        self._refresh_queue_view()

        try:
            self.engine.play(track, 0.0)
        except Exception as e:
            messagebox.showerror("Error de Audio", str(e))
            return

        self._update_now_playing_ui(track, cover_path)
        self._schedule_gapless_preload()

    def toggle_pause(self):
        self.engine.pause_resume()
        self.play_btn.configure(text="▶" if self.engine.is_paused else "⏸")
        if self.engine.current_track:
            self._publish_macos_now_playing(self.engine.current_track, None)

    def _sync_queue_with_engine(self):
        """Si el motor ya cruzó a la siguiente pista (gapless) y la UI aún no se enteró, alinear queue_index."""
        cur = self.engine.current_track
        if not cur or not self.play_queue or not (0 <= self.queue_index < len(self.play_queue)):
            return
        if self.play_queue[self.queue_index]["id"] == cur["id"]:
            return
        if self.queue_index + 1 < len(self.play_queue) and self.play_queue[self.queue_index + 1]["id"] == cur["id"]:
            self.queue_index += 1
        elif self.repeat_album and self.play_queue[0]["id"] == cur["id"]:
            self.queue_index = 0

    def next_track(self):
        if self.engine.is_stream_mode or not self.play_queue:
            return
        self._sync_queue_with_engine()
        if self.shuffle_mode and len(self.play_queue) > 1:
            candidates = [i for i in range(len(self.play_queue)) if i != self.queue_index]
            self.queue_index = random.choice(candidates)
            self.play_track(self.play_queue[self.queue_index], replace_queue=False)
            return

        if self.queue_index + 1 < len(self.play_queue):
            self.queue_index += 1
            self.play_track(self.play_queue[self.queue_index], replace_queue=False)
        elif self.repeat_album and self.play_queue:
            self.queue_index = 0
            self.play_track(self.play_queue[0], replace_queue=False)

    def prev_track(self):
        if self.engine.is_stream_mode or not self.play_queue:
            return
        self._sync_queue_with_engine()
        if self.queue_index > 0:
            self.queue_index -= 1
            self.play_track(self.play_queue[self.queue_index], replace_queue=False)

    def _handle_track_end(self):
        gen = self.engine.play_generation

        def advance():
            # Si entretanto el usuario pulsó siguiente/anterior, no avanzar dos veces.
            if gen == self.engine.play_generation and not self.engine.is_playing:
                self.next_track()
        self.after(30, advance)

    def _update_loop(self):
        try:
            self._update_loop_body()
        except Exception as e:
            print("update_loop error:", e)
            if not getattr(self, "_closing", False):
                self.after(400, self._update_loop)

    def _update_loop_body(self):
        if not getattr(self, "_ab_started", False):
            self._ab_started = True
            self._ab_tick()
        # El volumen decide entre "Bit-Perfect" y "Ruta sin DSP": refrescar la etiqueta si cambió.
        if getattr(self, "_label_volume", None) != self.engine.volume:
            self._update_signal_path_label()
        if self.engine.stream_died():
            self.engine._recover_audio_stream()  # macOS paró el stream (iPhone/Continuity/cambio de salida): reabrir
        if self.engine.current_track and self.engine.is_playing and not self.engine.is_paused:
            pos = self.engine.get_position()
            m, s = int(pos // 60), int(pos % 60)
            self.cur_time_lbl.configure(text=f"{m}:{s:02d}")
            self._draw_waveform_seekbar()
            self._sync_tabs_autoscroll(pos, self.current_track_duration)
            self._lyrics_tick(pos)
        self.after(180, self._update_loop)

    def _build_audiophile_prompt(self, album_name: str, artist_name: str) -> str:
        return f"""Actúa como un crítico musical, historiador y productor discográfico con alto rigor técnico. Entrégame un análisis exhaustivo y estructurado en español sobre el álbum "{album_name}" de "{artist_name}" con las siguientes secciones:

1. **Ficha Técnica y Contexto de Grabación:** Año, sello, productor(es), estudio(s), ingenieros de sonido/mezcla/masterización, equipamiento clave (consolas, micrófonos, instrumentos o técnicas particulares) y el momento histórico o personal que atravesaba el artista.
2. **Arquitectura Sonora y Producción:** Análisis del rango dinámico, mezcla, espacio estéreo, texturas, arreglos y cómo suena el disco a nivel audiófilo.
3. **Tracks Imprescindibles (A qué ponerle ojo):** Selección de 3 a 4 canciones clave, detallando exactamente qué ocurre en cada una (cambios de compás, arreglos ocultos, líneas de bajo, dinámicas, solos o momentos cumbre de la interpretación) para prestarles atención activa durante la escucha.
4. **Legado e Impacto:** Relevancia dentro de la discografía del artista y su influencia posterior en la industria o el género.

Mantén un tono analítico, directo y profundo, evitando lugares comunes o adjetivos vacíos."""

    def _ai_ready(self):
        """True si hay IA configurada; si no, aviso amable que explica cómo activarla."""
        if ai_configured():
            return True
        if messagebox.askyesno("Inteligencia artificial apagada",
                               "Esta función usa IA y necesita tu propia clave de un proveedor (Gemini tiene capa gratuita; también OpenAI, Claude, DeepSeek u otros).\n\n"
                               "El resto de Rockola funciona igual sin ella. ¿Quieres configurarla ahora? Verás cómo conseguir la clave paso a paso.", parent=self):
            AISettingsDialog(self)
        return False

    def _refresh_ai_status(self):
        lbl = getattr(self, "ai_status_lbl", None)
        if lbl is not None:
            try:
                lbl.configure(text=ai_status_text())
            except Exception:
                pass

    def run_gemini_api_analysis(self):
        if not self.selected_album_id:
            return messagebox.showinfo("Aviso", "Selecciona primero un álbum.")
        if not self._ai_ready():
            return

        alb_id = self.selected_album_id
        album_name = self.sel_album_title.cget("text")
        artist_name = self.sel_album_artist.cget("text")
        prompt = self._build_audiophile_prompt(album_name, artist_name)

        self.gemini_auto_btn.configure(state="disabled", text="Analizando...")
        self.gemini_textbox.delete("1.0", "end")
        self.gemini_textbox.insert("1.0", f"Consultando a la IA sobre '{album_name} - {artist_name}'...\nUn momento por favor...")

        def worker():
            try:
                text = ai_generate(prompt + I18N.ai_language())

                conn = get_db()
                conn.execute("UPDATE albums SET gemini_analysis = ? WHERE id = ?", (text, alb_id))
                conn.commit()
                conn.close()

                if self.selected_album_id == alb_id:
                    self.after(0, lambda: self._insert_formatted_text(self.gemini_textbox, text))
            except Exception as e:
                err_msg = f"No se pudo completar el análisis automático:\n{e}"
                if self.selected_album_id == alb_id:
                    self.after(0, lambda: (self.gemini_textbox.delete("1.0", "end"), self.gemini_textbox.insert("1.0", err_msg)))
            finally:
                self.after(0, lambda: self.gemini_auto_btn.configure(state="normal", text="Analizar Disco (IA)"))

        threading.Thread(target=worker, daemon=True).start()

    def run_gemini_similar_albums(self):
        if not self.selected_album_id:
            return messagebox.showinfo("Aviso", "Selecciona primero un álbum.")
        if not self._ai_ready():
            return

        album_name = self.sel_album_title.cget("text")
        artist_name = self.sel_album_artist.cget("text")
        prompt = (
            f"Basándote en la estética sonora, producción, instrumentación y nivel audiófilo del álbum "
            f"'{album_name}' de '{artist_name}', recomienda exactamente 4 álbumes imprescindibles para escuchar a continuación. "
            f"Para cada recomendación indica: **Artista - Álbum (Año)**, qué comparten a nivel de ingeniería/sonido y qué track escuchar primero. Responde en español."
        )

        self.gemini_sim_btn.configure(state="disabled", text="Buscando...")
        self.gemini_textbox.delete("1.0", "end")
        self.gemini_textbox.insert("1.0", f"Buscando discos afines a '{album_name} - {artist_name}'...")

        def worker():
            try:
                text = ai_generate(prompt + I18N.ai_language())
                header = f"### RECOMENDACIONES AUDIÓFILAS AFINES A: {album_name.upper()}\n\n"
                self.after(0, lambda: self._insert_formatted_text(self.gemini_textbox, header + text))
            except Exception as e:
                self.after(0, lambda: (self.gemini_textbox.delete("1.0", "end"), self.gemini_textbox.insert("1.0", f"Error: {e}")))
            finally:
                self.after(0, lambda: self.gemini_sim_btn.configure(state="normal", text="Similares"))

        threading.Thread(target=worker, daemon=True).start()

    def save_gemini_analysis(self):
        if not self.selected_album_id:
            return
        text = self.gemini_textbox.get("1.0", "end").strip()
        conn = get_db()
        conn.execute("UPDATE albums SET gemini_analysis = ? WHERE id = ?", (text, self.selected_album_id))
        conn.commit()
        conn.close()
        self._insert_formatted_text(self.gemini_textbox, text)
        messagebox.showinfo("Guardado", "Análisis técnico guardado en la ficha del álbum.")

    def fetch_wikipedia_review(self, force: bool = False):
        if not self.selected_album_id:
            return
        alb_id = self.selected_album_id
        artist = self.sel_album_artist.cget("text")
        album = self.sel_album_title.cget("text")

        if force:
            self.review_textbox.delete("1.0", "end")
            self.review_textbox.insert("1.0", "Buscando reseña en Wikipedia...")

        def worker():
            texts = []
            for query in [f"{album} {artist}", artist]:
                try:
                    r = requests.get(
                        f"https://{I18N.get_lang()}.wikipedia.org/w/api.php",
                        params={"action": "query", "list": "search", "srsearch": query, "format": "json"},
                        headers={"User-Agent": "AudiophilePlayer/1.0"},
                        timeout=6
                    ).json()
                    hits = r.get("query", {}).get("search", [])
                    if hits:
                        page_id = hits[0]["pageid"]
                        extract = requests.get(
                            f"https://{I18N.get_lang()}.wikipedia.org/w/api.php",
                            params={"action": "query", "prop": "extracts", "exintro": True, "explaintext": True, "pageids": page_id, "format": "json"},
                            headers={"User-Agent": "AudiophilePlayer/1.0"},
                            timeout=6
                        ).json()
                        txt = extract["query"]["pages"][str(page_id)].get("extract", "")
                        if txt:
                            texts.append(f"--- {hits[0]['title']} ---\n{txt}")
                except Exception:
                    pass

            final_txt = "\n\n".join(texts) if texts else "No se encontró reseña automática en Wikipedia en español."
            conn = get_db()
            conn.execute("UPDATE albums SET bio_review = ? WHERE id = ?", (final_txt, alb_id))
            conn.commit()
            conn.close()
            if self.selected_album_id == alb_id:
                self.after(0, lambda: self._insert_formatted_text(self.review_textbox, final_txt))

        threading.Thread(target=worker, daemon=True).start()

    # ---- Letra sincronizada y traducción opcional (v73) ----
    def _lyrics_lines(self, track):
        """[(segundos|None, frase)] de la pista: sincronizada si existe, si no la letra plana."""
        synced = track.get("lyrics_synced")
        if synced is None and track.get("id") is not None:
            try:
                c = get_db(); r = c.execute("SELECT lyrics_synced FROM tracks WHERE id=?", (track["id"],)).fetchone(); c.close()
                synced = (r["lyrics_synced"] if r else "") or ""
            except Exception:
                synced = ""
            track["lyrics_synced"] = synced
        lines = parse_lrc(synced) if synced and synced != "-" else []
        if "::cue" in str(track.get("file_path", "")):
            lines = []  # los segmentos CUE tienen otro origen de tiempo
        if lines:
            return [(t, x) for t, x in lines]
        return [(None, ln.strip()) for ln in (track.get("lyrics") or "").splitlines()]

    LYRICS_LANGS = {"Español": "es", "Inglés": "en", "Alemán": "de", "Francés": "fr", "Japonés": "ja", "Portugués": "pt"}

    def _lyrics_target(self):
        return get_setting("lyrics_target", "es")

    def _render_lyrics(self, track):
        tb = self.lyrics_textbox
        t = tb._textbox
        t.configure(state="normal")
        tb.delete("1.0", "end")
        self._ly_track_id = track.get("id")
        self._ly_items = self._lyrics_lines(track)
        self._ly_ranges, self._ly_cur = [], -1
        if not any(x for _, x in self._ly_items):
            tb.insert("1.0", track.get("lyrics") or "")
            self._ly_items = []
            return
        sk = self.skin
        synced = self._ly_items[0][0] is not None
        base = _mix(sk["col3_bg"], PAL["txt"], 0.40 if synced else 1.0)   # estilo Apple Music: frases tenues, la actual a todo contraste
        t.tag_configure("ly_line", foreground=base, font=("Helvetica", 17, "bold"), spacing1=14, spacing3=1)
        t.tag_configure("ly_cur", foreground=PAL["txt"])
        t.tag_configure("ly_tr", foreground=_mix(sk["col3_bg"], PAL["txt"], 0.32), font=("Helvetica", 13), spacing1=0, spacing3=2)
        t.tag_configure("ly_trcur", foreground=_mix(sk["col3_bg"], PAL["txt"], 0.70))
        t.tag_raise("ly_cur"); t.tag_raise("ly_trcur")
        trmap = self._ly_translations(track) if get_setting("lyrics_translate", "0") == "1" else {}
        for i, (_, ph) in enumerate(self._ly_items):
            a = t.index("end-1c")
            t.insert("end-1c", (ph if ph else " ") + "\n", "ly_line")
            b = t.index("end-1c")
            tr = trmap.get(ph)
            if tr and ph:
                t.insert("end-1c", tr + "\n", "ly_tr")
            self._ly_ranges.append((a, b, t.index("end-1c")))
        if get_setting("lyrics_translate", "0") == "1":
            self._start_lyrics_translation(track)

    def _lyrics_tick(self, pos):
        """Resalta la frase que suena (solo si la letra es sincronizada)."""
        items = getattr(self, "_ly_items", None)
        cur_tr = self.engine.current_track
        if not items or not cur_tr or items[0][0] is None or cur_tr.get("id") != getattr(self, "_ly_track_id", None):
            return
        idx = -1
        for i, (tt, _) in enumerate(items):
            if tt is not None and tt <= pos + 0.15:
                idx = i
            else:
                break
        if idx == self._ly_cur:
            return
        t = self.lyrics_textbox._textbox
        try:
            t.tag_remove("ly_cur", "1.0", "end"); t.tag_remove("ly_trcur", "1.0", "end")
            if idx >= 0:
                a, b, c2 = self._ly_ranges[idx]
                t.tag_add("ly_cur", a, b)
                if c2 != b:
                    t.tag_add("ly_trcur", b, c2)
                t.see(self._ly_ranges[min(len(items) - 1, idx + 3)][2])
                t.see(a)
            self._ly_cur = idx
        except Exception:
            pass

    def _ly_translations(self, track):
        """Traducciones ya guardadas en caché {frase: traducción}."""
        dst = self._lyrics_target()
        out = {}
        try:
            c = get_db()
            for _, ph in self._ly_items:
                if ph and ph not in out:
                    k = hashlib.sha1((dst + "|" + ph).encode("utf-8")).hexdigest()
                    r = c.execute("SELECT text FROM lyrics_tr WHERE key=?", (k,)).fetchone()
                    if r and r["text"] and r["text"].strip().lower() != ph.strip().lower():
                        out[ph] = r["text"]
            c.close()
        except Exception:
            pass
        return out

    def _start_lyrics_translation(self, track):
        """Traduce en un hilo las frases que faltan en la caché (MyMemory). Opcional: solo con el ajuste activado."""
        if getattr(self, "_ly_tr_busy", False):
            return
        dst = self._lyrics_target()
        phrases = [ph for _, ph in self._ly_items if ph]
        if detect_lyrics_lang(" ".join(phrases)) == dst or not phrases:
            return  # ya está en el idioma de destino
        have = self._ly_translations(track)
        todo = []
        for ph in phrases:
            if ph not in have and ph not in todo:
                todo.append(ph)
        if not todo:
            return
        src = detect_lyrics_lang(" ".join(phrases)) or "autodetect"
        tid = track.get("id")
        self._ly_tr_busy = True

        def worker():
            msg = ""
            try:
                chunks, cur = [], []
                for ph in todo:
                    if cur and sum(len(x.encode()) + 1 for x in cur) + len(ph.encode()) > 450:
                        chunks.append(cur); cur = []
                    cur.append(ph)
                if cur:
                    chunks.append(cur)
                for n, ch in enumerate(chunks):
                    if getattr(self, "_closing", False) or (self.engine.current_track or {}).get("id") != tid:
                        break
                    res = mymemory_translate("\n".join(ch), src, dst).split("\n")
                    if len(res) != len(ch):
                        res = [mymemory_translate(x, src, dst) for x in ch]
                    c = get_db()
                    for ph, tr in zip(ch, res):
                        c.execute("INSERT OR REPLACE INTO lyrics_tr(key, text) VALUES(?,?)", (hashlib.sha1((dst + "|" + ph).encode("utf-8")).hexdigest(), tr))
                    c.commit(); c.close()
                    if n == 0 or n == len(chunks) - 1:
                        self.after(0, lambda: self._ly_refresh_after_translation(tid))
                    time.sleep(0.4)
            except RuntimeError:
                msg = "Traducción: se agotó la cuota gratuita de hoy (vuelve a intentarlo mañana)."
            except Exception as e:
                msg = "Traducción: sin conexión o servicio no disponible."
            finally:
                self._ly_tr_busy = False
            self.after(0, lambda: (self._ly_refresh_after_translation(tid), self._ly_status(msg)))
        threading.Thread(target=worker, daemon=True).start()

    def _ly_status(self, msg):
        try:
            self.ly_status_lbl.configure(text=msg)
        except Exception:
            pass

    def _ly_refresh_after_translation(self, tid):
        tr = self.engine.current_track
        if tr and tr.get("id") == tid and get_setting("lyrics_translate", "0") == "1":
            self._ly_tr_busy = False
            top = self.lyrics_textbox._textbox.yview()[0]
            self._render_lyrics_no_translate_start(tr)
            self.lyrics_textbox._textbox.yview_moveto(top)

    def _render_lyrics_no_translate_start(self, track):
        busy = getattr(self, "_ly_tr_busy", False)
        self._ly_tr_busy = True  # evita relanzar la traducción al redibujar
        try:
            self._render_lyrics(track)
        finally:
            self._ly_tr_busy = busy

    def _toggle_lyrics_translate(self, sw):
        if sw.get():
            if get_setting("lyrics_tr_ok", "0") != "1":
                if not messagebox.askyesno("Traducción de letras (opcional)",
                                           "Rockola puede traducir la letra frase a frase cuando la canción está en otro idioma.\n\n"
                                           "• Servicio: MyMemory (api.mymemory.translated.net), gratuito y sin cuenta; tiene un límite diario.\n"
                                           "• Solo se envía el texto de la letra, nada más.\n"
                                           "• Las traducciones se guardan en tu biblioteca; sin conexión se usan las guardadas.\n\n¿Activarlo?", parent=self):
                    sw.deselect()
                    return
                save_setting("lyrics_tr_ok", "1")
            save_setting("lyrics_translate", "1")
        else:
            save_setting("lyrics_translate", "0")
        tr = self.engine.current_track
        if tr:
            self._render_lyrics(tr)
        self._ly_status("")

    def _set_lyrics_target(self, name):
        save_setting("lyrics_target", self.LYRICS_LANGS.get(name, "es"))
        tr = self.engine.current_track
        if tr:
            self._render_lyrics(tr)

    def fetch_lyrics(self, force: bool = False):
        tr = self.engine.current_track
        if not tr or self.engine.is_stream_mode:
            if force:
                messagebox.showinfo("Aviso", "Reproduce una canción local primero para buscar su letra.")
            return
        if force:
            self.lyrics_textbox.delete("1.0", "end")
            self.lyrics_textbox.insert("1.0", "Buscando letra...")

        def worker():
            try:
                r = requests.get(
                    "https://lrclib.net/api/get",
                    params={"artist_name": tr["artist"], "track_name": tr["title"]},
                    timeout=6
                )
                if r.status_code == 200:
                    data = r.json()
                    synced = data.get("syncedLyrics") or ""
                    lyr = data.get("plainLyrics") or (_LRC_RE.sub("", synced).strip() if synced else "") or "Letra no disponible."
                else:
                    lyr, synced = "No se encontró letra para esta canción.", ""
                    if tr.get("lyrics") and not force:
                        lyr = tr["lyrics"]
                if not synced:
                    synced = "-"  # marca: ya se comprobó que no hay versión sincronizada
            except Exception as e:
                if tr.get("lyrics") and not force:
                    return  # sin red: conservar la letra guardada
                lyr, synced = f"Error conectando al servidor de letras: {e}", ""

            conn = get_db()
            conn.execute("UPDATE tracks SET lyrics = ?, lyrics_synced = ? WHERE id = ?", (lyr, synced, tr["id"]))
            conn.commit()
            conn.close()
            tr["lyrics"] = lyr
            tr["lyrics_synced"] = synced
            if self.engine.current_track and self.engine.current_track["id"] == tr["id"]:
                self.after(0, lambda: self._render_lyrics(tr))

        threading.Thread(target=worker, daemon=True).start()



    def _build_guitar_tabs_tab(self):
        self.tabs_state = {
            "track_id": None,
            "raw_content": "",
            "source": "Manual",
            "url": "",
            "capo": 0,
            "transpose": 0,
            "autoscroll": False,
            "edit_mode": False,
            "manual_scroll_until": 0.0
        }

        search_bar = ctk.CTkFrame(self.tab_tabs, fg_color="transparent")
        search_bar.pack(fill="x", padx=8, pady=(6, 3))

        self.tabs_query_ent = ctk.CTkEntry(search_bar, placeholder_text="Artista - Canción a buscar...", height=26, font=ctk.CTkFont(size=11))
        self.tabs_query_ent.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.tabs_query_ent.bind("<Return>", lambda _e: self._manual_search_guitar_tabs())

        ctk.CTkButton(search_bar, text="Buscar", width=56, height=26, fg_color="#2563eb", command=self._manual_search_guitar_tabs).pack(side="left", padx=(0, 4))
        ctk.CTkButton(search_bar, text="Web", width=44, height=26, fg_color=THEME["btn_bg"], command=self._open_tabs_url_external).pack(side="left")

        bar1 = ctk.CTkFrame(self.tab_tabs, fg_color="transparent")
        bar1.pack(fill="x", padx=8, pady=(2, 3))

        ctk.CTkLabel(bar1, text="Tono:", font=ctk.CTkFont(size=11, weight="bold"), text_color=PAL["sub"]).pack(side="left", padx=(0, 3))
        ctk.CTkButton(bar1, text="\u2212", width=26, height=25, corner_radius=12, fg_color=THEME["btn_bg"], command=lambda: self._change_tabs_transpose(-1)).pack(side="left", padx=1)
        self.tabs_tr_lbl = ctk.CTkLabel(bar1, text="0", width=30, font=ctk.CTkFont(family="Menlo", size=12, weight="bold"), text_color=PAL["head"])
        self.tabs_tr_lbl.pack(side="left", padx=1)
        ctk.CTkButton(bar1, text="+", width=26, height=25, corner_radius=12, fg_color=THEME["btn_bg"], command=lambda: self._change_tabs_transpose(1)).pack(side="left", padx=1)

        ctk.CTkLabel(bar1, text="Cejilla:", font=ctk.CTkFont(size=11, weight="bold"), text_color=PAL["sub"]).pack(side="left", padx=(8, 3))
        self.tabs_capo_var = ctk.StringVar(value="0")
        ctk.CTkOptionMenu(
            bar1,
            values=[str(i) for i in range(10)],
            variable=self.tabs_capo_var,
            width=50,
            height=25,
            fg_color=THEME["btn_bg"],
            command=self._change_tabs_capo
        ).pack(side="left")

        self.tabs_auto_btn = ctk.CTkButton(bar1, text="Autoscroll", width=76, height=25, fg_color=THEME["btn_bg"], command=self._toggle_tabs_autoscroll)
        self.tabs_auto_btn.pack(side="right")

        bar2 = ctk.CTkFrame(self.tab_tabs, fg_color="transparent")
        bar2.pack(fill="x", padx=8, pady=(0, 4))

        self.tabs_status_lbl = ctk.CTkLabel(bar2, text="Reproduce una canción para cargar acordes", font=ctk.CTkFont(size=11), text_color=PAL["sub"], anchor="w")
        self.tabs_status_lbl.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(bar2, text="Guardar", width=64, height=25, fg_color="#059669", hover_color="#047857", command=self._save_guitar_tabs).pack(side="right", padx=(4, 0))
        self.tabs_edit_btn = ctk.CTkButton(bar2, text="Editar / Pegar", width=90, height=25, fg_color=THEME["btn_bg"], command=self._toggle_tabs_edit_mode)
        self.tabs_edit_btn.pack(side="right")

        self.tabs_textbox = ctk.CTkTextbox(
            self.tab_tabs,
            font=ctk.CTkFont(family="Menlo", size=14),
            wrap="none",
            fg_color=PAL["well"],
            text_color=PAL["txt"],
            border_width=1,
            border_color=PAL["row"],
            corner_radius=12
        )
        self.tabs_textbox.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        _tb = self.tabs_textbox._textbox
        _tb.configure(padx=26, pady=18, spacing1=3, spacing3=3, insertbackground=PAL["txt"])
        _ch = "#C83E37" if self.skin.get("light") else self.skin.get("accent", "#f59e0b")
        _tb.tag_configure("chord", foreground=_ch, font=("Menlo", 14, "bold"))
        _tb.tag_configure("section", foreground=_ch, font=("Menlo", 11, "bold"), spacing1=14, spacing3=4)
        _tb.tag_configure("lyric", foreground=PAL["txt"], font=("Menlo", 14))
        self.tabs_textbox._textbox.bind("<MouseWheel>", self._on_tabs_manual_scroll)
        self.tabs_textbox._textbox.bind("<Button-4>", self._on_tabs_manual_scroll)
        self.tabs_textbox._textbox.bind("<Button-5>", self._on_tabs_manual_scroll)
        self.tabs_textbox.configure(state="disabled")

    def _open_tabs_url_external(self):
        url = self.tabs_state.get("url")
        if url:
            subprocess.run(["open", url])

    def _manual_search_guitar_tabs(self):
        q = self.tabs_query_ent.get().strip()
        if not q:
            return
        if " - " in q:
            art, tit = q.split(" - ", 1)
        else:
            art, tit = "", q
        tid = self.tabs_state.get("track_id") or -1
        self.tabs_status_lbl.configure(text=f"Buscando '{q}'...")
        api_key = ai_configured()

        def worker():
            source, url, content = search_online_tabs(art, tit, use_ai=api_key)
            if self.tabs_state.get("track_id") == tid:
                self.tabs_state["source"] = source
                self.tabs_state["url"] = url
                self.tabs_state["raw_content"] = content
                self.after(0, lambda: (
                    self.tabs_status_lbl.configure(text=f"Fuente: {source}"),
                    self._render_guitar_tabs()
                ))

        threading.Thread(target=worker, daemon=True).start()

    def _on_tabs_manual_scroll(self, _event=None):
        self.tabs_state["manual_scroll_until"] = time.time() + 4.0

    def _render_guitar_tabs(self):
        st = self.tabs_state
        tr = st["transpose"]
        self.tabs_tr_lbl.configure(text=f"+{tr}" if tr > 0 else str(tr))
        self.tabs_capo_var.set(str(st["capo"]))

        tb = self.tabs_textbox
        if st["edit_mode"]:
            tb.configure(state="normal", border_color="#3b82f6")
            tb.delete("1.0", "end")
            tb.insert("1.0", st["raw_content"])
            return

        tb.configure(state="normal", border_color=PAL["row"])
        tb.delete("1.0", "end")

        if not st["raw_content"].strip():
            msg = (
                "No se encontraron acordes automáticamente para esta pista.\n\n"
                "1. Copia los acordes o tablatura desde LaCuerda.net o Ultimate Guitar.\n"
                "2. Haz clic en 'Editar / Pegar', pégalos aquí (Cmd+V) y presiona 'Guardar'.\n"
                "Quedarán guardados offline en tu biblioteca con su cejilla y transposición."
            )
            tb.insert("1.0", msg)
            tb.configure(state="disabled")
            return

        transposed = transpose_chord_sheet(st["raw_content"], tr)
        _sec_re = re.compile(r"^\s*[\[(]?\s*(verse|chorus|bridge|intro|outro|solo|pre-?chorus|estrofa|coro|puente|estribillo|interludio|final)\b[^\n]{0,24}[\])]?\s*:?\s*$", re.I)
        for line in transposed.splitlines():
            if _sec_re.match(line):
                tb._textbox.insert("end", line.strip().strip("[]()").strip(":").upper() + "\n", "section")
                continue
            pos = 0
            for m in CHORD_LINE_RE.finditer(line):
                prefix_end = m.start(2)
                chord_end = m.end(2)
                if prefix_end > pos:
                    tb._textbox.insert("end", line[pos:prefix_end])
                tb._textbox.insert("end", line[prefix_end:chord_end], "chord")
                pos = chord_end
            if pos < len(line):
                tb._textbox.insert("end", line[pos:])
            tb._textbox.insert("end", "\n")

        tb.configure(state="disabled")

    def _load_guitar_tabs_for_track(self, track: Optional[dict], force_online: bool = False):
        if not track or track.get("id", -1) <= 0:
            return
        tid = track["id"]
        self.tabs_state["track_id"] = tid
        self.tabs_state["edit_mode"] = False
        self.tabs_edit_btn.configure(fg_color=THEME["btn_bg"], text="Editar / Pegar")
        self.tabs_textbox._textbox.yview_moveto(0.0)

        if not force_online:
            conn = get_db()
            row = conn.execute("SELECT * FROM tabs WHERE track_id = ?", (tid,)).fetchone()
            conn.close()
            if row and row["content"]:
                self.tabs_state["raw_content"] = row["content"]
                self.tabs_state["source"] = row["source"] or "Offline"
                self.tabs_state["url"] = row["url"] or ""
                self.tabs_state["capo"] = int(row["capo"] or 0)
                self.tabs_state["transpose"] = int(row["transpose"] or 0)
                self.tabs_status_lbl.configure(text=f"Guardado offline ({self.tabs_state['source']})")
                self._render_guitar_tabs()
                return

        self.tabs_status_lbl.configure(text="Buscando en LaCuerda.net / Songsterr...")
        self.tabs_state["raw_content"] = ""
        self.tabs_state["capo"] = 0
        self.tabs_state["transpose"] = 0
        self._render_guitar_tabs()

        clean_a, clean_t = clean_music_metadata(track.get("artist", ""), track.get("title", ""))
        self.tabs_query_ent.delete(0, "end")
        self.tabs_query_ent.insert(0, f"{clean_a} - {clean_t}".strip(" -"))
        api_key = ai_configured()

        def worker():
            source, url, content = search_online_tabs(clean_a, clean_t, use_ai=api_key)
            if self.tabs_state["track_id"] == tid:
                self.tabs_state["source"] = source
                self.tabs_state["url"] = url
                self.tabs_state["raw_content"] = content
                self.after(0, lambda: (
                    self.tabs_status_lbl.configure(text=f"Fuente: {source}"),
                    self._render_guitar_tabs()
                ))

        threading.Thread(target=worker, daemon=True).start()

    def _change_tabs_transpose(self, delta: int):
        if self.tabs_state["edit_mode"]:
            self.tabs_state["raw_content"] = self.tabs_textbox.get("1.0", "end").rstrip("\n")
        self.tabs_state["transpose"] = max(-11, min(11, self.tabs_state["transpose"] + delta))
        self._render_guitar_tabs()

    def _change_tabs_capo(self, val: str):
        self.tabs_state["capo"] = int(val)

    def _toggle_tabs_autoscroll(self):
        self.tabs_state["autoscroll"] = not self.tabs_state["autoscroll"]
        self.tabs_auto_btn.configure(fg_color="#2563eb" if self.tabs_state["autoscroll"] else THEME["btn_bg"])

    def _toggle_tabs_edit_mode(self):
        st = self.tabs_state
        if st["edit_mode"]:
            st["raw_content"] = self.tabs_textbox.get("1.0", "end").rstrip("\n")
            st["edit_mode"] = False
            self.tabs_edit_btn.configure(fg_color=THEME["btn_bg"], text="Editar / Pegar")
        else:
            st["edit_mode"] = True
            self.tabs_edit_btn.configure(fg_color="#2563eb", text="Vista Acordes")
        self._render_guitar_tabs()
        if st["edit_mode"]:
            self.tabs_textbox.focus_set()

    def _save_guitar_tabs(self):
        st = self.tabs_state
        tid = st["track_id"]
        if not tid:
            return messagebox.showinfo("Aviso", "Reproduce primero una canción de tu biblioteca.")
        if st["edit_mode"]:
            st["raw_content"] = self.tabs_textbox.get("1.0", "end").rstrip("\n")
            st["edit_mode"] = False
            self.tabs_edit_btn.configure(fg_color=THEME["btn_bg"], text="Editar / Pegar")
            if st["source"] == "Sin coincidencia":
                st["source"] = "Manual"

        conn = get_db()
        conn.execute(
            """
            INSERT INTO tabs (track_id, source, url, content, capo, transpose)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(track_id) DO UPDATE SET
                source = excluded.source,
                url = excluded.url,
                content = excluded.content,
                capo = excluded.capo,
                transpose = excluded.transpose
            """,
            (tid, st["source"], st["url"], st["raw_content"], st["capo"], st["transpose"])
        )
        conn.commit()
        conn.close()
        self.tabs_status_lbl.configure(text=f"Guardado offline ({st['source']})")
        self._render_guitar_tabs()

    def _sync_tabs_autoscroll(self, pos: float, dur: float):
        st = self.tabs_state
        if not st["autoscroll"] or st["edit_mode"] or time.time() < st["manual_scroll_until"]:
            return
        if not dur or dur <= 0:
            return
        ratio = max(0.0, min(1.0, pos / dur))
        self.tabs_textbox._textbox.yview_moveto(ratio * 0.85)


if __name__ == "__main__":
    if get_setting("lang_en_default", "") != "1":  # v81: inglés por defecto (una sola vez; se puede volver a español en Ajustes)
        save_setting("ui_lang", "en"); save_setting("lang_en_default", "1")
    I18N.init(get_setting("ui_lang", ""), lambda v: save_setting("ui_lang", v))
    I18N.install()
    RI.install(I18N.tr)  # iconos vectoriales en los botones (v85)
    app = AudiophileApp()
    app.mainloop()
    import os as _os
    _os._exit(0)  # salida inmediata: evita los callbacks de Tk con el intérprete ya finalizando
