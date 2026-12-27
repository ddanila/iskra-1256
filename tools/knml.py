"""Д15 figure 15 entry through first external I/O, with 015-22 absent."""

import subprocess
from pathlib import Path
from .analog_run import ROOT, command, display, encode
from .credits import listing

SOURCE = Path("software/factory-knml-entry.txt")


def probe():
    ROOT.mkdir(exist_ok=True, parents=True)
    contacts = b"".join(encode(line) for line in listing(SOURCE).splitlines())
    packet = b"".join(Path(x).read_bytes() for x in command()[1:]) + contacts
    traces = []
    for engine in ("reference", "edge"):
        result = subprocess.run(
            [
                f"build/circuit/library-{engine}",
                "0",
                "0",
                "0",
                "4",
                "1000000",
                "0",
                "0",
                "0",
            ],
            input=packet,
            check=True,
            capture_output=True,
            timeout=60,
        )
        traces.append(result.stdout)
        (ROOT / f"knml-{engine}.log").write_bytes(result.stdout)
    if traces[0] != traces[1]:
        raise ValueError("КНМЛ circuit mismatch")
    lines = traces[0].splitlines()
    screen = display(
        bytes(int(line.split()[2], 16) for line in lines if line.startswith(b"D "))
    ).split(":CЧET")[-1]
    if "OШИБKA 43\r\n16 F07" not in screen or not any(
        line.startswith(b"W ") for line in lines
    ):
        raise ValueError(screen[-160:])
    print("КНМЛ entry matched, device 9 absent at F07")


if __name__ == "__main__":
    probe()
