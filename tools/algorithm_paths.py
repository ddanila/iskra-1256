"""Small reproducible contrasts. Keep these out of the historical hit counts."""

import json
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from .console import encode
from .firmware_trace import OUT, run
from .trainer_cases import Case, algol, fortran
from .trainer_coverage import fixed

EXPRESSIONS = {
    "group": ("(B+3)*2", 24),
    "plain": ("B+3*2", 15),
    "minus": ("(B-3)*2", 12),
    "fraction": ("(B+3.5)*2", 25),
}
READERS = {
    0x25FD: "Scan grammar",
    0x1590: "Dispatch operation",
    0x394D: "Incoming priority",
    0x3957: "Stack priority",
    0x39D1: "Select handler",
}
WRITERS = {"p": (0x2C2B, 0xFFB), "a": (0x223F, 0xFF6), "f": (0x223F, 0xFF8)}


def programs():
    for lang in "paf":
        for tag, (expr, result) in EXPRESSIONS.items():
            name = lang + "-" + tag
            if lang == "p":
                lines = [
                    "#9=>А01",
                    "#" + expr.replace("B", "А01") + "=>А00",
                    "#ПЕЧАТЬ(А00,)",
                    "СЧЕТ",
                ]
                yield (
                    name,
                    "\n".join(lines),
                    b" ".join(map(encode, lines)).decode().split(),
                    result,
                )
            else:
                x = re.sub(r"\b[23]\b(?!\.)", r"\g<0>.0", expr)
                src = (
                    algol("B:=9.0;A:=" + x, "REAL A,B;")
                    if lang == "a"
                    else fortran("B=9.0\nA=" + x)
                )
                yield name, src, Case(name, lang, src).stream(), result
    for case, keys in fixed():
        if case.name in {"a-gcd", "f-gcd", "a-bisect", "f-bisect"}:
            yield (
                case.name,
                case.source,
                keys or case.stream(),
                6 if case.name.endswith("gcd") else 1.41422,
            )


def check_tables(image):
    for lang in [""] if image == "p7" else ["a-", "f-"]:
        for i, op in enumerate(("add", "sub", "mul", "div")):
            path = OUT / image / ("probe-" + lang + op)
            observed = set()
            with path.open() as stream:
                for line in stream:
                    if line.startswith("T "):
                        reader, slot, _, _, value, *_ = map(int, line.split()[1:])
                        observed.add((reader, slot, value))
            if lang:
                slot = [0x392B, 0x392D, 0x392A, 0x390F][i]
                required = {(pc, slot, 9 + i // 2) for pc in (0x394D, 0x3957)}
            else:
                record = [7, 14, 0x69, ord("+-*/"[i]), 128, 20 + i, 172 - i]
                required = {
                    (0x25FD, 0x2530 + 7 * i + j, b) for j, b in enumerate(record)
                }
            if required - observed:
                raise ValueError((path, required - observed))


def extract(name, path, steps, roles):
    lang = name[0]
    writer, cell = WRITERS[lang]
    sites = (
        {0x25FD, 0x1590} if lang == "p" else {0x394D, 0x3957, 0x3958, 0x3959, 0x39D1}
    ) | {writer}
    counts = Counter()
    first = {}
    new = set()
    step = 0
    comparison = None
    with path.open() as stream:
        for line in stream:
            if line.startswith("K "):
                continue
            step += 1
            pc = int(line.partition(" ")[0])
            if roles[pc] == "0":
                new.add(pc)
            if pc not in sites:
                continue
            row = list(map(int, line.split()))
            if pc == 0x3958:
                if row[7:10] != [0, 0x1E, 255]:
                    raise ValueError(f"{name} expected A6 read")
                comparison = (step, row[3] & 255, row[10])
                continue
            if pc == 0x3959:
                if not comparison or comparison[0] != step - 1:
                    raise ValueError(f"{name} missing priority subtraction")
                _, stacked, incoming = comparison
                take = stacked >= incoming
                if row[1] != (0x399C if take else 0x395B) or bool(row[3] & 512) != take:
                    raise ValueError(
                        f"{name} unexpected priority branch at step {step}"
                    )
                key = (
                    pc,
                    None,
                    None,
                    f"Stack {stacked} {'≥' if take else '<'} input {incoming}",
                    row[1],
                )
            elif pc == writer:
                if name.split("-")[1] not in ("group", "minus", "fraction"):
                    continue
                writes = [
                    row[i + 4]
                    for i in range(7, len(row), 5)
                    if row[i : i + 2] == [1, cell]
                ]
                if not writes or writes[-1] not in (
                    (20, 21) if lang == "p" else (43, 45)
                ):
                    continue
                key = (pc, cell, writes[-1], "Write program byte", None)
            else:
                slot, value = row[7:9]
                if pc == 0x25FD and slot not in (0x2535, 0x253C, 0x2543, 0x254A):
                    continue
                key = (
                    pc,
                    slot,
                    value,
                    READERS[pc],
                    row[1] if pc in (0x1590, 0x39D1) else None,
                )
            counts[key] += 1
            first.setdefault(key, step)
    if step != steps or not all(
        any(k[0] == pc for k in counts) for pc in sites - {writer, 0x3958}
    ):
        raise ValueError(f"{name} incomplete trace {step}/{steps}")
    if name.endswith(("-group", "-minus", "-fraction")):
        minus = int(name.endswith("-minus"))
        expected = (
            [(0x25FD, 0x2535 + 7 * minus, 20 + minus), (writer, cell, 20 + minus)]
            if lang == "p"
            else [(0x394D, 0x392B + 2 * minus, 9), (writer, cell, 43 + 2 * minus)]
        )
        for expected_key in expected:
            if not any(k[:3] == expected_key for k in counts):
                raise ValueError((name, expected_key))
        if lang == "p" and not any(
            k[0] == 0x1590 and k[-1] == 0x159A + 4 * minus for k in counts
        ):
            raise ValueError(name)
    return {
        "events": [[first[k], *k, n] for k, n in counts.items()],
        "outsideBaseline": sorted(new),
    }


def main():
    circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    for image in ("p7", "trainer"):
        check_tables(image)
        target = OUT / (image + ".json")
        d = json.loads(target.read_text())
        paths = d["algorithms"] = {}
        for name, src, keys, expected in programs():
            if (name[0] == "p") != (image == "p7"):
                continue
            item = {"id": "trial-" + name, "contacts": keys}
            with TemporaryDirectory() as work:
                trace = Path(work) / "execution"
                result = run((image, item, "probe"), trace)
                steps = result["steps"]
                text = result["text"].replace("\r", "").strip()
                output = text.splitlines()[-2].strip().removeprefix("A=")
                if (
                    float(output) != expected
                    or not circuit.replay(item, image == "trainer", steps)["matched"]
                ):
                    raise ValueError((name, text))
                paths[name] = dict(
                    source=src,
                    output=output,
                    steps=steps,
                    **extract(name, trace, steps, d["roles"]),
                )
                print(name, output, steps, "matched", flush=True)
        if len(paths) != (4 if image == "p7" else 12):
            raise ValueError("missing program")
        target.write_text(
            json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"
        )


if __name__ == "__main__":
    main()
