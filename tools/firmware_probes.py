"""Small input contrasts separate from the fixed coverage corpus."""

from pathlib import Path
from tempfile import TemporaryDirectory

from .console import encode
from .firmware_trace import run
from .trainer import contacts

# Expression, final bytes before the assignment, printed result.
EXPRESSIONS = [
    ("9+3", "291423", "12.000000"),
    ("9+4", "291424", "13.000000"),
    ("8+3", "281423", "11.000000"),
    ("9-3", "291523", "6.0000000"),
    ("9*3", "291623", "27.000000"),
    ("9/3", "291723", "3.0000000"),
    ("9^3", "291823", "729.00000"),
    ("9SIN", "2938", "0.4121184"),
    ("9COS", "2939", "-0.9111302"),
    ("9LN", "293B", "2.1972246"),
    ("9EXP", "2937", "8103.0839"),
    ("9SQR", "2936", "3.0000000"),
    ("9ABS", "293E", "9.0000000"),
    ("9.1INT", "292A2134", "9.0000000"),
]


def programs(image):
    if image == "p7":
        for expr, code, result in EXPRESSIONS:
            for n in [0, 1, 10] if expr == "9+3" else [0]:
                var = f"А{n:02}"
                lines = [f"#{expr}=>{var}", f"#ПЕЧАТЬ({var},)", "СЧЕТ"]
                keys = b" ".join(map(encode, lines)).decode().split()
                expected = bytes.fromhex(code) + bytes(
                    [0xB0 + n, 9, 0x70 + n, 0x1C, 0xA2]
                )
                yield lines[0], keys, result, expected
    else:
        for expr, f, a in [
            ("SIN(9.0)", "0.4121", "0.412119"),
            ("COS(9.0)", "-0.9111", "-0.911130"),
            ("EXP(1.0)", "2.7183", "2.71828"),
            ("SQRT(9.0)", "3.0000", "3.00000"),
        ]:
            for language, source, result in [
                (
                    "FORTRAN",
                    f"PROGRAM\nA={expr}\nWRITE(7,1)A\n1FORMAT(F8.4)\nSTOP\nEND",
                    f,
                ),
                ("ALGOL", f"BEGIN\nREAL A;\nA:={expr};\nВЫВОД(A)\nEND", "A=" + a),
            ]:
                yield (
                    language + " " + expr,
                    [f"{x:02x}" for x in contacts(source + "$$<DISPLAY>")],
                    result,
                    b"",
                )


def check_stream(data, path, expected):
    writes = {}
    reads = []
    columns = {c["slots"][0]: c for c in data["columns"]}
    reader = data["columns"][0]["reader"]
    with path.open() as stream:
        for line in stream:
            if line.startswith("K "):
                continue
            pc = int(line.split(" ", 1)[0])
            if pc == reader:
                row = list(map(int, line.split()))
                reads.append((row[7], row[8]))
            if expected and pc == 0x2C2B:
                row = list(map(int, line.split()))
                for k in range(7, len(row), 5):
                    flag, addr, mask, _, value = row[k : k + 5]
                    if flag == 1 and mask == 255:
                        writes[addr] = value
    if writes != {4095 - i: v for i, v in enumerate(expected)}:
        raise ValueError(f"program encoding changed {writes}")
    order = []
    i = 0
    while i < len(reads):
        c = columns[reads[i][0]]
        values = list(zip(c["slots"], bytes.fromhex(c["pairs"])))
        if reads[i : i + len(values)] != values:
            raise ValueError(f"incomplete column {reads[i : i + len(values)]}")
        order.append(values[0][0])
        i += len(values)
    return order


def contrasts(data):
    image = data["image"]
    samples = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "trial.trace"
        for i, (name, keys, result, expected) in enumerate(programs(image)):
            trial = run(
                (image, {"id": f"contrast-{i}", "contacts": keys}, "probe"), path
            )
            lines = [s.strip() for s in trial["text"].splitlines()]
            if result not in lines or (
                image == "trainer" and "!0017 STOP" not in lines
            ):
                raise ValueError((name, lines))
            order = check_stream(data, path, expected)
            for fn, first in (("SIN", 2), ("COS", 68), ("EXP", 66), ("SQR", 0)):
                if fn in name and (
                    not order
                    or order[0] % 256 != first
                    or (fn == "SIN" and (len(order) < 2 or order[1] % 256 != 67))
                ):
                    raise ValueError((name, order))
            samples.append(
                {
                    "name": name,
                    "output": result,
                    "program": expected.hex().upper(),
                    "columns": order,
                }
            )
    print(image, len(samples), "program contrasts verified")
    return samples


def compare_math(images):
    """Compare reader order and payload independently of ROM page placement."""
    p7, trainer = images["p7"], images["trainer"]
    if [c["pairs"] for c in p7["columns"]] != [c["pairs"] for c in trainer["columns"]]:
        raise ValueError("arithmetic tables differ")
    paths = {
        row["name"]: [pc % 256 for pc in row["columns"]]
        for data in images.values()
        for row in data["contrasts"]
    }
    for op, token in [("SIN", "SIN"), ("COS", "COS"), ("SQRT", "SQR")]:
        expected = paths[f"#9{token}=>А00"]
        for lang in ("FORTRAN", "ALGOL"):
            if paths[f"{lang} {op}(9.0)"] != expected:
                raise ValueError(f"{op} column order differs in {lang}")
    if paths["FORTRAN EXP(1.0)"] != paths["ALGOL EXP(1.0)"]:
        raise ValueError("trainer EXP column order differs")
    if paths["#9^3=>А00"] != paths["#9LN=>А00"] + paths["#9EXP=>А00"]:
        raise ValueError(
            "power no longer follows the observed LN and EXP column sequence"
        )
