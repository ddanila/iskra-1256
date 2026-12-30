"""LIST turns the stored code back into the text that was typed."""

import json

from .codes import (
    FIRST_SIGNED,
    FUNCTIONS,
    OPERAND,
    OPERATOR,
    SIGNED,
    SMALL,
    STATEMENTS,
    SYMBOL,
)
from .editor import NAMES
from .translate import BYTE, INTEGER

MARKED = 128
OPENERS = (*FUNCTIONS, "abs", "random", "number", "device")
OPEN = "if while for repeat proc".split()
CLOSE = "end endif endw endf endp until".split()
OUTDENT = "else elif".split()
HEAD = {
    "if": "IF ",
    "elif": "ELSE IF ",
    "while": "WHILE ",
    "until": "UNTIL ",
    "wait": "WAIT ",
    "at": "AT ",
    "output": "OUTPUT ",
    "save": "SAVE ",
    "load": "LOAD ",
    "rewind": "REWIND",
    "print": "PRINT ",
    "write": "WRITE ",
    "put": "PUT ",
    "input": "INPUT ",
    "inputs": "INPUT ",
    "finput": "INPUT ",
    "key": "KEY ",
    "poll": "POLL ",
    "for": "FOR ",
    "else": "ELSE",
    "break": "BREAK",
    "continue": "CONTINUE",
    "return": "RETURN",
    "repeat": "REPEAT",
    "call": "",
    "proc": "PROC ",
    "word": "WORD ",
    "fraction": "FRACTION ",
    "farray": "FRACTION ",
    "byte": "BYTE ",
    "integer": "INTEGER ",
    "iarray": "INTEGER ",
    "array": "BYTE ",
    "warray": "WORD ",
    "pages": "BYTE ",
    "table": "TABLE ",
    "ask": "INPUT ",
    "let": "",
    "leta": "",
    "flet": "",
    "fleta": "",
    "tell": "",
    "sdivto": "",
    "addto": "",
    "subto": "",
    "multo": "",
    "divto": "",
}
HEAD |= {s: "END" for s in ("end", "endif", "endw", "endf", "endp")}
# What follows the name in the first statements, all of which store something.
STORED = ["", " = ", " += ", " -= ", " *= ", " /= ", " /= ", "[", "", "[", "["]
# What follows the word. "expr" starts at an operand, "rest" at an operator.
BODY = {
    "none": "rewind else break continue return repeat end endif endw endf endp",
    "expr": "if while until wait at output print write put ask save load",
    "test": "elif",
    "var": "input inputs finput key poll",
    "named": "for flet fraction",
    "stored": "let leta fleta tell addto subto multo divto sdivto",
    "declare": "word byte integer",
    "array": "array warray iarray farray pages",
    "table": "table",
    "call": "call",
    "proc": "proc",
}


