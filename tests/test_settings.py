from pathlib import Path

import pytest

from patchpanel.core import settings
from patchpanel.core.loader import SchemaError
from patchpanel.core.settings import Settings


def test_settings_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "patchpanel" / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    preferences = Settings.load()
    assert preferences == Settings()
    assert not path.exists()

    preferences.volumes.music = 0.25
    preferences.keybinds.move_up = ("z",)
    preferences.accessibility.visual_captions = True
    preferences.accessibility.text_scale = 1.5
    preferences.player_look.name = "Robin"
    preferences.player_look.hat = "cap"
    preferences.save()
    assert Settings.load() == preferences


def test_partial_preferences_keep_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"volumes": {"ambient": 0}}', encoding="utf-8")
    result = Settings.load(path)
    assert result.volumes.ambient == 0
    assert result.volumes.sfx == 1
    assert result.keybinds == Settings().keybinds


def test_invalid_volume_preserves_previous_file(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    preferences = Settings()
    preferences.save(path)
    preferences.volumes.master = 2
    with pytest.raises(SchemaError, match=r"volumes\.master"):
        preferences.save(path)
    assert Settings.load(path) == Settings()


@pytest.mark.parametrize("data", ["{", '{"accessibility":{"text_scale":0}}'])
def test_invalid_file_reports_path(tmp_path: Path, data: str) -> None:
    path = tmp_path / "settings.json"
    path.write_text(data, encoding="utf-8")
    with pytest.raises(SchemaError) as error:
        Settings.load(path)
    assert str(path) in str(error.value)


@pytest.mark.parametrize(("platform", "directory"), [
    ("linux", "xdg"),
    ("darwin", "Library/Application Support"),
    ("win32", "roaming"),
])
def test_user_config_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: str, directory: str
) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(settings.sys, "platform", platform)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    assert settings.settings_path() == tmp_path / directory / "patchpanel" / "settings.json"
