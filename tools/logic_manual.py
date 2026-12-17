"""Искра 1256, 3.030.002 ТО, printed p. 44, table 12 (scan 23, rotate right).

First byte in hex, number of variable low bits, normalized label.
↑ denotes a store. These are rows visible on the page, independent of
the emulator decoder. In particular there is no row for 39 hex.
"""
ROWS = (
    (0x00, 5, "ПВ"),
    (0x40, 4, "−В"), (0x80, 4, "+В"), (0xc0, 4, "↑В"),
    (0x60, 3, "−СА"), (0xa0, 3, "+СА"), (0xe0, 3, "↑СА"),
    (0x50, 3, "−МА"), (0x90, 3, "+МА"), (0xd0, 3, "↑МА"),
    (0x70, 3, "−А"), (0xb0, 3, "+А"), (0xf0, 3, "↑А"),
    (0xa8, 3, "+С(А)"), (0xe8, 3, "↑С(А)"),
    (0x98, 3, "+М(А)"), (0xd8, 3, "↑М(А)"),
    (0x78, 3, "−(А)"), (0xb8, 3, "+(А)"), (0xf8, 3, "↑(А)"),
    (0x68, 2, "−К"), (0x6c, 2, "+К"), (0x58, 2, "−К↑"), (0x5c, 2, "+К↑"),
    (0x20, 0, "ДС"), (0x21, 0, "∧"), (0x22, 0, "∨"), (0x23, 0, "+С"),
    (0x24, 0, "+Я"), (0x25, 0, "↑Я"), (0x26, 0, "ТАБ"),
    (0x27, 0, "Обмен"), (0x28, 0, "Опрос"), (0x29, 0, "Вызов"),
    (0x2f, 0, "БП"), (0x2c, 0, "УП0"), (0x2d, 0, "УП1"), (0x2e, 0, "УП2"),
    (0x30, 0, "ПК"), (0x31, 0, "УСП"), (0x35, 0, "ЦСЛ"), (0x36, 0, "ЦВЧ"),
    (0x3f, 0, "УСМ"), (0x3b, 0, "ВВ"),
)


def encodings():
    labels = {}
    for base, bits, name in ROWS:
        if base & ((1 << bits) - 1):
            raise ValueError(f"unaligned instruction row {name}")
        for op in range(base, base + (1 << bits)):
            if op in labels:
                raise ValueError(f"overlapping instruction row {name}")
            labels[op] = name
    return labels
