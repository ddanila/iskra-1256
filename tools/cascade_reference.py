"""Cascade rules in logical cells. Coordinates start at the upper left."""

from collections import Counter
from dataclasses import dataclass, replace

WIDTH, HEIGHT = 10, 16
Cells = frozenset[tuple[int, int]]

# T, J, L, S, Z, I and O. The first cell in reading order is the origin.
TETROMINOES = tuple(
    frozenset(cells)
    for cells in [
        [(0, 0), (1, 0), (2, 0), (1, 1)],
        [(0, 0), (1, 0), (2, 0), (2, 1)],
        [(0, 0), (1, 0), (2, 0), (0, 1)],
        [(0, 0), (1, 0), (-1, 1), (0, 1)],
        [(0, 0), (1, 0), (1, 1), (2, 1)],
        [(0, 0), (1, 0), (2, 0), (3, 0)],
        [(0, 0), (1, 0), (0, 1), (1, 1)],
    ]
)
DROP, DOWN, LEFT, TURN, RIGHT, STOP, START = 0, 2, 4, 5, 6, 78, 81


def shift(cells, dx, dy):
    return frozenset((x + dx, y + dy) for x, y in cells)


def rotate(cells):
    """Turn about the first occupied cell in reading order, then re-anchor."""
    x0, y0 = min(cells, key=lambda p: (p[1], p[0]))
    turned = {(-y, x) for x, y in cells}
    left, top = min(turned, key=lambda p: (p[1], p[0]))
    return shift(turned, x0 - left, y0 - top)


def fits(board, piece):
    return board.isdisjoint(piece) and all(
        0 <= x < WIDTH and 0 <= y < HEIGHT for x, y in piece
    )


def draw(seed):
    seed = (5 * seed + 1) % 97
    return seed, TETROMINOES[7 * seed // 97]


def collapse(board):
    """Remove simultaneous rows, then rebuild columns from their cell counts."""
    waves = []
    while True:
        counts = Counter(y for _, y in board)
        full = {y for y, count in counts.items() if count == WIDTH}
        if not full:
            return board, tuple(waves)
        waves.append(len(full))
        heights = Counter(x for x, y in board if y not in full)
        board = frozenset(
            (x, HEIGHT - i - 1) for x, h in heights.items() for i in range(h)
        )


@dataclass(frozen=True)
class State:
    board: Cells
    active: Cells
    preview: Cells
    seed: int
    score: int = 0
    cleared: int = 0
    over: bool = False
    exited: bool = False

    @property
    def level(self):
        return 1 + self.cleared // 10


def spawn(board=frozenset(), piece=TETROMINOES[0], seed=3, score=0, cleared=0):
    active = shift(piece, 4, 0)
    seed, preview = draw(seed)
    over = not fits(board, active)
    return State(
        board, frozenset() if over else active, preview, seed, score, cleared, over
    )


def step(state, key):
    """One action. The caller supplies gravity as DOWN, independent of CPU timing."""
    if state.exited:
        raise ValueError("contact after exit")
    if key == STOP:
        return replace(state, exited=True)
    if state.over:
        return spawn() if key == START else state
    board, piece = state.board, state.active
    if key in (LEFT, RIGHT, TURN):
        moved = rotate(piece) if key == TURN else shift(piece, key - 5, 0)
        return replace(state, active=moved) if fits(board, moved) else state
    if key not in (DOWN, DROP):
        return state
    while fits(board, lower := shift(piece, 0, 1)):
        piece = lower
        if key == DOWN:
            return replace(state, active=piece)
    board, waves = collapse(board | piece)
    points = sum(100 * i * n for i, n in enumerate(waves, 1))
    return spawn(
        board,
        state.preview,
        state.seed,
        state.score + points,
        state.cleared + sum(waves),
    )
