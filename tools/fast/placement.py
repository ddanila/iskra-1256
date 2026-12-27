"""Pack single-page assembly modules into the selected program window."""


def place(reserved, blocks, preference, target):
    occupied = set(reserved)
    placed = {}
    for name, length in sorted(blocks.items(), key=lambda x: -x[1]):
        if not 1 <= length <= 256:
            raise ValueError(name + ": procedure must fit one page")
        pages = sorted(
            range(target.origin // 256, target.limit // 256),
            key=lambda page: (page // 32 != preference.get(name, 0), page),
        )
        for page in pages:
            run = 0
            for addr in range(page * 256, page * 256 + 256):
                run = 0 if addr in occupied else run + 1
                if run == length:
                    placed[name] = addr - length + 1
                    occupied.update(range(addr - length + 1, addr + 1))
                    break
            if name in placed:
                break
        else:
            raise ValueError("no contiguous ROM space for " + name)
    return placed
