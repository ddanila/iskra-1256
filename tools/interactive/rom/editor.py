"""The prompt and the stored program.

Page 2 holds the chain of program pages, the bytes used in each and the names.
Pages 3 to 15 hold program lines. A page ends with a line of the statement
"next". Arrays take the space that the program leaves, once RUN has linked it.
"""

from .arithmetic import length
from .codes import COMMANDS, contact_classes, contact_glyphs

NEXT, FILL, NAMES = 0, 16, 32
FIRST, PAGES = 3, 16


def table(values, parts):
    """A table by contact with other code in places that no lookup reaches."""
    rows = []
    at = 0
    for first, last, code in parts:
        rows.append(".byte " + ",".join(map(str, values[at:first])))
        rows.append(code)
        rows.append(f".room {last + 1 - first - length(code)}")
        at = last + 1
    if at < 256:
        rows.append(".byte " + ",".join(map(str, values[at:])))
    return "\n".join(rows)


def raw():
    """The tables. The keyboard has no contacts from 108 to 127 and above 235."""
    get = "get:\nADD BC\nTABLE\nRET"
    yield "classes", table(contact_classes(), [(108, 127, get), (236, 255, "")])
    # These contacts have no character.
    glyphs = contact_glyphs()
    first, last, top = 75, 146, 203
    assert {*glyphs[first : last + 1], *glyphs[top:]} == {32}
    get = f"""get:
ADD BC
ADDI {256 - top}
BW2 blank
ADD BC
ADDI {256 - first}
ADDI {255 + first - last}
BW2 own
blank:
ADDI 32
RET
own:
ADD BC
TABLE
RET"""
    yield "glyphs", table(glyphs, [(first, last, get), (top, 255, "")])


