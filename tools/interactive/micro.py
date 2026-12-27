"""Subtract common startup and halt costs to isolate one repeated operation."""

from .bytecode import ENGINES, layout, verify
from .profile import run
from .engine import rom


def probe(engine, op, n=32):
    spec = list(layout(engine))

    def instr(name, *args):
        return bytes([spec.index(name), *args])

    if engine.startswith("stack"):
        body = instr("push", 160) + instr("push", 162) + instr(op) + instr("pop", 160)
    else:
        body = instr(op, 160, 160, 162)
    if op == "add" and "plus" in spec:
        body = instr("plus", 160, 162)
    n = min(n, 159 // len(body))

    def execute(count):
        code = body * count + instr("halt")
        verify(code, engine)
        ram = bytearray(4096)
        ram[256 : 256 + len(code)] = code
        ram[416] = 1
        ram[418] = 3
        return run(rom(engine), ram)

    baseline = execute(0)[0]
    stats, out, _ = execute(n)
    if out[416] != (1 + n * 3 if op == "add" else 3**n) % 256:
        raise ValueError("incorrect microbenchmark")
    return {
        k: (stats[k] - baseline[k]) / n
        for k in ("ticks", "instructions", "operations", "fetch", "dispatch", "other")
    }


def micro():
    return {op: {e: probe(e, op) for e in ENGINES} for op in ("add", "mul")}
