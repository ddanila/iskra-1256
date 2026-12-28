"""Replay exported contacts in isolated processes and localize the first drift."""

import argparse
import concurrent.futures
import hashlib
import json
import os
import subprocess
import time
from itertools import zip_longest
from pathlib import Path

if __package__:
    from .circuit import OUT, image
else:
    from circuit import OUT, image

FOLDER = OUT / "library"


def printer_settings(item):
    profile = item["daro"]
    polls = (profile["resetPolls"], profile["bytePolls"])
    if (
        item.get("printerDisconnected")
        or type(profile["paperOut"]) is not bool
        or any(type(n) is not int or not 0 <= n < 2**32 for n in polls)
    ):
        raise ValueError(f"{item['id']} invalid 015-30 configuration")
    return ",".join(map(str, (*polls, int(profile["paperOut"]))))


def window(data, start, end, *, trainer=True, daro=None):
    """Match the two models from cold start and return the detailed bus window."""
    env = os.environ.copy()
    env.pop("ISKRA_DARO", None)
    env.pop("ISKRA_P12", None)
    if daro:
        env["ISKRA_DARO"] = printer_settings(daro)

    def records(engine):
        args = [int(trainer), 0, 0, 4, end, start]
        return subprocess.check_output(
            [OUT / ("library-" + engine), *map(str, args)],
            input=data,
            env=env,
            timeout=120,
        ).splitlines()

    trace = records("reference")
    if trace != records("edge") or trace[-1] != f"S {end} budget".encode():
        raise ValueError(f"Model disagreement or early exit through step {end}")
    return [
        line.split() for line in trace if line.startswith((b"R ", b"r ", b"w ", b"D ", b"P "))
    ]


def trainer_window(case, start, end):
    """Compare a bounded keyboard run from power-on. Collect no audit credit."""
    if case.ram != 4:
        raise ValueError("These windows require a 4 KiB trainer")
    return window(image("trainer") + " ".join(case.stream()).encode(), start, end)


def expect_events(rows, *events):
    """Check selected transfers or accesses in order within a matched bus window."""
    pending = iter(events)
    expected = next(pending)
    for row in rows:
        if row[0] in (b"D", b"P"):
            continue
        kind, _, addr, value, *_ = row
        observed = (
            kind.decode(),
            int(addr, 16),
            int(row[5] if kind == b"R" else value, 16),
        )
        if observed == expected:
            expected = next(pending, None)
            if expected is None:
                return
    raise ValueError(f"Missing event {expected} in matched trace")


def check_unmapped_pair(rows, target):
    """At $2133 a missing page supplies zero without a physical RAM read."""
    if target < 4096:
        raise ValueError("Expected a target outside 4 KiB")
    pending = target
    offset = None
    for row in rows:
        if row[0] == b"r" and row[2] == b"001f":
            offset = int(row[3], 16)
        if row[0] == b"R" and row[2] == b"2133":
            page = int(row[-1].removeprefix(b"PAGE="), 16)
            if offset == pending & 255 and page == pending >> 8:
                if row[6] != b"A=00":
                    raise ValueError(f"Unexpected reply from ${pending:04X}")
                if pending == target + 1:
                    return
                pending += 1
    raise ValueError(f"Missing read at ${pending:04X}")


