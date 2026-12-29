"""Teoría musical para el Constructor armónico (sin dependencias; lógica pura y comprobable).

- parse_chord / parse_notes: texto -> acordes / notas (alturas 0-11, C=0).
- rank_keys: tonalidades y escalas que encajan con acordes o notas.
- analyze_progression: números romanos, función, dominantes secundarios, bucles.
- suggest_next: acordes que suelen seguir.
- chord_voicings / capo_suggestions: posturas abiertas, CAGED y cejilla.
"""
import re
from collections import Counter

SHARP = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# tonalidades que se escriben con bemoles (pc de la tónica, modo)
_FLAT_MAJOR = {5, 10, 3, 8, 1, 6}
_FLAT_MINOR = {2, 7, 0, 5, 10, 3}

QUAL_TONES = {
    "maj": (0, 4, 7), "min": (0, 3, 7), "dom7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10),
    "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "hdim": (0, 3, 6, 10), "sus4": (0, 5, 7), "sus2": (0, 2, 7),
    "aug": (0, 4, 8), "power": (0, 7), "maj6": (0, 4, 7, 9), "min6": (0, 3, 7, 9), "add9": (0, 2, 4, 7),
    "dom9": (0, 2, 4, 7, 10), "min9": (0, 2, 3, 7, 10), "maj9": (0, 2, 4, 7, 11),
}
QUAL_SUFFIX = {
    "maj": "", "min": "m", "dom7": "7", "maj7": "maj7", "min7": "m7", "dim": "dim", "dim7": "dim7", "hdim": "m7b5",
    "sus4": "sus4", "sus2": "sus2", "aug": "aug", "power": "5", "maj6": "6", "min6": "m6", "add9": "add9",
    "dom9": "9", "min9": "m9", "maj9": "maj9",
}
MINORISH = {"min", "min7", "dim", "dim7", "hdim", "min6", "min9"}

SCALES = {  # nombre: (intervalos, preferencia al elegir tonalidad)
    "mayor (jónico)": ((0, 2, 4, 5, 7, 9, 11), 1.00),
    "menor natural (eólico)": ((0, 2, 3, 5, 7, 8, 10), 1.00),
    "dórico": ((0, 2, 3, 5, 7, 9, 10), 0.93),
    "mixolidio": ((0, 2, 4, 5, 7, 9, 10), 0.93),
    "menor armónica": ((0, 2, 3, 5, 7, 8, 11), 0.90),
    "lidio": ((0, 2, 4, 6, 7, 9, 11), 0.88),
    "frigio": ((0, 1, 3, 5, 7, 8, 10), 0.85),
    "menor melódica": ((0, 2, 3, 5, 7, 9, 11), 0.84),
    "locrio": ((0, 1, 3, 5, 6, 8, 10), 0.70),
}
PENTA = {
    "pentatónica mayor": (0, 2, 4, 7, 9),
    "pentatónica menor": (0, 3, 5, 7, 10),
    "blues": (0, 3, 5, 6, 7, 10),
}


# ---------------------------------------------------------------- nombres y lectura
def pc_of(letter, acc=""):
    pc = _BASE[letter.upper()]
    for ch in acc:
        if ch in "#♯":
            pc += 1
        elif ch in "b♭":
            pc -= 1
    return pc % 12


def note_name(pc, flats=False):
    return (FLAT if flats else SHARP)[pc % 12]


def uses_flats(tonic, minor):
    return tonic in (_FLAT_MINOR if minor else _FLAT_MAJOR)


_CHORD_RE = re.compile(r"^([A-Ga-g])([#♯b♭]?)([^/]*)(?:/([A-Ga-g])([#♯b♭]?))?$")


