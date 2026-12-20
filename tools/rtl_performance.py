"""Measure compact RTL replay, keeping correctness independent of machine speed."""

import argparse
import json
import os
import re
import resource
import subprocess
from pathlib import Path
from tempfile import TemporaryFile

from . import trainer_rtl as rtl
from .expansion_rtl import reference

OUT = Path("build/rtl-performance")
CASES = rtl.OUT / "cases"


def metrics(folder):
    run = json.loads((folder / "result.json").read_text())
    log = (folder / "rtl.log").read_text()
    steps = int(re.search(r"PASS integrated startup .* in (\d+) steps", log)[1])
    cpu = float(re.search(r"cpu ([\d.]+) s", log)[1])
    retired = int(run["waits"][-1][-1])
    return {
        "engine": run["engine"],
        "seconds": run["seconds"],
        "cpuSeconds": cpu,
        "steps": steps,
        "retired": retired,
        "stepsPerSecond": round(steps / run["seconds"]),
        "retiredPerSecond": round(retired / run["seconds"]),
    }


def compare(base, fast):
    for file in ("keys", "schedule", "native.log", "screen.bin"):
        if (base / file).read_bytes() != (fast / file).read_bytes():
            raise ValueError((base, fast, file))
    if set((base / "observations").read_text().splitlines()) != set(
        (fast / "observations").read_text().splitlines()
    ):
        raise ValueError("RTL coverage changed")
    old, new = metrics(base), metrics(fast)
    if old["steps"] != new["steps"]:
        raise ValueError("step count changed")
    return {"baseline": old, "binary": new, "speedup": old["seconds"] / new["seconds"]}


def cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_stime + usage.ru_utime


def profile(folder, engine=None):
    run = json.loads((folder / "result.json").read_text())
    keys = folder / "keys"
    count = len(keys.read_text().split())
    binary = "+binary" in run["args"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    if binary:
        env["ISKRA_BINARY"] = "1"
    image = b"".join(
        (Path("build/trainer") / file).read_bytes() for file in ["rom.bin", "valid.bin"]
    )
    with TemporaryFile() as trace:
        start = cpu()
        native = subprocess.run(
            ["build/keyboard-edges", "1", str(count), keys, "1", "0"],
            env=env,
            stdout=trace,
            stderr=subprocess.PIPE,
            input=image,
            check=True,
            timeout=60,
        )
        if native.stderr != (folder / "native.log").read_bytes():
            raise ValueError("producer changed")
        report = {
            "producerCpu": cpu() - start,
            "traceBytes": trace.tell(),
            "snapshotBytes": len(run["waits"]) * 2048 * (2 if binary else 18),
        }
        args = [
            engine or run["engine"],
            *(a for a in run["args"] if not a.startswith("+coverage=")),
        ]
        if binary:
            trace.seek(0)
            prefix = trace.read(25)
            for broken, reason in [
                (b"ISK0", b"bad binary trace header"),
                (prefix[:-1], b"short binary event"),
                (prefix[:4] + bytes([prefix[4] ^ 1]) + prefix[5:], b"step "),
            ]:
                bad = subprocess.run(
                    args, input=broken, capture_output=True, check=False, timeout=30
                )
                if not bad.returncode or reason not in bad.stdout + bad.stderr:
                    raise ValueError(("invalid stream accepted", reason))
        for coverage in [False, True]:
            trace.seek(0)
            start = cpu()
            result = subprocess.run(
                args + (["+coverage=" + str(OUT / "profile.obs")] if coverage else []),
                stdin=trace,
                capture_output=True,
                check=True,
                timeout=180,
            )
            report["withCoverageCpu" if coverage else "withoutCoverageCpu"] = (
                cpu() - start
            )
            if b"PASS integrated startup" not in result.stdout:
                raise ValueError("profile failed")
        if (OUT / "profile.obs").read_bytes() != (folder / "observations").read_bytes():
            raise ValueError("coverage changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--collect",
        action="store_true",
        help="compare saved base-* runs against existing bench-* runs",
    )
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    path = OUT / ("quick.json" if args.quick else "benchmark.json")
    path.unlink(missing_ok=True)
    report = {"baseline": "saved" if args.collect else "text", "cases": {}}
    for name in ["add"] if args.quick else ["add", "piton-8", "life-8"]:
        base = OUT / ("base-" + name) if args.collect else CASES / ("text-" + name)
        fast = CASES / (
            ("quick-" if args.quick and not args.collect else "bench-") + name
        )
        if not args.collect:
            if name == "add":
                _, _, source, total = next(rtl.programs())
                options = {"source": source, "expected": total}
            else:
                keys, screen = reference(name.split("-")[0], 8)
                options = {"contacts": keys, "ram": 8, "p7": True}
            for folder in (base, fast):
                output = rtl.run(
                    folder.name,
                    accelerate=True,
                    binary=folder == fast,
                    reference_build=folder == base,
                    **options,
                )
                if name != "add" and output != screen:
                    raise ValueError("functional output")
        row = compare(base, fast)
        if name == "add" and not args.collect:
            row["producerAndReplay"] = {
                "text": profile(base),
                "optimizedText": profile(base, rtl.VLT),
                "binary": profile(fast),
            }
        report["cases"][name] = row
        print(name, row, flush=True)
    path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
