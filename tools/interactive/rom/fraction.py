"""Fractions: the shared routines of examples/fast/lib and what ties them in.

F at $02 is the value of an expression so far and G at $0A the other operand.
"""

import re
from pathlib import Path

from .codes import CLASS, FUNCTIONS, MARKS, OPERAND, OPERATOR, SMALL, UPDATES
from .runtime import pop, push

LIBRARY = ("fraction", "functions", "fractext")
PLAIN = ("add", "sub", "mul", "div", "pow")
# What fr_compare takes.
COMPARE = {"ne": 128, "lt": 1, "ge": 129, "gt": 2, "le": 130, "eq": 0}


# fr_take gets the point and the minus of an exponent as the scanner returns them.
if (CLASS["point"], CLASS["sub"], CLASS["E"]) != (98, 81, 14):
    raise ValueError("fractext.asm has other codes")


def library():
    """The routines that native programs share."""
    for file in LIBRARY:
        text = Path(f"examples/fast/lib/{file}.asm").read_text()
        for name, body in re.findall(r"(?ms)^\.proc (\w+)\n(.*?)^\.endproc", text):
            rows = [r.split(";")[0].rstrip() for r in body.splitlines()]
            rows = [r for r in rows if r and not re.match(r"\.\w+ ", r)]
            yield name, re.sub(r"(?<!\w)\.(?=[a-z])(?!byte)", "", "\n".join(rows))


