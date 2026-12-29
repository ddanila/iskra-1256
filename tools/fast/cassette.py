"""UnHarvard cassette. One 005-33 header zone and whole payload zones."""

from .targets import CARD

MAGIC = b"FAST\x01" + CARD.origin.to_bytes(2, "little") * 2


def check_length(tape):
    if (
        len(tape) < 512
        or len(tape) > CARD.capacity + 256
        or len(tape) != 256 * (1 + tape[9])
    ):
        raise ValueError("cassette rejected: invalid length")


def cassette(image):
    if not 0 < len(image) <= CARD.capacity:
        raise ValueError("RAM payload exceeds 8 KiB or is empty")
    pages = (len(image) + 255) // 256
    header = MAGIC + bytes([pages, sum(image) & 255])
    return header.ljust(256, b"\0") + bytes(image).ljust(pages * 256, b"\0")


def unpack(tape):
    check_length(tape)
    if not tape.startswith(MAGIC):
        raise ValueError("invalid FAST executable header")
    if sum(tape[256:]) & 255 != tape[10]:
        raise ValueError("bad FAST executable checksum")
    return tape[256:]
