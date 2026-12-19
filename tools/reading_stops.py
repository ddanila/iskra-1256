"""Find measured events in order, even when a routine runs more than once."""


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