def _quality(q):
    q = q.strip()
    ql = q.lower().replace("°", "dim").replace("º", "dim").replace("ø", "m7b5").replace("δ", "maj7").replace("△", "maj7")
    exact = {
        "": "maj", "maj": "maj", "major": "maj", "m": "min", "min": "min", "-": "min", "minor": "min",
        "7": "dom7", "maj7": "maj7", "m7": "min7", "min7": "min7", "-7": "min7", "dim": "dim", "dim7": "dim7",
        "m7b5": "hdim", "m7-5": "hdim", "sus4": "sus4", "sus": "sus4", "sus2": "sus2", "aug": "aug", "+": "aug",
        "5": "power", "6": "maj6", "m6": "min6", "add9": "add9", "9": "dom9", "m9": "min9", "maj9": "maj9",
        "7sus4": "sus4", "7sus": "sus4",
    }
    if q == "M7" or q == "M":
        return "maj7" if q == "M7" else "maj"
    if ql in exact:
        return exact[ql]
    if ql.startswith("maj"):
        return "maj7"
    if ql.startswith("m") and not ql.startswith("maj"):
        return "min7" if re.search(r"7|9|11|13", ql) else "min"
    if re.search(r"7|9|11|13", ql):
        return "dom7"
    if ql.startswith("sus"):
        return "sus4"
    return "maj"


def parse_chord(token):
    """'Am7', 'Bb', 'F#m', 'C/G', 'Dsus4' -> dict o None."""
    t = token.strip()
    m = _CHORD_RE.match(t)
    if not m:
        return None
    root = pc_of(m.group(1), m.group(2))
    qual = _quality(m.group(3))
    bass = pc_of(m.group(4), m.group(5) or "") if m.group(4) else None
    tones = {(root + i) % 12 for i in QUAL_TONES[qual]}
    if bass is not None:
        tones.add(bass)
    return {"text": t, "root": root, "q": qual, "bass": bass, "tones": tones}


def parse_chords(text):
    out, bad = [], []
    for tok in re.split(r"[\s,;|]+", text.strip()):
        if not tok or tok in "-–—":
            continue
        c = parse_chord(tok)
        (out if c else bad).append(c or tok)
    return out, bad


def parse_notes(text):
    out, bad = [], []
    for tok in re.split(r"[\s,;|]+", text.strip()):
        if not tok:
            continue
        m = re.match(r"^([A-Ga-g])([#♯b♭]?)$", tok)
        (out.append(pc_of(m.group(1), m.group(2))) if m else bad.append(tok))
    return out, bad


# ---------------------------------------------------------------- tonalidades
def scale_pcs(tonic, intervals):
    return [(tonic + i) % 12 for i in intervals]


def rank_keys_from_chords(chords, top=6):
    if not chords:
        return []
    n = len(chords)
    cnt = Counter(c["root"] for c in chords)
    commonest = cnt.most_common(1)[0][0]
    res = []
    for tonic in range(12):
        for sname, (iv, pref) in SCALES.items():
            sc = set(scale_pcs(tonic, iv))
            fit = 0.0
            diat = 0
            for c in chords:
                inn = len(c["tones"] & sc)
                fit += inn / len(c["tones"])
                diat += c["tones"] <= sc
            fit /= n
            score = fit * pref
            if chords[0]["root"] == tonic:
                score += 0.04
            if chords[-1]["root"] == tonic:
                score += 0.06
            if commonest == tonic:
                score += 0.03
            res.append({"tonic": tonic, "scale": sname, "score": score, "diatonic": diat, "n": n})
    res.sort(key=lambda r: -r["score"])
    return res[:top]


def rank_keys_from_notes(pcs, top=6):
    if not pcs:
        return []
    cnt = Counter(pcs)
    first, commonest = pcs[0], cnt.most_common(1)[0][0]
    used = set(pcs)
    res = []
    for tonic in range(12):
        for sname, (iv, pref) in list(SCALES.items()) + [(k, (v, 0.80)) for k, v in PENTA.items()]:
            sc = set(scale_pcs(tonic, iv))
            if not used <= sc:
                continue
            score = pref - 0.01 * (len(sc) - 5)
            if first == tonic:
                score += 0.05
            if commonest == tonic:
                score += 0.04
            res.append({"tonic": tonic, "scale": sname, "score": score, "diatonic": len(used), "n": len(used)})
    res.sort(key=lambda r: -r["score"])
    return res[:top]


