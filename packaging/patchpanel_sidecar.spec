# PyInstaller spec for PatchPanel simulation sidecar
from pathlib import Path

src = Path(SPECPATH).parent / "src"

a = Analysis(
    [str(src / "patchpanel/bridge/__main__.py")],
    pathex=[str(src)],
    binaries=[],
    datas=[(str(src / "patchpanel/siem/*.yaml"), "patchpanel/siem"),
           (str(src / "patchpanel/core/detection/*.yaml"), "patchpanel/core/detection")],
    hiddenimports=['patchpanel'],
    excludes=[],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='patchpanel-sidecar',
    debug=False,
    console=True,
)
bundle = COLLECT(exe, a.binaries, a.datas, name='patchpanel-runtime')