def routines():
    yield (
        "listing",
        """CALL walk
set nest
loop:
eq B9 0 done
CALL kindof
eq B0 0 shown
eq B0 1 shown
eq nest 0 shown
dec nest
shown:
CALL within
eq B8 0 next
CALL listline
CALL pressed
ne B0 0 done
next:
CALL kindof
eq B0 0 same
eq B0 2 same
inc nest
same:
CALL step
JMP loop
done:
set mute
RET""",
    )
    # Lines before the first are walked for their indentation alone.
    yield (
        "within",
        """eq mute 3 tape
set B8
lt ln2 from2 no
ne ln2 from2 above
lt ln from no
above:
lt upto2 ln2 no
ne ln2 upto2 yes
lt upto ln no
yes:
set B8 1
no:
RET
tape:
go belongs""",
    )
    yield (
        "pressed",
        """set B0
ne mute 0 no
CALL arm
POLL
BW2 yes
no:
RET
yes:
CALL key
set B0 1
RET""",
    )
    yield (
        "listline",
        """page wp
set A4 wp
set A0 A5 1
set begins [A0]
eq mute 3 bare
set B0 ln
set B1 ln2
set width 3
CALL decimal
CALL space
page A4
ADD [A5]
ANDI 128
XORI 0
BW1 plain
say "*"
plain:
CALL indent
bare:
eq mute 0 head
lt begins %word head
lt begins %warray named
head:
CALL listhead
named:
page A4
ADD [A5]
ANDI 127
ADD A5
ST eo
ADD begins
DISPATCH page(lists)
.byte """
        + ",".join(
            f"lo(lists_{shape})"
            for s in STATEMENTS
            for shape in [
                next((b for b, names in BODY.items() if s in names.split()), "none")
            ]
        ),
    )
    yield "space", "ADDI 32\nST B0\nCALL char\nRET"
    yield "lists", "".join(f"{b}:\ngo d_{b}\n" for b in BODY)
    yield (
        "indent",
        """set B9 nest
loop:
eq B9 0 done
CALL space
CALL space
dec B9
JMP loop
done:
RET""",
    )
    # 1 opens a block, 2 closes one and 3 does both.
    kinds = [
        1 if s in OPEN else 2 if s in CLOSE else 3 if s in OUTDENT else 0
        for s in STATEMENTS
    ]
    first = next(i for i, n in enumerate(kinds) if n)
    kinds = kinds[first : max(i for i, n in enumerate(kinds) if n) + 1]
    yield (
        "kindof",
        f"""page wp
set A1 A5 1
set B0 [A1] {256 - first}
ge B0 {len(kinds)} other
ADD B0
ADDI lo(tab)
TABLE
other:
ST B0
RET
tab:
.byte """
        + ",".join(map(str, kinds)),
    )
    yield (
        "listhead",
        "ADD begins\nADDI lo(tab)\nTABLE\nST B9\neq B9 0 none\nADD B9\nCALL text0\n"
        "none:\nRET\ntab:\ntexts 0 "
        + json.dumps([HEAD.get(s, "") for s in STATEMENTS]),
    )
    yield "d_none", "go newline"
    yield "d_expr", "go unparse"
    yield "d_test", "inc A0 4\ngo unparse"
    yield "d_var", "CALL nameat\ngo newline"
    yield "d_named", "CALL nameat\ngo unparse_rest"
    yield (
        "d_stored",
        "CALL nameat\nADD begins\nADDI lo(tab)\nTABLE\nCALL text1\ngo unparse\n"
        "tab:\ntexts 1 " + json.dumps(STORED),
    )
    yield (
        "d_declare",
        """CALL nameat
ADD [A5]
ANDI 127
XORI 3
BW1 bare
say " = "
go unparse
bare:
go newline""",
    )
    yield (
        "d_array",
        """CALL nameat
say "["
inc A0
set B0
set B1 [A0]
eq begins %pages ready
set B0 B1
set B1
ne B0 0 ready
set B1 1
ready:
CALL plainnumber
say "]"
eq mute 3 tape
go newline
tape:
go zero""",
    )
    yield (
        "d_table",
        """CALL nameat
say " = "
inc A0
set many [A0]
set A2 A0 many
inc A2
set prior A2
set nth
loop:
page A4
set A2 prior
ge A2 eo value
ne [A2] nth value
inc A2
set B9 [A2]
inc A2
set prior A2
set nth nth B9
CALL inquotes_chars
JMP next
value:
inc nth
CALL nextnumber
next:
eq nth many done
CALL comma
JMP loop
done:
go newline""",
    )
    yield "comma", 'say ", "\nRET'
    yield "plainnumber", "set width\nCALL decimal\npage A4\nRET"
    yield "nextnumber", "inc A0\nhere:\nset B0 [A0]\nset B1\ngo plainnumber"
    yield (
        "d_call",
        """CALL nameat
say "("
inc A0
set many [A0]
eq many 0 close
CALL unparse_flat
close:
say ")"
go newline""",
    )
    yield (
        "d_proc",
        f"""CALL nameat
inc A0 5
set many [A0]
eq many 0 done
say "("
loop:
CALL nameat
eq kind {BYTE} short
ne kind {INTEGER} word
say ": INTEGER"
JMP word
short:
say ": BYTE"
word:
dec many
eq many 0 close
CALL comma
JMP loop
close:
say ")"
done:
go newline""",
    )
    # An expression up to the end of the line.
    yield (
        "unparse",
        """CALL terms
go newline
rest:
CALL terms_operator
go newline
flat:
CALL terms
RET""",
    )
    yield (
        "terms",
        f"""operand:
page A4
inc A0
ge [A0] 128 variable
ge [A0] {SMALL} special
CALL nextnumber_here
JMP operator
variable:
dec A0
CALL nameat
operator:
page A4
inc A0
CALL symbolcode
eq B8 !eol done
set prior B8
CALL symbol
eq prior !rp operator
eq prior !rb operator
eq prior !close operator
JMP operand
special:
CALL specials
eq B8 0 operand
JMP operator
done:
RET""",
    )
    groups = [
        ("lit8", "CALL nextnumber\nJMP whole"),
        (
            "lit16",
            "inc A0\nset B0 [A0]\ninc A0\nset B1 [A0]\nCALL plainnumber\nJMP whole",
        ),
        ("real", "CALL fconstant\nJMP whole"),
        ("fvar", "CALL nameat\nJMP whole"),
        (
            "named",
            f"ADD [A0]\nADDI (lo(names) - {OPERAND['sqrt']}) & $FF\nTABLE\nCALL text1\n"
            "JMP more\nnames:\ntexts 1 "
            + json.dumps([f"{f.upper()}(" for f in (*OPENERS, "integer")]),
        ),
        ("paren", 'say "("\nJMP more'),
        ("open", "JMP more"),
        ("neg", 'say "-"\nJMP more'),
        ("not", 'say "NOT "\nJMP more'),
        ("item", 'CALL nameat\nsay "["\nJMP more'),
        ("text", "CALL inquotes\nJMP whole"),
    ]
    same = {"witem": "item", "fitem": "item", "slice": "item", "same": "item"}
    same |= {"signed": "open", "fraction": "open", "int": "named"}
    same |= dict.fromkeys(OPENERS, "named")
    yield (
        "specials",
        f"""ADD [A0]
ADDI {256 - SMALL}
DISPATCH page(specials)
.byte """
        + ",".join(f"lo(specials_{same.get(n, n)})" for n in OPERAND)
        + "\n"
        + "".join(f"{n}:\n{s}\n" for n, s in groups)
        + "more:\nset B8\nRET\nwhole:\nset B8 1\nRET",
    )
    yield (
        "inquotes",
        """inc A0
set B9 [A0]
chars:
CALL mark
loop:
eq B9 0 done
dec B9
page A4
inc A0
set B0 [A0]
CALL char
JMP loop
done:
CALL mark
RET
mark:
ADDI 34
ST B0
CALL char
RET""".replace("CALL mark", "CALL inquotes_mark"),
    )
    # The operator at A0, whether or not it has a sign or a group behind it.
    yield (
        "symbolcode",
        f"""ADD [A0]
ANDI 31
ST B8
lt [A0] 32 plain
ge B8 {len(SIGNED)} plain
set B8 B8 {FIRST_SIGNED}
plain:
RET""",
    )
    yield (
        "symbol",
        "ADD B8\nADDI lo(tab)\nTABLE\nST B9\neq B9 0 none\nADD B9\nCALL text1\n"
        "none:\nRET\ntab:\ntexts 1 " + json.dumps([SYMBOL[o] for o in OPERATOR]),
    )
    # The name of the variable in the next byte. SWEEP only marks it.
    yield (
        "nameat",
        f"""page A4
inc A0
ADD [A0]
ANDI 63
ST B9
ne mute 1 show
page 1
set A1 B9 {MARKED}
set [A1] 1
page A4
RET
show:
CALL record
ADD.H [A2]
ST kind
ADD.L [A2]
ST B9
each:
inc A2
page 2
set BC [A2]
CALL glyphs_get
ST B0
CALL char
dec B9
ne B9 0 each
page A4
RET""",
    )
    # The record of the name in slot B9, at A2 on page 2.
    yield (
        "record",
        f"""ADD B9
ANDI 63
ST B9
page 2
set A2 {NAMES}
loop:
eq B9 0 found
ADD.L [A2]
ADD A2
ADDK 1
ST A2
dec B9
JMP loop
found:
RET""",
    )
    # Free the names that no line uses. Their slots keep their places.
    yield (
        "sweep",
        f"""page 1
set A1 {MARKED}
clear:
set [A1]
inc A1
ne A1 {MARKED + 64} clear
set mute 1
set from
set from2
set upto 255
set upto2 255
CALL listing
set A1 {NAMES}
set B9 {MARKED}
loop:
page 2
eq [A1] 0 done
page 1
set A2 B9
inc B9
set B8 [A2]
page 2
ADD.L [A1]
ST B7
ne B8 0 keep
eq B7 0 keep
set [A1] 128
CALL squeeze
set B7
keep:
set A1 A1 B7
inc A1
JMP loop
done:
RET""",
    )
    yield (
        "squeeze",
        """set A2 A1
set A5 A1 B7
down:
inc A2
inc A5
set [A2] [A5]
eq A5 nend done
JMP down
done:
set nend A2
RET""",
    )
