import pytest

from patchpanel.core.world import Door

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(
    ("locked", "badge_level", "allowed"),
    [
        (False, None, True),
        (True, None, False),
        (True, 1, False),
        (True, 2, True),
        (True, 3, True),
    ],
)
def test_door_access(locked: bool, badge_level: int | None, allowed: bool) -> None:
    door = Door("door", "hall", "office", locked=locked, required_badge_level=2)

    assert door.allows_access(badge_level) is allowed


def test_door_requires_distinct_rooms() -> None:
    with pytest.raises(ValueError, match="different rooms"):
        Door("door", "office", "office")


def test_door_rejects_negative_badge_requirement() -> None:
    with pytest.raises(ValueError, match="nonnegative"):
        Door("door", "hall", "office", required_badge_level=-1)
