from pathlib import Path

from patchpanel.audio.ambience import Ambience
from patchpanel.audio.backends.null_backend import NullBackend, SilentLoop
from patchpanel.audio.manifest import Sound, SoundBank


def test_layered_loops_follow_nearest_source_and_crossfade(tmp_path: Path) -> None:
    channels: dict[str, SilentLoop] = {}

    class RecordingBackend(NullBackend):
        def start_loop(self, path: Path) -> SilentLoop:
            channels[path.name] = super().start_loop(path)
            return channels[path.name]

    sounds = {name: Sound(name, "ambient", (name,)) for name in ("fans", "hvac", "murmur")}
    bank = SoundBank(RecordingBackend(), tmp_path, sounds, seed=1)
    ambience = Ambience(bank, {"lab": {"fans": ((0, 0), (6, 0)), "hvac": ((3, 0),)},
                               "office": {"murmur": ()}})
    ambience.update("lab", (1, 0), 1)
    assert channels["fans"].volume == (0.5, 0)
    assert channels["hvac"].volume == (0, 1 / 3)
    ambience.update("lab", (5, 0), 0)
    assert channels["fans"].volume == (0, 0.5)
    ambience.update("office", (5, 0), 0.5)
    assert channels["fans"].volume == (0, 0.25)
    assert channels["murmur"].volume == (0.5, 0.5)
    ambience.update("office", (5, 0), 0.5)
    assert channels["fans"].stopped and channels["hvac"].stopped
    assert channels["murmur"].volume == (1, 1)
    ambience.close()
    assert channels["murmur"].stopped
