"""Equipment experiments and isolated, explicitly synthetic target probes."""

import random
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path

from . import trainer_fuzz_probe as fp
from . import trainer_media_search as media
from .trainer_fuzz_search import initial, mutate
from .trainer_rom import load, next_byte, require, rom


def equipment(base, seed, count):
    rng = random.Random(seed)
    devices = fp.groups()
    printer = devices["4 KiB printer timing"]
    stock = devices["4 KiB keyboard"]
    tapes = devices["4 KiB P12"]
    # Reuse the scanner's field/console pairs, but always mount a fresh
    # recording here. No controller pointer is shared across trials.
    choices = {name: list(media.variants(name)) for name in media.SOURCES}
    for i in range(count):
        family = i % 5
        if family == 0:
            run = rng.choice(stock)
            contacts, _ = mutate(run["contacts"], rng.choice(stock)["contacts"], rng)
            kb = rng.choice([4, 8, 16, 32, 48, 64])
            yield f"keyboard-{kb}", {"ramKiB": kb, "contacts": contacts}
        elif family == 1:
            run = rng.choice(printer)
            yield (
                "printer",
                {
                    "contacts": run["contacts"],
                    "daro": {
                        "resetPolls": rng.randrange(6),
                        "bytePolls": rng.randrange(6),
                        "paperOut": rng.choice([True, False]),
                    },
                },
            )
        elif family == 2:
            run = rng.choice(tapes)
            cfg = run["p12"].copy()
            field = rng.choice(
                [
                    "lossAt",
                    "disconnectAfter",
                    "bytePolls",
                    "rewindPolls",
                    "protectedMedia",
                    "badFrame",
                ]
            )
            cfg[field] = (
                True
                if field == "protectedMedia"
                else rng.choice([1, 2, 3, 4088, 4089])
                if field in ("badFrame", "lossAt", "disconnectAfter")
                else rng.randrange(3)
            )
            yield (
                "controller-" + field,
                {
                    "id": "local",
                    "image": "trainer",
                    "contacts": run["contacts"],
                    "p12": cfg,
                },
            )
        else:
            name = rng.choice(media.SOURCES)
            cfg = {"loadFrom": "p12-record-" + name, "atBeginning": True}
            item = {
                "id": "local",
                "image": "trainer",
                "contacts": ["27", f"{rng.choice(media.KEYS):02x}"],
                "p12": cfg,
            }
            if family == 3:
                item["change"] = rng.choice(choices[name][2:])
                yield "edited" if item["change"][-1] else "payload-fault", item
            else:
                variant = rng.randrange(3)
                if variant == 0:
                    cfg["badChecksum"] = True
                if variant == 1:
                    item["change"] = [
                        rng.randrange(168, 218),
                        rng.randrange(1, 256),
                        0,
                        0,
                        1,
                    ]
                yield ["checksum", "program", "intact"][variant], item


def external(base, folder, seed, jobs, trials):
    state = initial(
        seed,
        fp.identity(
            [
                base["stamp"],
                seed,
                fp.digest(Path(__file__)),
                fp.digest(Path(media.__file__)),
            ]
        ),
    )
    known = fp.pack(set().union(*base["groups"].values()))

    def observe(item):
        name, run = item
        (row,) = fp.probe([run], known, 20000000 if "p12" in run else 600000)
        return name, run, row

    start = time.monotonic()
    with ThreadPoolExecutor(jobs) as pool:
        for name, run, row in pool.map(observe, trials):
            require("patch" not in run, "synthetic experiment")
            status = row["status"]
            state["trials"] += 1
            for field, value in (("operators", name), ("outcomes", status)):
                state[field][value] = state[field].get(value, 0) + 1
            for k, step in row["features"].items():
                token = str(k)
                state["freq"][token] = state["freq"].get(token, 0) + 1
                case = {
                    **run,
                    "operator": name,
                    "step": step,
                    "steps": row["steps"],
                    "pc": row["pc"],
                    "status": status,
                }
                prev = state["owners"].get(token)
                if not prev:
                    state["yield"][name] = state["yield"].get(name, 0) + 1
                if not prev or (len(run["contacts"]), step) < (
                    len(prev["contacts"]),
                    prev["step"],
                ):
                    state["owners"][token] = case
                by_profile = state.setdefault("profiles", {}).setdefault(name, {})
                by_profile[token] = by_profile.get(token, 0) + 1
            state["growth"].append([state["trials"], len(state["owners"])])
    state["seconds"] = time.monotonic() - start
    fp.write(folder / "state.json", state)
    return state


