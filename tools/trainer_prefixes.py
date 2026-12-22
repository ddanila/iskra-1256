"""Bounded keyboard recordings, isolated from the completed-session audit.

Use the same cold power-on path, contact encoding and RAM size as the
trainer audit. Never treat reaching an instruction limit as a keyboard wait.
"""

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from . import trainer_fraction, trainer_position_paths
from .console import display
from .reading_cases import TRAINER
from .trainer_cases import Case
from .trainer_periods import PERIODS, verify_period


@dataclass(frozen=True)
class Prefix:
    case: Case
    step: int
    reader: int
    slot: int
    target: int
    title: str
    tail: int = 12
    table: int | None = None
    guard: tuple[int, int] | None = None

    @property
    def end(self):
        return self.step + self.tail


def examples():
    # Change just the assigned name and the final character in the
    # expression. P..X, I..O span all hexadecimal digits in that order.
    # I, L and S reach a keyboard wait and belong to the regular audit.
    offsets = bytes.fromhex("29 0f 60 24 2c 3a 5a 64 3a 4a 2e 1a 24 4e 20 01")
    for digit, offset in enumerate(offsets):
        symbol = chr(0x50 + digit if digit < 9 else 0x40 + digit)
        name = "letter-" + symbol.lower()
        program = (
            "PROGRAM\n"
            + " " * 63
            + f"I=3\nGO TO(3,3,3),I\n2{symbol}=I\n3A=+{symbol}\nSTOP\nEND"
        )
        if symbol in "ILS":
            if TRAINER[name]["source"] != program:
                raise ValueError(f"{name} no longer matches the letter comparison")
            continue
        yield Prefix(
            Case(name, "f", program),
            167485 if symbol in "JKMN" else 168761,
            0x3504,
            0x3506 + digit,
            0x3500 + offset,
            f"Use {symbol} as digit {digit}",
            18 if symbol == "O" else 12,
        )

    # Keep spacing literal in the resulting examples. A space in the input
    # changes the read address even though the assignment is unchanged.
    def jump(name, before, indent, body, *, index=1):
        src = (
            f"PROGRAM\n{before}{' ' * indent}I={index}\nGO TO(2,3),I\n{body}\nSTOP\nEND"
        )
        return Case(name, "f", src)

    assign = "2I=2\n3I=3"
    letters = "2A=2.\n3A=3."
    resume = "2CONTINUE\n3A=2"
    pair = "A=3\nB=2\n"
    array = "DIMENSION X(1)\n"
    triple = "B=1\nC=1\nI=3\n"
    for digit, step, dest, before, indent, body in (
        (9, 200350, 0x354A, pair, 26, assign),
        (10, 183556, 0x352E, array, 55, assign),
        (11, 143864, 0x351A, "", 8, letters),
        (12, 171283, 0x3524, "X=0.25\n", 41, "2A=I\n3STOP"),
        (13, 210037, 0x354E, pair, 45, assign),
        (14, 168223, 0x3520, "", 64, letters),
    ):
        tag = f"{digit:X}"
        yield Prefix(
            jump(f"scan-tag-{tag.lower()}", before, indent, body),
            step,
            0x3504,
            0x3506 + digit,
            dest,
            f"Read tag ${tag} through the argument check",
        )
    yield Prefix(
        Case("scan-page", "f", "PROGRAM\nB=22\nI=1\nGO TO(2),I\n2A=1\nEND"),
        129955,
        0x3504,
        0x3515,
        0x3501,
        "Enter PAGE through the operand of CALL",
        18,
    )
    for digit, step, before, indent, body in (
        (2, 174171, "I=1+2\n", 39, resume),
        (6, 190400, pair, 29, resume),
        (14, 203112, pair, 33, assign),
    ):
        yield Prefix(
            jump(f"scan-action-{digit}", before, indent, body),
            step,
            0x3572,
            0x3574 + digit,
            0x3529,
            f"Use action {digit} to resume evaluation",
        )
    yield Prefix(
        jump("scan-operator", "DIMENSION A(2),X(1)\n", 22, "2I=I+1\n3I=3", index=0),
        198703,
        0x35B8,
        0x35BE,
        0x3529,
        "Reach the last operator slot",
    )
    yield Prefix(
        jump("scan-priority", array, 37, assign),
        175606,
        0x3788,
        0x3799,
        0x3735,
        "Use a dispatch page number as the offset",
    )
    yield Prefix(
        jump("scan-bank", triple, 34, assign),
        226907,
        0x37C8,
        0x37D9,
        0x3731,
        "Read BANK as a table byte",
    )
    yield Prefix(
        jump("scan-wrap", triple, 30, assign),
        225189,
        0x3816,
        0x380F,
        0x3822,
        "Wrap back into the OR instruction",
    )
    yield Prefix(
        class_one_case(),
        444477,
        0x2919,
        0x291C,
        0x29BE,
        "Follow class one beyond installed RAM",
        475,
    )
    yield from trainer_position_paths.examples()
    yield from trainer_fraction.examples()

    from .trainer_returns import open_loops
    from .trainer_selections import zero_index
    yield zero_index()
    yield from open_loops()


