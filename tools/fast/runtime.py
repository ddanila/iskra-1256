"""Artifact writer and interface to the functional CPU."""

from pathlib import Path
import os
import subprocess
from .. import assembler
from .backend import cell
from .numeric import encode, decode

ROOT = Path("build/fast")
ADDR = {cell(i): i for i in range(24, 256)}


def store(ram, cells, n):
    if not 0 <= n < 256 ** len(cells):
        raise ValueError("input out of range")
    for i, c in enumerate(cells):
        ram[ADDR[c]] = n >> (8 * i) & 255


def read(ram, cells):
    return sum(ram[ADDR[c]] << (8 * i) for i, c in enumerate(cells))


def execute(
    data,
    kind,
    ram,
    start,
    stop,
    trap=65535,
    keys=b"",
    contacts=(),
    domain=None,
    bounds=None,
    boot=None,
    tape=None,
    bus=False,
    profile=None,
    devices=None,
):
    cmd = [ROOT / "runner", *map(str, (len(ram), start, stop, trap, int(bool(keys))))]
    if any(not 0 <= n <= 255 for n in contacts):
        raise ValueError("invalid contact")
    if domain is not None:
        cmd.append(f"sqrt={domain}")
    if bounds is not None:
        cmd.append(f"bounds={bounds}")
    if tape is not None and not boot:
        raise ValueError("cassette requires unharvard target")
    if boot:
        from .targets import resolve
        from .cassette import programs, unpack

        target = resolve(boot["target"])
        target.validate(len(ram) // 1024)
        data = bytearray(data)
        kind = bytearray(kind)
        base = target.origin
        data[:base] = bytes(boot["loader"])
        kind[:] = bytes([1]) * base + bytes(len(kind) - base)
        whole = bytes(boot["tape"])
        first, *rest = programs(whole)
        count = 1 + len(rest)
        if len(whole) > len(first):
            # The program loads more from the cassette.
            tape = tape or whole
        if tape is None:
            payload = unpack(whole)
            data[base : base + len(payload)] = payload
            kind[base : base + len(payload)] = bytes([1]) * len(payload)
        elif len(programs(tape)) != count:
            raise ValueError("cassette rejected: another number of segments")
        cmd.append(f"card={len(tape or b'')},{boot['rejected']}")
        cmd.append(f"segments={count}")
    if bus:
        cmd.append("bus")
    if profile:
        cmd.append(f"profile={profile}")
    cmd.extend(map(str, contacts))
    r = subprocess.run(
        cmd,
        input=bytes(data) + bytes(kind) + bytes(ram) + (tape or b"") + keys,
        capture_output=True,
        check=False,
        env=dict(os.environ) | (devices or {}),
    )
    if r.returncode:
        raise ValueError(r.stderr.decode().strip())
    _, ticks, instructions, depth = r.stderr.split()
    return (
        dict(ticks=int(ticks), instructions=int(instructions), depth=int(depth)),
        r.stdout[-len(ram) :],
        r.stdout[: -len(ram)],
    )


def run(c, args=(), ram=None):
    f = c.frames["main"]
    if ram is None:
        ram = bytearray(c.kib * 1024)
    if len(args) != len(f["args"]):
        raise ValueError(f"main takes {len(f['args'])} arguments")
    for (typ, cells), n in zip(f["args"], args):
        store(ram, cells, encode(typ, n))
    stats, ram, display = execute(
        c.data,
        c.kind,
        ram,
        c.symbols["FN_MAIN"],
        c.symbols["DONE"],
        c.symbols["TRAP"],
        domain=c.symbols.get("SQRT_TRAP"),
        bounds=c.symbols.get("RANGE_TRAP"),
    )
    stats.update(
        result=decode(f["resultType"], read(ram, f["result"])),
        rom=sum(map(bool, c.kind)),
        cells=len(f["used"]),
    )
    return stats, ram, display


def write(c, prefix):
    assembler.write(prefix, c.source)
    prefix.with_suffix(".asm").write_text(c.source)
