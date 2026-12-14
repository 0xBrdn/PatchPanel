"""Pulse • a forty-second, 150 BPM stereo score and synchronized game Foley.

Run from the repo root. All synth voices use cycles for phase and MIDI for pitch.
The tonal bus ducks on the kick. Foley stays in front of the music on its own bus.
"""

from pathlib import Path
import wave
import numpy as np

RATE = 48000
DURATION = 40
rng = np.random.default_rng(1287)
samples = DURATION * RATE
music, kit, room, fx = [np.zeros((samples, 2)) for _ in range(4)]
duck = np.ones(samples)


def clock(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def sin(phase):
    return np.sin(2 * np.pi * phase)


def fade(time, duration):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(time / duration, 0, 1))


def lay(bus, start, mono, level, pan=0, wet=0):
    a = round(start * RATE)
    n = min(len(mono), samples - a)
    stereo = mono[:n, None] * level * np.sqrt([1 - pan, 1 + pan])
    bus[a : a + n] += stereo
    if wet:
        room[a : a + n] += stereo * wet


def air(t, rate):
    points = int(t[-1] * rate) + 2
    return np.interp(t * rate, np.arange(points), rng.standard_normal(points))


def cue(start, name, peak, pan=0, length=10):
    with wave.open(str(Path("client/audio") / (name + ".wav")), "rb") as stream:
        assert stream.getsampwidth() == 2 and stream.getnchannels() == 1
        rate = stream.getframerate()
        raw = np.frombuffer(stream.readframes(stream.getnframes()), dtype="<i2").astype(
            float
        )
    t = clock(min(len(raw) / rate, length))
    sound = np.interp(t * rate, np.arange(len(raw)), raw)
    sound *= fade(t, 0.001) * fade(t[-1] - t, min(0.22, t[-1] * 0.07))
    lay(fx, start, sound, peak / np.max(abs(sound)), pan, 0.09)


def kick(s, gain=1):
    t = clock(0.41)
    pitch = 46 * t + 2.45 * (1 - np.exp(-43 * t)) + 0.29 * (1 - np.exp(-290 * t))
    x = sin(pitch) * np.exp(-10 * t) + 0.09 * air(t, 7000) * np.exp(-193 * t)
    lay(kit, s, np.tanh(x * 1.72) * fade(t, 0.0013) * fade(0.41 - t, 0.07), 0.51 * gain)
    a = round(s * RATE)
    d = 1 - 0.68 * gain * fade(t, 0.002) * (1 - fade(t, 0.22))
    duck[a : a + len(t)] = np.minimum(duck[a : a + len(t)], d)


def snap(s, gain):
    t = clock(0.29)
    claps = sum(np.exp(-85 * abs(t - k)) for k in (0.007, 0.016, 0.026))
    noise = air(t, 12500)
    body = sin(t * 184 + 0.9 * (1 - np.exp(-75 * t))) * np.exp(-28 * t)
    tone = body + 0.53 * sin(341 * t) * np.exp(-37 * t)
    transient = (noise - np.roll(noise, 15)) * (0.21 * claps + 0.29 * np.exp(-16 * t))
    lay(
        kit,
        s,
        (tone + transient) * fade(t, 0.001) * fade(0.29 - t, 0.05),
        0.213 * gain,
        0,
        0.26,
    )


def hat(s, gain, pan, open_hat=False):
    t = clock(0.17)
    metal = air(t, 16600)
    hiss = (metal - np.roll(metal, 3)) * np.exp((-25 if open_hat else -62) * t)
    lay(kit, s, hiss * fade(t, 0.002) * fade(0.17 - t, 0.04), 0.046 * gain, pan, 0.15)


def bass(s, note, length, grit):
    t = clock(length)
    p = hz(note) * t
    # A centered sub and a stereo, detuned pair audible on small speakers.
    env = fade(t, 0.009) * fade(length - t, 0.046)
    lay(music, s, sin(p) * env, 0.255)
    for side in (-1, 1):
        q = p * (2 + 0.008 * side)
        growl = (
            sin(q + grit * 0.12 * sin(p * 2) * np.exp(-6 * t))
            + 0.33 * sin(q * 2)
            + 0.19 * sin(3 * q)
        )
        lay(music, s, env * np.tanh(growl * 1.42), 0.074, side * 0.56)


def pad(s, notes, length, level):
    t = clock(length)
    env = fade(t, 0.14) * fade(length - t, 0.39)
    for note in notes:
        for side in (-1, 1):
            p = rng.random() + hz(note) * (1 + 0.002 * side) * t
            v = sin(p) + 0.32 * sin(2 * p) + 0.2 * sin(3 * p) + 0.11 * sin(4 * p)
            lay(music, s, v * env, level * 0.032, 0.78 * side, 0.5)


