"""Exact local observations. No campaign writes to the reviewed ROM audit."""

import hashlib
import json
import subprocess
from array import array
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import circuit_library as circuit
from . import trainer_block as block
from . import trainer_rom as tr
from .trainer_closure import profile
from .trainer_rom import digest, require, rom

ROOT = Path("build/trainer-fuzz")
ENGINE = ROOT / "probe"
BASE = ROOT / "baseline.json"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")
    temp.replace(path)


def read(path):
    return json.loads(path.read_bytes())


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def key(kind, pc, x=0, y=0):
    return ord(kind) << 48 | pc << 32 | x << 16 | y


def unpack(k):
    return chr(k >> 48), (k >> 32) & 65535, (k >> 16) & 65535, k & 65535


def describe(k):
    t, p, x, y = unpack(k)
    return f"{t} ${p:04X} ${x:04X} ${y:04X}"


def config(run):
    daro = circuit.printer_settings(run) if "daro" in run else "-"
    drive = "e" if run.get("emptyTape") else "-"
    medium = b""
    if "p12" in run:
        drive = block.settings(run)
        medium = block.input_block(run)
        if "change" in run:
            a, x, b, y, fix = run["change"]
            require(
                len(medium) == 4089 and 0 <= a < 4088 and 0 <= b < 4088,
                "invalid payload",
            )
            buf = bytearray(medium)
            buf[a] ^= x
            buf[b] ^= y
            if fix:
                buf[-1] = sum(buf[:-1]) & 255
            medium = bytes(buf)
    return (
        run.get("ramKiB", 4),
        int(not run.get("printerDisconnected")),
        daro,
        drive,
        medium,
    )


