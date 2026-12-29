"""UnHarvard cassette. One 005-33 header zone and whole payload zones."""

from .targets import CARD

MAGIC = b"FAST\x01" + CARD.origin.to_bytes(2, "little") * 2


def programs(tape):
    """The programs at the front of a cassette. Data for them may follow."""
    found = []
    while tape[: len(MAGIC)] == MAGIC or not found:
        size = 256 * (1 + tape[9]) if len(tape) >= 512 else 0
        if not 512 <= size <= min(len(tape), CARD.capacity + 256):
            raise ValueError("cassette rejected: invalid length")
        found.append(tape[:size])
        tape = tape[size:]
    return found


def cassette(image):
    if not 0 < len(image) <= CARD.capacity:
        raise ValueError("RAM payload exceeds 8 KiB or is empty")
    pages = (len(image) + 255) // 256
    header = MAGIC + bytes([pages, sum(image) & 255])
    return header.ljust(256, b"\0") + bytes(image).ljust(pages * 256, b"\0")


def zones(text):
    """A text as it lies on tape. A zero byte ends it."""
    if "\0" in text or text.splitlines() != text.removesuffix("\n").split("\n"):
        raise ValueError("lines must end in a line feed and hold no control characters")
    data = text.encode() + b"\0"
    return data.ljust(-(-len(data) // 256) * 256, b"\0")


def unpack(tape):
    """The code of a cassette with one program."""
    if programs(tape)[0] != tape:
        raise ValueError("expected one program on the cassette")
    if not tape.startswith(MAGIC):
        raise ValueError("invalid FAST executable header")
    if sum(tape[256:]) & 255 != tape[10]:
        raise ValueError("bad FAST executable checksum")
    return tape[256:]
