"""Rutas seguras de Rockola (PathManager).

Todo dato dinámico (BD SQLite, carátulas, caché de arte, registros, licencia) vive en la carpeta
estándar del sistema, nunca dentro del paquete .app ni junto al código:
  macOS:   ~/Library/Application Support/Rockola/
  Windows: %APPDATA%\\Rockola\\
  Linux:   ~/.local/share/Rockola/
La migración desde carpetas antiguas COPIA (nunca mueve ni borra) y solo si la nueva no tiene biblioteca.
"""
import os
import sys
import shutil
import sqlite3
import datetime
from pathlib import Path

APP_NAME = "Rockola"
DB_NAME = "library_v2.db"
LEGACY_APP_DIRS = ["AudiophileMaster"]       # nombre anterior de la carpeta de datos (se deja intacta como respaldo)


def _system_data_root() -> Path:
    if os.environ.get("ROCKOLA_DATA_DIR"):     # pruebas / instalaciones portátiles
        return Path(os.environ["ROCKOLA_DATA_DIR"]).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / APP_NAME
    return Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / APP_NAME


def _track_count(db: Path) -> int:
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=3)
        try:
            return int(con.execute("SELECT COUNT(*) FROM tracks").fetchone()[0])
        finally:
            con.close()
    except Exception:
        return -1


class PathManager:
    def __init__(self, dev_dir=None):
        self.root = _system_data_root()
        self.dev_dir = Path(dev_dir) if dev_dir else None
        self.db_path = self.root / DB_NAME
        self.covers_dir = self.root / "covers_cache"
        self.art_cache_dir = self.root / "art_cache"
        self.logs_dir = self.root / "logs"
        self.license_file = self.root / ".license"
        self.migration_note = None            # texto para consola/UI si hubo migración

    def ensure(self):
        for d in (self.root, self.covers_dir, self.art_cache_dir, self.logs_dir):
            d.mkdir(parents=True, exist_ok=True)
        return self

    def _candidates(self):
        out = []
        for name in LEGACY_APP_DIRS:
            out.append(_system_data_root().parent / name)
        if self.dev_dir:
            out.append(self.dev_dir)
        return [c for c in out if (c / DB_NAME).exists() and c.resolve() != self.root.resolve()]

    def migrate(self):
        """Copia la biblioteca antigua a la carpeta nueva (solo si la nueva aún no tiene BD). No borra nada."""
        self.ensure()
        if self.db_path.exists():
            return None
        cands = self._candidates()
        if not cands:
            return None
        counts = [(_track_count(c / DB_NAME), c) for c in cands]
        counts.sort(key=lambda t: t[0], reverse=True)   # la biblioteca con más pistas es la real
        n, src = counts[0]
        # copia coherente de la BD (respeta WAL) con la API de respaldo de SQLite
        s = sqlite3.connect(f"file:{src / DB_NAME}?mode=ro", uri=True, timeout=5)
        d = sqlite3.connect(str(self.db_path))
        try:
            s.backup(d)
        finally:
            d.close(); s.close()
        for sub in ("covers_cache", "art_cache"):
            if (src / sub).is_dir():
                shutil.copytree(src / sub, self.root / sub, dirs_exist_ok=True)
        lines = [f"Migración {datetime.datetime.now():%Y-%m-%d %H:%M}",
                 f"Origen elegido: {src} ({n} pistas). El original NO se ha modificado ni borrado."]
        for c, p in counts[1:]:
            lines.append(f"Otra biblioteca encontrada (no copiada): {p} ({c} pistas)")
        (self.root / "MIGRADO.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.migration_note = "[Rockola] " + lines[1]
        print(self.migration_note)
        return src


_PM = None


def get_paths(dev_dir=None) -> PathManager:
    """Instancia única: crea las carpetas y copia la biblioteca antigua si hace falta. Un fallo nunca impide abrir la app."""
    global _PM
    if _PM is None:
        _PM = PathManager(dev_dir)
        try:
            _PM.migrate()
        except Exception as e:
            _PM.ensure()
            print(f"[Rockola] Aviso: no se pudo migrar la biblioteca antigua ({e}). Los datos originales siguen intactos.")
    return _PM