def class_one_case():
    base = TRAINER["revisit-two"]
    source = (
        base["source"]
        .replace("REAL W;", "REAL W,X;")
        .replace("ВЫВОД(Z,W) END", "ВЫВОД(Z,W); END")
    )
    return Case("revisit-with-x", "a", source, keys=base["keys"])


def check_loop(rows, first, *, via_name=True):
    """Compare every retirement and access in six turns of the loop."""
    if via_name:
        circuit.expect_events(
            rows,
            ("r", 0x38, 0x80),
            ("w", 0x6B, 0x44),
            ("w", 0x6B, 0x45),
            ("r", 0x45, 0),
            ("r", 0x46, 0x82),
            ("r", 0x82, 0),
            ("r", 0x83, 0xE1),
            ("r", 0xE1, 0xFF),
            ("w", 0x47, 0x0F),
            ("R", 0x3504, 0x3501),
        )
    laps = [[] for _ in range(6)]
    for kind, step, *fields in rows:
        if int(step) <= first:
            continue
        lap, phase = divmod(int(step) - first - 1, 3)
        laps[lap].append((phase, kind, fields))
    if not all(lap == laps[0] for lap in laps):
        raise ValueError("PAGE loop did not repeat")
    if [(p, k, f[0], f[1]) for p, k, f in laps[0]] != [
        (0, b"R", b"3501", b"3f"),
        (1, b"r", b"0047", b"0f"),
        (1, b"R", b"3502", b"24"),
        (2, b"R", b"3504", b"30"),
    ]:
        raise ValueError("Unexpected write, device access or instruction in PAGE loop")


def check_window(prefix, rows):
    """Compare every retirement in the detailed window with the recorded path."""
    bus = circuit.trainer_window(prefix.case, prefix.step - 1200, prefix.end)
    if prefix.target == 0x3501:
        check_loop(bus, prefix.step, via_name=prefix.case.name == "scan-page")
    elif prefix.case.name == "revisit-with-x":
        circuit.check_unmapped_pair(bus, 0x1001)
    if prefix.guard == trainer_fraction.DECIMAL_GUARD:
        from .trainer_limits import check

        check(
            prefix.case.name, prefix.case.source, prefix.end, prefix.guard[0],
            8, "07578180a5000000", prefix.guard[1], keys=prefix.case.keys,
        )
    elif prefix.guard:
        trainer_position_paths.check_end(prefix)
    if prefix.case.name in PERIODS:
        verify_period(prefix.case.name, rows)
    n = prefix.step - 1200
    for event in bus:
        if event[0] != b"R":
            continue
        row = rows[n - 1]
        pc, dest, _, _, state, _, sp = row[:7]
        expected = [
            str(n),
            f"{pc:04x}",
            None,
            "->",
            f"{dest:04x}",
            f"A={state & 255:02x}",
            f"SP={sp:x}",
            f"B={state >> 10 & 1}",
            None,
            None,
            None,
            f"W={1 + (state >> 8 & 1)}{1 + (state >> 9 & 1)}",
            f"PAGE={state >> 11:02x}",
        ]
        for wanted, actual in zip(expected, event[1:], strict=True):
            if wanted is not None and actual != wanted.encode():
                raise ValueError((prefix.case.name, n, wanted, actual))
        n += 1
    if n != prefix.end + 1:
        raise ValueError("Missing steps in paired trace")
    focused = rows[prefix.step - 1]
    table = prefix.table is not None
    if focused[:3] != [prefix.reader, prefix.target, 4 if table else 3] or focused[7:9] != [
        prefix.slot,
        prefix.table if table else prefix.target & 255,
    ]:
        raise ValueError(f"{prefix.case.name} changed dispatch")


