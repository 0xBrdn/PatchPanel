"""Original stereo scores for the PatchPanel edits."""

import os
import wave
from pathlib import Path

import numpy as np

R = 48000
rng = np.random.default_rng(7630)
cut = os.getenv("PATCHPANEL_CUT", "original")
showcase = cut == "showcase"
duration = 69 if showcase else 40
mix = np.zeros((duration * R, 2))
send = mix.copy()


def clock(length):
    return np.arange(round(R * length)) / R


def hz(m):
    return 440 * 2.0 ** ((m - 69) / 12)


def wavelet(phase):
    return np.sin(2 * np.pi * phase)


def ramp(t, length):
    return 0.5 - 0.5 * np.cos(np.clip(t / length, 0, 1) * np.pi)


def add(s, x, vol, pan=0, wet=0.15):
    i = round(s * R)
    n = min(len(x), len(mix) - i)
    if n <= 0:
        return
    stereo = x[:n, None] * vol * np.sqrt([1 - pan, 1 + pan])
    mix[i : i + n] += stereo
    send[i : i + n] += stereo * wet


def wind(t, rate):
    return np.interp(
        t,
        np.arange(int(rate * t[-1]) + 2) / rate,
        rng.normal(size=int(rate * t[-1]) + 2),
    )


def key(start, note, vol=0.09, pan=0, length=1.2):
    t = clock(length)
    f = hz(note)
    p = f * t + 0.002 * wavelet(4.5 * t)
    x = (
        wavelet(p)
        + 0.36 * wavelet(p * 2.002) * np.exp(-5 * t)
        + 0.18 * wavelet(p * 3.004) * np.exp(-10 * t)
    )
    x += 0.04 * wavelet(p * 5.01) * np.exp(-19 * t)
    env = ramp(t, 0.008) * np.exp(-4.3 * t / length) * ramp(length - t, 0.19)
    add(start, x * env, vol, pan, 0.51)


def strings(s, notes, gain=1, length=2.28):
    t = clock(length)
    env = ramp(t, 0.28) * ramp(length - t, 0.61)
    for i, m in enumerate(notes):
        for d in [-1, 1]:
            q = rng.random()
            p = hz(m) * (1 + 0.0017 * d) * t + 0.009 * wavelet(0.54 * t + q) + q
            x = (
                wavelet(p)
                + 0.28 * wavelet(p * 2)
                + 0.087 * wavelet(p * 3)
                + 0.04 * wavelet(p * 5)
            )
            add(
                s,
                x * env * (0.88 + 0.12 * wavelet(0.36 * t + q)),
                0.040 * gain,
                d * 0.69,
                0.39,
            )


def low(s, m, length, gain=1):
    t = clock(length)
    p = hz(m) * t
    b = wavelet(p) + 0.33 * wavelet(p * 2) + 0.12 * wavelet(p * 3) * np.exp(-5 * t)
    add(
        s,
        b * ramp(t, 0.029) * ramp(length - t, 0.092) * np.exp(-0.6 * t / length),
        0.23 * gain,
        0,
        0,
    )


def beat(s, gain):
    t = clock(0.46)
    p = 48 * t + 2.35 * (1 - np.exp(-43 * t)) + 0.23 * (1 - np.exp(-226 * t))
    x = wavelet(p) * np.exp(-10 * t) + 0.065 * wind(t, 4100) * np.exp(-115 * t)
    add(s, x * ramp(t, 0.002) * ramp(0.46 - t, 0.08), 0.46 * gain, 0, 0.022)


def clap(s, gain):
    t = clock(0.29)
    env = (
        np.exp(-17 * t)
        + 0.41 * np.exp(-950 * (np.abs(t - 0.018)))
        + 0.34 * np.exp(-660 * np.abs(t - 0.032))
    )
    air = wind(t, 7400)
    air = air - np.roll(air, 12)
    x = wavelet(179 * t + 0.8 * (1 - np.exp(-38 * t))) * np.exp(-24 * t)
    add(
        s,
        ramp(t, 0.003) * ramp(0.29 - t, 0.075) * (x + 0.37 * air * env),
        0.103 * gain,
        0.04,
        0.5,
    )


def hat(s, g, p):
    t = clock(0.10)
    r = wind(t, 15800)
    add(
        s,
        (r - np.roll(r, 4)) * np.exp(-45 * t) * ramp(t, 0.004) * ramp(0.1 - t, 0.02),
        0.033 * g,
        p,
        0.14,
    )


