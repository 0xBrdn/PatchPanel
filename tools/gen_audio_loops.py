"""Render PatchPanel's four-bar music stems and seamless room tones."""

import math
import struct
import wave
from collections.abc import Callable
from pathlib import Path
from random import Random

RATE = 22050
BAR = 2
DURATION = 4 * BAR
ASSETS = Path(__file__).resolve().parents[1] / "assets"


def sine(cycles: float) -> float:
    return math.sin(math.tau * cycles)


def noise_band(seed: str, frequency: int) -> Callable[[float], float]:
    rng = Random(seed)
    points = [rng.uniform(-1, 1) for _ in range(DURATION * frequency)]
    points.append(points[0])

    def sample(time: float) -> float:
        index, fraction = divmod(time * frequency, 1)
        weight = fraction * fraction * (3 - 2 * fraction)
        i = int(index)
        return points[i] + weight * (points[i + 1] - points[i])

    return sample


def ambience(name: str) -> Callable[[float], float]:
    air = noise_band(name, 4300)
    rumble = noise_band(name + "-low", 340)
    if name == "server_fans":
        return lambda t: (.17 * sine(182 * t + .18 * sine(t / 4)) + .07 * sine(364 * t)
                          + .42 * air(t)) * (.84 + .12 * sine(2.5 * t))
    if name == "hvac":
        return lambda t: .11 * sine(50 * t) + (.46 + .08 * sine(t / 8)) * rumble(t) + .08 * air(t)

    def murmur(t: float) -> float:
        voices = 0.0
        for i, pitch in enumerate((119, 156, 196)):
            phase = pitch * t + .9 * sine(t * (1 + i / 4))
            syllable = (.5 + .5 * sine(t * (1.75 + i / 8) + i)) ** 2
            voices += syllable * (.12 * sine(phase) + .065 * sine(phase * 3) + .035 * sine(phase * 5))
        return voices + .13 * rumble(t)

    return murmur


def music(stem: str, t: float) -> float:
    bar = int(t // BAR)
    root = (50, 46, 53, 48)[bar]
    beat = t % BAR
    if stem == "explore":
        notes, length, offset = (0, 7, 12, 7), .5, 12
    elif stem == "tension":
        notes, length, offset = (0, 7, 0, 10, 0, 7, 3, 7), .25, 0
    elif stem == "critical":
        notes, length, offset = (0, 0, 7, 3), .5, -12
    else:
        notes, length, offset = (7, 3), 1.0, 12
    step = int(beat / length)
    age = beat - step * length
    frequency = 440 * 2 ** ((root + notes[step] + offset - 69) / 12)
    envelope = math.sin(math.pi * age / length) ** 2
    phase = age * frequency
    tone = .45 * sine(phase) + .12 * sine(2 * phase)
    if stem == "critical":
        tone += .22 * sine(3 * phase) + .1 * sine(5 * phase)
    return envelope * tone


def render(path: Path, sample: Callable[[float], float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray(DURATION * RATE * 2)
    for i in range(DURATION * RATE):
        struct.pack_into("<h", frames, 2 * i, round(30000 * sample(i / RATE)))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(frames)


def generate(root: Path) -> None:
    for name in ("server_fans", "hvac", "open_space_murmur"):
        render(root / "sounds" / "ambience" / f"{name}.wav", ambience(name))
    for stem in ("explore", "tension", "critical", "calm_after"):
        render(root / "music" / f"music_{stem}.wav", lambda t: music(stem, t))


if __name__ == "__main__":
    generate(ASSETS)
