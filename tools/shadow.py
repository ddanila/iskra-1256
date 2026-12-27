from .fast.cassette import MAGIC


def bootstrap():
    # Keep the header parser in step with the encoder. Dedicated scratch
    # bytes in the decimal workspace leave main's argument cells intact.
    check = "".join(f"CALL getbyte\nXORI {n}\nBNW1 rejected\n" for n in MAGIC)
    return f"""ADDI 8
XCHG
ANDI 0
IO
XORI 2
BNW1 rejected
CALL begin
{check}
CALL getbyte
ST [$00]
ADD [$00]
SUBK 1
BW2 nonzero
JMP rejected
nonzero:
ADD [$00]
ADDI 254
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
ADDI 2
ST [$02]
ST [$03]
loadpage:
ADD [$02]
PAGE
CALL begin
readloop:
CALL getbyte
ST [A6]
ADD [A6]
ADD [$03]
ST [$03]
ADD A6
ADDK.ST 1
ADD A6
XORI 0
BNW1 readloop
ADD [$02]
ADDK.ST 1
ADD [$00]
SUBK.ST 1
ADD [$00]
XORI 0
BNW1 loadpage
ADD [$01]
ST A6
ADD [$03]
SUB A6
XORI 0
BNW1 rejected
ST A6
ST [$00]
ST [$01]
ST [$02]
ST [$03]
PAGE
DISPATCH 32
.byte 0
rejected: JMP rejected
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
"""
