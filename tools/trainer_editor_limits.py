"""Follow the editor end into page $10 from the stock cold-start keyboard."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from .firmware_search import profile
from .reading_cases import TRAINER
from .trainer import contacts
from .trainer_cases import Case
from .trainer_waits import OUT

CURSOR = 0x0DE8
REPEATS = 513
WATCH = (0x2087, 0x2088, 0x2614, 0x2633, 0x2637, 0x223F)
PREFIXES = tuple(f"{pc} ".encode() for pc in WATCH)


def inspect(path, kib, retired):
    """Check all shifted destinations and the last comparison without retaining the trace."""
    code = f"K {next(contacts('Z'))}\n".encode()
    records = []
    iteration = step = 0
    stores = []
    proof = []

    def finish():
        end = 0x0E00 + iteration
        accepted = end >> 8 != 14
        # The old end advances by one. Copy the old end first and the
        # character at CURSOR last. At $1000 the first comparison exits.
        expected = list(range(end, CURSOR, -1)) if end <= 0x1000 else []
        if accepted:
            expected.append(CURSOR)
        if stores != expected:
            raise ValueError(f"shift or insertion changed at {end:04X}")
        if len(proof) < 2 or [r[0] for _, r in proof[-2:]] != [0x2633, 0x2637]:
            raise ValueError(f"missing capacity check at {end:04X}")
        (at, page), (_, branch) = proof[-2:]
        if page[-5:] != [0, 0x82, 255, end >> 8, end >> 8] or branch[1] != (
            0x263B if accepted else 0x2639
        ):
            raise ValueError(f"capacity branch changed at {end:04X}")
        if end == 0x1001:
            if [r[0] for _, r in proof] != [0x2087, 0x2088, 0x2614, 0x2633, 0x2637]:
                raise ValueError("unexpected page comparison")
            sub, ret, skip = [r for _, r in proof[:3]]
            if (
                sub[3] & 255 != 13
                or sub[-5:] != [0, 0x84, 255, 16, 16]
                or sub[4] & 1023 != 0x1FD
                or ret[1] != 0x2614
                or ret[3] != sub[4]
                or skip[3] != ret[4]
                or skip[1] != 0x2629
            ):
                raise ValueError("the page borrow did not reach the shift test")
        return {
            "attempt": iteration,
            "end": end,
            "test": at,
            "stores": len(stores),
            "accepted": accepted,
            **({"decisions": proof} if end == 0x1001 else {}),
        }

    boundary = None
    with path.open("rb") as stream:
        for line in stream:
            if line.startswith(b"K "):
                if line == code:
                    if iteration:
                        records.append(finish())
                    iteration += 1
                    stores = []
                    proof = []
                continue
            step += 1
            if not iteration or not line.startswith(PREFIXES):
                continue
            row = list(map(int, line.split()))
            if row[0] != 0x223F:
                proof.append([step, row])
                continue
            event, address, mask, old, byte = row[-5:]
            if event != (1 if address < 1024 * kib else 3) or mask != 255:
                raise ValueError(f"write kind at step {step}")
            if address == CURSOR and byte != ord("Z"):
                raise ValueError(f"wrong insertion at step {step}")
            if address == 0x1000:
                if boundary or iteration != 512 or old or byte:
                    raise ValueError(f"unexpected boundary store at step {step}")
                boundary = [step, row]
            stores.append(address)
    if iteration != REPEATS or step != retired or not boundary:
        raise ValueError("incomplete boundary trace")
    records.append(finish())
    return {"boundary": boundary, "attempts": records}


def verify(kib):
    keys = TRAINER["layout-edit-full"]["keys"] + "<RECALL>Z" * REPEATS
    item = {
        "id": f"editor-page-{kib}",
        "image": "trainer",
        "ramKiB": kib,
        "contacts": Case("boundary", "editor", "", keys=keys).stream(),
    }
    with TemporaryDirectory() as folder:
        trace = Path(folder) / "shift.trace"
        fresh, events = profile(item, trace)
        if events is None:
            raise ValueError(f"{item['id']} did not finish")
        result = inspect(trace, kib, fresh["retired"])
    match = circuit.replay(fresh, True, fresh["retired"])
    if not match["matched"]:
        raise ValueError(f"{item['id']} circuit mismatch")
    return dict(result, **fresh, sha256=match["sha256"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    trials = [verify(k) for k in (4, 8)]
    if trials[0]["attempts"] != trials[1]["attempts"]:
        raise ValueError("RAM size changed the insertion decisions")
    path = OUT / "editor.json"
    path.write_text(json.dumps(trials, indent=2) + "\n")
    print(f"Checked the write to $1000 and the next page comparison in {path}")


if __name__ == "__main__":
    main()
