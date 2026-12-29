#!/usr/bin/env python3
"""Construye Rockola para distribución, limpio de datos personales.

Uso:
  python3 build_release.py             # compila en dist_release/Rockola.app
  python3 build_release.py --install   # además reemplaza /Applications/Rockola.app
  python3 build_release.py --dry-run   # solo prepara y audita, sin compilar
  python3 build_release.py --nuitka    # (opcional) compila con Nuitka: ver nuitka_config.md

Qué hace: 1) copia SOLO el código y los iconos a build_stage/ (nunca .db, cachés, .bak ni respaldos);
2) escribe build_info.json (etapa, fecha, versión); 3) audita rutas absolutas de tu Mac en el código;
4) compila con PyInstaller; 5) audita el .app resultante y firma ad-hoc.
"""
import os
import sys
import json
import shutil
import argparse
import datetime
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGE_DIR = ROOT / "build_stage"
OUT_DIR = ROOT / "dist_release"
SPEC = "Audiophile Master.spec"
BUNDLE_ID = "app.bainoslp.rockola"
INCLUDE = ["player_app.py", "showcase_art.py", "harmony_theory.py", "rockola_paths.py",
           "rockola_notice.py", "rockola_update.py", "rockola_i18n.py", "rockola_lang.py", "rockola_icons.py", "rockola_a11y.py", "rockola_mini_art.py", "rockola_panels.py", "requirements.txt", "RockolaIcon.icns", SPEC]
FORBIDDEN_SUFFIX = (".db", ".db-wal", ".db-shm", ".sqlite", ".bak", ".tar.gz")
FORBIDDEN_NAMES = {"covers_cache", "art_cache", "backups", ".license", "MIGRADO.txt", "library_v2.db", "library.db"}
PERSONAL = [str(Path.home())]


def run(cmd, **kw):
    print("  $", " ".join(map(str, cmd)))
    subprocess.run(cmd, check=True, **kw)


def audit_tree(base: Path, text_scan=True):
    bad = []
    for p in base.rglob("*"):
        if p.name in FORBIDDEN_NAMES or p.name.endswith(FORBIDDEN_SUFFIX) or ".bak" in p.name:
            bad.append(f"archivo/carpeta prohibido: {p.relative_to(base)}")
        elif text_scan and p.is_file() and p.suffix in (".py", ".json", ".txt", ".plist", ".spec", ".md"):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for pers in PERSONAL:
                if pers in txt:
                    bad.append(f"ruta personal '{pers}' en {p.relative_to(base)}")
                    break
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["BETA", "PRODUCTION"])   # sin efecto
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--nuitka", action="store_true")
    a = ap.parse_args()

    sys.path.insert(0, str(ROOT))
    import rockola_update
    print(f"== Rockola {rockola_update.APP_VERSION} · {a.stage or ''}")
    run([sys.executable, "-m", "py_compile", "player_app.py"], cwd=ROOT)
    for mod in ("rockola_update",):
        run([sys.executable, f"{mod}.py"], cwd=ROOT)

    if STAGE_DIR.exists():
        shutil.rmtree(STAGE_DIR)
    STAGE_DIR.mkdir()
    for f in INCLUDE:
        shutil.copy2(ROOT / f, STAGE_DIR / f)
    (STAGE_DIR / "build_info.json").write_text(json.dumps(
        {**({"stage": a.stage} if a.stage else {}), "build_date": datetime.date.today().isoformat(), "version": rockola_update.APP_VERSION}), encoding="utf-8")

    bad = audit_tree(STAGE_DIR)
    if bad:
        print("✗ La carpeta de compilación NO está limpia:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print("✓ Carpeta de compilación limpia (sin BD, cachés, .bak ni rutas personales).")
    if a.dry_run:
        print("Dry-run terminado: build_stage/ listo, nada compilado.")
        return

    if a.nuitka:
        run([sys.executable, "-m", "nuitka", "--standalone", "--macos-create-app-bundle", "--enable-plugin=tk-inter",
             "--macos-app-name=Rockola", "--macos-app-icon=RockolaIcon.icns", f"--macos-signed-app-name={BUNDLE_ID}",
             "--include-data-files=build_info.json=build_info.json", "--output-dir=" + str(OUT_DIR / "nuitka"), "player_app.py"], cwd=STAGE_DIR)
        print("Nuitka terminado: revisa dist_release/nuitka (ver nuitka_config.md para pendientes).")
        return

    OUT_DIR.mkdir(exist_ok=True)
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", str(OUT_DIR),
         "--workpath", str(STAGE_DIR / "_work"), SPEC], cwd=STAGE_DIR)
    app = OUT_DIR / "Rockola.app"
    run(["codesign", "--force", "--deep", "-s", "-", "-i", BUNDLE_ID, str(app)])
    bad = audit_tree(app, text_scan=False)
    if bad:
        print("✗ El .app contiene datos prohibidos:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print(f"✓ {app} listo y limpio.")
    if a.install:
        dest = Path("/Applications/Rockola.app")
        if dest.exists():
            shutil.rmtree(dest)
        run(["ditto", str(app), str(dest)])
        print("✓ Instalada en /Applications/Rockola.app (tus datos en ~/Library/Application Support/Rockola no se tocan).")


if __name__ == "__main__":
    main()
