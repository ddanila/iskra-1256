"""Run a ROM on the functional processor and record keys, display and time."""

import subprocess

OBSERVER = "build/interactive/observe"


def run(image, ram, keys=b"", p7=False):
    """The image is (bytes, validity, symbols). It ends at DONE or waits for a key.

    events holds K (contact, ticks, characters shown), L for a key that was
    lost, D (character, ticks) and P (address, visits, ticks). П7 polls the
    keyboard at its prompt, so p7 makes a repeated poll wait for a key.
    """
    data, kind, symbols = image
    stops = (str(symbols.get(name, 65535)) for name in ("DONE", "FAULT"))
    result = subprocess.run(
        [OBSERVER, *stops, str(len(ram)), *(["p7"] if p7 else [])],
        input=bytes(data) + bytes(kind) + bytes(ram) + keys,
        capture_output=True,
        check=False,
        timeout=60,
    )
    if result.returncode:
        raise ValueError(
            f"{result.returncode} {result.stderr.decode()} {result.stdout[-120:]}"
        )
    events = {t: [] for t in "RPKLD"}
    for row in result.stdout[: -len(ram)].decode().splitlines()[:-1]:
        kind, *args = row.split()
        events[kind].append(tuple(map(int, args)))
    ticks, depth, steps = events["R"][0]
    stats = dict(ticks=ticks, depth=depth, instructions=steps)
    return stats, result.stdout[-len(ram) :], events
