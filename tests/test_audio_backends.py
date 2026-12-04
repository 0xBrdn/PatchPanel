import sys
import wave
from pathlib import Path

import pytest

from patchpanel.audio.backends import NullBackend, create_backend


def test_missing_pygame_records_playback_without_reading_files(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "patchpanel.audio.backends.pygame_backend", None)
    backend = create_backend()
    assert isinstance(backend, NullBackend)
    path = Path("click.wav")
    backend.load(path)
    backend.play(path, volume=0.5, loops=2)
    backend.stop(path)
    backend.close()
    assert backend.calls == [("load", path), ("play", path, 0.5, 2), ("stop", path), ("close",)]


def test_missing_audio_device_selects_null_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    pygame = pytest.importorskip("pygame")
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)

    def unavailable() -> None:
        raise pygame.error("No audio device")

    monkeypatch.setattr(pygame.mixer, "init", unavailable)
    assert isinstance(create_backend(), NullBackend)


def test_dummy_mixer_plays_a_wave(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pygame = pytest.importorskip("pygame")
    from patchpanel.audio.backends.pygame_backend import PygameMixerBackend

    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    path = tmp_path / "sound.wav"
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        stream.writeframes(bytes(1600))
    before = pygame.mixer.get_init()
    backend = create_backend()
    try:
        assert isinstance(backend, PygameMixerBackend)
        backend.load(path)
        backend.play(path, volume=0.5, loops=-1)
        assert pygame.mixer.get_busy()
        backend.stop(path)
    finally:
        backend.close()
    assert pygame.mixer.get_init() == before
