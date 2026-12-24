"""Generate a standalone benchmark ROM. CPU code stages, decodes and displays each page."""

import subprocess

from .video_codec import check, encode, records
from .video_scene import WIDTH, HEIGHT

# A0 stages a stream page, A1 consumes it, A2 points into the packed framebuffer.
# Page one is the 256-byte staging area. Page zero $80..$FF is the framebuffer.
PLAYER = """
.org $0100
get:
 ADDI 1
 PAGE
 ADD [A1]
 ST B6
 ADD A1
 ADDK.ST 1
 PAGE
 ADD B6
 RET
put:
 XCHG
 ADDI 9
 IO
 ANDI 0
 RET
show:
 CALL get
 ST B5
 CALL get
 XORI 75
 BNW1 patch
 ADDI 128
 ST A2
copy:
 CALL get
 ST [A2]
 ADD A2
 ADDK.ST 1
 ADD B5
 SUBK.ST 1
 ADD B5
 XORI 0
 BNW1 copy
 JMP draw
patch:
 ADD B5
 XORI 0
 BW1 draw
 CALL get
 ADDI 128
 ST A2
 CALL get
 ST [A2]
 ADD B5
 SUBK.ST 2
 JMP patch
draw:
 ADDI 1
 CALL put
 ADDI 128
 ST A2
 ADDI 10
 ST B1
row:
 ADDI 6
 ST B2
octet:
 ADD [A2]
 ST B3
 ADD A2
 ADDK.ST 1
 ADDI 8
 ST B4
pixel:
 ADD B3
 ADD B3
 ST B3
 BW2 lit
 ADDI 32
 JMP send
lit:
 ADDI 118
send:
 CALL put
 ADD B4
 SUBK.ST 1
 ADD B4
 XORI 0
 BNW1 pixel
 ADD B2
 SUBK.ST 1
 ADD B2
 XORI 0
 BNW1 octet
 ADDI 13
 CALL put
 ADDI 10
 CALL put
 ADD B1
 SUBK.ST 1
 ADD B1
 XORI 0
 BNW1 row
 RET
"""


def assemble(src):
    result = subprocess.run(
        ["build/asm/assembler", "--ram=4096"],
        input=src,
        text=True,
        capture_output=True,
        check=False,
    )
    check(result.returncode == 0, result.stderr)
    image = bytearray(16384)
    valid = bytearray(16384)
    for line in result.stdout.splitlines():
        if line.startswith("B "):
            addr, value = map(int, line.split()[1:3])
            image[addr] = value
            valid[addr] = 1
    return bytes(image), bytes(valid)


def build(frames, out):
    check(len(frames) <= 90, "use --limit 90 or less for the ROM timing window")
    stream = encode(frames, WIDTH, HEIGHT, 5, native=True)
    pages = []
    payload = bytearray()
    count = 0
    for repeat, body, _ in records(stream):
        for i in range(repeat):
            record = body if not i else b"D"
            if len(payload) + 1 + len(record) > 207 or count >= 10:
                pages.append((payload, count))
                payload = bytearray()
                count = 0
            payload.extend(bytes([len(record) - 1]) + record)
            count += 1
    pages.append((payload, count))
    check(len(pages) <= 30, "clip exceeds the native low bank")
    src = ".org 0\n ST B0\n ADDI 5\n XCHG\n IO\n ANDI 0\n ADDI 15\n CALL put\n"
    src += "".join(f" CALL load{i}\n" for i in range(len(pages)))
    src += " ADDI 1\n CALL put\nfinished:\n JMP finished\n" + PLAYER
    for i, (data, count) in enumerate(pages):
        src += f".org {(i + 2) * 256}\n"
        for j in range(0, len(data), 16):
            src += " .byte " + ",".join(map(str, data[j : j + 16])) + "\n"
        src += f"""load{i}:
 ADDI 1
 PAGE
 ST A0
stage{i}:
 ADD A0
 TABLE
 ST [A0]
 ADD A0
 ADDK.ST 1
 ADD A0
 XORI {len(data)}
 BNW1 stage{i}
 PAGE
 ST A1
"""
        src += " CALL show\n" * count + " RET\n"
    (out / "player.asm").write_text(src)
    image, valid = assemble(src)
    (out / "player.bin").write_bytes(image)
    (out / "player.valid").write_bytes(valid)
    size = sum(len(data) for data, _ in pages)
    return image + valid, dict(
        payload=size,
        code=sum(valid) - size,
        unoccupied=16384 - sum(valid),
        pages=len(pages),
    )


def benchmark(frames, out, verify=True):
    rom, stats = build(frames, out)
    trace = subprocess.check_output(
        ["build/functional/realtime", "--rom"], input=rom + b"4 0 50000 3000 0"
    ).splitlines()
    events = [tuple(map(int, l.split()[1:])) for l in trace if l.startswith(b"D ")]
    starts = [i for i, v in enumerate(events) if v[2] == 1]
    check(len(starts) == len(frames) + 1, ("wrong frame count", len(starts)))
    times = []
    previous = 0
    for t, (a, b) in enumerate(zip(starts[:-1], starts[1:], strict=True)):
        expected = b"".join(
            frames[t][j : j + WIDTH] + b"\r\n" for j in range(0, WIDTH * HEIGHT, WIDTH)
        )
        raw = bytes(v[2] for v in events[a + 1 : b])
        check(raw == expected, ("ROM frame", t, raw[:48]))
        times.append((events[b - 1][0] - previous) / 10000)
        previous = events[b - 1][0]
    if verify:
        stop = events[-1][1]
        logs = [
            subprocess.check_output(
                [
                    f"build/circuit/library-{engine}",
                    "0",
                    "0",
                    "0",
                    "4",
                    str(stop),
                    "0",
                    "0",
                    "0",
                ],
                input=rom,
                timeout=120,
            )
            for engine in ("reference", "edge")
        ]
        check(
            logs[0] == logs[1] and logs[0].endswith(f"S {stop} budget\n".encode()),
            "ROM circuit disagreement",
        )
        check(
            [int(l.split()[2], 16) for l in logs[0].splitlines() if l.startswith(b"D ")]
            == [e[2] for e in events],
            "ROM display mismatch",
        )
    stats.update(
        worstMs=max(times),
        fps=1000 * len(times) / sum(times),
        missed={f: sum(t > 1000 / f for t in times) for f in (5, 10, 15, 20, 25)},
        instructions=events[-1][1],
        writes=len(events),
    )
    return stats