def key_label(k):
    minor = k["scale"].startswith(("menor", "dórico", "frigio", "locrio")) or k["scale"] in ("pentatónica menor", "blues")
    return f"{note_name(k['tonic'], uses_flats(k['tonic'], minor))} {k['scale']}"


def key_notes(k):
    iv = SCALES[k["scale"]][0] if k["scale"] in SCALES else (PENTA | {})[k["scale"]]
    minor = k["scale"].startswith(("menor", "dórico", "frigio", "locrio")) or k["scale"] in ("pentatónica menor", "blues")
    fl = uses_flats(k["tonic"], minor)
    return [note_name(p, fl) for p in scale_pcs(k["tonic"], iv)]


# ---------------------------------------------------------------- números romanos y función
_ROMAN = {0: "I", 1: "bII", 2: "II", 3: "bIII", 4: "III", 5: "IV", 6: "#IV", 7: "V", 8: "bVI", 9: "VI", 10: "bVII", 11: "VII"}
_SUF = {"maj": "", "min": "", "dom7": "7", "maj7": "maj7", "min7": "7", "dim": "°", "dim7": "°7", "hdim": "ø", "sus4": "sus4",
        "sus2": "sus2", "aug": "+", "power": "5", "maj6": "6", "min6": "6", "add9": "add9", "dom9": "9", "min9": "9", "maj9": "maj9"}


def roman(chord, tonic):
    d = (chord["root"] - tonic) % 12
    base = _ROMAN[d]
    if chord["q"] in MINORISH:
        base = base.lower() if not base.startswith(("b", "#")) else base[0] + base[1:].lower()
    r = base + _SUF[chord["q"]]
    if chord["bass"] is not None and chord["bass"] != chord["root"]:
        r += "/" + _ROMAN[(chord["bass"] - tonic) % 12].lower()
    return r


_FUNC_MAJOR = {0: "T", 2: "S", 4: "T", 5: "S", 7: "D", 9: "T", 11: "D"}
_FUNC_MINOR = {0: "T", 2: "S", 3: "T", 5: "S", 7: "D", 8: "S", 10: "D"}
FUNC_NAMES = {"T": "Tónica", "S": "Subdominante", "D": "Dominante", "N": "Color / prestado"}


def analyze_progression(chords, key):
    """key: dict de rank_keys_*. Devuelve filas con acorde, romano, función, diatónico y notas."""
    tonic = key["tonic"]
    sc = set(scale_pcs(tonic, (SCALES.get(key["scale"]) or (PENTA[key["scale"]], 1))[0]))
    minor = key["scale"].startswith(("menor", "dórico", "frigio", "locrio"))
    fl = uses_flats(tonic, minor)
    table = _FUNC_MINOR if minor else _FUNC_MAJOR
    rows = []
    for i, c in enumerate(chords):
        d = (c["root"] - tonic) % 12
        diatonic = c["tones"] <= sc
        rn = roman(c, tonic)
        func = table.get(d, "N") if diatonic else "N"
        note = ""
        if i + 1 < len(chords):
            nxt = chords[i + 1]
            if c["q"] in ("dom7", "dom9", "maj") and not diatonic and nxt["root"] == (c["root"] - 7) % 12:
                note = f"dominante secundaria (V{'7' if c['q'].startswith('dom') else ''}/{roman(nxt, tonic)})"
                func = "D"
        if not diatonic and not note:
            note = "fuera de la tonalidad (préstamo modal o color)"
        rows.append({"chord": c["text"], "roman": rn, "func": func, "diatonic": diatonic, "note": note,
                     "notes": [note_name(p, fl) for p in sorted(c["tones"], key=lambda p: (p - c["root"]) % 12)]})
    return rows


