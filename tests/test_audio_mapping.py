from pathlib import Path

import pytest

from patchpanel.audio import mapping
from patchpanel.audio.backends import NullBackend
from patchpanel.audio.manifest import Sound, SoundBank
from patchpanel.audio.mapping import SoundMapping
from patchpanel.core.events import BadgeScanned, CablePlugged, EventBus, PortRef
from patchpanel.core.loader import SchemaError


def test_mapping_selects_sound_by_event_fields_and_detaches(tmp_path: Path) -> None:
    backend = NullBackend()
    names = ("badge_beep_ok", "badge_beep_denied")
    bank = SoundBank(backend, tmp_path, {n: Sound(n, "sfx", (n + ".wav",)) for n in names}, seed=4)
    cues = SoundMapping.load(Path(mapping.__file__).with_name("event_sounds.yaml"))
    bus = EventBus()
    with cues.listen(bus, bank):
        for granted in (True, False):
            bus.publish(BadgeScanned("door", "badge", "id", "lab", 1, granted, "test"))
        bus.publish(CablePlugged("cable", PortRef("rack")))
    bus.publish(BadgeScanned("door", "badge", "id", "lab", 2, True, "test"))
    assert [call[1].stem for call in backend.calls if call[0] == "play"] == list(names)


@pytest.mark.parametrize("event, field", [("UnknownEvent", "id"), ("BadgeScanned", "missing")])
def test_mapping_rejects_unknown_events_and_fields(tmp_path: Path, event: str, field: str) -> None:
    path = tmp_path / "sounds.yaml"
    path.write_text(f"cues: [{{event: {event}, sound: click, when: {{{field}: true}}}}]", encoding="utf-8")
    with pytest.raises(SchemaError):
        SoundMapping.load(path)


def test_m42_visual_events_resolve() -> None:
    """Every M42.6 visual/game-feel cue maps to a known Event subclass."""
    path = Path(mapping.__file__).with_name("event_sounds.yaml")
    cues = SoundMapping.load(path)
    expected = {
        "JackSnap",
        "PlugSequence",
        "BadgeFlash",
        "ObjectivePulse",
        "ToastShown",
        "UiClick",
    }
    found = {cue.event for group in cues._cues.values() for cue in group}
    missing = expected - found
    assert not missing, f"missing mapped events: {missing}"
    assert len(cues._cues) >= len(expected)
