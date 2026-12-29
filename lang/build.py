"""Genera rockola_lang.py a partir de lang/*.txt (índice|traducción). Uso: python3 lang/build.py
Para un texto nuevo: añade la frase en español a src.json y una línea con su índice en cada .txt."""
import json, os, re
D = os.path.dirname(os.path.abspath(__file__))
src = json.load(open(os.path.join(D, "src.json"), encoding="utf-8"))

def load(name):
    out = {}
    for ln in open(os.path.join(D, name), encoding="utf-8").read().splitlines():
        if "|" in ln:
            i, v = ln.split("|", 1)
            out[int(i)] = v.replace("\\n", "\n")
    return out

tables = {"en": load("en_new.txt"), "de": load("de.txt"), "fr": load("fr.txt"), "ja": load("ja.txt"), "pt": load("pt.txt")}
bad = []
with open(os.path.join(D, "..", "rockola_lang.py"), "w", encoding="utf-8") as f:
    f.write('"""Generado por lang/build.py: no editar a mano. {español: traducción} por idioma."""\n')
    for lg, tb in tables.items():
        d = {src[i]: v for i, v in sorted(tb.items())}
        bad += [(lg, k[:50]) for k, v in d.items() if k.count("{}") != v.count("{}")]
        f.write(f"{lg.upper()} = {d!r}\n")
        print(lg, len(d), "faltan", 0 if lg == "en" else len(src) - len(d))
print("marcadores distintos:", bad)
