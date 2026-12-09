from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pyinstaller_spec_exists_and_names_sidecar() -> None:
    spec = (ROOT / "packaging" / "patchpanel_sidecar.spec").read_text(encoding="utf-8")
    assert "patchpanel-sidecar" in spec
    assert "Analysis" in spec


def test_build_sidecar_script_is_executable_hook() -> None:
    script = ROOT / "tools" / "build_sidecar.sh"
    assert script.is_file()
    text = script.read_text(encoding="utf-8")
    assert "PyInstaller" in text


def test_godot_export_presets_cover_desktop_targets() -> None:
    presets = (ROOT / "client" / "export_presets.cfg").read_text(encoding="utf-8")
    assert 'name="Linux/X11"' in presets
    assert 'name="macOS"' in presets
    assert 'name="Windows Desktop"' in presets
