import pytest

from patchpanel.core.cues import Cue, validate_cues


@pytest.mark.parametrize("event, field", [("UnknownEvent", "id"), ("BadgeScanned", "missing")])
def test_mapping_rejects_unknown_events_and_fields(event: str, field: str) -> None:
    with pytest.raises(ValueError):
        validate_cues((Cue(event, "click", {field: True}),))


def test_footstep_and_alert_fields() -> None:
    validate_cues((Cue("FootstepEmitted", "step_tile_1", {"surface": "tile"}),
                   Cue("DetectionLevelChanged", "alarm_security", {"tier": "lockdown"})))
