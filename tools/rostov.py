"""Rostov p.126. Keep the hypothetical host transport outside both CPUs."""

from .literature_run import Runs, contacts, example


class Link:
    STATUS, DATA = 0o164374, 0o164376

    def __init__(self):
        self.events = []

    def transfer(
        self, operation, payload, expected, *, delay=0, connected=True, budget=4
    ):
        # Only register locations and transfer directions are historical.
        # Samples use logical states, never invented hardware bit encodings.
        for tick in range(budget):
            status = "absent" if not connected else "busy" if tick < delay else "ready"
            self.events.append((operation, oct(self.STATUS), status))
            if status == "ready":
                break
        else:
            raise TimeoutError(operation)
        if len(payload) != expected:
            raise EOFError(operation)
        self.events.append((operation, oct(self.DATA), payload.hex()))
        return payload


def verify(compare=False):
    runs = Runs(compare)
    link = Link()
    init = ["#СЕЛЕКТ(1,0,10)", "#СЕЛЕКТ(12,32,0)", "#32=>И12", "#11=>И14", "#32=>И13"]
    for op, stmt in [
        ("send", "F07"),
        ("receive", "F08"),
        ("read-program", "ВВОДП(,)"),
        ("write-program", "ВЫВОДП(,)"),
        ("read-array", "ВВОДМ(,,,СА00,1)"),
        ("write-array", "ВЫВОДМ(,,,СА00,1)"),
    ]:
        gap = op == "write-array"
        lines = init if stmt.startswith("F") else [init[1]]
        screen, _, _ = runs.run(op, contacts(lines + ["#" + stmt, "СЧЕТ"]), gap=gap)
        if not gap and "OШИБKA 43" not in screen:
            raise ValueError(screen)
        runs.records[-1]["operator"] = stmt
        site = {
            "send": "1F26",
            "receive": "1F35",
            "read-program": "3F00",
            "write-program": "3F7E",
            "read-array": "3757",
        }.get(op)
        if site and site not in runs.records[-1]["sites"]:
            raise ValueError(f"{op}: expected {site}")

    for key, extra, expected in [
        ("poll", ["#F08", "#ПЕЧАТЬ(И15,)"], "2"),
        (
            "read",
            [
                "#ВВОДМ(,,,СА00,2)",
                "#STR(СА00,3,2)=>СА04",
                "#F02(СА04,1,А01,1,50)",
                "#ПЕЧАТЬ(А01,)",
            ],
            "2.0000000",
        ),
    ]:
        item = example(
            "link-" + key,
            "rostov",
            "I/O · " + ("F07 and F08" if key == "poll" else "Read a sample"),
            init + ["#F07"] + extra,
            [],
            expected,
            "Reconstruction · device 32 ADC surrogate. Rostov lists the operators but omits the controller protocol.",
        )
        item["adc"] = True
        screen, _, _ = runs.run(item["id"], item["contacts"], adc=True)
        if (
            "OШИБKA" in screen
            or screen.split(":CЧET")[-1].strip().rstrip(":").strip() != expected
        ):
            raise ValueError(screen)
        runs.examples.append(item)

    # Real program bytes cross the host model between two cold П7 sessions.
    _, _, program = runs.run(
        "record", contacts(["#123=>А00", "#ПЕЧАТЬ(А00,)", "ВЫВОДП(,)"]), tape=b""
    )
    if not program or len(program) % 256:
        raise ValueError("program image")
    for kind, payload in (("П", program), ("М", bytes(range(256)) * 2)):
        stored = link.transfer("ВЫВОД " + kind, payload, len(payload), delay=2)
        returned = link.transfer("ВВОД " + kind, stored, len(payload))
        if returned != payload:
            raise ValueError("round trip")
        if kind == "П":
            screen, _, _ = runs.run(
                "reload", contacts(["ВВОДП(,)", "СЧЕТ"]), tape=returned
            )
            if "123.00000" not in screen or "OШИБKA" in screen:
                raise ValueError(screen)
    for options, error in [
        ({"connected": False}, TimeoutError),
        ({"delay": 4}, TimeoutError),
        ({}, EOFError),
    ]:
        try:
            link.transfer("ВВОД М", b"x", 2, **options)
        except error:
            continue
        raise ValueError("missing fault")
    runs.records[-1]["hostEvents"] = link.events
    runs.save("rostov")
