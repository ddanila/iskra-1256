"""Set up the ICV4 player in software/film/player.asm for one cassette."""

from pathlib import Path
import re

SOURCE = Path(__file__).parents[1] / "software/film/player.asm"


def player(w, h, base, tape, rom_pages=0):
    asm = SOURCE.read_text()
    for name, value in dict(
        WIDTH=w,
        HEIGHT=h,
        FILM_PAGE=base,
        FILM_END=base + len(tape) // 256,
        FILM_SUM=sum(tape) % 256,
        ROM_PAGES=rom_pages,
    ).items():
        asm, n = re.subn(
            rf"^(\.equ {name}, )(\S+)( *)",
            lambda m, v=str(value): m[1] + v.ljust(len(m[2] + m[3])),
            asm,
            flags=re.M,
        )
        if n != 1:
            raise ValueError(f"{SOURCE} must set {name} once")
    return asm


def banked(w, h, base, tape):
    """Use all 32 high-bank pages for 128 bytes each. Dispatch in low ROM."""
    from .video_codec import check

    check(base == 16 and len(tape) > 4096)
    rest = tape[4096:]
    asm = player(w, h, base, rest, rom_pages=16)
    asm += """

; $1000 · Film in ROM
; ===================
; The high bank holds the first 4 KiB of the film, half of it in each kind of
; page. TABLE only reads its own page, so every page has its own lookup.
.org $1000

; Return the byte at film_at_page and film_low.
rom_film_byte:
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
