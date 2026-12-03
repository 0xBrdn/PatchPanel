from patchpanel.core.rng import RandomStreams


def test_named_sequences_replay_independently_of_other_streams() -> None:
    original = RandomStreams(42)
    replay = RandomStreams(42)
    expected = [original.stream("patrol").getrandbits(64) for _ in range(4)]

    patrol = replay.stream("patrol")
    actual = []
    for _ in expected:
        replay.stream("traffic").random()
        actual.append(patrol.getrandbits(64))

    assert actual == expected
    assert patrol is replay.stream("patrol")


def test_seed_and_name_both_affect_the_sequence() -> None:
    sample = RandomStreams(42).stream("patrol").getrandbits(128)
    assert RandomStreams(43).stream("patrol").getrandbits(128) != sample
    assert RandomStreams(42).stream("traffic").getrandbits(128) != sample
