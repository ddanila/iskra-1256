"""One real contact at a time while the П10 field reader is waiting."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from .firmware_search import profile
from .reading_cases import TRAINER
from .trainer_cases import Case

OUT = Path("build/firmware-waits")
FIELDS = {
    "algol": ("input-a-tape-next", "<DISPLAY>1"),
    "fortran": ("input-f-record-next", "<DISPLAY>1"),
    "boolean": ("boolean-false", "<DISPLAY>"),
}
# New state and the resume PC below the cross-bank wait.
SWITCH = {1: (1, 0x25A5), 2: (0, 0x25A5), 3: (2, 0x290A), 4: (2, 0x290A)}
WRITES = {0x22FB: 1, 0x26E1: 0, 0x28EC: 2}


def cases():
    for field, (source, keys) in FIELDS.items():
        before = Case(field, field, TRAINER[source]["source"], keys=keys).stream()
        for register in (0, 128):
            for position in range(107):
                code = f"{register + position:02x}"
                yield {
                    "id": f"field-{field}-{code}",
                    "image": "trainer",
                    "ramKiB": 4,
                    "contacts": [*before, code],
                    # LIST needs a responding printer. Use the same one
                    # for all inputs, including the second register.
                    "daro": {"resetPolls": 1, "bytePolls": 1, "paperOut": False},
                }


def read_contact(item, path, rom):
    name = item["id"]
    key = int(item["contacts"][-1], 16)
    before, last = path.read_bytes().rsplit(b"\nK ", 1)
    raw, _, body = last.partition(b"\n")
    rows = [list(map(int, line.split())) for line in body.splitlines()]
    slot = 0x0E00 + key
    value = rom[slot]
    base = item["retired"] - len(rows)
    # Inspect the idle boundary rather than a blocked host poll. The
    # last CALL before the contact must have selected $1114 as its return PC.
    idle = [0x0F10, 0x0F11, 0x0F13, 0x0F15, 0x0F16]
    tail = [list(map(int, line.split())) for line in before.rsplit(b"\n", 11)[1:]]
    if tail[-6][0] == 0x1112:
        tail = tail[-6:]
    sequence = [r[0] for r in tail]
    if (
        int(raw) != key
        or sequence not in ([0x1112, *idle], [0x1112, *idle, *idle])
        or tail[0][1:3] != [0x0F10, 1]
        or tail[0][6] != rows[0][5]
        or rows[0][0] != 0x0F10
        or rows[1][1] != 0x0F25
    ):
        raise ValueError(f"{name} did not start at the typed wait")

    def index(pc):
        return next((i for i, row in enumerate(rows) if row[0] == pc), len(rows))

    def test(condition, what):
        if not condition:
            raise ValueError(f"{name} {what}")

    lookup = index(0x0E6C)
    test(lookup < len(rows) and rows[lookup][7:9] == [slot, value], "key map")
    test(index(0x2296) == len(rows), "resumed the upper-bank RET")
    typed = index(0x15F9)
    cross = index(0x2294)
    sp = tail[0][6]

    def preserved(end):
        return all(
            not (r[2] == 1 and r[6] == sp or r[2] == 2 and r[5] == sp)
            for r in rows[:end]
        )

    if value >= 32:
        test(typed < cross and typed > lookup, "missing character return")
        test(preserved(typed), "lost return before accepting the character")
        test(
            rows[typed - 1][7:9] == [0x15F7, 0xF9]
            and rows[typed][1:3] == [0x1114, 2]
            and rows[typed][5:7] == [sp, (sp - 1) & 15]
            and rows[typed + 1][2] == 2,
            "wrong return word",
        )
        outcome = "character"
        step = typed
    elif value in SWITCH:
        state, word = SWITCH[value]
        test(cross < typed and cross > lookup, "no replacement wait")
        changes = [r for r in rows[:cross] if r[0] in WRITES]
        test(
            len(changes) == 1
            and WRITES[changes[0][0]] == state
            and changes[0][-5:] == [1, 0x31, 255, 3, state]
            and rows[cross - 2][0] == word - 2
            and rows[cross - 2][1:3] == [0x2293, 1]
            and rows[cross][1:3] == [0x0F10, 1],
            "wrong change of state or caller",
        )
        outcome = f"state {state}"
        step = cross
    else:
        test(0 < value <= 17, "unexpected control")
        test(
            typed == cross == len(rows)
            and rows[-1][1] == 0x0F10
            and rows[-1][6] == sp
            and preserved(len(rows))
            and not any(r[0] in WRITES for r in rows),
            "abandoned the field",
        )
        outcome = "keep waiting"
        step = len(rows) - 1
    return {
        "contact": f"{key:02X}",
        "translated": f"{value:02X}",
        "slot": sp,
        "action": outcome,
        "step": base + step + 1,
    }


def check(item):
    with TemporaryDirectory() as folder:
        trace = Path(folder) / "field.trace"
        fresh, events = profile(item, trace)
        if events is None:
            raise ValueError(f"{item['id']} did not finish")
        result = read_contact(fresh, trace, Path("build/trainer/rom.bin").read_bytes())
    match = circuit.replay(fresh, True, fresh["retired"])
    if not match["matched"]:
        raise ValueError(f"{item['id']} circuit mismatch")
    return dict(result, **fresh, sha256=match["sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", default=4, type=int)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(check, cases()))
    path = OUT / "fields.json"
    path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"Verified {len(results)} field contacts and return paths in {path}")


if __name__ == "__main__":
    main()
