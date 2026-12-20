"""Profile short checked windows and compare full cold chip/packed replays."""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from statistics import median

from . import trainer_rtl as rtl
from .expansion_rtl import reference
from .rtl_performance import CASES, OUT, compare, cpu, metrics
from .rtl_trials import rom_image


def workloads(full):
    _, _, source, total = next(rtl.programs())
    yield "add", {"source": source, "expected": total}, None
    deck = json.loads(Path("build/workloads.json").read_text())["programs"]
    for name in ("piton", "life"):
        if full:
            keys, expected = reference(name, 8)
        else:
            keys = next(row["contacts"] for row in deck if row["id"] == name)[:48]
            expected = None
        yield name + "-8", {"contacts": keys, "ram": 8, "p7": True}, expected


def producer(folder, p7):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env["ISKRA_BINARY"] = "1"
    if p7:
        env.update(ISKRA_P7_SESSION="1", ISKRA_EXPANSION="1")
    keys = folder / "keys"
    count = len(keys.read_text().split())
    start = cpu()
    p = subprocess.run(
        ["build/keyboard-edges", "1", str(count), keys, "1", "0"],
        input=rom_image(p7),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        timeout=120,
        check=True,
    )
    if p.stderr != (folder / "native.log").read_bytes():
        raise ValueError("window changed")
    return cpu() - start


def sample(folder):
    result = {}
    for phase, kind, count, ns in re.findall(
        r"^PROFILE (\w+) (\w+) (\d+) (\d+)$",
        (folder / "rtl.log").read_text(),
        re.MULTILINE,
    ):
        result.setdefault(phase, {})[kind] = {"samples": int(count), "cpuNs": int(ns)}
    if not result.get("boot", {}).get("clock", {}).get("samples"):
        raise ValueError("no measurements")
    return result


def windows():
    for name, options, _ in workloads(False):
        row = {}
        base = CASES / ("window-obj-" + name)
        for variant in ["obj", "packed", "profile", "packed", "obj"]:
            label = (
                "window-" + variant + "-" + name + ("-repeat" if variant in row else "")
            )
            rtl.run(label, accelerate=True, variant=variant, **options)
            folder = CASES / label
            compare(base, folder)
            row.setdefault(variant, []).append(metrics(folder))
            if variant == "profile":
                row["sampled"] = sample(folder)
                row["producerCpu"] = producer(folder, name != "add")
        row["medianCpuSpeedup"] = median(m["cpuSeconds"] for m in row["obj"]) / median(
            m["cpuSeconds"] for m in row["packed"]
        )
        yield name, row


def full_runs(action):
    for name, options, expected in workloads(True):
        base = CASES / ("bench-" + name)
        fast = CASES / ("packed-" + name)
        if action == "full":
            rtl.run(base.name, accelerate=True, variant="obj", **options)
        if action != "collect":
            rtl.run(fast.name, accelerate=True, variant="packed", **options)
        if Path(metrics(fast)["engine"]).parent.name != (
            "packed" if name == "add" else "packed8"
        ):
            raise ValueError("unexpected packed engine")
        if expected is not None and (fast / "screen.bin").read_bytes() != expected:
            raise ValueError(name + " functional output")
        if expected is not None:
            directions = {
                line.split()[2]
                for line in (fast / "observations").read_text().splitlines()
                if line.startswith("ram 1 ")
            }
            if directions != {"0", "1"}:
                raise ValueError("missing expansion traffic")
        if action == "fast":
            yield name, {"packed": metrics(fast)}
            continue
        row = compare(base, fast)
        row["packed"] = row.pop("binary")
        saved = OUT / ("base-" + name)
        if action == "collect" and (saved / "result.json").exists():
            legacy = compare(saved, fast)
            row["savedText"] = legacy["baseline"]
            row["savedTextSpeedup"] = legacy["speedup"]
        yield name, row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("profile", "full", "collect", "fast"))
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    path = OUT / {"profile": "windows.json", "fast": "fast.json"}.get(
        args.action, "extended.json"
    )
    path.unlink(missing_ok=True)
    results = windows() if args.action == "profile" else full_runs(args.action)
    report = {}
    for name, row in results:
        if args.action != "fast":
            print(name, row.get("medianCpuSpeedup", row.get("speedup")), flush=True)
        report[name] = row
    path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
