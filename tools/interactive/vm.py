"""Word register VM. A4:A0 addresses the next token, A1..3 hold operands."""

from .console_rom import OP
from .engine import wide_load


def read(*regs):
    return "".join(f"set {reg} [A0]\ninc A0\n" for reg in regs)


def runtime():
    yield (
        "dispatch",
        """set A0 ip
set A4 bank
CALL arm
go fetch""",
    )
    yield "gates", "".join(f"s_{op}:\ngo vm_{op}\n" for op in OP)
    fetch = (
        "page A4\nADD [A0]\nDISPATCH page(gates)\n.byte "
        + ",".join(f"lo(gates_s_{op})" for op in OP)
        + "\n"
    )
    yield "fetch", fetch
    yield (
        "failed",
        """set line current
ne immediate 0 restore
set paused
go reporterror
restore:
CALL recover
set line
go reporterror""",
    )
    yield (
        "recover",
        """set current mark
set stepping saved
set ip low
set bank high
RET""",
    )
    yield (
        "savevar",
        """ge A1 52 full
set A5 A1 116
eq [A5] 0 full
set B1
full:
set [A1] B0
inc A1
set [A1] B1
RET""",
    )
    yield "badindex", "set err 7\ngo failed"
    yield "badcall", "set err 10\ngo failed"
    yield "zerodiv", "set err 11\ngo failed"
    yield (
        "stopline",
        """set paused 1
set ip A0
set bank A4
say !
set B0 current
set B1
CALL numberout
CALL newline
go prompt""",
    )
    yield (
        "readnumber",
        """set A7 128
loop:
CALL key
eq B0 @STOP bad
eq B0 81 done
ge A7 133 bad
set B8 B0
page 0
set [A7] B8
inc A7
JMP loop
done:
page 0
set [A7] 81
set cursor 128
CALL peek
try numberin
try eos
set B0 lo
set B1 hi
RET
bad:
fail 3""",
    )
    for op in OP:
        body = "inc A0\n" + handler(op)
        # Keep the dispatch table next to common handlers.
        tail = (
            fetch
            if op
            in (
                "add",
                "sub",
                "mov",
                "lit",
                "up",
                "read",
                "write",
                "line",
                "zero",
                "jump",
            )
            else "go fetch\n"
        )
        yield "vm_" + op, body + "\n" + tail


def handler(op):
    if op == "dec":
        return (
            read("A1")
            + """set B4 8
loop:
set B2 [A0]
inc A0
page 14
set [A1] B2
inc A1
page A4
dec B4
ne B4 0 loop"""
        )
    if op == "dprint":
        return (
            read("A1")
            + """page 14
set A1 A1 8
set B4 8
loop:
dec A1
ADD.H [A1]
ADDI 48
CALL print
ADD.L [A1]
ADDI 48
CALL print
dec B4
ne B4 0 loop
CALL newline
CALL arm"""
        )
    if op in ("bcdadd", "bcdsub"):
        return (
            read("A1", "A2", "A3")
            + "page 14\n"
            + "".join(
                f"ADD [A{reg}]\nST [${i + base:02X}]\ninc A{reg}\n"
                for reg, base in [(2, 0), (3, 8)]
                for i in range(8)
            )
            + f"ADDI 8\n{op.upper()}\n"
            + "".join(f"ADD [${i:02X}]\nST [A1]\ninc A1\n" for i in range(8))
        )
    if op == "halt":
        return "eq immediate 0 done\nCALL recover\ndone:\ngo prompt"
    if op == "next":
        return "inc A4\nset A0"
    if op == "line":
        return (
            read("current")
            + """POLL
BW2 stop
ADDI 13
IO
ANDI 0
set A5 current
page 15
ADD [A5]
ANDI 128
BNW1 suspend
eq stepping 0 resume
eq stepping 1 firststep
JMP suspend
firststep:
inc stepping
JMP resume
stop:
CALL key
suspend:
go stopline
resume:"""
        )
    if op == "jump":
        return read("B6", "A4") + "set A0 B6"
    if op.startswith("if_"):
        return (
            "inc A0\n"
            + read("A2", "A3", "B6", "B7")
            + "page 1\n"
            + wide_load(2, 0)
            + wide_load(3, 2)
            + "CALL fn_"
            + op[3:]
            + """
ne B0 0 done
set A0 B6
set A4 B7
done:"""
        )
    if op == "zero":
        return (
            read("A1", "B6", "B7")
            + """page 1
ne [A1] 0 done
inc A1
ne [A1] 0 done
set A0 B6
set A4 B7
done:"""
        )
    if op == "up":
        return (
            read("A1", "A2", "B6", "B7")
            + """page 1
set A3 A1
ne [A1] [A2] update
inc A1
inc A2
eq [A1] [A2] done
update:
ADD [A3]
ADDK 1
ST [A3]
BW2 carry
JMP loop
carry:
inc A3
ADD [A3]
ADDK 1
ST [A3]
loop:
set A0 B6
set A4 B7
done:"""
        )
    if op == "call":
        return (
            read("B8")
            + """ge calls 24 bad
set A1 B8 200
page 15
eq [A1] 0 bad
ge [A1] 128 bad
set B6 [A1]
set [A1] B6 128
inc A1
set B7 [A1]
page 14
set A1 calls 200
set [A1] A0
inc A1
set [A1] A4
inc A1
set [A1] B8
inc calls 3
set A0 B7
set A4 B6
JMP done
bad:
go badcall
done:"""
        )
    if op == "ret":
        return """ne calls 0 pop
go badcall
pop:
dec calls 3
page 14
set A1 calls 200
set A0 [A1]
inc A1
set A4 [A1]
inc A1
set A1 [A1] 200
page 15
ADD [A1]
ANDI 15
ST [A1]"""
    if op == "lit":
        return read("A1", "B0", "B1") + "page 1\nCALL savevar"
    if op == "mov":
        return read("A1", "A2") + "page 1\n" + wide_load(2, 0) + "CALL savevar"
    if op == "byte":
        return read("A1") + "page 1\nset A5 A1 116\nset [A5] 1\ninc A1\nset [A1]"
    if op == "key":
        return (
            read("A1")
            + "set debug 2\nCALL key\nset debug\npage 1\nset B1\nCALL savevar\nCALL arm"
        )
    if op == "input":
        return (
            read("A1")
            + "set debug 1\nCALL readnumber\nset debug\neq err 0 ok\ngo failed\nok:\npage 1\nCALL savevar\nCALL arm"
        )
    if op in ("print", "put"):
        return (
            read("A1")
            + "page 1\n"
            + wide_load(1, 0)
            + ("CALL numberout\nCALL newline" if op == "print" else "CALL put")
            + "\nCALL arm"
        )
    if op in ("read", "write"):
        body = read("A1", "A2", "A3") + "page 1\n"
        if op == "read":
            return (
                body
                + "set A5 [A3]\ninc A3\neq [A3] 0 ok\ngo badindex\nok:\npage A2\nset B0 [A5]\npage 1\nset B1\nCALL savevar"
            )
        return (
            body
            + "set A5 [A2]\ninc A2\neq [A2] 0 ok\ngo badindex\nok:\nset B0 [A3]\npage A1\nset [A5] B0"
        )
    body = read("A1", "A2", "A3") + "page 1\n" + wide_load(2, 0) + wide_load(3, 2)
    if op in ("mod", "div"):
        body += "ne B2 0 ok\nne B3 0 ok\ngo zerodiv\nok:\n"
    return body + "CALL fn_" + op + "\nCALL savevar"
