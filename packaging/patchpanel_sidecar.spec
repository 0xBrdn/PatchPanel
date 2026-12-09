# PyInstaller spec for PatchPanel simulation sidecar
block_cipher = None

a = Analysis(
    ['../src/patchpanel/__main__.py'],
    pathex=['../src'],
    binaries=[],
    datas=[],
    hiddenimports=['patchpanel'],
    excludes=[],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='patchpanel-sidecar',
    debug=False,
    console=True,
)
