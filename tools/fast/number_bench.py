"""Dyadic Q4.12 inputs and results exactly representable in П7 decimal."""

from decimal import Decimal
import re
from .. import assembler
from ..console import encode as key, display
from .compiler import Compiler
from .numeric import encode, decode
from .runtime import execute, read, run, store, write, ROOT

INPUTS = ("0.75", "0.5", "0.125", "0.25")
CASES = {
    "multiply": ("x*y", "А00*А01=>А02", "0.375"),
    "square": ("x*x", "А00*А00=>А02", "0.5625"),
    "divide": ("x/y", "А00/А01=>А02", "1.5"),
    "coordinate": ("x*y+cr", "А00*А01+А04=>А02", "0.5"),
    "complex": (
        "",
        "А00*А01=>А06\nА06+А06+А05=>А03\nА00*А00-А01*А01+А04=>А02",
        "0.4375",
    ),
}


def program_lines(name, body, inputs):
    lines = [f"{v}=>А{i:02}" for i, v in zip((0, 1, 4, 5), inputs)]
    result = "А02(12.6)" + ('," ",А03(12.6)' if name == "complex" else "")
    lines += ['ПЕЧАТЬ("!",)', *body.splitlines(), f'ПЕЧАТЬ("!",{result},)', "СТОП"]
    return ["#" + s for s in lines] + ["СЧЕТ"]


def p7(name, body, out, inputs=INPUTS):
    fw = ROOT.parent / "functional"
    program = program_lines(name, body, inputs)
    (out / f"{name}.p7.txt").write_text("\n".join(program) + "\n")
    stats, _, crt = execute(
        (fw / "p7.bin").read_bytes(),
        (fw / "valid.bin").read_bytes(),
        bytes(4096),
        0x21E5,
        0x20ED,
        keys=b"".join(map(key, program)),
    )
    text = display(crt).split("CЧET")[-1].replace("\r", "")
    found = re.search(r"!\s*!([ .\d]+)\n", text)
    if not found or "CTOП" not in text or not stats["ticks"]:
        raise ValueError(text[-200:])
    stats["values"] = [str(Decimal(x).normalize()) for x in found[1].split()]
    stats.pop("depth")
    return stats


def assembly(name, root, out):
    fn = "quotient" if name == "divide" else "product"
    src = "CALL " + fn + "\n"
    if name == "square":
        src = "ADD B0\nST B2\nADD B1\nST B3\n" + src
    if name == "coordinate":
        src += "ADD B6\nADD A0\nST B6\nBW2 carry\nADD B7\nADD A1\nST B7\nJMP done\ncarry:\nADD B7\nADD A1\nADDK 1\nST B7\n"
    if name == "complex":
        src = (root / "complex.asm").read_text()
    src += "done: JMP done\n.org 256\n" + (root / f"{fn}.asm").read_text()
    (out / f"{name}.asm").write_text(src)
    rom, kind, _, _, symbols = assembler.assemble(src)
    ram = bytearray(4096)
    cells = ("BB BC", "BD BE") if name == "complex" else ("B0 B1", "B2 B3")
    for pair, n in zip((*cells, "A0 A1", "A2 A3"), INPUTS):
        store(ram, pair.split(), encode("fixed", n))
    stats, after, _ = execute(rom, kind, ram, 0, symbols["DONE"])
    stats["rom"] = sum(map(bool, kind))
    stats["values"] = [decode("fixed", read(after, ["B6", "B7"]))]
    if name == "complex":
        stats["values"].append(decode("fixed", read(after, ["A4", "A5"])))
    return stats


