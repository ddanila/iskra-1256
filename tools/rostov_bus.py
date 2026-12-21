"""Host-side fixture. Cassette bytes are test payloads only."""

from .cassette_grammar import ARRAY, PRINT, READ, SAVE, check
from .literature_run import Runs, contacts
from .rostov import Link


def verify():
    runs = Runs(True)
    for name, lines, reload, tail in [
        ("program", SAVE, READ, " 4.0000000\n\r:"),
        ("array", ARRAY, ['ВВОДА("ИК",СА00,2)', PRINT], "AB      CD      \n\r:"),
    ]:
        link = Link()
        s, _, data = runs.run(name + "-save", contacts(lines), tape=b"")
        check(s)
        if len(data) != 512:
            raise ValueError(name)
        host = link.transfer("ВЫВОД " + name, data, len(data), delay=1)
        received = link.transfer("ВВОД " + name, host, len(data), delay=2)
        for op in ["read", "write"]:
            stream = bytes(
                v for d, a, v in link.events if link.slot(int(a, 8)) == 127 and d == op
            )
            if stream != data:
                raise ValueError(op)
        s, _, after = runs.run(name + "-load", contacts(reload), tape=received)
        check(s, tail=tail)
        if after != data:
            raise ValueError("media changed")
        runs.records[-1]["hostEvents"] = link.events
    for opts, error, count in [
        ({"delay": 4}, TimeoutError, 0),
        ({"connected": False}, TimeoutError, 0),
        ({"disconnect_at": 2}, TimeoutError, 2),
        ({}, EOFError, 3),
    ]:
        link = Link()
        try:
            link.transfer("ВВОД М", b"abc", 4, **opts)
        except error as exc:
            if exc.args[1] != count:
                raise
        else:
            raise ValueError("fault missing")
        link.transfer("ВВОД М", b"abcd"[count:], 4 - count)
        if bytes(v for op, _, v in link.events if op == "write") != b"abcd":
            raise ValueError("reconnect")
        runs.records[-1].setdefault("faults", []).append(link.events)
    runs.save("rostov-bus")


if __name__ == "__main__":
    verify()
