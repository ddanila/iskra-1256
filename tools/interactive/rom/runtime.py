"""The interpreter. A4:A0 is the last byte of code taken.

An expression leaves its value in B1:B0. The page latch stays on the code
except inside a handler. A3 is a stack in the upper half of page zero, A1 the
variable that a statement assigns.
"""

from .codes import (
    BINARY,
    COMMANDS,
    FUNCTIONS,
    GROUPED,
    MARKS,
    OPERAND,
    OPERATOR,
    SIGNED,
    SIGNED_DIVEQ,
    SIGNED_LOOP,
    SLOW,
    SMALL,
    STATEMENTS,
    UPDATES,
    WORDS,
)

FUNCTION = {"and": "fn_band", "or": "fn_bor", "xor": "fn_bxor"}
FUNCTION |= {"div": "divide", "mod": "modulo"}
SAME = {
    "fraction": "flet",
    "farray": "array",
    "endif": "skip2",
    "elif": "leave",
    "else": "leave",
    "break": "leave",
}
SAME |= {"continue": "leave", "endw": "leave", "return": "endp"}
SAME |= {"load": "save", "verify": "save"}
SAME |= {"while": "if", "until": "if", "byte": "word", "integer": "word"}
SAME |= dict.fromkeys(("warray", "iarray", "pages", "table"), "array")
MISSING = "end"
# Operands that only a fractional expression has.
UNKNOWN = ("real", "fvar", "fitem", *FUNCTIONS)
CONTACT = {word: contact for word, (contact, _) in WORDS.items()}
SHELVED = ("B0", "B1", "argo", "argp", "A1")


def push(*cells):
    return "page 0\n" + "".join(f"set [A3] {c}\ninc A3\n" for c in cells)


def pop(*cells):
    return "page 0\n" + "".join(f"dec A3\nset {c} [A3]\n" for c in cells)


