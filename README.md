# Rockola

**English** · [Español](README.es.md)

A music player for Mac built for audiophiles and musicians: gapless playback, graphic and parametric EQ, VU meters, waveform, tuner, metronome, synced lyrics and more. Free and open source. Available in English, Spanish, German, French, Japanese and Portuguese.

![Rockola main window](docs/principal.png)

## Download
Get the latest version from [Releases](https://github.com/bainoslp/rockola/releases/latest). The app is not signed by Apple: the first time, right-click > **Open**.

## Sample rate and bit-perfect

With EQ, volume, ReplayGain, crossfeed, balance, tempo/pitch and convolution off, and a direct FLAC/WAV/AIFF file, Rockola sends the samples unmodified and switches the output device to the file's sample rate. The automatic sample-rate switching works since 0.1.2; in 0.1.0 and 0.1.1 it did not work because of a bug. Verified in software and by reading CoreAudio's nominal rate on the built-in speakers; not verified with measurement hardware or external DACs.

## Support
Rockola is free. If you enjoy it, you can [support its development on Ko-fi](https://ko-fi.com/bainoslp).

## Requirements (to run from source)
- macOS, Python 3.12 or newer with Tk
- `brew install rubberband` (tempo and pitch)
- `pip3 install -r requirements.txt`

## Run
```bash
python3 player_app.py
```
Your data (library, covers) is stored in `~/Library/Application Support/Rockola/`.

## Build the app (developers)
```bash
python3 build_release.py --install
```

## Development
Rockola was written with the assistance of AI (Claude, by Anthropic); the author directs the design and product decisions.

## License
Rockola is free software under the **GNU General Public License v3.0 or later** (GPL-3.0-or-later). See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
Your music and your library's cover art are not part of the project and are not distributed with it.
