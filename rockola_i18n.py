"""Rockola — textos en es / en / de / fr / ja / pt sin engordar player_app.py.
Las traducciones nuevas están en rockola_lang.py (generado desde lang/*.txt).

Uso:
  I18N.init(guardado, guardar_fn)   # una vez, antes de crear la interfaz
  t("clave", **fmt)                 # textos con clave (licencia, actualización, menú de idioma…)
  tr("Texto en español")            # traduce un literal conocido (identidad si no está o si el idioma es es)
  install()                         # con idioma «en», traduce al vuelo los textos de CTk / tk.Menu /
                                    # ttk.Treeview.heading / messagebox, sin tocar el código de cada widget.
Con idioma «es» no se parchea nada: el comportamiento es idéntico al anterior.
El idioma solo se lee al arrancar: cambiarlo guarda la preferencia y pide reiniciar.
"""
import locale
import re
import subprocess

import rockola_lang as L

LANGS = {"es": "ES · Español", "en": "EN · English", "de": "DE · Deutsch", "fr": "FR · Français", "ja": "JA · 日本語", "pt": "PT · Português"}
_lang = "es"
_save = None

# ---- Textos con clave -----------------------------------------------------
KEYS = {
    "es": {
        "lic.pro": "Rockola Pro",
        "lic.feature": "«{name}» es una función Pro.",
        "lic.unlock_all": "Desbloquea todas las funciones.",
        "lic.beta_expired": "La beta ha caducado. Activa Pro para seguir usando estas funciones.",
        "lic.one_time": "Pago único. Se activa una vez y después funciona sin conexión.",
        "lic.key_ph": "Clave de licencia",
        "lic.activate": "Activar",
        "lic.buy": "Comprar Pro",
        "lic.later": "Ahora no",
        "lic.checking": "Comprobando…",
        "upd.new": "Nueva versión disponible ({version})",
        "upd.download": "Descargar",
        "badge.alpha": "ALPHA · DESARROLLO",
        "badge.alpha_tip": "Etapa Alpha: todo desbloqueado para desarrollo",
        "badge.beta": "★ BETA GRATUITA · {days} días",
        "badge.beta_tip": "Beta: funciones Pro gratis hasta que caduque",
        "badge.pro_tip": "Rockola Pro activado",
        "badge.beta_exp": "⏳ BETA CADUCADA · Desbloquear Pro",
        "badge.free": "🔒 FREE · Desbloquear Pro",
        "badge.free_tip": "Versión gratuita: clic para ver Rockola Pro",
        "title.alpha": "Alpha", "title.beta": "Beta Gratuita", "title.pro": "Pro",
        "title.beta_exp": "Beta caducada", "title.free": "Free",
        "menu.lang": "Idioma  (ES / EN)",
        "lang.restart_title": "Idioma",
        "lang.restart_msg": "Idioma guardado: Español.\n\nRockola debe reiniciarse para aplicarlo. ¿Reiniciar ahora?",
        "lang.tip": "Cambiar idioma de la interfaz",
    },
    "en": {
        "lic.pro": "Rockola Pro",
        "lic.feature": "“{name}” is a Pro feature.",
        "lic.unlock_all": "Unlock every feature.",
        "lic.beta_expired": "The beta has expired. Activate Pro to keep using these features.",
        "lic.one_time": "One-time payment. Activate once, then works offline.",
        "lic.key_ph": "License key",
        "lic.activate": "Activate",
        "lic.buy": "Buy Pro",
        "lic.later": "Not now",
        "lic.checking": "Checking…",
        "upd.new": "New version available ({version})",
        "upd.download": "Download",
        "badge.alpha": "ALPHA · DEV",
        "badge.alpha_tip": "Alpha stage: everything unlocked for development",
        "badge.beta": "★ FREE BETA · {days} days",
        "badge.beta_tip": "Beta: Pro features free until it expires",
        "badge.pro_tip": "Rockola Pro activated",
        "badge.beta_exp": "⏳ BETA EXPIRED · Unlock Pro",
        "badge.free": "🔒 FREE · Unlock Pro",
        "badge.free_tip": "Free version: click to see Rockola Pro",
        "title.alpha": "Alpha", "title.beta": "Free Beta", "title.pro": "Pro",
        "title.beta_exp": "Beta expired", "title.free": "Free",
        "menu.lang": "Language  (ES / EN)",
        "lang.restart_title": "Language",
        "lang.restart_msg": "Language saved: English.\n\nRockola must restart to apply it. Restart now?",
        "lang.tip": "Change interface language",
    },
}

