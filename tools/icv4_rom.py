"""ICV4 row operations. RAM $40..$48 holds exclusive run ends."""

from .cinema_rom import player as common


def player(w, h, base, tape, **kwargs):
    return (
        common(w, h, base, tape, changed="CALL compact", **kwargs)
        + f"""
.org $0c00
compact:
 CALL get
 ST BA
 ADD BA
 ADDI 64
 BW2 oneedit
 ADD BA
 ADDI 68
 BW2 move
 ADD BA
 XORI 187
 BW1 spanxor
 ADD BA
 ADDI 76
 BW2 edits
 ADD BA
 XORI 179
 BW1 move
 ADD BA
 XORI 178
 BW1 bits
 CALL ends
 CALL stripes
 JMP paintrow
bits:
 CALL unpack
 JMP paintrow
oneedit:
 ADD BA
 ANDI 63
 ADD A3
 ST A2
 CALL flip
 JMP paintrow
move:
 CALL relocate
 JMP paintrow
edits:
 ADD BA
 ADDI 78
 ST B5
another:
 CALL get
 ADD A3
 ST A2
 CALL flip
 ADD B5
 SUBK.ST 1
 ADD B5
 XORI 0
 BNW1 another
 JMP paintrow
spanxor:
 CALL get
 ADD A3
 ST A2
 CALL get
 ST B5
xorloop:
 CALL flip
 ADD A2
 ADDK.ST 1
 ADD B5
 SUBK.ST 1
 ADD B5
 XORI 0
 BNW1 xorloop
paintrow:
 CALL draw
 RET
flip:
 ADD [A2]
 XORI 86
 ST [A2]
 RET

.org $0d00
ends:
 ADDI 32
 ST B6
 ADDI 65
 ST A7
 ADD BA
 ADDI 86
 BW2 many
 ADD BA
 ADDI 88
 BW2 four
 ADD BA
 ADDI 96
 BW2 three
 ADD BA
 ADDI 128
 BW2 two
 ADD BA
 ANDI 63
 ST B7
 ADD BA
 ANDI 64
 BW1 solid
 CALL colour
solid:
 ADD B7
 XORI 0
 BNW1 finish
 ADDI 64
 ST A7
 JMP lastend
four:
 ADDI 3
 ST B8
 ST B7
 ADD BA
 ANDI 1
 JMP testlight
three:
 ADDI 2
 ST B8
 ADD BA
 ANDI 3
 ST B7
 ADD BA
 ANDI 4
 JMP testlight
two:
 ADDI 1
 ST B8
 ADD BA
 ANDI 15
 ST B7
 ADD BA
 ANDI 16
testlight:
 BW1 continuation
 CALL colour
continuation:
 CALL get
 ST BB
 ADD BB
 ANDI 63
 ST B9
 CALL appendbit
 CALL appendbit
 ADD B9
 CALL pushend
 ADD B8
 SUBK.ST 1
 ADD B8
 XORI 0
 BNW1 continuation
finish:
 ADD B7
 ST [$40]
lastend:
 ADDI {w}
 CALL pushend
 RET
colour:
 ADDI 118
 ST B6
 RET
appendbit:
 ADD BB
 ADD BB
 ST BB
 BW2 bitone
 ADD B7
 ADD B7
 ST B7
 RET
bitone:
 ADD B7
 ADD B7
 ADDI 1
 ST B7
 RET
many:
 ADD BA
 ANDI 1
 BW1 dark
 CALL colour
dark:
 ADDI 64
 ST A7
 ADDI 5
 ST B8
 ADD BA
 ADDI 86
 ST B7
pair:
 ADD B7
 ADDI 254
 BW2 inc
 JMP literalends
inc:
 ADD B7
 SUBK.ST 2
 ADD B8
 ADDK.ST 1
 JMP pair
literalends:
 CALL get
 CALL pushend
 ADD B8
 SUBK.ST 1
 ADD B8
 XORI 0
 BNW1 literalends
 JMP lastend

.org $0e00
pushend:
 ST B5
 PAGE
 ADD B5
 ST [A7]
 ADD A7
 ADDK.ST 1
 ADD B2
 PAGE
 RET
stripes:
 ADDI 64
 ST A7
 ST B7
stripe:
 PAGE
 ADD [A7]
 ST BB
 ADD A7
 ADDK.ST 1
 ADD B2
 PAGE
 ADD BB
 SUB B7
 ST B5
 ADD BB
 ST B7
fillstripe:
 ADD B6
 ST [A2]
 ADD A2
 ADDK.ST 1
 ADD B5
 SUBK.ST 1
 ADD B5
 XORI 0
 BNW1 fillstripe
 ADD B6
 XORI 86
 ST B6
 ADD B7
 XORI {w}
 BNW1 stripe
 RET

.org $0f00
relocate:
 ADD BA
 XORI 188
 BW1 left
 ADD BA
 XORI 189
 BW1 rightshift
 ADD B2
 ST B8
 ADD BA
 XORI 179
 BW1 previous
 ADD A3
 ADDI 64
 ST A7
 BW2 plus
 JMP copy
plus:
 ADD B8
 ADDK.ST 1
 JMP copy
previous:
 ADD A3
 ADDI 192
 ST A7
 BW2 copy
 ADD B8
 SUBK.ST 1
copy:
 ADD B8
 PAGE
 ADD [A7]
 ST BB
 ADD B2
 PAGE
 ADD BB
 ST [A2]
 ADD A7
 ADDK.ST 1
 ADD A2
 ADDK.ST 1
 ADD B4
 SUBK.ST 1
 ADD B4
 XORI 0
 BNW1 copy
 RET
left:
 ADD A3
 ADDI 1
 ST A7
 ADD [A2]
 ST BB
 ADD B4
 SUBK.ST 1
slide:
 ADD [A7]
 ST [A2]
 ADD A7
 ADDK.ST 1
 ADD A2
 ADDK.ST 1
 ADD B4
 SUBK.ST 1
 ADD B4
 XORI 0
 BNW1 slide
 ADD BB
 ST [A2]
 RET
rightshift:
 ADD A3
 ADDI {w - 1}
 ST A7
 ADD [A7]
 ST BB
rotate:
 ADD [A2]
 ST B5
 ADD BB
 ST [A2]
 ADD B5
 ST BB
 ADD A2
 ADDK.ST 1
 ADD B4
 SUBK.ST 1
 ADD B4
 XORI 0
 BNW1 rotate
 RET
"""
    )