def probe(runs, known=b"", limit=600000, aggregate=False):
    data = bytearray(rom() + known)
    for r in runs:
        kb, printer, daro, drive, medium = config(r)
        keys = r["contacts"]
        patch = r.get("patch", [0, "-", 0, 0])
        fields = [
            len(keys),
            kb,
            printer,
            daro,
            drive,
            len(medium),
            r.get("stop", 0),
            *patch,
        ]
        data.extend(
            (" ".join(map(str, fields)) + " ").encode()
            + medium
            + (" ".join(keys) + "\n").encode()
        )
    raw = subprocess.check_output(
        [ENGINE, str(limit), str(int(aggregate)), str(len(known) // 8)],
        input=data,
        timeout=300,
    )
    result = []
    for _run, line in zip(runs, raw.splitlines(), strict=True):
        status, steps, pc, shared, patched, *items = line.split()
        features = {int(k, 16): int(v) for k, v in (x.split(b":") for x in items)}
        result.append(
            dict(
                status=status.decode(),
                steps=int(steps),
                pc=int(pc, 16),
                shared=int(shared),
                patched=bool(int(patched)),
                features=features,
            )
        )
    return result


def pack(values):
    return array("Q", sorted(values)).tobytes()


def groups():
    audit = tr.load("audit.json")
    require(audit["rom"] == hashlib.sha256(rom()).hexdigest(), "wrong audit image")
    result = defaultdict(list)
    runs = tr.deck() + [
        dict(id=p.case.name, contacts=p.case.stream(), stop=p.end)
        for p in tr.trainer_prefixes.examples()
    ]
    for r, (name, steps, bounded) in zip(runs, audit["sessions"], strict=True):
        require(r["id"] == name and bool(r.get("stop")) == bounded, name)
        group = "bounded" if bounded else profile(r)
        if group == "4 KiB cassette disconnected":
            group = "4 KiB keyboard"
        result[group].append(dict(r, expected=steps))
    for h in tr.load("keyboard-routes.json"):
        stop = 0 if h["retired"] else max(e[0] for e in h["events"])
        result["keyboard-bounded" if stop else "keyboard-matched"].append(
            dict(
                id=h["id"],
                contacts=h["contacts"],
                expected=h["retired"] or stop,
                stop=stop,
            )
        )
    for h in tr.load("media.json")["records"]:
        r = h["run"]
        result["fault-" + h["status"]].append(
            dict(
                r,
                expected=r.get("retired") or h["step"],
                stop=0 if r.get("retired") else h["step"],
            )
        )
    for h in tr.load("routes.json"):
        result["edited-" + ("matched" if h["retired"] else "bounded")].append(
            dict(
                image="trainer",
                id=f"edited-{h['address']}",
                p12=dict(loadFrom="p12-record-" + h["source"], atBeginning=True),
                change=h["change"],
                contacts=["27"] + ([] if h["key"] == 256 else [f"{h['key']:02x}"]),
                expected=h["retired"] or h["step"],
                stop=0 if h["retired"] else h["step"],
            )
        )
    return result


def collect(batch):
    result = set()
    for r, row in zip(batch, probe(batch, limit=25000000, aggregate=True), strict=True):
        require(
            row["steps"] == r["expected"]
            and row["status"] == ("bounded" if r.get("stop") else "wait"),
            (r["id"], r["expected"], row["steps"], row["status"]),
        )
        result.update(row["features"])
    return result


def counts(keys):
    return dict(Counter(chr(k >> 48) for k in keys))


def roles(keys):
    mask = bytearray(tr.SIZE)
    for k in keys:
        t, pc, _, _ = unpack(k)
        if t in tr.BITS:
            mask[pc] |= tr.BITS[t]
    return mask


def fingerprint(g):
    return identity(
        [
            digest(ENGINE),
            digest(Path(__file__)),
            hashlib.sha256(rom()).hexdigest(),
            g,
            digest(tr.OUT / "audit.json"),
            digest(tr.OUT / "closure.json"),
            digest(tr.OUT / "graph.json"),
            digest(Path(block.__file__)),
        ]
    )


def baseline(jobs, force=False):
    g = groups()
    stamp = fingerprint(g)
    if not force and BASE.exists():
        saved = read(BASE)
        if saved["stamp"] == stamp:
            return saved
    # Prepare each sender before launching worker threads.
    for runs in g.values():
        for r in runs:
            if "loadFrom" in r.get("p12", {}):
                config(r)
    sets = {}
    with ThreadPoolExecutor(jobs) as pool:
        for name, runs in g.items():
            batch = 64 if name == "4 KiB keyboard" else 4
            keys = set().union(
                *pool.map(
                    collect, [runs[i : i + batch] for i in range(0, len(runs), batch)]
                )
            )
            sets[name] = sorted(keys)
            print(name, len(runs), counts(keys), flush=True)
    audit = tr.load("audit.json")
    completed = set().union(*(s for k, s in sets.items() if k[0].isdigit()))
    require(list(roles(completed)) == audit["roles"], "completed role disagreement")
    require(
        list(roles(sets["bounded"])) == audit["bounded"], "bounded role disagreement"
    )
    # Closure adds only the reviewed roles from supplementary keyboard routes.
    closure = tr.load("closure.json")
    stock = roles(sets["4 KiB keyboard"])
    for address, witness in closure["keyboard"].items():
        if witness["retired"]:
            role = witness["role"]
            require(key(role, int(address)) in sets["keyboard-matched"], address)
            stock[int(address)] |= tr.BITS[role]
    require(
        stock.hex() == closure["profiles"]["4 KiB keyboard"]["roles"], "stock roles"
    )
    observed = {
        (int(p), d)
        for p, ds in tr.load("graph.json")["observed"].items()
        for d in ds
        if 44 <= rom()[int(p)] <= 46
    }
    require(
        {(p, y) for t, p, x, y in map(unpack, completed) if t == "B"} == observed,
        "branch graph disagreement",
    )
    allkeys = set().union(*sets.values())
    gaps = []
    for t, p, x, _y in map(unpack, sorted(completed)):
        if t != "B":
            continue
        other = (p & ~255) | rom()[tr.next_byte(p, 1)] if not x else tr.next_byte(p, 2)
        missing = key("B", p, 1 - x, other)
        if missing not in completed:
            gaps.append(
                dict(
                    pc=p,
                    target=other,
                    alsoObserved=[k for k, s in sets.items() if missing in s],
                )
            )
    data = dict(stamp=stamp, groups=sets, gaps=gaps, counts=counts(allkeys))
    write(BASE, data)
    return data