# ---- Literales en español → inglés (largo visual parecido) -------------------
EN = {
    "Ocultar letra": "Hide lyrics", "Mostrar letra": "Show lyrics", "Sin resultados": "No results",
    "La lista está vacía": "The queue is empty", "✕ Quitar de la lista": "✕ Remove from queue", "+ Añadir a la lista": "+ Add to queue",
    "Texto más grande (⌘+)": "Larger text (⌘+)",
    "Texto más pequeño (⌘−)": "Smaller text (⌘−)",
    "Barra de tiempo": "Time bar",
    "Línea": "Line",
    "Barra como línea": "Show bar as a line",
    "Barra como onda": "Show bar as waveform",
    "Onda de la canción o una línea sutil. Las columnas del espectro se ven siempre.": "Song waveform or a subtle line. The spectrum columns are always shown.",
    "Descargando imágenes…": "Downloading images…",
    "＋ Guardar A-B actual": "＋ Save current A-B",
    "✕ Borrar bucles de la pista": "✕ Delete this track's loops",
    "álbumes": "albums",
    "Edición": "Edition",
    "Info": "Info",
    "🎞 Estilo ▾": "🎞 Style ▾",
    "📶 Vúmetros ▾": "📶 VU meters ▾",
    "Crossfeed (auriculares)": "Crossfeed (headphones)",
    "ReplayGain (cicla pista / álbum)": "ReplayGain (cycles track / album)",
    "Modo exclusivo (Hog Mode)": "Exclusive mode (Hog Mode)",
    "DSP y sonido": "DSP & sound",
    "Visualización": "Visuals",
    "Músicos": "Musicians",
    "Online e IA": "Online & AI",
    "Exportar": "Export",
    "Motor Bit-Perfect": "Bit-Perfect engine",
    "Salida sin DSP ni cambios de volumen cuando todo está en plano.": "Output with no DSP or volume changes when everything is flat.",
    "Presets y ajuste fino por banda; 'Plano' mantiene el sonido original.": "Presets and per-band adjustment; 'Flat' keeps the original sound.",
    "Convolución (corrección de sala)": "Convolution (room correction)",
    "Aplica un filtro de respuesta al impulso (WAV de REW/Dirac). Apagado por defecto; elegir otra vez para desactivar.": "Applies an impulse response filter (REW/Dirac WAV). Off by default; pick it again to disable.",
    "EQ paramétrico": "Parametric EQ",
    "6 bandas con tipo, frecuencia, ganancia y Q libres (pico y shelves), en cascada con el EQ de 10 bandas.": "6 bands with free type, frequency, gain and Q (peak and shelves), in series with the 10-band EQ.",
    "📊 VU XL": "📊 VU XL",
    "Vúmetro analógico gigante en ventana propia.": "Giant analog VU meter in its own window.",
    "Carátulas": "Covers",
    "Busca las carátulas que faltan en iTunes y en la carpeta del álbum.": "Finds missing covers on iTunes and in the album folder.",
    "MusicBrainz": "MusicBrainz",
    "Consulta (solo lectura, bajo demanda) sello, fechas, país y otras ediciones del álbum seleccionado. No modifica nada.": "Looks up (read only, on demand) label, dates, country and other editions of the selected album. Changes nothing.",
    "Analiza el espectro de la pista actual y avisa si parece un CD reescalado o con pérdida.": "Analyzes the current track's spectrum and warns if it looks like an upsampled CD or lossy source.",
    "Cambia el tempo sin alterar el tono (y al revés) con Rubberband, más modo práctica con bucle A-B. Apagado por defecto: no afecta al bit-perfect.": "Changes tempo without changing pitch (and vice versa) with Rubberband, plus practice mode with A-B loop. Off by default: bit-perfect is unaffected.",
    "Ventana con la onda ampliada que sigue al cursor (4–120 s), clic para saltar y muestra el bucle A-B.": "Zoomed waveform window that follows playback (4–120 s), click to seek, shows the A-B loop.",
    "Metrónomo y cuenta atrás": "Metronome and count-in",
    "Click con el BPM de la pista (o tap), compás 2/3/4/6 y cuenta de 4 antes de reproducir desde A.": "Click at the track's BPM (or tap), 2/3/4/6 time and a 4-count before playing from A.",
    "Exportar bucle A-B": "Export A-B loop",
    "Guarda el tramo A-B (con el tempo/tono activos) en un WAV nuevo de 24 bits; no modifica el original.": "Saves the A-B section (with active tempo/pitch) to a new 24-bit WAV; the original is untouched.",
    "Estima el tempo y la tonalidad de la pista sonando o seleccionada (análisis local, sin conexión).": "Estimates tempo and key of the playing or selected track (local, offline).",
    "Constructor armónico": "Harmony builder",
    "Escribe (o toma de la pestaña Tabs) los acordes o notas del archivo y construye la tonalidad, la escala, la progresión en números romanos, los siguientes acordes habituales, la cejilla y los diagramas de mástil (abiertos y CAGED).": "Type (or take from the Tabs tab) the chords or notes and get key, scale, Roman numeral progression, likely next chords, capo and fretboard diagrams (open and CAGED).",
    "Afinador cromático con micrófono o entrada de línea: nota, cents, A4 ajustable y presets de guitarra, bajo y ukelele.": "Chromatic tuner via mic or line input: note, cents, adjustable A4 and guitar, bass and ukulele presets.",
    "Todos": "All",
    "★ Favoritos": "★ Favorites",
    "Artista (Agrupado)": "Artist (grouped)",
    "Artista (A-Z)": "Artist (A-Z)",
    "Álbum (A-Z)": "Album (A-Z)",
    "Año (Recientes)": "Year (newest)",
    "Lista": "List",
    "Lista compacta": "Compact list",
    "Lista detallada": "Detailed list",
    "Cuadrícula": "Grid",
    "Normal": "Normal",
    "Grande": "Large",
    "Enorme": "Huge",
    "Vinilo": "Vinyl",
    "Carátula": "Cover",
    "Cassette": "Cassette",
    "Aguja": "Needle",
    "Columnas": "Columns",
    "Onda": "Waveform",
    "Visualizador": "Visualizer",
    "Español": "Spanish",
    "Inglés": "English",
    "Columnas de espectro u onda de la canción en la barra de abajo.": "Spectrum columns or song waveform in the bottom bar.",
    "⟲ Repetir tramo": "⟲ Loop section",
    "✕ Quitar tramo": "✕ Clear loop",
    "Cancelar": "Cancel",
    "Arrastra sobre la barra para elegir el tramo": "Drag on the bar to choose the section",
    "Pulsa y arrastra sobre la barra de progreso. Los bordes se pueden mover.": "Press, then drag on the progress bar. The edges can be moved.",
    "⟲  Elegir tramo arrastrando": "⟲  Choose section by dragging",
    "Elegir tramo arrastrando": "Choose section by dragging",
    "Ver como columnas": "Show as columns",
    "Ver como onda": "Show as waveform",
    "Bucles…": "Loops…",
    "Cambia los colores y la textura de toda la app.": "Changes the colours and texture of the whole app.",
    "Agranda el disco y la barra de reproducción.": "Makes the disc and player bar bigger.",
    "Cómo se dibuja lo que suena: vinilo, carátula fija o cassette.": "How the playing track is drawn: vinyl, still cover or cassette.",
    "Medidores de nivel con aguja o con barras LED.": "Level meters with a needle or LED bars.",
    "Cómo se muestra la biblioteca: lista, compacta, detallada o cuadrícula.": "How the library is shown: list, compact, detailed or grid.",
    "Elige los botones que aparecen bajo lo que suena.": "Choose the buttons shown under the playing track.",
    "Mezcla un poco los canales para escuchar con auriculares. Altera la señal.": "Blends channels slightly for headphones. Alters the signal.",
    "Iguala el volumen entre pistas o entre álbumes. Altera la señal.": "Evens out volume between tracks or albums. Alters the signal.",
    "Ruido mínimo que evita distorsión cuando el volumen o el DSP cambian la señal.": "Tiny noise that avoids distortion when volume or DSP change the signal.",
    "Reserva la salida de audio solo para Rockola.": "Reserves the audio output for Rockola only.",
    "Elige la carpeta donde está tu música.": "Choose the folder that holds your music.",
    "Busca archivos nuevos o modificados.": "Looks for new or changed files.",
    "Vuelve a leer todos los archivos. Tarda más.": "Reads every file again. Takes longer.",
    "Busca carátula para los álbumes que no tienen.": "Finds covers for albums without one.",
    "Revisa la carpeta cada 10 minutos y añade lo nuevo.": "Checks the folder every 10 minutes and adds what is new.",
    "Elige el proveedor de IA y guarda tu clave en el Llavero.": "Pick the AI provider and store your key in Keychain.",
    "Idioma al que se traducen las letras.": "Language lyrics are translated into.",
    "Muestra la traducción bajo cada frase. Envía la letra a un servicio en internet.": "Shows the translation under each line. Sends lyrics to an online service.",
    "Idioma de la interfaz. Se aplica al reiniciar.": "Interface language. Applies after restart.",
    "Ver o activar tu licencia.": "View or activate your license.",
    "Ecualizadores, corrección de sala, vúmetros y ruta de la señal.": "Equalizers, room correction, VU meters and signal path.",
    "Afinador, metrónomo, acordes, tempo y bucles.": "Tuner, metronome, chords, tempo and loops.",
    "Comprobar la calidad del audio y consultar datos de la edición.": "Check audio quality and look up release data.",
    "Explica qué hace cada herramienta.": "Explains what each tool does.",
    "Ajusta graves, medios y agudos.": "Adjust bass, mids and treble.",
    "6 bandas con frecuencia, ganancia y ancho libres.": "6 bands with free frequency, gain and width.",
    "Carga un filtro de sala (WAV). Elígelo otra vez para quitarlo.": "Load a room filter (WAV). Pick it again to remove it.",
    "Vúmetros en una ventana grande.": "VU meters in a large window.",
    "Muestra si el audio llega bit-perfect y qué lo modifica.": "Shows whether audio is bit-perfect and what changes it.",
    "Afina tu instrumento con el micrófono.": "Tune your instrument with the microphone.",
    "Click con el tempo que elijas o el de la pista.": "Click at your tempo or the track's.",
    "Tonalidad, escala, progresión y diagramas a partir de acordes.": "Key, scale, progression and diagrams from chords.",
    "Cambia la velocidad o el tono por separado.": "Change speed or pitch independently.",
    "Repite el tramo marcado entre A y B.": "Repeats the section between A and B.",
    "Guarda el tramo A-B en un archivo WAV nuevo.": "Saves the A-B section to a new WAV file.",
    "Onda ampliada para ubicar un punto exacto.": "Zoomed waveform to find an exact spot.",
    "Estima el tempo y la tonalidad de la pista.": "Estimates the track's tempo and key.",
    "Avisa si un archivo hi-res parece un CD reescalado.": "Warns if a hi-res file looks like an upsampled CD.",
    "Sello, fecha y otras ediciones del álbum. No cambia tus archivos.": "Label, date and other editions. Does not change your files.",
    "Haz clic para abrir.": "Click to open.",
    "Constructor armónico (acordes)": "Harmony builder (chords)",
    "Bucle A-B  (activar / desactivar)": "A-B loop  (on / off)",
    "Exportar bucle A-B…": "Export A-B loop…",
    "Afinador": "Tuner",
    "Metrónomo": "Metronome",
    "Forma de onda con zoom": "Zoom waveform",
    "Vistas  ▾": "Views  ▾",
    "Herramientas  ▾": "Tools  ▾",
    "⚙  Ajustes": "⚙  Settings",
    "Añadir música": "Add music",
    "Ajustes…  (⌘,)": "Settings…  (⌘,)",
    "Guía de herramientas": "Tool guide",
    "Guía de herramientas…": "Tool guide…",
    "Qué hace cada herramienta. Haz clic en una para abrirla.": "What each tool does. Click one to open it.",
    "Sonido": "Sound",
    "Músico": "Musician",
    "Análisis del álbum": "Album analysis",
    "Consultar MusicBrainz": "Query MusicBrainz",
    "Reproducción": "Playback",
    "Vista": "View",
    "Apariencia": "Appearance",
    "Letras e inteligencia artificial": "Lyrics & AI",
    "Idioma y licencia": "Language & license",
    "Personalizar accesos directos…": "Customize shortcuts…",
    "Configurar IA…": "Set up AI…",
    "Estilo de reproductor": "Player style",
    "Vista de álbumes": "Album view",
    "Vúmetros": "VU meters",
    "Traducir letras a": "Translate lyrics to",
    "Vigilar carpeta (sí/no)": "Watch folder (on/off)",
    "Ecualizador de 10 bandas": "10-band equalizer",
    "Convolución (corrección de sala)…": "Convolution (room correction)…",
    "🎚 Ecualizador": "🎚 Equalizer",
    "Biblioteca: mostrar u ocultar  (⌘L)": "Show or hide Library  (⌘L)",
    "Columna derecha: mostrar u ocultar  (⌘⇧L)": "Show or hide right column  (⌘⇧L)",
    "Información del álbum": "Album info",
    "Letra": "Lyrics",
    "Radio Hi-Fi": "Hi-Fi Radio",
    "Acordes / Tabs": "Chords / Tabs",
    "Reproducir / pausar  (espacio)": "Play / pause  (space)",
    "Anterior": "Previous",
    "Siguiente": "Next",
    "Pista favorita (sí/no)": "Favorite track (on/off)",
    "Aleatorio (sí/no)": "Shuffle (on/off)",
    "Repetir (cicla)": "Repeat (cycle)",
    "Marcar A aquí  ( [ )": "Set A here  ( [ )",
    "Marcar B aquí  ( ] )": "Set B here  ( ] )",
    "Activar / desactivar bucle A-B": "Toggle A-B loop",
    "Dither TPDF (sí/no)": "Dither TPDF (on/off)",
    "Modo exclusivo (sí/no)": "Exclusive mode (on/off)",
    "Mini reproductor  (⌘M)": "Mini player  (⌘M)",
    "pista": "track",
    "pistas": "tracks",
    "+  Añadir al final de la lista": "+  Add to end of queue",
    "+ Lista": "+ Queue",
    "Acordes": "Chords", "Activar": "Activate", "Analizando...": "Analyzing...",
    "Analizar Disco (IA)": "Analyze Album (AI)", "Archivo": "File", "Aviso": "Notice",
    "Año:": "Year:", "Balance L/R:": "Balance L/R:", "Biblioteca": "Library",
    "Biblioteca Completa": "Full Library", "Borrar": "Delete", "Borrar clave": "Delete key",
    "Bucle A-B": "A-B Loop", "Buscando...": "Searching...", "Buscando…": "Searching…",
    "Buscar": "Search", "Buscar Online": "Find Online", "Buscar carátulas faltantes": "Find missing covers",
    "Calculando…": "Calculating…", "Carpeta": "Folder", "Carpeta de música…": "Music folder…",
    "Carpeta vigilada": "Watched folder", "Cejilla:": "Capo:", "Clave": "Key",
    "Construir": "Build", "Convolución": "Convolution", "Crossfeed (sí/no)": "Crossfeed (on/off)",
    "Crossfeed Binaural (Audífonos)": "Binaural Crossfeed (Headphones)",
    "Detector de falso hi-res": "Fake hi-res detector", "Disco: auto": "Disc: auto",
    "Dither TPDF": "Dither TPDF", "Duración": "Length", "Editar": "Edit", "Editar / Pegar": "Edit / Paste",
    "Editar datos…": "Edit info…", "Elige un álbum a la izquierda": "Pick an album on the left",
    "En espera": "Idle", "● En espera": "● Idle", "Error de Audio": "Audio Error",
    "Error de Streaming": "Streaming Error", "Escaneando...": "Scanning...",
    "Estilo del reproductor": "Player style", "Estilo: LED": "Style: LED", "Estilo: aguja": "Style: needle",
    "Exportar bucle": "Export loop", "Finder": "Finder", "Formato": "Format",
    "Forzar re-escaneo completo": "Force full rescan", "Girar: sí": "Spin: on",
    "Guardado": "Saved", "Guardar": "Save", "Guardar Cambios": "Save Changes",
    "Guardar bucle": "Save loop", "Guardar bucle como": "Save loop as",
    "Guardar en esta pista": "Save on this track", "Herramientas": "Tools",
    "INTELIGENCIA ARTIFICIAL": "ARTIFICIAL INTELLIGENCE",
    "Inteligencia artificial (opcional)": "Artificial intelligence (optional)",
    "Inteligencia artificial apagada": "Artificial intelligence off",
    "Ir al álbum en la biblioteca": "Go to album in library", "Ir al álbum que suena": "Go to playing album",
    "Licencia / Rockola Pro…": "License / Rockola Pro…", "Limpiar": "Clear", "Limpiar lista": "Clear list",
    "Lista de reproducción": "Queue", "MONITOREO": "MONITOR",
    "Marcar A aquí (posición actual)": "Set A here (current position)",
    "Marcar B aquí (posición actual)": "Set B here (current position)",
    "Mejor cejilla": "Best capo", "Modo Mini": "Mini Mode", "Modo exclusivo": "Exclusive mode",
    "Modo práctica (con bucle A-B)": "Practice mode (with A-B loop)",
    "Mostrar archivo en Finder": "Show file in Finder", "Mostrar en Finder": "Show in Finder",
    "Nada que analizar.": "Nothing to analyze.",
    "No hay ninguna pista reproduciéndose actualmente.": "No track is playing right now.",
    "OPCIONES": "OPTIONS", "Olvidar": "Forget", "Paramétrico…": "Parametric…",
    "Probando…": "Testing…", "Probar clave": "Test key", "Quitar bucle": "Remove loop",
    "RG ÁLB": "RG ALB", "Re-escanear última carpeta": "Rescan last folder",
    "Re-escaneo completo...": "Full rescan...", "Recursos online (opcional)": "Online resources (optional)",
    "ReplayGain (cicla)": "ReplayGain (cycle)", "Resetear Todo": "Reset All",
    "Restablecer": "Reset", "Ruta de la señal": "Signal path",
    "Selecciona un álbum en la biblioteca": "Select an album in the library",
    "Selecciona la carpeta raíz de tu biblioteca musical": "Select your music library root folder",
    "Selecciona una imagen para la carátula": "Select an image for the cover",
    "Similares": "Similar", "Sin Cover": "No Cover", "Sin reproducción": "Not playing",
    "Sin resultados": "No results", "Sin\nCarátula": "No\nCover", "Sin\ncarátula": "No\ncover",
    "Skin": "Skin", "Tamaño": "Size", "Tempo y tono": "Tempo & pitch", "Tomar de Tabs": "Take from Tabs",
    "Tono:": "Key:", "Traducción de letras (opcional)": "Lyrics translation (optional)",
    "Traducir letras (online, opcional)": "Translate lyrics (online, optional)",
    "Tu Biblioteca": "Your Library", "Título": "Title", "Vigilar carpeta (cada 10 min)": "Watch folder (every 10 min)",
    "Vitrina del álbum (funda 3D, disco…)": "Album showcase (3D sleeve, disc…)",
    "Vúmetros grandes (VU XL)": "Large VU meters (VU XL)", "Volumen del click": "Click volume",
    "Zoom:": "Zoom:", "Modelo": "Model", "Minimalista  (⌘⇧M)": "Minimal  (⌘⇧M)",
    "Pantalla completa  (F11)": "Full screen  (F11)",
    "Reproductor en la ventana  (⌘⇧V)": "Player in window  (⌘⇧V)",
    "Reproducir ahora": "Play now", "↳  Reproducir a continuación": "↳  Play next",
    "↳ Reproducir a continuación": "↳ Play next",
    "▶  Reproducir ahora": "▶  Play now", "▶ Reproducir ahora": "▶ Play now",
    "▶  Reproducir álbum": "▶  Play album", "▶ Escuchar": "▶ Listen", "▶ Todo": "▶ All",
    "▶ Iniciar metrónomo": "▶ Start metronome", "■ Detener metrónomo": "■ Stop metronome",
    "▸ Avanzado": "▸ Advanced", "▸ Historial": "▸ History", "☰ Pistas": "☰ Tracks",
    "◈  Vitrina del álbum": "◈  Album showcase", "◈  Vitrina del álbum que suena": "◈  Playing album showcase",
    "◈ Vitrina": "◈ Showcase", "☁ Buscar online": "☁ Find online",
    "⛶  Reproductor": "⛶  Player", "⛶  Modo reproductor (pantalla completa)": "⛶  Player mode (full screen)",
    "⛶ Modo reproductor (pantalla completa)  F11": "⛶ Player mode (full screen)  F11",
    "◱  Mini reproductor": "◱  Mini player", "⏭  Siguiente": "⏭  Next", "⏮  Anterior": "⏮  Previous",
    "⏯  Reproducir / pausar": "⏯  Play / pause", "⏱  Tempo y tono": "⏱  Tempo & pitch",
    "⋯  Más": "⋯  More", "🎚  Ecualizador": "🎚  Equalizer", "🎸  Músico": "🎸  Musician",
    "🔍  Buscar álbum o artista (⌘F)": "🔍  Search album or artist (⌘F)",
    "✕  Quitar de la lista": "✕  Remove from queue", "✕ Salir": "✕ Exit",
    "〰  Onda con zoom": "〰  Zoom waveform", "⟲  Activar / desactivar bucle A-B": "⟲  Toggle A-B loop",
    "★  Favorito (sí/no)": "★  Favorite (on/off)", "☆  Favorita (sí/no)": "☆  Favorite (on/off)",
    "♡  Pista favorita (sí/no)": "♡  Favorite track (on/off)",
    "▭ Vista reproductor (en la ventana)  ⌘⇧V": "▭ Player view (in window)  ⌘⇧V",
    "◧ Vista minimalista (biblioteca + disco)  ⌘⇧M": "◧ Minimal view (library + disc)  ⌘⇧M",
    "★ Bit-Perfect (Ver Ruta)": "★ Bit-Perfect (View Path)",
    "★ RUTA LOSSLESS BIT-PERFECT": "★ LOSSLESS BIT-PERFECT PATH",
    "● RUTA SIN DSP (VOLUMEN DIGITAL ACTIVO)": "● NO-DSP PATH (DIGITAL VOLUME ON)",
    "✦ RUTA DSP DE ALTA PRECISIÓN (FLOAT 32-BIT; EQ EN 64-BIT)": "✦ HIGH-PRECISION DSP PATH (FLOAT 32-BIT; EQ 64-BIT)",
    "Reproduce una canción para cargar acordes": "Play a song to load chords",
    "Analizando el tempo de la pista…": "Analyzing track tempo…",
    "Lista actualizada": "Queue updated",
    "Buscando en LaCuerda.net / Songsterr...": "Searching LaCuerda.net / Songsterr...",
    "Artista - Canción a buscar...": "Artist - Song to search...",
    "Pegar URL de streaming directo (MP3/AAC/FLAC)...": "Paste direct stream URL (MP3/AAC/FLAC)...",
    "Sintonizar URL": "Tune in URL",
    "Transmisión en Vivo (Internet Hi-Fi)": "Live Streaming (Hi-Fi Internet)",
    "EMISORAS AUDIÓFILAS EN VIVO (CON DSP Y VÚMETROS)": "LIVE AUDIOPHILE STATIONS (WITH DSP & VU)",
    "Selecciona un álbum en la biblioteca para inspeccionar su formato.": "Select an album in the library to inspect its format.",
    "Todo lo que puede hacer Rockola. Pulsa 'Abrir' para ir directo a la función.": "Everything Rockola can do. Press 'Open' to jump to a feature.",
    "Abrir la página para conseguir la clave": "Open the page to get your key",
    "Configurar IA (Gemini, ChatGPT, Claude, DeepSeek…)": "Set up AI (Gemini, ChatGPT, Claude, DeepSeek…)",
    "Clave borrada del Llavero. La IA queda apagada para este proveedor.": "Key removed from Keychain. AI is off for this provider.",
    "Escribe los acordes (o las notas) que ves en el archivo y pulsa Construir.": "Type the chords (or notes) from the file and press Build.",
    "Estimación automática: ajústala de oído (a veces sale el doble o la mitad).": "Auto estimate: adjust by ear (sometimes double or half).",
    "Nombre del bucle (estrofa, solo, puente…):": "Loop name (verse, solo, bridge…):",
    "Cuenta de 4 y reproducir (desde A si hay bucle)": "4-count then play (from A if looping)",
    "Activar tempo/tono (Rubberband)": "Enable tempo/pitch (Rubberband)",
    "Activar EQ 10B": "Enable 10B EQ", "Actualizar Letra (LRCLIB)": "Refresh Lyrics (LRCLIB)",
    "Actualizar Reseña Wikipedia": "Refresh Wikipedia Review",
    "Artista del Álbum:": "Album Artist:", "Título del Álbum:": "Album Title:",
    "Autoscroll": "Autoscroll", "BPM de la pista": "Track BPM", "BPM y tonalidad": "BPM & key",
    "Ecualizador paramétrico": "Parametric equalizer", "Consultando MusicBrainz y Cover Art Archive… (puede tardar unos segundos)": "Querying MusicBrainz & Cover Art Archive… (may take a few seconds)",
    "Respuesta al impulso (WAV/FLAC)": "Impulse response (WAV/FLAC)",
    "Vista Acordes": "Chords View", "Toca una nota…": "Play a note…", "Mini": "Mini",
    "Modo Mini": "Mini Mode", "Marcar": "Mark",
    # licencias (funciones Pro y mensajes de activación)
    "FLAC-CUE y Rango Dinámico (DR)": "FLAC-CUE & Dynamic Range (DR)",
    "Modo Bit-Perfect y exclusivo": "Bit-Perfect & exclusive mode",
    "Vúmetros analógicos": "Analog VU meters", "Ecualizador avanzado": "Advanced equalizer",
    "Bucles A-B persistentes": "Saved A-B loops", "Cambio de velocidad y tono": "Speed & pitch change",
    "Acordes y constructor armónico": "Chords & harmony builder",
    "Escribe tu clave de licencia.": "Enter your license key.",
    "La activación aún no está disponible.": "Activation is not available yet.",
    "No se pudo contactar con el servidor de licencias. Comprueba tu conexión e inténtalo de nuevo.": "Could not reach the license server. Check your connection and try again.",
    "Esta clave no corresponde a Rockola.": "This key does not belong to Rockola.",
    "Clave no válida.": "Invalid key.",
    "¡Rockola Pro activado! Funciona sin conexión.": "Rockola Pro activated! Works offline.",
}

