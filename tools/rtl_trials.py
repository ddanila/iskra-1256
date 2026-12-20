"""Fork matched, local-only decimal experiments from a checked prefix."""

import argparse
import hashlib
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from pathlib import Path

from . import trainer_fraction, trainer_limits, trainer_rtl
from .decimal_witness import probe, search
from .trainer_cases import Case

ROOT = Path.cwd()
PERF = ROOT / "build/rtl-performance"
OUT = ROOT / "build/decimal-invalid"
ROM = ROOT / "build/trainer"


def inputs():
    tail = next(trainer_fraction.examples())
    yield tail.case.name, tail.case.stream(), (tail.end, 0x3EA, 0x36)
    for name, source, count, pc, _, _, *op in trainer_limits.LIMITS:
        yield name, Case(name, "f", source).stream(), (count, pc, op[0] if op else 0x35)


def identity(image, keys, profile):
    digest = hashlib.sha256(image)
    digest.update(json.dumps([profile, keys], sort_keys=True).encode())
    return digest.hexdigest()


def rom_image(p7=False):
    if p7:
        root = ROOT / "build/functional"
        return (root / "p7.bin").read_bytes() + (root / "valid.bin").read_bytes()
    return (ROM / "rom.bin").read_bytes() + (ROM / "valid.bin").read_bytes()


def prepare(folder, label, keys, p7=False):
    (folder / f"{label}.keys").write_text("".join(k + "\n" for k in keys))
    (folder / f"{label}.schedule").write_text(trainer_rtl.contact_schedule(keys, p7))


def simulate(folder, label, keys, checkpoint, image, profile, *, batch=None):
    p7 = profile[0] == "p7"
    expanded = profile[1] == 8
    schedule = trainer_rtl.contact_schedule(keys, p7)

    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    engine = "fork"
    if batch is None:
        env["ISKRA_GUARD"] = "1"
    else:
        engine = "batch"
        env["ISKRA_BINARY"] = "1"
        if batch:
            env["ISKRA_BATCH"] = str(batch)
    if p7:
        env["ISKRA_P7_SESSION"] = "1"
    if expanded:
        env["ISKRA_EXPANSION"] = "1"
    alt = profile[-1]
    if alt is not None:
        env["ISKRA_ALT_COUNT"] = str(len(alt))
    with (
        (folder / f"{label}.trace").open("wb") as trace,
        (folder / f"{label}.native").open("wb") as log,
    ):
        subprocess.run(
            [
                PERF / "edges",
                "1",
                str(len(keys)),
                f"{label}.keys",
                "1",
                str(checkpoint),
            ],
            input=image,
            cwd=folder,
            env=env,
            stdout=trace,
            stderr=log,
            check=True,
            timeout=180,
        )
    current = rom_image(p7)
    if (folder / f"{label}.schedule").read_text() != schedule or identity(
        image, keys, profile
    ) != identity(current, (folder / f"{label}.keys").read_text().split(), profile):
        raise ValueError("checkpoint inputs changed")
    if alt is not None and (
        (folder / "alternate.keys").read_text().split() != alt
        or (folder / "alternate.schedule").read_text()
        != trainer_rtl.contact_schedule(alt, p7)
    ):
        raise ValueError("alternate schedule changed")
    with (folder / f"{label}.rtl").open("wb") as log:
        subprocess.run(
            [
                PERF / (engine + ("8" if expanded else "")) / "Vstartup_integrated",
                "+p7_session" if p7 else "+trainer",
                f"+alt_count={len(alt) if alt is not None else -1}",
                f"+trace={label}.trace",
                "+seed=1",
                f"+keys={label}.schedule",
                f"+count={len(keys)}",
                "+compact",
                f"+checkpoint={checkpoint}",
                f"+coverage={label}.obs",
                *(
                    ["+expect_guard"]
                    if batch is None
                    else ["+binary", f"+batch={batch}"]
                ),
            ],
            cwd=folder,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=300,
        )
    cold = (folder / f"{label}.rtl").read_text()
    native = (folder / f"{label}.native").read_text()
    if re.findall(r"wait (....) after (\d+)", native) != re.findall(
        r"Armed at (....) after (\d+)", cold
    ):
        raise ValueError(label + " prefix waits")
    return cold, native


