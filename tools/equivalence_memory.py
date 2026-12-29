"""Checked AnTT Term export for binary arithmetic and memory transactions."""
from pathlib import Path
import subprocess

from tools import rattle
from tools.equivalence_reference import OUT

# Name, output bits, input widths in X Y T U order. Use 32-bit intermediates.
TERMS = [
    ("mode", 3, [8]), ("action", 2, [8]), ("field", 2, [8]), ("constant", 3, [8]),
    ("idx", 16, [3, 8, 8, 16]), ("target", 16, [3, 16, 8, 8]),
    ("present", 1, [16, 17]), ("selected", 8, [2, 8]), ("merged", 8, [2, 8, 8]),
    ("mask", 8, [2]), ("operand", 8, [8, 8, 8, 8]), ("advance", 8, [8, 8]),
    ("calc", 8, [8, 8, 1]), ("half", 1, [8, 8, 1]), ("full", 1, [8, 8, 1]),
    ("result", 8, [2, 3, 8]), ("datum", 8, [2, 3, 8, 8]),
    ("flag", 1, [2, 1, 1]), ("load", 8, [2, 8, 8]),
]
# Disjoint, aligned encodings. K takes the upper half of the two SUB fields.
FAMILIES = {"addi": (35, 1), "direct-add": (36, 1), "direct-store": (37, 1),
            "page": (63, 1), "k-store": (88, 8), "k": (104, 8)}
for base, name in [(64, "sub"), (128, "add"), (192, "store")]:
    for offset, field in enumerate(("b", "low", "high", "byte")):
        FAMILIES[f"{name}-{field}"] = (base + 16 * offset, 8 if base == 64 and offset in (1, 2) else 16)


def opcodes():
    result = {}
    for family, (base, count) in FAMILIES.items():
        if base % count or count & (count - 1):
            raise ValueError(f"unaligned family {family}")
        for op in range(base, base + count):
            if op in result:
                raise ValueError(f"overlap at {op:02x}")
            result[op] = family
    if set(result) != {35, 36, 37, *range(63, 256)}:
        raise ValueError("incomplete memory domain")
    return result


def render(text, sv, terms=TERMS):
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()[::-1]
    operators = dict(Add="+", Diff="-", Mul="*", Div="/", Rem="%", Same="==", AtLeast=">=")

    def number(n):
        return f"32'd{n}" if sv else f"{n}u"

    def expect(word):
        if not tokens or tokens.pop() != word:
            raise ValueError(f"expected {word}")

    def expr():
        word = tokens.pop()
        if word == "(":
            result = expr()
            expect(")")
            return result
        if word in inputs:
            return word.lower(), (1 << inputs[word]) - 1
        if word == "N":
            bound = int(tokens.pop())
            code = number(bound)
        elif word == "If":
            q, limit = expr()
            a, x = expr()
            b, y = expr()
            if limit > 1:
                raise ValueError("non-Boolean guard")
            code, bound = f"({q} ? {a} : {b})", max(x, y)
        elif word in operators:
            a, x = expr()
            b, y = expr()
            code = f"({a} {operators[word]} {b})"
            if word in ("Div", "Rem"):
                if not y or b != number(y):
                    raise ValueError("expected positive literal divisor")
                bound = x // y if word == "Div" else y - 1
            else:
                bound = dict(Add=x+y, Diff=x, Mul=x*y, Same=1, AtLeast=1)[word]
            if word == "Diff":
                code = f"({a} < {b} ? {number(0)} : {code})"
        else:
            raise ValueError(f"invalid term {word}")
        if not 0 <= bound < 2**32:
            raise ValueError("intermediate overflow")
        return code, bound

    lines = []
    for name, width, widths in terms:
        inputs = dict(zip("XYTU", widths))
        code, limit = expr()
        if limit >= 1 << width:
            raise ValueError(f"overflow of {name}")
        expect("∷")
        args = ", ".join(("input [31:0] " if sv else "unsigned ") + v.lower() for v in inputs)
        if sv:
            lines.append(f"function automatic [{width-1}:0] ref_{name}({args});\n"
                         f"  ref_{name} = {code};\nendfunction")
        else:
            lines.append(f"static inline unsigned ref_{name}({args}) {{ return {code}; }}")
    expect("[]")
    if tokens:
        raise ValueError("trailing terms")
    return "\n".join(lines) + "\n"


def generate():
    opcodes()
    text = subprocess.check_output([rattle.FORK / rattle.TOOLS[1], "nf", "--whole", "--no-cache",
                                    "src/Lib.antt", "memoryRows"], cwd=OUT / "antt", text=True)
    (OUT / "memory.txt").write_text(text)
    for ext in ("h", "svh"):
        (OUT / f"memory_ref.{ext}").write_text(render(text, ext == "svh"))


