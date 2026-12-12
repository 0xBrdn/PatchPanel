"""Regenerate PatchPanel's original mono PCM sound effects."""

import math
import struct
import wave
from dataclasses import dataclass
from pathlib import Path
from random import Random

RATE = 22050
OUTPUT = Path(__file__).resolve().parents[1] / "client" / "audio"


@dataclass(frozen=True)
class Pulse:
    start: float
    duration: float
    hz: float
    noise: float
    level: float
    sweep: float = 0


CUES = {
    "step_carpet": (Pulse(0, .13, 75, .32, .8, -24), Pulse(.07, .09, 58, .48, .3)),
    "step_tile": (Pulse(0, .07, 185, .36, .8, -45), Pulse(.064, .09, 110, .18, .52)),
    "step_metal": (Pulse(0, .1, 142, .35, .72), Pulse(.006, .19, 920, .06, .38), Pulse(.067, .12, 617, .12, .32)),
    "rj45_click_in": (Pulse(0, .032, 1300, .75, .5), Pulse(.032, .046, 2600, .42, .8)),
    "rj45_click_out": (Pulse(0, .052, 1750, .65, .68, -800), Pulse(.06, .065, 420, .78, .4)),
    "badge_beep_ok": (Pulse(0, .11, 880, 0, .65), Pulse(.09, .16, 1320, 0, .7)),
    "badge_beep_denied": (Pulse(0, .16, 330, .04, .75), Pulse(.18, .21, 233, .08, .74)),
    "door_open": (Pulse(0, .06, 610, .65, .7), Pulse(.06, .38, 170, .24, .48, 80)),
    "door_close": (Pulse(0, .22, 130, .25, .6, -45), Pulse(.16, .18, 68, .25, .92)),
    "key_mech": (Pulse(0, .031, 1670, .75, .72), Pulse(.042, .039, 748, .57, .41)),
    "alarm_security": tuple(Pulse(i * .24, .23, 680, 0, .75, 340) for i in range(3)),
    "siem_alert": (Pulse(0, .19, 1047, 0, .64), Pulse(.1, .26, 1568, 0, .4)),
    "lift_open": (Pulse(0, .058, 402, .64, .5), Pulse(.026, .32, 154, .47, .6, 125),
                  Pulse(.25, .12, 88, .28, .52, -45)),
    "lift_close": (Pulse(0, .31, 254, .52, .45, -105), Pulse(.255, .16, 92, .35, .9, -35),
                   Pulse(.29, .085, 384, .6, .32)),
    "lift_travel": (Pulse(0, .94, 54, .12, .68, 51), Pulse(.07, .79, 156, .2, .22, 111),
                    Pulse(.25, .68, 91, .21, .22, -32)),
    "lift_bell": (Pulse(0, .68, 988, 0, .58), Pulse(0, .47, 1982, 0, .13),
                  Pulse(.146, .82, 659, 0, .46), Pulse(.15, .55, 1319, 0, .12)),
    "link_up": (Pulse(0, .09, 760, 0, .5), Pulse(.055, .125, 1140, 0, .47)),
    "link_down": (Pulse(0, .12, 570, 0, .44), Pulse(.087, .14, 380, 0, .45)),
    "ui_click": (Pulse(0, .022, 1580, .55, .6), Pulse(.02, .03, 820, .4, .35)),
    "objective_complete": (Pulse(0, .08, 660, 0, .55), Pulse(.07, .14, 990, 0, .5), Pulse(.18, .12, 1320, 0, .35)),
}


def render(pulses: tuple[Pulse, ...], seed: str) -> bytes:
    rng = Random(seed)
    samples = [0.0] * math.ceil(RATE * max(p.start + p.duration for p in pulses))
    for pulse in pulses:
        offset = int(pulse.start * RATE)
        pitch = rng.uniform(.96, 1.04)
        filtered = 0.0
        for i in range(int(pulse.duration * RATE)):
            t = i / RATE
            phase = math.tau * pitch * (pulse.hz * t + .5 * pulse.sweep * t * t / pulse.duration)
            filtered += .5 * (rng.uniform(-1, 1) - filtered)
            tone = math.sin(phase) + .18 * math.sin(phase * 2.71)
            envelope = min(1.0, t / .002) * (1 - t / pulse.duration) ** 2
            samples[offset + i] += pulse.level * envelope * ((1 - pulse.noise) * tone + pulse.noise * filtered)
    scale = 27500 / max(1.0, max(map(abs, samples)))
    return struct.pack(f"<{len(samples)}h", *(round(sample * scale) for sample in samples))


def generate(root: Path) -> None:
    for cue, pulses in CUES.items():
        root.mkdir(parents=True, exist_ok=True)
        variants = 3 if cue.startswith("step_") or cue == "key_mech" else 1
        for index in range(variants):
            name = f"{cue}_{index + 1}" if variants > 1 else cue
            with wave.open(str(root / f"{name}.wav"), "wb") as stream:
                stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                stream.writeframes(render(pulses, name))


if __name__ == "__main__":
    generate(OUTPUT)
