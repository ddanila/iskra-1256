"""Artifact writer and interface to the functional CPU."""

import json
from pathlib import Path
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
):
    cmd = [ROOT / "runner", *map(str, (len(ram), start, stop, trap, int(bool(keys))))]
    if any(not 0 <= n <= 255 for n in contacts):
        raise ValueError("invalid contact")
    if domain is not None:
        cmd.append(f"sqrt={domain}")
    if bounds is not None:
        cmd.append(f"bounds={bounds}")
    if tape is not None and not boot:
        raise ValueError("cassette requires ram-exec target")
    if boot:
        from .ram_exec import unpack

        data = bytearray(data)
        kind = bytearray(kind)
        adapter = boot.get("target") == "p7-adapter"
        if adapter:
            if tape is None:
                tape = bytes(boot["tape"])
            if not tape or len(tape)>4352:
                raise ValueError("adapter cassette length")
            data[:8192] = bytes(boot["loader"])
            data[8192:] = bytes(8192)
            kind[:] = bytes([1])*8192 + bytes(8192)
        elif tape is None:
            payload = unpack(bytes(boot["tape"]))
            ram[8192 : 8192 + len(payload)] = payload
            data[:3] = bytes([0x30, 32, 0])
        else:
            data[:256] = bytes(boot["loader"])
        kind[:256] = bytes([1]) * 256
        cmd.append(
            f"{'slot' if adapter else 'exec'}={len(tape or b'')},{boot['rejected'] if tape is not None else 65535}"
        )
    if bus:
        cmd.append("bus")
    cmd.extend(map(str, contacts))
    r = subprocess.run(
        cmd,
        input=bytes(data) + bytes(kind) + bytes(ram) + (tape or b"") + keys,
        capture_output=True,
        check=False,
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
    meta = dict(
        frames=c.frames,
        locations=c.locations(c.symbols),
        decisions=c.decisions,
        sourceLines=c.mapping,
        romBytes=sum(map(bool, c.kind)),
        ramKiB=c.kib,
    )
    prefix.with_suffix(".fast.json").write_text(json.dumps(meta, indent=2) + "\n")
