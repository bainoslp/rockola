# Compilar Rockola con Nuitka (opcional, endurece la copia del código)

Nuitka convierte el Python a C y genera un binario nativo: el código fuente no queda en el `.app` como `.pyc`.
**No es obligatorio para publicar**; PyInstaller sigue siendo la vía por defecto (`python3 build_release.py`).

## Preparación
```bash
pip install nuitka ordered-set zstandard
xcode-select --install        # compilador de Apple
```

## Compilación recomendada (macOS)
```bash
python3 build_release.py --nuitka
```
Equivale a, dentro de `build_stage/`:
```bash
python3 -m nuitka --standalone --macos-create-app-bundle --enable-plugin=tk-inter \
  --macos-app-name=Rockola --macos-app-icon=RockolaIcon.icns \
  --include-data-files=build_info.json=build_info.json \
  --include-package-data=customtkinter --include-package=sounddevice --include-package=imageio_ffmpeg \
  --nofollow-import-to=pytest --output-dir=dist_release/nuitka player_app.py
```

## Pendientes antes de usarlo en serio
- Añadir `librubberband.3.dylib` (tempo/tono) con `--include-data-files` / `--macos-...`; el .spec de PyInstaller ya lo hace.
- Firmar: `codesign --force --deep -s - -i app.bainoslp.rockola dist_release/nuitka/player_app.app`.
- Probar: EQ, tempo/tono, Hog Mode, teclas multimedia (pyobjc) y activar una licencia de prueba.
- Para distribución pública sin avisos de Gatekeeper hace falta Developer ID + notarización (cuenta Apple de pago).

## Assets
Rockola es una app de escritorio CustomTkinter: no hay HTML/JS/CSS que minificar. Los únicos assets son iconos `.icns`.

## Qué NO protege esto
Es una dificultad extra contra la copia casual. Un atacante decidido puede saltarse cualquier comprobación local de licencia.
