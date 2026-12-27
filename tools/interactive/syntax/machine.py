"""FAST keyboard editor. Packed names grow down from the top of source page 13."""

import re
from functools import cache

from ... import assembler
from ...console import display
from ..console_rom import LETTERS, TOKENS, build, macro
from ..engine import length, local
from ..profile import run
from ..resident import editor


def extensions():
    existing = dict(editor())
    yield (
        "resetnames",
        """set [$7F] 255
RET""",
    )
    # Commands at the prompt retain their physical contacts. A leading ?
    # evaluates an unnumbered statement. Otherwise append in steps of two.
    yield (
        "modern",
        """page 15
set A1 252
set [A1] [$7F]
eq token @<BREAK> commands
eq token @<LINE> commands
eq token 159 direct
eq token @= directexpr
ge token 10 append
try linenum
set line lo
JMP store
append:
set A1
set A1 [A1]
ge A1 198 full
set line A1 2
store:
CALL scan
ne err 0 rollback
CALL edit
ne err 0 rollback
set valid
set paused
page 15
set A1
lt line [A1] replaced
set A2 line
ne [A2] 0 cache
seek:
dec A2
eq A2 0 cache
ADD [A2]
ANDI 15
ST dest
eq dest 0 seek
cache:
set [A1] A2
replaced:
eq old 0 done
CALL reclaim
done:
RET
full:
fail 3
direct:
CALL advance
directexpr:
CALL scan
ne err 0 rollback
commands:
CALL legacy
eq err 0 done
rollback:
page 15
set A1 252
set [$7F] [A1]
RET""",
    )
    yield "legacy", existing["command"]
    # Read each identifier as a run of real letter contacts. The upper 64
    # bytes of page zero are free until the block translator starts.
    yield (
        "scan",
        """set A3 192
set prec
set array
set limit
ne token 97 typed
set limit 1
CALL advance
typed:
eq token @DEC decimal
eq token @DPRINT decimal
eq token @BCDADD decimal
ne token @BCDSUB next
decimal:
set array 1
next:
eq token 81 finish
CALL letter
eq result 255 literal
try intern
JMP write
literal:
set arg token
CALL advance
eq prec 0 normal
CALL checkrhs
ne err 0 exit
normal:
ne A3 193 write
ne token @= write
eq arg @* compound
eq arg @/ compound
eq arg @+ compound
ne arg @- write
compound:
set prec 1
page 0
set [A3] @=
inc A3
set A4 192
set [A3] [A4]
inc A3
CALL advance
write:
eq A3 255 long
page 0
set [A3] arg
inc A3
JMP next
finish:
page 0
eq limit 0 regular
ne A3 193 regular
set A4 192
set [A3] @=
inc A3
set [A3] [A4]
inc A3
regular:
set [A3] 81
set A4 192
set A7 128
copy:
set [A7] [A4]
eq A4 A3 done
inc A7
inc A4
JMP copy
done:
set cursor 128
CALL peek
exit:
RET
long:
fail 2""",
    )
    # Compound shorthand in the guest accepts one literal, variable or array read.
    yield (
        "checkrhs",
        """lt arg 10 accept
eq arg @[ accept
eq arg @] accept
fail 1
accept:
RET""",
    )
    # $7F is the low address of [slot*8 + length-1, contacts...] records.
    # $FF is past the end. Each slot is represented by its even byte offset.
    yield (
        "intern",
        """set first cursor
set len
again:
inc len
ge len 9 bad
CALL advance
CALL letter
ne result 255 again
set lhs 8
set rhs 52
ne array 0 special
ne token @[ init
special:
set lhs
set rhs 8
init:
set temp 255
loop:
CALL address
ne A5 255 occupied
ne temp 255 skip
set temp lhs
JMP skip
occupied:
ne count len skip
set A4 first
match:
page 0
set B4 [A4]
page 13
ne [A5] B4 skip
inc A4
inc A5
dec count
ne count 0 match
JMP hit
skip:
inc lhs 2
ne lhs rhs loop
eq temp 255 full
set lhs temp
try allocate
hit:
CALL slotkey
RET
bad:
fail 12
full:
fail 13""",
    )
    yield (
        "address",
        """set A5 [$7F]
set B5 lhs lhs
set B5 B5 B5
page 13
loop:
eq A5 255 done
ADD [A5]
ANDI 7
ADDI 1
ST count
ADD [A5]
ANDI 248
ST B4
inc A5
eq B4 B5 done
set A5 A5 count
JMP loop
done:
RET""",
    )
    yield (
        "allocate",
        """set count len 1
lt [$7F] count full
set BF count
ADD [$7F]
SUB BF
ST A5
lt A5 end3 full
set [$7F] A5
set B4 lhs lhs
page 13
set [A5] B4 B4 len 255
inc A5
set A4 first
copy:
page 0
set B4 [A4]
page 13
set [A5] B4
inc A5
inc A4
dec len
ne len 0 copy
RET
full:
fail 4""",
    )
    yield (
        "releaseword",
        """CALL address
eq A5 255 done
dec A5
set A4 A5 count 1
copy:
eq A5 [$7F] donecopy
dec A5
dec A4
set [A4] [A5]
JMP copy
donecopy:
set [$7F] A4
done:
RET""",
    )
    for part in range(2):
        yield (
            f"slotkey{part or ''}",
            "".join(
                f"ne lhs {2 * i} n{i}\nset arg @{LETTERS[i]}\nRET\nn{i}:\n"
                for i in range(13 * part, 13 * part + 13)
            )
            + ("CALL slotkey1\n" if not part else "")
            + "RET",
        )
    # Mark references from packed source records, then release dead slots.
    yield (
        "reclaim",
        """page 0
set A4 192
clear:
set [A4]
inc A4 2
ne A4 244 clear
set mark line
set line 1
lines:
CALL getsource
eq dest 0 skip
chars:
CALL letter
eq result 255 more
set A4 result 192
page 0
set [A4] 1
more:
CALL advance
ne token 81 chars
skip:
inc line
ne line 200 lines
set line mark
set lhs
sweep:
page 0
set A4 lhs 192
ne [A4] 0 live
CALL releaseword
live:
inc lhs 2
ne lhs 52 sweep
RET""",
    )
    yield (
        "showname",
        """set lhs result
CALL address
eq A5 255 done
chars:
page 13
eq [A5] 0 done
set token [A5]
CALL glyph
inc A5
dec count
ne count 0 chars
done:
RET""",
    )
    yield (
        "pretty",
        """set line 1
set nest
loop:
CALL getsource
eq dest 0 next
set first token
eq first @END close
eq first @ELSE close
ne first @UNTIL show
close:
eq nest 0 show
dec nest
show:
lt line fromline nextdepth
set B0 line
set B1
CALL numberout
set count nest nest 1
pad:
say _
dec count
ne count 0 pad
chars:
CALL letter
eq result 255 plain
CALL showname
JMP more
plain:
CALL showop
more:
CALL advance
ne token 81 chars
CALL newline
nextdepth:
eq first @WHILE open
eq first @FOR open
eq first @IF open
eq first @PROC open
eq first @REPEAT open
ne first @ELSE next
open:
inc nest
next:
eq line toline done
inc line
JMP loop
done:
RET""",
    )

    yield (
        "showop",
        """eq token @UNTIL limitword
ne token @# normal
say !=
RET
limitword:
ne first @FOR untilword
say _TO_
RET
untilword:
say UNTIL_
RET
normal:
CALL spacing
eq count 2 pad
JMP draw
pad:
say _
draw:
CALL glyph
eq count 0 done
say _
done:
RET""",
    )
    infix = "MOD AND OR XOR SHL SHR QMUL SLT NORM".split()
    prefix = "IF FOR WHILE PRINT INPUT BYTE CALL PROC DEC BCDADD BCDSUB DPRINT PUT KEY NOT".split()
    yield (
        "spacing",
        (
            "set count 2\n"
            + "".join(f"eq token @{k} done\n" for k in infix)
            + "set count 1\n"
            + "".join(f"eq token @{k} done\n" for k in prefix)
            + "set count\ndone:\nRET"
        ),
    )