def swell(s, length, volume):
    t = clock(length)
    amp = ramp(t, length) * ramp(length - t, 0.14)
    for d in [-1, 1]:
        air = wind(t, 1350) + 0.29 * wind(t, 4900)
        x = air - np.roll(air, 25)
        add(s, x * amp, volume, 0.83 * d, 0.3)


def cue(name, start, peak, pan=0, duration=None):
    """Resample the actual mono effects and trim only long room beds."""
    with wave.open(str(Path("client/audio") / (name + ".wav")), "rb") as wav:
        assert wav.getnchannels() == 1 and wav.getsampwidth() == 2
        rate = wav.getframerate()
        raw = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(float)
    t = clock(min(len(raw) / rate, duration or 40))
    sample = np.interp(t * rate, np.arange(len(raw)), raw)
    fade = min(0.35 if duration else 0.008, len(t) / (R * 6))
    add(
        start,
        sample / np.max(abs(sample)) * ramp(t, 0.002) * ramp(t[-1] - t, fade),
        peak,
        pan,
        0.04,
    )


def showcase_mix():
    for s in (0, 8, 16, 24, 32, 40, 48, 56, 62):
        for d, n in [(0, 74), (0.375, 69), (0.75, 72), (1.25, 65), (1.75, 64), (2, 62)]:
            key(s + d, n, 0.107, 0.24 if d < 1 else -0.24, 1.58)
    for s in (3.5, 8, 11, 16, 20, 23, 25, 31, 33, 35, 38, 44, 50, 53, 57.5, 60, 62):
        swell(s - 0.56, 0.6, 0.026)
    for s in (0, 8, 23, 33, 44, 53, 62):
        t = clock(1.35)
        drop = wavelet(40 * t + 8 * (1 - np.exp(-6 * t)))
        add(s, drop * ramp(t, 0.006) * np.exp(-3.9 * t), 0.30, 0, 0.33)
    for s in (3.5, 4.6, 5.7, 6.8, 38, 41, 48):
        cue("ui_click", s, 0.23)
    cue("server_fans", 8, 0.069, -0.2, 5.5)
    cue("rj45_click_in", 12.95, 0.43)
    for i in range(6):
        cue("step_carpet_" + str(i % 3 + 1), 13.56 + i * 0.34, 0.16, -0.3 + 0.1 * i)
    cue("rj45_click_in", 17.94, 0.43)
    cue("link_up", 18.28, 0.19)
    for start, count in [(20.38, 15), (28.18, 13), (55.18, 9)]:
        for i in range(count):
            cue(
                "key_mech_" + str(i % 3 + 1),
                start + 0.93 * i / count + rng.uniform(-0.01, 0.01),
                0.17,
                (-1) ** i * 0.14,
            )
        cue("ui_click", start + 1, 0.18)
    cue("siem_alert", 25.16, 0.145)
    cue("objective_complete", 31, 0.16)
    cue("hvac", 35, 0.06, 0.18, 6)
    for i in range(9):
        cue("step_tile_" + str(1 + i % 3), 44 + i * 0.24, 0.13, -0.45 + i * 0.1)
    cue("siem_alert", 45.4, 0.13)
    cue("alarm_security", 46.6, 0.089, 0, 1.23)
    cue("lift_close", 50.2, 0.27)
    cue("lift_travel", 50.6, 0.18, 0, 1.58)
    cue("lift_bell", 52.10, 0.17)
    cue("lift_open", 52.31, 0.23)
    cue("roof_wind", 52.8, 0.07, 0.15, 2.2)
    cue("badge_beep_ok", 56.44, 0.15)
    cue("objective_complete", 60, 0.17)
    for i, note in enumerate([62, 69, 74]):
        key(62 + i * 0.17, note, 0.13, (i - 1) * 0.52, 1.6)
    swell(64.25, 0.79, 0.024)
    strings(65, [50, 57, 60, 64, 65], 0.82, 3.8)
    beat(65, 1.05)
    low(65, 26, 3.8, 1.04)
    key(65.48, 74, 0.12, 0, 2.4)
    cue("rj45_click_in", 65.45, 0.29)