# Claves de los idiomas añadidos (mismo orden que KEYS["es"])
KEYS["de"] = dict(zip(KEYS["es"], ['Rockola Pro', '„{name}“ ist eine Pro-Funktion.', 'Alle Funktionen freischalten.', 'Die Beta ist abgelaufen. Aktiviere Pro, um diese Funktionen weiter zu nutzen.', 'Einmalzahlung. Einmal aktivieren, danach offline.', 'Lizenzschlüssel', 'Aktivieren', 'Pro kaufen', 'Später', 'Prüfe…', 'Neue Version verfügbar ({version})', 'Laden', 'ALPHA · ENTWICKLUNG', 'Alpha: alles für die Entwicklung freigeschaltet', '★ GRATIS-BETA · {days} Tage', 'Beta: Pro-Funktionen gratis bis zum Ablauf', 'Rockola Pro aktiviert', '⏳ BETA ABGELAUFEN · Pro holen', '🔒 FREE · Pro holen', 'Gratisversion: klicken für Rockola Pro', 'Alpha', 'Gratis-Beta', 'Pro', 'Beta abgelaufen', 'Free', 'Sprache', 'Sprache', 'Sprache gespeichert: Deutsch.\n\nRockola muss neu starten. Jetzt neu starten?', 'Oberflächensprache ändern']))
KEYS["fr"] = dict(zip(KEYS["es"], ['Rockola Pro', '« {name} » est une fonction Pro.', 'Débloquez toutes les fonctions.', 'La bêta a expiré. Activez Pro pour continuer à utiliser ces fonctions.', 'Paiement unique. Une activation, puis hors ligne.', 'Clé de licence', 'Activer', 'Acheter Pro', 'Plus tard', 'Vérification…', 'Nouvelle version disponible ({version})', 'Télécharger', 'ALPHA · DÉVELOPPEMENT', 'Alpha : tout débloqué pour le développement', '★ BÊTA GRATUITE · {days} jours', "Bêta : fonctions Pro gratuites jusqu'à expiration", 'Rockola Pro activé', '⏳ BÊTA EXPIRÉE · Passer à Pro', '🔒 FREE · Passer à Pro', 'Version gratuite : cliquez pour voir Rockola Pro', 'Alpha', 'Bêta gratuite', 'Pro', 'Bêta expirée', 'Free', 'Langue', 'Langue', 'Langue enregistrée : français.\n\nRockola doit redémarrer. Redémarrer maintenant ?', "Changer la langue de l'interface"]))
KEYS["ja"] = dict(zip(KEYS["es"], ['Rockola Pro', '「{name}」はPro機能です。', 'すべての機能を解除。', 'ベータ期間が終了しました。引き続き使うにはProを有効化してください。', '買い切り。一度有効化すればオフラインで使えます。', 'ライセンスキー', '有効化', 'Proを購入', 'あとで', '確認中…', '新しいバージョンがあります ({version})', 'ダウンロード', 'ALPHA · 開発', 'Alpha：開発用に全機能解除', '★ 無料ベータ · 残り{days}日', 'ベータ：期限まで Pro 機能が無料', 'Rockola Pro 有効', '⏳ ベータ終了 · Proを解除', '🔒 FREE · Proを解除', '無料版：クリックで Rockola Pro を表示', 'Alpha', '無料ベータ', 'Pro', 'ベータ終了', 'Free', '言語', '言語', '言語を保存しました：日本語。\n\n反映には再起動が必要です。今すぐ再起動しますか？', '表示言語を変更']))
KEYS["pt"] = dict(zip(KEYS["es"], ['Rockola Pro', '«{name}» é uma função Pro.', 'Desbloqueie todas as funções.', 'O beta expirou. Ative o Pro para continuar usando.', 'Pagamento único. Ative uma vez e funciona offline.', 'Chave de licença', 'Ativar', 'Comprar Pro', 'Agora não', 'Verificando…', 'Nova versão disponível ({version})', 'Baixar', 'ALPHA · DESENVOLVIMENTO', 'Alpha: tudo liberado para desenvolvimento', '★ BETA GRÁTIS · {days} dias', 'Beta: funções Pro grátis até expirar', 'Rockola Pro ativado', '⏳ BETA EXPIRADO · Desbloquear Pro', '🔒 FREE · Desbloquear Pro', 'Versão grátis: clique para ver o Rockola Pro', 'Alpha', 'Beta grátis', 'Pro', 'Beta expirado', 'Free', 'Idioma', 'Idioma', 'Idioma salvo: Português.\n\nO Rockola precisa reiniciar. Reiniciar agora?', 'Mudar o idioma da interface']))