@cache
def image():
    # Keep every existing VM routine in its original place, including the
    # bank of each call. Replace only editor entry points and memory limits.
    src, (_, _, symbols) = build()
    blocks = dict(editor())
    edit = blocks["edit"].replace(
        "BW2 next\nJMP fits",
        "BW2 next\nset B3 B2 len\nne dest 13 fits\nge [$7F] B3 fits",
    )
    memory = blocks["memory"].replace(
        "set B0 252", "set B0 [$7F]\nset B2 3\nset B3\nCALL fn_sub"
    )
    if edit == blocks["edit"] or memory == blocks["memory"]:
        raise ValueError("source page layout changed")
    edits = {
        "command": "go modern",
        "listall": "go pretty",
        "clearall": "go cold",
        "edit": "go packededit",
        "memory": "go packedmem",
    }
    extra = [
        *extensions(),
        (
            "cold",
            blocks["clearall"].replace(
                "CALL clearvars", "CALL resetnames\nCALL clearvars"
            ),
        ),
        ("packededit", edit),
        ("packedmem", memory),
    ]
    high = {k for k, _ in extra}

    def block(n, body, addr):
        s = local(n, macro(body))

        def resolve(m):
            label = m[1]
            bank = 1 if label in high else symbols[label.upper()] >> 13
            return ("BANK\n" if bank != addr >> 13 else "") + f"CALL13 {label} & $1FFF"

        s = re.sub(r"(?m)^\s*CALL (\w+)\s*$", resolve, s)
        if length(s) > 256:
            raise ValueError((n, length(s)))
        return f".org {addr}\n" + s + "\n"

    for n, body in edits.items():
        addr = symbols[n.upper()]
        pattern = rf"(?ms)^\.org {addr}\n{n}:.*?(?=^\.org |\Z)"
        src, changed = re.subn(pattern, block(n, body, addr), src)
        if changed != 1:
            raise ValueError(n)
    for i, (n, body) in enumerate(extra, 41):
        src += block(n, body, i * 256)
    data, kind, _, _, names = assembler.assemble(src)
    return src, (bytes(data), bytes(kind), names)


