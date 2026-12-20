"""Closed loops in bounded trainer recordings."""

PERIODS = {
    # One-based first step, length in retirements.
    "tail-columns": (134420, 71869),
    "tail-zero": (193680, 242),
    "tail-link": (190213, 261),
    "switchprev-zero": (422102, 87),
    # RETURN during a still open DO. The first call at $2DAC can
    # change pointer six. Begin the comparison on the next visit.
    "route-main-early": (55418, 28),
    "route-main-inside": (57650, 28),
    "route-main-inner": (92719, 28),
    "route-main-outer": (107762, 28),
    "route-main-back": (91863, 28),
    "route-sub-early": (94686, 28),
    "route-call-early": (112862, 28),
    "route-call-inside": (115094, 28),
    "route-call-logical": (138018, 28),
    "route-call-never": (139201, 28),
    "route-fun-early": (214964, 28),
    "route-call2-early": (162435, 28),
}


def verify_period(name, rows):
    """Compare every retirement, access, return slot and RAM byte across two turns."""
    start, length = PERIODS[name]
    a = start - 1
    b = a + length
    if len(rows) != b + length + 1 or rows[a:b] != rows[b:-1] or rows[-1] != rows[a]:
        raise ValueError(f"{name} changed the period of the trace")
    ram = bytearray(4096)
    stack = [None] * 16
    initial = None
    for i, row in enumerate(rows):
        if i in (a, b, b + length):
            state = bytes(ram), tuple(stack), row[0], row[3], row[5]
            if initial is None:
                initial = state
            elif initial != state:
                raise ValueError(f"{name} changed state at step {i + 1}")
        kind = row[2]
        if i >= a and kind > 4:
            raise ValueError(f"{name} performs I/O inside the loop")
        if kind == 1:
            stack[row[5]] = row[0] + 2
        k = 7 if kind < 3 else 9 if kind < 5 else 10
        for j in range(k, len(row), 5):
            if row[j] == 1:
                ram[row[j + 1]] = row[j + 4]
