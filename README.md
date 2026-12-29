# Rockola

Reproductor de música para Mac pensado para audiófilos: reproducción gapless, ecualizador y EQ paramétrico, vúmetros, forma de onda, afinador, metrónomo, letras sincronizadas y más. Gratuito y de código abierto.

## Requisitos
- macOS, Python 3.12 o superior con Tk
- `brew install rubberband` (tempo y tono)
- `pip3 install -r requirements.txt`

## Ejecutar
```bash
python3 player_app.py
```
Los datos (biblioteca, carátulas) se guardan en `~/Library/Application Support/Rockola/`.

## Empaquetar (desarrolladores)
```bash
python3 build_release.py --install
```

## Licencia
Rockola es software libre bajo la **GNU General Public License v3.0 o posterior** (GPL-3.0-or-later). Consulta [LICENSE](LICENSE) y [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
Tu música y las carátulas de tu biblioteca no forman parte del proyecto ni se distribuyen con él.
