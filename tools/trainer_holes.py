"""Directed stock keyboard experiments for gaps inside dispatch tables."""

import argparse
import hashlib
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import product
from pathlib import Path

from . import trainer_block as block
from . import trainer_explore as explore
from . import trainer_keyboard_routes as keyboard
from . import trainer_prefixes as prefixes
from . import trainer_routes as routes
from .rtl_search import minimize
from .trainer_cases import Case, algol, expression
from .trainer_frontier import census
from .trainer_rom import OUT as ROM_OUT
from .trainer_rom import SIZE, digest, load, require, rom
from .trainer_symbolic_probe import ENGINE, OUT, batch, cases, save, trace
from .trainer_symbolic_slice import predict, proposals

TARGETS = {0x293F: 0x2942, 0x39E4: 0x39EA, 0x2401: 0x2407}


def debug():
    for prefix in prefixes.examples():
        if prefix.slot == 0x291C:
            for keys in (
                "<DEBUG><DISPLAY><DISPLAY>",
                "<DEBUG><D-RUN><DISPLAY>",
                "<D-RUN><DISPLAY>",
            ):
                yield replace(prefix.case, keys=keys)
    source = prefixes.TRAINER["index-one"]["source"]
    for spaces in range(80):
        for mode in ("<DEBUG>", "<DEBUG><D-RUN>"):
            shifted = source.replace("INTEGER I\n", " " * spaces)
            yield Case(
                f"shift-{spaces}", "f", shifted, keys=mode + "<DISPLAY><DISPLAY>"
            )


def expressions():
    for lang, left, right in product(
        "af", ("+", "-", "*", "/", "**"), ("+", "-", "*", "/", "**")
    ):
        for text in (f"2{left}3{right}2", f"(2{left}3){right}2", f"2{left}(3{right}2)"):
            yield Case("math", lang, expression(lang, text))
    for op, relation in product(
        ("AND", "OR", "IMPL", "EQUIV"), ("<", ">", "=", "#", "<=", ">=")
    ):
        for rhs in ("TRUE", "FALSE", "(1<2)"):
            src = algol(
                f"B:=(2{relation}3) {op} {rhs};A:=IF B THEN 1 ELSE 0",
                "BOOLEAN B;REAL A;",
            )
            yield Case("logical", "a", src)


def programs():
    for c in (*debug(), *expressions()):
        yield c.stream()


def groups(items, fn, jobs):
    with ThreadPoolExecutor(jobs) as pool:
        for rows in pool.map(fn, [items[i : i + 24] for i in range(0, len(items), 24)]):
            yield from rows


def neighbors(pc, target, samples):
    # Take the nearest observed values on either side of the hole. Keep
    # prediction and concrete replay separate even for a perfect local fit.
    for event in sorted(samples.values(), key=lambda e: (abs(e[0] - target), e[2]))[:2]:
        if event[2] > 1000000:
            continue
        t = trace(pc, event, 1024)
        keys = cases()[event[1]][0][: event[3]]
        yield from (tuple(k) for k, _ in proposals(t, keys, [target], 48))
        positions = [p for p in t["positions"] if len(keys[p - 1]) == 2]
        if len(positions) < 2:
            continue
        x, y = positions[:2]
        variants = []
        for a, b in product(range(8), repeat=2):
            if a == int(keys[x - 1], 16) or b == int(keys[y - 1], 16):
                continue
            k = keys.copy()
            k[x - 1], k[y - 1] = f"{a:02x}", f"{b:02x}"
            variants.append((predict(t["nodes"], {x: a, y: b}) != target, tuple(k)))
        yield from (v for _, v in sorted(variants)[:32])


def stamp():
    return {
        "rom": hashlib.sha256(rom()).hexdigest(),
        "probe": digest(ENGINE),
        "source": digest(Path(__file__)),
        "closure": digest(ROM_OUT / "closure.json"),
        "reference": digest(Path("build/circuit/library-reference")),
        "edge": digest(Path("build/circuit/library-edge")),
    }


def selectors(jobs):
    base = {tuple(k) for k in programs()}
    samples = census(jobs)
    results = {}
    for pc, target in TARGETS.items():
        deck = sorted(base | set(neighbors(pc, target, samples[pc])))
        seen = Counter()
        stops = Counter()
        found = []

        def sample(group, pc=pc):
            return batch(pc, [(keys, 1000000) for keys in group])

        for k, (status, n, _, hits, _) in zip(
            deck, groups(deck, sample, jobs), strict=True
        ):
            stops[status] += 1
            seen.update(h[5] for h in hits.values())
            if target in hits:
                step, count, *_ = hits[target]
                found.append(
                    {
                        "contacts": k[:count],
                        "retired": n if status == "wait" and count == len(k) else None,
                        "events": [[step, "L", target, pc]],
                        "id": f"{target:04x}",
                    }
                )
        results[pc] = {
            "target": target,
            "selectors": seen,
            "stops": stops,
            "candidates": len(found),
        }
        print(hex(pc), seen, stops, len(found), flush=True)
        for h in sorted(found, key=lambda h: (not h["retired"], len(h["contacts"])))[
            :4
        ]:

            def keep(v, pc=pc, target=target, complete=bool(h["retired"])):
                state, _, _, found, _ = batch(pc, [(v, 1000000)])[0]
                return target in found and (not complete or state == "wait")

            keys = minimize(list(h["contacts"]), keep)
            state, n, _, hits, _ = batch(pc, [(keys, 1000000)])[0]
            step, count, *_ = hits[target]
            h.update(
                contacts=keys[:count],
                retired=n if state == "wait" and len(keys) == count else None,
                events=[[step, "L", target, pc]],
            )
            try:
                fresh = keyboard.compare(h)
            except ValueError as exc:
                if (
                    not isinstance(exc.args[0], tuple)
                    or exc.args[0][0] != "model disagreement"
                ):
                    raise
                results[pc].setdefault("stopsBeforeReplay", []).append(exc.args[0])
                continue
            require(fresh["events"] == h["events"], "wrong dispatch")
            results[pc]["verified"] = fresh
            break
    save(OUT / "holes.json", {"inputs": stamp(), "readers": results})


