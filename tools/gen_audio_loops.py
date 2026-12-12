"""Render PatchPanel's seamless eight-second room tones."""

import math
import struct
import wave
from collections.abc import Callable
from pathlib import Path
from random import Random

RATE = 22050
DURATION = 8
ASSETS = Path(__file__).resolve().parents[1] / "client" / "audio"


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

    if name == "roof_wind":
        return lambda t: (.37 + .15 * sine(t / 8) + .05 * sine(t / 2)) * (
            rumble(t) + .31 * air(t) + .18 * sine(196 * t + .7 * sine(t / 4))
        )

    def murmur(t: float) -> float:
        voices = 0.0
        for i, pitch in enumerate((119, 156, 196)):
            phase = pitch * t + .9 * sine(t * (1 + i / 4))
            syllable = (.5 + .5 * sine(t * (1.75 + i / 8) + i)) ** 2
            voices += syllable * (.12 * sine(phase) + .065 * sine(phase * 3) + .035 * sine(phase * 5))
        return voices + .13 * rumble(t)

    return murmur


def render(path: Path, sample: Callable[[float], float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray(DURATION * RATE * 2)
    for i in range(DURATION * RATE):
        struct.pack_into("<h", frames, 2 * i, round(30000 * sample(i / RATE)))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(frames)


def generate(root: Path) -> None:
    for name in ("server_fans", "hvac", "open_space_murmur", "roof_wind"):
        render(root / f"{name}.wav", ambience(name))


if __name__ == "__main__":
    generate(ASSETS)
