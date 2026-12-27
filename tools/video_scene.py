"""Reef crossing. Two scrolling planes, with a photographic negative on the way back."""

from .console import encode
from .credits import SCREEN

WIDTH, HEIGHT, STEPS = 48, 10, 18
WHITE = 0x76


def strips():
    rows = [
        "   .       o                  .        o     .         .        o",
        "           .             o       .       .                .      ",
        "    o           XX             .                 X        o      ",
        "  .           XXXXXX          XX               XXXXX         XX  ",
        "           XXX  XXXXXXXXXX  XXXX            XX XXXXXXXXXX  XXXX  ",
        "          XXXXXXXXXXXXXXXXXXXXXX           XXXXXXXXXXXXXXXXXXXX  ",
        "            XXXXXXXXXXXXXX  XXXX             XXXXXXXXXXXX  XXXX  ",
        "                XXXXX         XX                XXX          XX  ",
        "   X    X         X   X          X       X  X          X   X     ",
        "  XXX  XXX    X  XXX XXX  X    XXXX   X XXXXXX    XX  XXX XXX X  ",
    ]
    return [bytes(32 if c == " " else WHITE for c in r.ljust(65)) for r in rows]


def scene():
    rows = strips()
    for negative in (False, True):
        for i in range(STEPS):
            t = STEPS - i - 1 if negative else i
            frame = bytearray()
            for y, row in enumerate(rows):
                x = max(1, t) if 2 <= y < 8 else STEPS - 1 - t
                frame.extend(row[x : x + WIDTH])
            yield bytes(b ^ (WHITE ^ 32 if negative else 0) for b in frame)


def listing():
    lines = ["СЕЛЕКТ(0,0,0)", "СЕЛЕКТ(3,5,255)", "СЕЛЕКТ(1,65,20)"]
    for i, row in enumerate(strips()):
        for offset, ch in [(0, " Ж"), (10, "Ж ")]:
            s = "".join(ch[b == WHITE] for b in row)
            lines.append(f'"{s}"=>СА{i + offset:02}')
    lines += [f'ПЕЧАТЬ(HEX(0F030D{"0A" * 15}),"{SCREEN}",,)', "М00"]
    for base in (0, 10):
        lines += [
            "1=>И00",
            "ЦИКЛ(И00,1,18)",
            "19-И00=>И01",
            f"И{int(bool(base)):02}=>И02",
            "И02>1ПЕРЕХ М0" + str(1 + base // 10),
            "2=>И02",
            "М0" + str(1 + base // 10),
        ]
        for y in range(0, 10, 4):
            args = ["HEX(010A0A0A0909090909090909)"] if y == 0 else []
            for j in range(y, min(10, y + 4)):
                idx = 2 if 2 <= j < 8 else int(not base)
                args += [
                    f"STR(СА{base + j:02},И{idx:02},48)",
                    "HEX(0D0A0909090909090909)",
                ]
            lines.append("ПЕЧАТЬ(" + ",".join(args) + ",,)")
        lines += ["ЦИКЛ*"]
    lines.append("ПЕРЕХ М00")
    return "".join("#" + s + "\n" for s in lines) + "СЧЕТ\n"


def contacts(text):
    return b"".join(map(encode, text.splitlines())).decode().split()
