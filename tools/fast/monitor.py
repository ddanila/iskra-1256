from .cassette import MAGIC


def monitor():
    """Single-slot loader. TABLE at 0700 issues one connector read per token.

    It changes only cells that FAST keeps no variable in, so that the variables of a
    program survive while its next segment is loaded: A6, A7 and 00-03.

    If there is no zone to read, the firmware of the card starts. A zone that is no
    header stops the monitor.
    """
    check = "".join(f"CALL getbyte\nXORI {n}\nBNW1 rejected\n" for n in MAGIC)
    return f"""ANDI 0
ADDI 8
XCHG
ANDI 0
IO
XORI 2
BNW1 nothing
ADDI 12
IO
XORI 2
BNW1 nothing
{check}
CALL getbyte
ST [$00]
ADD [$00]
SUBK 1
BW2 nonzero
JMP rejected
nonzero:
ADD [$00]
ADDI 223
BW2 rejected
CALL getbyte
ST [$01]
ADDI 245
ST A6
skip:
CALL getbyte
ANDI 0
ADD A6
SUBK.ST 1
ADD A6
XORI 0
BNW1 skip
ST [$03]
ADDI $F1
CALL token
ADDI $F2
CALL token
loadpage:
CALL begin
readloop:
CALL getbyte
ST A7
ADD.L A7
ORI $80
CALL token
ADD.H A7
ORI $90
CALL token
ADDI $F5
CALL token
ADD [$03]
ST [$03]
ADD A6
ADDK.ST 1
ADD A6
XORI 0
BNW1 readloop
ADD [$00]
SUBK.ST 1
ADD [$00]
XORI 0
BNW1 loadpage
ADDI $F3
CALL token
ADD [$01]
ST A6
ADD [$03]
SUB A6
XORI 0
BNW1 rejected
ST A6
ST A7
ST [$00]
ST [$01]
ST [$02]
ST [$03]
PAGE
DISPATCH 32
.byte 0
rejected: ANDI 0
ADDI $F3
CALL token
halt: JMP halt
nothing: ANDI 0
DISPATCH 2
.byte restart & 255
begin:
ADDI 12
IO
XORI 2
BNW1 rejected
RET
getbyte:
ADDI 13
IO
XORI 2
BNW1 rejected
XCHG
RET
.org $0100
ANDI 0
DISPATCH 0
.byte 0
.org $0200
ANDI 0
ADDI 5
XCHG
ANDI 0
IO
ANDI 0
ADDI 15
CALL put
ADDI 1
ST A4
nextpage:
ADD A4
PAGE
ST A6
pixel:
ADD [A6]
ADDI $C0
TABLE
ST A5
ADD A5
CALL put
ADD A5
CALL put
ADD A6
ADDK.ST 1
ADD A6
XORI 0
BNW1 pixel
ADD A4
ADDK.ST 1
ADD A4
XORI 3
BNW1 nextpage
ADDI 1
XCHG
ANDI 0
IO
ANDI 0
ADDI 13
IO
ANDI 0
waitkey:
ADDI 4
IO
XORI 2
BNW1 waitkey
XCHG
ANDI 0
restart:
ADDI $F6
CALL token
ADDI $F7
CALL token
PAGE
DISPATCH 0
.byte 0
put:
XCHG
ANDI 0
ADDI 9
IO
ANDI 0
RET
.org $02C0
.byte {",".join(map(str, PALETTE))}
.org $0700
token: TABLE
RET
"""


PALETTE = b"@  ..::--==++**ooOO00XX##%%&&8888"
