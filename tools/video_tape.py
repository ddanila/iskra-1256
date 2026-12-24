"""Experimental native tape reader. Reuse the timing of the guest-recorded zones."""

import subprocess

from . import physical
from .video_rom import PLAYER, assemble
from .video_codec import check, encode, records
from .video_scene import scene, WIDTH, HEIGHT

# Select device 8, start forward playback once, then poll for each word.
# IO 4 returns the status in ACC and the data in the input latch.
READER = """
.org $0200
select:
 ADDI 8
 XCHG
 IO
 ANDI 0
 RET
start:
 CALL select
 ADDI 12
 XCHG
 ADDI 11
 IO
 ANDI 0
 RET
waitword:
 IO
again:
 ANDI 0
 ADDI 4
 IO
 ST B8
 ADD B8
 XORI 1
 BW1 again
 ADD B8
 XORI 2
 BNW1 fault
 XCHG
 RET
fault:
 JMP fault
readzone:
 ST B7
 CALL select
 ADDI 12
 CALL waitword
 ANDI 0
 ST A0
 ADD B7
 PAGE
word:
 ADDI 13
 CALL waitword
 ST [A0]
 ADD A0
 ADDK.ST 1
 ADD A0
 XORI 0
 BNW1 word
 PAGE
 RET
playzone:
 ST B7
 ST A1
 ADDI 5
 XCHG
 IO
 ANDI 0
 CALL show
 CALL show
 CALL show
 RET
"""


def medium(out, source):
    frames = list(scene())
    bodies = [
        body
        for count, body, _ in records(encode(frames, WIDTH, HEIGHT, 5, True))
        for _ in range(count)
    ]
    check(len(bodies) % 3 == 0)
    zones = []
    for i in range(0, len(bodies), 3):
        data = b"".join(bytes([len(b) - 1]) + b for b in bodies[i : i + 3])
        check(len(data) <= 256)
        zones.append(data.ljust(256, b"\0"))
    src = source.read_text().splitlines()
    result = [src[0]]
    for i, b in enumerate(b"".join(zones)):
        for bit in range(10):
            pos = i // 256 * 2561 + i % 256 * 10 + 2 + bit
            if i % 256 == 0 and bit == 0:
                result.append(src[pos - 1])
            mask = 3 if bit == 9 else 1 if b & (1 << bit) else 2
            result.append(src[pos].split()[0] + f" {mask}")
    path = out / "stream.flux"
    path.write_text("\n".join(result) + "\n")
    physical.inspect(path, b"".join(zones), 256)
    return path, zones


def run(out, source, buffers, edge=True):
    path, zones = medium(out, source)
    src = ".org 0\n ST B0\n ADDI 5\n XCHG\n IO\n ANDI 0\n ADDI 15\n CALL put\n CALL start\n"
    for _ in range(len(zones) // buffers):
        for op in ("readzone", "playzone"):
            for i in range(buffers):
                src += f" ADDI {i + 1}\n CALL {op}\n"
    src += " ADDI 1\n CALL put\nfinished:\n JMP finished\n"
    src += READER + PLAYER.replace("get:\n ADDI 1", "get:\n ADD B7")
    rom, valid = assemble(src)
    name = out / f"stream-{buffers}"
    name.with_suffix(".asm").write_text(src)
    name.with_suffix(".bin").write_bytes(rom)
    name.with_suffix(".valid").write_bytes(valid)
    logs = []
    for engine in ("reference", "edge") if edge else ("reference",):
        bus = name.with_suffix(f".{engine}.bus")
        bus.unlink(missing_ok=True)
        log = subprocess.check_output(
            [
                f"build/circuit/library-{engine}",
                "0",
                "0",
                "0",
                "4",
                "8500000",
                "0",
                "0",
                "0",
            ],
            input=rom + valid,
            env={
                "ISKRA_TAPE_MODEL": "physical",
                "ISKRA_TAPE_IN": str(path),
                "ISKRA_P12_BUS": str(bus),
            },
            timeout=300,
        )
        logs.append((log, bus.read_bytes()))
    check(
        logs[0] == logs[-1] and logs[0][0].endswith(b"S 8500000 budget\n"),
        "cassette models disagree",
    )
    events = [l.split() for l in logs[0][0].splitlines() if l.startswith(b"D ")]
    expected = bytearray([15])
    starts = []
    for frame in scene():
        starts.append(len(expected))
        expected.append(1)
        for i in range(0, len(frame), WIDTH):
            expected.extend(frame[i : i + WIDTH] + b"\r\n")
    expected.append(1)
    actual = bytes(int(l[2], 16) for l in events)
    check(
        actual == expected,
        (
            "tape frame mismatch",
            len(actual),
            next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b), None),
        ),
    )
    words = [
        l.split()
        for l in logs[0][1].splitlines()
        if b" 4 " in l and l.split()[1] == b"4"
    ]
    check(all(w[3] == b"2" for w in words), "read status")
    check(
        bytes(int(w[4], 16) for i, w in enumerate(words) if i % 257) == b"".join(zones),
        "tape data mismatch",
    )
    end = [int(w[0]) / 1e9 for w in words[256::257]]
    return dict(
        buffers=buffers,
        zones=len(end),
        firstBatchSeconds=end[buffers - 1],
        lastReadSeconds=end[-1],
        payloadBytes=len(zones) * 256,
        frames=len(starts),
        frameStarts=[int(events[i][1]) for i in starts],
    )
