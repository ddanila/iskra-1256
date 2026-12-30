"""Programs and parts of arrays on cassette. docs/interactive.md has the format.

A file is a header zone and up to 14 zones of contents. The header is built and
read in the line buffer at the upper half of page zero. A zone goes straight to
its place, so a load that fails half way has changed memory.

B7:A5 is the next byte in memory and togo2:togo the number still to go. The
routines of examples/fast/lib/tape.asm take B0 to B3.
"""

import re
from pathlib import Path

from .codes import COMMANDS, STATEMENT, WORDS
from .editor import FILL, FIRST, PAGES
from .translate import BYTE, INTEGER, WORD

LIBRARY = Path("examples/fast/lib/tape.asm")
MAGIC = (70, 73, 1)
# The kind of a file that holds a program. It changes with the codes of the stored
# program, so that others are passed over. That of data is 0.
PROGRAM = 3
NAME = 16
KIND, LOW, HIGH, LAST, END, LENGTH, TEXT = 3, 4, 5, 6, 7, 8, 9
SUMS = TEXT + NAME
CHECK = SUMS + 14
HEADER = 128
SAVE, LOAD, VERIFY = range(3)
GAP, LEADER = 40, 250


def library():
    """The routines of the drive, which native programs share."""
    for name, body in re.findall(
        r"(?ms)^\.proc (\w+)\n(.*?)^\.endproc", LIBRARY.read_text()
    ):
        rows = [r for r in body.splitlines() if not re.match(r"\.\w+ ", r)]
        yield name, re.sub(r"\.(?=[a-z])", "", "\n".join(rows))


def at(field):
    return f"page 0\nset A1 {HEADER + field}\n"


