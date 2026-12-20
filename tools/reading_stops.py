"""Find measured events in order, even when a routine runs more than once."""


def last_write(rows, address, before):
    """Find the writer supplying this read, even if an earlier value matched."""
    for i in range(before - 1, -1, -1):
        row = rows[i]
        start = 7 if row[2] < 3 else 9 if row[2] < 5 else 10
        if any(row[k] == 1 and row[k + 1] == address for k in range(start, len(row), 5)):
            return i
    raise ValueError(f"No write at {address:04X} before step {before + 1}")


def prior_byte(rows, address, before):
    """One instruction can write multiple digits or entire groups."""
    row = rows[last_write(rows, address, before)]
    for k in range(len(row) - 5, 6, -5):
        if row[k] == 1 and row[k + 1] == address:
            return row[k + 4]
    raise ValueError(f"No stored byte at {address:04X}")


def ordered_stops(name, rows, mark, *, start=0):
    cursor = start

    def stop(
        pc,
        title,
        note,
        *,
        dest=None,
        acc=None,
        read=None,
        write=None,
        unmapped_read=None,
        unmapped_write=None,
        slot=None,
        dispatch=None,
    ):
        nonlocal cursor
        for i in range(cursor, len(rows)):
            r = rows[i]
            if r[0] != pc or dest is not None and r[1] != dest:
                continue
            if acc is not None and r[3] & 255 != acc:
                continue
            if read and (r[-5] != 0 or (r[-4], r[-1]) != read):
                continue
            if write and (r[-5] != 1 or (r[-4], r[-1]) != write):
                continue
            if unmapped_read and (r[-5] != 2 or (r[-4], r[-1]) != unmapped_read):
                continue
            if unmapped_write and (r[-5] != 3 or (r[-4], r[-1]) != unmapped_write):
                continue
            if slot and (r[2] != 4 or tuple(r[7:9]) != slot):
                continue
            if dispatch and (r[2] != 3 or tuple(r[7:9]) != dispatch):
                continue
            cursor = mark(i, title, note) + 1
            return r
        raise ValueError(f"{name} missing {title} at {pc:04X} after step {cursor}")

    return stop
