# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
import os as _os
for _rb in ('/opt/homebrew/lib/librubberband.3.dylib', '/usr/local/lib/librubberband.3.dylib'):  # tempo/tono (v22)
    if _os.path.exists(_rb):
        binaries.append((_os.path.realpath(_rb), '.'))
        break
datas += [('build_info.json', '.')] if _os.path.exists('build_info.json') else []   # etapa/fecha de compilación (build_release.py)
hiddenimports = ['rockola_paths', 'rockola_notice', 'rockola_update', 'rockola_i18n', 'rockola_lang', 'rockola_icons', 'rockola_a11y', 'rockola_mini_art', 'rockola_panels', 'scipy.signal', 'PIL._tkinter_finder', 'MediaPlayer', 'Foundation', 'AppKit']
tmp_ret = collect_all('customtkinter')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('sounddevice')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('imageio_ffmpeg')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['player_app.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Rockola',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['RockolaIcon.icns'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Rockola',
)
app = BUNDLE(
    coll,
    name='Rockola.app',
    icon='RockolaIcon.icns',
    bundle_identifier='app.bainoslp.rockola',
    info_plist={
        'CFBundleName': 'Rockola',
        'NSRemovableVolumesUsageDescription': 'Audiophile Master lee tu música desde discos externos.',
        'NSMicrophoneUsageDescription': 'Audiophile Master usa la entrada de audio para el afinador.',
        'NSDesktopFolderUsageDescription': 'Audiophile Master lee tu biblioteca musical.',
        'NSDocumentsFolderUsageDescription': 'Audiophile Master lee tu biblioteca musical.',
        'NSHighResolutionCapable': True,
    },
)