# ---- API ---------------------------------------------------------------------

def detect_lang() -> str:
    """Idioma de macOS: «es» si empieza por es, «en» para cualquier otro."""
    cands = []
    try:
        out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True, timeout=3).stdout
        cands += re.findall(r'"?([A-Za-z]{2,3})(?:[-_][A-Za-z0-9]+)*"?\s*[,)]', out)[:1]
    except Exception:
        pass
    try:
        loc = locale.getlocale()[0] or locale.getdefaultlocale()[0] or ""
        cands.append(loc[:2])
    except Exception:
        pass
    for c in cands:
        if c:
            return "es" if c.lower().startswith("es") else "en"
    return "en"


def init(saved: str = "", save_fn=None) -> str:
    global _lang, _save
    _save = save_fn
    _lang = saved if saved in LANGS else "en"  # inglés por defecto
    if saved not in LANGS and save_fn:
        try:
            save_fn(_lang)
        except Exception:
            pass
    return _lang


def get_lang() -> str:
    return _lang


def ai_language() -> str:
    """Frase que se añade a los encargos a la IA para que responda en el idioma de la interfaz."""
    name = {"en": "English", "de": "German", "fr": "French", "ja": "Japanese", "pt": "Portuguese"}.get(_lang)
    return f"\n\nIMPORTANT: write the whole answer in {name}." if name else ""


