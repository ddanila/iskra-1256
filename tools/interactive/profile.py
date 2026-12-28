"""Measure executions on the Iskra functional core."""

import subprocess
from pathlib import Path
from .engine import rom, source
from .bytecode import lower, reference

OUT = Path("build/interactive")


def run(image, ram, mode="vm", keys=b""):
    data, kind, sym = image
    result = subprocess.run(
        [
            OUT / "observe",
            mode,
            str(sym.get("DONE", 65535)),
            str(sym.get("FAULT", 65535)),
        ],
        input=bytes(data) + bytes(kind) + bytes(ram) + keys,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if result.returncode:
        raise ValueError(
            f"{result.returncode} {result.stderr.decode()} {result.stdout[-120:]}"
        )
    trace = result.stdout[:-4096].decode().splitlines()
    events = {t: [] for t in "RPTKLD"}
    for row in trace[:-1]:
        t, *args = row.split()
        events[t].append(tuple(map(int, args)))
    ticks, depth, steps = events["R"][0]
    stats = dict(ticks=ticks, depth=depth, instructions=steps)
    if mode != "trainer":
        bypc = {pc: (n, time) for pc, n, time in events["P"]}
        stats["opCounts"] = {
            k[2:].lower(): bypc[pc][0]
            for k, pc in sym.items()
            if k.startswith("S_") and pc in bypc
        }
        stats["operations"] = sum(stats["opCounts"].values())
        # Each NEXT loads a token in three one-byte instructions. Count the
        # subsequent dispatch and gate separately from the operand handlers.
        starts = {v for k, v in sym.items() if k == "LOOP" or k.endswith("_FETCH")}
        fetch = {pc + i for pc in starts for i in range(3)}
        dispatch = {pc + 3 for pc in starts} | set(range(512, 768))
        for key, pcs in [("fetch", fetch), ("dispatch", dispatch)]:
            stats[key] = sum(bypc.get(pc, (0, 0))[1] for pc in pcs)
        stats["other"] = ticks - stats["fetch"] - stats["dispatch"]
    return stats, result.stdout[-4096:], events


def measure(p, engine, initial, folder=None):
    code, listing = lower(p, engine)
    expected = reference(p, initial)
    ram = bytearray(initial)
    ram[256 : 256 + len(code)] = code
    image = rom(engine)
    stats, out, _ = run(image, ram)
    for k, i in p.slots.items():
        if k[1] == "@link" or p.temporary(i):
            continue
        end = 256 + i + (8 if p.types[i] == "decimal" else 2)
        if expected[256 + i : end] != out[256 + i : end]:
            raise ValueError(
                (
                    engine,
                    k,
                    list(expected[256 + i : end]),
                    list(out[256 + i : end]),
                )
            )
    if out[512:] != expected[512:] or out[256 : 256 + len(code)] != code:
        raise ValueError("array or bytecode mismatch")
    stats.update(
        bytes=len(code),
        slots=len(p.slots),
        scalarBytes=p.used,
        rom=sum(map(bool, image[1])),
    )
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "program.fast").write_text(p.source)
        (folder / (engine + ".bin")).write_bytes(code)
        (folder / (engine + ".ram")).write_bytes(ram)
        (folder / (engine + ".lst")).write_text(
            "".join(
                f"{at:02X} line {line:3} {op} {args}\n"
                for at, line, op, args in listing
            )
        )
    return stats, out


def images():
    OUT.mkdir(exist_ok=True, parents=True)
    from .bytecode import ENGINES

    for engine in ENGINES:
        (OUT / (engine + ".asm")).write_text(source(engine))
        data, mask, _ = rom(engine)
        (OUT / (engine + ".rom")).write_bytes(data)
        (OUT / (engine + ".valid")).write_bytes(mask)
