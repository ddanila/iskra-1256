"""Render normalized AnTT expressions, checking unsigned widths before emission."""
import json
from pathlib import Path
import subprocess

from tools import rattle

OUT = Path("build/equivalence")
SPEC = Path("formal/rattle/specs/Lib.antt")
BRIDGE = Path("formal/equivalence/Bridge.antt")
SELECTORS = {32: 9, 33: 14, 34: 11, 44: 0, 45: 0, 46: 0, 47: 0}
INPUTS = {"Page": 6, "Offset": 8, "Acc": 8, "Arg": 8, "Z": 1, "C": 1, "Cn": 1}
FIELDS = {"pg": 6, "pc": 8, "val": 8, "w1": 1, "w2": 1, "f": 8,
          "c4": 1, "c8": 1, "take": 1}
OPS = {"Plus": "+", "Minus": "-", "Band": "&", "Bor": "|", "Bxor": "^",
       "Eq": "==", "Ge": ">="}


def normalize():
    rattle.check_fork()
    work = OUT / "antt"
    (work / "src").mkdir(parents=True, exist_ok=True)
    lib = rattle.FORK / "antt/lib"
    config = {"name": "pilot", "mounts": {"std": str(lib), "native": str(lib / "native")},
              "native-extensions": ["nat"]}
    (work / "antt-project.json").write_text(json.dumps(config))
    (work / "src/Lib.antt").write_text(SPEC.read_text() + "\n" + BRIDGE.read_text())
    checker = rattle.FORK / rattle.TOOLS[1]
    with (OUT / "antt.log").open("w") as log:
        subprocess.run([checker, "check", "--no-cache", "src"], cwd=work, check=True,
                       stdout=log, stderr=subprocess.STDOUT)
        result = subprocess.run([checker, "nf", "--whole", "--no-cache", "src/Lib.antt", "rows"],
                                cwd=work, check=True, stdout=subprocess.PIPE, stderr=log, text=True)
    (OUT / "rows.txt").write_text(result.stdout)
    return result.stdout


def render(text, sv):
    # All expressions fit unsigned 16-bit arithmetic. Force SV operands to
    # that width before any comparison or assignment can narrow the context.
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()[::-1]

    def expect(word):
        if not tokens or tokens.pop() != word:
            raise ValueError(f"expected {word}")

    def number(n):
        return f"16'd{n}" if sv else f"{n}u"

    def expr():
        word = tokens.pop()
        if word in INPUTS:
            name = word.lower()
            return (f"({number(0)} | {name})" if sv else name), (1 << INPUTS[word]) - 1
        if word != "(":
            raise ValueError(f"unknown operand {word}")
        op = tokens.pop()
        if op == "Num":
            bound = int(tokens.pop())
            code = number(bound)
        elif op in ("Low", "Byte"):
            a, _ = expr()
            bound = 15 if op == "Low" else 255
            code = f"({a} % {number(bound + 1)})"
        elif op == "Choose":
            q, limit = expr()
            a, x = expr()
            b, y = expr()
            if limit > 1:
                raise ValueError("non-Boolean select")
            code, bound = f"({q} ? {a} : {b})", max(x, y)
        elif op in OPS:
            a, x = expr()
            b, y = expr()
            bound = {"Plus": x + y, "Minus": x, "Band": min(x, y),
                     "Bor": (1 << max(x, y).bit_length()) - 1,
                     "Bxor": (1 << max(x, y).bit_length()) - 1, "Eq": 1, "Ge": 1}[op]
            code = f"({a} {OPS[op]} {b})"
            if op == "Minus":  # AnTT natural subtraction saturates.
                code = f"({a} < {b} ? {number(0)} : {code})"
        else:
            raise ValueError(f"unknown operation {op}")
        expect(")")
        if not 0 <= bound < 65536:
            raise ValueError("intermediate overflow")
        return code, bound

    if sv:
        inputs = ", ".join(f"input [{w-1}:0] {k.lower()}" for k, w in INPUTS.items())
        outputs = ", ".join(f"output reg [{w-1}:0] {k}" for k, w in FIELDS.items())
        lines = [f"module reference(input [7:0] op, {inputs}, {outputs});",
                 "always @* begin", "case (op)"]
    else:
        inputs = ", ".join(f"unsigned {k.lower()}" for k in INPUTS)
        lines = ["typedef struct { unsigned " + ", ".join(FIELDS) + "; } expected;",
                 f"static expected reference(unsigned op, {inputs}) {{", "switch (op) {"]
    for op, selector in SELECTORS.items():
        expect("Emit")
        expect(str(op))
        expect(str(selector))
        lines.append(f"8'd{op}: begin" if sv else f"case {op}: return (expected){{")
        for field, width in FIELDS.items():
            code, limit = expr()
            if limit >= 1 << width:
                raise ValueError(f"overflow of {field}")
            lines.append(f"  {field} = {code};" if sv else f"  .{field} = {code},")
        lines.append("end" if sv else "};")
        expect("∷")
    expect("[]")
    if tokens:
        raise ValueError("trailing input")
    if sv:
        lines.extend(["default: begin", *[f"  {k} = 0;" for k in FIELDS],
                      "end", "endcase", "end", "endmodule"])
    else:
        lines.extend(["default: return (expected){0};", "}", "}"])
    return "\n".join(lines) + "\n"


def generate():
    text = normalize()
    for ext in ("h", "sv"):
        (OUT / f"reference.{ext}").write_text(render(text, ext == "sv"))


def replay(pilot):
    """Both emitters must reproduce every byte of the existing vector protocol."""
    with (OUT / "inputs.bin").open("wb") as stream:
        stream.writelines(rattle.vectors())
    data = (OUT / "inputs.bin").read_bytes()
    if len(data) != (rattle.LOGIC + rattle.BRANCH + 256) * 8:
        raise ValueError("incomplete input vectors")
    subprocess.run(["make", "-B", "build/rattle/native"], check=True)
    expected = subprocess.check_output([rattle.NATIVE, OUT / "inputs.bin", "1"])
    if pilot:
        rattle.compare(data, expected, subprocess.check_output([rattle.BINARY, OUT / "inputs.bin", "1"]))
    subprocess.run(["cc", "-std=c11", "-O2", "-I", OUT, "cosim/equivalence_vectors.c",
                    "-o", OUT / "ref"], check=True)
    rattle.compare(data, expected, subprocess.check_output([OUT / "ref"], input=data))
    subprocess.run(["iverilog", "-g2012", "-s", "reference_vectors", "-o", OUT / "ref.vvp",
                    OUT / "reference.sv", "cosim/equivalence_vectors.sv"], check=True)
    (OUT / "rtl.bin").unlink(missing_ok=True)
    subprocess.run(["vvp", "ref.vvp"], cwd=OUT, check=True)
    rattle.compare(data, expected, (OUT / "rtl.bin").read_bytes())
    return len(data) // 8
