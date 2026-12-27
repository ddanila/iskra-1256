"""Assembly baselines for the additional integer inputs."""

from .. import assembler
from .runtime import execute

KERNELS = {
    "x * 3": """ADD B0
ADD B0
ADD B0
ST B2""",
    "x / 7": "ST B2\n"
    + "".join(
        f"ADD B0\nADDI {256 - (7 << bit)}\nBW2 take{bit}\nJMP skip{bit}\n"
        f"take{bit}: ADD B0\nADDI {256 - (7 << bit)}\nST B0\n"
        f"ADD B2\nORI {1 << bit}\nST B2\nskip{bit}:\n"
        for bit in reversed(range(6))
    ),
    "x shl y": """ADD B0
ST B2
again:
ADD B1
SUBK.ST 1
BW2 shift
JMP done
shift:
ADD B2
ADD B2
ST B2
JMP again""",
    "word boundary": """ST B2
ADD B0
XORI 255
BNW1 yes
ADD B1
XORI 255
BW1 done
yes:
ADDK 1
ST B2""",
    "pages": """ADD B0
ST A0
ADDK 1
PAGE
ADDI 9
ST [A0]
ADDK 2
PAGE
ADDI 7
ST [A0]
ADD [A0]
ST B2
ADDK 1
PAGE
ADD B2
ADD [A0]
ST B2""",
    "calls": """CALL triple
CALL triple
ADD B0
ST B2
JMP done
triple:
ADD B0
ADD B0
ADD B0
ST B0
RET""",
}


def baseline(root, name, args, want, data, results):
    kernel = name.split("(")[0] if not data else "bubble"
    result = results.get(kernel, "B2")
    if kernel in results or kernel == "bubble":
        src = (root / f"{kernel}.asm").read_text()
    else:
        if name == "pressure":
            # Materialize all 25 locals before reduction, as in the source.
            src = "".join(f"ADD B0\nADDI {i}\nST [${48 + i:02X}]\n" for i in range(25))
            src += "".join(f"ADD [${48 + i:02X}]\n" for i in range(25)) + "ST B2"
        elif name == "x shr y":
            src = """again:
ADD B1
SUBK.ST 1
BW2 shift
ADD B0
ST B2
JMP done
shift:
ST B2
"""
            for i in range(1, 8):
                src += f"ADD B0\nANDI {1 << i}\nBW1 skip{i}\nADD B2\nORI {1 << (i - 1)}\nST B2\nskip{i}:\n"
            src += "ADD B2\nST B0\nJMP again"
        else:
            src = KERNELS[name]
        src += "\ndone: JMP done\n"
    rom, kind, _, _, sym = assembler.assemble(src)
    ram = bytearray(4096)
    ram[256 : 256 + len(data)] = data
    for i, x in enumerate(args):
        ram[32 + i] = x & 255
        if name == "word boundary":
            ram[33] = x >> 8
    stats, after, _ = execute(rom, kind, ram, 0, sym["DONE"])
    value = after[256 : 256 + len(data)] if data else after[32 + int(result[1:], 16)]
    if value != want:
        raise ValueError(f"{name} assembly returned {value} instead of {want}")
    return dict(stats, rom=sum(map(bool, kind)))
