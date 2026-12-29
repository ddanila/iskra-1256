"""LIST turns the stored code back into the text that was typed."""

from .codes import FIRST_SIGNED, OPERAND, OPERATOR, SIGNED, SMALL, STATEMENTS, SYMBOL
from .editor import NAMES
from .translate import BYTE, INTEGER

MARKED = 128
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
    "save": "SAVE ",
    "load": "LOAD ",
    "rewind": "REWIND",
    "print": "PRINT ",
    "write": "WRITE ",
    "put": "PUT ",
    "input": "INPUT ",
    "inputs": "INPUT ",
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
    "byte": "BYTE ",
    "integer": "INTEGER ",
    "iarray": "INTEGER ",
    "array": "BYTE ",
    "warray": "WORD ",
    "pages": "BYTE ",
    "table": "TABLE ",
    "dec": "DEC ",
    "dprint": "DPRINT ",
    "ask": "INPUT ",
    "bcdadd": "BCDADD ",
    "bcdsub": "BCDSUB ",
    "let": "",
    "leta": "",
    "tell": "",
    "sdivto": "",
    "addto": "",
    "subto": "",
    "multo": "",
    "divto": "",
}
HEAD |= {s: "END" for s in ("end", "endif", "endw", "endf", "endp")}
# What follows the word. "expr" starts at an operand, "rest" at an operator.
BODY = {
    "none": "rewind else break continue return repeat end endif endw endf endp",
    "expr": "if while until wait at print write put ask save load",
    "test": "elif",
    "var": "input inputs key poll dprint",
    "exact": "dec",
    "carried": "bcdadd bcdsub",
    "named": "for",
    "let": "let",
    "leta": "leta tell",
    "addto": "addto",
    "subto": "subto",
    "multo": "multo",
    "divto": "divto sdivto",
    "declare": "word byte integer",
    "array": "array warray iarray",
    "pages": "pages",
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
        """set B8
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
RET""",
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
        """set B0 ln
set B1 ln2
set width 3
CALL decimal
CALL space
page wp
set A4 wp
set A0 A5 1
set block [A0]
ADD [A5]
ANDI 128
XORI 0
BW1 plain
say "*"
plain:
CALL indent
CALL listhead
page A4
ADD [A5]
ANDI 127
ADD A5
ST eo
ADD block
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
    yield (
        "kindof",
        """page wp
set A1 A5 1
ADD [A1]
ADDI lo(tab)
TABLE
ST B0
RET
tab:
.byte """
        + ",".join(map(str, kinds)),
    )
    heads = [f"lo(listhead_h{HEADS.index(HEAD.get(s, ''))})" for s in STATEMENTS]
    yield (
        "listhead",
        "ADD block\nDISPATCH page(listhead)\n.byte "
        + ",".join(heads)
        + "\n"
        + "".join(
            f"h{i}:\n" + (f'say "{text}"\n' if text else "") + "RET\n"
            for i, text in enumerate(HEADS)
        ),
    )
    yield "d_none", "go newline"
    yield "d_expr", "go unparse"
    yield "d_test", "inc A0 4\ngo unparse"
    yield "d_var", "CALL nameat\ngo newline"
    yield "d_named", "CALL nameat\ngo unparse_rest"
    for name, text in {
        "let": " = ",
        "leta": "[",
        "addto": " += ",
        "subto": " -= ",
        "multo": " *= ",
        "divto": " /= ",
    }.items():
        yield "d_" + name, f'CALL nameat\nsay "{text}"\ngo unparse'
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
set B0 [A0]
set B1
ne B0 0 small
set B1 1
small:
CALL plainnumber
say "]"
go newline""",
    )
    yield (
        "d_pages",
        """CALL nameat
say "["
inc A0
set B1 [A0]
set B0
CALL plainnumber
say "]"
go newline""",
    )
    yield (
        "d_table",
        """CALL nameat
say " = "
inc A0
set argo [A0]
set A2 A0 argo
inc A2
set argp A2
set argc
loop:
page A4
set A2 argp
ge A2 eo value
ne [A2] argc value
inc A2
set B9 [A2]
inc A2
set argp A2
set argc argc B9
CALL inquotes_chars
JMP next
value:
inc argc
inc A0
set B0 [A0]
set B1
CALL plainnumber
next:
eq argc argo done
CALL comma
JMP loop
done:
go newline""",
    )
    yield (
        "d_carried",
        """CALL nameat
say " = "
CALL nameat
CALL comma
CALL nameat
go newline""",
    )
    yield (
        "d_exact",
        """CALL nameat
say " = "
set A0 A0 9
set A1 8
set B8
loop:
dec A0
page A4
ADD.H [A0]
ST B0
CALL figure
page A4
ADD.L [A0]
ST B0
dec A1
ne A1 0 more
set B8 1
more:
CALL figure
ne A1 0 loop
go newline""",
    )
    # A digit, unless only zeros came before it.
    yield (
        "figure",
        """ne B8 0 show
eq B0 0 done
set B8 1
show:
set B0 B0 48
CALL char
done:
RET""",
    )
    yield "comma", 'say ", "\nRET'
    yield "plainnumber", "set width\nCALL decimal\npage A4\nRET"
    yield (
        "d_call",
        """CALL nameat
say "("
inc A0
set argo [A0]
eq argo 0 close
CALL unparse_flat
close:
say ")"
go newline""",
    )
    yield (
        "d_proc",
        f"""CALL nameat
inc A0 5
set argo [A0]
eq argo 0 done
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
dec argo
eq argo 0 close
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
set B0 [A0]
set B1
CALL plainnumber
JMP operator
variable:
dec A0
CALL nameat
operator:
page A4
inc A0
ADD [A0]
ANDI 31
ST B8
lt [A0] 32 plain
ge B8 {len(SIGNED)} plain
set B8 B8 {FIRST_SIGNED}
plain:
eq B8 !eol done
set argp B8
CALL symbol
eq argp !rp operator
eq argp !rb operator
eq argp !close operator
JMP operand
special:
CALL specials
eq B8 0 operand
JMP operator
done:
RET""",
    )
    groups = [
        ("lit8", "inc A0\nset B0 [A0]\nset B1\nJMP figures"),
        (
            "lit16",
            "inc A0\nset B0 [A0]\ninc A0\nset B1 [A0]\nfigures:\nCALL plainnumber\nJMP whole",
        ),
        ("paren", 'say "("\nJMP more'),
        ("open", "JMP more"),
        ("neg", 'say "-"\nJMP more'),
        ("not", 'say "NOT "\nJMP more'),
        ("item", 'CALL nameat\nsay "["\nJMP more'),
        ("random", 'say "RANDOM("\nJMP more'),
        ("abs", 'say "ABS("\nJMP more'),
        ("int", 'say "INTEGER("\nJMP more'),
        ("number", 'say "NUMBER("\nJMP more'),
        ("text", "CALL inquotes\nJMP whole"),
    ]
    same = {"witem": "item", "slice": "item", "same": "item", "signed": "open"}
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
    symbols = [SYMBOL[o] for o in OPERATOR]
    distinct = sorted(set(symbols))
    yield (
        "symbol",
        "ADD B8\nDISPATCH page(symbol)\n.byte "
        + ",".join(f"lo(symbol_y{distinct.index(t)})" for t in symbols)
        + "\n"
        + "".join(
            f"y{i}:\n" + (f'say "{t}"\n' if t else "") + "RET\n"
            for i, t in enumerate(distinct)
        ),
    )
    # The name of the variable in the next byte. SWEEP only marks it.
    yield (
        "nameat",
        f"""page A4
inc A0
ADD [A0]
ANDI 63
ST B9
eq mute 0 show
page 1
set A1 B9 {MARKED}
set [A1] 1
page A4
RET
show:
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


HEADS = sorted(set(HEAD.values()) | {""})