def after_hours():
    # Half-time opening, syncopated breaks, a lift interlude, then the final run.
    roots = [26, 26, 22, 26, 24, 29, 22, 24, 26, 26, 21, 21, 22, 24, 26, 29, 22, 24, 26]
    if showcase:
        roots = [
            26,
            22,
            29,
            24,
            26,
            22,
            29,
            24,
            26,
            26,
            22,
            24,
            26,
            29,
            22,
            24,
            26,
            21,
            22,
            24,
            26,
            21,
            22,
            24,
            26,
            21,
            22,
            24,
            26,
            29,
            22,
            26,
        ]
    last = len(roots) - 1
    breaks = (
        (0, 1, 4, 8, 11, 16, 17, 20, 21, 25, 30, 31)
        if showcase
        else (0, 1, 2, 9, 10, 11, 18)
    )
    for j, m in enumerate(roots):
        s = 2 * j
        third = 3 if m == 26 else 4
        chord = [m + 24, m + 31, m + 36, m + 36 + third, m + 38]
        strings(s, chord, 0.83, 3.8 if j == last else 2.15)
        if j in breaks:
            beat(s, 1.08)
            low(s, m, 3.6 if j == last else 1.77, 1.12)
            if j < 2:
                beat(s + 0.19, 0.41)
                beat(s + 1, 0.82)
                beat(s + 1.19, 0.31)
            continue
        for offset in (0, 0.75, 1.25) if j < 12 else (0, 0.375, 0.875, 1.25):
            beat(s + offset, 1.03 if offset == 0 else 0.84)
        for offset in (0.5, 1.5):
            clap(s + offset, 0.92)
        for i in range(16):
            if i % 2 or j >= 12:
                hat(
                    s + i * 0.125, 0.68 if i % 4 == 2 else 0.29, (-1) ** (i // 2) * 0.35
                )
        for offset, length, octave in [
            (0, 0.36, 0),
            (0.375, 0.23, 12),
            (0.75, 0.43, 0),
            (1.25, 0.33, 0),
            (1.75, 0.2, 12),
        ]:
            low(s + offset, m + octave, length, 1.06)
        for i, k in enumerate([0, 1, 2, 1, 3, 2, 1, 4]):
            key(s + i * 0.25, chord[k], 0.057, (-1) ** i * 0.52, 0.48)
    if showcase:
        showcase_mix()
        return
    for s in (4, 12, 24, 32, 36):
        for d, n in [(0, 74), (0.375, 69), (0.75, 72), (1.25, 65), (1.75, 64), (2, 62)]:
            key(s + d, n, 0.115, 0.22 if d < 1 else -0.22, 1.7)
    for s in (4, 6, 10, 13, 15.5, 18, 19.5, 21.5, 24, 26, 29, 31, 32.5, 34, 36):
        swell(s - 0.57, 0.64, 0.027)
    for s in (4, 6, 18, 19.5, 24, 32.5, 36):
        t = clock(1.35)
        drop = wavelet(40 * t + 8 * (1 - np.exp(-6 * t)))
        add(s, drop * ramp(t, 0.006) * np.exp(-3.9 * t), 0.31, 0, 0.33)
    cue("server_fans", 0, 0.057, -0.2, 3.95)
    cue("link_down", 0.09, 0.21)
    for i in range(1, 4):
        cue("ui_click", i, 0.15)
    cue("hvac", 6, 0.047, 0.18, 4)
    cue("siem_alert", 8.06, 0.115)
    for i in range(6):
        cue("step_carpet_" + str(1 + i % 3), 10.09 + i * 0.28, 0.14, -0.38 + 0.12 * i)
    cue("rj45_click_in", 12.02, 0.37)
    cue("link_up", 12.25, 0.18)
    for start, count in [(14, 8), (15.65, 14), (29.15, 10)]:
        for i in range(count):
            cue(
                "key_mech_" + str(i % 3 + 1),
                start + 0.93 * (i / count) + rng.uniform(-0.012, 0.012),
                0.157,
                (-1) ** i * 0.14,
            )
        cue("ui_click", start + 0.99, 0.18)
    cue("objective_complete", 18, 0.18)
    cue("lift_close", 21.64, 0.27)
    cue("lift_travel", 21.92, 0.17, 0, 1.65)
    cue("lift_bell", 23.35, 0.17)
    cue("lift_open", 23.56, 0.23)
    cue("roof_wind", 24, 0.062, 0.1, 2)
    for i in range(5):
        cue("ui_click", 26.16 + i * 0.53, 0.23, -0.65 + 0.325 * i)
    cue("badge_beep_ok", 30.39, 0.13)
    cue("objective_complete", 32.5, 0.165)
    cue("rj45_click_in", 36.48, 0.26)


def crossfade():
    chords = [
        (26, [50, 57, 60, 64, 65]),
        (22, [46, 53, 57, 60, 62]),
        (29, [48, 53, 57, 60, 67]),
        (24, [48, 55, 58, 62, 64]),
        (26, [50, 57, 60, 64, 65]),
        (22, [46, 53, 57, 60, 62]),
        (29, [48, 53, 57, 60, 67]),
        (24, [48, 55, 58, 62, 64]),
        (22, [46, 53, 57, 60, 62]),
        (24, [48, 55, 60, 62, 64]),
        (26, [50, 57, 60, 64, 65]),
        (21, [45, 52, 55, 57, 60]),
        (22, [46, 53, 57, 60, 62]),
        (24, [48, 55, 60, 62, 64]),
        (26, [50, 57, 60, 64, 65]),
        (29, [48, 53, 57, 60, 67]),
        (22, [46, 53, 57, 60, 62]),
        (24, [48, 55, 60, 62, 64]),
        (26, [50, 57, 60, 64, 65]),
    ]
    for j, (root, notes) in enumerate(chords):
        s = j * 2
        full = 2 <= j < 9 or 11 <= j < 18
        strings(s, notes, 1 if full else 0.81, 3.98 if j == last else 2.38)
        if full:
            for i, k in enumerate([1, 3, 2, 4, 0, 2, 3, 2]):
                if j in [8, 17] and i >= 5:
                    continue
                key(
                    s + i * 0.25 + 0.011 * (i % 2),
                    notes[k] + (12 if i in (0, 5) else 0),
                    0.058 if i % 2 == 0 else 0.039,
                    (-1) ** i * 0.46,
                    0.61,
                )
            for k in [0, 0.5, 1, 1.5]:
                if k == 1.5 and j in [8, 17]:
                    continue
                beat(s + k, 1)
                if k in (0.5, 1.5):
                    clap(s + k + 0.014, 0.94)
                hat(s + k + 0.25, 0.79, -0.29)
                if j >= 5:
                    hat(s + k + 0.387, 0.35, 0.47)
            for k, l, o in [
                (0, 0.645, 0),
                (0.75, 0.245, 12),
                (1, 0.42, 0),
                (1.49, 0.47, 0),
            ]:
                if k > 1 and j in [8, 17]:
                    continue
                low(s + k, root + o, l, 0.87 if k else 1)
        else:
            if j in [0, 1, 9, 10, 18]:
                beat(s, 0.8)
            low(s, root, 3.5 if j == last else 1.76, 0.75)
        if j in [0, 4, 10, 14, 18]:
            for off, m in [(0, 69), (0.375, 72), (0.75, 76), (1.5, 74)]:
                key(s + off, m, 0.099, -0.22 + 0.26 * off, 1.72)
        if j in [1, 5, 11, 15]:
            for off, m in [(0.25, 65), (0.75, 69), (1.25, 67)]:
                key(s + off, m, 0.087, 0.24, 1.32)
        if j in [6, 12, 16]:
            for off, m in [(0, 72), (0.5, 69), (1.25, 65)]:
                key(s + off, m, 0.081, -0.22, 1.53)
        if j in [7, 13, 17]:
            for off, m in [(0, 67), (0.75, 64), (1.0, 62)]:
                key(s + off, m, 0.085, 0.24, 1.46)
    for s in [2, 4, 8, 12, 18, 20, 22, 26, 30, 34, 36]:
        swell(s - 0.78, 0.87, 0.024 if s in [4, 20, 36] else 0.013)
    key(37.99, 62, 0.086, 0, 2)


alternate = os.getenv("PATCHPANEL_CUT") == "after-hours"
if alternate or showcase:
    after_hours()
else:
    crossfade()

# Diffuse stereo tails and a sparse dotted-eighth delay.
for delay, vol in [
    (0.372, 0.34),
    (0.752, 0.17),
    (1.13, 0.09),
    (0.084, 0.106),
    (0.153, 0.092),
    (0.249, 0.086),
]:
    amount = round(R * delay)
    mix[amount:] += send[:-amount, ::-1] * vol
for k in range(72):
    delay = rng.uniform(0.048, 1.6)
    i = int(delay * R)
    mix[i:] += (
        send[:-i, :: (-1) ** k] * rng.uniform(-1, 1) * 0.093 * np.exp(-1.6 * delay)
    )
t = clock(duration)
mix *= (ramp(t, 0.031) * ramp(duration - t, 1.26))[:, None]
mix = np.tanh(mix * 1.77)
with wave.open(
    str(
        Path("build/trailer")
        / (
            "showcase.wav"
            if showcase
            else "after-hours.wav"
            if alternate
            else "crossfade.wav"
        )
    ),
    "wb",
) as out:
    out.setparams((2, 2, R, 0, "NONE", "NONE"))
    out.writeframes(np.int16(mix * 29600 / abs(mix).max()).tobytes())
