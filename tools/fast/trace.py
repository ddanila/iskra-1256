"""Find the first mismatch between functional and circuit retirements."""

import hashlib
import os
import subprocess
import tempfile
from itertools import zip_longest
from ..circuit import OUT


def models(image, steps):
    """How to start both models with this image, their input and their environment."""
    d = image["debug"]
    if d["kib"] not in (4, 8):
        raise ValueError("circuit tracing supports 4/8 KiB data RAM")
    initial = bytearray(256)
    for addr, n in d["initial"].items():
        initial[addr] = n
    rom, kind = bytearray(image["bytes"]), bytearray(image["kind"])
    extra = []
    tape = bytes(d.get("tape", []))
    if tape:
        rom[:] = bytes(d["loader"]) + bytes(8192)
        kind[:] = bytes([1]) * 8192 + bytes(8192)
        extra = ["1", "0", str(len(tape))]
    calls = [
        [OUT / f"library-{engine}", *"000", str(d["kib"]), str(steps), "1", *extra]
        for engine in ("reference", "edge")
    ]
    env = {**os.environ, "ISKRA_FAST_INITIAL": "1"}
    if tape:
        env["ISKRA_CARD"] = "1"
    return calls, bytes(rom + kind + initial + tape), env


def difference(image, steps):
    """The first two records that differ, or None. Both models run at once and nothing
    is kept, so the replay may take millions of instructions."""
    calls, data, env = models(image, steps)
    with tempfile.NamedTemporaryFile() as file:
        file.write(data)
        file.flush()
        runs = []
        for call in calls:
            with open(file.name, "rb") as source:
                run = subprocess.Popen(call, stdin=source, stdout=-1, env=env)
                runs.append(run)
        found, before = None, b""
        try:
            while not found:
                a, b = (run.stdout.read(1 << 20) for run in runs)
                if a != b:
                    n = next(
                        (i for i, (x, y) in enumerate(zip(a, b)) if x != y),
                        min(len(a), len(b)),
                    )
                    start = (before + a[:n]).rfind(b"\n") + 1
                    found = [
                        (before + x)[start:].split(b"\n")[0].decode() for x in (a, b)
                    ]
                elif not a:
                    break
                before = a[-4096:]
        finally:
            for run in runs:
                run.stdout.close()
                run.wait()
        return found and dict(zip(("reference", "edge"), found))


def compare(image, steps):
    if not 1 <= steps <= 400000:
        raise ValueError("trace budget must be 1..400000")
    calls, data, env = models(image, steps)
    d = image["debug"]
    ref, edge = (
        subprocess.check_output(call, input=data, env=env, timeout=120)
        .decode()
        .splitlines()
        for call in calls
    )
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
