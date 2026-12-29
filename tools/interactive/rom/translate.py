"""The translator. It turns one typed line into its stored form.

A6 reads contacts in page zero. A7 writes the line at 1:80. A3 is a stack at the
start of page zero. When an operator binds tighter than the one before it, an
"open" mark goes in front of its left operand. LIST leaves the mark out.
"""

from .codes import (
    BINARY,
    CLASS,
    FIRST_SIGNED,
    MARKS,
    OPERAND,
    OPERATOR,
    SIGNED,
    SIGNED_DIVEQ,
    SIGNED_LOOP,
    STATEMENTS,
)

# What a name on tape may take.
NAME = 16
WORD, BYTE, INTEGER, FRACTION, WORDS, ARRAY, INTEGERS, FRACTIONS, TABLE, PROC = range(
    1, 11
)
# From ABS on a group has a sign of its own, and from FIRST on it may also be
# fractional on its own. FIRST and SECOND wait for a comma and what follows it, and
# PAIR for the second part of a comparison.
GROUP, SOFT, HARD, ABS, FIRST, SECOND, FUNC, ITEM, SLICE, PAIR = range(1, 11)
REAL = 32  # marks a fractional expression
START = 9  # as prec, no operator yet
OPENING = CLASS["eol"] + len(MARKS)

