"""Reproducible subsets of 532 §§7–8. Durations use emulated time."""

import argparse
import fcntl
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from .analog_run import ROOT, contacts, display, guest
from .compatibility import cases, run
from .supplement import inventory
from .knml import probe


def diagnostics(full):
    results = {}
    for case in cases():
        if case.name not in {
            "factory-" + n
            for n in ("01", "02", "07", "03", "04", "06", "keyboard")[
                : 7 if full else 3
            ]
        }:
            continue
        row = run(case)
        print(case.name, row["status"], row["detail"], flush=True)
        if row["status"] != (
            "PARTIAL" if case.name in {"factory-03", "factory-06"} else "PASS"
        ):
            raise ValueError(case.name)
        results[case.name] = {k: row[k] for k in ("status", "detail", "steps")}
    if len(results) != (7 if full else 3):
        raise ValueError("incomplete diagnostic set")
    return results


def endurance(seconds, resume, lock):
    if not 0 < seconds <= 1000000:
        raise ValueError(seconds)
    binary = ROOT / "soak"
    checkpoint = ROOT / "soak.bin"
    log = ROOT / "soak.log"
    raw = ROOT / "soak.raw"
    identity = ROOT / "soak.id"
    digest = sha256(
        contacts()
        + b"".join(
            p.read_bytes()
            for p in (
                binary,
                Path("build/functional/p7.bin"),
                Path("build/functional/valid.bin"),
            )
        )
    ).hexdigest()
    if resume and identity.read_text() != digest:
        raise ValueError("changed executable, ROM or program")
    if not resume:
        checkpoint.unlink(missing_ok=True)
        identity.write_text(digest)
    mode = "ab" if resume else "wb"
    with log.open(mode) as errors, raw.open(mode) as out:
        subprocess.run(
            [binary, str(seconds), str(int(resume)), checkpoint],
            pass_fds=(lock.fileno(),),
            input=contacts(),
            stdout=out,
            stderr=errors,
            check=True,
        )
    rows = log.read_text().splitlines()
    screen = display(raw.read_bytes())
    if screen.count("TECT AHAЛOГ ПPOШEЛ") != len(rows) or "HE ПPOШEЛ" in screen:
        raise ValueError("diagnostic failed")
    for i, line in enumerate(rows, 1):
        if not line.startswith(f"cycle {i} ticks "):
            raise ValueError(line)
    final = rows[-1].split()
    if int(final[3]) < seconds * 10000000:
        raise ValueError("incomplete run")
    print(rows[-1])
    return dict(
        cycles=len(rows),
        ticks=int(final[3]),
        instructions=int(final[5]),
        ram=final[7],
        identity=digest,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["smoke", "full", "soak"])
    parser.add_argument("--seconds", type=int, default=36000)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True, parents=True)
    with (ROOT / "acceptance.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_checks(args, lock)


def run_checks(args, lock):
    path = ROOT / (args.mode + ".json")
    path.unlink(missing_ok=True)
    report = dict(
        scans=len(inventory()),
        system_8="blocked: original program",
        system_10="blocked: original program",
    )
    report["before"] = diagnostics(args.mode == "full")
    if args.mode == "full":
        probe()
        report["knml"] = "entry only, circuit matched error 43 with device 9 absent"
        guest(True)
        report["analog"] = "reconstructed, circuit matched"
    if args.mode == "soak":
        report["analog_endurance"] = endurance(args.seconds, args.resume, lock)
        report["after"] = diagnostics(False)
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(path)


if __name__ == "__main__":
    main()
