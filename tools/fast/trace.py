"""Find the first mismatch between functional and circuit retirements."""

import hashlib
import os
import subprocess
from itertools import zip_longest
from ..circuit import OUT


def compare(image, steps):
    d = image["debug"]
    if d["kib"] not in ((16,) if d.get("target") else (4, 8)):
        raise ValueError("circuit tracing supports stock 4/8 KiB or modified 16 KiB")
    if not 1 <= steps <= 100000:
        raise ValueError("trace budget must be 1..100000")
    initial = bytearray(256)
    for addr, n in d["initial"].items():
        initial[addr] = n
    rom, kind = bytearray(image["bytes"]), bytearray(image["kind"])
    extra = []
    tape = bytes(d.get("tape", []))
    if tape:
        rom[:256] = bytes(d["loader"])
        kind[:256] = bytes([1]) * 256
        extra = ["1", "0", str(len(tape))]
    data = rom + kind + initial + tape

    def records(engine):
        return (
            subprocess.check_output(
                [
                    OUT / ("library-" + engine),
                    "0",
                    "0",
                    "0",
                    str(d["kib"]),
                    str(steps),
                    "1",
                    *extra,
                ],
                input=data,
                env={**os.environ, "ISKRA_FAST_INITIAL": "1"},
                timeout=120,
            )
            .decode()
            .splitlines()
        )

    ref, edge = records("reference"), records("edge")
    pcs = []
    mismatch = None
    for a, b in zip_longest(ref, edge):
        if a and a.startswith("R "):
            pcs.append(int(a.split()[2], 16))
        if a != b:
            mismatch = dict(
                reference=a,
                edge=b,
                step=len(pcs) + (0 if a and a.startswith("R ") else 1),
            )
            break
    return dict(
        version=1,
        image=hashlib.sha256(bytes(image["bytes"])).hexdigest(),
        target=d.get("target", "rom"),
        initial=d["initial"],
        pcs=pcs,
        firstDifference=mismatch,
        stop=ref[-1],
        locations={pc: d["pcs"].get(pc) for pc in set(pcs)},
    )
