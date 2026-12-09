import msgspec
import pytest

from patchpanel.bridge.campaign import (
    CampaignProgress,
    apply_unlock_rules,
    decode_campaign_progress,
    default_campaign,
    encode_campaign_progress,
    mark_mission_complete,
)


def test_default_campaign_unlocks_first_node_only() -> None:
    progress = default_campaign()
    by_id = {n.id: n for n in progress.nodes}
    assert by_id["ch0"].unlocked is True
    assert by_id["ch1"].unlocked is False
    assert by_id["ch2"].unlocked is False
    assert all(link.state == "locked" for link in progress.links)


def test_completing_mission_unlocks_dependents() -> None:
    progress = default_campaign()
    progress = mark_mission_complete(progress, "ch0", score=100, stealth=90)
    by_id = {n.id: n for n in progress.nodes}
    assert by_id["ch0"].completed is True
    assert by_id["ch0"].best_score == 100
    assert by_id["ch0"].best_stealth == 90
    assert by_id["ch1"].unlocked is True
    assert by_id["ch2"].unlocked is False


def test_chain_completion_marks_links_ok() -> None:
    progress = default_campaign()
    progress = mark_mission_complete(progress, "ch0", score=10)
    progress = mark_mission_complete(progress, "ch1", score=20)
    by_id = {n.id: n for n in progress.nodes}
    assert by_id["ch2"].unlocked is True
    states = {(l.source, l.target): l.state for l in progress.links}
    assert states[("ch0", "ch1")] == "ok"


def test_round_trip_encoding() -> None:
    progress = default_campaign()
    restored = decode_campaign_progress(encode_campaign_progress(progress))
    assert restored == progress


def test_unknown_fields_rejected() -> None:
    with pytest.raises(msgspec.ValidationError):
        msgspec.json.decode(
            b'{"schema_version":1,"campaign_id":"x","nodes":[],"links":[],"extra":1}',
            type=CampaignProgress,
        )


def test_apply_unlock_rules_idempotent() -> None:
    progress = default_campaign()
    assert apply_unlock_rules(progress) == progress