def measure(root, out):
    out.mkdir(exist_ok=True, parents=True)
    rows = {}
    for name, (expr, body, expected) in CASES.items():
        src = (
            (root / "complex.fast").read_text()
            if not expr
            else f"proc main(x: fixed,y: fixed,cr: fixed,ci: fixed): fixed\nreturn {expr}\nend\n"
        )
        (out / f"{name}.fast").write_text(src)
        row = {"asm": assembly(name, root, out), "П7": p7(name, body, out)}
        for opt in (0, 1, 2, "s"):
            c = Compiler(src, opt)
            write(c, out / f"{name}-O{opt}")
            stats, after, _ = run(c, INPUTS)
            stats["values"] = [stats.pop("result")]
            if name == "complex":
                stats["values"].append(
                    decode("fixed", read(after, c.global_env["imaginary"][1]))
                )
            row[f"O{opt}"] = stats
        want = [expected] + (["1"] if name == "complex" else [])
        for tag, stats in row.items():
            if stats["values"] != want:
                raise ValueError(f"{name} {tag} {stats} != {want}")
        rows[name] = row
    return rows


def packed(out):
    """Compare equal eight-byte transfers in and out of the decimal unit."""
    out.mkdir(exist_ok=True, parents=True)
    rows = {}
    for op, inst, expected in [("+", "BCDADD", 19134), ("-", "BCDSUB", 5556)]:
        src = "".join(f"ADD B{i:X}\nST [${i:02X}]\n" for i in range(16))
        src += f"ADDI 8\n{inst}\n"
        src += "".join(f"ADD [${i:02X}]\nST [${48 + i:02X}]\n" for i in range(8))
        src += "done: JMP done\n"
        (out / (inst + ".asm")).write_text(src)
        rom, kind, _, _, symbols = assembler.assemble(src)
        ram = bytearray(4096)
        for i, n in enumerate([12345, 6789]):
            ram[32 + 8 * i : 40 + 8 * i] = encode("decimal", n).to_bytes(8, "little")
        stats, after, _ = execute(rom, kind, ram, 0, symbols["DONE"])
        if int.from_bytes(after[48:56], "little") != encode("decimal", expected):
            raise ValueError(inst)
        row = {"asm": stats, "П7": p7(inst, f"А00{op}А01=>А02", out, [12345, 6789])}
        if Decimal(row["П7"]["values"][0]) != expected:
            raise ValueError(inst + " П7")
        for opt in [0, 1, 2, "s"]:
            c = Compiler(
                f"proc main(x: decimal,y: decimal): decimal\nreturn x{op}y\nend", opt
            )
            fast, _, _ = run(c, [12345, 6789])
            if fast["result"] != str(expected):
                raise ValueError(inst + " FAST")
            row[f"O{opt}"] = fast
        rows[inst] = row
    return rows


def signed(out):
    """Two signed words, with addition carry and subtraction borrow."""
    out.mkdir(exist_ok=True, parents=True)
    rows = {}
    for name, op, inst, inputs, want in [
        ("signed_add", "+", "ADD", (-37, 50), 13),
        ("signed_sub", "-", "SUB", (50, -37), 87),
    ]:
        adjust = "ADDK 1" if op == "+" else ""
        borrow = "SUBK 1" if op == "-" else ""
        src = f"""ADD B0
{inst} B2
ST B4
BW2 carry
ADD B1
{inst} B3
{borrow}
ST B5
JMP done
carry:
ADD B1
{inst} B3
{adjust}
ST B5
done: JMP done
"""
        (out / (name + ".asm")).write_text(src)
        rom, kind, _, _, symbols = assembler.assemble(src)
        ram = bytearray(4096)
        for i, n in enumerate(inputs):
            ram[32 + i * 2 : 34 + i * 2] = n.to_bytes(2, "little", signed=True)
        stats, after, _ = execute(rom, kind, ram, 0, symbols["DONE"])
        if int.from_bytes(after[36:38], "little", signed=True) != want:
            raise ValueError(name)
        row = {
            "asm": stats,
            "П7": p7(name, f"А00{op}А01=>А02", out, [f"0{x:+}" for x in inputs]),
        }
        if Decimal(row["П7"]["values"][0]) != want:
            raise ValueError(name + " П7")
        for opt in [0, 1, 2, "s"]:
            c = Compiler(
                f"proc main(x: integer,y: integer): integer\nreturn x{op}y\nend", opt
            )
            fast, _, _ = run(c, inputs)
            if fast["result"] != want:
                raise ValueError(name + " FAST")
            row[f"O{opt}"] = fast
        rows[name] = row
    return rows