def handlers():
    yield "stop", "go prompt"
    yield "repeat", "go next"
    yield "skip2", "inc A0 2\ngo next"
    yield "leave", "go jump"
    yield (
        "next",
        """page 2
set A4 [A4]
eq A4 0 over
page A4
set A0 255
go next
over:
set paused
go prompt""",
    )
    yield (
        "let",
        "inc A0\nADD [A0]\nADD [A0]\nST A1\nCALL eval\ngo save",
    )
    yield (
        "word",
        """dec A0
ADD [A0]
ANDI 127
ST B9
inc A0
eq B9 3 plain
go s_let
plain:
inc A0
go next""",
    )
    yield "array", "go skipline"
    for name in ("add", "sub", "mul", "div", "sdiv"):
        fn = "sdivide" if name == "sdiv" else FUNCTION.get(name, "fn_" + name)
        yield name + "to", f"CALL amend\nCALL {fn}\ngo save"
    yield (
        "leta",
        """CALL subscript
set A1 A2
set argo B8
set argp B9
inc A0
set argc [A0]
set A2 A0 1
eq [A2] #text copy
CALL eval
eq argc !assign put
go s_update
copy:
go copytext
put:
set A2 A1
set B8 argo
set B9 argp
ge A1 128 wide
CALL index
set [A5] B0
go resume
wide:
CALL windex
set [A5] B0
inc A5
set [A5] B1
go resume""",
    )
    yield (
        "update",
        push("B0", "B1")
        + """set A2 A1
set B8 argo
set B9 argp
ge A1 128 wide
CALL index
set B0 [A5]
set B1
JMP ready
wide:
CALL windex
set B0 [A5]
inc A5
set B1 [A5]
ready:
"""
        + pop("B3", "B2")
        + "".join(f"eq argc !{u} {b}\n" for u, b in list(UPDATES.items())[:3])
        + f"eq argc {SIGNED_DIVEQ} signed\nCALL divide\nJMP done\n"
        + "signed:\nCALL sdivide\nJMP done\n"
        + "".join(f"{b}:\nCALL fn_{b}\nJMP done\n" for b in list(UPDATES.values())[:3])
        + "done:\npage A4\ngo s_leta_put",
    )
    yield (
        "if",
        """CALL eval
told:
ne B0 0 yes
ne B1 0 yes
go jump
yes:
inc A0 2
go next""",
    )
    yield (
        "for",
        "inc A0\nADD [A0]\nADD [A0]\nST A1\ninc A0\nset argc [A0]\n"
        + "CALL eval\nCALL setvar\npage A4\n"
        + """CALL eval
inc A0 2
set [A0] B0
inc A0
set [A0] B1
set B2 B0
set B3 B1
ADD A1
ANDI 127
ST A2
page 1
set B0 [A2]
inc A2
set B1 [A2]
page A4
ne argc """
        + str(SIGNED_LOOP)
        + """ plain
CALL flip
plain:
CALL fn_le
go s_if_told""",
    )
    yield (
        "endf",
        """inc A0
set A2 [A0]
inc A0
set B7 [A0]
page B7
ADD [A2]
ADD [A2]
ANDI 127
ST A1
inc A2
set B2 [A2]
inc A2
set B3 [A2]
page 1
ne [A1] B2 more
inc A1
eq [A1] B3 ended
dec A1
more:
inc [A1]
BW2 carry
JMP again
carry:
inc A1
inc [A1]
again:
inc A2 2
set A0 A2
set A4 B7
page A4
go next
ended:
page A4
go next""",
    )
    yield (
        "proc",
        """inc A0 3
go jump""",
    )
    yield (
        "endp",
        """inc A0
set A2 [A0] 3
inc A0
set B7 [A0]
page B7
set A0 [A2]
inc A2
set A4 [A2]
set [A2]
page A4
go next""",
    )
    yield (
        "call",
        """inc A0
ADD [A0]
ADD [A0]
ST A1
inc A0
set argc [A0]
set column argc
set argo A1
loop:
eq argc 0 ready
CALL eval
"""
        + push("B0", "B1")
        + """page A4
dec argc
JMP loop
ready:
set A1 argo
go s_enter""",
    )
    yield (
        "enter",
        """page 1
set A2 [A1]
inc A1
set B7 [A1]
eq B7 0 bad
page B7
set A5 A2 7
ne [A5] column bad
set A2 A2 4
ne [A2] 0 bad
set [A2] A4
dec A2
set [A2] A0
set A2 A5
set B9 [A2]
set A5 A2 B9
params:
eq B9 0 done
dec B9
page B7
ADD [A5]
ADD [A5]
ST A1
dec A5
"""
        + pop("B1", "B0")
        + """CALL setvar
JMP params
done:
page 1
set A1 argo
set A2 [A1] 7
page B7
set A0 A2 [A2]
set A4 B7
page A4
go next
bad:
fail 10""",
    )
    yield "print", "set items 1\ngo printing"
    yield "write", "set items\ngo printing"
    yield (
        "printing",
        """loop:
inc A0
ne [A0] #text value
CALL inline
JMP sep
value:
eq [A0] #signed signed
eq [A0] #fraction part
dec A0
work:
CALL eval
set width
ne [A0] !colon show
set argo B0
set argp B1
CALL eval
set width B0
set B0 argo
set B1 argp
show:
CALL number_out
page A4
sep:
eq [A0] !comma loop
eq items 0 done
CALL newline
done:
CALL listen
go next
signed:
set sign 1
JMP work
part:
go fprint""",
    )
    # A text of digits in name[from : count].
    yield (
        "tell",
        "CALL span\n"
        + push("B7", "A5", "BE")
        + """page A4
inc A0
eq [A0] #signed signed
eq [A0] #fraction part
dec A0
work:
CALL eval
CALL s_place
CALL number_out
ended:
set mute
go resume
part:
CALL feval
CALL s_place
set digits 255
CALL fshow
JMP ended
signed:
set sign 1
JMP work""",
    )
    yield "place", pop("BE", "A5", "B7") + "set width BE\nset mute 2\nRET"
    yield (
        "put",
        """loop:
inc A0
eq [A0] #text text
eq [A0] #slice part
dec A0
CALL eval
CALL put
JMP sep
text:
CALL inline
JMP sep
part:
CALL slice
sep:
page A4
eq [A0] !comma loop
CALL listen
go next""",
    )
    yield (
        "inputs",
        "set sign 1\ngo s_input",
    )
    yield (
        "input",
        """inc A0
CALL readnumber
CALL plainly
eq sign 0 fine
ne argo 0 fine
ge B1 128 bad
fine:
set sign
page A4
ADD [A0]
ADD [A0]
ST A1
go save
stop:
set sign
dec A0 2
go stopline
bad:
fail 3""",
    )
    yield (
        "ask",
        f"""set argc A0
inc A0
CALL span
loop:
CALL take
eq B0 {COMMANDS["<STOP>"]} stop
eq B0 81 spaces
eq BE 0 loop
set BC B0
CALL glyphs_get
ST B0
CALL put
CALL storechar
JMP loop
spaces:
eq BE 0 done
set B0 32
CALL storechar
JMP spaces
done:
CALL newline
CALL arm
go resume
stop:
set A0 argc 255
go stopline""",
    )
    yield (
        "key",
        f"""inc A0
ne held 255 have
CALL key
set held B0
CALL arm
have:
eq held {COMMANDS["<STOP>"]} stop
go s_poll_take
stop:
set held 255
go s_input_stop""",
    )
    yield (
        "poll",
        """inc A0
take:
ADD [A0]
ADD [A0]
ST A1
set B0 held
set B1
set held 255
go save""",
    )
    # 97 turns and the rest of the round take a millisecond.
    yield (
        "wait",
        """CALL eval
loop:
ne B0 0 one
eq B1 0 done
dec B1
one:
dec B0
set B9 97
spin:
dec B9
ne B9 0 spin
POLL
BW2 pressed
JMP loop
pressed:
go gotkey_waiting
done:
go next""",
    )
    yield (
        "at",
        """CALL eval
set argo B0
CALL eval
set argp B0
ADDK 1
ST B0
CALL put
ADDI 10
ST B0
rows:
eq argo 0 across
CALL put
dec argo
JMP rows
across:
ADDI 9
ST B0
columns:
eq argp 0 done
CALL put
dec argp
JMP columns
done:
CALL listen
go next""",
    )
    yield (
        "output",
        """CALL eval
ADD B0
XORI 5
ST paper
go next""",
    )
    yield "wrong", "set err 6\ngo failed"


