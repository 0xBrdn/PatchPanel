from patchpanel.core.events import DoorAccessed, Event, EventBus


class CustomEvent(Event):
    pass


class ChildEvent(CustomEvent):
    pass


def test_typed_and_wildcard_listeners_run_in_subscription_order() -> None:
    bus = EventBus()
    calls: list[tuple[str, Event]] = []
    bus.subscribe(listener=lambda event: calls.append(("legacy", event)))
    bus.subscribe(CustomEvent, lambda event: calls.append(("typed", event)))
    bus.subscribe(Event, lambda event: calls.append(("all", event)))

    door = DoorAccessed("office", True)
    child = ChildEvent()
    bus.publish(door)
    bus.publish(child)

    assert calls == [
        ("legacy", door), ("all", door),
        ("legacy", child), ("typed", child), ("all", child),
    ]


def test_listener_added_during_dispatch_starts_with_next_event() -> None:
    bus = EventBus()
    received: list[CustomEvent] = []
    bus.subscribe(Event, lambda _: bus.subscribe(CustomEvent, received.append))

    bus.publish(CustomEvent())
    assert received == []

    next_event = CustomEvent()
    bus.publish(next_event)
    assert received == [next_event]
