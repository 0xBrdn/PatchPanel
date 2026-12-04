from pathlib import Path

import pytest

from patchpanel.audio import mapping
from patchpanel.audio.backends import NullBackend
from patchpanel.audio.manifest import Sound, SoundBank
from patchpanel.audio.mapping import SoundMapping
from patchpanel.core.actor import Actor
from patchpanel.core.events import EventBus
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.noise import MovementMode


@pytest.mark.parametrize(("surface", "cue"), [
    (Surface.CARPET, "step_carpet"), (Surface.TILE, "step_tile"), (Surface.CONCRETE, "step_tile"),
    (Surface.METAL_GRATING, "step_metal"), (Surface.RAISED_FLOOR, "step_tile"),
])
def test_one_surface_cue_per_completed_step(tmp_path: Path, surface: Surface, cue: str) -> None:
    backend = NullBackend()
    sound = Sound(cue, "sfx", (cue + ".wav",), gain=0.8)
    bank = SoundBank(backend, tmp_path, {cue: sound}, seed=1)
    events = EventBus()
    actor = Actor("player", "hall", (0, 0))
    grid = TileGrid(((Tile(surface),) * 4,))
    cues = SoundMapping.load(Path(mapping.__file__).with_name("event_sounds.yaml"))
    with cues.listen(events, bank):
        assert not actor.step((1, 0), grid, events, closed_doors={(1, 0)})
        for x, mode in enumerate((MovementMode.SNEAK, MovementMode.WALK, MovementMode.RUN), 1):
            actor.movement_mode = mode
            assert actor.step((x, 0), grid, events)
    plays = [call for call in backend.calls if call[0] == "play"]
    assert [call[1] for call in plays] == [tmp_path / sound.files[0]] * 3
    sneak, walk, run = [call[2] for call in plays]
    assert 0 < sneak < walk < run <= sound.gain
