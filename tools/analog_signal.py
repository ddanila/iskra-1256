"""Generate reproducible mono PCM and decode it to a free-running millivolt source."""

from array import array
import math
from pathlib import Path
import random
import sys
import wave

HZ = 48000
TICKS = 10000000
PERIOD = 1904
OUT = Path("build/loader")


def voltage(name, mv, start=0, hz=HZ):
    path = OUT / (name + ".mv")
    path.write_text(f"MV1 {start} {hz} {len(mv)}\n" + " ".join(map(str, mv)))
    return path


def pcm(name, levels, start, noise=0, drift=0, ac=False, phase=0, gain=1):
    path = OUT / (name + ".wav")
    samples = array("h")
    rng = random.Random(1256)
    dc = 0
    for v in levels:
        if ac:
            dc += (v - dc) * (1 - math.exp(-2 * math.pi * 20 / HZ))
        value = (v - dc) * gain + rng.gauss(0, noise)
        samples.append(max(-32768, min(32767, round(value * 32767 / 5000))))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, HZ, 0, "NONE", "NONE"))
        f.writeframes(samples.tobytes())
    return convert(path, start + phase, drift)


def convert(path, start, drift=0):
    with wave.open(str(path), "rb") as f:
        if (
            f.getnchannels() != 1
            or f.getsampwidth() != 2
            or not 0 < f.getnframes() <= 4000000
        ):
            raise ValueError("expected mono PCM16, 1..4000000 samples")
        samples = array("h", f.readframes(f.getnframes()))
        if len(samples) != f.getnframes():
            raise ValueError("short audio")
        if sys.byteorder != "little":
            samples.byteswap()
        hz = round(f.getframerate() * (1 + drift))
    if start < 0 or not 0 < hz <= TICKS:
        raise ValueError("invalid timebase")
    return voltage(path.stem, [round(s * 5000 / 32768) for s in samples], start, hz)


def encode_levels(data):
    # Fixed symbol clock. No feedback from reads or data-dependent pacing.
    return [
        data[i * TICKS // (HZ * PERIOD)] * 10
        for i in range(math.ceil(len(data) * HZ * PERIOD / TICKS))
    ]


def modulation(mode):
    # 32 symbols, four ADC observations per symbol, offline decoder only.
    width = 2 if mode == "pam4" else 1
    pattern = [(i * 7 + i // 5) % (1 << width) for i in range(32)]
    levels = []
    for i in range(math.ceil(128 * HZ * PERIOD / TICKS)):
        x = i * TICKS / (HZ * PERIOD * 4)
        symbol = pattern[int(x)]
        if mode == "fsk":
            level = 1800 * math.sin(2 * math.pi * (1 + symbol) * (x - int(x)))
        else:
            level = (2 * symbol - ((1 << width) - 1)) * 600
        levels.append(level)
    return pattern, levels


def recover(mode, values):
    result = []
    for i in range(0, len(values), 4):
        a, b, c, d = values[i : i + 4]
        if mode == "fsk":
            result.append(int(abs(a - b + c - d) > math.hypot(a - c, b - d)))
        elif mode == "pam4":
            result.append(sum(a + b + c + d > 4 * t for t in (-1200, 0, 1200)))
        else:
            result.append(int(a + b + c + d > 0))
    return result
