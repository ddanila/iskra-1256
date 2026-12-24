"""Measure the experimental player with original material only."""

import json
from pathlib import Path
import random
from . import icv4
from .icv4_rom import banked
from .cinema_bench import profile
from .cinema_probes import events, circuits, flux
from .native_rom import source
from .video_rom import assemble
from .video_codec import check, WHITE

ROOT = Path("build/feasibility")


def verify(name, f, kib, assembler=None):
    out = ROOT / name
    info = icv4.build(f, 64, 16, 8, out=out, kib=kib, assembler=assembler)
    r, display = events(
        (out / "player.rom").read_bytes(),
        (out / "movie.tap").read_bytes(),
        kib,
        len(f),
        64,
        name,
    )
    r.check_returncode()
    stop = int(r.stdout.splitlines()[-1].split()[1])
    info["circuitBytes"] = circuits(out, kib, stop, bytes(x for _, _, x in display))
    return info


def stalls(tape):
    medium = ROOT / "zone.flux"
    flux(tape, medium)
    result = []
    for n in (0, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 40, 50, 100):
        asm = source(64, 16, 12, tape)
        if n:
            asm = asm.replace(
                " ST [A0]\n ADD [A0]\n ADD B9",
                " ST [A0]\n CALL stall\n ADD [A0]\n ADD B9",
            )
            asm += f"""
.org $1300
stall:
 ADDI {n}
 ST B6
spinwait:
 ADD B6
 SUBK.ST 1
 ADD B6
 XORI 0
 BNW1 spinwait
 RET
"""
        rom, _ = assemble(asm)
        bus = ROOT / f"stall{n}.bus"
        bus.unlink(missing_ok=True)
        env = {
            "ISKRA_TAPE_IN": str(medium),
            "ISKRA_TAPE_MODEL": "physical",
            "ISKRA_P12_BUS": str(bus),
        }
        r, _ = events(rom, tape, 4, 1, 64, f"stall{n}", env)
        rows = [l.split() for l in bus.read_bytes().splitlines()]
        words = [w for w in rows if w[1] == b"4"]
        data = bytes(int(w[4], 16) for w in words[1:] if w[3] == b"2")
        check(data == tape[: len(data)])
        gaps = [
            int(b[0]) - int(a[0])
            for a, b in zip(rows, rows[1:])
            if a[1] == b"4" and b[1] == b"d"
        ]
        result.append(
            dict(
                iterations=n,
                bytes=len(data),
                status=words[-1][3].decode(),
                exit=r.returncode,
                maxGapNs=max(gaps, default=0),
            )
        )
    check(result[0]["bytes"] == 256 and result[0]["exit"] == 0)
    check(result[-1]["status"] == "3" and result[-1]["bytes"] == 1)
    return result


def timing(frames, split):
    from .native_video import trace, HZ
    from .icv4_rom import player

    tape = icv4.encode(frames, 64, 16, 10)[0]
    if split:
        asm, tape = banked(64, 16, 16, tape)
    else:
        asm = player(64, 16, 16, tape)
    rom, _ = assemble(asm)
    rows = trace(rom, tape, 64, len(frames) + 1, 64)
    check([r[4] for r in rows] == frames + frames[:1])
    intervals = sorted(b[0] - a[0] for a, b in zip(rows, rows[1:]))
    return dict(
        maxTicks=max(intervals),
        p95Ticks=intervals[len(intervals) * 95 // 100],
        over100ms=sum(x > HZ // 10 for x in intervals),
        frames=len(frames),
    )


def ram9():
    """Run at 9 Hz without banked media, including a full RAM load."""
    frames, cuts = profile(64, 9)
    orbit = icv4.build(frames, 64, 16, 9, ROOT / "ram9", cuts=cuts)
    rng = random.Random(1256)
    rows = [b""] * 16
    stress = []
    for i in range(1814):
        # Force full redraws on restart. Vary burst size between restarts.
        count = 16 if i % 90 == 0 else 4 if i % 19 == 0 else 3
        for y in rng.sample(range(16), count):
            rows[y] = bytes(WHITE if x & 1 else 32 for x in rng.randbytes(64))
        stress.append(b"".join(rows))
    full = icv4.build(stress, 64, 16, 9, ROOT / "full9")
    check(full["tape"] == 61440 and full["romUsed"] == orbit["romUsed"])
    for name, r in (("ram9", orbit), ("full9", full)):
        print(name, r["frames"], r["tape"], r["maxDriftTicks"], flush=True)
    return dict(ram9=orbit, full9=full)


def run():
    ROOT.mkdir(exist_ok=True, parents=True)
    Path("build/cinema").mkdir(exist_ok=True)
    rng = random.Random(1256)
    dense = [
        bytes(WHITE if x & 1 else 32 for x in rng.randbytes(1024)) for _ in range(439)
    ]
    results = ram9()
    for name, fps, asm in [
        ("orbit", 8, None),
        ("ram10", 10, None),
        ("banked", 10, banked),
    ]:
        f, c = profile(64, fps)
        results[name] = icv4.build(f, 64, 16, fps, ROOT / name, cuts=c, assembler=asm)
        print(name, results[name]["tape"], flush=True)
    results["unpaced"] = {"denseBank": timing(dense, True)}
    for n in (2, 4, 8):
        stripes = [
            b"".join(
                bytes(118 if sum(x >= p for p in pos) % 2 else 32 for x in range(64))
                for pos in (rng.sample(range(1, 64), n) for _ in range(16))
            )
            for _ in range(40)
        ]
        results["unpaced"][f"edges{n}"] = timing(stripes, False)
    results["capacity"] = icv4.adaptive(dense, 64, 16, 10, ())
    check(results["capacity"]["tape"] == 61440)
    results["small"] = verify("small", dense[:4], 4)
    results["seam"] = verify("seam", dense[:30], 8, banked)
    from .native_video import lower
    from .video_v2 import encode

    tape = lower(encode(dense[:1], 64, 16, 8))[2]
    results["stall"] = stalls(tape)
    print(results["stall"])
    (ROOT / "capacity.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run()