def routines():
    # The statement's text is a name. Without a part of an array it is about the
    # program itself, and entire is PROGRAM.
    yield (
        "s_save",
        f"""set argc A0
set mode [A0] {256 - STATEMENT["save"]}
inc A0 2
set naming A0
set A0 A0 [A0]
inc A0
set entire {PROGRAM}
eq [A0] !eol program
set entire
inc A0
CALL region
go tape
program:
eq mode {LOAD} ready
CALL relink
ready:
go tape""",
    )
    # RUN fills addresses into the program. Fill them all, so that a saved
    # program does not depend on what it did.
    yield (
        "relink",
        """set paused
CALL link
eq err 0 done
set err
CALL drop
done:
RET""",
    )
    # name[from : count] for more than 255 elements. origin and made hold its
    # address, BB:BA the count.
    yield (
        "region",
        """CALL span
set BA BE
set BB B1
set B0 argo
set B1 argp
set B2 BA 255
set B3 BB
ne BA 0 low
dec B3
low:
CALL fn_add
set B8 B0
set B9 B1
CALL limits
set origin A5
set made B7
page A4
RET""",
    )
    yield (
        "tape",
        f"""CALL ready
ne mode {SAVE} read
CALL unprotected
CALL compose
CALL record_tape
CALL head
CALL sendzone
CALL contents
send:
eq zones 0 out
CALL sendzone
dec zones
JMP send
out:
go tapeend
read:
go receive""",
    )
    yield (
        "unprotected",
        """ADD B4
ANDI 16
XORI 0
BNW1 protected
RET
protected:
cease 15""",
    )
    yield "writable", "CALL ready\ngo unprotected"
    yield (
        "record_tape",
        f"""ADDK 4
ST B0
CALL tape_move
ADDI {LEADER}
ST B1
CALL tape_rest
RET""",
    )
    # Wait for the drive to stop. B4 gets its state.
    yield (
        "ready",
        """loop:
CALL breaks
CALL tape_state
set B4 B0
ANDI 0
ADD B4
ANDI 8
XORI 0
BNW1 loop
ADD B4
ANDI 1
XORI 0
BNW1 fine
cease 14
fine:
RET""",
    )
    # STOP ends the work between two zones. Another key is kept.
    yield (
        "breaks",
        f"""POLL
BW2 pressed
RET
pressed:
CALL listen
CALL key
set held B0
CALL arm
CALL tape_state
ne held {COMMANDS["<STOP>"]} done
set held 255
cease 94
done:
RET""",
    )
    yield (
        "head",
        f"""set A5 {HEADER}
set B7
set togo {CHECK + 1}
set togo2
RET""",
    )
    # The contents, as the header describes them, and the number of zones.
    yield (
        "contents",
        at(LOW)
        + f"""set togo [A1]
inc A1
set togo2 [A1]
set zones togo2
eq togo 0 even
inc zones
even:
set A5 origin
set B7 made
eq entire 0 done
set A5
set B7 2
done:
set A1 {HEADER + SUMS}
RET""",
    )
    # B9 tells whether a byte is left, and counts it.
    yield (
        "spot",
        """set B9
ne togo 0 some
eq togo2 0 none
dec togo2
some:
dec togo
set B9 1
page B7
none:
RET""",
    )
    yield (
        "onward",
        """inc A5
ne A5 0 on
inc B7
on:
RET""",
    )
    # The next byte in B8, or 0 past the last.
    yield (
        "fetch",
        """set B8
CALL spot
eq B9 0 done
set B8 [A5]
go onward
done:
RET""",
    )
    yield (
        "accept",
        f"""CALL spot
eq B9 0 done
eq B7 0 keep
eq mode {VERIFY} compare
keep:
set [A5] B8
go onward
compare:
ne [A5] B8 other
go onward
other:
cease 17
done:
RET""",
    )
    # A program leaves out the pages that it does not use.
    yield (
        "nextzone",
        f"""set total
set A2
eq entire 0 done
lt B7 3 done
page 2
loop:
set A6 B7 {FILL}
ne [A6] 255 done
inc B7
JMP loop
done:
RET""",
    )
    yield (
        "sumzone",
        """CALL nextzone
loop:
CALL fetch
set total total B8
inc A2
ne A2 0 loop
RET""",
    )
    yield (
        "compose",
        f"""page 0
set A1 {HEADER}
clear:
set [A1]
inc A1
ne A1 {HEADER + CHECK + 1} clear
set A1 {HEADER}
"""
        + "".join(f"set [A1] {n}\ninc A1\n" for n in MAGIC)
        + f"""set [A1] entire
inc A1
eq entire 0 part
page 2
set A6 {FILL + 3}
set BA
set BB 1
count:
eq [A6] 255 unused
inc BB
unused:
inc A6
ne A6 {FILL + 16} count
page 0
part:
set [A1] BA
inc A1
set [A1] BB
eq entire 0 named
inc A1
set [A1] last
inc A1
set [A1] nend
named:
CALL title
CALL contents
sums:
CALL sumzone
page 0
set [A1] total
inc A1
dec zones
ne zones 0 sums
CALL head
CALL sumzone
set BF total
"""
        + at(CHECK)
        + """SUB BF
ST [A1]
RET""",
    )
    # Copy the length and the characters of the name.
    yield (
        "title",
        f"""page A4
set A1 {HEADER + END}
set A2 naming
set B9 [A2] 1
loop:
page A4
set B8 [A2]
inc A2
inc A1
page 0
set [A1] B8
dec B9
ne B9 0 loop
RET""",
    )
    yield (
        "sendzone",
        f"""CALL breaks
CALL nextzone
set B1 8
loop:
CALL fetch
set B0 B8
CALL tape_put
ne B1 0 end
set B1 9
inc A2
ne A2 0 loop
set B1 {GAP}
CALL tape_rest
RET
end:
cease 16""",
    )
    yield (
        "readzone",
        """CALL nextzone
set B5
seek:
CALL breaks
set B1 B5
CALL tape_seek
set B5 1
eq B0 1 seek
ne B0 0 other
loop:
CALL tape_get
ne B1 0 fault
set B8 B0
set total total B8
CALL accept
inc A2
ne A2 0 loop
RET
fault:
go bad_zone
other:
set err B0
go tapeend""",
    )
    # A damaged zone does not count while the header is still wanted.
    yield (
        "bad_zone",
        """eq zones 0 again
cease 17
again:
go receive_find""",
    )
    yield (
        "receive",
        f"""ADDI 12
ST B0
CALL tape_move
find:
set zones
CALL head
CALL readzone
CALL matches
eq B9 0 find
CALL contents
eq entire 0 part
eq mode 1 replace
JMP zone
replace:
set entire {PROGRAM - 1}
JMP zone
part:
lt BB togo2 long
ne BB togo2 zone
lt BA togo long
zone:
CALL readzone
page 0
ne [A1] total bad
inc A1
dec zones
ne zones 0 zone
go tapeend
bad:
cease 17
long:
cease 7""",
    )
    # Whether the zone just read is the header wanted. B9 is the answer.
    yield (
        "matches",
        "set B9\nne total 0 no\npage 0\n"
        + f"set A1 {HEADER}\n"
        + "".join(f"ne [A1] {n} no\ninc A1\n" for n in MAGIC)
        + "eq entire 0 quiet\nCALL shown\nquiet:\n"
        + at(KIND)
        + f"""ne [A1] entire no
page A4
set A2 naming
set B9 [A2] 1
eq B9 1 done
set A1 {HEADER + LENGTH}
loop:
page A4
set B8 [A2]
inc A2
page 0
ne [A1] B8 other
inc A1
dec B9
ne B9 0 loop
ADDK 1
other:
ST B9
done:
RET
no:
RET""",
    )
    yield (
        "shown",
        at(LENGTH)
        + """set B9 [A1]
loop:
eq B9 0 done
inc A1
set B0 [A1]
CALL put
dec B9
JMP loop
done:
CALL newline
go tape_state""",
    )
    yield (
        "tapeend",
        f"""set B0
CALL tape_move
CALL listen
eq err 0 fine
ne entire {PROGRAM - 1} kept
set B4 err
CALL erase
say "ERASED"
CALL newline
set err B4
kept:
eq err 94 stop
page A4
go failed
stop:
set err
ne mute 0 text
set A0 argc 255
go stopline
text:
set mute
go prompt
fine:
ne entire 0 program
page A4
go next
program:
ne entire {PROGRAM - 1} told
"""
        + at(LAST)
        + """set last [A1]
inc A1
set nend [A1]
set valid
set paused
told:
say "OK"
CALL newline
go prompt""",
    )
    # LINE "NAME" writes the program as the text of a native one. It begins with the name
    # as a comment and ends with a zero byte. A page without lines holds the zone.
    yield (
        "textfile",
        f"""set immediate 1
set entire {PROGRAM}
CALL arm
CALL writable
page 2
set A1 {FILL + FIRST}
find:
eq [A1] 255 found
inc A1
ne A1 {FILL + PAGES} find
fail 4
found:
set origin A1 {256 - FILL}
set made
set valid
set paused
CALL record_tape
set mute 3
say "// "
name:
inc A6
page 0
set BC [A6]
eq BC {WORDS['"'][0]} named
eq BC 81 named
CALL glyphs_get
ST B0
CALL textchar
JMP name
named:
CALL newline
CALL whole
rest:
set B0
CALL textchar
ne made 0 rest
set mute
go tapeend""",
    )
    # The arrays and tables come first, then all other variables, the procedures and
    # the rest as MAIN.
    yield (
        "whole",
        """set phase 1
CALL lines
CALL scalars
set phase 2
CALL lines
say "PROC MAIN"
CALL newline
set phase 3
CALL lines
say "END"
go newline""",
    )
    # A listing ends with the text back on the display.
    yield "lines", "set inproc\nCALL wholelist\nset mute 3\nRET"
    yield (
        "scalars",
        f"""set slot
loop:
set B9 slot
CALL record
eq [A2] 0 done
ADD.H [A2]
ST kind
eq kind {WORD} word_
eq kind {BYTE} byte_
ne kind {INTEGER} next
say "INTEGER "
JMP name
byte_:
say "BYTE "
JMP name
word_:
say "WORD "
name:
set B9 slot
CALL nameat_show
CALL zero
next:
inc slot
JMP loop
done:
RET""",
    )
    # RUN clears all variables, so the text has to do it.
    yield "zero", 'say " = 0"\ngo newline'
    # Whether a line belongs to this part. B8 is the answer. Only the depth tells the END
    # of a procedure from others before the first run.
    yield (
        "belongs",
        """set B8
page wp
set A1 A5 1
ne [A1] %proc in
set inproc 1
in:
lt [A1] %warray other
lt [A1] %ask array
other:
eq phase 1 no
lt [A1] %word used
ge [A1] %fraction used
ADD [A5]
ANDI 127
XORI 3
BW1 no
used:
eq phase 2 inner
ne inproc 0 no
yes:
set B8 1
no:
ne nest 0 done
eq [A1] %proc done
set inproc
done:
RET
array:
eq phase 1 yes
JMP no
inner:
ne inproc 0 yes
JMP no""",
    )
    # A character of the text. The display needs CR as well.
    yield (
        "textchar",
        f"""eq B0 13 done
set mode A6
page origin
set A6 made
set [A6] B0
inc made
ne made 0 stays
CALL breaks
set B1 8
loop:
page origin
set A6 made
set B0 [A6]
CALL tape_put
ne B1 0 end
set B1 9
inc made
ne made 0 loop
set B1 {GAP}
CALL tape_rest
stays:
set A6 mode
page A4
done:
RET
end:
cease 16""",
    )
    yield (
        "s_rewind",
        """set argc A0
set entire
CALL ready
ADDI 15
ST B0
CALL tape_move
CALL listen
page A4
go next""",
    )
