"""Reproduce candidate input blocks from RECORD and compare both cold machines."""

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import trainer_block as block
from .trainer_rom import SIZE, load, require, rom, save

FIXTURE = Path("firmware/trainer-routes.json")


def materialize(h):
    before = block.record("p12-record-" + h["source"])
    a, x, b, y, fix = h["change"]
    require(
        0 <= a < 4088
        and 0 <= b < 4088
        and 0 < x < 256
        and 0 <= y < 256
        and fix in (0, 1),
        h,
    )
    require(not y or (a, b) == (41, 88), "only paired interpreter and console state")
    buf = bytearray(before)
    buf[a] ^= x
    buf[b] ^= y
    if fix:
        buf[-1] = sum(buf[:-1]) & 255
    return bytes(buf)


def compare(h):
    medium = materialize(h)
    addr, step = h["address"], h["step"]
    keys = ["27"] + ([] if h["key"] == 256 else [f"{h['key']:02x}"])
    payload = rom() + bytes([1]) * SIZE + medium + " ".join(keys).encode()
    env = {
        "ISKRA_ROM_TRACE": "1",
        "ISKRA_ROM_FOCUS": f"{addr:04x}",
        "ISKRA_P12": "0,0,0,0,0,1,0",
    }

    def run(engine, limit):
        return subprocess.check_output(
            [
                f"build/circuit/library-{engine}",
                "1",
                "0",
                "0",
                "4",
                str(limit),
                str(step),
                "1",
                "0",
                str(len(medium)),
            ],
            env=env,
            input=payload,
            timeout=180,
        )

    limit = step + 500000
    ref = run("reference", limit)
    waits = [int(l.split()[1]) for l in ref.splitlines() if l.startswith(b"W ")]
    complete = (
        len(waits) == len(keys) + 1
        and waits[-1] >= step
        and not any(l.startswith(b"S ") for l in ref.splitlines())
    )
    if not complete:
        limit = step
        ref = run("reference", limit)
        require(ref.endswith(f"S {step} budget\n".encode()), h)
    marker = f"M {step} {h['role']} {addr:04x} {rom()[addr]:02x}".encode()
    require(marker in ref.splitlines(), ("missing read", h))
    pc = h["pc"]
    instruction = f"R {step} {pc:04x} {rom()[pc]:02x} -> ".encode()
    require(
        any(line.startswith(instruction) for line in ref.splitlines()),
        ("wrong reader", h),
    )
    edge = run("edge", limit)

    # The two loggers flush RAM events on opposite sides of the ROM event.
    # Preserve the retirement number and order within each stream.
    def streams(raw):
        lines = raw.splitlines(keepends=True)
        return tuple(
            b"".join(l for l in lines if l.startswith((b"r ", b"w ")) == ram)
            for ram in (False, True)
        )

    require(streams(edge) == streams(ref), ("circuit disagreement", h))
    # Keep the existing compact trace digest independent of verbose logging.
    compact = b"".join(
        l
        for l in ref.splitlines(keepends=True)
        if not l.startswith((b"r ", b"w ", b"R ")) and b" live=" not in l
    )
    print(
        f"${addr:04X}",
        h["source"],
        step,
        "completed" if complete else "bounded",
        flush=True,
    )
    return {
        **h,
        "retired": waits[-1] if complete else None,
        "trace": hashlib.sha256(compact).hexdigest(),
        "medium": hashlib.sha256(medium).hexdigest(),
    }


def choose(hits):
    best = {}

    def cost(h):
        _, x, _, y, fix = h["change"]
        return (
            bool(y),
            h["key"] != 256,
            not fix,
            x.bit_count() + y.bit_count(),
            h["source"] != "cold",
            h["step"],
        )

    for h in sorted(hits, key=cost):
        best.setdefault(h["address"], h)
    return [best[k] for k in sorted(best)]


def replay(jobs, discover):
    if discover:
        hits = load("media-search.json")["hits"]
        rows = choose(hits)
        found = {h["address"] for h in rows}
        rows += choose(
            [
                h
                for h in load("program-search.json")["hits"]
                if h["address"] not in found
            ]
        )
        rows += choose(
            [
                h
                for h in hits
                if h["pc"] == 0x15F2
                and h["address"] == 0x15F8
                and h["role"] == "L"
                and h not in rows
            ]
        )
    else:
        rows = json.loads(FIXTURE.read_bytes())
    for name in {r["source"] for r in rows}:
        block.record("p12-record-" + name)
    with ThreadPoolExecutor(jobs) as pool:
        verified = list(pool.map(compare, rows))
    if not discover:
        require(rows == verified, "changed route")
    save("candidates.json" if discover else "routes.json", verified)


def checked(may, complete, bounded):
    rows = load("routes.json")
    require(rows == json.loads(FIXTURE.read_bytes()), "unreviewed routes")
    groups = {}
    from .trainer_rom import BITS

    for h in rows:
        require(
            h["change"][-1] == 1 and h["key"] in (83, 186, 256),
            "unsupported edited input",
        )
        i = h["address"]
        bit = BITS[h["role"]]
        require(
            may[i] & bit and hashlib.sha256(materialize(h)).hexdigest() == h["medium"],
            h,
        )
        if i not in groups:
            require(not complete[i] and not bounded[i], i)
            groups[i] = []
        mask = complete if h["retired"] else bounded
        mask[i] |= bit
        groups[i].append(h)
    return groups


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=5)
    p.add_argument("--discover", action="store_true")
    args = p.parse_args()
    replay(args.jobs, args.discover)
