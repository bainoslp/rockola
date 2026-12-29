"""Vitrina del álbum (Rockola): lógica pura con PIL/numpy, sin Tk.
Busca imágenes extra en la carpeta del álbum (contraportada, disco, lomo, librito) y genera
las que falten: funda 3D en perspectiva, disco con brillo, contraportada con la lista de pistas.
No escribe en las carpetas de música; no usa red."""
from __future__ import annotations

import rockola_i18n as I18N
import math
import os
import re
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
_EXTRA_DIRS = {"artwork", "covers", "scans", "scan", "art", "images", "booklet", "extras", "cover", "artworks", "inlay", "libreto"}
_KEYS = {
    "back": ("back", "trasera", "contra", "rear", "tray"),
    "disc": ("cd", "disc", "disco", "vinyl", "vinilo", "label", "media", "lp"),
    "spine": ("spine", "lomo"),
    "front": ("front", "cover", "folder", "caratula", "carátula", "portada"),
}
_BOOK_WORDS = ("booklet", "libreto", "librito", "inlay", "insert", "inside", "page", "pag", "scan", "lyrics", "liner")


def find_album_art(folder: Optional[str], max_files: int = 400, extra_dir: Optional[str] = None) -> dict:
    """Devuelve {"front","back","disc","spine": ruta|None, "booklet": [rutas ordenadas]} buscando en la carpeta
    del álbum y en sus subcarpetas de arte (nivel 1). Ignora ._* y las miniaturas."""
    out = {"front": None, "back": None, "disc": None, "spine": None, "booklet": [], "extras": []}
    if not folder or not os.path.isdir(folder):
        folder = None
    dirs = [folder] if folder else []
    try:
        for n in (os.listdir(folder) if folder else []):
            p = os.path.join(folder, n)
            if os.path.isdir(p) and n.lower() in _EXTRA_DIRS:
                dirs.append(p)
    except OSError:
        pass
    if extra_dir and os.path.isdir(extra_dir):  # caché de descargas online: va al final, así tus archivos tienen prioridad
        dirs.append(extra_dir)
        bk = os.path.join(extra_dir, "booklet")
        if os.path.isdir(bk):
            dirs.append(bk)
    seen = 0
    book: list[str] = []
    for d in dirs:
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        in_book_dir = os.path.basename(d).lower() in ("booklet", "libreto", "scans", "scan", "inlay")
        for n in names:
            seen += 1
            if seen > max_files:
                break
            stem, ext = os.path.splitext(n)
            if n.startswith("._") or ext.lower() not in IMG_EXTS:
                continue
            low = stem.lower()
            path = os.path.join(d, n)
            hit = None
            for kind in ("spine", "back", "disc", "front"):
                if any(re.search(r"(^|[^a-z])" + re.escape(w) + r"([^a-z]|$)", low) for w in _KEYS[kind]):
                    hit = kind
                    break
            if hit and not out[hit]:
                out[hit] = path
            elif hit is None and (in_book_dir or any(w in low for w in _BOOK_WORDS)):
                book.append(path)
    if extra_dir and os.path.isdir(extra_dir):
        ex = []
        for sub in ("extras", ""):
            dd = os.path.join(extra_dir, sub) if sub else extra_dir
            try:
                for n in sorted(os.listdir(dd)):
                    if os.path.splitext(n)[1].lower() in IMG_EXTS and (sub == "extras" or n in ("tray.jpg", "obi.jpg")):
                        ex.append(os.path.join(dd, n))
            except OSError:
                pass
        out["extras"] = ex
    out["booklet"] = sorted(book, key=lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", os.path.basename(s).lower())])
    return out


def _font(size: int, bold: bool = False):
    ja = (f"/System/Library/Fonts/ヒラギノ角ゴシック W{6 if bold else 3}.ttc",) if I18N.get_lang() == "ja" else ()
    for p in ja + ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/HelveticaNeue.ttc", "/Library/Fonts/Arial.ttf"):
        try:
            return ImageFont.truetype(p, size, index=1 if (bold and p.endswith(".ttc") and p not in ja) else 0)
        except Exception:
            continue
    return ImageFont.load_default()


def _dominant(img: Image.Image) -> tuple[int, int, int]:
    sm = img.convert("RGB").resize((24, 24))
    arr = np.asarray(sm).reshape(-1, 3).astype(float)
    sat = arr.max(1) - arr.min(1)
    w = sat + 12.0
    c = (arr * w[:, None]).sum(0) / w.sum()
    return tuple(int(v) for v in c)


def _coeffs(src_pts, dst_pts):
    """Coeficientes de PIL Image.transform(PERSPECTIVE): mapean destino -> origen."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst_pts, src_pts):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def warp_quad(img: Image.Image, quad, size) -> Image.Image:
    """Proyecta `img` (rectángulo) sobre el cuadrilátero `quad` = [TL, TR, BR, BL] dentro de un lienzo RGBA `size`."""
    w, h = img.size
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    co = _coeffs(src, quad)
    big = img.convert("RGBA")
    out = big.transform(size, Image.Transform.PERSPECTIVE, co, Image.Resampling.BICUBIC)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.6))
    out.putalpha(ImageChops_multiply(out.getchannel("A"), mask))
    return out


def ImageChops_multiply(a: Image.Image, b: Image.Image) -> Image.Image:
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


def make_spine(cover: Image.Image, title: str, artist: str, w: int, h: int) -> Image.Image:
    """Lomo generado: color del álbum con degradado y texto vertical (artista – título)."""
    r, g, b = _dominant(cover)
    base = Image.new("RGB", (w, h), (r, g, b))
    grad = np.linspace(0.78, 1.0, w)[None, :, None]
    arr = (np.asarray(base).astype(float) * grad).clip(0, 255).astype("uint8")
    sp = Image.fromarray(arr)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ink = (20, 20, 20) if lum > 150 else (245, 245, 245)
    txt = Image.new("RGBA", (h, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    fs = max(10, int(w * 0.34))
    f = _font(fs, True)
    s = f"{artist}  ·  {title}"
    while d.textlength(s, font=f) > h * 0.9 and len(s) > 6:
        s = s[:-2]
    d.text((h * 0.05, (w - fs) / 2 - 2), s, font=f, fill=ink)
    sp = sp.convert("RGBA")
    sp.alpha_composite(txt.rotate(-90, expand=True))
    return sp.convert("RGB")


def render_case(front: Image.Image, spine: Optional[Image.Image], title: str, artist: str, W: int, H: int, bg=(30, 30, 34)) -> Image.Image:
    """Funda de vinilo: cuadrada, muy fina (canto de ~1,5 %), con el disco negro asomando por la derecha,
    ligeramente girada en perspectiva, con sombra y reflejo. `spine` se usa como canto si existe."""
    canvas = Image.new("RGBA", (W, H), bg + (255,))
    S = int(min(H * 0.74, W * 0.50))  # lado de la funda
    ox = int(S * 0.34)                # lo que asoma el disco
    flat = Image.new("RGBA", (S + ox, S), (0, 0, 0, 0))
    # disco negro detrás de la funda
    disc = render_disc(front, None, int(S * 0.97), vinyl=True)
    flat.alpha_composite(disc, (ox + int(S * 0.03) - int(ox * 0.05) + int(S * 0.0), int(S * 0.015)))
    sl = ImageOps.fit(front.convert("RGB"), (S, S), Image.Resampling.LANCZOS).convert("RGBA")
    # borde interior ligero y brillo de papel
    d = ImageDraw.Draw(sl)
    d.rectangle((0, 0, S - 1, S - 1), outline=(0, 0, 0, 90), width=max(1, S // 220))
    flat.alpha_composite(sl, (0, 0))
    left = (W - (S + ox)) // 2 + int(S * 0.05)
    top = int((H - S) * 0.40)
    rec = 0.045
    tw = S + ox
    quad = [(left, top), (left + tw, top + S * rec), (left + tw, top + S * (1 - rec)), (left, top + S)]
    # sombra en el suelo
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((left - S * 0.02, top + S * 0.96, left + tw * 0.96, top + S * 1.07), fill=(0, 0, 0, 150))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    body = warp_quad(flat, quad, (W, H))
    # canto fino a la izquierda (grosor ~1,6 % del lado)
    th = max(3, int(S * 0.016))
    edge_col = _dominant(front)
    edge_col = tuple(max(0, int(c * 0.55)) for c in edge_col) + (255,)
    if spine is not None:
        edge_col = tuple(int(v) for v in _dominant(spine)) + (255,)
    edge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(edge).polygon([(left - th, top + S * rec * 0.9), (left, top), (left, top + S), (left - th, top + S * (1 - rec * 0.9))], fill=edge_col)
    # brillo diagonal sobre la funda
    gl = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    t = ((xx - left) / max(1, S) * 0.6 + (yy - top) / max(1, S) * 0.4)
    gl[..., :3] = 255
    gl[..., 3] = (np.clip(1.0 - np.abs(t - 0.30) * 3.0, 0, 1) * 40).astype(np.uint8)
    gl_img = Image.fromarray(gl, "RGBA")
    clip = Image.new("L", (W, H), 0)
    ImageDraw.Draw(clip).polygon([(left, top), (left + S, top + S * rec * (S / tw)), (left + S, top + S - S * rec * (S / tw)), (left, top + S)], fill=255)
    gl_img.putalpha(ImageChops_multiply(gl_img.getchannel("A"), clip))
    fin = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fin.alpha_composite(edge)
    fin.alpha_composite(body)
    fin.alpha_composite(gl_img)
    refl = fin.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    y0 = int(top + S + 6)
    refl = refl.crop((0, H - (top + S) - 0, W, H - top - S + max(1, H - y0)))
    ra = np.asarray(refl).copy()
    if ra.shape[0] > 0:
        ra[..., 3] = (ra[..., 3] * np.linspace(0.26, 0.0, ra.shape[0])[:, None]).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(ra, "RGBA"), (0, y0))
    canvas.alpha_composite(fin)
    return canvas.convert("RGB")


def _sheen(size: int) -> Image.Image:
    """Brillo cónico tipo CD (dos reflejos opuestos con matiz tenue)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    ang = np.arctan2(yy - size / 2, xx - size / 2)
    a = np.clip(np.cos(2 * ang - 0.6), 0, 1) ** 6
    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., 0] = (200 + 55 * np.cos(ang * 3)).clip(0, 255)
    rgba[..., 1] = (200 + 55 * np.cos(ang * 3 + 2.1)).clip(0, 255)
    rgba[..., 2] = (200 + 55 * np.cos(ang * 3 + 4.2)).clip(0, 255)
    rgba[..., 3] = (a * 120).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def render_disc(cover: Image.Image, disc_img: Optional[Image.Image], size: int, angle: float = 0.0, vinyl: bool = False) -> Image.Image:
    """Disco circular RGBA de `size` px. Con imagen de disco propia la recorta; si no, genera un CD con la carátula impresa
    (o un vinilo con la etiqueta si vinyl=True). `angle` gira la parte impresa; el brillo queda fijo."""
    S = size * 2  # supermuestreo
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
    if disc_img is not None:
        base = ImageOps.fit(disc_img.convert("RGB"), (S, S)).convert("RGBA")
    elif vinyl:
        base = Image.new("RGBA", (S, S), (14, 12, 12, 255))
        d = ImageDraw.Draw(base)
        for r in range(int(S * 0.48), int(S * 0.2), -max(3, S // 140)):
            d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), outline=(34, 31, 30, 255))
        lab = ImageOps.fit(cover.convert("RGB"), (int(S * 0.34), int(S * 0.34)))
        lm = Image.new("L", lab.size, 0)
        ImageDraw.Draw(lm).ellipse((0, 0, lab.width - 1, lab.height - 1), fill=255)
        base.paste(lab, (int(S * 0.33), int(S * 0.33)), lm)
    else:
        base = Image.new("RGBA", (S, S), (210, 212, 218, 255))
        pr = ImageOps.fit(cover.convert("RGB"), (S, S)).convert("RGBA")
        ring = Image.new("L", (S, S), 0)
        rd = ImageDraw.Draw(ring)
        rd.ellipse((S * 0.03, S * 0.03, S * 0.97, S * 0.97), fill=255)
        rd.ellipse((S * 0.30, S * 0.30, S * 0.70, S * 0.70), fill=0)
        base.paste(pr, (0, 0), ring)
    if angle:
        base = base.rotate(-angle, resample=Image.Resampling.BICUBIC)
    sh = _sheen(S)
    base.alpha_composite(sh)
    d = ImageDraw.Draw(base)
    if disc_img is None:  # anillo interior y agujero
        d.ellipse((S * 0.36, S * 0.36, S * 0.64, S * 0.64), outline=(255, 255, 255, 90), width=max(2, S // 200))
        hole = (S * 0.455, S * 0.455, S * 0.545, S * 0.545)
        d.ellipse(hole, fill=(0, 0, 0, 0))
        hm = Image.new("L", (S, S), 255)
        ImageDraw.Draw(hm).ellipse(hole, fill=0)
        mask = ImageChops_multiply(mask, hm)
        d = ImageDraw.Draw(base)
    d.ellipse((1, 1, S - 2, S - 2), outline=(0, 0, 0, 120), width=max(2, S // 220))
    base.putalpha(mask)
    return base.resize((size, size), Image.Resampling.LANCZOS)


def _fmt_dur(sec) -> str:
    try:
        s = int(float(sec))
    except Exception:
        return ""
    if s <= 0 or s > 86400:
        return ""
    return f"{s // 60}:{s % 60:02d}"


def render_back(cover: Image.Image, title: str, artist: str, year: str, tracks: list, tech: str, W: int, H: int) -> Image.Image:
    """Contraportada generada: fondo con la carátula desenfocada y la lista de pistas."""
    bg = ImageOps.fit(cover.convert("RGB"), (W, H)).filter(ImageFilter.GaussianBlur(26))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (12, 12, 14)), 0.62)
    img = bg.convert("RGBA")
    d = ImageDraw.Draw(img)
    pad = int(W * 0.07)
    f_t = _font(max(16, int(H * 0.05)), True)
    f_a = _font(max(12, int(H * 0.032)))
    f_r = _font(max(11, int(H * 0.027)))
    tt = title
    while d.textlength(tt, font=f_t) > W - pad * 2 and len(tt) > 6:
        tt = tt[:-2]
    if tt != title:
        tt = tt.rstrip() + "…"
    d.text((pad, pad), tt, font=f_t, fill=(255, 255, 255, 255))
    d.text((pad, pad + int(H * 0.065)), f"{artist}  {('· ' + year) if year else ''}".strip(), font=f_a, fill=(215, 215, 220, 255))
    y = pad + int(H * 0.14)
    line = int(H * 0.043)
    maxrows = max(1, int((H - y - pad * 1.6) / line))
    rows = tracks[:maxrows]
    for t in rows:
        n = t.get("track_number") or ""
        num = f"{int(n):02d}" if str(n).isdigit() else ""
        name = str(t.get("title") or "")
        while d.textlength(name, font=f_r) > W - pad * 2 - 90 and len(name) > 6:
            name = name[:-2]
        d.text((pad, y), num, font=f_r, fill=(170, 170, 178, 255))
        d.text((pad + 38, y), name, font=f_r, fill=(240, 240, 244, 255))
        dur = _fmt_dur(t.get("duration"))
        d.text((W - pad - d.textlength(dur, font=f_r), y), dur, font=f_r, fill=(170, 170, 178, 255))
        y += line
    if len(tracks) > len(rows):
        d.text((pad, y), I18N.tr(f"… y {len(tracks) - len(rows)} pistas más"), font=f_r, fill=(170, 170, 178, 255))
    d.line((pad, H - pad * 1.25, W - pad, H - pad * 1.25), fill=(255, 255, 255, 60), width=1)
    d.text((pad, H - pad * 1.1), tech, font=f_r, fill=(215, 215, 220, 255))
    return img.convert("RGB")


def tech_line(tracks: list) -> str:
    if not tracks:
        return ""
    t = tracks[0]
    bits = []
    if t.get("codec"):
        bits.append(str(t["codec"]).upper())
    if t.get("bits_per_sample") and t.get("sample_rate"):
        try:
            bits.append(f"{int(t['bits_per_sample'])}-bit / {int(t['sample_rate']) / 1000:g} kHz")
        except Exception:
            pass
    tot = 0.0
    for x in tracks:
        try:
            v = float(x.get("duration") or 0)
            tot += v if 0 < v < 86400 else 0
        except Exception:
            pass
    if tot:
        bits.append(I18N.tr(f"{len(tracks)} pistas · {int(tot // 60)} min"))
    return "  ·  ".join(bits)


def fetch_online_art(title: str, artist: str, dest_dir: str, get=None, sleep=None, max_booklet: int = 12, prefer_vinyl: bool = False, progress=None, on_image=None) -> tuple[bool, str, int]:
    """OPCIONAL y solo a petición del usuario. Busca el lanzamiento en MusicBrainz y descarga de Cover Art Archive
    contraportada, disco (Medium), lomo y páginas de librito a `dest_dir` (caché local de la app, nunca las carpetas de música).
    `get(url, **kw)` es inyectable para pruebas. Devuelve (ok, mensaje, nº de imágenes). Nunca lanza excepciones."""
    import io
    import json
    import time as _t
    import requests
    sleep = sleep or _t.sleep
    hdr = {"User-Agent": "AudiophileMaster/1.0 (reproductor local)"}
    raw_get = get or (lambda url, **kw: requests.get(url, headers=hdr, timeout=30, **kw))

    def get(url, **kw):
        # MusicBrainz/Cover Art Archive cortan a veces la conexión (SSLError por IPv4): se reintenta.
        for k in range(6):
            try:
                return raw_get(url, **kw)
            except (requests.ConnectionError, requests.Timeout):
                if k == 5:
                    raise
                sleep(1.5 * (k + 1))

    def jget(url, **kw):
        for k in range(5):
            r = get(url, **kw)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
            if r.status_code in (429, 503) and k < 4:
                sleep(3.0 * (k + 1))  # MusicBrainz limita a ~1 petición/s: espera cada vez más
                continue
            raise RuntimeError(f"HTTP {r.status_code}")
        return None
    try:
        title = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]", "", str(title)).strip() or str(title)  # sin «(1973)», «(Deluxe Edition)»…
        q = lambda x: str(x).replace('"', " ")
        norm = lambda x: re.sub(r"[^a-z0-9]+", " ", str(x).lower().replace("&", " and ")).strip()
        nt, na = norm(title), norm(artist)
        unknown = (not na) or "desconocido" in na or na in ("various artists", "varios artistas")
        queries = []
        if not unknown:
            queries.append(f'release:"{q(title)}" AND artist:"{q(artist)}"')
            queries.append(f'release:{q(title)} AND artist:{q(artist)}')
        queries.append(f'release:"{q(title)}"')
        rels, seen_ids = [], set()
        for qi, qq in enumerate(queries):
            if qi:
                sleep(1.1)
            for rel in (jget("https://musicbrainz.org/ws/2/release/", params={"query": qq, "fmt": "json", "limit": 12}) or {}).get("releases", []):
                credit = norm(" ".join(c.get("name", "") if isinstance(c, dict) else str(c) for c in rel.get("artist-credit", [])))
                same_t = norm(rel.get("title", "")) == nt or norm(rel.get("title", "")).startswith(nt + " ")
                same_a = unknown or (na in credit or credit in na) if credit else unknown
                if rel["id"] not in seen_ids and same_t and same_a and int(rel.get("score", 100)) >= 80:
                    seen_ids.add(rel["id"])
                    rels.append(rel)
            if len(rels) >= 3:
                break
        if not rels:
            return False, "No encontré una coincidencia exacta de título y artista en MusicBrainz.", 0
        if prefer_vinyl:  # primero las ediciones en vinilo (MusicBrainz indica el formato de cada medio)
            rels.sort(key=lambda r_: 0 if any("vinyl" in str(m_.get("format", "")).lower() for m_ in r_.get("media", [])) else 1)
        os.makedirs(os.path.join(dest_dir, "booklet"), exist_ok=True)
        os.makedirs(os.path.join(dest_dir, "extras"), exist_ok=True)
        n, bk, used, total, book_rel = 0, 0, [], 0, None
        counters: dict = {}
        plan, planned = [], set()  # primero se listan todas (para saber el total) y luego se descargan
        taken = lambda fn: fn in planned or os.path.exists(os.path.join(dest_dir, fn))
        single = {"Back": "back.jpg", "Spine": "spine.jpg", "Tray": "tray.jpg", "Obi": "obi.jpg"}
        for rel in rels[:3]:  # recorre varias ediciones y junta lo que cada una tenga
            sleep(1.1)  # cortesía con MusicBrainz / archive.org
            data = jget(f"https://coverartarchive.org/release/{rel['id']}")
            images = (data or {}).get("images", [])
            if not images:
                continue
            for im in images:
                if total >= 30:
                    break
                types = im.get("types", [])
                th = im.get("thumbnails", {})
                url = th.get("1200") or th.get("large") or im.get("image")
                name = None
                for ty, fn in single.items():
                    if ty in types and not taken(fn):
                        name = fn
                        break
                if name is None and "Medium" in types:
                    k = counters.get("Medium", 0)
                    if k < 6:
                        counters["Medium"] = k + 1
                        name = "disc.jpg" if not taken("disc.jpg") else os.path.join("extras", f"disco-{k + 1:02d}.jpg")
                if name is None and "Booklet" in types and bk < max_booklet and (book_rel is None or book_rel is rel):
                    book_rel = rel  # las páginas del librito de una sola edición (no se mezclan ediciones)
                    bk += 1
                    name = os.path.join("booklet", f"booklet-{bk:02d}.jpg")
                if name is None:
                    ty = next((t for t in types if t in ("Front", "Liner", "Sticker", "Poster", "Track", "Raised", "Watermark", "Other", "Matrix/Runout", "Back", "Spine", "Tray", "Obi")), None)
                    if ty is None and types:
                        ty = types[0]
                    if ty is None:
                        continue
                    k = counters.get(ty, 0)
                    if k >= 6 or (ty in ("Back", "Spine", "Tray", "Obi") and k >= 2):
                        continue
                    counters[ty] = k + 1
                    name = os.path.join("extras", f"{ty.lower().replace('/', '-')}-{k + 1:02d}.jpg")
                total += 1
                planned.add(name)
                plan.append((rel, name, url))

        def report(i):
            if progress:
                try:
                    progress(i, len(plan))
                except Exception:
                    pass

        report(0)
        for i, (rel, name, url) in enumerate(plan, 1):
            try:
                r = get(url, stream=True)
                if r.status_code == 200 and len(r.content) <= 12_000_000:
                    pic = Image.open(io.BytesIO(r.content))
                    pic.load()
                    tmp = os.path.join(dest_dir, name + ".part")
                    pic.convert("RGB").save(tmp, format="JPEG", quality=92)
                    os.replace(tmp, os.path.join(dest_dir, name))
                    n += 1
                    if rel not in used:
                        used.append(rel)
                        chosen = used[0]
                    if on_image:
                        on_image(name)
            except Exception:
                pass
            report(i)
        if not used:
            return False, "Encontré el álbum, pero no tiene imágenes extra publicadas.", 0
        with open(os.path.join(dest_dir, "fuente.json"), "w") as f:
            json.dump({"fuente": "MusicBrainz + Cover Art Archive", "release": chosen.get("id"), "titulo": chosen.get("title")}, f)
        return (n > 0), (f"Descargadas {n} imágenes de {len(used)} edición(es) (coincidencia: {chosen.get('title')})." if n else "No se pudo descargar ninguna imagen."), n
    except Exception as e:
        return False, f"Sin conexión o servicio no disponible ({type(e).__name__}). No se cambió nada.", 0


def run_tests() -> str:
    im = Image.new("RGB", (400, 400), (180, 40, 60))
    c = render_case(im, None, "Título", "Artista", 800, 560)
    d = render_disc(im, None, 300)
    d2 = render_disc(im, None, 300, vinyl=True, angle=30)
    b = render_back(im, "Título", "Artista", "1999", [{"title": "Uno", "track_number": 1, "duration": 200}] * 30, "FLAC", 500, 500)
    assert c.size == (800, 560) and d.size == (300, 300) and d2.size == (300, 300) and b.size == (500, 500)
    assert d.getpixel((150, 150))[3] == 0  # agujero del CD
    # descarga online simulada (sin red)
    import io, json, tempfile
    buf = io.BytesIO(); Image.new("RGB", (50, 50), (9, 9, 9)).save(buf, "PNG")

    class R:
        def __init__(s, code, js=None, content=b""):
            s.status_code, s._js, s.content = code, js, content
        def json(s): return s._js

    def fake(url, **kw):
        if "musicbrainz.org" in url:
            return R(200, {"releases": [{"id": "r1", "title": "T", "score": 100, "artist-credit": [{"name": "A"}]}]})
        if url.endswith("/release/r1"):
            return R(200, {"images": [{"types": ["Back"], "thumbnails": {"large": "http://x/b"}}, {"types": ["Medium"], "image": "http://x/m"}, {"types": ["Booklet"], "image": "http://x/k1"}, {"types": ["Front"], "image": "http://x/f"}]})
        return R(200, content=buf.getvalue())
    d = tempfile.mkdtemp()
    ok, msg, n = fetch_online_art("T", "A", d, get=fake, sleep=lambda s: None)
    assert ok and n == 4, (ok, msg, n)
    art = find_album_art(None, extra_dir=d)
    assert art["back"] and art["disc"] and len(art["booklet"]) == 1 and len(art["extras"]) == 1, art
    def boom(url, **kw): raise ConnectionError("x")
    assert fetch_online_art("T", "A", d, get=boom, sleep=lambda s: None)[0] is False
    return "ok"


if __name__ == "__main__":
    print(run_tests())
