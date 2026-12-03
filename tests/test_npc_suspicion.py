from pathlib import Path

import pytest

from patchpanel.core.detection.suspicion import SuspicionMeter, SuspicionTier
from patchpanel.core.npc import NPC, Role
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


def test_suspicion_accumulates_and_decays_across_tier_boundaries() -> None:
    meter = SuspicionMeter(decay_per_second=2)
    assert meter.tier is SuspicionTier.CALM
    for tier in (SuspicionTier.CURIOUS, SuspicionTier.SUSPICIOUS, SuspicionTier.ALERTED):
        meter.accumulate(25)
        assert meter.tier is tier
    meter.accumulate(90)
    assert meter.score == 100
    for tier in (SuspicionTier.ALERTED, SuspicionTier.SUSPICIOUS, SuspicionTier.CURIOUS, SuspicionTier.CALM):
        meter.decay(12.5)
        assert meter.tier is tier
    meter.decay(10)
    assert meter.score == 0


def test_each_npc_retains_its_own_meter(tmp_path: Path) -> None:
    lee = NPC("lee", "hall", (0, 0), role=Role.EMPLOYEE)
    kim = NPC("kim", "hall", (1, 0), role=Role.CLEANER)
    lee.suspicion.accumulate(37.5)
    assert kim.suspicion.score == 0
    world = World([Room("hall", "Hall")], actors=[lee, kim])
    path = tmp_path / "office.yaml"
    save_world(world, path)
    assert load_world(path).actors == [lee, kim]


@pytest.mark.parametrize("invalid", [-1.0, float("inf"), float("nan")])
def test_invalid_updates_leave_suspicion_unchanged(invalid: float) -> None:
    meter = SuspicionMeter(score=30)
    with pytest.raises(ValueError):
        meter.accumulate(invalid)
    with pytest.raises(ValueError):
        meter.decay(invalid)
    assert meter.score == 30