def banked(w, h, base, tape):
    """Use all 32 high-bank pages for 128 bytes each. Dispatch in low ROM."""
    from .video_codec import check

    check(base == 16 and len(tape) > 4096)
    rest = tape[4096:]
    hook = """
 ADD B1
 ADDI 240
 BW2 fromram
 CALL directory
 ST BD
 JMP advanceptr
fromram:
"""
    asm = player(w, h, base, rest, rom_pages=16, read_hook=hook)
    asm += """
.org $1000
directory:
 ADD B1
 ADDI 248
 BW2 upper
 CALL group0
 RET
upper:
 CALL group1
 RET
"""
    for group in range(2):
        asm += f".org {0x1100 + group * 256}\ngroup{group}:\n"
        for i in range(group * 8, group * 8 + 8):
            asm += f" ADD B1\n XORI {i}\n BW1 choose{i}\n"
        asm += " RET\n"
        for i in range(group * 8, group * 8 + 8):
            asm += f"""choose{i}:
 ADD A1
 ADDI 128
 BW2 second{i}
 BANK
 CALL lookup{2 * i}
 .bank 0
 RET
second{i}:
 BANK
 CALL lookup{2 * i + 1}
 .bank 0
 RET
"""
    for i in range(32):
        page = 0x2000 + 256 * i
        asm += f".org {page + 128 * (1 - i % 2)}\nlookup{i}:\n ADD A1\n TABLE\n RET\n.org {page + 128 * (i % 2)}\n"
        for j in range(128 * i, 128 * (i + 1), 16):
            asm += " .byte " + ",".join(map(str, tape[j : j + 16])) + "\n"
    return asm, rest
