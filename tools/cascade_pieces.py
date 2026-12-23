"""Encode the seven tetrominoes of Cascade 2.1 as horizontal runs.

Every row of a tetromino is one unbroken run, so an orientation needs a
width and an offset per row instead of a drawing. Each string holds one
property of all nineteen orientations. П13 reads it with the orientation
as the index and copies nothing.

The strings hold the widths of up to three rows, the offsets of rows two
and three from the first, two cursor moves and the next orientation.
Widths and offsets count characters, two per cell. Offsets are the digits
0 to 8 for -4 to 4. A missing row repeats the last one in place. Only the
upright bar has a fourth row.
"""

from .cascade_reference import TETROMINOES, rotate

# Backspaces, then a line feed. An eight-byte window from 7 - n holds n
# backspaces and a line feed. A window from 7 + n holds n backspaces alone.
MOVES = b"\x08" * 6 + b"\n" + b"\0" * 7 + b"\x08" * 8
# Two rows of the upright bar. П19 prints ten and then seven characters.
PAIR = b"[]\x08\x08\n" * 2
SQUARE, BAR, UP = 18, 16, 17
UPRIGHT = 19


def runs(piece):
    x0 = min(piece, key=lambda p: (p[1], p[0]))[0]
    rows = []
    for y in sorted({y for _, y in piece}):
        row = [x for x, v in piece if v == y]
        assert max(row) - min(row) + 1 == len(row)
        rows.append((2 * (min(row) - x0), 2 * len(row)))
    return rows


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


def record(piece):
    rows = runs(piece)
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
    return [a, b, c, x2 + 4, x3 + 4, *moves]


def refusals(table):
    """Columns where a guard stops a turn, by the orientation turned into.

    П15 compares one column before it erases anything. Three orientations
    have a second column. The outer one is listed because the turn would
    read outside the 24 characters of a row. For the inner one П15 finds
    the guard in the row, as it finds a settled cell."""
    found = {}
    for piece, n in table:
        turned = runs(table[n][0])
        inside = [
            x
            for x in range(3, 23, 2)
            if all(3 <= x + dx and x + dx + w <= 23 for dx, w in runs(piece))
        ]
        stopped = [
            x for x in inside if any(x + dx < 3 or x + dx + w > 23 for dx, w in turned)
        ]
        if n == BAR:
            # П15 compares this one with 15 because three columns are too many.
            assert stopped == [17, 19, 21]
        elif stopped:
            outer = min(stopped) if min(stopped) == 3 else max(stopped)
            assert all(
                1 <= x + dx and x + dx + w <= 25
                for x in stopped
                if x != outer
                for dx, w in turned
            )
            found[n] = outer
    return found


def order(table):
    """Refused turns come first and the bars last, for one test each."""
    stops = refusals(table)
    # The first code is not a spawn, which keeps #1=>А04 to the 1.x editions.
    first = sorted(stops, key=lambda i: table[i][0] in TETROMINOES)
    return [*first, *(i for i in range(16) if i not in stops), SQUARE, BAR, UP]


def code(i):
    return order(list(orientations())).index(i) + 1


def listing():
    """The data statements of the release: spawn codes, moves, columns."""
    table = list(orientations())
    spawn = [i for i, (cells, _) in enumerate(table) if cells in TETROMINOES]
    assert [i for i, (c, _) in enumerate(table) if len(runs(c)) == 4] == [UP]
    ranks = order(table)
    columns = list(zip(*(record(table[i][0]) for i in ranks)))
    following = bytes(ranks.index(table[i][1]) + 1 for i in ranks)
    lines = [f"#HEX({MOVES.hex().upper()})=>СА20"]
    for i, column in enumerate(columns):
        digits = "".join(map(str, column))
        data = f'"{digits}"' if i in (3, 4) else f"HEX({bytes(column).hex().upper()})"
        lines.append(f"#{data}=>СА{21 + i}")
    stops = refusals(table)
    # П7 pads the string with spaces, and no piece reaches column 32.
    walls = bytes(stops[i] for i in ranks[: len(stops)])
    lines.append(f"#HEX({walls.hex().upper()})=>СА28")
    lines.append(f"#HEX({following.hex().upper()})=>СА29")
    return bytes(ranks.index(i) + 1 for i in spawn), lines
