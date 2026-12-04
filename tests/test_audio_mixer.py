from pathlib import Path

import pytest

from patchpanel.audio.backends import NullBackend
from patchpanel.audio.manifest import Sound, SoundBank
from patchpanel.core.settings import Settings, Volumes


def test_bus_levels_follow_settings_and_duck_only_music(tmp_path: Path) -> None:
    backend = NullBackend()
    settings = Settings(volumes=Volumes(master=0.5, music=0.8, ambient=0.4, ui=0.2))
    sounds = {cat: Sound(cat, cat, ("clip.wav",), 0.5) for cat in ("sfx", "music", "ambient", "ui")}
    bank = SoundBank(backend, tmp_path, sounds, seed=1, settings=settings)
    for category, expected in (("music", 0.2), ("sfx", 0.25), ("ambient", 0.1), ("ui", 0.05)):
        bank.play(category)
        assert backend.calls[-1] == ("play", tmp_path / "clip.wav", expected, 0)
    bank.mixer.set_alarm_active(True)
    assert backend.calls[-1] == ("set_bus_volume", "music", 0.1)
    bank.play("music")
    assert backend.calls[-1] == ("play", tmp_path / "clip.wav", 0.05, 0)
    settings.volumes.master = 0.25
    bank.mixer.set_alarm_active(False)
    bank.play("music")
    assert backend.calls[-1] == ("play", tmp_path / "clip.wav", 0.1, 0)


def test_ducking_changes_a_playing_channel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import wave

    pygame = pytest.importorskip("pygame")
    from patchpanel.audio.backends.pygame_backend import PygameMixerBackend

    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    path = tmp_path / "loop.wav"
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        stream.writeframes(bytes(1600))
    backend = PygameMixerBackend()
    try:
        bank = SoundBank(backend, tmp_path, {"loop": Sound("loop", "music", (path.name,))}, seed=1)
        bank.play("loop", loops=-1)
        channel = next(pygame.mixer.Channel(i) for i in range(pygame.mixer.get_num_channels())
                       if pygame.mixer.Channel(i).get_busy())
        bank.mixer.set_alarm_active(True)
        assert channel.get_volume() == pytest.approx(0.25)
        bank.mixer.set_alarm_active(False)
        assert channel.get_volume() == 1
    finally:
        backend.close()