def find_loop(romans, max_len=8):
    """Devuelve el bloque que más se repite (p. ej. ['vi','IV','I','V']) o None."""
    n = len(romans)
    for L in range(1, min(max_len, n // 2) + 1):
        blk = romans[:L]
        if n % L == 0 and all(romans[i] == blk[i % L] for i in range(n)):
            return blk
    return None


_NEXT_MAJOR = {"I": ["IV", "V", "vi", "ii", "iii"], "ii": ["V", "IV", "vii°"], "iii": ["vi", "IV", "ii"],
               "IV": ["V", "I", "ii", "vi"], "V": ["I", "vi", "IV"], "vi": ["IV", "ii", "V", "iii"], "vii°": ["I", "iii"]}
_NEXT_MINOR = {"i": ["bVII", "bVI", "iv", "v", "V", "bIII"], "ii°": ["V", "v"], "bIII": ["bVII", "iv", "bVI"],
               "iv": ["V", "i", "bVII", "v"], "v": ["i", "bVI", "iv"], "V": ["i", "bVI"],
               "bVI": ["bVII", "V", "iv", "bIII"], "bVII": ["i", "bIII", "bVI", "iv"]}
_DIAT_MAJOR = [(0, "maj", "I"), (2, "min", "ii"), (4, "min", "iii"), (5, "maj", "IV"), (7, "maj", "V"), (9, "min", "vi"), (11, "dim", "vii°")]
_DIAT_MINOR = [(0, "min", "i"), (2, "dim", "ii°"), (3, "maj", "bIII"), (5, "min", "iv"), (7, "min", "v"), (7, "maj", "V"),
               (8, "maj", "bVI"), (10, "maj", "bVII")]


def diatonic_chords(tonic, minor):
    fl = uses_flats(tonic, minor)
    out = []
    for d, q, rn in (_DIAT_MINOR if minor else _DIAT_MAJOR):
        out.append({"roman": rn, "name": note_name(tonic + d, fl) + QUAL_SUFFIX[q], "root": (tonic + d) % 12, "q": q})
    return out


def suggest_next(last_roman, tonic, minor):
    tbl = _NEXT_MINOR if minor else _NEXT_MAJOR
    key = re.sub(r"(7|maj7|9|sus4|sus2|add9|5|6)$", "", last_roman)
    wanted = tbl.get(key, [])
    byr = {c["roman"]: c for c in diatonic_chords(tonic, minor)}
    return [(r, byr[r]["name"]) for r in wanted if r in byr]


# ---------------------------------------------------------------- mástil
TUNING = (4, 9, 2, 7, 11, 4)  # E A D G B E (cuerda 6 -> 1)

# Formas abiertas (cuerda 6 -> 1; None = no tocar)
OPEN = {
    "C": [None, 3, 2, 0, 1, 0], "D": [None, None, 0, 2, 3, 2], "E": [0, 2, 2, 1, 0, 0], "G": [3, 2, 0, 0, 0, 3],
    "A": [None, 0, 2, 2, 2, 0], "F": [1, 3, 3, 2, 1, 1],
    "Am": [None, 0, 2, 2, 1, 0], "Dm": [None, None, 0, 2, 3, 1], "Em": [0, 2, 2, 0, 0, 0],
    "C7": [None, 3, 2, 3, 1, 0], "D7": [None, None, 0, 2, 1, 2], "E7": [0, 2, 0, 1, 0, 0], "G7": [3, 2, 0, 0, 0, 1],
    "A7": [None, 0, 2, 0, 2, 0], "B7": [None, 2, 1, 2, 0, 2],
    "Cmaj7": [None, 3, 2, 0, 0, 0], "Dmaj7": [None, None, 0, 2, 2, 2], "Emaj7": [0, 2, 1, 1, 0, 0],
    "Gmaj7": [3, 2, 0, 0, 0, 2], "Amaj7": [None, 0, 2, 1, 2, 0], "Fmaj7": [None, None, 3, 2, 1, 0],
    "Am7": [None, 0, 2, 0, 1, 0], "Dm7": [None, None, 0, 2, 1, 1], "Em7": [0, 2, 0, 0, 0, 0],
    "Asus4": [None, 0, 2, 2, 3, 0], "Dsus4": [None, None, 0, 2, 3, 3], "Esus4": [0, 2, 2, 2, 0, 0],
    "Asus2": [None, 0, 2, 2, 0, 0], "Dsus2": [None, None, 0, 2, 3, 0], "Cadd9": [None, 3, 2, 0, 3, 0],
    "Bm": [None, 2, 4, 4, 3, 2], "F#m": [2, 4, 4, 2, 2, 2],
}
# Formas móviles CAGED: (nombre, tono de la forma abierta, frets relativos al traste p)
_NONE = None
MOVABLE = {
    "maj": [("E", 4, lambda p: [p, p + 2, p + 2, p + 1, p, p]), ("A", 9, lambda p: [_NONE, p, p + 2, p + 2, p + 2, p]),
            ("G", 7, lambda p: [p + 3, p + 2, p, p, p, p + 3]), ("C", 0, lambda p: [_NONE, p + 3, p + 2, p, p + 1, p]),
            ("D", 2, lambda p: [_NONE, _NONE, p, p + 2, p + 3, p + 2])],
    "min": [("Em", 4, lambda p: [p, p + 2, p + 2, p, p, p]), ("Am", 9, lambda p: [_NONE, p, p + 2, p + 2, p + 1, p]),
            ("Dm", 2, lambda p: [_NONE, _NONE, p, p + 2, p + 3, p + 1])],
    "dom7": [("E7", 4, lambda p: [p, p + 2, p, p + 1, p, p]), ("A7", 9, lambda p: [_NONE, p, p + 2, p, p + 2, p]),
             ("D7", 2, lambda p: [_NONE, _NONE, p, p + 2, p + 1, p + 2]), ("C7", 0, lambda p: [_NONE, p + 3, p + 2, p + 3, p + 1, p]),
             ("G7", 7, lambda p: [p + 3, p + 2, p, p, p, p + 1])],
    "min7": [("Em7", 4, lambda p: [p, p + 2, p, p, p, p]), ("Am7", 9, lambda p: [_NONE, p, p + 2, p, p + 1, p]),
             ("Dm7", 2, lambda p: [_NONE, _NONE, p, p + 2, p + 1, p + 1])],
    "maj7": [("Emaj7", 4, lambda p: [p, p + 2, p + 1, p + 1, p, p]), ("Amaj7", 9, lambda p: [_NONE, p, p + 2, p + 1, p + 2, p]),
             ("Dmaj7", 2, lambda p: [_NONE, _NONE, p, p + 2, p + 2, p + 2]), ("Cmaj7", 0, lambda p: [_NONE, p + 3, p + 2, p, p, p]),
             ("Gmaj7", 7, lambda p: [p + 3, p + 2, p, p, p, p + 2])],
}
_FALLBACK = {"dim": "min", "dim7": "min", "hdim": "min", "min6": "min", "min9": "min7", "sus4": "maj", "sus2": "maj", "aug": "maj",
             "power": "maj", "maj6": "maj", "add9": "maj", "dom9": "dom7", "maj9": "maj7"}


def frets_notes(frets):
    return [(TUNING[i] + f) % 12 for i, f in enumerate(frets) if f is not None]


def chord_voicings(chord, max_fret=14):
    """Lista de posturas: {'name','frets','base','kind'} (kind: 'abierta' o 'CAGED'). Incluye aviso si se simplificó."""
    q = chord["q"]
    fam = q if q in MOVABLE else _FALLBACK.get(q, "maj")
    simplified = fam != q
    root = chord["root"]
    res = []
    name = note_name(root) + QUAL_SUFFIX[q]
    flat_name = note_name(root, True) + QUAL_SUFFIX[q]
    for nm in (name, flat_name):
        if nm in OPEN and not simplified:
            res.append({"name": f"{nm} abierta", "frets": list(OPEN[nm]), "base": 1, "kind": "abierta", "simplified": False})
            break
    for sname, srt, fn in MOVABLE[fam]:
        p = (root - srt) % 12
        if p == 0 and res and res[0]["kind"] == "abierta":
            continue
        frets = fn(p)
        if max(f for f in frets if f is not None) > max_fret:
            continue
        pos = [f for f in frets if f]
        base = min(pos) if pos else 1
        res.append({"name": f"forma {sname.rstrip('m7ajd')[:1] or sname[0]}" if False else f"forma {sname[0]}", "frets": frets,
                    "base": 1 if base <= 4 and max(f for f in frets if f is not None) <= 5 else base,
                    "kind": "CAGED" if p else "abierta", "simplified": simplified, "pos": p})
    res.sort(key=lambda v: (v.get("pos", 0) if v["kind"] == "CAGED" else -1))
    return res


def capo_suggestions(chords, max_capo=9):
    """Cejilla k: toca las formas (acorde - k). Puntúa cuántos acordes salen con forma abierta."""
    out = []
    for k in range(0, max_capo + 1):
        names, opened = [], 0
        for c in chords:
            shape_root = (c["root"] - k) % 12
            q = c["q"] if c["q"] in ("maj", "min", "dom7", "maj7", "min7", "sus4", "sus2", "add9") else _FALLBACK.get(c["q"], "maj")
            nm = None
            for fl in (False, True):
                cand = note_name(shape_root, fl) + QUAL_SUFFIX[q]
                if cand in OPEN:
                    nm = cand
                    break
            if nm:
                opened += 1
                names.append(nm)
            else:
                names.append(note_name(shape_root, shape_root in (1, 3, 6, 8, 10)) + QUAL_SUFFIX[q] + "*")
        out.append({"capo": k, "open": opened, "total": len(chords), "shapes": names})
    out.sort(key=lambda r: (-r["open"], r["capo"]))
    return out


def extract_chords_from_sheet(text, limit=64):
    """Acordes de una hoja de acordes/tab: solo líneas donde casi todo son acordes (evita confundir letras con acordes)."""
    out = []
    for line in text.splitlines():
        toks = [t for t in re.split(r"[\s|,;]+", line.strip()) if t and t not in "-–—"]
        if not toks or len(toks) > 24:
            continue
        parsed = [parse_chord(t) for t in toks]
        good = [c for c in parsed if c]
        if len(good) / len(toks) < 0.75:
            continue
        # una sola palabra tipo "A" o "Em" suelta no cuenta como línea de acordes salvo que sea corta y única
        if len(toks) == 1 and not re.match(r"^[A-G][#b]?(m|maj7|7|m7|sus4|sus2|dim|aug|add9)?$", toks[0]):
            continue
        for c in good:
            if not out or out[-1]["text"] != c["text"]:
                out.append(c)
        if len(out) >= limit:
            break
    return out[:limit]


# ---------------------------------------------------------------- pruebas
def run_tests():
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)
    c = lambda s: parse_chord(s)
    ok(c("Am7")["q"] == "min7" and c("Am7")["root"] == 9, "Am7")
    ok(c("Bb")["root"] == 10 and c("F#m")["root"] == 6 and c("F#m")["q"] == "min", "Bb/F#m")
    ok(c("C/G")["bass"] == 7, "C/G")
    ok(c("Dsus4")["q"] == "sus4" and c("Cmaj7")["q"] == "maj7" and c("G7")["q"] == "dom7", "calidades")
    ok(c("Ebmaj7")["root"] == 3, "Ebmaj7")
    ok(parse_chord("xyz") is None, "inválido")
    # Am F C G -> do mayor o la menor (ambigua), 4/4 diatónicos
    ch, _ = parse_chords("Am F C G")
    r = rank_keys_from_chords(ch)
    top2 = {(k["tonic"], k["scale"]) for k in r[:2]}
    ok((0, "mayor (jónico)") in top2 and (9, "menor natural (eólico)") in top2, f"Am F C G -> {top2}")
    rows = analyze_progression(ch, {"tonic": 0, "scale": "mayor (jónico)"})
    ok([x["roman"] for x in rows] == ["vi", "IV", "I", "V"], [x["roman"] for x in rows])
    ok(all(x["diatonic"] for x in rows), "diatónicos")
    # G D Em C -> sol mayor (I V vi IV)
    ch, _ = parse_chords("G D Em C")
    k = rank_keys_from_chords(ch)[0]
    ok(k["tonic"] == 7 and k["scale"].startswith("mayor"), f"G D Em C -> {key_label(k)}")
    ok([x["roman"] for x in analyze_progression(ch, k)] == ["I", "V", "vi", "IV"], "romanos I V vi IV")
    # Dominante secundaria: C A7 Dm G7 C en do mayor
    ch, _ = parse_chords("C A7 Dm G7 C")
    k = rank_keys_from_chords(ch)[0]
    rows = analyze_progression(ch, k)
    ok(k["tonic"] == 0, f"C A7 Dm G7 C -> {key_label(k)}")
    ok("secundaria" in rows[1]["note"] and rows[1]["roman"] == "VI7", rows[1])
    # Creep: G B C Cm -> sol mayor, B (III) y Cm (iv) no diatónicos
    ch, _ = parse_chords("G B C Cm")
    k = rank_keys_from_chords(ch)[0]
    rows = analyze_progression(ch, k)
    ok(k["tonic"] == 7 and not rows[1]["diatonic"] and not rows[3]["diatonic"], f"Creep {key_label(k)}")
    ok(rows[3]["roman"] == "iv", rows[3]["roman"])
    # Notas: A C E G -> pentatónica menor de La / do mayor etc.
    pcs, _ = parse_notes("A C D E G")
    ks = rank_keys_from_notes(pcs)
    ok(any(x["tonic"] == 9 and x["scale"] in ("pentatónica menor", "menor natural (eólico)") for x in ks[:3]), "notas A C D E G")
    # bucle
    ok(find_loop(["vi", "IV", "I", "V", "vi", "IV", "I", "V"]) == ["vi", "IV", "I", "V"], "bucle")
    # voicings: cada forma debe contener la raíz y solo notas del acorde
    bad = 0
    for root in range(12):
        for q in ("maj", "min", "dom7", "min7", "maj7"):
            chd = {"root": root, "q": q, "bass": None, "tones": {(root + i) % 12 for i in QUAL_TONES[q]}, "text": ""}
            vs = chord_voicings(chd)
            ok(len(vs) > 0, f"sin posturas {root}{q}")
            for v in vs:
                ns = set(frets_notes(v["frets"]))
                if not ns <= chd["tones"] or root not in ns:
                    bad += 1
                    fails.append(f"postura incorrecta {note_name(root)}{QUAL_SUFFIX[q]} {v['name']} {v['frets']} -> {sorted(ns)}")
    for nm, fr in OPEN.items():
        m = parse_chord(nm)
        if not set(frets_notes(fr)) <= m["tones"] or m["root"] not in frets_notes(fr):
            fails.append(f"abierta incorrecta {nm}")
    # cejilla: Bm F#m G A  -> capo 2 da Am Em F G? (no); comprobar que Bb F Gm Eb sugiere cejilla
    ch, _ = parse_chords("Bb F Gm Eb")
    cs = capo_suggestions(ch)
    ok(cs[0]["open"] >= 3, f"capo {cs[0]}")
    sheet = "Intro\n  Am       F\nHay una casa vieja que se cae\n  C        G\nAm F C G\n"
    got = [x["text"] for x in extract_chords_from_sheet(sheet)]
    ok(got[:4] == ["Am", "F", "C", "G"], f"hoja {got}")
    return fails


if __name__ == "__main__":
    f = run_tests()
    print("FALLOS:" if f else "TODAS LAS PRUEBAS OK")
    for x in f:
        print(" -", x)