def routines():
    yield "entry", "ST A0\ngo cold"
    yield "reset", "ANDI 0\ngo cold"
    yield (
        "cold",
        """CALL erase
set seed 1
set seed2
set sign
set mute
go prompt""",
    )
    yield (
        "erase",
        f"""CALL forget
page 2
set A1
clear:
set [A1]
inc A1
ne A1 0 clear
set A1 {FILL + FIRST + 1}
free:
set [A1] 255
inc A1
ne A1 {FILL + PAGES} free
set nend {NAMES}
set last {FIRST}
page {FIRST}
set A1
set [A1] 2
inc A1
set [A1]
set valid
set paused
set stepk 128
RET""",
    )
    c = COMMANDS
    yield (
        "prompt",
        f"""set err
set paper
set quoted
set immediate
set A6 128
CALL key
eq B0 {c["<RUN>"]} run
eq B0 {c["<STEP>"]} single
eq B0 {c["<CONTINUE>"]} resume
eq B0 {c["<LIST>"]} list
eq B0 {c["<ERASE>"]} new
eq B0 {c["<MEM>"]} free
loop:
eq B0 {c["<STOP>"]} again
eq B0 81 finish
eq B0 {c[" "]} space
store:
eq A6 255 long
page 0
set [A6] B0
inc A6
ne B0 151 more
ADD quoted
XORI 1
ST quoted
more:
CALL key
JMP loop
space:
eq quoted 0 more
JMP store
long:
CALL key
ne B0 81 long
set err 2
set immediate 1
go report
finish:
page 0
set [A6] 81
go entered
run:
set stepk 128
go start
single:
go stepone
resume:
set stepk 128
go proceed
list:
set mute
CALL wholelist
JMP again
new:
CALL erase
JMP again
free:
CALL memory
again:
go prompt""",
    )
    yield (
        "wholelist",
        """set from 1
set from2
set upto 255
set upto2 255
go listing""",
    )
    yield (
        "entered",
        """set nest
again:
set err
set typing 1
set A6 128
CALL peek
eq tok @eol done
CALL command
ne immediate 0 now
done:
go prompt
now:
go direct""",
    )
    # An error in a typed line ends here, however deep it was found. Take back the
    # names that the line made. Try once more if there was no space for them.
    yield (
        "rejected",
        """ne fresh 2 cut
CALL sweep
JMP undone
cut:
set nend nsave
page 2
set A1 nend
set [A1]
undone:
ne err 13 bad
ne nest 0 bad
CALL sweep
set nest 1
go entered_again
bad:
ne immediate 0 told
CALL whichline
told:
go report""",
    )
    # The scanner. A6 is at a contact in page zero.
    yield "advance", "inc A6\ngo peek"
    yield "peek", "page 0\nset BC [A6]\nset raw BC\nCALL classes_get\nST tok\nRET"
    yield (
        "number",
        """set B0
set B1
ge tok 10 bad
loop:
set B2 tok
CALL fr_ten
XORI 0
BNW1 over
CALL advance
lt tok 10 loop
RET
over:
fail 3
bad:
fail 1""",
    )
    yield (
        "command",
        f"""set target
set target2
set insert 1
set A7 130
set nsave nend
set fresh
eq raw {c["?"]} direct
eq tok @eq show
eq raw {c["<BREAK>"]} toggle
eq raw {c["<LINE>"]} range
ge tok 10 body
CALL aim
eq tok @eol remove
ne tok @add replace
CALL nextline
CALL advance
JMP body
replace:
set insert
body:
CALL translate
ne immediate 0 done
go store
done:
RET
remove:
CALL oldline
CALL cutline
RET
direct:
CALL advance
JMP now
show:
set tok @print_
now:
go immediately
toggle:
CALL advance
CALL aim
CALL oldline
page wp
ADD [A5]
XORI 128
ST [A5]
RET
range:
CALL advance
eq tok @quote file
go somelines
file:
go textfile""",
    )
    # The number of the line that a typed line is about.
    yield "aim", "CALL number\nset target B0\nset target2 B1\nRET"
    yield "nextline", "inc target\nBW2 carry\nRET\ncarry:\ninc target2\nRET"
    yield (
        "immediately",
        """set immediate 1
CALL translate
page 1
set A1 129
lt [A1] %if fine
ge [A1] %call later
fail 5
later:
ge [A1] %word bad
fine:
emit 2 %stop
RET
bad:
fail 5""",
    )
    yield (
        "somelines",
        """CALL number
set from B0
set from2 B1
set upto B0
set upto2 B1
ne tok @comma one
CALL advance
CALL number
set upto B0
set upto2 B1
one:
ne tok @eol bad
set mute
CALL listing
RET
bad:
fail 1""",
    )
    # Walk the lines. wp and A5 give the start of one, ln its number, and B9
    # is zero past the last.
    yield (
        "walk",
        f"""set wp {FIRST}
set A5
set ln 1
set ln2
go settle""",
    )
    yield (
        "settle",
        """page wp
set A1 A5 1
ne [A1] 0 here
page 2
set A1 wp
eq [A1] 0 end
set wp [A1]
set A5
go settle
here:
set B9 1
RET
end:
set B9
RET""",
    )
    yield (
        "step",
        """page wp
ADD [A5]
ANDI 127
ADD A5
ST A5
inc ln
BW2 carry
go settle
carry:
inc ln2
go settle""",
    )
    yield (
        "findline",
        """CALL walk
loop:
eq B9 0 done
ne ln target more
eq ln2 target2 done
more:
CALL step
JMP loop
done:
RET""",
    )
    yield "oldline", "CALL findline\neq B9 0 miss\nRET\nmiss:\nfail 3"
    yield (
        "whichline",
        """set ln target
set ln2 target2
ne ln 0 done
ne ln2 0 done
CALL walk
loop:
eq B9 0 done
CALL step
JMP loop
done:
RET""",
    )
    yield (
        "store",
        f"""ne target 0 numbered
ne target2 0 numbered
append:
page 2
set A1 last {FILL}
set A5 [A1]
set wp last
CALL putline
RET
numbered:
CALL findline
ne B9 0 found
ne ln target absent
eq ln2 target2 append
absent:
fail 3
found:
CALL putline
ne insert 0 done
CALL nextline
CALL oldline
CALL cutline
done:
RET""",
    )
    yield (
        "putline",
        f"""page 2
set A1 wp {FILL}
set size [A1]
ADD size
ADD len
BW2 full
ADD size
ADD len
ADDK 1
BW2 full
set A2 size 1
set A1 A2 len
page wp
up:
set [A1] [A2]
eq A2 A5 copy
dec A1
dec A2
JMP up
copy:
set A1 A5
set A2 128
set B7 len
each:
page 1
set B8 [A2]
page wp
set [A1] B8
inc A1
inc A2
dec B7
ne B7 0 each
page 2
set A1 wp {FILL}
set [A1] size len
set valid
set paused
RET
full:
go splitpage""",
    )
    yield (
        "splitpage",
        f"""CALL newpage
page 2
set A1 wp {FILL}
ne A5 [A1] middle
set wp B6
set A5
go putline
middle:
set A1 A5
set A2
copy:
page wp
set B8 [A1]
page B6
set [A2] B8
inc A1
inc A2
ne A1 size copy
set [A2] 2
inc A2
set [A2]
dec A2
page 2
set A1 B6 {FILL}
set [A1] A2
set A1 wp {FILL}
set [A1] A5
page wp
set A1 A5
set [A1] 2
inc A1
set [A1]
go putline""",
    )
    yield (
        "newpage",
        f"""page 2
set A2 {FILL + FIRST}
find:
eq [A2] 255 found
inc A2
ne A2 {FILL + PAGES} find
fail 4
found:
set [A2]
set B6 A2 {256 - FILL}
set A2 B6
set A1 wp
set [A2] [A1]
set [A1] B6
ne wp last done
set last B6
done:
page B6
set A2
set [A2] 2
inc A2
set [A2]
RET""",
    )
    yield (
        "cutline",
        f"""page 2
set A1 wp {FILL}
set size [A1]
page wp
ADD [A5]
ANDI 127
ST len
set A1 A5
set A2 A5 len
set B7 size 1
down:
set [A1] [A2]
eq A2 B7 done
inc A1
inc A2
JMP down
done:
page 2
set A1 wp {FILL}
set BF len
ADD size
SUB BF
ST [A1]
set valid
set paused
ne [A1] 0 stays
eq wp {FIRST} stays
set [A1] 255
set A2 wp
set B8 [A2]
set [A2]
set A1 {FIRST}
seek:
eq [A1] wp found
inc A1
JMP seek
found:
set [A1] B8
ne wp last stays
set last A1
stays:
RET""",
    )
    yield (
        "memory",
        f"""set B4
set B5
set A2 {FILL + FIRST}
loop:
page 2
set BF [A2]
ne BF 255 part
set BF
part:
SUBK 2
SUB BF
ADD B4
ST B4
BW2 carry
JMP next
carry:
inc B5
next:
inc A2
ne A2 {FILL + PAGES} loop
say "FREE "
set B0 B4
set B1 B5
set width
CALL decimal
say " NAMES "
set BF nend
SUBK 1
SUB BF
ST B0
set B1
CALL decimal
CALL newline
RET""",
    )
    yield (
        "report",
        """say "?"
set B0 err
set B1
set width
CALL decimal
say " "
set B0 ln
set B1 ln2
eq immediate 0 show
set B0
set B1
show:
CALL decimal
CALL newline
go prompt""",
    )
    yield "newline", "ADDI 13\nST B0\nCALL char\nADDI 10\nST B0\nCALL char\nRET"
