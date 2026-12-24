"""Experimental banked storage, tape refill and bell event probes."""

import subprocess
from .cinema_bench import ROOT, NATIVE, profile, save
from .cinema_rom import player
from .video_rom import assemble
from .cinema import build, check, prepare, select, serialize


def hybrid(pages):
    def generate(w, h, base, payload):
        check(1 <= pages <= 15 and pages < base and pages * 256 < len(payload))
        rest = payload[pages * 256 :]
        hook = f"""
 ADD B1
 ADDI {256 - base}
 BW2 fromram
 BANK
 CALL directory
 .bank 0
 ST BD
 JMP advanceptr
fromram:
"""
        asm = player(w, h, base, rest, rom_pages=pages, read_hook=hook)
        # Each pair has a free half for its TABLE and RET.
        asm += "\n.org $2000\ndirectory:\n"
        for i in range(pages):
            asm += f" ADD B1\n XORI {base - pages + i}\n BW1 choose{i}\n"
        asm += " RET\n"
        for i in range(pages):
            asm += f"choose{i}:\n ADD A1\n ADDI 128\n BW2 second{i}\n CALL low{i}\n RET\nsecond{i}:\n CALL high{i}\n RET\n"
        for i in range(2 * pages):
            page = 0x2100 + i * 256
            name = ("low" if i % 2 == 0 else "high") + str(i // 2)
            asm += f".org {page + 128 * (1 - i % 2)}\n{name}:\n ADD A1\n TABLE\n RET\n.org {page + 128 * (i % 2)}\n"
            for j in range(128 * i, 128 * (i + 1), 16):
                asm += " .byte " + ",".join(map(str, payload[j : j + 16])) + "\n"
        return asm, rest

    return generate


def events(rom, tape, kib, n, w, name, env=None):
    path = ROOT / f"{name}.events"
    r = subprocess.run(
        [NATIVE / "run", str(kib), str(n), str(w)],
        check=False,
        input=rom + tape,
        env={"ASAN_OPTIONS": "detect_leaks=0", "ICV_EVENTS": str(path), **(env or {})},
        capture_output=True,
        timeout=120,
    )
    data = [tuple(map(int, l.split())) for l in path.read_text().splitlines()]
    return r, data


def circuits(out, kib, stop, expected, env=None):
    rom, valid, tape = [
        (out / f).read_bytes() for f in ("player.rom", "player.valid", "movie.tap")
    ]
    logs = []
    for engine in ("reference", "edge"):
        args = [
            f"build/circuit/library-{engine}",
            "0",
            "0",
            "0",
            str(kib),
            str(stop),
            "0",
            "0",
            "0",
        ]
        if not env:
            args.append(str(len(tape)))
        log = subprocess.check_output(
            args,
            input=rom + valid + (b"" if env else tape),
            env={"ASAN_OPTIONS": "detect_leaks=0", **(env or {})},
            timeout=180,
        )
        logs.append(log)
        (out / f"{engine}.log").write_bytes(log)
        actual = bytes(
            int(l.split()[2], 16) for l in log.splitlines() if l.startswith(b"D ")
        )
        check(actual == expected, (engine, len(actual), len(expected)))
    check(logs[0] == logs[1], "circuit disagreement")
    return len(expected)


def short(out, frames, kib=8, fps=10, **opts):
    info = build(frames, 64, 16, fps, out=out, kib=kib, **opts)
    r, display = events(
        (out / "player.rom").read_bytes(),
        (out / "movie.tap").read_bytes(),
        kib,
        len(frames),
        64,
        out.name,
    )
    r.check_returncode()
    stop = int(r.stdout.splitlines()[-1].split()[1])
    info["circuitBytes"] = circuits(out, kib, stop, bytes(x for _, _, x in display))
    return info


def bank():
    f, cuts = profile()
    normal = build(f, 64, 16, 10, cuts)
    result = {"baseline": normal}
    for size in (1, 15):
        info = build(f, 64, 16, 10, cuts, ROOT / f"rom{size}", assembler=hybrid(size))
        info.update(
            romData=size * 256,
            romFree=16384 - info["romUsed"],
            code=info["romUsed"] - size * 256,
        )
        result[str(size)] = info
    result["bankCircuit"] = short(ROOT / "bank-probe", f[:48], assembler=hybrid(1))
    result["dictionaryCircuit"] = short(
        ROOT / "tile-probe",
        [
            bytes(
                [32 + ((x // 4 + y // 4 + i) % 4) for y in range(16) for x in range(64)]
            )
            for i in range(4)
        ],
        limit=16,
        fps=4,
    )
    # The prefix contains both the serialized dictionary and first keyframe.
    result["romDictionary"] = short(
        ROOT / "rom-tile-probe",
        [
            bytes(
                32 + ((x // 4 + y // 4 + i) % 4) for y in range(16) for x in range(64)
            )
            for i in range(4)
        ],
        limit=16,
        fps=4,
        assembler=hybrid(1),
    )
    save("hybrid", result)


def bell():
    # A single diagnostic event, an immediate retrigger and a delayed retrigger.
    asm = """.org 0
 ST B0
 CALL crt
 ADDI 7
 CALL put
 ADDI 7
 CALL put
 ADDI 65
 CALL put
 ST BC
 ADDI 32
 ST BE
 CALL delay
 ADDI 7
 CALL put
 ADDI 66
 CALL put
 CALL delay
""" + player(64, 16, 16, bytes(256)).split("fault:\n", 1)[1]
    out = ROOT / "bell"
    out.mkdir(exist_ok=True)
    (out / "probe.asm").write_text(asm)
    rom, valid = assemble(asm)
    r, display = events(rom, b"", 4, 2, 64, "bell")
    r.check_returncode()
    check(bytes(x for _, _, x in display) == b"\x07\x07A\x07B")
    stop = int(r.stdout.splitlines()[-1].split()[1])
    for name, value in [
        ("player.rom", rom),
        ("player.valid", valid),
        ("movie.tap", bytes(256)),
    ]:
        (out / name).write_bytes(value)
    circuits(out, 4, stop, b"\x07\x07A\x07B")
    save("sound", dict(bellTicks=[t for t, _, c in display if c == 7], display=display))


def flux(tape, path, damage=None):
    with path.open("w") as dest:
        print("P12/1 1800000000000", file=dest)
        for i, b in enumerate(tape):
            t = 107157900 + (i // 256) * 1453252900
            if not i % 256:
                print(t, 3, file=dest)
            for bit in range(10):
                value = (
                    3 if bit == 9 or (i, bit) == damage else 1 if b & (1 << bit) else 2
                )
                print(t + 5500000 + (10 * (i % 256) + bit) * 500000, value, file=dest)


def refill(tape, buffers, burst):
    # First zone in page 12. B7/A0 = producer, B1/A1 = consumer.
    # B9 counts outstanding zones. The single-buffer variant reuses consumed bytes.
    init = f"""ADDI {12 if buffers == 1 else 13}
 ST B7
 ADDI {len(tape) // 256 - 1}
 ST B9"""
    wrap = f"""ADD B1
 XORI {12 + buffers}
 BNW1 nowrap
 ADDI 12
 ST B1"""
    guard = """ADD B9
 XORI 0
 BW1 available
 ADD B1
 SUB B7
 XORI 0
 BNW1 available
 ADD A1
 SUB A0
 XORI 0
 BNW1 available
 CALL error
available:"""
    return (
        player(
            64,
            16,
            12,
            tape[:256],
            preload=init,
            stream="CALL refill",
            wrap=wrap,
            read_hook=guard,
        )
        + f"""
.org $0b00
refill:
 ADDI {burst}
 ST BF
 CALL select
more:
 ADD B9
 XORI 0
 BW1 leave
 ADD B1
 SUB B7
 XORI 0
 BNW1 transfer
 ADD A0
 SUB A1
 BW2 leave
transfer:
 ADD A0
 XORI 0
 BNW1 dataword
 ADDI 12
 CALL waitword
 ANDI 0
dataword:
 ADD B7
 PAGE
 ADDI 13
 CALL waitword
 ST [A0]
 ADD A0
 ADDK.ST 1
 ADD A0
 XORI 0
 BNW1 keep
 ADD B9
 SUBK.ST 1
 ADD B7
 ADDK.ST 1
 ADD B7
 XORI {12 + buffers}
 BNW1 keep
 ADDI 12
 ST B7
keep:
 ADD BF
 SUBK.ST 1
 ADD BF
 XORI 0
 BNW1 more
leave:
 PAGE
 RET
"""
    )


def timed(f, buffers, burst, case):
    bodies, _ = select(prepare(f, 64, 16, 10, ()))
    tape, offsets, _ = serialize(bodies, 64, 16, 10)
    path = ROOT / f"refill-{case}-{buffers}"
    path.mkdir(exist_ok=True)
    asm = refill(tape, buffers, burst)
    rom, valid = assemble(asm)
    for name, value in [
        ("player.rom", rom),
        ("player.valid", valid),
        ("movie.tap", tape),
    ]:
        (path / name).write_bytes(value)
    (path / "player.asm").write_text(asm)
    medium = path / "test.flux"
    flux(
        tape[:256] if case == "end" else tape,
        medium,
        (260, 3) if case == "damage" else None,
    )
    bus = path / "read.bus"
    bus.unlink(missing_ok=True)
    env = {"ISKRA_TAPE_IN": str(medium), "ISKRA_TAPE_MODEL": "physical"}
    if case == "slow":
        env["ISKRA_CPU_PERCENT"] = "75"
    r, display = events(
        rom, tape, 4, len(f), 64, path.name, dict(env, ISKRA_P12_BUS=str(bus))
    )
    samples = r.stdout.splitlines()
    words = [l.split() for l in bus.read_bytes().splitlines() if l.split()[1] == b"4"]
    received = bytes(
        int(w[4], 16) for i, w in enumerate(words) if i % 257 and w[3] == b"2"
    )
    matched = 0
    for i, row in enumerate(samples):
        if bytes.fromhex(row.split()[-1].decode()) != f[i]:
            break
        matched += 1
    check(matched >= 1, "did not preload")
    ts = [int(row.split()[0]) for row in samples[:matched]]
    drift = [t - ts[0] - i * 1000000 for i, t in enumerate(ts)]
    check(r.returncode in (0, 2), "unexpected runner failure")
    if case == "normal":
        check(
            matched >= 2 and len(received) > 256 and tape.startswith(received),
            "refill prefix",
        )
    result = dict(
        lastStatus=int(words[-1][3], 16),
        buffers=buffers,
        burst=burst or 256,
        case=case,
        matched=matched,
        requested=len(f),
        transferBytes=len(received),
        firstMismatch=next(
            (i for i, (a, b) in enumerate(zip(received, tape)) if a != b), None
        ),
        maxDriftTicks=max(map(abs, drift)),
        misses=sum(abs(t) >= 1000000 for t in drift),
        status=r.stderr.decode().strip(),
        occupancy=[
            sum(
                i % 257 != 0
                and w[3] == b"2"
                and int(w[0]) <= t * (75 if case == "slow" else 100)
                for i, w in enumerate(words)
            )
            - offsets[i + 1]
            for i, t in enumerate(ts[:-1])
        ],
    )
    if case == "normal" and buffers == 2:
        # Match a prefix that crosses the first refill request.
        n = min(4, matched)
        stop = int(samples[n - 1].split()[1])
        result["circuitBytes"] = circuits(
            path, 4, stop, bytes(x for _, k, x in display if k < n), env
        )
    return result


def stream():
    import math

    f, cuts = profile()
    tape, offsets, size = serialize(select(prepare(f, 64, 16, 10, cuts))[0], 64, 16, 10)
    rate = 256 / 1.4532529
    needed = [n - i * rate / 10 for i, n in enumerate(offsets[1:] + [size])]
    trials = [
        timed(f[:72], b, 18, k)
        for b, k in (
            (1, "normal"),
            (2, "normal"),
            (2, "damage"),
            (2, "end"),
            (2, "slow"),
        )
    ]
    trials.append(timed(f[:72], 2, 0, "whole-zone"))
    # Restart from the beginning with intact media following failed service.
    clean = build(f[:72], 64, 16, 10, kib=8)
    save(
        "stream",
        dict(
            recoveryPreloadFrames=clean["frames"],
            steadyBytesPerSecond=rate,
            bytes=len(tape),
            idealInitialZones=math.ceil(max(needed) / 256),
            firstMiss={
                z: next((i for i, n in enumerate(needed) if n > z * 256), None)
                for z in (1, 2, 4, 8, 16, 32)
            },
            trials=trials,
            sustainedVerified=False,
        ),
    )


if __name__ == "__main__":
    import sys

    ROOT.mkdir(exist_ok=True, parents=True)
    {"stream": stream, "sound": bell, "hybrid": bank}[sys.argv[1]]()
