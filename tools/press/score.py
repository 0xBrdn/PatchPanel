"""Crossfade • original 20-bar stereo score for the PatchPanel reveal."""

import wave
from pathlib import Path

import numpy as np

R = 48000
rng = np.random.default_rng(7630)
mix = np.zeros((40 * R, 2))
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
    strings(s, notes, 1 if full else 0.81, 3.98 if j == 18 else 2.38)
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
        low(s, root, 3.5 if j == 18 else 1.76, 0.75)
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
t = clock(40)
mix *= (ramp(t, 0.031) * ramp(40 - t, 1.26))[:, None]
mix = np.tanh(mix * 1.77)
with wave.open(str(Path("build/trailer/crossfade.wav")), "wb") as out:
    out.setparams((2, 2, R, 0, "NONE", "NONE"))
    out.writeframes(np.int16(mix * 29600 / abs(mix).max()).tobytes())
