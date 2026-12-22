"""Finite byte relations for the three observed trainer TABLE fragments."""

import subprocess
import tempfile
from pathlib import Path

from . import rattle
from .trainer_rom import digest, require, rom
from .trainer_symbolic_probe import ENGINE, OUT, read, save

# Entry -> instruction boundaries, including TABLE.
PATHS = {
    0x1F3: (0x1F3, 0x1F4, 0x1F5),
    0x53: (0x53, 0x55, 0x57, 0x59),
    0x4E: (0x4E, 0x4F, 0x51, 0x59),
}
CODE = {0x1F3: "856e26", 0x53: "2435210f233826", 0x4E: "a323472f59"}


def evaluate(path, a, b):
    if path == 0x1F3:
        t, k = (a + b) & 255, 3
    elif path == 0x53:
        t, k = (a + b) & 15, 56
    elif path == 0x4E:
        t, k = (a + (b >> 4)) & 255, 71
    else:
        raise ValueError(path)
    return (t + k) & 255, int((t & 15) + (k & 15) >= 16) + 2 * (t + k >= 256)


def inverse(path, slot, a=0):
    return [
        b
        for b in range(256)
        if PATHS[path][-1] & 0xFF00 | evaluate(path, a, b)[0] == slot
    ]


def solve(path, slot):
    """Check a local inverse independently by SAT. Constrain ACC only at entry."""
    require(slot >> 8 == path >> 8, "wrong page")
    expr, k = {0x1F3: ("a+b", 3), 0x53: ("(a+b)&15", 56), 0x4E: ("a+(b>>4)", 71)}[path]
    cells = inverse(path, slot)
    with tempfile.TemporaryDirectory(dir=OUT) as d:
        src = Path(d) / "fragment.v"
        src.write_text(f"""module fragment(input [7:0] a,b,output [7:0] idx);
wire [7:0] t={expr};
assign idx=t+{k};
endmodule
""")
        script = f"read_verilog fragment.v; prep -top fragment; sat -set a 0 -set idx {slot & 255} -show b -dump_json witness.json"
        try:
            log = subprocess.check_output(
                ["yosys", "-p", script], cwd=d, timeout=30, text=True
            )
        except subprocess.TimeoutExpired:
            return {"status": "timeout"}
        witness = Path(d) / "witness.json"
        if witness.exists():
            value = int(read(witness)["signal"][0]["data"][0], 2)
            require(value in cells, "SAT disagreement")
            return {"status": "sat", "cells": cells, "example": value}
        require("no model found" in log and not cells, "unconfirmed UNSAT")
        return {"status": "unsat-at-zero-entry"}


def pilot_vectors(path, image):
    states = [(i >> 8, 0, 0) for i in range(65536)]
    with tempfile.TemporaryDirectory(dir=OUT) as d:
        file = Path(d) / "in"

        def run(rows, size, *protocol):
            file.write_bytes(b"".join(rows))
            data = subprocess.check_output(
                [rattle.BINARY, file, "1", *protocol], timeout=30
            )
            require(len(data) == size * 65536, "protocol length")
            return [data[i : i + size] for i in range(0, len(data), size)]

        for pc, nxt in zip(PATHS[path], PATHS[path][1:]):
            op, arg = image[pc : pc + 2]
            if op in (0x21, 0x2F):
                result = run((bytes([op, arg, 0, pc, *s, 0]) for s in states), 8)
                result = [r[1:] for r in result]
            else:
                result = run(
                    (
                        bytes([1, op, arg, pc & 255, *s, 0, 0, 0, 0, i & 255, 4])
                        for i, s in enumerate(states)
                    ),
                    12,
                    "memory-v1",
                )
            require(all(r[0] == nxt & 255 for r in result), "wrong next instruction")
            states = [r[1:4] for r in result]
        pc = PATHS[path][-1]
        result = run(
            (
                bytes(
                    [
                        1,
                        38,
                        0,
                        image[pc & 0xFF00 | s[0]],
                        7,
                        pc & 255,
                        pc >> 8,
                        0,
                        *s,
                        0,
                    ]
                )
                + bytes(34)
                for s in states
            ),
            54,
            "lookup-v1",
        )
        require(
            all(r[51] == pc >> 8 and not r[46] and r[47] == 2 for r in result),
            "TABLE failed",
        )
        return bytes(x for r in result for x in (r[50], r[8], r[9] + 2 * r[10]))


def verify(use_rattle):
    image = rom()
    if use_rattle:
        rattle.check_fork()
    actual = subprocess.check_output([ENGINE, "vectors", "0"], input=image, timeout=30)
    require(len(actual) == len(PATHS) * 65536 * 3, "native vector count")
    for j, path in enumerate(PATHS):
        require(
            image[path : path + len(CODE[path]) // 2].hex() == CODE[path],
            "changed fragment",
        )
        expected = bytearray()
        for i in range(65536):
            index, flags = evaluate(path, i >> 8, i & 255)
            expected.extend([index, image[path & 0xFF00 | index], flags])
        require(
            expected == actual[j * len(expected) : (j + 1) * len(expected)],
            f"C mismatch {path:x}",
        )
        if use_rattle:
            require(expected == pilot_vectors(path, image), f"Rattle mismatch {path:x}")
    if use_rattle:
        save(
            OUT / "vectors.json",
            {
                "rattle": digest(rattle.BINARY),
                "pin": rattle.PIN,
                "rows": len(actual) // 3,
                "probe": digest(ENGINE),
            },
        )
