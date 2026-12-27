"""Generate the upper-bank keyboard editor and one-pass bytecode translator."""

import json
from .. import assembler
from ..trainer import contacts
from ..console import display
from .bytecode import layout
from .engine import source, local, pack
from .profile import run, OUT
from .circuit import keyboard

SESSION = (
    "1X=0\n2FORI=1UNTIL20\n3X=X+I\n4END\n5WRITE(X)\n<LIST><RUN>2FORI=1UNTIL30\n<RUN>"
)

EDITOR = """CALL clear
prompt:
ADDI 15
PAGE
BANK
CALL13 key
ADD B0
XORI 38
BW1 list
ADD B0
XORI 37
BW1 erase
ADD B0
XORI 77
BW1 execute
ADD B0
XORI 0
BW1 error
ADD B0
ADDI 246
BW2 error
ADD B0
ST A2
ADD A2
ADD A2
ST A2
ADD A2
ADD A2
ST A2
ADD A2
ADD A2
ST A2
ADD A2
ADD A2
ST A2
ST A1
read:
BANK
CALL13 key
ADD B0
XORI 94
BW1 prompt
ADD B0
ST [A1]
ADD B0
XORI 81
BW1 save
ADD A1
ADDK.ST 1
ADD A1
XORI 16
BW1 error
JMP read
save:
ST A1
copy:
ADD [A1]
ST [A2]
ADD [A1]
XORI 81
BW1 prompt
ADD A1
ADDK.ST 1
ADD A2
ADDK.ST 1
JMP copy
erase:
CALL clear
JMP prompt
list:
CALL listing
JMP prompt
execute:
CALL compile
ADD BF
XORI 0
BW1 error
BANK
CALL13 arm
BANK
CALL13 run
ADD [$40]
XORI 0
BW1 interrupted
CALL decimal
JMP prompt
interrupted:
BANK
CALL13 key
ADDI 33
CALL print
CALL newline
JMP prompt
error:
ADDI 63
CALL print
CALL newline
JMP prompt"""

COMPILE = """ADDK 1
PAGE
ADDI 160
ST A2
clear:
ST [A2]
ADD A2
ADDK.ST 1
ADD A2
XORI 200
BNW1 clear
ADDI 166
ST A2
ADDK 1
ST [A2]
ADDI 15
PAGE
ST A3
ST BB
ST BD
ADDI 16
ST A5
ADDI 170
ST A6
line:
ADD [A5]
XORI 81
BW1 next
ADD BD
XORI 0
BNW1 fail
CALL statement
ADD BF
XORI 0
BW1 fail
next:
ADD A6
ADDK.ST 2
ADD A5
ADDI 16
ST A5
ADD A5
XORI 160
BNW1 line
ADD BB
XORI 0
BNW1 fail
ADD BD
XORI 0
BW1 fail
ADD BD
ST [$40]
CALL emit
ADDK 1
ST BF
RET
fail:
ST BF
RET"""

NUMBER = (
    """CALL token
ST B7
ADD B7
ADDI 246
BW2 fail
CALL token
ST B8
ADD B8
XORI 81
BW1 ok
ADD B8
ADDI 246
BW2 fail
CALL token
XORI 81
BNW1 fail
"""
    + "ADD B7\n" * 10
    + """ADD B8
ST B7
ok:
ADDK 1
PAGE
ADD B7
ST [A6]
ADDI 15
PAGE
ADDK 1
ST BF
RET
fail:
ST BF
RET"""
)


def statements(engine):
    spec = list(layout(engine))

    def emit(*values):
        return "".join(
            (f"ADD {x}" if isinstance(x, str) else f"ADDI {x}") + "\nCALL emit\n"
            for x in values
        )

    for name, d in [("X", 160), ("Y", 162)]:
        yield name + "=", True, emit(spec.index("movw"), d, "A6")
        for var, s in [("X", 160), ("Y", 162), ("I", 164)]:
            yield f"{name}={name}+{var}", False, emit(spec.index("addw"), d, d, s)
        yield f"WRITE({name})", False, f"ADDI {d}\nST BD\n"
    yield (
        "FORI=1UNTIL",
        True,
        "ADD BB\nXORI 0\nBNW1 fail\nADD B7\nXORI 0\nBW1 fail\nADD A6\nST BB\n"
        + emit(spec.index("movw"), 164, 166)
        + "ADD A3\nST BC\n",
    )
    yield (
        "END",
        False,
        "ADD BB\nXORI 0\nBW1 fail\n"
        + emit(spec.index("up"), 164, "BB", "BC")
        + "ST BB\n",
    )