def routines():
    # A5 and B7 are the place of a number and its page. F keeps what is stored.
    yield (
        "fload",
        """set A1 2
loop:
page B7
set B8 [A5]
page 0
set [A1] B8
inc A5
inc A1
ne A1 7 loop
RET""",
    )
    yield (
        "fstore",
        """set A1 2
loop:
page 0
set B8 [A1]
page B7
set [A5] B8
inc A5
inc A1
ne A1 7 loop
RET""",
    )
    yield (
        "findex",
        """CALL index
set A5 A5 B8 B8 B8 B8
RET""",
    )
    yield (
        "fpush",
        """set A1 2
set A2 A3
page 0
CALL fr_move
set A3 A2
RET""",
    )
    yield (
        "fpop",
        """set A3 A3 251
set A1 A3
set A2 2
page 0
CALL fr_move
RET""",
    )
    yield "aside", "set A1 2\nset A2 10\ngo fr_move"
    # The value of a fractional expression. What is still open waits on the stack: 0
    # for the start, a sign, a group or function, or a number and its operator.
    yield (
        "feval",
        f"""set BC
page 0
set [A3]
inc A3
more:
page A4
inc A0
set B8 [A0]
ge B8 128 whole
lt B8 #real whole
eq B8 #real literal
eq B8 #fvar single
eq B8 #signed minus
eq B8 #fraction more
eq B8 #fitem element
eq B8 #number text
lt B8 #random prefix
whole:
CALL operand_here
set B0 B2
set B1 B3
page 0
CALL fr_from
JMP value
minus:
CALL operand
set B0 B2
set B1 B3
page 0
CALL fr_signed
JMP value
text:
CALL numeral
CALL unshelve
JMP value
literal:
CALL constant
JMP value
single:
inc A0
ADD [A0]
ADD [A0]
ST A2
set B8
set B9
JMP place
element:
CALL subscript
place:
CALL findex
CALL fload
value:
CALL check
page 0
dec A3
set B8 [A3]
eq B8 0 keep
lt B8 {SMALL} two
ge B8 #text keep
CALL fone
JMP value
two:
CALL aside
set B9 B8
CALL fpop
CALL ftwo
JMP value
keep:
inc A3
page A4
inc A0
CALL symbolcode
page 0
lt B8 {len(MARKS)} mark
set B9 B8
CALL fpush
set B8 B9
prefix:
page 0
set [A3] B8
inc A3
JMP more
mark:
dec A3
set B8 [A3]
eq B8 0 done
CALL fone
JMP value
done:
page A4
RET""",
    )
    yield (
        "check",
        """eq BC 0 fine
page A4
set err BC
go failed
fine:
RET""",
    )
    yield (
        "constant",
        """set A5 A0 1
set B7 A4
inc A0 5
go fload""",
    )
    yield (
        "fone",
        f"""ADD B8
ADDI {256 - OPERAND["neg"]}
DISPATCH page(fone)
.byte """
        + ",".join(
            f"lo(fone_{'f' if n in (*FUNCTIONS, 'neg', 'not', 'abs') else 'x'}{n})"
            if n in (*FUNCTIONS, "neg", "not", "abs")
            else "lo(fone_none)"
            for n in list(OPERAND)[OPERAND["neg"] - SMALL : OPERAND["abs"] - SMALL + 1]
        )
        + "\nfneg:\ngo fr_negate\n"
        + "".join(f"f{n}:\ngo fr_{n}\n" for n in FUNCTIONS)
        + """fabs:
ADD [$02]
ANDI 127
ST [$02]
none:
RET
fnot:
set B0
set B1
ne [$06] 0 full
inc B0
full:
go fr_from""",
    )
    # F and G with the operator B9. AND and OR join conditions.
    codes = {OPERATOR[u]: b for u, b in UPDATES.items()}
    codes |= {OPERATOR[b]: b for b in (*COMPARE, *PLAIN, "and", "or")}
    yield (
        "ftwo",
        f"""ADD B9
ADDI {256 - len(MARKS)}
DISPATCH page(ftwo)
.byte """
        + ",".join(
            f"lo(ftwo_t{codes[i]})" if i in codes else "lo(ftwo_wrong)"
            for i in range(len(MARKS), 32)
        )
        + "\n"
        + "".join(f"t{b}:\ngo fr_{b}\n" for b in PLAIN)
        + "".join(
            f"t{b}:\nADDI {n}\nJMP compare\n" if n else "" for b, n in COMPARE.items()
        )
        + """teq:
compare:
ST B9
go fr_compare
tand:
eq [$06] 0 done
JMP second
tor:
ne [$06] 0 yes
second:
set B0
set B1
eq [$0E] 0 no
yes:
set B0 1
set B1
no:
go fr_from
wrong:
set BC 7
done:
RET""",
    )
    # Statements. A fraction is stored as an array of one element.
    yield (
        "s_flet",
        """inc A0
ADD [A0]
ADD [A0]
ST A2
set B8
set B9
go s_fleta_place""",
    )
    yield (
        "s_fleta",
        """CALL subscript
place:
inc A0
set argc [A0]
eq argc !eol done
CALL findex
"""
        + push("A5", "B7")
        + """CALL feval
eq argc !assign put
page 0
CALL aside
set A2 A3 254
set A5 [A2]
inc A2
set B7 [A2]
CALL fload
set B9 argc
CALL ftwo
CALL check
put:
"""
        + pop("B7", "A5")
        + """input:
CALL fstore
page A4
done:
go next""",
    )
    # F as a word, for the evaluator of whole numbers. A1 is what a statement stores.
    yield (
        "fwhole",
        push("A1")
        + """CALL feval
dec A0
page 0
CALL fr_whole
CALL check
set B2 B0
set B3 B1
"""
        + pop("A1")
        + "page A4\nRET",
    )
    # A width such as 8.3 also has the decimals.
    yield (
        "fprint",
        """CALL feval
set width
ne [A0] !colon plain
CALL fpush
page A4
inc A0
eq [A0] #fraction both
dec A0
CALL eval
set digits 255
JMP known
both:
CALL feval
page 0
CALL fr_whole
set A1 6
ADD.H [A1]
ST digits
known:
set width B0
CALL fpop
JMP show
plain:
set digits 255
show:
CALL fshow
go printing_sep""",
    )
    yield (
        "fshow",
        """set B9 digits
page 0
CALL fr_format
pad:
ge B9 width digit
set B0 32
CALL char
inc B9
JMP pad
digit:
page 0
CALL fr_char
ST B0
eq B0 0 after
CALL char
JMP digit
after:
eq [$74] 0 done
say "E"
set B0 [$75]
set B1
lt B0 128 plain
say "-"
set BF [$75]
SUB BF
ST B0
plain:
go plainnumber
done:
page A4
RET""",
    )
    # A constant in a listing has a point, unless it has an exponent. LIST needs A5.
    yield (
        "fconstant",
        """set items A5
CALL constant
set A5 items
page 0
set width
set B9 255
CALL fr_format
ne [$74] 0 show
ne [$72] 0 show
set [$72] 1
inc [$71]
show:
go fshow_digit""",
    )
    yield (
        "s_finput",
        """inc A0
set sign 1
CALL readnumber
set sign
page A4
ADD [A0]
ADD [A0]
ST A2
set B8
set B9
CALL findex
go s_fleta_input""",
    )
