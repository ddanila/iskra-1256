"""Compare complete CRT transactions on short common-memory circuit workloads."""

import math
import json
import subprocess
from .native_video import ROOT, build, night, trace, lower
from .video_v2 import encode
from .video_codec import check
from . import physical


def probe(kib, label="smoke"):
    frames = list(night(10, 1))[:5]
    frames[2] = bytes(range(32, 128)) * 10 + bytes([32]) * 64 if kib == 8 else frames[2]
    out = ROOT / f"{label}{kib}"
    stream = encode(frames, 64, 16, 10)
    build(stream, kib, out)
    rom, valid, tape = [
        (out / f).read_bytes() for f in ("player.rom", "player.valid", "movie.tap")
    ]
    expected = bytearray([15])
    old = None
    for frame in frames:
        expected.append(1)
        for i in range(0, 1024, 64):
            if i:
                expected.extend(b"\r\n")
            if not old or old[i : i + 64] != frame[i : i + 64]:
                expected += frame[i : i + 64]
        old = frame
    return rom, valid, tape, expected, trace(rom, tape, kib, len(frames), 64)[-1][1]


def circuit(kib, timed=False):
    label = "physical" if timed else "logical"
    rom, valid, tape, expected, stop = probe(kib, label)
    args = ["0", "0", "0", str(kib), str(stop), "0", "0", "0"]
    env = {}
    if timed:
        flux = ROOT / "probe.flux"
        samples = ["P12/1 1800000000000"]
        for i, b in enumerate(tape):
            t = 107157900 + (i // 256) * 1453252900
            if not i % 256:
                samples.append(f"{t} 3")
            for bit in range(10):
                value = 3 if bit == 9 else 1 if b & (1 << bit) else 2
                samples.append(
                    f"{t + 5500000 + (10 * (i % 256) + bit) * 500000} {value}"
                )
        flux.write_text("\n".join(samples) + "\n")
        physical.inspect(flux, tape, 256)
        env = {"ISKRA_TAPE_MODEL": "physical", "ISKRA_TAPE_IN": str(flux)}
        args[4] = str(stop + len(tape) // 256 * 750000)
    else:
        args.append(str(len(tape)))
    logs = []
    for engine in ("reference", "edge"):
        bus = ROOT / f"{engine}.bus"
        if timed:
            bus.unlink(missing_ok=True)
            env["ISKRA_P12_BUS"] = str(bus)
        log = subprocess.check_output(
            [f"build/circuit/library-{engine}", *args],
            input=rom + valid + (b"" if timed else tape),
            env=env,
            timeout=240,
        )
        logs.append((log, bus.read_bytes() if timed else b""))
        (ROOT / f"{label}{kib}-{engine}.log").write_bytes(log)
        actual = bytes(
            int(l.split()[2], 16) for l in log.splitlines() if l.startswith(b"D ")
        )
        check(
            actual[: len(expected)] == expected
            and (timed or len(actual) == len(expected)),
            f"{engine} display mismatch {len(actual)} vs {len(expected)}",
        )
    check(logs[0] == logs[1], "circuit divergence")
    info = dict(
        kib=kib, displayBytes=len(expected), tape=len(tape), budget=int(args[4])
    )
    if timed:
        words = [l.split() for l in logs[0][1].splitlines() if l.split()[1] == b"4"]
        check(all(w[3] == b"2" for w in words))
        check(bytes(int(w[4], 16) for i, w in enumerate(words) if i % 257) == tape)
        seconds = int(words[-1][0]) / 1e9
        info.update(seconds=seconds, bytesPerSecond=len(tape) / seconds)
    return info


def bench():
    from .animation import load, render
    from .video_codec import encode as legacy
    from .native_video import demo

    from .native_rom import source
    from .video_rom import assemble

    # Last transfer ends at FFFF. The loader must compare the wrapped page.
    frame = next(night())
    full = lower(encode([frame], 64, 16, 5))[2].ljust(61440, b"\0")
    rom, _ = assemble(source(64, 16, 16, full))
    row = trace(rom, full, 64, 1, 64)[0]
    check(row[3] == 61440 and row[4] == frame, "last RAM page")
    results = {"night": demo(), "fullLoadTicks": row[0]}
    f = [x for _, x in render(load("eclipse"))]
    stream = encode(f, 32, 8, 11)
    results["eclipse"] = build(stream, out=ROOT / "eclipse")
    results["eclipse"]["legacyBytes"] = len(legacy(f, 32, 8, 11))
    for k in (4, 8, 64):
        for name, f in [
            ("static", [b" " * 1024] * 5),
            ("dense", [bytes([32, 118]) * 512, bytes([118, 32]) * 512]),
        ]:
            results[f"{name}-{k}"] = build(encode(f, 64, 16, 8), k)
    return results


def bandwidth():
    info = circuit(4, True)
    _, offsets, tape, _, _ = lower(encode(list(night()), 64, 16, 15))
    rate = info["bytesPerSecond"]
    required = [*offsets[1:], len(tape)]
    info["night"] = dict(
        estimatedLoadSeconds=len(tape) / rate,
        average=len(tape) / 30,
        minimumInitialBytes=math.ceil(
            max(n - i * rate / 15 for i, n in enumerate(required))
        ),
        firstMissAfterTwoZones=next(
            (i for i, n in enumerate(required) if n > 512 + i * rate / 15), None
        ),
    )
    return info


if __name__ == "__main__":
    import sys

    action = sys.argv[1]
    result = {
        "bench": bench,
        "tape": bandwidth,
        "verify": lambda: [circuit(4), circuit(8)],
    }[action]()
    (ROOT / f"{action}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(ROOT / f"{action}.json")
