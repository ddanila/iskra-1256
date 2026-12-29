"""RUN's first pass. It fills in where each block goes and places the arrays.

A block on the stack holds its statement and four addresses: where it starts,
the exit still to be filled in, and the lists of its BREAK and CONTINUE lines.
A list runs through the lines themselves, in the places it will fill.
"""

from .codes import STATEMENT, STATEMENTS
from .editor import FILL, FIRST, PAGES

FIELDS = "block so sp fo fp bo bp co cp".split()
SIZE = len(FIELDS)
USED = 112

SHAPES = {
    "opens": "if while",
    "loop": "for",
    "elif": "elif",
    "else": "else",
    "repeat": "repeat",
    "until": "until",
    "end": "endif endw endf endp end",
    "break": "break",
    "continue": "continue",
    "return": "return",
    "proc": "proc",
    "array": "array warray iarray",
    "pages": "pages",
    "table": "table",
    "exact": "dec bcdadd bcdsub",
}


def field(name):
    """Address of a field of the block at the top of the stack, in A1."""
    return f"page 0\nset A1 A3 {256 - SIZE + FIELDS.index(name)}\n"


def routines():
    shape = {s: n for n, names in SHAPES.items() for s in names.split()}
    yield (
        "link",
        f"""set A3 128
set valid
page 2
set A1 {FILL + FIRST}
set A2 {USED + FIRST}
used:
page 2
set B8 [A1]
eq B8 255 free
inc B8 2
ge B8 2 put
set B8 255
JMP put
free:
set B8
put:
page 0
set [A2] B8
inc A1
inc A2
ne A1 {FILL + PAGES} used
CALL walk
loop:
eq B9 0 done
CALL linkline
ne err 0 out
CALL step
JMP loop
done:
ne A3 128 open
set valid 1
out:
RET
open:
fail 5""",
    )
    # lineend is the last byte of the line and eo the place two before its end.
    yield (
        "linkline",
        """page wp
ADD [A5]
ANDI 127
ADD A5
SUBK 1
ST lineend
set eo lineend 255
set A1 A5 1
set B8 [A1]
ADD B8
DISPATCH page(links)
.byte """
        + ",".join(f"lo(links_{shape.get(s, 'plain')})" for s in STATEMENTS),
    )
    yield (
        "links",
        "plain:\nRET\n" + "".join(f"{s}:\ngo l_{s}\n" for s in SHAPES),
    )
    yield (
        "l_opens",
        """set B6 A5 255
set B7 eo
go pushblock""",
    )
    # A loop keeps its limit in the line. Clear it, so that what is saved on tape
    # does not depend on the last run.
    yield (
        "l_loop",
        """page wp
set A1 eo 254
set [A1]
inc A1
set [A1]
go l_opens""",
    )
    yield "l_repeat", "set B6 lineend\nset B7\ngo pushblock"
    yield (
        "l_proc",
        f"""ne A3 128 bad
page wp
set A1 A5 3
set [A1]
inc A1
set [A1]
page wp
set A2 A5 2
CALL cellof
set [A1] A5
inc A1
set [A1] wp
set B8 {STATEMENT["proc"]}
set B6 A5
set B7 A5 5
go pushblock
bad:
fail 5""",
    )
    # The cell of the variable that wp:A2 names, in page 1.
    yield (
        "cellof",
        "ADD [A2]\nADD [A2]\nANDI 127\nST A1\npage 1\nRET",
    )
    # A block that starts at B6, with an exit at B7 or none if that is zero.
    yield (
        "pushblock",
        """ge A3 246 deep
page 0
set A1 A3
set [A1] B8
inc A1
set [A1] B6
inc A1
set [A1] wp
inc A1
set [A1] B7
inc A1
set [A1]
eq B7 0 none
set [A1] wp
none:
inc A1
set B9 4
rest:
set [A1]
inc A1
dec B9
ne B9 0 rest
set A3 A1
RET
deep:
fail 8""",
    )
    # Fill the address B5:B4 with B7:B6.
    yield (
        "fill",
        """eq B5 0 none
set A2 B4
page B5
set [A2] B6
inc A2
set [A2] B7
none:
RET""",
    )
    # Fill a whole list. A1 addresses its head in the block.
    yield (
        "fillall",
        """page 0
set B4 [A1]
inc A1
set B5 [A1]
loop:
eq B5 0 none
page B5
set A2 B4
set B8 [A2]
inc A2
set B9 [A2]
CALL fill
set B4 B8
set B5 B9
JMP loop
none:
RET""",
    )
    # Add the place at wp:B4 to the list whose head A1 addresses.
    yield (
        "chain",
        """page 0
set B8 [A1]
set [A1] B4
inc A1
set B9 [A1]
set [A1] wp
set A2 B4
page wp
set [A2] B8
inc A2
set [A2] B9
RET""",
    )
    yield (
        "exit",
        field("fo")
        + """set B4 [A1]
inc A1
set B5 [A1]
CALL fill
RET""",
    )
    yield (
        "l_elif",
        field("block")
        + f"""eq A3 128 bad
ne [A1] {STATEMENT["if"]} bad
"""
        + field("fp")
        + "eq [A1] 0 bad\n"
        + field("bo")
        + """set B4 A5 2
CALL chain
set B6 A5 3
set B7 wp
CALL exit
"""
        + field("fo")
        + """set [A1] eo
inc A1
set [A1] wp
RET
bad:
fail 5""",
    )
    yield (
        "l_else",
        field("block")
        + f"""eq A3 128 bad
ne [A1] {STATEMENT["if"]} bad
"""
        + field("fp")
        + "eq [A1] 0 bad\n"
        + field("bo")
        + """set B4 A5 2
CALL chain
set B6 lineend
set B7 wp
CALL exit
"""
        + field("fp")
        + """set [A1]
RET
bad:
fail 5""",
    )
    yield (
        "l_until",
        "eq A3 128 bad\n"
        + field("block")
        + f"ne [A1] {STATEMENT['repeat']} bad\n"
        + field("so")
        + """set B6 [A1]
inc A1
set B7 [A1]
set B4 eo
set B5 wp
CALL fill
go popblock
bad:
fail 5""",
    )
    yield (
        "popblock",
        """set B6 lineend
set B7 wp
CALL exit
"""
        + field("bo")
        + "CALL fillall\nset B6 A5 255\n"
        + field("co")
        + f"CALL fillall\ndec A3 {SIZE}\nRET",
    )
    yield (
        "l_end",
        "eq A3 128 bad\n"
        + field("block")
        + "set B9 [A1]\n"
        + "".join(
            f"eq B9 {STATEMENT[a]} {b}\n"
            for a, b in dict(proc="p", **{"while": "w", "for": "f", "if": "i"}).items()
        )
        + f"""bad:
fail 5
p:
set B8 %endp
JMP back
w:
set B8 %endw
JMP back
f:
set B8 %endf
back:
page 0
set A1 A3 {256 - SIZE + 1}
set B6 [A1]
ne B8 %endf there
set A1 A3 {256 - SIZE + 3}
set B6 [A1] 253
there:
set A1 A3 {256 - SIZE + 2}
set B7 [A1]
set B4 A5 2
set B5 wp
CALL fill
JMP mark
i:
set B8 %endif
mark:
page wp
set A1 A5 1
set [A1] B8
go popblock""",
    )
    # Look down the stack for the loop or procedure that a line leaves.
    seek = f"""set A2 A3
loop:
eq A2 128 bad
set A2 A2 {256 - SIZE}
page 0
"""
    leave = (
        seek
        + f"""eq [A2] {STATEMENT["proc"]} bad
eq [A2] {STATEMENT["if"]} loop
set A1 A2 %s
set B4 A5 2
CALL chain
RET
bad:
fail 5"""
    )
    yield "l_break", leave % FIELDS.index("bo")
    yield "l_continue", leave % FIELDS.index("co")
    yield (
        "l_return",
        seek
        + f"""ne [A2] {STATEMENT["proc"]} loop
inc A2
set B6 [A2]
inc A2
set B7 [A2]
set B4 A5 2
set B5 wp
CALL fill
RET
bad:
fail 5""",
    )
    yield (
        "l_table",
        """set A2 A5 2
CALL cellof
set [A1] A5 4
inc A1
set [A1] wp
RET""",
    )
    yield (
        "l_exact",
        """set A2 A5 2
CALL cellof
inc A1
ne [A1] 0 done
set size 8
set B6 8
go l_array_space
done:
RET""",
    )
    # A run of free pages. The cell keeps the first page and, in its high half,
    # the number of others.
    yield (
        "l_pages",
        f"""set A2 A5 3
set size [A2]
set A2 {USED + FIRST}
set B6 size
page 0
find:
ne [A2] 0 used
inc A2
dec B6
eq B6 0 found
JMP next
used:
inc A2
set B6 size
next:
ne A2 {USED + PAGES} find
fail 4
found:
set B6 size
take:
dec A2
set [A2] 255
dec B6
ne B6 0 take
set B7 A2 {256 - USED}
set B9 size 255
ADD B9
ADD B9
ST B9
ADD B9
ADD B9
ST B9
ADD B9
ADD B9
ST B9
ADD B9
ADD B9
ST B9
page wp
set A2 A5 2
CALL cellof
set [A1]
inc A1
set [A1] B7 B9
clear:
page B7
set A1
each:
set [A1]
inc A1
ne A1 0 each
inc B7
page 0
dec size
ne size 0 clear
RET""",
    )
    # The first page with room for the array and its size.
    yield (
        "l_array",
        f"""set A2 A5 3
set size [A2]
set B6 size
eq B8 %warray wide
ne B8 %iarray space
wide:
set B6 size size
space:
set A2 {USED + FIRST}
find:
page 0
eq size 0 whole
ADD [A2]
ADD B6
BW2 more
JMP found
whole:
eq [A2] 0 found
more:
inc A2
ne A2 {USED + PAGES} find
fail 4
found:
set B7 A2 {256 - USED}
set B9 [A2]
set [A2] B9 B6
inc [A2]
eq size 0 filled
ne [A2] 0 place
filled:
set [A2] 255
place:
page wp
set A2 A5 2
CALL cellof
set [A1] B9
eq size 0 base
inc [A1]
base:
inc A1
set [A1] B7
page B7
set A1 B9
eq size 0 clear
set [A1] size
inc A1
clear:
set [A1]
inc A1
dec B6
ne B6 0 clear
RET""",
    )
