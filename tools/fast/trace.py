"""Find the first mismatch between functional and circuit retirements."""

import hashlib
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from itertools import zip_longest

from ..circuit import OUT


def models(image, steps, detail=1):
    """How to start both models with this image, their input and their environment.

    They show each instruction from number detail on. 0 shows none.
    """
    d = image["debug"]
    if d["kib"] not in range(4, 65, 4):
        raise ValueError("circuit tracing takes 4 to 64 KiB of data RAM in 4 KiB boards")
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
        [OUT / f"library-{engine}", *"000", str(d["kib"]), str(steps), str(detail), *extra]
        for engine in ("reference", "edge")
    ]
    env = {**os.environ, "ISKRA_FAST_INITIAL": "1"}
    if tape:
        env["ISKRA_CARD"] = "1"
    return calls, bytes(rom + kind + initial + tape), env


def both(call, data, env):
    """Run both models at once on the same input."""
    with ThreadPoolExecutor(2) as pool:
        run = partial(subprocess.run, input=data, env=env, stdout=-1, check=True)
        return [done.stdout.splitlines() for done in pool.map(run, call)]


def difference(image, steps, keys=()):
    """The first two records that differ, or None.

    It takes the next key at each wait for one and ends at a wait without a key. The
    models first report only a running digest, so a replay may take millions of
    instructions. The last lines hold the data RAM and the cassette. A second run then
    shows the records behind the last common digest.
    """
    typed = "".join(f"{key:02x}\n" for key in keys).encode()
    calls, data, env = models(image, steps, 0)
    runs = both(calls, data + typed, env)
    if runs[0] == runs[1]:
        stop = next((row for row in runs[0] if row.startswith(b"S ")), b"budget")
        if not stop.endswith(b"budget"):
            raise ValueError(f"both models stopped: {stop.decode()}")
        if sum(row.startswith(b"W ") for row in runs[0]) < len(keys):
            raise ValueError("the program did not await every key")
        return None
    at = 0
    for rows in zip(*runs):
        if rows[0] != rows[1]:
            break
        if rows[0].startswith(b"H "):
            at = int(rows[0].split()[1])
    calls, data, env = models(image, min(steps, at + 8192), at + 1)
    runs = both(calls, data + typed, env)
    for rows in zip_longest(*runs, fillvalue=b""):
        if rows[0] != rows[1]:
            return dict(zip(("reference", "edge"), (row[:200].decode() for row in rows)))
    raise ValueError(f"the digests differ after {at} instructions, the records do not")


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
