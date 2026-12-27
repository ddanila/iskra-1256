"""Lower verified archive frames to guest records and schedule from CPU retirements."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import math
from .credits import film
from .native_rom import source
from .video_rom import assemble
from .video_codec import HEADER, WHITE, check, pack
from .video_v2 import encode, records, row_runs

ROOT = Path("build/native-video")
HZ = 10_000_000
BASE = {4: 12, 8: 16, 64: 16}


def night(fps=15, seconds=30):
    """Night Tide. A small boat passes a moonlit headland at dusk."""
    for i in range(fps * seconds):
        t = i / fps
        bow = round(84 - 104 * t / seconds)
        frame = bytearray()
        for y in range(16):
            for x in range(64):
                dx = x - bow
                if y < 12:
                    sky = (x * 31 + y * 73) % 113 == 0 and y < 8
                    moon = ((x - 43) / 8) ** 2 + ((y - 5) / 4) ** 2 <= 1
                    cape = x < 18 and y >= 8 + abs(x - 5) // 3
                    sail = 4 <= y <= 10 and (0 <= dx <= y - 4 or 6 - y <= dx <= -2)
                    lit = sky or moon or cape or sail or (y == 11 and -6 <= dx <= 8)
                    if moon and sail:
                        lit = False
                else:
                    wave = x + round(3 * math.sin(3 * t + y))
                    lit = (
                        (wave + 5 * y) % 19 < 3
                        or abs(wave - 43) < 16 - y
                        and (x + y) % 3 != 0
                    )
                frame.append(WHITE if lit else 32)
        yield bytes(frame)


def lower(stream):
    check(len(stream) >= HEADER.size, "short video header")
    _, w, h, fps, _ = HEADER.unpack_from(stream)
    check((w, h) in ((32, 8), (48, 10), (64, 16)))
    frames = []
    payload = bytearray()
    offsets = []
    modes = Counter()
    for repeat, _, f in records(stream):
        for _ in range(repeat):
            old = frames[-1] if len(frames) % (fps * 2) else None
            frames.append(f)
            offsets.append(len(payload))
            payload.extend((0, 1))
            for x in range(0, len(f), w):
                line = f[x : x + w]
                if old and line == old[x : x + w]:
                    payload.append(0)
                    modes["skip"] += 1
                else:
                    body = row_runs(line)
                    if len(body) > 1 + w // 8 and set(line) <= {32, WHITE}:
                        body = b"\x81" + pack(line)
                        modes["packed"] += 1
                    else:
                        modes["run"] += 1
                    payload.extend(body)
    payload.append(255)
    size = len(payload)
    payload.extend(bytes(-size % 256))
    return frames, offsets, payload, size, modes


def trace(rom, tape, kib, n, w):
    out = subprocess.check_output(
        [ROOT / "run", str(kib), str(n), str(w)], input=rom + tape, timeout=90
    )
    return [
        (*map(int, l.split()[:4]), bytes.fromhex(l.split()[4]))
        for l in out.decode().splitlines()
    ]


def delay(extra):
    # The low counter decrements before testing. Zero means 256 iterations.
    block, r = divmod(max(0, extra), 256 * 116 + 144)
    extra_loops = min(255, round(r / 116))
    check(block < 255, "hold exceeds delay field")
    return bytes((block, (extra_loops + 1) % 256)), block * (
        256 * 116 + 144
    ) + extra_loops * 116


def build(stream, kib=64, out=None):
    check(len(stream) >= HEADER.size and kib in BASE)
    _, w, h, fps, _ = HEADER.unpack_from(stream)
    frames, offsets, payload, size, modes = lower(stream)
    return replay(
        stream, frames, offsets, payload, size, modes, w, h, fps, kib, out, source
    )


def replay(
    stream, frames, offsets, payload, size, modes, w, h, fps, kib, out, assembler
):
    n = len(frames)
    base = BASE[kib]

    def run():
        asm = assembler(w, h, base, payload)
        media = payload
        if isinstance(asm, tuple):
            asm, media = asm
        check(base * 256 + len(media) <= kib * 1024, f"{size} bytes exceed RAM")
        rom, valid = assemble(asm)
        rows = trace(rom, media, kib, n + 1, w)
        check(len(rows) == n + 1, "short guest trace")
        for i, row in enumerate(rows):
            check(
                row[3] == len(media) and row[4] == frames[i % n],
                f"CRT mismatch at {i}",
            )
        return asm, rom, valid, media, rows

    *_, raw = run()
    elapsed = 0
    for i, offset in enumerate(offsets):
        elapsed += raw[i + 1][0] - raw[i][0]
        code, added = delay(round((i + 1) * HZ / fps) - elapsed)
        payload[offset : offset + 2] = code
        elapsed += added
    asm, rom, valid, media, rows = run()
    drift = [r[0] - rows[0][0] - round(i * HZ / fps) for i, r in enumerate(rows)]
    check(
        max(map(abs, drift)) < HZ / fps and abs(drift[-1]) <= 150, "CPU misses deadline"
    )
    report = dict(
        width=w,
        height=h,
        fps=fps,
        frames=n,
        kib=kib,
        seconds=n / fps,
        archive=len(stream),
        payload=size,
        tape=len(media),
        romUsed=sum(valid),
        rows=modes,
        firstTicks=rows[0][0],
        loopTicks=rows[-1][0] - rows[0][0],
        maxDriftTicks=max(map(abs, drift)),
        finalDriftTicks=drift[-1],
        drawTicks=sum(r[2] for r in raw[:n]),
        unpacedTicks=raw[-1][0] - raw[0][0],
        steps=rows[-1][1],
    )
    if out:
        out.mkdir(parents=True, exist_ok=True)
        files = {"player.rom": rom, "movie.tap": media, "movie.isv": stream}
        report["sha256"] = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
        for name, v in files.items():
            (out / name).write_bytes(v)
        (out / "player.asm").write_text(
            film("\n".join(line.rstrip() for line in asm.splitlines()) + "\n")
        )
        (out / "player.valid").write_bytes(valid)
        (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
        (out / "trace.txt").write_text(
            "".join(f"{t} {s} {p} {f.hex()}\n" for t, s, _, p, f in rows)
        )
    return report


def demo():
    for fps in (15, 12, 10, 8, 6, 5):
        try:
            return build(encode(list(night(fps)), 64, 16, fps), out=ROOT / "night")
        except ValueError as e:
            if str(e) != "CPU misses deadline" and "exceed RAM" not in str(e):
                raise
            print(fps, e)
    raise ValueError("no feasible rate")
