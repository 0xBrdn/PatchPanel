import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.ui.interaction import nearest_interaction
from patchpanel.ui.room_map import TILE, example_map

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(("tile", "target", "label"), [
    ((8, 5), "jack", "[C] Plug Cable"),
    ((16, 10), "closet-door", "[F] Open Door"),
    ((18, 10), "closet-door", "[F] Open Door"),
    ((24, 8), "switch", "[E] Open Switch Console"),
])
def test_nearby_fixture(tile, target, label):
    position = (pygame.Vector2(tile) + (0.5, 0.5)) * TILE
    interaction = nearest_interaction(example_map(), position)
    assert (interaction.target_id, interaction.label) == (target, label)


def test_open_door_and_empty_rack_have_no_prompt():
    layout = example_map()
    layout.open_doors.add("closet-door")
    layout.world.devices.clear()
    for tile in [(16, 10), (24, 7), (10, 10)]:
        assert nearest_interaction(layout, (pygame.Vector2(tile) + (0.5, 0.5)) * TILE) is None


def test_nearest_fixture_in_players_room_wins():
    layout = example_map()
    layout.jacks["jack"] = (17, 9)
    layout.racks["rack"] = (18, 9)
    position = pygame.Vector2(17 * TILE - 1, 9.5 * TILE)
    assert nearest_interaction(layout, position).target_id == "jack"
    position.x = 18 * TILE + 1
    assert nearest_interaction(layout, position).target_id == "switch"
