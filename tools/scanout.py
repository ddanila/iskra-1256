"""Compare connector traces and scan hypotheses with existing recordings."""

import base64
import collections
import json
from pathlib import Path
import subprocess
import sys

OUT = Path("build/scanout")


def save(name, value):
    (OUT / f"{name}.json").write_text(json.dumps(value, separators=(",", ":")) + "\n")


def inspect(rows, traces):
    # Only use complete regions. Test framing before looking at ninth values.
    masks = collections.Counter()
    for slot, track in rows:
        masks[slot] |= track
    if masks.pop(-2570, 0) != 3 or set(masks) != set(range(-2559, 1)):
        return None
    words = []
    for start in range(-2559, 1, 10):
        group = [masks[start + i] for i in range(10)]
        if group[-1] != 3 or 3 in group[:-1]:
            return None
        words.append(group)
    counts = collections.Counter()
    for group in words:
        data = sum((mask == 1) << i for i, mask in enumerate(group[:8]))
        counts["odd" if data.bit_count() % 2 else "even"] += 1
        for fill, trace in enumerate(traces):
            counts[f"fill{fill}"] += group == trace[data]
    return counts


def diagram(slots):
    # Draw occupied slots, without attributing a pulse width to the recorder.
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 160">',
        '<rect width="640" height="160" fill="white"/>',
        '<text x="12" y="24">$85 · 500 µs per slot · filled boxes indicate a pulse</text>',
    ]
    for track in (1, 2):
        y = track * 40
        lines.append(f'<text x="12" y="{y + 22}">Track {track}</text>')
        for i, mask in enumerate(slots):
            x = 90 + 54 * i
            color = "#006857" if track & mask else "#ebeeee"
            lines.append(
                f'<rect x="{x}" y="{y}" width="50" height="34" fill="{color}"/>'
            )
            if track == 1:
                label = ("ninth" if i == 8 else "pair") if i >= 8 else f"D{i}"
                lines.append(f'<text x="{x + 6}" y="138">{label}</text>')
    (OUT / "word.svg").write_text("\n".join([*lines, "</svg>"]))


def tape():
    from .physical_media import regions

    traces = []
    for fill in range(2):
        lines = (OUT / f"fill-{fill}.txt").read_text().splitlines()
        assert len(lines) == 2560
        trace = [[] for _ in range(256)]
        for n, line in enumerate(lines):
            f, data, slot, mask, _post = map(int, line.split())
            assert (f, data, slot) == (fill, n // 10, n % 10)
            trace[data].append(mask)
        traces.append(trace)
    result = {}
    for mode in ("stereo", "alternate", "left"):
        excluded = []
        total = collections.Counter()
        for zone, _, rows in regions(mode):
            counts = inspect(rows, traces)
            if counts is None:
                excluded.append(zone)
            else:
                total.update(counts)
        assert (
            total["odd"]
            and total["even"]
            and total["fill0"] == total["odd"] + total["even"]
            and not total["fill1"]
        )
        result[mode] = dict(total, excluded=excluded)
    print(result)
    media = Path("build/physical")
    archive = json.loads((media / "replay.json").read_text())
    synthetic = json.loads((media / "synthetic.json").read_text())
    assert len(synthetic) == 3 and all(r["circuit"] for r in synthetic)
    assert any(r["name"] == "splice" and r["match"] for r in archive)
    assert any(r["name"] == "stereo-000" and not r["match"] for r in archive)
    samples = {f"{i:02X}": [t[i] for t in traces] for i in (0x85, 0, 0xFF, 0x31)}
    diagram(samples["85"][0])
    save("tape", dict(transfers=result, samples=samples))


def image(w, h, x, y, raw):
    pixels = subprocess.check_output(
        [OUT / "beam", "render"], input=bytes([w, x, y]) + raw
    )
    ram = b"".join(raw[i : i + w].ljust(64) for i in range(0, len(raw), w)).ljust(1024)
    dots = subprocess.check_output(
        ["build/bosgi/reference"], input=bytes([w, x, y, 1]) + ram
    )
    scale = 64 // w
    packed = bytearray()
    for row in range(h):
        for scan in range(16):
            start = (row * 12 + scan) * w
            codes = dots[start : start + w] if scan < 12 else bytes(w)
            line = bytes(
                bit
                for code in codes
                for bit in [(code >> k) & 1 for k in range(4, -1, -1)] + [0] * 3
                for _ in range(scale)
            )
            packed.extend(code << 3 for code in codes)
            pos = (row * 16 + scan) * scale * 512
            assert pixels[pos : pos + scale * 512] == line * scale
    assert len(pixels) == 512 * 256
    return base64.b64encode(packed).decode()


def factory():
    from . import compatibility as c

    case = next(x for x in c.cases() if x.name == "factory-06")
    result = c.run(case)
    if result["status"] not in ("PARTIAL", "PASS"):
        raise ValueError(result)
    frames = []
    with open("build/compatibility/factory-06/frames.bin", "rb") as stream:
        while header := stream.readline():
            _, w, h, x, y, _ = map(int, header.split())
            frames.append((w, h, x, y, stream.read(w * h)))
    assert [f[0] for f in frames[-5:]] == [64, 64, 32, 32, 64]
    images = [image(*f) for f in frames[-5:]]
    for name, frame, encoded in zip(
        ("alphabet64", "fill64", "alphabet32", "fill32", "grid"),
        frames[-5:],
        images,
        strict=True,
    ):
        w, h = frame[:2]
        (OUT / f"{name}.pbm").write_bytes(
            f"P4\n{8 * w} {16 * h}\n".encode() + base64.b64decode(encoded)
        )
    print("Factory display matched in both widths")
    return images


def display():
    images = factory()
    events = (OUT / "night.txt").read_bytes()
    runs = []
    for album in range(2):
        for offset in (0, 1, 4, 7, 320, 50000):
            line = subprocess.check_output(
                [OUT / "beam", "motion", str(album), str(offset)], input=events
            )
            values = list(map(int, line.split()))
            runs.append(
                dict(
                    zip(
                        (
                            "sweeps",
                            "partial",
                            "collisions",
                            "writes",
                            "ticks",
                            "hz",
                            "split",
                        ),
                        values,
                        strict=True,
                    ),
                    offset=offset,
                )
            )
            run = runs[-1]
            assert run["hz"] == (9 + album) * 1000000
            assert run["partial"] <= run["sweeps"] and run["split"] <= run["sweeps"]
            assert run["collisions"] <= run["writes"]
            print(offset, *values)
    save("display", dict(alphabet={64: images[0], 32: images[2]}, runs=runs))


def export():
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    tape_report = json.loads((OUT / "tape.json").read_text())
    save(
        "lab",
        dict(
            revision=revision,
            samples=tape_report["samples"],
            words=tape_report["transfers"]["stereo"]["fill0"],
            **json.loads((OUT / "display.json").read_text()),
        ),
    )


if __name__ == "__main__":
    {"factory": factory, "display": display, "tape": tape, "export": export}[sys.argv[1]]()
