"""Minimize a single observed fact and check it on two cold machines."""

import gzip
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from pathlib import Path

from . import trainer_fuzz_probe as fp
from .trainer_fuzz_search import priority
from .trainer_rom import BITS, load, require, rom

LIB = Path("build/circuit")


def input_for(case):
    return {
        k: v
        for k, v in case.items()
        if k not in ("step", "steps", "status", "pc", "operator")
    }


def limit(run):
    return 20000000 if "p12" in run else 600000


def reproduce(row, k, case):
    return (
        row["status"] == case["status"]
        and k in row["features"]
        and (row["status"] == "wait" or row["pc"] == case["pc"])
    )


def minimize(case, k, known):
    run = input_for(case)
    require("patch" not in run, "synthetic case")
    keys = run["contacts"]
    size = max(1, len(keys) // 2)
    remaining = 48 if case["steps"] > 1000000 else 192
    while size and remaining:
        variants = [keys[:i] + keys[i + size :] for i in range(0, len(keys), size)]
        variants = variants[:remaining]
        remaining -= len(variants)
        if not variants:
            break
        results = fp.probe([dict(run, contacts=v) for v in variants], known, limit(run))
        for v, r in zip(variants, results, strict=True):
            if reproduce(r, k, case):
                keys = v
                break
        else:
            size //= 2
    run["contacts"] = keys
    (row,) = fp.probe([run], known, limit(run))
    require(reproduce(row, k, case), "cold probe lost target")
    return run, row


def compare(ref, edge):
    # ROM and RAM event loggers can flush in opposite order on the same step.
    def streams(raw):
        lines = raw.splitlines()
        return [
            [l for l in lines if l.startswith((b"r ", b"w ")) == ram]
            for ram in [True, False]
        ]

    for a, b in zip(streams(ref), streams(edge), strict=True):
        if a != b:
            return [
                x.decode()[:250]
                for pair in zip_longest(a, b, fillvalue=b"")
                if pair[0] != pair[1]
                for x in pair
            ][:2]
    return None


def circuit(run, k, row, where):
    require("patch" not in run, "synthetic case")
    kb, printer, daro, drive, medium = fp.config(run)
    if kb not in (4, 8):
        return {"result": "native-only"}
    env = {}
    if daro != "-":
        env["ISKRA_DARO"] = daro
    if drive not in ("-", "e"):
        env["ISKRA_P12"] = drive
    t, p, x, y = fp.unpack(k)
    step = row["features"][k]
    payload = (
        rom() + bytes([1]) * len(rom()) + medium + " ".join(run["contacts"]).encode()
    )
    if t in "OALT":
        addr = y if t == "T" else p
        env.update(ISKRA_ROM_TRACE="1", ISKRA_ROM_FOCUS=f"{addr:04x}")

    def execute(engine, end, detail):
        args = [1, 0, 0, kb, end, detail, printer, 0]
        if drive != "-":
            args.append(len(medium))
        return subprocess.check_output(
            [LIB / ("library-" + engine), *map(str, args)],
            input=payload,
            env=env,
            timeout=180,
        )

    complete = row["status"] == "wait"
    end = row["steps"] + 1 if complete or t == "G" else step
    # Keep detailed state at the target, plus a compact whole-session comparison.
    windows = [(step + (t == "G"), max(1, step - 1))]
    if end != windows[0][0]:
        windows.append((end, 0))
    digests = []
    for i, (bound, detail) in enumerate(windows):
        ref = execute("reference", bound, detail)
        edge = execute("edge", bound, detail)
        diff = compare(ref, edge)
        where.mkdir(parents=True, exist_ok=True)
        (where / f"reference-{i}.gz").write_bytes(gzip.compress(ref, mtime=0))
        if diff:
            (where / f"edge-{i}.gz").write_bytes(gzip.compress(edge, mtime=0))
            guarded = diff[1].startswith("S ") and diff[1].endswith(
                (
                    "P3_D12_D13_inputs",
                    "P4_D5_condition",
                    "P6_D18_D21_unwritten",
                    "unknown_input",
                    "unknown_ram",
                    "unknown_acc",
                )
            )
            return {
                "result": "circuit-guard" if guarded else "disagreement",
                "matchedPrefix": bool(i),
                "traces": digests,
                "difference": diff,
            }
        digests.append(hashlib.sha256(ref).hexdigest())
        lines = ref.splitlines()
        if not i:
            if t == "G":
                require(
                    any(l.startswith(f"S {step} {p:04x} ".encode()) for l in lines),
                    "missing guard",
                )
            else:
                require(lines[-1] == f"S {step} budget".encode(), "incomplete target")
                if t in "OALT":
                    tag = "L" if t == "T" else t
                    require(
                        f"M {step} {tag} {addr:04x} {rom()[addr]:02x}".encode()
                        in lines,
                        "missing ROM read",
                    )
                if t not in BITS:
                    line = next(
                        (
                            l
                            for l in lines
                            if l.startswith(f"R {step} {p:04x} ".encode())
                        ),
                        None,
                    )
                    require(line, "missing reader")
                    if t in "BERC":
                        require(
                            int(line.split()[5], 16) == (y if t == "B" else x),
                            "wrong destination",
                        )
    if complete:
        waits = [int(l.split()[1]) for l in lines if l.startswith(b"W ")]
        require(
            len(waits) == len(run["contacts"]) + 1
            and waits[-1] == row["steps"]
            and not any(l.startswith(b"S ") for l in lines),
            "missed wait",
        )
    return {
        "result": "completed" if complete else "guard" if t == "G" else "bounded",
        "traces": digests,
    }


def investigate(folder, k, case, known):
    record = {"feature": fp.describe(k), "original": case}
    try:
        run, row = minimize(case, k, known)
        record.update(run=run, step=row["features"][k], steps=row["steps"])
        record.update(circuit(run, k, row, folder / f"{k:x}"))
    except (ValueError, subprocess.SubprocessError) as exc:
        record.update(result="unconfirmed", error=str(exc)[:300])
    fp.write(folder / f"{k:x}.json", record)
    return record


def shortlist(state, cap):
    may = bytes.fromhex(load("context.json")["roles"])

    categories = load("closure.json")["categories"]

    def rank(k):
        t, p, _, _ = fp.unpack(k)
        contradiction = t in BITS and not may[p] & BITS[t]
        return (
            not contradiction,
            0
            if t in BITS and categories[p] == "open"
            else 1
            if t == "B"
            else 2
            if t == "G"
            else 3,
            priority(k),
            len(state["owners"][str(k)]["contacts"]),
            k,
        )

    result = []
    seen = set()
    guards = set()
    for k in sorted(map(int, state["owners"]), key=rank):
        if len(result) >= cap:
            break
        t, p, x, _y = fp.unpack(k)
        if t == "G" and ((p, x) in guards or len(guards) >= max(1, cap // 4)):
            continue
        case = state["owners"][str(k)]
        token = fp.identity(input_for(case))
        if token not in seen and len(result) < cap:
            if t == "G":
                guards.add((p, x))
            result.append(k)
            seen.add(token)
    return result


def review(base, state, folder, jobs, cap, only=None):
    known = fp.pack(set().union(*base["groups"].values()))
    keys = [only] if only is not None else shortlist(state, cap)
    where = (
        folder
        / "replay"
        / fp.identity(
            [
                state["stamp"],
                state["trials"],
                fp.digest(Path(__file__)),
                *[fp.digest(LIB / ("library-" + x)) for x in ["reference", "edge"]],
            ]
        )[:16]
    )

    def run(k):
        case = state["owners"][str(k)]
        path = where / f"{k:x}.json"
        if only is None and path.exists() and fp.read(path)["original"] == case:
            return fp.read(path)
        return investigate(where, k, case, known)

    with ThreadPoolExecutor(jobs) as pool:
        result = {f"{k:x}": v for k, v in zip(keys, pool.map(run, keys), strict=True)}
    path = folder / "review.json"
    if path.exists():
        prev = fp.read(path)
        if prev["path"] == str(where):
            result = prev["records"] | result
    fp.write(
        path,
        {
            "path": str(where),
            "records": result,
            "stamp": state["stamp"],
            "trials": state["trials"],
        },
    )
    return result