def read_trace(trace, retired, contacts):
    """Check that the recording starts at power on and covers every contact."""
    rows, keys = [], []
    # A full address-space walk repeats the very same bus transactions
    # millions of times. Parse an identical line once, retaining its
    # position each time. Rows are read-only after capture.
    pool = {} if retired > 1_000_000 else None
    with trace.open("rb") as stream:
        for line in stream:
            if line.startswith(b"K "):
                key = line[2:].strip().decode("ascii")
                keys.append([len(rows), key if key == "reset" else int(key)])
            elif pool is not None:
                if line not in pool:
                    pool[line] = list(map(int, line.split()))
                rows.append(pool[line])
            else:
                rows.append(list(map(int, line.split())))
    actual = [k if k == "reset" else f"{k:02x}" for _, k in keys]
    if len(rows) != retired or actual != contacts or rows[0][0] != 0:
        raise ValueError(f"incomplete recording in {trace}")
    return rows, keys


def record(prefix, *, rom_events=None):
    case = prefix.case
    contacts = case.stream()
    with TemporaryDirectory() as folder:
        trace = Path(folder) / "journey"
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env.update(
            ISKRA_TRAINER="1",
            ISKRA_PRINTER=str(Path(folder) / "printer"),
            ISKRA_RAM_KIB="4",
            ISKRA_JOURNEY=str(trace),
            ISKRA_RECORD_STEPS=str(prefix.end),
        )
        if rom_events is not None:
            env["ISKRA_ROM_EVENTS"] = str(rom_events)
        proc = subprocess.run(
            [
                "build/functional/terminal",
                "build/trainer/rom.bin",
                "build/trainer/valid.bin",
            ],
            env=env,
            input=" ".join(contacts).encode(),
            capture_output=True,
            timeout=120,
            check=True,
        )
        stop = f"recording boundary after {prefix.end} instructions".encode()
        if stop not in proc.stderr.splitlines():
            raise ValueError(f"{case.name} stopped before the selected boundary")
        rows, keys = read_trace(trace, prefix.end, contacts)
    check_window(prefix, rows)
    return rows, keys, display(proc.stdout)


