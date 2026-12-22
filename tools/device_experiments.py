"""Reproduce device controls with the same contacts on both CPUs."""

from . import circuit_library as circuit, console, trainer_block
from .firmware_search import profile


def controls():
    keys = (
        b"".join(map(console.encode, ["СЕЛЕКТ(3,12,100)", 'ПЕЧАТЬ("ABC",)']))
        .decode()
        .split()
    )
    for name, polls in [
        ("ready", (0, 0, False)),
        ("slow", (2, 17, False)),
        ("empty", (2, 2, True)),
        ("absent", None),
    ]:
        row = dict(id="printer-" + name, image="p7", ramKiB=4, contacts=keys)
        if polls:
            row["daro"] = dict(zip(("resetPolls", "bytePolls", "paperOut"), polls))
        else:
            row["printerDisconnected"] = True
        yield row
    for row in trainer_block.controls():
        if row["id"] in {
            "p12-leading",
            "p12-read-loss",
            "p12-write-loss",
            "p12-no-rewind",
        }:
            yield row


def compare(item):
    row, events = profile(item)
    if events is None:
        raise ValueError(("device failed to reach wait", item))
    result = circuit.replay(row, row["image"] == "trainer", row["retired"])
    if not result["matched"]:
        raise ValueError(result)
    if "p12" not in row:
        expected = 0 if row.get("printerDisconnected") or row["daro"]["paperOut"] else 5
        if result["printerBytes"] != expected:
            raise ValueError(result)
    return dict(row, circuit=result)
