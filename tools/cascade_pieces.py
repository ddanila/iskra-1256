"""Encode the seven tetrominoes of Cascade 2 as horizontal runs.

Every row of a tetromino is one unbroken run, so an orientation needs a
width and an offset per row instead of a drawing. A record holds ten bytes:
the widths of up to three rows, the column offsets of rows two and three
from the first plus 4, two cursor moves, the least and greatest column
from which a turn stays between the walls and the code of the next
orientation. A turn off the field is refused before anything is erased.
Widths and offsets count characters, two per cell. A missing row repeats
the last one in place. Only the upright bar has a fourth row, and the
listing recognizes it by its code.
"""

from .cascade_reference import TETROMINOES, rotate

# Backspaces, then a line feed. An eight-byte window from 7 - n holds n
# backspaces and a line feed. A window from 7 + n holds n backspaces alone.
MOVES = b"\x08" * 6 + b"\n" + b"\0" * 7 + b"\x08" * 8
UPRIGHT = 39


def code(i):
    """Even records start at byte 1 of СА21 to СА30, odd ones at byte 11."""
    return (31 if i % 2 else 21) + i // 2


def runs(piece):
    x0 = min(piece, key=lambda p: (p[1], p[0]))[0]
    rows = []
    for y in sorted({y for _, y in piece}):
        row = [x for x, v in piece if v == y]
        assert max(row) - min(row) + 1 == len(row)
        rows.append((2 * (min(row) - x0), 2 * len(row)))
    return rows


def record(piece, turned, following):
    rows = runs(piece)
    ahead = runs(turned)
    low = 3 - min(x for x, _ in ahead)
    high = 23 - max(x + w for x, w in ahead)
    if turned == piece:
        low = 255  # The square never turns.
    moves = []
    for i in (1, 2):
        if i < len(rows):
            (x, w), (nx, _) = rows[i - 1 : i + 1]
            moves.append(7 - (x + w - nx))
        else:
            rows.append(rows[-1])
            moves.append(7 + rows[-1][1])
    if len(rows) == 4:
        assert rows == [(0, 2)] * 4 and moves == [5, 5]
    (_, a), (x2, b), (x3, c) = rows[:3]
    return bytes([a, b, c, x2 + 4, x3 + 4, *moves, low, high, following])


def orientations():
    """Yield each orientation with the index of the one a turn leads to."""
    start = 0
    for piece in TETROMINOES:
        cycle = [piece]
        while (turned := rotate(cycle[-1])) != piece:
            cycle.append(turned)
        for i, cells in enumerate(cycle):
            yield cells, start + (i + 1) % len(cycle)
        start += len(cycle)


def listing():
    """The data statements of the release: spawn codes, moves, records."""
    table = list(orientations())
    spawn = [i for i, (cells, _) in enumerate(table) if cells in TETROMINOES]
    records = [record(cells, table[n][0], code(n)) for cells, n in table]
    assert [i for i, (c, _) in enumerate(table) if len(runs(c)) == 4] == [17]
    lines = [f"#HEX({MOVES.hex().upper()})=>СА20"]
    for i in range(0, len(records), 2):
        data = b"".join(records[i : i + 2]).hex().upper()
        lines.append(f"#HEX({data})=>СА{21 + i // 2}")
    return bytes(map(code, spawn)), lines
