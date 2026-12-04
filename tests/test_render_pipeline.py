from functools import partial

from patchpanel.ui.render.pipeline import DrawBuffer, Layer


def test_frame_orders_layers_and_sorts_objects_stably_by_depth() -> None:
    buffer = DrawBuffer()
    drawn: list[str] = []
    for layer in reversed(Layer):
        buffer.add(layer, layer.name, partial(drawn.append, layer.name), y=10)
    for name, y in (("near", 12), ("far", -2), ("tie", 10)):
        buffer.add(Layer.OBJECTS, name, partial(drawn.append, name), y=y)
    buffer.add(Layer.HUD, "menu", partial(drawn.append, "menu"), y=-1)
    expected = ["FLOOR", "DECALS", "far", "OBJECTS", "tie", "near", "ACTORS", "OVERLAYS", "LIGHTING", "HUD", "menu"]
    assert [cmd.name for cmd in buffer.ordered()] == expected
    assert drawn == []
    buffer.render()
    assert drawn == expected
