# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['pomodoro_exe.pyw'],
    pathex=[
        SPECPATH,
        r'C:\Dropbox\Python',
        r'C:\Dropbox\Python\utils',
        r'C:\Dropbox\Python\utils\classes',
    ],
    binaries=[],
    datas=[
        ('icons', 'icons'),
        ('ongoing_icons', 'ongoing_icons'),
        ('type_icons', 'type_icons'),
        ('sounds', 'sounds'),
        ('Hallelujah.mp3', '.'),
    ],
    hiddenimports=[
        'mode',
        'pomodoro_engine',
        'widgets',
        'widgets.TextIconButton',
        'widgets.ToolTip',
        'win32clipboard',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['luxafor_utils', 'requests', 'urllib3', 'certifi', 'charset_normalizer', 'cryptography', 'idna'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Pomodoro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='pomodoro.ico',
)
