"""Run a ROM on the functional processor and record keys, display and time."""

import os
import subprocess
import tempfile
from pathlib import Path

OBSERVER = "build/interactive/observe"


class Cassette:
    """A tape that keeps what one run records for the next.

    It holds whole zones, which move at once. A timed one holds the pulses of
    the reconstructed drive on two minutes of tape.
    """

    BLANK = b"P12/1 120000000000\n"

    def __init__(self, data=b"", timed=False, protected=False):
        self.data = data or (self.BLANK if timed else b"")
        self.timed = timed
        self.protected = protected  # only on the timed drive


def run(image, ram, keys=b"", p7=False, tape=None, devices=None):
    """The image is (bytes, validity, symbols). It ends at DONE or waits for a key.

    events holds K (contact, ticks, characters shown), L for a key that was
    lost, D (character, ticks) and P (address, visits, ticks). П7 polls the
    keyboard at its prompt, so p7 makes a repeated poll wait for a key.

    devices are the settings of cosim/interactive.c. They add W (code, ticks) for
    paper, A (output, millivolts, ticks) for a converter and O (command, byte, ticks)
    for all that goes to device 36.
    """
    data, kind, symbols = image
    stops = (str(symbols.get(name, 65535)) for name in ("DONE", "FAULT", "PROMPT"))
    with tempfile.TemporaryDirectory() as folder:
        before, after = Path(folder, "before"), Path(folder, "after")
        options = ["p7"] if p7 else []
        environment = dict(os.environ) | (devices or {})
        if tape:
            if tape.data:
                before.write_bytes(tape.data)
            source = before if tape.data else ""
            if tape.protected:
                environment["ISKRA_TAPE_PROTECT"] = "1"
            options += [f"{'flux' if tape.timed else 'tape'}={source}:{after}"]
        result = subprocess.run(
            [OBSERVER, *stops, str(len(ram)), *options],
            input=bytes(data) + bytes(kind) + bytes(ram) + keys,
            capture_output=True,
            check=False,
            timeout=60,
            env=environment,
        )
        if tape and after.exists():
            tape.data = after.read_bytes()
    if result.returncode:
        raise ValueError(
            f"{result.returncode} {result.stderr.decode()} {result.stdout[-120:]}"
        )
    events = {t: [] for t in "RPKLDWAO"}
    for row in result.stdout[: -len(ram)].decode().splitlines()[:-1]:
        kind, *args = row.split()
        events[kind].append(tuple(map(int, args)))
    ticks, depth, steps = events["R"][0]
    stats = dict(ticks=ticks, depth=depth, instructions=steps)
    return stats, result.stdout[-len(ram) :], events