def guide(prefix, rows, mark):
    if prefix.case.name.startswith("route-"):
        from .trainer_returns import guide_return

        return guide_return(prefix.case.name, rows, mark, prefix)
    if prefix.case.name == "switchprev-zero":
        from .trainer_selections import guide_switch
        return guide_switch(prefix.case.name, rows, mark)
    if prefix.case.name.startswith("tail-"):
        return trainer_fraction.guide_prefix(prefix, rows, mark)
    if prefix.case.name.startswith("place-"):
        return trainer_position_paths.guide_prefix(prefix, rows, mark)
    i = prefix.step - 1
    site = prefix.reader
    acc = rows[i][3] & 255
    target = prefix.target

    def before(pc, title, explanation):
        step = next(n for n in range(i - 1, -1, -1) if rows[n][0] == pc)
        mark(step, title, explanation)
        return rows[step]

    if prefix.case.name.startswith("letter-"):
        from .trainer_keys import guide_buffer

        guide_buffer(prefix.case.name, rows, mark)
        explanation = "The low four bits of the letter supplied the index."
    elif site == 0x3504:
        before(
            0x2919,
            "Enter the reference reader",
            "A high digit below two sends the cursor through the address reader.",
        )
        row = before(
            0x3245,
            "Recover a tag",
            "BF contains the last byte reached after following links. Keep only the low four bits.",
        )
        tag = row[-1]
        if tag & 15 != acc or tag < 32:
            raise ValueError(f"{prefix.case.name} changed final tag")
        before(
            0x324A,
            "Store the low digit",
            f"Save ${tag:02X} AND $0F = ${acc:X} in $47. This runs beyond the nine ordinary entries.",
        )
        explanation = "The following argument check also supplies table bytes. The processor reads one without executing that instruction here."
    elif site == 0x2919:
        before(
            0x2133,
            "Read the field",
            "$10 at $00CF has high digit one. The next byte will complete a reference to $1001.",
        )
        explanation = "Class one shares its destination with class zero. The linked address lies outside the installed 4 KiB."
    else:
        byte, explanation = {
            0x3572: (
                0x20 + acc,
                "Class two supplies its low digit unchanged. This action returns directly to evaluation.",
            ),
            0x35B8: (
                0x3F,
                "The low digit is fifteen. Subtract eleven modulo 256 to reach the last slot.",
            ),
            0x3788: (
                0xAF,
                "The low digit selects the second byte of DISPATCH at $3798.",
            ),
            0x37C8: (
                0xBF,
                "Save $2F in $47, then use the low digit alone. The BANK instruction supplies the offset.",
            ),
            0x3816: (
                0xC1,
                "One minus ten wraps to $F7. Adding it to $18 wraps again within this page, back to ORI.",
            ),
        }[site]
        high = byte >> 4
        row = before(
            0x2133,
            "Read through the cursor",
            f"Read ${byte:02X}. High digit ${high:X} selects a class. A4 holds the low digit.",
        )
        if row[-1] != byte:
            raise ValueError(f"{prefix.case.name} changed selector")
        before(0x2919, "Select the class", explanation)
    mark(
        i,
        f"Read ${prefix.slot:04X}",
        f"Add ${acc:02X} to ${(site + 2) & 255:02X} modulo 256. The byte ${target & 255:02X} selects ${target:04X}.",
    )
    if target == 0x3501:
        mark(
            i + 1,
            "Execute PAGE",
            "DISPATCH cleared ACC. The operand of CALL at $3500 now loads zero into the RAM page register.",
        )
        mark(
            i + 2,
            "Read the same tag",
            "ADD reads $0F from $0047 again. Neither RAM nor the hardware return stack changes.",
        )
        mark(
            i + 3,
            "Repeat the dispatch",
            "The three retired instructions recur with the same register values. Compare six complete turns of the loop.",
        )
    elif site == 0x2919:
        mark(
            444691,
            "Scan address zero",
            "After the unmapped pair, the link at zero points back to zero. The following scan takes 87 instructions.",
        )
    else:
        mark(i + 1, f"Arrive at ${target:04X}", explanation)


def pack_prefix(prefix):
    from .journeys import pack

    rows, keys, transcript = record(prefix)
    case = prefix.case
    meta = pack("trainer", case.name, case.name, rows, keys, prefix=prefix)
    meta["prefix"] = {
        "step": prefix.step,
        "reader": prefix.reader,
        "slot": prefix.slot,
        "target": prefix.target,
        "end": prefix.end,
    }
    if prefix.table is not None:
        meta["prefix"]["table"] = prefix.table
    if prefix.guard:
        meta["prefix"]["guard"], meta["prefix"]["opcode"] = prefix.guard
        if prefix.guard == trainer_fraction.DECIMAL_GUARD:
            meta["prefix"]["reason"] = "P3_D12_D13_inputs"
    if case.name in PERIODS:
        meta["prefix"]["repeatStep"], meta["prefix"]["period"] = PERIODS[case.name]
    meta["example"] = {
        "group": "Bounded circuit recordings",
        "title": prefix.title,
        "source": case.source,
        "keys": case.keys,
        "output": transcript.split("!0003 RUN\r\n", 1)[-1].strip("\r\n").split("\r\n"),
    }
    if not case.source:
        # RETURN can start a loop during entry. Every supplied contact
        # has already been consumed. No end marker or RUN was sent.
        meta["example"].update(source=case.keys, partial=True)
        del meta["example"]["keys"]
    return meta


if __name__ == "__main__":
    for prefix in examples():
        record(prefix)
        print(f"{prefix.case.name} matched to step {prefix.end}")