def session(contacts):
    stats, ram, events = run(image()[1], bytes(4096), "demo", bytes(contacts))
    if bytes(k[0] for k in events["K"]) != bytes(contacts):
        raise ValueError("unconsumed contacts")
    return display(bytes(c for c, _ in events["D"])), ram, stats, events


def contacts(text):
    """Minimal text to trainer contacts. The host never substitutes name slots."""
    from ...fast.minimal import LEX, number

    aliases = {"to": "UNTIL", "!=": "#", "==": "=", "true": "1", "false": "0"}
    for line in text.splitlines():
        words = LEX.findall(line.partition("//")[0].lower())
        if not words:
            continue
        for word in words:
            key = aliases.get(word, word.upper())
            if word == "word":
                yield 97
            elif key in TOKENS:
                yield TOKENS[key]
            elif word == "?":
                yield 159
            elif word[0].isdigit():
                for c in str(number(word)):
                    yield int(c)
            elif word in ("+=", "-=", "*=", "/=") or re.fullmatch("[a-z]+", word):
                for c in key:
                    yield TOKENS[c]
            else:
                raise ValueError("unavailable keyboard token " + word)
        yield 81


def dictionary(ram):
    """Read the actual resident slot map, including holes after edits."""
    letters = {TOKENS[c]: c for c in LETTERS}
    names = {}
    pos = ram[127]
    while pos < 255:
        header = ram[3328 + pos]
        slot = LETTERS[header >> 3]
        pos += 1
        end = pos + (header & 7) + 1
        if slot in names or end > 255:
            raise ValueError("invalid name record")
        names[slot] = "".join(letters[c] for c in ram[3328 + pos : 3328 + end]).lower()
        pos = end
    return names