def parts(engine):
    yield "editor", EDITOR
    yield "compile", COMPILE
    yield "number", NUMBER
    yield (
        "clear",
        """ADDI 15
PAGE
ADDI 16
ST A2
again:
ADDI 81
ST [A2]
ADD A2
ADDI 16
ST A2
ADD A2
XORI 0
BNW1 again
RET""",
    )
    yield (
        "emit",
        """ST BE
ADDK 1
PAGE
ADD BE
ST [A3]
ADD A3
ADDK.ST 1
ADDI 15
PAGE
RET""",
    )
    yield "token", "ADD [A2]\nST BA\nADD A2\nADDK.ST 1\nADD BA\nRET"
    tests = ""
    for i, (pattern, number, body) in enumerate(statements(engine)):
        tests += f"ADD A5\nST A2\nCALL match{i}\nADD BF\nXORI 0\nBNW1 ok\n"
        check = "".join(
            f"CALL token\nXORI {n}\nBNW1 fail\n"
            for n in contacts(pattern + ("" if number else "\n"))
        )
        if number:
            check += "CALL number\nADD BF\nXORI 0\nBW1 fail\n"
        yield f"match{i}", check + body + "ADDK 1\nST BF\nRET\nfail:\nST BF\nRET"
    yield "statement", tests + "ok:\nRET"
    yield "print", "ST B0\nBANK\nCALL13 put\nRET"
    yield "newline", "ADDI 13\nCALL print\nADDI 10\nCALL print\nRET"
    yield (
        "listing",
        """ADDI 16
ST A5
ADDK 1
ST A1
line:
ADD [A5]
XORI 81
BW1 next
ADD A1
ADDI 48
CALL print
ADD A5
ST A2
char:
CALL token
XORI 81
BW1 finish
CALL glyph
CALL print
JMP char
finish:
CALL newline
next:
ADD A1
ADDK.ST 1
ADD A5
ADDI 16
ST A5
ADD A5
XORI 160
BNW1 line
RET""",
    )
    glyph = "ADD BA\nADDI 246\nBW2 letter\nADD BA\nADDI 48\nRET\nletter:\n"
    for i, (key, g) in enumerate(
        zip(contacts("XYI=+FORUNTILENDWRITE()"), "XYI=+FUEW)", strict=True)
    ):
        glyph += f"ADD BA\nXORI {key}\nBNW1 n{i}\nADDI {ord(g)}\nRET\nn{i}:\n"
    yield "glyph", glyph + "ADDI 63\nRET"
    yield (
        "decimal",
        """ADDK 1
PAGE
ADD [$40]
ST A2
ADD [A2]
ST B0
ADD A2
ADDK.ST 1
ADD [A2]
ST B1
ST B9
"""
        + "".join(
            f"ADDI {x % 256}\nST B2\nADDI {x // 256}\nST B3\nCALL digit\n"
            for x in (10000, 1000, 100, 10)
        )
        + "ADD B0\nADDI 48\nCALL print\nCALL newline\nRET",
    )
    yield (
        "digit",
        """ST B8
loop:
ADD B1
SUB B3
XORI 0
BW1 low
ADD B1
SUB B3
BW2 take
JMP end
low:
ADD B0
SUB B2
BW2 take
JMP end
take:
BANK
CALL13 fn_sub
ADD B8
ADDK.ST 1
JMP loop
end:
ADD B8
ADD B9
XORI 0
BW1 skip
ADDK 1
ST B9
ADD B0
ST B7
ADD B8
ADDI 48
CALL print
ADD B7
ST B0
skip:
RET""",
    )


def build(engine):
    if engine != "hybrid":
        raise ValueError("editor requires threaded fused loops")
    src = source(engine, editor=True).replace(
        "entry:\nCALL run",
        "entry:\nST A0\nANDI 0\nDISPATCH page(editor)\n.byte lo(editor)\nCALL run",
    )
    src += "\n" + pack([local(n, t) for n, t in parts(engine)], 8192)
    data, kind, _, _, names = assembler.assemble(src)
    return src, (bytes(data), bytes(kind), names)


def replay(image, text):
    keys = bytes(contacts(text))
    stats, _, ev = run(image, bytes(4096), "demo", keys)
    screen = display(bytes(c for c, t in ev["D"]))
    if len(ev["K"]) != len(keys):
        raise ValueError("unconsumed keys")
    return dict(keys=list(keys), screen=screen, **stats)


def main():
    e = "hybrid"
    src, image = build(e)
    result = replay(image, SESSION)
    result.update(
        engine=e,
        rom=sum(map(bool, image[1])),
        circuit=keyboard(image, result["keys"], result["screen"]),
    )
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "editor.valid").write_bytes(image[1])
    print(repr(result["screen"]))
    if result["screen"].splitlines()[-2:] != ["210", "465"]:
        raise ValueError("unexpected edit results")
    (OUT / "editor.asm").write_text(src)
    (OUT / "editor.rom").write_bytes(image[0])
    (OUT / "editor.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
