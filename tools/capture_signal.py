"""Signal measurements for the archived 44.1 kHz transfers, in original frame coordinates."""

import csv
import hashlib
import json
import wave
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

SOURCE = Path("captures/cassettes")
OUT = Path("build/cassette-recovery")
RATE = 44100
FIRST = "iskra1256"
SIDE = FIRST + "_side2"
ALT = "bad_" + SIDE
# Quiet interval between the last variable-period signal and the reverse CRB track.
CUT = int(531.5 * RATE)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def audio(name):
    path = SOURCE / (name + ".wav")
    expected = dict(
        line.split()[::-1] for line in (SOURCE / "SHA256SUMS").read_text().splitlines()
    )
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected[path.name]:
            raise ValueError(
                f"{path}: missing or changed recording. Run make cassette-fetch"
            )
    with wave.open(str(path)) as w:
        if w.getparams()[:3] != (2, 2, RATE):
            raise ValueError(path)
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)


def overview(name, x):
    from PIL import Image, ImageDraw

    # One column per second. Keep both channel levels even in quiet intervals.
    width = (len(x) + RATE - 1) // RATE
    im = Image.new("RGB", (width, 400), "white")
    draw = ImageDraw.Draw(im)
    spectrum = []
    with (OUT / f"{name}.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "second",
                "rms_L",
                "rms_R",
                "clipped",
                "lag_frames",
                "correlation",
                "peak_Hz",
            ]
        )
        for s in range(width):
            part = x[s * RATE : (s + 1) * RATE].astype(float)
            left, right = (part - part.mean(axis=0)).T
            a, b = np.fft.rfft(left), np.fft.rfft(right)
            volume = np.linalg.norm(left) * np.linalg.norm(right)
            delays = np.arange(-20, 21)
            corr = np.fft.irfft(a * b.conj(), n=len(left))[delays] / max(volume, 1)
            best = corr.argmax()
            clip = np.count_nonzero((part == -32768) | (part == 32767))
            writer.writerow(
                [
                    s,
                    round(left.std(), 2),
                    round(right.std(), 2),
                    clip,
                    delays[best],
                    round(corr[best], 5),
                    round(abs(a).argmax() * RATE / len(left), 2),
                ]
            )
            draw.line(
                (s, 80 - int(left.max() / 180), s, 80 - int(left.min() / 180)),
                fill="#125476",
            )
            bins = np.interp(
                np.arange(240) * 10,
                np.fft.rfftfreq(len(left), 1 / RATE),
                abs(a) / len(left),
            )
            spectrum.append(np.clip(65 * np.log10(1 + bins), 0, 255))
    im.paste(Image.fromarray(np.array(spectrum).T[::-1].astype("uint8")), (0, 160))
    im.save(OUT / f"{name}.png")


def peaks(x, width, threshold, distance, sign):
    # Reject slowly varying bias. Difference across a pulse edge, then select
    # local extrema. Overlap the chunks so edges retain original coordinates.
    parts = []
    for start in range(0, len(x), RATE * 30):
        end = start + RATE * 30
        offset = max(0, start - 512)
        y = x[offset : end + 512].astype("i4")
        diff = y[width:] - y[:-width]
        score = sign * diff if sign else abs(diff)
        p = (
            find_peaks(score, height=threshold, distance=distance)[0]
            + width // 2
            + offset
        )
        parts.append(p[(p >= start) & (p < end)])
    return np.concatenate(parts)


def regions(p, minimum):
    return [
        g
        for g in np.split(p, np.flatnonzero(np.diff(p) > 3000) + 1)
        if len(g) >= minimum
    ]


def track(x, reverse):
    offset = CUT if reverse else 0
    p = peaks(x[offset:], 20, 1600, 61, 1 if reverse else -1) + offset
    groups = regions(p, 50)
    return [g[::-1] for g in groups[::-1]] if reverse else groups


def clock(g, period=93):
    # Reset phase at each observed pulse. Count back from the last separator
    # because the beginning of one surviving zone is clipped.
    gaps = abs(np.diff(g))
    steps = np.rint(gaps / period).astype(int)
    local = np.median(gaps / steps)
    steps = np.rint(gaps / local).astype(int)
    slots = 2570 - np.r_[np.cumsum(steps[::-1])[::-1], 0]
    return slots


def marks(g):
    return np.isin(np.arange(11, 2571), clock(g)).reshape(256, 10)