def bell(s, note, level, pan, length=0.63):
    t = clock(length)
    p = hz(note) * t
    v = sin(p + 0.08 * sin(p * 2.003) * np.exp(-12 * t)) + 0.27 * sin(
        p * 2.004
    ) * np.exp(-6 * t)
    lay(
        music,
        s,
        v * fade(t, 0.004) * fade(length - t, 0.08) * np.exp(-3.4 * t / length),
        level,
        pan,
        0.56,
    )


def lead(s, note, length, level):
    t = clock(length)
    gate = fade(t, 0.017) * fade(length - t, 0.05) * (0.61 + 0.39 * np.exp(-7 * t))
    for side in (-1, 1):
        p = (
            hz(note) * t * (1 + 0.0028 * side)
            + 0.013 * sin(5 * t)
            - 0.21 * (1 - np.exp(-58 * t))
        )
        # The filter closes after each chord attack.
        v = sin(p)
        for h in (2, 3, 4, 5, 6, 7, 8):
            v += (1.0 / h) * sin(p * h) * np.exp(-h * 1.65 * t)
        lay(music, s, gate * np.tanh(v * 1.24), level * 0.085, 0.61 * side, 0.4)


def rise(s, length, amount):
    t = clock(length)
    for side in (-1, 1):
        h = air(t, 4300) + 0.23 * air(t, 12600)
        lay(
            fx,
            s - length,
            (h - np.roll(h, 13)) * fade(t, length) * fade(length - t, 0.055),
            amount,
            side * 0.86,
            0.24,
        )


def downbeat(s):
    t = clock(1.48)
    x = sin(42 * t + 6 * (1 - np.exp(-8 * t))) + 0.24 * sin(
        84 * t + 5 * (1 - np.exp(-8 * t))
    )
    lay(kit, s, x * fade(t, 0.004) * np.exp(-3.6 * t), 0.29, 0, 0.12)
    for pan in (0.85, -0.85):
        layer = air(t, 2600) + 0.23 * air(t, 12500)
        lay(fx, s, layer * np.exp(-4.3 * t) * fade(t, 0.012), 0.055, pan, 0.48)


