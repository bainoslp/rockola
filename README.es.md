# Rockola

[English](README.md) · **Español**

Reproductor de música para Mac pensado para audiófilos y músicos: reproducción gapless, ecualizador y EQ paramétrico, vúmetros, forma de onda, afinador, metrónomo, letras sincronizadas y más. Gratuito y de código abierto. Disponible en español, inglés, alemán, francés, japonés y portugués.

![Rockola, ventana principal](docs/principal.png)

## Descargar
Baja la última versión desde [Releases](https://github.com/bainoslp/rockola/releases/latest). La app no está firmada por Apple: la primera vez, clic derecho > **Abrir**.

## Apoyo
Rockola es gratis. Si te gusta, puedes [apoyar su desarrollo en Ko-fi](https://ko-fi.com/bainoslp).

## Requisitos (para ejecutar desde el código)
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

## Desarrollo
Rockola fue escrita con la asistencia de IA (Claude, de Anthropic); el autor dirige las decisiones de diseño y producto.

## Licencia
Rockola es software libre bajo la **GNU General Public License v3.0 o posterior** (GPL-3.0-or-later). Consulta [LICENSE](LICENSE) y [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
Tu música y las carátulas de tu biblioteca no forman parte del proyecto ni se distribuyen con él.
