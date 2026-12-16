"""Synthetic ROM for stack traversal on both X1:30 levels."""
from pathlib import Path

rom = bytearray([0x2e]) * 16384
rom[:4] = bytes([0x31, 0x03, 0x55, 0x33])
rom[0x2355:0x2358] = bytes([0x04, 0x10, 0x3b])
rom[0x2410] = 0x3b
Path("build/nested/rom.bin").write_bytes(rom * 2)
