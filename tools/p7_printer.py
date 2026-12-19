"""Compare СЕЛЕКТ for buffered printing and console redirection."""

import json
from pathlib import Path

from . import circuit_library as circuit
from .console import display, encode
from .reading_stops import ordered_stops

EXAMPLES = json.loads(
    (
        Path(__file__).resolve().parents[1] / "firmware/p7-printer-replays.json"
    ).read_text()
)


def runs():
    for name, example in EXAMPLES.items():
        run = {
            "id": name,
            "image": "p7",
            "ramKiB": 4,
            "contacts": b"".join(map(encode, example["lines"])).decode().split(),
        }
        for option in ("daro", "printerDisconnected"):
            if option in example:
                run[option] = example[option]
        yield run


def validate(name, output, paper):
    example = EXAMPLES[name]
    if display(output) != example["display"] or paper.hex() != example["paperHex"]:
        raise ValueError(f"{name} changed device routing, display or paper contents")


def console_fault():
    """Compare a bounded prefix. There is no final keyboard wait to put in the audit."""
    item = next(r for r in runs() if r["id"] == "p7-print-console")
    item["daro"] = dict(item["daro"], paperOut=True)
    data = circuit.image("p7") + " ".join(item["contacts"]).encode()
    origin = 35463
    period = 103
    rows = circuit.window(
        data, origin, origin + period * 12 - 1, trainer=False, daro=item
    )
    retired = [row for row in rows if row[0] == b"R"]
    for i in range(12):
        turn = retired[i * period : (i + 1) * period]
        if (
            turn[0][2] != b"1e58"
            or turn[0][6] != b"A=00"
            or turn[0][7] != f"SP={(8 + 4 * i) % 16:x}".encode()
            or turn[8][2:6] != [b"1e64", b"2c", b"->", b"1ef5"]
            or turn[9][2:6] != [b"1ef5", b"13", b"->", b"13c7"]
            or [r[2] for r in turn] != [r[2] for r in retired[:period]]
        ):
            raise ValueError("unexpected path through the redirected display failure")
    if any(row[0] in (b"P", b"D") and int(row[1]) >= origin for row in rows):
        raise ValueError("unexpected character during the failed diagnostic")
    if [(int(r[1]), r[3]) for r in rows if r[:1] == [b"w"] and r[2] == b"002e"] != [
        (origin + 53 + i * period, b"2a") for i in range(12)
    ]:
        raise ValueError("display diagnostic is no longer 42")
    print(
        "СЕЛЕКТ(16,12,100) · status zero repeats error 42 every 103 steps, SP advances by four"
    )


