"""The translator. It turns one typed line into its stored form.

A6 reads contacts in page zero. A7 writes the line at 1:80. A3 is a stack at the
start of page zero. When an operator binds tighter than the one before it, an
"open" mark goes in front of its left operand. LIST leaves the mark out.
"""

from .codes import BINARY, CLASS, MARKS, STATEMENTS

WORD, BYTE, ARRAY, TABLE, PROC, DECIMAL, WORDS = range(1, 8)
GROUP, SOFT, HARD, ITEM, SLICE = range(1, 6)
OPENING = CLASS["eol"] + len(MARKS)

SHAPES = {
    "holes": "else break continue return end",
    "test": "if while until",
    "nothing": "repeat",
    "amount": "wait",
    "place": "at",
    "input": "input",
    "device": "key poll",
    "listed": "print write put",
    "loop": "for",
    "words": "word",
    "bytes": "byte",
    "data": "table",
    "define": "proc",
    "exact": "dec",
    "exactly": "dprint",
    "carried": "bcdadd bcdsub",
}


def gates():
    shape = {s: n for n, names in SHAPES.items() for s in names.split()}
    return [shape.get(s, "wrong") for s in STATEMENTS]


def routines():
    yield (
        "emit",
        """ST BD
page 1
set [A7] BD
inc A7
eq A7 250 full
RET
full:
fail 2""",
    )
    yield (
        "translate",
        """set fresh
CALL statement
ne err 0 undo
ne tok @eol bad
set len A7 128
page 1
set A1 128
set [A1] len
RET
bad:
set err 1
undo:
ne fresh 2 cut
CALL sweep
RET
cut:
set nend nsave
page 2
set A1 nend
set [A1]
RET""",
    )
    shapes = gates()
    yield (
        "statement",
        """lt tok 128 name
set block tok 128
page 1
set A1 129
set [A1] block
CALL advance
ADD block
DISPATCH page(shapes)
.byte """
        + ",".join(f"lo(shapes_{s})" for s in shapes)
        + """
name:
eq tok @call named
go assign
named:
go invoke""",
    )
    yield (
        "shapes",
        "wrong:\nfail 1\n" + "".join(f"{s}:\ngo t_{s}\n" for s in SHAPES),
    )
    yield "t_nothing", "RET"
    yield (
        "t_holes",
        """ne block %else plain
eq tok @if_ chain
plain:
emit 0 0
RET
chain:
page 1
set A1 129
set [A1] %elif
CALL advance
emit 0 0 1 %if
go t_test""",
    )
    yield "t_test", "try expression\nemit !eol 0 0\nRET"
    yield "t_amount", "try expression\nemit !eol\nRET"
    yield (
        "t_place",
        """try expression
ne tok @comma bad
emit !comma
CALL advance
go t_amount
bad:
fail 1""",
    )
    yield (
        "scalar",
        """set newkind 1
try name
ge kind 3 bad
RET
bad:
fail 7""",
    )
    yield "t_device", "try scalar\nemit lv\nRET"
    # A number for a variable, or text for name[from : count].
    yield (
        "t_input",
        f"""set newkind 1
try name
eq kind {ARRAY} text
ge kind 3 bad
emit lv
RET
text:
page 1
set A1 129
set [A1] %ask
set A6 origin
CALL peek
set items A7
set sliced
try expression
ne sliced A7 odd
emit !eol
RET
odd:
fail 1
bad:
fail 7""",
    )
    yield (
        "t_loop",
        """try scalar
set argc lv
emit lv
ne tok @eq bad
emit !assign
CALL advance
try expression
ne tok @until_ bad
emit !to
CALL advance
try expression
emit !eol argc 0 0 0 0
RET
bad:
fail 1""",
    )
    yield (
        "t_listed",
        """ne tok @eol each
emit #text 0 !eol
RET
each:
set items A7
set sliced
eq tok @quote chars
try expression
eq sliced 0 whole
ne sliced A7 bad
whole:
ne tok @colon after
emit !colon
CALL advance
try expression
JMP after
chars:
CALL t_text
ne err 0 out
after:
ne tok @comma done
emit !comma
CALL advance
JMP each
done:
emit !eol
out:
RET
bad:
fail 1""",
    )
    # Text in quotes, with its length in front.
    yield (
        "t_text",
        """emit #text 0
set argo A7 255
CALL quotation
ne err 0 out
page 1
set A1 argo
set BF A1 1
ADD A7
SUB BF
ST [A1]
out:
RET""",
    )
    # name[index] = "text" stores the text from that element on.
    yield (
        "t_copy",
        """ne argc !assign bad
CALL t_text
ne err 0 out
ne tok @eol bad
emit !eol
out:
RET
bad:
fail 1""",
    )
    # Characters inside quotes, starting at the opening one.
    yield (
        "quotation",
        """loop:
inc A6
page 0
set BC [A6]
eq BC 151 done
eq BC 81 bad
CALL glyphs_get
CALL emit
eq err 0 loop
RET
done:
CALL advance
RET
bad:
fail 1""",
    )
    # Declarations. A new name takes the kind, an old one must have it.
    yield (
        "setkind",
        f"""ne made 0 put
eq kind want fine
fail 12
put:
page 2
set A1 nrec
ADD want
ST.H [A1]
set kind want
set lv slot 128
eq kind {BYTE} narrow
ne kind {WORDS} fine
narrow:
set lv slot 192
fine:
RET""",
    )
    yield "t_words", f"set want {WORD}\ngo declare"
    yield "t_bytes", f"set want {BYTE}\ngo declare"
    yield (
        "declare",
        f"""set newkind {WORD}
try name
eq tok @lbracket array
try setkind
emit lv
eq tok @eol done
ne tok @eq bad
CALL advance
go t_amount
array:
CALL advance
set items want
set want {ARRAY}
eq items {BYTE} known
set want {WORDS}
known:
try setkind
try number
page 1
set A1 129
set [A1] %array
eq items {BYTE} bytes
set [A1] %warray
ne B1 0 range
eq B0 0 range
ge B0 128 range
JMP fits
bytes:
eq B1 0 small
ne B0 0 range
eq B1 1 fits
ge B1 14 range
set [A1] %pages
set B0 B1
JMP fits
small:
eq B0 0 range
fits:
ne tok @rb bad
CALL advance
emit lv B0
done:
RET
range:
fail 3
bad:
fail 1""",
    )
    yield (
        "t_data",
        f"""set newkind {TABLE}
set want {TABLE}
try name
try setkind
ne tok @eq bad
emit lv 0
set argo A7
set A3
loop:
CALL advance
eq tok @quote text
try number
ne B1 0 range
emit B0
JMP next
text:
CALL textdata
ne err 0 out
next:
eq tok @comma loop
page 1
set A1 argo 255
set BF argo
ADD A7
SUB BF
ST [A1]
set A1
strings:
eq A1 A3 out
page 0
set B8 [A1]
CALL emit8
inc A1
JMP strings
out:
RET
range:
fail 3
bad:
fail 1""",
    )
    # Up to 16 digits, two to a byte with the lowest first.
    yield (
        "t_exact",
        f"""set newkind {DECIMAL}
set want {DECIMAL}
try name
try setkind
emit lv
set argo
set argp
eq tok @eol ready
ne tok @eq bad
CALL advance
ge tok 10 bad
set argo A6
scan:
CALL advance
lt tok 10 scan
set argp A6
ready:
set argc 8
pairs:
CALL digit
set block2 B9
CALL digit
set B8 B9 B9
set B8 B8 B8
set B8 B8 B8
set B8 B8 B8
set block2 block2 B8
emit block2
dec argc
ne argc 0 pairs
ne argo argp bad
RET
bad:
fail 1""",
    )
    # The digit before argp, or 0 past the first.
    yield (
        "digit",
        """set B9
eq argo argp none
dec argp
page 0
set A2 argp
set B9 [A2]
none:
RET""",
    )
    yield (
        "t_exactly",
        f"""set newkind {DECIMAL}
try name
ne kind {DECIMAL} wrong
emit lv
RET
wrong:
fail 7""",
    )
    yield (
        "t_carried",
        f"""set newkind {DECIMAL}
set want {DECIMAL}
try name
try setkind
emit lv
eq tok @comma both
ne tok @eq bad
both:
CALL advance
try t_exactly
ne tok @comma bad
CALL advance
go t_exactly
bad:
fail 1""",
    )
    # The place and length of each string follow the data, for LIST.
    yield "emit8", "emit B8\nRET"
    yield (
        "textdata",
        """ge A3 23 deep
set BF argo
ADD A7
SUB BF
ST B8
page 0
set [A3] B8
inc A3
CALL quotation
ne err 0 out
page 0
set A1 A3 255
set BF argo
ADD A7
SUB BF
SUB [A1]
ST B8
set [A3] B8
inc A3
out:
RET
deep:
fail 8""",
    )
    yield (
        "t_define",
        f"""set newkind {PROC}
set want {PROC}
try name
try setkind
emit lv 0 0 0 0 0
set argo A7 255
set argc
ne tok @lparen done
CALL advance
eq tok @rp close
loop:
set newkind {WORD}
set want {WORD}
try name
ne tok @colon typed
CALL advance
eq tok @word_ skip
ne tok @byte_ bad
set want {BYTE}
skip:
CALL advance
typed:
try setkind
emit lv
inc argc
ne tok @comma ended
CALL advance
JMP loop
ended:
ne tok @rp bad
close:
CALL advance
page 1
set A1 argo
set [A1] argc
done:
RET
bad:
fail 1""",
    )
    yield (
        "invoke",
        f"""CALL advance
set newkind {PROC}
try name
go callee""",
    )
    yield (
        "callee",
        f"""ne kind {PROC} wrong
page 1
set A1 129
set [A1] %call
emit lv 0
set argo A7 255
set argc
ne tok @lparen done
CALL advance
eq tok @rp close
loop:
try expression
inc argc
ne tok @comma ended
emit !comma
CALL advance
JMP loop
ended:
ne tok @rp bad
emit !eol
close:
CALL advance
page 1
set A1 argo
set [A1] argc
done:
RET
wrong:
fail 7
bad:
fail 1""",
    )
    yield (
        "assign",
        f"""set newkind {WORD}
try name
eq kind {PROC} call
eq tok @lbracket item
ge kind {ARRAY} wrong
set argc lv
set block %let
eq tok @eq value
set block %addto
eq tok @add twice
set block %subto
eq tok @sub twice
set block %multo
eq tok @mul twice
set block %divto
ne tok @div bad
twice:
CALL advance
ne tok @eq bad
value:
CALL advance
page 1
set A1 129
set [A1] block
emit argc
go t_amount
call:
go callee
item:
go assignitem
wrong:
fail 7
bad:
fail 1""",
    )
    yield (
        "assignitem",
        f"""eq kind {ARRAY} fine
ne kind {WORDS} wrong
fine:
page 1
set A1 129
set [A1] %leta
emit lv
CALL advance
try expression
ne tok @rb bad
emit !rb
CALL advance
set argc !assign
eq tok @eq value
set argc !addeq
eq tok @add twice
set argc !subeq
eq tok @sub twice
set argc !muleq
eq tok @mul twice
set argc !diveq
ne tok @div bad
twice:
CALL advance
ne tok @eq bad
value:
emit argc
CALL advance
eq tok @quote chars
go t_amount
chars:
go t_copy
wrong:
fail 7
bad:
fail 1""",
    )
    # Names. A record is [kind and length, contacts].
    yield (
        "name",
        """lt tok 10 bad
ge tok 36 bad
set origin A6
set len
scan:
inc len
CALL advance
lt tok 36 scan
ge len 13 long
set slot
set made
page 2
set A1 32
walk:
eq [A1] 0 new
set B6 [A1]
ADD.L [A1]
ST B6
ne B6 len skip
set A2 A1
set B7 B6
set A4 origin
each:
inc A2
page 0
set B8 [A4]
inc A4
page 2
ne [A2] B8 skip
dec B7
ne B7 0 each
ADD.H [A1]
ST kind
go named
skip:
set A1 A1 B6
inc A1
inc slot
JMP walk
new:
go newname
long:
fail 12
bad:
fail 1""",
    )
    yield (
        "newname",
        f"""set made 1
set kind newkind
ne tok @lparen given
set kind {PROC}
given:
set B9 nend len
lt B9 nend full
ge B9 254 full
set A1 32
set slot
hole:
eq [A1] 0 append
eq [A1] 128 reuse
ADD.L [A1]
ADD A1
ADDK 1
ST A1
inc slot
JMP hole
append:
ge slot 64 full
eq fresh 2 write
set fresh 1
JMP write
reuse:
set fresh 2
write:
go newrecord
full:
fail 13""",
    )
    # Move the later names up by len, unless this one is the last.
    yield (
        "newrecord",
        """set A2 nend len
eq [A1] 0 append
set A5 A1
set A1 nend
up:
set [A2] [A1]
eq A1 A5 moved
dec A1
dec A2
JMP up
moved:
set nend nend len
JMP put
append:
inc A2
set [A2]
set nend A2
put:
ADD len
ST [A1]
ADD kind
ST.H [A1]
set A2 A1
set A4 origin
set B7 len
copy:
inc A2
page 0
set B8 [A4]
inc A4
page 2
set [A2] B8
dec B7
ne B7 0 copy
go named""",
    )
    yield (
        "named",
        f"""set nrec A1
set lv slot 128
eq kind {BYTE} narrow
ne kind {WORDS} done
narrow:
set lv slot 192
done:
RET""",
    )
    # An operand has been wanted since opos. prec is the strength of the last
    # operator, or 8 at the start of a group.
    yield (
        "expression",
        """set A3
set depth
set prec 8
go wanted""",
    )
    yield (
        "wanted",
        f"""set opos A7
set unary
again:
lt tok 10 figures
lt tok 36 letters
eq tok @lparen group
eq tok @sub minus
eq tok @not invert
eq tok @random chance
fail 1
letters:
go variable
figures:
go literal
minus:
emit #neg
JMP one
invert:
emit #not
one:
set unary 1
CALL advance
JMP again
chance:
emit #random
CALL advance
ne tok @lparen bad
JMP hard
group:
emit #paren
ne unary 0 hard
set B9 {SOFT}
eq prec 8 open
CALL mark
set B9 {SOFT}
JMP open
hard:
set B9 {HARD}
open:
go enclose
bad:
fail 1""",
    )
    yield (
        "literal",
        """try number
ne B1 0 wide
lt B0 96 low
emit #lit8
low:
emit B0
go operator
wide:
emit #lit16 B0 B1
go operator""",
    )
    # Tell the evaluator that a group follows the operator before opos.
    yield (
        "mark",
        """page 1
set A1 opos 255
ge [A1] 32 done
set [A1] [A1] 32
done:
RET""",
    )
    yield (
        "enclose",
        f"""set kind B9
CALL advance
lt kind {HARD} soft
inc depth
ge depth 5 deep
soft:
CALL pushgroup
ne err 0 out
set prec 8
go wanted
deep:
fail 8
out:
RET""",
    )
    yield (
        "pushgroup",
        """ge A3 22 deep
page 0
set [A3] opos
inc A3
set [A3] prec
inc A3
set [A3] kind
inc A3
RET
deep:
fail 8""",
    )
    yield (
        "popgroup",
        f"""page 0
dec A3
set kind [A3]
dec A3
set prec [A3]
dec A3
set opos [A3]
lt kind {HARD} soft
dec depth
soft:
RET""",
    )
    yield (
        "operator",
        f"""CALL strength
eq B9 0 ended
set block2 B9
loop:
page 0
eq A3 0 level
set A1 A3 255
ne [A1] {GROUP} level
dec A1
lt [A1] block2 level
emit !close
CALL popgroup
JMP loop
level:
ge prec block2 follow
page 1
CALL putopen
CALL mark
set kind {GROUP}
CALL pushgroup
ne err 0 out
follow:
set prec block2
ADD tok
ADDI 192
CALL emit
CALL advance
go wanted
ended:
go close
out:
RET""",
    )
    yield (
        "putopen",
        """set A1 A7
page 1
up:
eq A1 opos put
set A2 A1
dec A1
set [A2] [A1]
JMP up
put:
set [A1] #open
inc A7
RET""",
    )
    yield (
        "close",
        f"""loop:
eq A3 0 done
page 0
set A1 A3 255
set B9 [A1]
ne B9 {GROUP} outer
emit !close
CALL popgroup
JMP loop
done:
RET
outer:
ge B9 {ITEM} bracket
ne tok @rp bad
emit !rp
JMP leave
bracket:
eq tok @colon slice
ne tok @rb bad
emit !rb
eq B9 {ITEM} leave
set sliced A7
leave:
CALL popgroup
CALL advance
go operator
slice:
go slices
bad:
fail 1""",
    )
    yield (
        "slices",
        f"""ne B9 {ITEM} bad
page 0
dec A1 2
set A2 [A1]
ne A2 items bad
page 1
ne [A2] #item bad
set [A2] #slice
page 0
inc A1 2
set [A1] {SLICE}
emit !colon
CALL advance
set prec 8
go wanted
bad:
fail 1""",
    )
    yield (
        "strength",
        f"""set B9
lt tok {OPENING} none
ge tok {OPENING + len(BINARY)} none
ADD tok
ADDI (lo(tab) - {OPENING}) & $FF
TABLE
ST B9
none:
RET
tab:
.byte """
        + ",".join(map(str, BINARY.values())),
    )
    yield (
        "variable",
        f"""set newkind {WORD}
try name
lt kind {ARRAY} single
eq kind {WORDS} wide
ge kind {PROC} wrong
set B9 #item
JMP element
wide:
set B9 #witem
element:
ne tok @lbracket bad
emit B9 lv
set B9 {ITEM}
go enclose
single:
ADD slot
ADDI 128
CALL emit
go operator
wrong:
fail 7
bad:
fail 1""",
    )
