"""Reproduce the 004B guard and compare two RTL hypotheses without coverage credit."""

import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import rattle
from . import trainer_keyboard_routes as keyboard
from .decimal_witness import probe
from .trainer_rom import digest, require, rom
from .trainer_symbolic_probe import ENGINE, OUT, batch, payload, save

DEC = Path("build/decimal-invalid")
STOP = 3291762
END = 3291785


def sweep():
    """Both source banks. Rattle returns unresolved for invalid canonical data."""
    rows = bytearray()
    expected = bytearray()
    counts = Counter()
    with (DEC / "bytes.tsv").open() as f:
        next(f)
        for i, line in enumerate(f):
            sub, cin, a, b, base, x, y, w1, w2, c, f1, f2, valid = line.split()
            a, b = int(a, 16), int(b, 16)
            require(
                (int(sub), int(cin), a, b, int(base))
                == (
                    i >> 18,
                    (i >> 17) & 1,
                    (i >> 9) & 255,
                    (i >> 1) & 255,
                    8 + 8 * (i & 1),
                ),
                "row order",
            )
            ctrl = (int(cin) << 7) | (15 if base == "8" else 7)
            ram = bytearray(24)
            ram[0], ram[int(base) + 7] = a, b
            rows.extend(bytes([1, 53 + int(sub), ctrl, 0, 0, 0, 0]) + ram)
            if valid == "1":
                require(c == x == y and (f1, f2) == (w1, w2), "valid disagreement")
                expected.extend([0, 1, 0, 0, int(w1), int(w2), int(c, 16)])
                counts["valid"] += 1
            else:
                expected.extend([2, 0, 0, ctrl, 0, 0, a])
                counts["unresolved"] += 1
                counts["rtl_split"] += x != y
                counts["outside_both"] += c not in (x, y) or (f1, f2) != (w1, w2)
    require(len(rows) == 524288 * 31, "short sweep")
    with TemporaryDirectory(dir=OUT) as folder:
        path = Path(folder) / "decimal.bin"
        path.write_bytes(rows)
        reply = subprocess.check_output(
            [rattle.BINARY, path, "1", "decimal-v1"], timeout=60
        )
    require(len(reply) == 524288 * 22, "short reply")
    for j in range(7):
        require(reply[j::22] == expected[j::7], f"decimal-v1 field {j}")
    return counts


def rails():
    tables = [bytearray(), bytearray()]
    with (DEC / "rails.tsv").open() as f:
        next(f)
        for i, line in enumerate(f):
            sub, cin, a, b, x, y, w1, w2, _ = line.split()
            require(
                i == (int(sub) << 17 | int(cin) << 16 | int(a, 16) << 8 | int(b, 16)),
                "rail order",
            )
            for table, value in zip(tables, (x, y), strict=True):
                table.extend([int(value, 16), int(w1) + 2 * int(w2)])
    require(len(tables[0]) == 524288, "short rails")
    return tables


def reproduce():
    keys = next(h["contacts"] for h in keyboard.reviewed() if h["id"] == "0040")[:58]
    require(keys[56] == "04", "changed seed")
    keys[56] = "0a"
    hit = batch(89, [(keys, END)])[0][3][75]
    require(hit[:2] == [END, 58], "different native lookup")
    row = probe(keys)
    require(
        row and row["guard"] == (STOP, 0x7A1, 54), "different first invalid instruction"
    )
    # Start just before the guard, which is outside the normal 12-step lookup window.
    raw = subprocess.check_output(
        [
            "build/circuit/library-edge",
            "1",
            "0",
            "0",
            "4",
            str(END),
            str(STOP - 1),
            "1",
            "0",
        ],
        input=rom() + bytes([1]) * len(rom()) + " ".join(keys).encode(),
        env={"ISKRA_ROM_TRACE": "1", "ISKRA_ROM_START": str(STOP - 1)},
        timeout=240,
    )
    stop = f"S {STOP} 07a1 36 P3_D12_D13_inputs"
    require(stop.encode() in raw.splitlines(), "changed hardware boundary")
    result = {"strict": stop, "functional": row, "hypotheses": {}}
    for model, table in zip(("slice", "byte"), rails(), strict=True):
        data = (
            rom() + table + f"{STOP} ".encode() + payload([(keys, END)])[len(rom()) :]
        )
        trial = subprocess.run(
            [ENGINE, "experiment", "59"],
            input=data,
            capture_output=True,
            check=True,
            timeout=30,
        )
        events = trial.stderr.decode().splitlines()
        require(
            events[0].split()
            == [str(STOP + 1), "07a1", row["control"], row["ram"], *row[model]],
            "changed decimal result",
        )
        require(
            len(events) == 2 and events[1].split()[1] == "07a5",
            "changed following decimal operation",
        )
        fields = trial.stdout.decode().split()
        require(
            fields[:2] == ["budget", str(END)]
            and any(v.startswith(f"4b:{END}:58:") for v in fields[3:]),
            "changed conditional lookup",
        )
        result["hypotheses"][model] = {
            "instructions": events,
            "observations": trial.stdout.decode().strip(),
        }
    return result


if __name__ == "__main__":
    rattle.check_fork()
    report = reproduce()
    print(report, flush=True)
    report["sweep"] = sweep()
    report["rattle"] = digest(rattle.BINARY)
    print(report["sweep"])
    save(OUT / "guard.json", report)