def guide(name, rows, mark):
    example = EXAMPLES["p7-" + name]
    busy = "daro" in example
    selected = next(
        i for i, row in enumerate(rows) if row[0] == 0x11AC and row[7] == 12
    )
    start = ordered_stops(name, rows, mark, start=selected)
    start(
        0x11AC,
        "Select device 12",
        "Command zero sends the device number in OUT. Inspect W1 before interpreting the low digit of the reply.",
        acc=0,
    )
    if example.get("printerDisconnected"):
        start(
            0x11AE,
            "No reply",
            "W1 is clear. No poll or print command was sent.",
            dest=0x11F9,
        )
        start(
            0x13C6,
            "Error 43",
            "The ladder starts one increment later than for an answered fault.",
            acc=0,
        )
        return
    start(
        0x11B3,
        "Selection confirmed",
        "Reply two accepts the selection even when the status poll will report a fault.",
        dest=0x11B5,
    )
    paper = bytes.fromhex(example["paperHex"])
    if "16," in example["lines"][0]:
        writes = [r for r in rows if r[0] == 0x1E6B and r[7] == 12]
        if bytes(r[9] for r in writes) != paper or any(r[3] & 255 != 9 for r in writes):
            raise ValueError(f"{name} console bytes changed")
        start(
            0x1E58,
            "Poll the console",
            "The console selector at $7F now names the printer. Send command four.",
            acc=4,
        )
        start(
            0x1E6B,
            "Console command nine",
            "The first byte is $0F. The next one is the $03 screen clear.",
            acc=9,
        )
        if busy:
            start(
                0x1E72,
                "Accept status one",
                "A busy reply to a write counts as success. Return before asking for the next byte.",
                dest=0x1E79,
            )
            start(
                0x1E5F,
                "Retry the poll",
                "The same status on command four repeats the poll.",
                dest=0x1E57,
            )
        else:
            start(
                0x1E77,
                "Accept status two",
                "The immediate model returns two for the write. The second check accepts it.",
                dest=0x1E79,
            )
        visible = [r for r in rows if r[0] == 0x3148]
        if bytes(r[9] for r in visible) != b"ABC\n\r" or any(
            r[7] != 5 or r[3] & 255 != 9 for r in visible
        ):
            raise ValueError(f"{name} program output was redirected")
        # A stored program can print before the first redirected prompt.
        first = rows.index(visible[0])
        mark(
            first,
            "Program output",
            "ПЕЧАТЬ still sends A through the buffer to device five. B, C, LF and CR follow.",
        )
        return
    if example.get("daro", {}).get("paperOut"):
        start(
            0x312C,
            "Reply zero",
            "Status zero reads $36 at $312E. No character has left the buffer.",
            dispatch=(0x312E, 0x36),
        )
        start(
            0x3136,
            "Change bank",
            "The call on the next step takes its target from the other bank.",
        )
        start(
            0x3137,
            "Error 44",
            "Enter the ladder at $13C5. For a stored program the diagnostic includes the failing line.",
            dest=0x13C5,
        )
        return
    start(
        0x312C,
        "Ready to fetch",
        "Status two selects the shared return at $3140.",
        dispatch=(0x3130, 0x40),
    )
    start(
        0x3110,
        "Read the buffer",
        "Fetch at BD:A7 and retreat the cursor. B3:A2 counts the remaining bytes.",
        dest=0x30C2,
    )
    sent = [r for r in rows if r[0] == 0x3148 and r[7] == 12]
    commands = {b"A": [10], b"ABC": [8, 9, 10], b"ABC\n\r": [8, 9, 10, 8, 10]}[paper]
    if bytes(r[9] for r in sent) != paper or [r[3] & 255 for r in sent] != commands:
        raise ValueError(f"{name} wrong command framing")
    if len(sent) == 1:
        start(
            0x3114,
            "One byte",
            "A1.low is one after the first fetch. Replace command eight with ten.",
            dest=0x311E,
        )
        start(
            0x3148,
            "Last byte",
            "Both commas suppress the line ending. A is the entire transfer.",
            acc=10,
        )
        return
    start(
        0x3148,
        "First byte",
        "Send A with command eight. The low digit of status is dispatched separately from a poll.",
        acc=8,
    )
    start(
        0x314D,
        "Write accepted",
        "The shared return leaves command selection to the caller.",
        dispatch=(0x3150 if busy else 0x3151, 0x40),
    )
    if busy:
        start(
            0x312C,
            "Poll again",
            "Status one now repeats command four. Two busy replies precede completion in this run.",
            dispatch=(0x312F, 0x23),
        )
    start(0x3148, "Interior byte", "Only B uses command nine in this buffer.", acc=9)
    start(
        0x3114,
        "Buffer exhausted",
        "C makes the remaining count zero, so select BE instead of the current command.",
        dest=0x311E,
    )
    start(0x3148, "Final byte", "Send C with command ten.", acc=10)
    if paper.endswith(b"\n\r"):
        start(
            0x3148,
            "New buffer",
            "LF starts a separate transfer with command eight. CR finishes it with ten.",
            acc=8,
        )


if __name__ == "__main__":
    console_fault()