SHAPES = {
    "holes": "else break continue return end",
    "test": "if while until",
    "nothing": "repeat rewind",
    "tape": "save load verify",
    "amount": "wait output",
    "place": "at",
    "input": "input",
    "device": "key poll",
    "listed": "print write put",
    "loop": "for",
    "values": "word byte integer fraction",
    "data": "table",
    "define": "proc",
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
ge A7 250 full
RET
full:
fail 2""",
    )
    yield (
        "translate",
        """CALL statement
give @eol expect
set len A7 128
page 1
set A1 128
set [A1] len
RET""",
    )
    # These get their operand in ACC. Error 1 unless this token is the next one.
    yield (
        "expect",
        """ST BF
ne BF tok bad
RET
bad:
fail 1""",
    )
    yield "consume", "CALL expect\ngo advance"
    # Write an operator and go past its token.
    yield "passing", "CALL emit\ngo advance"
    # Another code for the statement
    yield "restate", "ST BF\npage 1\nset A1 129\nset [A1] BF\nRET"
    shapes = gates()
    yield (
        "statement",
        """set signs
set inexact
set items
lt tok 128 name
set block tok 128
give block restate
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
give %elif restate
CALL advance
emit 0 0 1 %if
go t_test""",
    )
    yield "t_test", "CALL expression\nemit !eol 0 0\nRET"
    yield "t_amount", "CALL wholly\nemit !eol\nRET"
    # An expression that must not be a fraction.
    yield (
        "wholly",
        """CALL expression
ne inexact 0 wrong
RET
wrong:
fail 7""",
    )
    # An expression whose value goes to a fraction is one itself.
    yield (
        "fvalue",
        f"""set inexact {REAL}
CALL expression_forced
emit !eol
RET""",
    )
    yield (
        "t_place",
        """CALL expression
give @comma expect
give !comma passing
go t_amount""",
    )
    yield (
        "scalar",
        """give 1 used
ge kind 3 bad
RET
bad:
fail 7""",
    )
    yield "t_device", "CALL scalar\nemit lv\nRET"
    # A number for a variable, or text for name[from : count].
    yield (
        "t_input",
        f"""give 1 used
eq kind {ARRAY} text
eq kind {FRACTION} part
ge kind 3 bad
emit lv
eq signs 0 plain
give %inputs restate
plain:
RET
text:
give %ask restate
go partof
part:
give %finput restate
emit lv
RET
bad:
fail 7""",
    )
    # name[from : count] at origin, up to the end of the line.
    yield (
        "partof",
        """set A6 origin
CALL peek
set items A7
set sliced
CALL expression
ne sliced A7 odd
emit !eol
RET
odd:
fail 1""",
    )
    # A name in quotes. Without a part of an array the statement is about the
    # whole program. It is a command, which runs at once.
    yield (
        "t_tape",
        f"""set argo A7 1
ne tok @quote unnamed
CALL t_text
page 1
set A1 argo
ge [A1] {NAME + 1} long
eq tok @comma part
JMP program
unnamed:
emit #text 0
program:
ne target 0 stored
ne target2 0 stored
set immediate 1
emit !eol 2 %stop
out:
RET
part:
eq block %verify odd
give !comma passing
give 1 used
ne kind {ARRAY} wrong
go partof
wrong:
fail 7
stored:
fail 6
long:
fail 3
odd:
fail 1""",
    )
    yield (
        "t_loop",
        f"""CALL scalar
set argc lv
emit lv
give @eq expect
set argp !assign
eq signs 0 plain
set argp {SIGNED_LOOP}
plain:
emit argp
CALL advance
CALL wholly
give @until_ expect
give !to passing
CALL wholly
emit !eol argc 0 0 0 0
RET""",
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
CALL expression
eq sliced 0 whole
ne sliced A7 bad
whole:
eq block %put after
CALL presign
ne tok @colon after
give !colon passing
CALL expression
JMP after
chars:
CALL t_text
after:
ne tok @comma done
give !comma passing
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
give @eol expect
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
JMP loop
done:
CALL advance
RET
bad:
fail 1""",
    )
    # Declarations. A new name takes the kind, an old one must have it.
    yield (
        "setkind",
        """ne made 0 put
eq kind want fine
fail 12
put:
page 2
set A1 nrec
ADD want
ST.H [A1]
set kind want
go named_place
fine:
RET""",
    )
    yield (
        "t_values",
        f"""set want block {(WORD - STATEMENTS.index("word")) & 255}
give {WORD} name
eq tok @lbracket array
CALL setkind
emit lv
eq want {FRACTION} part
eq tok @eol done
give @eq consume
go t_amount
part:
eq tok @eol none
give @eq expect
give !assign passing
go fvalue
none:
emit !eol
RET
array:
CALL advance
inc want {WORDS - WORD}
CALL setkind
CALL number
page 1
set A1 129
set [A1] want {(STATEMENTS.index("warray") - WORDS) & 255}
eq want {ARRAY} bytes
ne B1 0 range
ge B0 128 range
ne want {FRACTIONS} some
ge B0 51 range
JMP some
bytes:
eq B1 0 some
ne B0 0 range
eq B1 1 fits
ge B1 14 range
set [A1] %pages
set B0 B1
some:
eq B0 0 range
fits:
give @rb consume
emit lv B0
done:
RET
range:
fail 3""",
    )
    yield (
        "t_data",
        f"""set want {TABLE}
give {TABLE} name
CALL setkind
give @eq expect
emit lv 0
set argo A7
set A3
loop:
CALL advance
eq tok @quote text
CALL number
ne B1 0 range
emit B0
JMP next
text:
CALL textdata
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
fail 3""",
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
        f"""set want {PROC}
give {PROC} name
CALL setkind
emit lv 0 0 0 0 0
set argc
ne tok @lparen done
CALL advance
eq tok @rp close
loop:
set want {WORD}
give {WORD} name
ne tok @colon typed
CALL advance
eq tok @word_ skip
set want {INTEGER}
eq tok @integer_ skip
give @byte_ expect
set want {BYTE}
skip:
CALL advance
typed:
CALL setkind
emit lv
inc argc
ne tok @comma ended
CALL advance
JMP loop
ended:
give @rp expect
close:
CALL advance
page 1
set A1 135
set [A1] argc
done:
RET""",
    )
    yield (
        "invoke",
        f"""CALL advance
give {PROC} name
go callee""",
    )
    yield (
        "callee",
        f"""ne kind {PROC} wrong
give %call restate
emit lv 0
set argc
ne tok @lparen done
CALL advance
eq tok @rp close
loop:
CALL wholly
inc argc
ne tok @comma ended
give !comma passing
JMP loop
ended:
give @rp expect
emit !eol
close:
CALL advance
page 1
set A1 131
set [A1] argc
done:
RET
wrong:
fail 7""",
    )
    yield (
        "assign",
        f"""give {WORD} used
set argp signs inexact
eq kind {PROC} call
eq tok @lbracket item
eq kind {FRACTION} part
ge kind {WORDS} wrong
set argc lv
CALL storing
give B9 restate
set argo A1
emit argc
go t_value
call:
go callee
item:
go assignitem
part:
give %flet restate
emit lv
go changes
wrong:
fail 7""",
    )
    # The = or += and so on before a value. B9 is 1 for = and 2 to 5 for the others, as in
    # the codes from LET on.
    yield (
        "storing",
        f"""set B9 1
eq tok @eq equals
set B9 5
eq tok @div twice
set B9 tok {(2 - CLASS["add"]) & 255}
lt B9 2 bad
ge B9 5 bad
twice:
CALL advance
equals:
give @eq consume
RET
bad:
fail 1""",
    )
    # A division has a sign if its target or its value has one.
    yield (
        "t_value",
        f"""CALL wholly
emit !eol
ne signs 0 yes
eq argp 0 done
yes:
page 1
set A1 argo
eq [A1] %divto whole
ne [A1] !diveq done
set [A1] {SIGNED_DIVEQ}
RET
whole:
set [A1] %sdivto
done:
RET""",
    )
    # name[from : count] = number
    yield (
        "t_tell",
        f"""ne argc {ARRAY} wrong
give !colon passing
CALL expression
give @rb expect
give !rb passing
give @eq expect
emit !assign
give %tell restate
CALL advance
set items A7
CALL expression
CALL presign
emit !eol
RET
wrong:
fail 7""",
    )
    # Tell print that the value may be negative.
    yield (
        "presign",
        """eq signs 0 none
ne inexact 0 none
set opos items
set B9 #signed
go putin
none:
RET""",
    )
    yield (
        "assignitem",
        f"""set argc kind
give %leta restate
eq kind {ARRAY} fine
eq kind {WORDS} fine
ne kind {FRACTIONS} wrong
set [A1] %fleta
fine:
emit lv
CALL advance
CALL expression
eq tok @colon part
give @rb expect
give !rb passing
go changes
part:
go t_tell
wrong:
fail 7""",
    )
    # The rest of a statement that stores a value, from the = or += on.
    yield (
        "changes",
        f"""CALL storing
set argc !assign
eq B9 1 plain
set argc B9 {OPERATOR["addeq"] - STATEMENTS.index("addto")}
plain:
set argo A7
emit argc
eq argp {REAL} part
eq tok @quote chars
go t_value
chars:
go t_copy
part:
go fvalue""",
    )
    # Names. A record is [kind and length, contacts]. ACC has the kind of a new one.
    yield (
        "name",
        """ST newkind
lt tok 10 bad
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
place:
set lv slot 128
eq kind {BYTE} narrow
eq kind {INTEGERS} narrow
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
        f"""set inexact
forced:
set A3
set depth
set signs
set begun A7
set prec {START}
go wanted""",
    )
    # The name of a variable. An integer counts as a word and sets signs.
    yield (
        "used",
        f"""CALL name
eq kind {INTEGER} single
eq kind {FRACTION} part
eq kind {FRACTIONS} part
ne kind {INTEGERS} done
set kind {WORDS}
JMP mark
part:
set inexact {REAL}
RET
single:
set kind {WORD}
mark:
set signs 16
done:
RET""",
    )
    yield (
        "wanted",
        f"""set opos A7
set unary
again:
lt tok 10 figures
eq tok @point figures
lt tok 36 letters
eq tok @lparen group
eq tok @sub minus
eq tok @not invert
go functions
letters:
go variable
figures:
go literal
minus:
set signs 16
emit #neg
JMP one
invert:
emit #not
one:
set unary 1
CALL advance
JMP again
group:
emit #paren
ne unary 0 hard
set B9 {SOFT}
eq prec {START} open
CALL mark
set B9 {SOFT}
JMP open
hard:
set B9 {HARD}
open:
go enclose""",
    )
    yield (
        "functions",
        f"""set B9 {FUNC}
set B8 #int
eq tok @integer_ either
lt tok @sqrt bad
ge tok @bad bad
set B8 tok {(OPERAND["sqrt"] - CLASS["sqrt"]) & 255}
eq tok @device first
ge tok @random found
set B9 {ABS}
eq tok @abs either
set B9 {SOFT}
set inexact {REAL}
either:
set signs 16
JMP found
first:
set B9 {FIRST}
found:
emit B8
CALL advance
give @lparen expect
go enclose
bad:
fail 1""",
    )
    yield (
        "literal",
        f"""set B7 A6
scan:
CALL advance
lt tok 10 scan
eq tok @point part
eq tok {CLASS["E"]} part
set A6 B7
CALL peek
CALL number
ne B1 0 wide
lt B0 96 low
emit #lit8
low:
emit B0
go operator
wide:
emit #lit16 B0 B1
go operator
part:
set A6 B7
CALL peek
emit #real
set B7 A7
emit 0 0 0 0 0
ADD B7
ADDK 4
CALL fr_start
more:
page 1
set B9 tok
CALL fr_take
XORI 0
BNW1 ended
CALL advance
JMP more
ended:
page 1
set A1 B7
CALL fr_close
XORI 0
BNW1 range
set inexact {REAL}
go operator
range:
fail 3""",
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
lt kind {ABS} same
CALL scope
same:
set prec {START}
go wanted
deep:
fail 8
out:
RET""",
    )
    yield "scope", "set signs\nset inexact\nset begun A7\nRET"
    yield (
        "pushgroup",
        f"""ge A3 21 deep
page 0
lt kind {ABS} light
set [A3] begun
inc A3
light:
set [A3] opos
inc A3
set [A3] prec signs inexact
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
ADD.L [A3]
ST prec
lt kind {ABS} keep
ADD [A3]
ANDI 16
ST signs
ne kind {ABS} apart
ne inexact 0 keep
apart:
ADD [A3]
ANDI {REAL}
ST inexact
keep:
dec A3
set opos [A3]
lt kind {ABS} light
dec A3
set begun [A3]
light:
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
ADD.L [A1]
ST B9
lt B9 block2 level
emit !close
CALL popgroup
JMP loop
level:
ge prec block2 follow
set B9 #open
CALL putin
CALL mark
set kind {GROUP}
CALL pushgroup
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
    # Insert B9 at opos.
    yield (
        "putin",
        """set A1 A7
page 1
up:
eq A1 opos put
set A2 A1
dec A1
set [A2] [A1]
JMP up
put:
set [A1] B9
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
go seal
outer:
lt B9 {ABS} plain
ne B9 {ABS} ends
ne inexact 0 plain
ends:
CALL seal
page 0
set A1 A3 255
set B9 [A1]
plain:
ge B9 {ITEM} bracket
eq B9 {FIRST} part
eq B9 {SECOND} part
give @rp expect
emit !rp
JMP leave
bracket:
eq tok @colon slice
give @rb expect
eq B9 {PAIR} bad
emit !rb
eq B9 {ITEM} leave
go parted
leave:
CALL popgroup
CALL advance
go operator
slice:
go slices
part:
give @comma expect
set [A1] B9 1
emit !comma
go slices_inside
bad:
fail 1""",
    )
    # The end of an expression that has a sign or is fractional of its own. The
    # calls of its functions take up to seven of the 16 places on the stack.
    yield (
        "seal",
        """eq inexact 0 whole
ge depth 3 deep
set opos begun
set B9 #fraction
CALL putin
JMP walk
whole:
eq signs 0 out
walk:
set A1 begun
set B8
go resign
deep:
fail 8
out:
RET""",
    )
    yield (
        "slices",
        f"""ne B9 {ITEM} bad
page 0
set A1 A3 253
set A1 [A1]
CALL bare
ne [A1] #item bad
set [A1] #slice
page 0
set A1 A3 255
set [A1] {SLICE}
emit !colon
inside:
CALL scope
CALL advance
set prec {START}
go wanted
bad:
fail 1""",
    )
    # Skip the minus and NOT before an operand.
    yield (
        "bare",
        """page 1
loop:
ge [A1] #text done
inc A1
JMP loop
done:
RET""",
    )
    # After name[from : count]. It stands alone in put or number, or it is one
    # side of a comparison.
    yield (
        "parted",
        f"""CALL popgroup
CALL advance
eq A3 0 first
page 0
set A1 A3 255
ne [A1] {PAIR} first
CALL popgroup
go operator
first:
eq tok @eq pair
eq tok @ne pair
eq opos items listed
page 1
set A1 opos 255
ne [A1] #number bad
ne tok @rp bad
go operator
listed:
set sliced A7
go operator
pair:
set A1 opos
CALL bare
ne [A1] #slice bad
set [A1] #same
ADD tok
ADDI 192
CALL emit
CALL advance
eq tok @quote text
set kind {PAIR}
inc depth
CALL pushgroup
set prec {START}
go wanted
text:
CALL t_text
go operator
bad:
fail 1
out:
RET""",
    )
    # Give the operators from A1 to A7 their codes for numbers with a sign. B8
    # counts the open groups inside an index or a function, which have had
    # theirs. In a fractional expression the operators have no such codes. There
    # a mark goes in front of the operands with a sign.
    shift = SIGNED["lt"] - FIRST_SIGNED
    yield (
        "resign",
        f"""operand:
page 1
set B6 [A1]
inc A1
ge B6 128 variable
lt B6 96 after
eq B6 #lit8 one
eq B6 #fvar one
eq B6 #real five
eq B6 #lit16 two
eq B6 #text text
lt B6 #paren operand
ge B6 #item named
ge B6 #random apart
ne B8 0 apart
ne B6 #abs operand
eq inexact 0 apart
JMP operand
named:
ne B6 #witem array
set B9 [A1]
CALL marksign
array:
inc A1
apart:
ne B6 #int inside
CALL marksign_here
inside:
inc B8
JMP operand
variable:
set B9 B6
CALL marksign
JMP after
five:
inc A1 5
JMP after
text:
set A1 A1 [A1]
one:
inc A1
JMP after
two:
inc A1 2
after:
eq A1 A7 done
set B6 [A1]
inc A1
ADD B6
ANDI 31
ST B7
lt B7 4 closed
lt B7 {FIRST_SIGNED} operand
ne B8 0 operand
ne inexact 0 operand
set A2 A1 255
set [A2] B6 {shift}
JMP operand
closed:
eq B8 0 after
dec B8
JMP after
done:
RET""",
    )
    # If B9 names an integer, put the mark in front of the operand before A1.
    yield (
        "marksign",
        f"""CALL record
ADD.H [A2]
ST BF
page 1
eq BF {INTEGER} here
ne BF {INTEGERS} done
here:
eq inexact 0 done
ne B8 0 done
set opos A1 255
set B9 #signed
CALL putin
inc A1 2
done:
RET""",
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
        f"""give {WORD} used
eq kind {FRACTION} part
lt kind {WORDS} single
eq kind {WORDS} wide
set B9 #fitem
eq kind {FRACTIONS} element
ge kind {PROC} wrong
set B9 #item
JMP element
wide:
set B9 #witem
element:
give @lbracket expect
emit B9 lv
set B9 {ITEM}
go enclose
part:
emit #fvar
single:
ADD slot
ADDI 128
CALL emit
go operator
wrong:
fail 7""",
    )
