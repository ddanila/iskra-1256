"""Synthetic ROM for stack traversal on both X1:30 levels."""
from pathlib import Path

rom = bytearray([0x2e]) * 16384
rom[:4] = bytes([0x31, 0x03, 0x55, 0x33])
rom[0x2355:0x2358] = bytes([0x04, 0x10, 0x3b])
rom[0x2410] = 0x3b
Path("build/nested/rom.bin").write_bytes(rom * 2)

# Each subroutine starts on a different page and returns to a distinct
# offset. The seventeenth call overwrites the first saved operand address.
def stack_rom(depth):
    bank = bytearray([0x2e]) * 16384
    bank[0x100] = 0x33
    pc = 0
    for level in range(depth):
        page, low = level + 2, 4 + level * 7
        bank[pc:pc + 3] = bytes([page, low, 0x3b])
        pc = page * 256 + low
    bank[pc] = 0x3b
    return bank * 2


Path("build/nested/stack.bin").write_bytes(
    b"".join(stack_rom(depth) for depth in (1, 2, 15, 16, 17))
)
