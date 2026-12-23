"""Experimental 005-33 CRB pulse recording and recovery. No historical format claim."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Keep the hardware submodule clean on ROM replay.
if __name__ == "__main__" and sys.prefix == sys.base_prefix:
    local = ROOT / ".venv/bin/python"
    if local.exists():
        os.execv(local, [str(local), *sys.argv])
try:
    import numpy as np
except ImportError:
    raise SystemExit("Install numpy in the project .venv to use cassette tools") from None

CRB = ROOT / "build/cassette/crb"
ZONE = 256
SLOTS = 10 * ZONE + 1
LIMIT = 1024 * 1024
PROFILE = "synthetic 005-33 CRB v1, historical framing unverified"


def codec(operation, data, order, parity):
    if not CRB.exists() or any(
        (ROOT / src).stat().st_mtime > CRB.stat().st_mtime
        for src in ("cosim/crb.c", "third_party/dac-emulation/machines/iskra1256/crb.h")
    ):
        subprocess.run(["make", "-s", "build/cassette/crb"], cwd=ROOT, check=True)
    return subprocess.check_output([CRB, operation, order, parity], input=data)


def tap(path):
    if path.stat().st_size > LIMIT or path.stat().st_size % ZONE:
        raise ValueError("Expected whole 256-byte zones, at most 1 MiB")
    return path.read_bytes()


def encode(
    data,
    path,
    *,
    rate=48000,
    order="msb",
    parity="even",
    noise=0.0,
    drift=0.0,
    skew=0.0,
    seed=1256,
    analog=False,
    swap=False,
    reverse=False,
):
    """Emit the drive playback port as PCM. Time perturbations use a fixed seed."""
    if len(data) % ZONE or len(data) > LIMIT:
        raise ValueError("Invalid TAP size")
    if not (
        16000 <= rate <= 192000
        and 0 <= noise <= 0.15
        and abs(drift) <= 0.05
        and abs(skew) <= 120
    ):
        raise ValueError("Rate 16000..192000, noise 0..0.15, drift ±0.05, skew ±120 us")
    rng = np.random.default_rng(seed)
    stream = codec("encode", data, order, parity)
    offsets = range(0, len(stream), SLOTS - 1)
    lead = round(rate * 0.165)  # 33 mm minimum from marker, nominal speed
    gap = round(rate * 0.060)  # model choice, stop and start
    width = round(rate * 0.000210)
    samples = np.arange(width)
    shape = np.sin(np.pi * (samples + 0.5) / width) if analog else np.ones(width)
    with path.open("xb") as file, wave.open(file, "wb") as w:
        w.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        w.writeframesraw(bytes(lead * 4))
        for pos in reversed(offsets) if reverse else offsets:
            symbols = np.frombuffer(
                stream[pos : pos + SLOTS - 1] + b"\x03", dtype=np.uint8
            )
            intervals = (
                rate * 0.0005 * (1 + drift * np.sin(np.arange(SLOTS) * 2 * np.pi / 800))
            )
            at = np.rint(np.cumsum(intervals)).astype(int)
            y = np.zeros((at[-1] + gap + width, 2))
            for ch in range(2):
                start = at[(symbols & (1 << ch)) != 0] + (
                    round(skew * rate / 1e6) if ch else 0
                )
                y[start[:, None] + samples, ch ^ swap] = -shape
            if noise:
                y += rng.normal(0, noise, y.shape)
            if reverse:
                y = y[::-1]
            w.writeframesraw(np.clip(y * 24000, -32768, 32767).astype("<i2").tobytes())
        w.writeframes(bytes(lead * 4))
    return {
        "profile": PROFILE,
        "zones": len(offsets),
        "rate": rate,
        "order": order,
        "parity": parity,
        "sha256": hashlib.sha256(data).hexdigest(),
        "seed": seed,
        "skew_us": skew,
        "drift": drift,
        "noise": noise,
        "analog": analog,
        "swap": swap,
        "reverse": reverse,
    }


def pcm(raw, width, channels):
    if width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        values = ((b[:, 2] << 24) | (b[:, 1] << 16) | (b[:, 0] << 8)) >> 8
    elif width == 1:
        values = np.frombuffer(raw, np.uint8).astype(float) - 128
    else:
        values = np.frombuffer(raw, "<i" + str(width))
    return values.astype(float).reshape(-1, channels) / (1 << (8 * width - 1))


def pulses(path, plot=None):
    """Chunked, two pass DC and peak estimation. Detect either polarity per track."""
    with wave.open(str(path), "rb") as w:
        ch, width, rate, frames = w.getparams()[:4]
        if ch not in (1, 2) or width not in (1, 2, 3, 4) or not 16000 <= rate <= 192000:
            raise ValueError("Expected mono or stereo 8/16/24/32-bit PCM, 16–192 kHz")
        if not frames:
            raise ValueError("No audio frames")

        def blocks():
            w.rewind()
            for start in range(0, frames, rate * 4):
                size = min(rate * 4, frames - start)
                raw = w.readframes(size)
                if len(raw) != size * width * ch:
                    raise ValueError("Truncated WAV data")
                yield start, pcm(raw, width, ch)

        # The return-to-bias gap occupies more than half of each track.
        histogram = np.zeros((ch, 2048), dtype=np.int64)
        clipped = np.zeros(ch, dtype=np.int64)
        for _, x in blocks():
            clipped += (np.abs(x) >= 1 - 2 ** (1 - 8 * width)).sum(axis=0)
            for i in range(ch):
                histogram[i] += np.bincount(
                    ((x[:, i] + 1) * 1024).astype(int), minlength=2048
                )

        def quantile(p):
            return (
                np.argmax(histogram.cumsum(axis=1) >= p * frames, axis=1) + 0.5
            ) / 1024 - 1

        dc = quantile(0.5)
        low, high = dc - quantile(0.005), quantile(0.995) - dc
        sign = np.where(low >= high, -1, 1)
        peak = np.maximum(low, high)
        threshold = np.maximum(0.003, peak * 0.49)
        state = np.zeros(ch, bool)
        edges = [[] for _ in range(ch)]
        plotted = False
        for start, x in blocks():
            active = (x - dc) * sign > threshold
            if plot and not plotted and active.any():
                first = max(0, int(np.argmax(active.any(axis=1))) - int(0.001 * rate))
                trace_plot(plot, x[first : first + round(rate * 0.009)], rate)
                plotted = True
            for i in range(ch):
                toggles = np.flatnonzero(np.diff(active[:, i], prepend=state[i]))
                if len(toggles):
                    edges[i].append(toggles + start)
                state[i] = active[-1, i]
        tracks = []
        info = []
        for i in range(ch):
            e = np.concatenate(edges[i]) if edges[i] else np.array([], int)
            pairs = e[: len(e) // 2 * 2].reshape(-1, 2)
            lengths = (pairs[:, 1] - pairs[:, 0]) * 1e6 / rate
            keep = (lengths >= 65) & (lengths <= 340)
            times = pairs[keep].mean(axis=1) * 1e6 / rate
            tracks.append(times)
            info.append(
                {
                    "dc": round(float(dc[i]), 4),
                    "polarity": int(sign[i]),
                    "peak": round(float(peak[i]), 4),
                    "clipped": int(clipped[i]),
                    "pulses": len(times),
                    "rejected": int((~keep).sum() + len(e) % 2),
                }
            )
    return tracks, {"profile": PROFILE, "tracks": info, "rate": rate, "frames": frames}


def trace_plot(path, samples, rate):
    with path.open("x") as f:
        print('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 280">', file=f)
        print('<rect width="960" height="280" fill="#152622"/>', file=f)
        for i, channel in enumerate(samples.T):
            y = 76 + i * 126
            points = " ".join(
                f"{20 + n * 920 / len(samples):.2f},{y - v * 52:.2f}"
                for n, v in enumerate(channel)
            )
            print(
                f'<text x="20" y="{y - 46}" fill="white">Track {i + 1} · {rate} Hz</text>'
                f'<polyline points="{points}" stroke="#c1f3a5" fill="none"/>',
                file=f,
            )
        print("</svg>", file=f)


def cells(tracks):
    # Either channel can lead. Resolve simultaneous marks before fitting timing.
    times = np.concatenate(tracks)
    wires = np.repeat(np.arange(1, len(tracks) + 1), [len(t) for t in tracks])
    order = np.argsort(times)
    t, b = times[order], wires[order]
    if not len(t):
        return t, b, 0.0
    together = np.flatnonzero((np.diff(t) <= 165) & (np.diff(b) != 0))
    # Do not let an ambiguous triple collapse into a separator.
    if len(together) > 1:
        bad = np.diff(together) == 1
        together = together[~(np.r_[bad, False] | np.r_[False, bad])]
    # Estimate static inter-track delay from separators only. Keep the
    # individual timing residuals for the subsequent dropout check.
    delta = (t[together + 1] - t[together]) * np.where(b[together] == 1, 1, -1)
    skew = float(np.median(delta)) if len(delta) else 0.0
    t[b == 2] -= skew
    b[together] = 3
    t[together] = (t[together] + t[together + 1]) / 2
    keep = np.ones(len(t), bool)
    keep[together + 1] = False
    return t[keep], b[keep], skew


def recover(
    path,
    *,
    order="msb",
    parity="even",
    direction="auto",
    channels="auto",
    plot=None,
    transitions=None,
    allow_clipped=False,
    expected=None,
):
    tracks, report = pulses(path, plot)
    times, symbols, skew = cells(tracks)
    report["estimated_skew_us"] = round(skew, 2)
    if transitions:
        with transitions.open("x") as f:
            print("time_us,asserted_tracks", file=f)
            for time, symbol in zip(times, symbols):
                print(f"{time:.2f},{symbol}", file=f)
    report.update(order=order, parity=parity, zones=[], candidates=[], errors=[])
    errors = report["errors"]
    if (
        expected == hashlib.sha256(b"").hexdigest()
        and not len(times)
        and len(tracks) == 2
        and all(c["peak"] == 0 and not c["rejected"] for c in report["tracks"])
    ):
        report["confidence"] = "empty input confirmed by external digest only"
        return b"", report
    if len(tracks) != 2 or not all(len(t) for t in tracks):
        errors.append("Both CRB tracks required. Channel statistics retained.")
    if not allow_clipped and any(c["clipped"] for c in report["tracks"]):
        errors.append("Clipped input. Inspect before using --allow-clipped.")
    if not len(times):
        errors.append("No usable pulses")
        return None, report
    cuts = np.flatnonzero(np.diff(times) > 10000) + 1
    for start, stop in zip(np.r_[0, cuts], np.r_[cuts, len(times)]):
        t = times[start:stop]
        b = symbols[start:stop]
        invalid = np.flatnonzero(np.abs(np.diff(t) - 500) > 120)
        record = {
            "start_us": round(t[0]),
            "end_us": round(t[-1]),
            "cells": len(b),
            "interval_us": round(float(np.median(np.diff(t))), 2)
            if len(t) > 1
            else None,
            "timing_faults": invalid.tolist(),
        }
        report["zones"].append(record)
        if len(b) != SLOTS or len(invalid):
            errors.append(
                f"Zone {len(report['zones'])}: missing, extra or mistimed cells"
            )
            record["observed"] = bytes(b.astype("u1")).hex()
            continue
        if not np.all((b == 3) == (np.arange(SLOTS) % 10 == 0)):
            errors.append(f"Zone {len(report['zones'])}: separator mismatch")
            record["observed"] = bytes(b.astype("u1")).hex()
    if len(report["zones"]) * 256 > LIMIT:
        errors.append("TAP limit exceeded")
    if errors:
        report["observed"] = bytes(symbols.astype("u1")).hex()
        return None, report
    options = {}
    groups = symbols.reshape(-1, SLOTS)
    for way in ("forward", "reverse"):
        if direction not in ("auto", way):
            continue
        for mapping in ("normal", "swap"):
            if channels not in ("auto", mapping):
                continue
            marks = groups if way == "forward" else groups[::-1, ::-1]
            if mapping == "swap":
                marks = np.where(marks == 3, 3, 3 - marks)
            stream = marks[:, :-1].astype("u1").tobytes()
            faults = np.flatnonzero(
                ((marks[:, :-1].reshape(-1, 10) == 1).sum(axis=1) % 2)
                != (parity == "odd")
            )
            row = {"direction": way, "channels": mapping, "parity_errors": len(faults)}
            report["candidates"].append(row)
            if len(faults):
                row["bad_bytes"] = faults[:32].tolist()
                continue
            data = codec("decode", stream, order, parity)
            row["sha256"] = hashlib.sha256(data).hexdigest()
            row["program_markers"] = data.startswith(b"\x01\x1f") and data[-256] == 0x1C
            options.setdefault(data, []).append(row)
    if expected is not None:
        options = {
            data: rows
            for data, rows in options.items()
            if rows[0]["sha256"] == expected
        }
        if not options:
            errors.append("No candidate matches the supplied SHA-256")
    if len(options) > 1:
        marked = {
            data: rows for data, rows in options.items() if rows[0]["program_markers"]
        }
        if len(marked) == 1:
            report["orientation_basis"] = (
                "Unique 01 1F header and final 1C zone. Verify by ROM load."
            )
            options = marked
    if len(options) > 1:
        errors.append(
            "Ambiguous direction. Select --direction forward or reverse after inspection."
        )
    elif not options and not errors:
        errors.append("No parity-consistent interpretation")
    if errors:
        report["observed"] = bytes(symbols.astype("u1")).hex()
        return None, report
    data, rows = next(iter(options.items()))
    for i, zone in enumerate(report["zones"]):
        index = i if rows[0]["direction"] == "forward" else len(report["zones"]) - 1 - i
        zone["logical_index"] = index
        zone["sha256"] = hashlib.sha256(
            data[index * ZONE : (index + 1) * ZONE]
        ).hexdigest()
    report.update(
        selected=rows,
        confidence="complete framing and parity under selected hypothesis",
    )
    return data, report


def verify(path, kib, run, keys):
    if __package__:
        from .console import command, display
        from .console import encode as contacts
    else:
        from console import command, display
        from console import encode as contacts
    data = tap(path)
    if not data or data[:2] != b"\x01\x1f" or data[-256] != 0x1C:
        raise ValueError("Expected one program with 01 1F opening and 1C closing zone")
    if not all(Path(f).exists() for f in command()):
        subprocess.run(["make", "-s", "functional"], cwd=ROOT, check=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(
        ISKRA_TAPE_IN=str(path), ISKRA_RAM_KIB=str(kib), ISKRA_TAPE_MODEL="transport"
    )
    commands = ["ВВОДП(,)"] + (["СЧЕТ", *keys] if run else [])
    proc = subprocess.run(
        command(),
        input=b"".join(map(contacts, commands)),
        env=env,
        capture_output=True,
        timeout=60,
        check=False,
    )
    screen = display(proc.stdout)
    trace = proc.stderr.decode()
    if proc.returncode or "OШИБKA" in screen or f"position={len(data)} " not in trace:
        raise ValueError("ROM replay failed: " + screen[-160:] + trace[-180:])
    return {
        "result": "replayed" if run else "loaded",
        "zones": len(data) // ZONE,
        "sha256": hashlib.sha256(data).hexdigest(),
        "screen": screen,
        "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    for name in ("inspect", "decode", "encode", "verify"):
        sub = modes.add_parser(name)
        sub.add_argument("input", type=Path)
        sub.add_argument("--report", type=Path)
        if name in ("encode", "decode"):
            sub.add_argument("-o", "--output", type=Path, required=True)
        if name != "verify":
            sub.add_argument("--order", choices=("msb", "lsb"), default="msb")
            sub.add_argument("--parity", choices=("even", "odd"), default="even")
        if name in ("inspect", "decode"):
            sub.add_argument(
                "--direction", choices=("auto", "forward", "reverse"), default="auto"
            )
            sub.add_argument(
                "--channels", choices=("auto", "normal", "swap"), default="auto"
            )
            sub.add_argument("--expected", help="Expected SHA-256 of logical TAP bytes")
            sub.add_argument("--plot", type=Path)
            sub.add_argument("--transitions", type=Path)
            sub.add_argument("--allow-clipped", action="store_true")
        if name == "encode":
            sub.add_argument("--rate", type=int, default=48000)
            sub.add_argument("--seed", type=int, default=1256)
            for arg in ("drift", "noise", "skew"):
                sub.add_argument("--" + arg, type=float, default=0.0)
            for arg in ("reverse", "swap", "analog"):
                sub.add_argument("--" + arg, action="store_true")
        if name == "verify":
            sub.add_argument(
                "--kib", type=int, default=4, choices=(4, 8, 16, 32, 48, 64)
            )
            sub.add_argument("--run", action="store_true")
            sub.add_argument("--key", dest="keys", action="append", default=[])
    args = vars(parser.parse_args())
    source = args.pop("input")
    action = args.pop("action")
    output = args.pop("output", None)
    report = args.pop("report")
    try:
        targets = [
            p.resolve()
            for p in (output, report, args.get("plot"), args.get("transitions"))
            if p
        ]
        if len(set(targets)) != len(targets) or any(p.exists() for p in targets):
            raise ValueError("Specify separate, new output paths")
        status = 0
        if action == "encode":
            result = encode(tap(source), output, **args)
        elif action == "verify":
            if args["keys"] and not args["run"]:
                raise ValueError("--key requires --run")
            result = verify(source, **args)
        else:
            data, result = recover(source, **args)
            if output:
                if data is None:
                    status = 1
                else:
                    with output.open("xb") as f:
                        f.write(data)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if report:
            with report.open("x") as f:
                f.write(text + "\n")
        print(text)
        return status
    except (OSError, ValueError, EOFError, wave.Error, subprocess.SubprocessError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    sys.exit(main())
