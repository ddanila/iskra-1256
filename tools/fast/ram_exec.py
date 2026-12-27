"""Experimental RAM target. One 005-33 header zone and whole payload zones."""

BASE = 0x2000
MAGIC = b"FAST\x01\x00\x20\x00\x20"  # version, load and entry addresses


def cassette(image):
    if not 0 < len(image) <= BASE:
        raise ValueError("RAM payload exceeds upper bank or is empty")
    pages = (len(image) + 255) // 256
    header = MAGIC + bytes([pages, sum(image) & 255])
    return header.ljust(256, b"\0") + bytes(image).ljust(pages * 256, b"\0")


def unpack(tape):
    if (
        not tape.startswith(MAGIC)
        or len(tape) < 512
        or len(tape) > BASE + 256
        or len(tape) != 256 * (1 + tape[9])
    ):
        raise ValueError("invalid FAST executable header or length")
    if sum(tape[256:]) & 255 != tape[10]:
        raise ValueError("bad FAST executable checksum")
    return tape[256:]


def bootstrap(*, single_page=False, shadow=False):
    if shadow and not single_page:
        raise ValueError("shadow requires a single page")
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
ADDI {254 if single_page else 223}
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
ADDI {2 if shadow else 32}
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
