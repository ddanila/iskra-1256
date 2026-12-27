"""Cross-check every native escape count against exact integer arithmetic."""

from decimal import Decimal, localcontext
from pathlib import Path
import json
from .compiler import Compiler
from .runtime import run, ROOT


def escape(cr, ci, exact=False):
    x = y = 0
    if exact:
        cr, ci = Decimal(cr) / 4096, Decimal(ci) / 4096
    for i in range(1, 33):
        if exact:
            x, y = x * x - y * y + cr, 2 * x * y + ci
        else:
            xy = abs(x * y) // 4096 * (-1 if x * y < 0 else 1)
            x, y = x * x // 4096 - y * y // 4096 + cr, 2 * xy + ci
        if x * x + y * y > 4 * (1 if exact else 4096**2):
            return i
    return 0


def grid(exact=False):
    with localcontext() as ctx:
        ctx.prec = 70
        return bytes(
            escape(-8000 + 384 * x, -3840 + 512 * y, exact)
            for y in range(16)
            for x in range(32)
        )


def measure(opt=2):
    c = Compiler(Path("examples/fast/projects/mandelbrot.fast").read_text(), opt)
    stats, ram, _ = run(c)
    pixels = ram[256:768]
    for i, (a, b) in enumerate(zip(pixels, grid(), strict=True)):
        if a != b:
            raise ValueError(f"pixel {i % 32},{i // 32}: native {a}, expected {b}")
    stats["highPrecisionDifferences"] = sum(a != b for a, b in zip(pixels, grid(True)))
    return stats, pixels


def hand():
    from .. import assembler
    from .runtime import execute

    root = Path("examples/fast/numeric")
    # Keep the full Q8.24 product instead of shifting it left four bits.
    kernel = (root / "product.asm").read_text().replace("ADDI 20", "ADDI 16")
    src = (root / "mandelbrot.asm").read_text() + kernel
    (ROOT / "mandelbrot.asm").write_text(src)
    data, kind, _, _, symbols = assembler.assemble(src)
    stats, ram, _ = execute(data, kind, bytes(4096), 0, symbols["DONE"])
    if ram[256:768] != grid():
        raise ValueError("assembly differs from integer reference")
    stats["rom"] = sum(map(bool, kind))
    return stats


P7_BODY = """М01
А00*А01=>А06
А00*А00-А01*А01+А04=>А00
А06+А06+А05=>А01
А02+1=>А02
А00*А00+А01*А01>4ПЕРЕХ М02
А02<32ПЕРЕХ М01
0=>А02
М02"""


def contacts():
    from ..console import encode
    from .number_bench import program_lines

    def keys(lines):
        return list(bytes.fromhex(b"".join(map(encode, lines)).decode()))

    def axis(start, step, n, reg):
        return [
            keys([f"#0{Decimal(start + i * step) / 4096:+f}=>А{reg}"]) for i in range(n)
        ]

    lines = program_lines("mandelbrot", P7_BODY, ("0", "0", "0", "0"))
    return dict(
        prefix=keys(lines[:2]),
        x=axis(-8000, 384, 32, "04"),
        y=axis(-3840, 512, 16, "05"),
        suffix=keys(lines[4:]),
    )


def firmware():
    from .number_bench import p7

    pixels = bytearray()
    total = 0
    for y in range(16):
        for x in range(32):
            cr = Decimal(-8000 + 384 * x) / 4096
            ci = Decimal(-3840 + 512 * y) / 4096
            inputs = ("0", "0", f"0{cr:+f}", f"0{ci:+f}")
            stats = p7("mandelbrot", P7_BODY, ROOT, inputs)
            total += stats["ticks"]
            pixels.append(int(Decimal(stats["values"][0])))
    (ROOT / "mandelbrot-p7.bin").write_bytes(pixels)
    return dict(
        ticks=total,
        differences=sum(a != b for a, b in zip(pixels, grid())),
        highPrecisionDifferences=sum(a != b for a, b in zip(pixels, grid(True))),
    )


if __name__ == "__main__":
    stats, pixels = measure()
    (ROOT / "mandelbrot.bin").write_bytes(pixels)
    results = {"FAST": stats, "asm": hand(), "П7": firmware()}
    text = json.dumps(results, ensure_ascii=False, indent=2)
    (ROOT / "mandelbrot.json").write_text(text + "\n")
    print(text)
    if results["П7"]["highPrecisionDifferences"]:
        raise ValueError("П7 differs from the decimal reference")
    if stats["ticks"] > 1.25 * results["asm"]["ticks"]:
        raise ValueError("Mandelbrot budget exceeded")