def hypotheses(base):
    audit = load("audit.json")
    closure = load("closure.json")
    cases = {
        r["id"]: r["contacts"]
        for name, g in fp.groups().items()
        if name in ("4 KiB keyboard", "bounded")
        for r in g
    }

    def at(pc):
        w = audit["witnesses"][pc]
        for tag in ("O", "bounded-O"):
            if tag in w and w[tag][0] in cases:
                return w[tag][:2]
        return None

    def trial(k, pc, field, arg, value, tail=0):
        name, step = at(pc)
        return (
            k,
            pc,
            {
                "contacts": cases[name],
                "stop": step + tail,
                "patch": [step, field, arg, value],
            },
        )

    for gap in base["gaps"]:
        pc = gap["pc"]
        if not at(pc):
            continue
        taken = gap["target"] != next_byte(pc, 2)
        k = fp.key("B", pc, int(taken), gap["target"])
        if pc == 0x6C9 and at(pc - 1):
            yield trial(k, pc - 1, "m", 27, 1, 1)
        for f in range(4):
            if (not (f & 1), bool(f & 1), bool(f & 2))[rom()[pc] - 44] == taken:
                yield trial(k, pc, "f", 0, f)
    for addr, category in enumerate(closure["categories"]):
        if category != "open":
            continue
        o = closure["obligations"][str(addr)]
        for pc, acc in o["readers"]:
            if at(pc):
                yield trial(fp.key("L", addr), pc, "a", 0, acc)
        for pc in o["incoming"]:
            if not at(pc):
                continue
            if rom()[pc] < 32:
                yield trial(fp.key("O", addr), pc, "b", 0, addr >> 13, 1)
            if rom()[pc] in (0x33, 0x3B):
                yield trial(fp.key("O", addr), pc, "s", 0, addr, 1)
    # A hypothetical return can exercise a byte even without a known caller.
    ret = next((p for p, v in enumerate(rom()) if v == 0x3B and at(p)), None)
    if ret is not None:
        for p, c in enumerate(closure["categories"]):
            if c == "open" and closure["obligations"][str(p)]["may"] & 1:
                yield trial(fp.key("O", p), ret, "s", 0, p, 1)


def directed(base, folder, seed, jobs, count):
    rng = random.Random(seed)
    tests = list(islice(hypotheses(base), count))
    known = fp.pack(set().union(*base["groups"].values()))

    def check(item):
        k, pc, r = item
        changed, control = fp.probe(
            [r, {a: b for a, b in r.items() if a != "patch"}], known, 25000000
        )
        if (
            changed["patched"]
            and k in changed["features"]
            and k not in control["features"]
        ):
            return {"target": fp.describe(k), "id": f"{k:x}", "pc": pc, "synthetic": r}
        return None

    with ThreadPoolExecutor(jobs) as pool:
        hits = [h for h in pool.map(check, tests) if h]
    fp.write(folder / "synthetic.json", {"attempts": len(tests), "syntheticOnly": hits})
    # Strip the intervention entirely. Reuse local keyboard inputs if available.
    stock = folder.parent / f"stock-{seed}" / "state.json"
    owners = fp.read(stock)["owners"] if stock.exists() else {}

    def trials():
        for h in hits:
            item = owners.get(str(int(h["id"], 16)))
            if item:
                yield "keyboard-candidate", {"contacts": item["contacts"]}
            keys = h["synthetic"]["contacts"]
            for _ in range(3):
                contacts, _ = mutate(keys, keys, rng)
                yield "keyboard-neighbour", {"contacts": contacts}

    return external(base, folder, seed, jobs, trials())