def set_lang(lang: str):
    """Guarda la preferencia (se aplica al reiniciar)."""
    if lang in LANGS and _save:
        _save(lang)


def t(key: str, **fmt) -> str:
    s = KEYS.get(_lang, {}).get(key) or KEYS["es"].get(key) or key
    try:
        return s.format(**fmt) if fmt else s
    except Exception:
        return s


_LEAD = re.compile(r"^(\s*)(.*?)(\s*)$", re.S)


_ES_OPTIONS = ("Todos", "★ Favoritos", "Hi-Res (24-bit)", "SACD / CUE", "Artista (Agrupado)", "Artista (A-Z)", "Álbum (A-Z)", "Año (Recientes)")


def es(text):
    """Valor en español de una opción mostrada traducida (selectores de la biblioteca)."""
    return next((o for o in _ES_OPTIONS if tr(o) == text), text)


_tables = {}


def _table():
    """(literales, plantillas) del idioma activo. Las plantillas son las frases con {} (f-strings)."""
    if _lang not in _tables:
        d = {**L.EN, **EN} if _lang == "en" else getattr(L, _lang.upper())
        pats = []
        for k, v in d.items():
            if "{}" in k and len(k.replace("{}", "").strip()) >= 4:
                rx = "(.*?)".join(re.escape(p) for p in k.split("{}"))
                pats.append((len(k), re.compile(rx, re.S), v))
        pats.sort(key=lambda p: -p[0])
        _tables[_lang] = (d, pats)
    return _tables[_lang]