def views():
    """Expose the real RAM pins and project one word, preserving the lane logic."""
    from tools.equivalence import EVENTS, replace_once

    def source(name):
        return Path("rtl", name + ".sv").read_text()

    (OUT / "sampled.sv").write_text(replace_once(source("flags"), EVENTS, "posedge clk"))
    ram = replace_once(source("ram"), "words[0:2047]", "words[0:0]")
    if ram.count("words[addr]") != 2:
        raise ValueError("review packed word projection")
    ram = ram.replace("words[addr]", "words[0]")
    ram = replace_once(ram, "output [15:0] dout_n);", "output [15:0] dout_n,output [10:0] addr);")
    ram = replace_once(ram, "wire [10:0] addr=", "assign addr=")
    mem = replace_once(source("memory"), "output reg [15:0] response);",
                       "output reg [15:0] response,output [10:0] pa,output [3:0] we,output [15:0] pins);")
    mem = replace_once(mem, "pending=0,answered=0", "pending,answered")
    mem = replace_once(mem, "reg [1:0] part;", "initial begin pending=0; answered=0; end reg [1:0] part;")
    mem = replace_once(mem, "service ? wr_n : 4'hf,xy,di_n,dout_n);",
                       "we,xy,di_n,dout_n,pa); assign we=service ? wr_n : 4'hf; assign pins=dout_n;")
    (OUT / "word.sv").write_text(ram + "\n" + mem)
    machine = source("machine")
    lines = []
    for key in ("wire [3:0] board=", "wire eligible =", "assign start_call =", "wire call =",
                "wire [15:0] board_select=", "wire [7:0] store_byte ="):
        if machine.count(key) != 1:
            raise ValueError(f"review machine selection {key}")
        lines.append(machine[machine.index(key):].split(";", 1)[0] + ";")
    (OUT / "board_selection.svh").write_text("\n".join(lines).replace("wire call =", "assign call ="))


def rtl_proof(case, top, boards=1):
    views()
    log = OUT / "evidence" / (case["name"] + ".log")
    model = log.with_suffix(".json")
    model.unlink(missing_ok=True)
    mem = top == "memory_proof"
    opts = "-seq 6 -show-inputs" if mem else "-seq 2 -show-inputs"
    script = (f"read_verilog -sv -DISKRA_PACKED -DISKRA_RESOLVED -I{OUT} "
              f"rtl/alu.sv rtl/datapath.sv {OUT}/sampled.sv {OUT}/word.sv cosim/equivalence_memory.sv; "
              + (f"chparam -set BOARDS {boards} memory_proof; " if mem else "") +
              f"prep -top {top} -flatten; async2sync; memory; opt; check -assert; ")
    script += f"sat {opts}; sat {opts} -prove bad 0 -verify -dump_json {model}" + ("" if mem else " -prove-skip 1")
    run = subprocess.run(["yosys", "-ql", log, "-p", script], capture_output=True, timeout=60, check=False)
    content = log.read_text()
    case["property"] = top + " bad == 0"
    if (run.returncode or "SAT solving finished - model found:" not in content or
            "SAT proof finished - no model found: SUCCESS!" not in content):
        raise ValueError(f"unexpected SAT result in {log}: {run.stderr.decode()[-350:]}")


def vectors():
    # Exhaust both ALU operations. A byte SUB through 70 uses cell 18.
    for a in range(256):
        for b in range(256):
            for op in (35, 112):
                yield bytes([1, op, b, a, a, 1, 0, 0, 255, 255, 0, b, 4])
    for op in opcodes():
        for kib in (4, 8, 16, 32, 48, 64):
            boundary = 1024 * kib
            for addr in [0, 24 + op % 8, 255, 256, boundary-1, boundary & 65535, 65535]:
                for a in (0x0f, 0xf0):
                    yield bytes([1, op, addr & 255, 255, a, a & 1, a >> 7, addr >> 8,
                                 addr & 255, addr >> 8, addr & 255, addr if addr == 24 + op % 8 else 0xa5, kib])


def replay(pilot, core):
    path = OUT / "memory-v1.bin"
    data = b"".join(vectors())
    path.write_bytes(data)
    subprocess.run(["cc", "-std=c11", "-O2", "-I", OUT, "-I", core, "cosim/equivalence_memory.c",
                    core / "functional.c", core / "keyboard.c", "-o", OUT / "memory-native"], check=True)
    expected = subprocess.check_output([OUT / "memory-native"], input=data)
    if len(expected) != len(data) // 13 * 12:
        raise ValueError("short memory reference")
    subprocess.run(["iverilog", "-g2012", "-I", OUT, "-s", "memory_vectors", "-o", OUT / "memory.vvp",
                    "cosim/equivalence_memory_vectors.sv"], check=True)
    subprocess.run(["vvp", "memory.vvp"], cwd=OUT, check=True)
    results = {"SV": (OUT / "memory-out.bin").read_bytes()}
    if pilot:
        results["Rattle"] = subprocess.check_output([rattle.BINARY, path, "1", "memory-v1"])
    for name, result in results.items():
        if result != expected:
            i = next((i for i, (x, y) in enumerate(zip(result, expected)) if x != y),
                     min(len(result), len(expected))) // 12
            raise ValueError(f"{name} memory record {i}: {data[13*i:13*i+13].hex(' ')}")
    return len(data) // 13
