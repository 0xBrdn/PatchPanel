from pathlib import Path

import pytest
import yaml

from patchpanel.audio.backends import NullBackend
from patchpanel.audio.manifest import SoundBank
from patchpanel.core.loader import SchemaError


@pytest.fixture
def manifest(tmp_path: Path) -> Path:
    names = ["one.wav", "two.wav", "three.wav"]
    for name in names:
        (tmp_path / name).touch()
    path = tmp_path / "manifest.yaml"
    path.write_text(yaml.safe_dump({
        "assets": [dict(path=n, type="audio", license="CC0", source="fixture") for n in names],
        "sounds": [dict(id="step", category="sfx", files=names, gain=0.4),
                   dict(id="click", category="ui", files=names[:1])],
    }), encoding="utf-8")
    return path


def test_seeded_pools_load_on_first_use_and_share_cached_files(manifest: Path) -> None:
    backend = NullBackend()
    bank = SoundBank.from_manifest(manifest, backend, seed=17)
    assert backend.calls == []
    reference = SoundBank.from_manifest(manifest, NullBackend(), seed=17)
    steps = []
    for _ in range(20):
        bank.play("click")
        step = bank.play("step", loops=1)
        assert backend.calls[-1] == ("play", step, 0.4, 1)
        assert step == reference.play("step")
        steps.append(step)
    assert all(a != b for a, b in zip(steps, steps[1:]))
    loads = [call[1] for call in backend.calls if call[0] == "load"]
    assert sorted(loads) == sorted(set(steps) | {manifest.parent / "one.wav"})


@pytest.mark.parametrize("files", [[], ["one.wav", "one.wav"], ["../outside.wav"]])
def test_invalid_variations_fail_before_audio_loading(manifest: Path, files: list[str]) -> None:
    data = yaml.safe_load(manifest.read_text())
    data["sounds"][0]["files"] = files
    manifest.write_text(yaml.safe_dump(data))
    backend = NullBackend()
    with pytest.raises(SchemaError):
        SoundBank.from_manifest(manifest, backend)
    assert not backend.calls