def routines():
    table = ".byte " + ",".join(f"lo(gates_g{s})" for s in STATEMENTS)
    yield (
        "next",
        """inc A0
POLL
BW2 pressed
check:
ADD [A0]
ADD stepk
BW2 pause
exec:
inc A0
ADD [A0]
DISPATCH page(gates)
"""
        + table
        + """
pressed:
go gotkey
pause:
go breakpoint""",
    )
    # Back from another page
    yield "resume", "page A4\ngo next"
    groups = {}
    for s in STATEMENTS:
        target = "wrong" if s in MISSING.split() else SAME.get(s, s)
        groups.setdefault(target, []).append(s)
    yield (
        "gates",
        "".join(
            "".join(f"g{s}:\n" for s in names) + f"go s_{target}\n"
            for target, names in groups.items()
        ),
    )
    for name, body in handlers():
        yield "s_" + name if name != "printing" else name, body
    # The last element is checked first, so a text that does not fit changes nothing.
    yield (
        "copytext",
        """ge A1 128 wrong
inc A0 2
set BE [A0]
eq BE 0 done
CALL stretch
loop:
page A4
inc A0
set B0 [A0]
page B7
set [A5] B0
dec BE
eq BE 0 done
inc A5
ne A5 0 loop
inc B7
JMP loop
done:
page A4
inc A0
go next
wrong:
fail 7""",
    )
    yield (
        "gotkey",
        f"""CALL key
eq B0 {COMMANDS["<STOP>"]} stop
set held B0
CALL arm
go next_check
stop:
go stopline
waiting:
CALL key
set held B0
CALL arm
ne held {COMMANDS["<STOP>"]} on
set held 255
inc A0
go stopline
on:
go next""",
    )
    yield (
        "breakpoint",
        """set A2 A0 1
eq [A2] 0 on
go stopline
on:
go next_exec""",
    )
    yield (
        "stopline",
        """set paper
eq A4 1 none
set ipo A0
set ipb A4
set paused 1
CALL locate
say "!"
set B0 ln
set B1 ln2
set width
CALL decimal
CALL newline
none:
go prompt""",
    )
    yield (
        "failed",
        """ne typing 0 line
set ln
set ln2
set sign
set mute
set paper
eq A4 1 told
set paused
set ipo A0
set ipb A4
CALL locate
told:
go report
line:
go rejected""",
    )
    # The line that holds ipb:ipo.
    yield (
        "locate",
        """CALL walk
loop:
eq B9 0 done
ne wp ipb more
ADD [A5]
ANDI 127
ADD A5
ST B8
ge B8 ipo found
more:
CALL step
JMP loop
found:
eq B8 ipo more
done:
RET""",
    )
    yield (
        "start",
        """CALL forget
CALL link
eq err 0 fine
go report
fine:
set A4 3
set A0 255
go begin""",
    )
    # Every variable is zero before a run, and when no program is there.
    yield (
        "forget",
        """page 1
set A1
clear:
set [A1]
inc A1
ne A1 128 clear
RET""",
    )
    yield (
        "begin",
        """set immediate
ready:
CALL freshly
go next""",
    )
    # No key is waiting and the stack is empty. A program goes on from A4:A0.
    yield "freshly", "set held 255\nset A3 128\nCALL arm\npage A4\nRET"
    yield (
        "stepone",
        """set stepk 255
eq paused 0 anew
go proceed
anew:
go start""",
    )
    yield (
        "proceed",
        """eq paused 0 none
set paused
set A0 ipo
set A4 ipb
CALL freshly
go next_exec
none:
go prompt""",
    )
    # An edited program may have its procedures at other places, so what the variables
    # know of them counts only while it is linked.
    yield (
        "direct",
        """set stepk 128
set typing
ne paused 0 ready
eq valid 0 edited
CALL drop_calls
JMP ready
edited:
CALL drop
CALL relink
ready:
set A4 1
set A0 127
go begin_ready""",
    )
    # Forget where arrays and procedures are, or only which are running.
    yield (
        "drop",
        """set B8 1
JMP names
calls:
set B8
names:
page 2
set A1 32
set A2
loop:
eq [A1] 0 done
ADD.H [A1]
ST B9
ADD.L [A1]
ADD A1
ADDK 1
ST A1
eq B8 0 procs
lt B9 4 more
page 1
set A5 A2 1
set [A5]
JMP more
procs:
ne B9 10 more
page 1
set A5 [A2] 4
inc A2
set B7 [A2]
dec A2
eq B7 0 more
page B7
set [A5]
more:
page 2
inc A2 2
JMP loop
done:
RET""",
    )
    yield (
        "jump",
        """inc A0
set B6 [A0]
inc A0
set A4 [A0]
set A0 B6
go resume""",
    )
    yield (
        "skipline",
        """dec A0
ADD [A0]
ANDI 127
ADD A0
SUBK 1
ST A0
go next""",
    )
    yield (
        "save",
        """CALL setvar
go resume""",
    )
    yield (
        "setvar",
        """page 1
ADD A1
ADDI 128
BW2 narrow
set [A1] B0
inc A1
set [A1] B1
dec A1
RET
narrow:
ADD A1
ANDI 127
ST A2
set [A2] B0
RET""",
    )
    yield (
        "amend",
        """inc A0
ADD [A0]
ADD [A0]
ST A1
CALL eval
set B2 B0
set B3 B1
ADD A1
ANDI 127
ST A2
page 1
set B0 [A2]
inc A2
set B1 [A2]
page A4
RET""",
    )
    yield (
        "eval",
        """inc A0
ADD [A0]
ADD [A0]
ST A2
BW2 var
eq [A0] #paren first
CALL operand_here
set B0 B2
set B1 B3
go ops_loop
var:
page 1
set B0 [A2]
inc A2
set B1 [A2]
page A4
go ops_loop
first:
set B8 1
go ingroup_push""",
    )
    # A group after an operator. Keep the value so far and the operator.
    yield (
        "ingroup",
        """set B8 [A0]
inc A0
push:
page 0
set [A3] B0
inc A3
set [A3] B1
inc A3
set [A3] B8
inc A3
page A4
go eval""",
    )
    # A frame marked 0 belongs to a caller, 1 to a group that comes first.
    yield (
        "outgroup",
        """page 0
dec A3
set B8 [A3]
eq B8 0 back
eq B8 1 first
set B2 B0
set B3 B1
dec A3
set B1 [A3]
dec A3
set B0 [A3]
page A4
ADD B8
DISPATCH page(ops)
.byte """
        + ",".join(
            ["0"] * (len(MARKS) + GROUPED)
            + [f"lo(ops_f{'slow' if b in SLOW else b})" for b in BINARY]
            + ["0"] * len(UPDATES)
            + ["lo(ops_fslow)"] * len(SIGNED)
        )
        + """
first:
dec A3 2
page A4
go ops_loop
back:
page A4
RET""",
    )
    yield (
        "ops",
        """loop:
inc A0
ADD [A0]
DISPATCH page(ops)
.byte """
        + ",".join(
            [f"lo(ops_{'up' if m in ('rp', 'close') else 'end'})" for m in MARKS]
            + [f"lo(ops_o{'slow' if b in SLOW else b})" for b in BINARY]
            + ["0"] * len(UPDATES)
            + ["lo(ops_oslow)"] * len(SIGNED)
            + ["0"] * (GROUPED + len(MARKS) - 32 - len(SIGNED))
            + ["lo(ops_group)"] * len(BINARY)
            + ["0"] * len(UPDATES)
            + ["lo(ops_group)"] * len(SIGNED)
        )
        + "\nend:\nRET\nup:\ngo outgroup\ngroup:\ngo ingroup\n"
        + "oslow:\nCALL hold\nCALL operand\nCALL release\nfslow:\nCALL slow\nJMP loop\n"
        + "".join(
            f"o{b}:\nCALL operand\nf{b}:\nCALL {FUNCTION.get(b, 'fn_' + b)}\nJMP loop\n"
            for b in BINARY
            if b not in SLOW
        ),
    )
    yield "hold", "set B8 [A0]\n" + push("B8") + "page A4\nRET"
    yield "release", pop("B8") + "page A4\nRET"
    yield (
        "absolute",
        """CALL group
lt B3 128 done
go negate
done:
RET""",
    )
    yield (
        "operand",
        f"""inc A0
here:
ADD [A0]
ADD [A0]
ST A2
BW2 var
ADD [A0]
ADDI {256 - SMALL}
BW2 special
set B2 [A0]
set B3
RET
var:
page 1
set B2 [A2]
inc A2
set B3 [A2]
page A4
RET
special:
ADD [A0]
ADDI {256 - SMALL}
DISPATCH page(operand)
.byte """
        + ",".join(f"lo(operand_p{'text' if n in UNKNOWN else n})" for n in OPERAND)
        + """
plit8:
inc A0
set B2 [A0]
set B3
RET
plit16:
inc A0
set B2 [A0]
inc A0
set B3 [A0]
RET
pneg:
CALL operand
go negate
pnot:
CALL operand
set BF
ne B2 0 zero
ne B3 0 zero
set BF 1
zero:
set B2 BF
set B3
RET
ptext:
pslice:
go s_wrong
psigned:
go operand
pparen:
popen:
pint:
go group
pfraction:
go fwhole
pabs:
go absolute
pnumber:
go convert
psame:
go same
prandom:
go chance
pdevice:
go external
pitem:
go item
pwitem:
go witem""",
    )
    yield (
        "negate",
        """SUB B2
ST B2
BW2 none
SUB B3
SUBK 1
ST B3
RET
none:
SUB B3
ST B3
RET""",
    )
    back = pop("B1", "B0") + "page A4\nRET"
    inside = push("B0", "B1", "0") + "page A4\nCALL eval\n"
    yield "group", inside + "set B2 B0\nset B3 B1\n" + back
    # x = 25173x + 13849, then the high word of its product with the limit.
    yield (
        "chance",
        inside
        + """set A2 B0
set A5 B1
CALL shuffle
set B2 A2
set B3 A5
CALL product
set B2 B6
set B3 B7
"""
        + back,
    )
    # Select the device, send it a command and a byte, and take its answer. A comma
    # returns from EVAL, and only the closing bracket takes a mark from the stack.
    yield (
        "external",
        push("B0", "B1")
        + "page A4\nCALL eval\n"
        + push("B0")
        + "page A4\nCALL eval\n"
        + push("B0", "0")
        + "page A4\nCALL eval\n"
        + pop("A2", "B9")
        + """ADD B9
CALL choose
ADD B0
XCHG
ANDI 0
ADD A2
IO
ST B3
XCHG
ST B2
CALL listen
"""
        + back,
    )
    yield (
        "shuffle",
        """set B0 seed
set B1 seed2
set B2 85
set B3 98
CALL fn_mul
set B2 25
set B3 54
CALL fn_add
set seed B0
set seed2 B1
RET""",
    )
    # name[index] after its mark: the cell in A2, the index in B9:B8.
    yield (
        "subscript",
        f"""inc A0
ADD [A0]
ADD [A0]
ST A2
set A5 A0 2
ne [A5] !rb full
dec A5
ADD [A5]
ADD [A5]
ST B9
BW2 var
JMP full
var:
set A0 A5 1
set A5 B9
page 1
set B8 [A5]
inc A5
set B9 [A5]
page A4
RET
full:
{push("A2", "B0", "B1")}page A4
CALL eval
set B8 B0
set B9 B1
{pop("B1", "B0", "A2")}page A4
RET""",
    )
    yield (
        "item",
        """CALL subscript
CALL index
set B2 [A5]
set B3
page A4
RET""",
    )
    yield (
        "witem",
        """CALL subscript
CALL windex
set B2 [A5]
inc A5
set B3 [A5]
page A4
RET""",
    )
    # A2 is the cell of an array. Leaves A5 and its page.
    yield (
        "index",
        """page 1
set A5 [A2]
inc A2
set B7 [A2]
eq A5 0 whole
ne B9 0 bad
page B7
set A2 A5 255
ADD B8
SUB [A2]
BW2 bad
set A5 A5 B8
RET
whole:
eq B7 0 bad
ADD.H [A2]
SUB B9
BW2 inside
JMP bad
inside:
ADD.L [A2]
ADD B9
ST B7
page B7
set A5 B8
RET
bad:
page A4
fail 7""",
    )
    yield (
        "windex",
        """ADD A2
ANDI 127
ST A2
CALL index
set A5 A5 B8
RET""",
    )
    yield (
        "inline",
        """inc A0
set B9 [A0]
loop:
inc A0
eq B9 0 done
dec B9
set B0 [A0]
CALL put
JMP loop
done:
RET""",
    )
    # name[from : count] after its mark. BE counts what is left from B7:A5 on.
    yield (
        "span",
        """inc A0
ADD [A0]
ADD [A0]
ST A1
CALL eval
set argo B0
set argp B1
CALL eval
inc A0
set BE B0
eq B0 0 done
go stretch
done:
RET""",
    )
    # BE elements of the array A1 from argp:argo on. The last one is checked first.
    yield (
        "stretch",
        """set B9 argp
set B8 BE 255
ADD B8
ADD argo
ST B8
BW2 carry
go limits
carry:
inc B9
go limits""",
    )
    yield (
        "limits",
        """set A2 A1
CALL index
set B8 argo
set B9 argp
set A2 A1
go index""",
    )
    yield (
        "slice",
        """CALL span
loop:
eq BE 0 done
set B0 [A5]
CALL put
dec BE
inc A5
ne A5 0 loop
inc B7
page B7
JMP loop
done:
RET""",
    )
    # A5:B7 and BE hold the first part or text, then the second. The shorter one
    # continues with spaces.
    yield (
        "same",
        "CALL shelve\nCALL span\npage A4\nset B8 [A0]\n"
        + push("A5", "B7", "BE", "B8")
        + """page A4
inc A0
eq [A0] #text text
CALL span
dec A0
JMP both
text:
inc A0
set BE [A0]
set A5 A0 1
set B7 A4
set A0 A0 BE
both:
"""
        + pop("B8", "B9", "B6", "A2")
        + f"""loop:
ne B9 0 more
ne BE 0 more
ADDK 1
JMP told
more:
set B4 32
eq B9 0 second
page B6
set B4 [A2]
dec B9
inc A2
ne A2 0 second
inc B6
second:
CALL nextchar
eq B4 BD loop
told:
ST B2
set B3
eq B8 {OPERATOR["eq"]} right
ADD B2
XORI 1
ST B2
right:
go unshelve""",
    )
    # BD is the next element, or a space past the last.
    yield (
        "nextchar",
        """set BD 32
eq BE 0 done
page B7
set BD [A5]
dec BE
inc A5
ne A5 0 done
inc B7
done:
RET""",
    )
    # The number in name[from : count], with spaces around it and a minus.
    yield (
        "convert",
        """CALL numeral
CALL plainly
set B2 B0
set B3 B1
go unshelve""",
    )
    # The same as a fraction. The caller takes back what it kept.
    yield (
        "numeral",
        """CALL shelve
inc A0
ne [A0] #slice bad
CALL span
CALL blank
lead:
eq BE 0 bad
CALL nextchar
eq BD 32 lead
ne BD 45 digit
set argo 1
eq BE 0 bad
CALL nextchar
digit:
set B9 BD 208
lt B9 10 known
set B9 @point
eq BD 46 known
set B9 14
eq BD 69 known
set B9 @sub
ne BD 45 bad
known:
CALL figure
CALL nextchar
ne BD 32 digit
tail:
eq BE 0 done
CALL nextchar
eq BD 32 tail
bad:
fail 3
done:
go finished""",
    )
    # A number is read into F, with argo for a minus in front.
    yield (
        "blank",
        """set argo
set A1
page 0
CALL fr_clear
ADDI 6
CALL fr_start
RET""",
    )
    yield (
        "figure",
        """page 0
CALL fr_take
XORI 0
BNW1 bad
RET
bad:
fail 3""",
    )
    yield (
        "finished",
        """page 0
set A1 2
CALL fr_close
XORI 0
BNW1 bad
eq argo 0 plus
go fr_negate
plus:
RET
bad:
fail 3""",
    )
    # The number just read as a word. It must not have a point.
    yield (
        "plainly",
        """ne [$72] 0 bad
set BC
CALL fr_whole
go check
bad:
fail 3""",
    )
    # What a statement keeps while it works out a value that holds a part.
    yield "shelve", push(*SHELVED) + "page A4\nRET"
    yield "unshelve", pop(*reversed(SHELVED)) + "page A4\nRET"
    # Store B0 in the next element.
    yield (
        "storechar",
        """page B7
set [A5] B0
dec BE
go onward""",
    )
    # The key that was held, or the next one.
    yield (
        "take",
        """eq held 255 wait
set B0 held
set held 255
RET
wait:
go key""",
    )
    # A number from the keyboard. sign is set if it may be negative.
    yield (
        "readnumber",
        f"""CALL blank
set argp
loop:
CALL take
eq B0 {COMMANDS["<STOP>"]} stop
eq B0 81 done
set BC B0
CALL classes_get
ST B9
ne argp 0 inside
eq sign 0 inside
ne B9 @sub inside
set argo 1
JMP shown
inside:
CALL figure
shown:
inc argp
set BC B0
CALL glyphs_get
ST B0
CALL put
JMP loop
stop:
go s_input_stop
done:
CALL newline
CALL arm
go finished""",
    )
    yield (
        "divide",
        "go split",
    )
    yield (
        "modulo",
        """CALL split
set B0 B4
set B1 B5
RET""",
    )
    # Return from the display to the keyboard, which is still armed.
    yield "listen", "ADDK 1\nXCHG\nANDI 0\nIO\nANDI 0\nRET"
    # mute is 1 for no output, 2 for output into an array and 3 for output to tape.
    yield (
        "char",
        """ne mute 0 off
CALL put
RET
off:
eq mute 3 tape
ne mute 2 done
eq BE 0 full
go storechar
tape:
go textchar
done:
RET
full:
fail 3""",
    )
    # A number for print. sign is set if it may be negative.
    yield (
        "number_out",
        """eq sign 0 plain
set sign
lt B1 128 plain
CALL fr_turn
set sign 1
eq width 0 plain
dec width
plain:
go decimal""",
    )
    # B1:B0 in decimal, right aligned in width.
    yield (
        "decimal",
        """set A1 112
set digits
loop:
ADD A1
ADDI (lo(low) - 112) & $FF
TABLE
ST B2
ADD A1
ADDI (lo(high) - 112) & $FF
TABLE
ST B3
set B9
count:
lt B1 B3 smaller
ne B1 B3 bigger
lt B0 B2 smaller
bigger:
CALL fn_sub
inc B9
JMP count
smaller:
page 0
set [A1] B9
ne digits 0 seen
eq A1 116 seen
eq B9 0 skip
seen:
inc digits
skip:
inc A1
ne A1 117 loop
ge digits width out
set B9 width
pad:
ADDI 32
ST B0
CALL char
dec B9
ne B9 digits pad
out:
eq sign 0 unsigned
set sign
ADDI 45
ST B0
CALL char
unsigned:
set A1 117
back:
dec A1
dec digits
ne digits 0 back
show:
page 0
ADD [A1]
ADDI 48
ST B0
CALL char
inc A1
ne A1 117 show
RET
low:
.byte 16,232,100,10,1
high:
.byte 39,3,0,0,0""",
    )