# F minor / Db maj9 / Ab / Eb sus. Muted opening and half-time camera break.
harmony = {
    29: (53, 60, 65, 68, 72),
    25: (53, 56, 60, 63, 68),
    32: (51, 56, 60, 63, 72),
    27: (51, 55, 58, 65, 70),
    24: (51, 55, 60, 62, 67),
}
roots = [
    29,
    29,
    25,
    27,
    29,
    25,
    32,
    27,
    29,
    25,
    32,
    27,
    29,
    24,
    29,
    29,
    25,
    27,
    24,
    24,
    25,
    27,
    29,
    29,
]
for bar, root in enumerate(roots):
    s = bar * 1.6
    notes = harmony[root]
    pad(s, notes, 3.18 if bar == 23 else 1.91, 0.54 if bar in (0, 1, 18, 19) else 1.01)
    if bar == 0:
        bass(0.04, 29, 1.05, 0.14)
        continue
    if bar in (1, 2, 3, 6, 13, 18, 19, 23):
        if bar != 19:
            kick(s, 0.81)
            bass(s, root, 2.77 if bar == 23 else 1.46, 0.38)
        if bar in (1, 2, 3, 6, 13):
            kick(s + 0.19, 0.42)
            snap(s + 0.8, 0.72)
        continue
    dark = 14 <= bar < 18
    kicks = [0, 0.3, 0.7, 1.0] if dark else [0, 0.4, 0.8, 1.2]
    if bar in (5, 10, 17, 22):
        kicks = [0, 0.4, 0.7, 1.1]
    for num, o in enumerate(kicks):
        kick(s + o, 0.99 if num == 0 else 0.87)
    for o in [0.8] if dark else [0.4, 1.2]:
        snap(s + o + 0.007, 1.04)
    for k in range(16):
        if k % 2 == 0 or dark or bar >= 20:
            hat(
                s + k * 0.1 + 0.006 * (k % 2),
                0.93 if k % 4 == 2 else 0.28,
                (-1) ** (k // 2) * 0.49,
                k % 4 == 2,
            )
    if dark:
        pattern = [(0, 0.46, 0), (0.5, 0.17, 12), (0.7, 0.57, 0), (1.3, 0.28, 7)]
    else:
        pattern = [
            (0, 0.29, 0),
            (0.31, 0.24, 0),
            (0.6, 0.16, 12),
            (0.8, 0.35, 0),
            (1.2, 0.19, 7),
            (1.4, 0.19, 12),
        ]
    for o, length, shift in pattern:
        bass(s + o, root + shift, length, 1.18 if dark else 0.55)
    for k, v in enumerate([0, 2, 1, 3, 0, 2, 4, 3]):
        if not dark or k % 2 == 0:
            bell(
                s + 0.2 * k,
                notes[v],
                0.048 if k % 2 == 0 else 0.037,
                0.48 * (-1) ** k,
                0.39,
            )
    if bar in (5, 9, 17, 21):
        for k in range(4):
            snap(s + 1.4 + k * 0.05, 0.15 + k * 0.104)

# The short four-note tap returns as a full synth hook at the roof reveal.
for s in (1.6, 6.4, 12.8, 20.8, 25.6, 32, 36.8):
    for o, n in [(0, 72), (0.3, 68), (0.6, 75), (0.8, 77)]:
        bell(s + o, n - 12 if s == 25.6 else n, 0.094, o - 0.4, 1.27)
for s in (6.4, 12.8, 32):
    for off, n, d in [
        (0, 65, 0.27),
        (0.3, 68, 0.22),
        (0.6, 72, 0.59),
        (1.2, 70, 0.34),
        (1.6, 68, 0.58),
        (2.2, 63, 0.57),
        (2.8, 65, 0.35),
    ]:
        lead(s + off, n, d, 0.92 if s == 32 else 0.7)
for s in (1.6, 3.2, 6.4, 9.6, 14.4, 19.2, 22.4, 27.2, 32, 36.8):
    downbeat(s)
for s in (
    1.17,
    3.2,
    6.4,
    9.6,
    11.2,
    14.4,
    16.8,
    19.2,
    22.4,
    24,
    27.2,
    29.52,
    32,
    35.2,
    36.8,
):
    rise(s, 0.92 if s in (6.4, 22.4, 32, 36.8) else 0.43, 0.043 if s != 1.17 else 0.021)

# In-game effects are trimmed to the visible gesture.
cue(0, "server_fans", 0.082, -0.25, 1.18)
cue(1.185, "rj45_click_in", 0.53)
cue(1.33, "link_up", 0.124, 0.21)
cue(3.2, "open_space_murmur", 0.055, -0.25, 2.4)
cue(5.58, "server_fans", 0.12, 0.34, 0.82)
for i in range(4):
    cue(6.4 + i * 0.8, "ui_click", 0.2, -0.48 + 0.32 * i)
for i in range(6):
    cue(11.28 + i * 0.253, "step_carpet_" + str(1 + i % 3), 0.145, -0.31 + 0.118 * i)
cue(14.03, "rj45_click_in", 0.39)
for s, n, span in ((14.88, 14, 0.62), (19.21, 12, 0.87)):
    for i in range(n):
        cue(
            s + i * span / n + rng.uniform(-0.009, 0.009),
            "key_mech_" + str(i % 3 + 1),
            0.16,
            (-1) ** i * 0.14,
        )
    cue(s + span + 0.08, "ui_click", 0.16)
cue(16.82, "siem_alert", 0.132)
cue(20.8, "objective_complete", 0.161)
cue(23.98, "badge_beep_ok", 0.118)
for i in range(7):
    cue(24.06 + i * 0.31, "step_tile_" + str(1 + i % 3), 0.14, 0.28 - 0.08 * i)
cue(26.42, "ui_click", 0.24, 0.19)
cue(27.93, "siem_alert", 0.155)
cue(28.84, "alarm_security", 0.103, 0, 0.74)
cue(29.62, "lift_close", 0.31)
cue(29.92, "lift_travel", 0.16, 0, 1.63)
cue(31.44, "lift_bell", 0.19)
cue(31.61, "lift_open", 0.21)
cue(32, "roof_wind", 0.067, 0.36, 2.35)
cue(37.09, "rj45_click_in", 0.34)
bell(38.4, 65, 0.113, 0, 1.47)

# Automated stops before the connector and lift. Sparse stereo reflections
# are generated from the sends, never from the entire drum bus.
t = clock(DURATION)
for start, end in ((1.08, 1.51), (21.93, 22.37), (29.54, 31.70), (36.53, 36.79)):
    duck *= 1 - 0.84 * fade(t - start, 0.047) * fade(end - t, 0.12)
master = fx + kit + music * duck[:, None]
for delay, g in ((0.27, 0.23), (0.403, 0.134), (0.608, 0.102), (0.807, 0.079)):
    d = round(delay * RATE)
    master[d:] += room[:-d, ::-1] * g
for i in range(52):
    delay = rng.uniform(0.033, 1.37)
    d = round(delay * RATE)
    master[d:] += (
        room[:-d, :: (-1) ** i] * rng.uniform(-1, 1) * 0.074 * np.exp(-1.96 * delay)
    )
master *= (fade(t, 0.016) * fade(DURATION - t, 0.64))[:, None]
master = np.tanh(master * 1.41)
with wave.open("build/trailer/pulse.wav", "wb") as out:
    out.setparams((2, 2, RATE, 0, "NONE", "NONE"))
    out.writeframes(np.int16(master * 28800 / abs(master).max()).tobytes())