def _lookup(text):
    d, pats = _table()
    hit = d.get(text)
    if hit is not None:
        return hit
    for _n, rx, v in pats:
        m = rx.fullmatch(text)
        if m:
            parts = v.split("{}")
            vals = [d.get(g, g) for g in m.groups()]
            return "".join(p + (vals[i] if i < len(vals) else "") for i, p in enumerate(parts))
    return None


def tr(text):
    """Traduce un literal en español conocido; si no está, lo devuelve igual."""
    if _lang == "es" or not isinstance(text, str) or not text:
        return text
    hit = _lookup(text)
    if hit is not None:
        return hit
    m = _LEAD.match(text)
    hit = _lookup(m.group(2))
    return (m.group(1) + hit + m.group(3)) if hit is not None else text


_installed = False


def install():
    """Con idioma distinto de es, traduce al vuelo textos de widgets, menús y diálogos."""
    global _installed
    if _lang == "es" or _installed:
        return
    _installed = True
    import customtkinter as ctk
    import tkinter as tk
    from tkinter import ttk, messagebox

    def wrap_init(cls, kws):
        orig = cls.__init__

        def init_(self, *a, **kw):
            for k in kws:
                if k in kw:
                    kw[k] = tr(kw[k])
            orig(self, *a, **kw)
        cls.__init__ = init_

        oc = cls.configure

        def conf(self, require_redraw=False, **kw):
            for k in kws:
                if k in kw:
                    kw[k] = tr(kw[k])
            return oc(self, require_redraw=require_redraw, **kw)
        cls.configure = conf

    for name, kws in (("CTkLabel", ("text",)), ("CTkButton", ("text",)), ("CTkCheckBox", ("text",)),
                      ("CTkSwitch", ("text",)), ("CTkRadioButton", ("text",)), ("CTkEntry", ("placeholder_text",))):
        c = getattr(ctk, name, None)
        if c is not None:
            try:
                wrap_init(c, kws)
            except Exception:
                pass

    def wrap_tk(cls):
        oi, oc = cls.__init__, cls.configure

        def init_(self, master=None, cnf={}, **kw):
            if "text" in kw:
                kw["text"] = tr(kw["text"])
            oi(self, master, cnf, **kw)

        def conf(self, cnf=None, **kw):
            if "text" in kw:
                kw["text"] = tr(kw["text"])
            return oc(self, cnf, **kw)
        cls.__init__, cls.configure, cls.config = init_, conf, conf
    wrap_tk(tk.Label)
    wrap_tk(tk.Button)

    ct, ic = tk.Canvas.create_text, tk.Canvas.itemconfigure

    def create_text(self, *a, **kw):
        if "text" in kw:
            kw["text"] = tr(kw["text"])
        return ct(self, *a, **kw)

    def itemconfigure(self, tag, cnf=None, **kw):
        if "text" in kw:
            kw["text"] = tr(kw["text"])
        return ic(self, tag, cnf, **kw)
    tk.Canvas.create_text = create_text
    tk.Canvas.itemconfigure = tk.Canvas.itemconfig = itemconfigure

    ot = tk.Wm.wm_title

    def title(self, string=None):
        return ot(self, tr(string) if string is not None else None)
    tk.Wm.wm_title = tk.Wm.title = title

    ins = tk.Text.insert

    def insert(self, index, chars, *args):
        if not args and isinstance(chars, str) and len(chars) > 15:  # sin etiquetas: avisos de la app, no la letra
            chars = tr(chars)
        return ins(self, index, chars, *args)
    tk.Text.insert = insert

    di = ctk.CTkInputDialog.__init__

    def dialog(self, *a, **kw):
        for k in ("text", "title"):
            if k in kw:
                kw[k] = tr(kw[k])
        di(self, *a, **kw)
    ctk.CTkInputDialog.__init__ = dialog

    for meth in ("add_command", "add_checkbutton", "add_radiobutton", "add_cascade"):
        orig = getattr(tk.Menu, meth)

        def mk(o):
            def f(self, *a, **kw):
                if "label" in kw:
                    kw["label"] = tr(kw["label"])
                return o(self, *a, **kw)
            return f
        setattr(tk.Menu, meth, mk(orig))

    oh = ttk.Treeview.heading

    def heading(self, column, option=None, **kw):
        if "text" in kw:
            kw["text"] = tr(kw["text"])
        return oh(self, column, option, **kw) if option else oh(self, column, **kw)
    ttk.Treeview.heading = heading

    for fn in ("showinfo", "showerror", "showwarning", "askyesno", "askokcancel", "askquestion"):
        o = getattr(messagebox, fn)

        def mkm(o):
            def f(title=None, message=None, **kw):
                return o(tr(title), tr(message), **kw)
            return f
        setattr(messagebox, fn, mkm(o))


def run_tests():
    # Mismas claves y marcadores {x} en todos los idiomas
    a = KEYS["es"]
    for lg in LANGS:
        b = KEYS[lg]
        assert set(a) == set(b), (lg, set(a) ^ set(b))
        for k in a:
            assert sorted(re.findall(r"{(\w*)}", a[k])) == sorted(re.findall(r"{(\w*)}", b[k])), (lg, k)
        if lg not in ("es", "en"):
            d = getattr(L, lg.upper())
            assert not (set(EN) - set(d)), (lg, set(EN) - set(d))
    return "OK"


if __name__ == "__main__":
    print(run_tests())