def replay(item, trainer, count, *, media_in=None, media_out=None, rom_image=None, rom_focus=None):
    if (media_in is None) != (media_out is None) or (media_in is not None and "p12" not in item):
        raise ValueError("explicit media require both input and output on a П12 run")
    name = item["id"]
    trace = FOLDER / (name + ".txt")
    trace.unlink(missing_ok=True)
    if rom_image is None:
        rom_image = image("trainer" if trainer else "p7")
    if len(rom_image) != 32768:
        raise ValueError("Expected 16 KiB ROM and matching validity mask")
    data = rom_image + " ".join(item["contacts"]).encode()
    kib = item.get("ramKiB", 4)
    args = [int(trainer), int(bool(item.get("rally"))), int(bool(item.get("adc"))), kib]

    # Extra arguments select printer presence and entry mode. Only a
    # third argument mounts the cassette and adds a trailing tape record.
    options = [0, 0] if item.get("printerDisconnected") else []
    if item.get("emptyTape"):
        options = [int(not item.get("printerDisconnected")), 0, 0]
    env = os.environ.copy()
    env.pop("ISKRA_DARO", None)
    env.pop("ISKRA_P12", None)
    if rom_focus is not None:
        addr, step, tag = rom_focus
        env.update(ISKRA_ROM_TRACE="1", ISKRA_ROM_FOCUS=f"{addr:04x}")
    if "daro" in item:
        env["ISKRA_DARO"] = printer_settings(item)
    if "p12" in item:
        from . import trainer_block

        env["ISKRA_P12"] = trainer_block.settings(item)
        block = trainer_block.input_block(item) if media_in is None else media_in
        options = [int(not item.get("printerDisconnected")), 0, len(block)]
        data = rom_image + block + " ".join(item["contacts"]).encode()

    def execute(engine, limit=count + 1, detail=0):
        proc = subprocess.run(
            [OUT / ("library-" + engine), *map(str, [*args, limit, detail, *options])],
            input=data,
            env=env,
            capture_output=True,
            check=False,
            timeout=180,
        )
        if proc.returncode:
            raise RuntimeError((name, engine, proc.stderr[-180:]))
        return proc.stdout.decode().splitlines()

    ref = execute("reference")
    if rom_focus is not None:
        expected = f"M {step} {tag} {addr:04x} {rom_image[addr]:02x}"
        if expected not in ref:
            raise ValueError((name, "missing focused read", expected))
    waits = [x for x in ref if x.startswith("W ")]
    if item.get("emptyTape"):
        if item.get("tapeSha256"):
            tag, size, _, _, *flags = ref[-1].split()[:7]
            tape = bytes.fromhex("".join(ref[-1].split()[7:]))
            if (tag != "T" or flags != ["1", "0", "0"] or len(tape) != int(size)
                    or hashlib.sha256(tape).hexdigest() != item["tapeSha256"]):
                raise ValueError(f"{name} cassette round trip changed")
        elif item.get("zoneSha256"):
            prefix = "T 256 0 25 1 0 0 "
            if (
                not ref[-1].startswith(prefix)
                or hashlib.sha256(bytes.fromhex(ref[-1][len(prefix) :])).hexdigest()
                != item["zoneSha256"]
            ):
                raise ValueError(f"{name} cassette state changed")
        elif ref[-1].strip() != "T 0 0 0 1 0 0":
            raise ValueError(f"{name} expected an empty cassette")
    if "p12" in item:
        expected = trainer_block.expected_block(item) if media_out is None else media_out
        media = ref[-1].split()
        if (media[0] != "T" or len(media) not in (7, 8)
                or bytes.fromhex("".join(media[7:])) != expected):
            raise ValueError(f"{name} changed trainer block")
    footer = 1 + bool(options) + (len(options) == 3)
    if (
        not ref[-kib * 16 - footer].startswith(f"W {count} ")
        or len(waits) != len(item["contacts"]) + 1
    ):
        raise ValueError(f"{name} reference did not reproduce the catalog profile")
    edge = execute("edge")
    result = {
        "id": name,
        "retired": count,
        "contacts": len(item["contacts"]),
        "matched": edge == ref,
        "displayBytes": sum(x.startswith("D ") for x in ref),
        "printerBytes": sum(x.startswith("P ") for x in ref),
        "sha256": hashlib.sha256(("\n".join(ref) + "\n").encode()).hexdigest(),
    }
    if ref != edge:
        a, b = next((a, b) for a, b in zip_longest(edge, ref, fillvalue="") if a != b)
        n = min(int(x.split()[1]) for x in (a, b) if x)
        print(name, a[:80], b[:80], flush=True)
        result["difference"] = [a, b]
        # Include the entire preceding checkpoint interval. A byte emitted
        # while executing instruction n+1 is stamped with n retirements.
        start = max(1, n - 4100)
        traces = [execute(x, n + 2, start) for x in ("edge", "reference")]
        lines = list(zip_longest(*traces, fillvalue=""))
        i = next((i for i, (l, r) in enumerate(lines) if l != r), len(lines))
        trace.write_text(
            "edge | reference\n"
            + "\n".join(l + " | " + r for l, r in lines[max(0, i - 24) : i + 4])
            + "\n"
        )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("names", nargs="*")
    options = parser.parse_args()
    if (
        "iskra_functional"
        in subprocess.check_output(["nm", OUT / "library-edge"]).decode()
    ):
        raise RuntimeError("Functional CPU linked into circuit executable")
    manifest = json.loads(Path("build/workloads.json").read_text())
    sessions = json.loads(Path("build/isa-profile/sessions.json").read_text())
    items = [
        (item, trainer)
        for trainer in (False, True)
        for item in (manifest["trainer"] if trainer else manifest)["programs"]
    ]
    if (
        not items
        or len(items) != len(sessions)
        or {i["id"] for i, _ in items} != set(sessions)
    ):
        raise ValueError("Catalog and ISA profile differ")
    if set(options.names) - set(sessions):
        parser.error("Unknown session ID")
    tasks = [
        (item, trainer, sum(sessions[item["id"]]["counts"].values()))
        for item, trainer in items
        if not options.names or item["id"] in options.names
    ]
    tasks.sort(key=lambda t: -t[2])
    FOLDER.mkdir(exist_ok=True)
    report = FOLDER / ("subset.json" if options.names else "results.json")
    report.unlink(missing_ok=True)
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(options.jobs) as pool:
        futures = [pool.submit(replay, *task) for task in tasks]
        results = [f.result() for f in futures]
    passed = sum(x["matched"] for x in results)
    print(
        f"{passed}/{len(results)} sessions matched in {time.monotonic() - start:.2f} seconds"
    )
    report.write_text(json.dumps(results, indent=2) + "\n")
    if passed != len(results):
        raise SystemExit(f"See first differences in {FOLDER}")


if __name__ == "__main__":
    main()