def fit_cycles(signal, left, right, count):
    """Rank paths of short and long cycles between two falling edges."""
    y = signal[left - 50 : right + 50].astype(float)
    start = int(np.argmax(y[37:55] - y[47:65])) + 42
    units = round((right - left) / 22.05)
    paths = {0: [(0, 0)]}
    for _ in range(count):
        options = {}
        for pos, candidates in paths.items():
            for bit in (0, 1):
                end = pos + 2 * (bit + 1)
                if end > units:
                    continue
                a, b = np.rint(
                    start + np.array([pos, pos + bit + 1]) * (right - left) / units
                ).astype(int)
                score = int(y[a - 5] - y[a + 5] + y[b + 5] - y[b - 5])
                options.setdefault(end, []).extend(
                    (total + score, 2 * n + bit) for total, n in candidates
                )
        paths = {
            pos: sorted(values, reverse=True)[:4] for pos, values in options.items()
        }
    return [(score, n.to_bytes(count // 8, "big").hex()) for score, n in paths[units]]


def linked_lines(body):
    """Offset of the first break or the terminating null link."""
    pos = 0
    while pos + 4 <= len(body):
        nxt = int.from_bytes(body[pos : pos + 2], "little") - 0x081E
        if not pos + 4 < nxt <= len(body) or body[nxt - 1] != 0:
            break
        pos = nxt
    return pos


def variable(out, x):
    """Retain the distinct two-period recording without asserting its origin."""
    pulses = peaks(x[:CUT, 0], 10, 1750, 15, 0)
    rows = []
    for i, g in enumerate(regions(pulses, 1000)):
        options = []
        for ch, height in [(0, 1750), (0, 1450), (1, 1350), (0, 1200)]:
            lo, hi = int(g[0]) - 100, int(g[-1]) + 100
            p = peaks(x[lo:hi, ch], 10, height, 15, 0) + lo
            n = np.diff(p)
            start = next(k for k in np.flatnonzero(n < 33) if max(n[k : k + 8]) < 33)
            pairs = n[start : start + 2 * ((len(n) - start) // 2)].reshape(-1, 2)
            bits = pairs >= 33
            errors = np.flatnonzero(
                (bits[:, 0] != bits[:, 1]) | (pairs.max(axis=1) > 55)
            )
            options.append((len(errors), ch, height, p, start, bits, errors))
        _, ch, height, p, start, bits, errors = min(options, key=lambda o: o[0])
        np.save(out / f"period-{i:02}.npy", p)
        # Nine sync cycles precede 256-byte chunks with two trailer bytes.
        stream = bits[9:, 0]
        repair = None
        if i == 1 and len(errors):
            # dop, block ten. The 23 observed pairs between byte boundaries
            # span 24 cycles when checked against the following line links.
            index = (int(errors[0]) - 9) // 8 * 8
            k = start + 2 * (9 + index)
            left, right = int(p[k]), int(p[k + 46])
            choices = [fit_cycles(channel, left, right, 24) for channel in x.T]
            if (
                any(c[0][0] == c[1][0] for c in choices)
                or choices[0][0][1] != choices[1][0][1]
            ):
                raise ValueError("Ambiguous cycle repair")
            fitted = np.unpackbits(np.frombuffer(bytes.fromhex(choices[0][0][1]), "u1"))
            repair = {
                "frames": [left, right],
                "observed": stream[index : index + 23].astype(int).tolist(),
                "candidates": choices,
            }
            stream = np.r_[stream[:index], fitted, stream[index + 23 :]]
        count = len(stream) // 2064
        raw = np.packbits(stream[: len(stream) // 8 * 8]).tobytes()
        (out / f"period-{i:02}.bin").write_bytes(raw)
        if i % 2 == 0:
            if raw[:1] != b"\xa5":
                raise ValueError("Unexpected header")
            name = raw[1:9].decode().strip()
            if not name.isalnum():
                raise ValueError("Unexpected filename")
            links = None
            size = int.from_bytes(raw[10:12], "little")
        else:
            body = b"".join(raw[k : k + 256] for k in range(0, len(raw), 258))
            body = body[:size]
            links = linked_lines(body)
            (out / f"{name}.bin").write_bytes(body)
        rows.append(
            {
                "start": int(p[0]),
                "end": int(p[-1]),
                "name": name,
                "declared": size,
                "blocks": count,
                "linked_bytes": links,
                "repair": repair,
                "channel": ch,
                "height": height,
                "sync": int(start),
                "uncertain_cycles": errors.tolist(),
                "truncated": len(body) < size if i % 2 else False,
            }
        )
    return rows


def analyze():
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    for name in (FIRST, SIDE, ALT):
        print("Measuring", name, flush=True)
        x = audio(name)
        overview(name, x)
        if name != FIRST:
            out = OUT / name
            out.mkdir(exist_ok=True)
            stats[name] = variable(out, x)
        for ch in range(2):
            groups = track(x[:, ch], name != FIRST)
            np.savez(OUT / f"{name}-{ch}.npz", *groups)
        del x
    a, b = audio(SIDE), audio(ALT)
    for start in range(0, len(a), RATE):
        diff = abs(a[start : start + RATE].astype(int) - b[start : start + RATE])
        idx = np.flatnonzero(diff.max(axis=1) > 20)
        if len(idx):
            stats["first_difference_over_20"] = int(start + idx[0])
            break
    save(OUT / "periods.json", stats)


if __name__ == "__main__":
    analyze()