def alternatives():
    """Vary the start mode and nearby source layout, retaining real input timing."""
    for p in prefixes.examples():
        c = p.case
        if not c.source:
            for ending in ("", "\n", "\nEND", "<DISPLAY>"):
                yield replace(c, keys=c.keys + ending).stream()
            continue
        for pad, keys in product(
            ("", " ", "  "),
            (
                c.keys,
                "<RUN>",
                "<DEBUG><DISPLAY>",
                "<DISPLAY><DISPLAY>",
                "<D-RUN><DISPLAY>",
            ),
        ):
            yield replace(
                c, source=c.source.replace("\n", "\n" + pad, 1), keys=keys
            ).stream()


def continue_medium(item):
    # Preserve the specific frame, checksum and buttons from the reviewed run.
    addr, step = item["address"], item["step"]
    if "run" in item:
        run = item["run"]
        medium = block.input_block(run)
        config = block.settings(run)
        keys = run["contacts"]
    else:
        medium = routes.materialize(item)
        config = "0,0,0,0,0,1,0"
        keys = ["27"] + ([] if item["key"] == 256 else [f"{item['key']:02x}"])
    require(hashlib.sha256(medium).hexdigest() == item["medium"], "different medium")

    def run_model(engine):
        return subprocess.check_output(
            [
                f"build/circuit/library-{engine}",
                "1",
                "0",
                "0",
                "4",
                str(step + 2000000),
                "0",
                "1",
                "0",
                str(len(medium)),
            ],
            input=rom() + bytes([1]) * SIZE + medium + " ".join(keys).encode(),
            timeout=180,
            env={
                "ISKRA_ROM_TRACE": "1",
                "ISKRA_ROM_FOCUS": f"{addr:04x}",
                "ISKRA_P12": config,
            },
        )

    ref = run_model("reference")
    marker = f"M {step} {item.get('role', 'L')} {addr:04x} {rom()[addr]:02x}".encode()
    require(marker in ref.splitlines(), "missing cassette read")
    stop = next((l.decode() for l in ref.splitlines() if l.startswith(b"S ")), None)
    result = {"address": addr, "stop": stop}
    if not stop:
        waits = [int(l.split()[1]) for l in ref.splitlines() if l.startswith(b"W ")]
        require(
            len(waits) == len(keys) + 1 and waits[-1] >= step,
            "incomplete cassette replay",
        )
        edge = run_model("edge")
        require(
            keyboard.streams(edge) == keyboard.streams(ref), "cassette disagreement"
        )
        result["retired"] = waits[-1]
    return result


def completion(jobs):
    from .trainer_refine import extend

    extend({h["id"]: h for h in keyboard.reviewed()})
    closure = load("closure.json")
    bounded = {i for i, c in enumerate(closure["categories"]) if c == "bounded"}
    deck = sorted({tuple(k) for k in (*programs(), *alternatives())})
    stops = Counter()
    by_address = {}
    for row in groups(deck, explore.batch, jobs):
        stops[row["status"]] += 1
        if row["status"] != "wait":
            continue
        for addr in row["found"].keys() & bounded:
            if addr not in by_address or row["retired"] < by_address[addr]["retired"]:
                by_address[addr] = row
    print(len(deck), stops, sorted(by_address), flush=True)
    results = []
    for addr, row in sorted(by_address.items()):
        keys = explore.minimize(list(row["contacts"]), {addr}, 4)
        verified = explore.cold(keys, 4, {addr})
        results.append({"address": addr, "contacts": keys, "verified": verified})
    media = []
    for i in sorted(bounded):
        if str(i) in closure["media"]:
            media.append(closure["media"][str(i)])
        media.extend(closure["edited"].get(str(i), []))
    with ThreadPoolExecutor(jobs) as pool:
        extended = list(pool.map(continue_medium, media))
    save(
        OUT / "completion.json",
        {
            "inputs": stamp(),
            "extensions": digest(OUT / "extensions.json"),
            "cassette": extended,
            "targets": sorted(bounded),
            "trials": len(deck),
            "stops": stops,
            "completed": results,
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--completion", action="store_true")
    args = p.parse_args()
    (completion if args.completion else selectors)(args.jobs)
