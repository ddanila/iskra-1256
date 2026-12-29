"""Run restored expansion programs from cold power using contact input."""

import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_rtl as rtl
from .compatibility import cases, frames, verify
from .console import display


def reference(name, ram):
    entry = next(
        i
        for i in json.loads(Path("build/workloads.json").read_text())["programs"]
        if i["id"] == name
    )
    contacts = entry["contacts"]
    if ram == 4:
        # Stop just after СЧЕТ, before game input or the scheduled stop.
        end = max(
            i
            for i, t in enumerate(contacts[:-1])
            if t == "4c" and contacts[i + 1] == "51"
        )
        contacts = contacts[: end + 2]
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "frames"
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env.update(ISKRA_FRAMES=str(path), ISKRA_RAM_KIB=str(ram), ISKRA_LONG_RUN="1")
        fast = subprocess.run(
            [
                "build/functional/terminal",
                "build/functional/p7.bin",
                "build/functional/valid.bin",
            ],
            input=" ".join(contacts).encode(),
            capture_output=True,
            env=env,
            check=True,
        )
        text = display(fast.stdout)
        if ram == 8:
            case = next(c for c in cases() if c.name == name)
            problem = verify(case, text, list(frames(path)))
            if problem:
                raise ValueError((name, problem, text[-100:]))
        elif "OШИБKA 20" not in text[-120:]:
            raise ValueError((name, text[-120:]))
    return contacts, fast.stdout


def check_program(name, ram, expected):
    folder = rtl.OUT / "cases" / f"{name}-{ram}"
    if (
        not (folder / "result.json").exists()
        or (folder / "screen.bin").read_bytes() != expected
    ):
        raise ValueError((name, ram, "display mismatch"))
    transfers = {
        line.split()[2]
        for line in (folder / "observations").read_text().splitlines()
        if line.startswith("ram 1 ")
    }
    if transfers != ({"0", "1"} if ram == 8 else set()):
        raise ValueError((name, ram, "expansion reads/writes", transfers))


def program(name, ram, accelerate):
    contacts, expected = reference(name, ram)
    rtl.run(f"{name}-{ram}", contacts=contacts, p7=True, ram=ram, accelerate=accelerate)
    check_program(name, ram, expected)


# RAM in KiB, a page behind the first board, and what the load must return.
PAGES = [(4, 0x10, b"00"), (8, 0x10, b"5a"), (8, 0x20, b"00"), (64, 0x20, b"5a"), (64, 0xFF, b"5a")]


def probe():
    """Store and load on one page with a different power pattern on every board."""
    path = rtl.OUT / "page.bin"
    path.parent.mkdir(parents=True, exist_ok=True)
    for ram, page, expected in PAGES:
        image = bytes([0xF0, 0x23, page, 0x3F, 0x23, 0x5A, 0xF8, 0xB8])
        image = image.ljust(16384, b"\0")
        path.write_bytes(image)
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env["ISKRA_RETIRE_LIMIT"] = "6"
        if ram > 4:
            env.update(ISKRA_EXPANSION="5", ISKRA_BOARDS=str(ram // 4))
        trace = subprocess.check_output(
            ["build/keyboard-edges", "1", "0", "/dev/null", "0", "0"],
            input=image + Path("build/trainer/valid.bin").read_bytes(),
            env=env,
        )
        model = f"build/keyboard{ram if ram > 4 else ''}.vvp"
        result = subprocess.run(
            [
                "vvp",
                model,
                "+trainer",
                "+seed=1",
                "+extra_seed=5",
                "+latency=2",
                "+extra_latency=5",
                "+trace=/dev/stdin",
                f"+fixture={path}",
                "+retire_limit=6",
            ],
            input=trace,
            capture_output=True,
            check=False,
            timeout=30,
        )
        if result.returncode or b"fixture ACC " + expected not in result.stdout:
            raise ValueError((ram, page, result.stdout[-500:], result.stderr[-200:]))
        print(f"PASS page {page:02X} with {ram} KiB")


def limits(accelerate):
    from . import trainer
    from .firmware_words import runs
    from .rtl_search import fast as profile
    from .trainer_cases import cases as trainer_cases
    from .trainer_coverage import execute

    # Same program and final key, with or without a scheduled interrupt.
    for row in runs("trainer"):
        keys = row["contacts"]
        _, _, expected = profile("trainer", keys)
        actual = rtl.run(row["id"], contacts=keys, accelerate=accelerate)
        suffix = b"!0015 PAUSE\r\n" if "@" in keys[-1] else b"!0017 STOP\r\n"
        if actual != expected or not actual.endswith(suffix):
            raise ValueError(row["id"])
    for case in trainer_cases():
        if not case.name.startswith(("f-wide-", "f-capacity-")):
            continue
        execute(case)
        fast = trainer.replay(trainer.program(case.source) + case.keys, case.ram)
        actual = rtl.run(
            case.name,
            contacts=case.stream(),
            ram=case.ram,
            extra_delay=3,
            accelerate=accelerate,
        )
        if actual != fast:
            raise ValueError(case.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--verilator", action="store_true")
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--limits", action="store_true")
    args = parser.parse_args()
    if args.probe:
        probe()
        raise SystemExit
    if args.limits:
        limits(args.verilator)
        raise SystemExit
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = [
            pool.submit(program, name, k, args.verilator)
            for k in (8, 4)
            for name in ("life", "piton")
        ]
        for job in jobs:
            job.result()