def run(name, keys, guard, *, prefix=None, alternate=None, p7=False, ram=4):
    if ram not in (4, 8) or (guard and (p7 or ram != 4 or alternate is not None)):
        raise ValueError("invalid checkpoint profile")
    if not guard:
        if prefix is None:
            prefix = len(keys) - 1
        if alternate is None:
            alternate = keys[:-1] + ["4d"]
        if (
            not 0 <= prefix < min(len(keys), len(alternate))
            or keys[:prefix] != alternate[:prefix]
        ):
            raise ValueError("checkpoint prefix differs")
    folder = (OUT if guard else PERF) / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "build").mkdir(exist_ok=True)
    for item in ["functional" if p7 else "trainer", "bosgi"]:
        link = folder / "build" / item
        if not link.exists():
            link.symlink_to(ROOT / "build" / item)
    (folder / "result.json").unlink(missing_ok=True)
    for stale in folder.glob("branch*.*"):
        stale.unlink()
    image = rom_image(p7)
    checkpoint = 0 if guard else prefix + 1
    profile = ["p7" if p7 else "trainer", ram, 1, checkpoint, guard, alternate]
    stamp = identity(image, keys, profile)
    prepare(folder, "cold", keys, p7)
    if not guard:
        prepare(folder, "alternate", alternate, p7)
    cold, native = simulate(folder, "cold", keys, checkpoint, image, profile)
    data = {
        "case": name,
        "rom": profile[0],
        "ramKiB": ram,
        "prefix": prefix,
        "identity": stamp,
        "contacts": keys,
    }

    def elapsed(text):
        return float(re.search(r"elapsed ([0-9.]+)", text)[1])

    if not guard:
        # Beyond the last wait means an independent cold run, with no fork.
        other, _ = simulate(
            folder, "alternate", alternate, len(alternate) + 2, image, profile
        )
        off = int(re.search(r"checkpoint \d+ (\d+)", native)[1])
        cov = int(re.search(r"checkpoint \d+ (\d+)", cold)[1])
        suffixes = []
        for n, label, log in [(1, "cold", cold), (2, "alternate", other)]:
            child = (folder / f"branch{n}.rtl").read_text()
            for ext, position in [("trace", off), ("obs", cov)]:
                expected = (folder / f"{label}.{ext}").read_bytes()
                if (
                    expected[:position]
                    != (folder / f"cold.{ext}").read_bytes()[:position]
                    or expected[position:] != (folder / f"branch{n}.{ext}").read_bytes()
                ):
                    raise ValueError((label, ext, "resumed suffix differs"))
            if "PASS integrated startup" not in child or not log.split("elapsed")[
                0
            ].endswith(child.split("elapsed")[0]):
                raise ValueError((label, "branch stop"))
            suffixes.append(elapsed(child))
        if (folder / "branch1.trace").read_bytes() == (
            folder / "branch2.trace"
        ).read_bytes():
            raise ValueError("alternate key did not change replay")
        data.update(
            cold=elapsed(cold) - sum(suffixes),
            suffix=suffixes[0],
            alternate=alternate,
            alternateCold=elapsed(other),
            alternateSuffix=suffixes[1],
        )
        data["speedup"] = data["cold"] / data["suffix"]
    else:
        count, pc, op = guard
        marker = f"guard {pc:04x} {op:02x} after {count}"
        if marker not in native or "PASS integrated " + marker not in cold:
            raise ValueError(marker)
        fast = probe(keys)
        if not fast or fast["guard"] != guard:
            raise ValueError("fast prefix")
        # The strict text trace ends with 2048 physical words, each
        # printed as space, 16 bits and newline. Reverse chip lane order.
        with (folder / "cold.trace").open("rb") as trace:
            trace.seek(-2048 * 18, 2)
            memory = b"".join(
                int(trace.readline().strip()[::-1], 2).to_bytes(2, "big")
                for _ in range(12)
            )
        if memory.hex() != fast["ram"]:
            raise ValueError((name, "fast operands", memory.hex()))
        data["guard"] = marker
        data["capture"] = fast
        for n in (1, 2):
            rtl = (folder / f"branch{n}.rtl").read_text()
            if "PASS integrated startup" not in rtl:
                raise ValueError((name, n))
            log = (folder / f"branch{n}.native").read_text()
            if not log.startswith(
                f"trial {count} {pc:04x} {op:02x} {fast['control']}\n"
            ):
                raise ValueError((name, "capture control"))
            waits = re.findall(r"wait (....) after (\d+)", log)
            if waits != re.findall(r"Armed at (....) after (\d+)", rtl):
                raise ValueError("suffix waits")
            records = re.findall(r"^R .*", log, re.MULTILINE)
            if not waits and len(records) != 250000:
                raise ValueError("short suffix")
            mode = "slice" if n == 1 else "byte"
            expected, flags = fast[mode]
            size = 8 - (int(fast["control"], 16) & 7)
            stores = [f"W {i:04x} {expected[2 * i : 2 * i + 2]}" for i in range(size)]
            if log.splitlines()[1 : 1 + size] != stores or records[0].split()[3:] != [
                "00",
                *(str(int(f) + 1) for f in flags),
            ]:
                raise ValueError(
                    (
                        name,
                        mode,
                        "first writeback",
                        stores,
                        flags,
                        log.splitlines()[:10],
                    )
                )
            data[mode] = {
                "first": log.splitlines()[:10],
                "retired": len(records),
                "stop": waits or "budget",
                "display": re.findall(r"^D (..)$", log, re.MULTILINE),
            }
        if name == "short":
            for mode, end in [("slice", b"!0017 STOP"), ("byte", b"!0104 ERROR")]:
                if end not in bytes.fromhex("".join(data[mode]["display"])):
                    raise ValueError((name, mode, "lost display witness"))
        with (
            (folder / "branch1.native").open() as a,
            (folder / "branch2.native").open() as b,
        ):
            data["firstDifference"] = next(
                ([i, x, y] for i, (x, y) in enumerate(zip_longest(a, b)) if x != y),
                None,
            )
    (folder / "result.json").write_text(json.dumps(data, indent=2) + "\n")
    print(name, data.get("speedup", data.get("firstDifference")), flush=True)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=["checkpoint", "extended", "invalid"])
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if args.group != "invalid":
        from . import trainer

        _, _, source, _ = next(trainer_rtl.programs())
        keys = [
            f"{k:02x}" for k in trainer.contacts(trainer.program(source) + "<DISPLAY>")
        ]
        if args.group == "checkpoint":
            run("addition", keys, None)
        else:
            deck = json.loads(Path("build/workloads.json").read_text())["programs"]
            life = next(row["contacts"] for row in deck if row["id"] == "life")
            for ram in (4, 8):
                run(
                    f"trainer-{ram}",
                    keys,
                    None,
                    prefix=len(keys) - 3,
                    alternate=keys[:-1] + ["4d", "53"],
                    ram=ram,
                )
                run(
                    f"p7-{ram}",
                    life[:12],
                    None,
                    prefix=9,
                    alternate=life[:14],
                    p7=True,
                    ram=ram,
                )
                run(
                    f"entry-{ram}",
                    life[:48],
                    None,
                    prefix=45,
                    alternate=life[:50],
                    p7=True,
                    ram=ram,
                )
    else:
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT / "trials.json").unlink(missing_ok=True)
        keys, row = search()
        with ThreadPoolExecutor(args.jobs) as pool:
            jobs = [pool.submit(run, *row) for row in inputs()]
            jobs.append(pool.submit(run, "short", keys, row["guard"]))
            rows = [job.result() for job in jobs]
        (OUT / "trials.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
