"""Reproduce selected stock 4 KiB input sequences on both cold models."""

import argparse
import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .trainer_rom import BITS, SIZE, load, require, rom, save

FIXTURE = Path("firmware/trainer-keyboard-routes.json")


def streams(raw):
    # Within one retirement, the circuit logger flushes RAM/display events
    # before the ROM observation. Preserve order and timestamps per channel.
    other = []
    main = []
    for line in raw.splitlines(keepends=True):
        (other if line.startswith((b"r ", b"w ", b"D ", b"P ")) else main).append(line)
    return b"".join(main), b"".join(other)


def extract(raw, targets):
    instructions = {}
    reads = set()
    for line in raw.splitlines():
        if line.startswith(b"R "):
            _, step, pc, *_ = line.split()
            instructions[int(step)] = int(pc, 16)
        elif line.startswith(b"M "):
            parts = line.split()
            if len(parts) == 5 and parts[2].decode() in BITS:
                _, step, tag, address, value = parts
                addr = int(address, 16)
                require(int(value, 16) == rom()[addr], "changed ROM byte")
                reads.add((int(step), tag.decode(), addr))
    result = []
    for step, tag, addr in targets:
        require(
            (step, tag, addr) in reads and step in instructions,
            ("missing read", step, tag, addr),
        )
        result.append([step, tag, addr, instructions[step]])
    return result


def compare(h):
    keys = h["contacts"]
    targets = [e[:3] for e in h["events"]]
    start = min(e[0] for e in targets) - 12
    end = h["retired"] + 1 if h["retired"] else max(e[0] for e in targets)
    require(
        all(re.fullmatch(r"reset|[0-9a-f]{2}(?:@6000)?", k) for k in keys),
        "invalid contact",
    )
    payload = rom() + bytes([1]) * SIZE + " ".join(keys).encode()
    env = {"ISKRA_ROM_TRACE": "1", "ISKRA_ROM_START": str(start)}

    def run(engine):
        return subprocess.check_output(
            [
                f"build/circuit/library-{engine}",
                "1",
                "0",
                "0",
                "4",
                str(end),
                str(start),
                "1",
                "0",
            ],
            env=env,
            input=payload,
            timeout=240,
        )

    ref = run("reference")
    events = extract(ref, targets)
    edge = run("edge")
    stop = next((l.decode() for l in edge.splitlines() if l.startswith(b"S ")), None)
    require(streams(ref) == streams(edge), ("model disagreement", h["id"], stop))
    require(extract(edge, targets) == events, "different reader")
    waits = [int(l.split()[1]) for l in edge.splitlines() if l.startswith(b"W ")]
    if h["retired"]:
        require(
            not stop and len(waits) == len(keys) + 1 and waits[-1] == end - 1,
            "incomplete session",
        )
    else:
        require(
            stop == f"S {end} budget" and max(r[0] for r in events) == end,
            "missing boundary",
        )
    require(len(waits) == len(keys) + bool(h["retired"]), "unused contacts")
    if any(addr == 0x6CB for _, _, addr, _ in events):
        digit = check_division(ref, start + 12)
        for step, tag, addr, pc in events:
            if pc == 0x7D8:
                require(
                    tag == "L"
                    and addr == 0x7DA + digit
                    and f"r {step - 1} 001b {digit:02x} 0f".encode()
                    in ref.splitlines(),
                    "changed mode",
                )
    print(h["id"], len(events), "wait" if h["retired"] else "bounded", flush=True)
    return {**h, "events": events, "trace": hashlib.sha256(ref).hexdigest()}


def check_division(raw, step):
    """Check the actual entry, including the table byte, before crediting BW2."""
    lines = raw.splitlines()
    for delta, pc, dest in [
        (-6, 0xF54, 0xF8F),
        (-5, 0xF8F, 0x6D9),
        (-4, 0x6D9, 0x6C7),
        (-3, 0x6C7, 0x6C8),
        (-2, 0x6C8, 0x6C9),
        (-1, 0x6C9, 0x6CB),
    ]:
        token = f"R {step + delta} {pc:04x} {rom()[pc]:02x} -> {dest:04x} ".encode()
        require(any(l.startswith(token) for l in lines), "unexpected arithmetic entry")
    require(
        f"r {step - 7} 0031 f3 ff".encode() in lines
        and f"M {step - 6} L 0f49 8f".encode() in lines,
        "missing dispatch input",
    )
    (digit,) = (
        int(l.split()[3], 16)
        for l in lines
        if l.startswith(f"r {step - 2} 001b ".encode())
    )
    require(0 < digit < 16, "division selector")
    return digit


def reviewed():
    return json.loads(FIXTURE.read_bytes())


def replay(jobs):
    expected = reviewed()
    with ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(compare, expected))
    require(expected == results, "changed keyboard trace")
    save("keyboard-routes.json", results)


def checked(may, complete, bounded):
    rows = load("keyboard-routes.json")
    require(rows == reviewed(), "unreviewed keyboard routes")
    selected = {}
    for h in rows:
        for step, tag, i, pc in h["events"]:
            require(may[i] & BITS[tag], ("excluded keyboard role", i))
            require(not (complete[i] or bounded[i]), ("already accounted", i))
            # Several recordings share the same prefix. Prefer a completed wait.
            if i not in selected or (h["retired"] and not selected[i]["retired"]):
                selected[i] = {k: h[k] for k in ("id", "retired", "contacts")}
                selected[i].update(pc=pc, role=tag, step=step)
    for i, r in selected.items():
        dest = complete if r["retired"] else bounded
        dest[i] |= BITS[r["role"]]
    return selected


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=5)
    replay(p.parse_args().jobs)
