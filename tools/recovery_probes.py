"""Small contrasts independent of both published coverage baselines."""

from . import circuit_library as circuit
from .console import encode
from .firmware_trace import OUT, run
from .trainer_cases import Case, expression
from .trainer_coverage import execute, read_events


def check(item, trainer, steps, events, required):
    for pc in required:
        if ("P", pc) not in events:
            raise ValueError(f"{item['id']} missed {pc:04X}")
    if not circuit.replay(item, trainer, steps)["matched"]:
        raise ValueError(f"circuit mismatch for {item['id']}")
    print(item["id"], steps, "matched")


def main():
    circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    for i, (lines, result, required) in enumerate(
        [
            (["ЛИСТ"], "=2912", [0x1E13, 0x1E23, 0x1E30, 0x1E3A]),
            (["#9+3=>А00", "ЛИСТ"], "=2908", [0x1E30, 0x1E3A]),
            (["#12.5+3.5=>А00", "#ПЕЧАТЬ(А00,)", "СЧЕТ"], "16.000000", [0x3865]),
            (["#9/0=>А00", "СЧЕТ"], "OШИБKA 25", [0x13D8]),
            (["#9SQR=>А10", "#ПЕЧАТЬ(А10,)", "СЧЕТ"], "3.0000000", [0x1E3A]),
        ]
    ):
        item = {
            "id": f"recovery-p7-{i}",
            "contacts": b" ".join(map(encode, lines)).decode().split(),
        }
        trial = run(("p7", item, "probe"))
        if result not in trial["text"]:
            raise ValueError(trial)
        events = read_events(OUT / "p7" / trial["name"])
        check(item, False, trial["steps"], events, required)
    for lang in ["a", "f"]:
        for i, (expr, expected, site) in enumerate(
            [
                ("(12.5+3.5)*2.0", 32, 0x32F4),
                ("1.0/8.0", 0.125, 0x38FA),
                ("2.0**3", 8, 0x38FA),
                ("0**(-1)", 0, 0x38FA),
            ]
        ):
            error = "0115" if lang == "a" and i == 3 else ""
            case = Case(
                f"recovery-{lang}-{i}",
                lang,
                expression(lang, expr),
                (expected,),
                error=error,
            )
            steps, events = execute(case, True)
            item = {"id": case.name, "contacts": case.stream()}
            check(item, True, steps, events, [0x28DD, site, 0x0D4B])


if __name__ == "__main__":
    main()
