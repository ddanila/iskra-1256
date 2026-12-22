"""Directed lookup experiments on the stock trainer. Generated data stays local."""

import hashlib
import json
import struct
import subprocess
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

from . import trainer_keyboard_routes as keyboard
from . import trainer_rom as tr
from .trainer_rom import digest, load, require, rom

OUT = Path("build/trainer-symbolic")
ENGINE = OUT / "probe"
PILOT = (0x1F5, 0x59)
ROW = struct.Struct("=10I6H8B")
NAMES = [
    "acc",
    "low",
    "high",
    "ptr",
    "page",
    "call",
    "branch",
    "flags",
    "address",
    "bank",
    "pc",
    "next",
    "cell",
    "slot",
    "contact",
    "caller",
    "before",
    "after",
    "input",
    "output",
    "mask",
    "value",
    "prior",
    "result",
]


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_bytes())


def identity(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


@cache
def cases():
    from .trainer_closure import profile

    result = {}
    audit = load("audit.json")
    require(audit["rom"] == hashlib.sha256(rom()).hexdigest(), "different ROM")
    deck = tr.deck() + [
        {"id": p.case.name, "contacts": p.case.stream()}
        for p in tr.trainer_prefixes.examples()
    ]
    for r, (name, steps, bounded) in zip(deck, audit["sessions"], strict=True):
        require(r["id"] == name, "session order")
        if bounded or profile(r) in ("4 KiB keyboard", "4 KiB cassette disconnected"):
            result[name] = (r["contacts"], steps, bounded)
    for h in keyboard.reviewed():
        result["keys-" + h["id"]] = (
            h["contacts"],
            h["retired"] or max(v[0] for v in h["events"]),
            not h["retired"],
        )
    return result


def payload(items):
    return (
        rom()
        + "".join(
            f"{limit} {len(keys)} " + " ".join(keys) + "\n" for keys, limit in items
        ).encode()
    )


def batch(reader, items, *, census=False):
    raw = subprocess.check_output(
        [
            ENGINE,
            "scan" if reader is None else "census" if census else "search",
            f"{reader or 0:x}",
        ],
        input=payload(items),
        timeout=300,
    )
    out = []
    for _, line in zip(items, raw.decode().splitlines(), strict=True):
        fields = line.split()
        writers = []
        while fields[0].startswith("@"):
            route, pc = fields.pop(0)[1:].split(":")
            writers.append((int(route), int(pc, 16) - 1))
        scans = []
        while fields[0].startswith("+"):
            scans.append(fields.pop(0)[1:])
        status, steps, shared, *hits = fields
        hits.extend(scans)
        slots = {}
        for hit in hits:
            addr, step, contact, caller, entry, writer, value, initial = hit.split(":")
            slots[int(addr, 16)] = [
                int(step),
                int(contact),
                int(caller, 16),
                int(entry, 16),
                int(writer, 16) - 1,
                int(value, 16),
                int(initial, 16),
            ]
        out.append((status, int(steps), int(shared), slots, writers))
    return out


def inventory():
    a = load("closure.json")
    audit = load("audit.json")
    readers = defaultdict(list)
    for i, c in enumerate(a["categories"]):
        if c != "open":
            continue
        for pc, x in a["obligations"][str(i)]["readers"]:
            if (audit["roles"][pc] | audit["bounded"][pc]) & 1:
                readers[pc].append([i, x])
    return dict(sorted(readers.items(), key=lambda item: (-len(item[1]), item[0])))


def baseline(reader, jobs):
    stamp = identity(
        [
            digest(ENGINE),
            digest(Path(__file__)),
            hashlib.sha256(rom()).hexdigest(),
            cases(),
            reader,
        ]
    )
    path = OUT / ("dispatch.json" if reader is None else f"baseline-{reader:04x}.json")
    if path.exists():
        saved = read(path)
        if saved["stamp"] == stamp:
            return saved
    deck = cases()
    names = sorted(deck, key=lambda n: deck[n][0])

    def collect(group):
        return batch(
            reader,
            [(deck[n][0], deck[n][1] + int(not deck[n][2])) for n in group],
            census=True,
        )

    records = []
    writers = set()
    with ThreadPoolExecutor(jobs) as pool:
        for i, part in enumerate(
            pool.map(collect, [names[i : i + 48] for i in range(0, len(names), 48)])
        ):
            for name, (status, steps, _, hits, origins) in zip(names[i * 48 :], part):
                writers.update(origins)
                _, expected, bounded = deck[name]
                require(
                    steps == expected and status == ("budget" if bounded else "wait"),
                    (name, status, steps, expected),
                )
                for slot, (step, index, caller, entry, *rest) in hits.items():
                    records.append([slot, name, step, index, caller, entry, *rest])
    data = {"stamp": stamp, "records": sorted(records), "writers": sorted(writers)}
    save(path, data)
    return data


def trace(reader, record, limit=256, *, contacts=None):
    """Trace data first, then nearby control dependencies. No snapshot replays."""
    slot, name, step, index, caller, *_ = record
    keys = (cases()[name][0] if contacts is None else contacts)[:index]
    image = rom()
    with tempfile.TemporaryFile(dir=OUT) as f:
        subprocess.run(
            [ENGINE, "trace", f"{reader:x}"],
            input=payload([(keys, step)]),
            stdout=f,
            timeout=60,
            check=True,
        )
        require(f.tell() == step * ROW.size, "trace length")

        def row(n):
            f.seek((n - 1) * ROW.size)
            r = dict(zip(NAMES, ROW.unpack(f.read(ROW.size)), strict=True))
            r["op"] = image[r["pc"]]
            return r

        last = row(step)
        require(
            (last["pc"], last["slot"], last["caller"]) == (reader, slot, caller),
            "wrong replay",
        )
        nodes = {}
        pending = [step]
        controls = []
        sources = []
        while (pending or controls) and len(nodes) < limit:
            n = pending.pop() if pending else controls.pop(0)
            if not n or n in nodes:
                continue
            r = row(n)
            nodes[n] = r
            if r["op"] in (0x35, 0x36, 0x3D, 0x3E):
                r["boundary"] = "decimal"
                continue
            if r["op"] == 0x29:
                if r["mask"] == 255:
                    r["boundary"] = "keyboard"
                    sources.append(r["contact"])
                else:
                    r["boundary"] = "device"
                continue
            if r["op"] == 0x28:
                r["boundary"] = "poll"
            for edge in ("branch", "call", "bank"):
                if r[edge]:
                    controls.append(r[edge])
            for edge in ("flags", "page", "ptr", "address", "acc", "high", "low"):
                ref = r[edge]
                require(ref < n, "cycle")
                if ref:
                    pending.append(ref)
        positions = list(
            dict.fromkeys(
                sources + [r["contact"] for r in nodes.values() if r["contact"]]
            )
        )
        return {
            "event": record,
            "nodes": nodes,
            "positions": positions[:8],
            "keyboard": sorted(set(sources)),
            "frontier": sorted(set(controls + pending) - nodes.keys()),
        }
