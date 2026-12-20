"""Cross-check the strict pre-capture stop and complete chip RAM."""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import trainer_fraction, trainer_limits, trainer_rtl
from .circuit import OUT, image
from .trainer_cases import Case


def replay(row):
    name, source, count, pc, _base, _group, *extra = row
    opcode = extra[0] if extra else 0x35
    keys = "<D-RUN><DISPLAY>" if name == "tail-shift" else "<DISPLAY>"
    trainer_limits.check(*row, keys=keys)
    case = Case(name, "a", source, keys=keys)
    trainer_rtl.run(
        ("timed-" if args.timed else "") + name,
        timed=args.timed,
        contacts=case.stream(),
        guard=(pc, opcode, count),
        accelerate=args.verilator,
    )


def mutations():
    """Keep corrupted П7 bytes private to the C edge process."""
    cases = json.loads(Path("build/p7/audit/cases.json").read_text())
    for offset, value, name, stop in [
        (0x214D, 0x15, "probe-228", 0x1125),
        (0x22C7, 0x35, "manual-editor", 0x22C7),
        (0x22F9, 0x1B, "manual-editor", 0x1125),
    ]:
        item = cases[name]
        data = bytearray(image("p7"))
        data[offset] = value
        raw = subprocess.check_output(
            [
                OUT / "library-edge",
                "0",
                "0",
                "0",
                "4",
                "3000000",
                "0",
                str(item["config"][2]),
                "0",
            ],
            input=data + item["keys"].encode(),
            timeout=120,
        )
        lines = [s.decode() for s in raw.splitlines() if s.startswith(b"S ")]
        if len(lines) != 1 or lines[0].split()[2:] != [
            f"{stop:04x}",
            "35" if stop == offset else "36",
            "P3_D12_D13_inputs",
        ]:
            raise ValueError((name, lines))
        print(f"П7 {offset:04x} {name} {lines[0]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--verilator", action="store_true")
    parser.add_argument("--timed", action="store_true")
    args = parser.parse_args()
    mutations()
    tail = next(trainer_fraction.examples())
    with ThreadPoolExecutor(args.jobs) as pool:
        list(
            pool.map(
                replay,
                [
                    (
                        tail.case.name,
                        tail.case.source,
                        tail.end,
                        0x03EA,
                        8,
                        "07578180a5000000",
                        0x36,
                    ),
                    *trainer_limits.LIMITS,
                ],
            )
        )
