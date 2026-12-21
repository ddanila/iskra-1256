"""Small independent П7 reconstructions for 249-Ф §§3.1–3.6."""

from .cassette_grammar import ARRAY, check
from .literature_run import Runs, contacts


def verify(compare=True):
    runs = Runs(compare)

    def trial(name, lines, tail=":", paper="", tape=None):
        s, p, t = runs.run(name, contacts(lines), tape=tape)
        check(s, tail=tail)
        if p != paper:
            raise ValueError((s, p))
        return t

    tape = trial("ik-save", ARRAY, tape=b"")
    # One synthetic ИК record. The selected index is echoed separately.
    setup = [
        '#ПЕЧАТЬ("ИК",)',
        "#Н=>А00",
        "#А00=0ПЕРЕХ М01",
        '#ВВОДА("ИК",СА00,2)',
        "#ПЕЧАТЬ(СА00,СА01,)",
        "#ПЕРЕХ М02",
        "#М01",
        "#НС=>СА00",
        "#НС=>СА01",
        "#М02",
        '#ПЕЧАТЬ("T,F,S,K",)',
    ]
    setup += [f"#Н=>А0{i}" for i in range(1, 5)]
    setup += [
        '#ПЕЧАТЬ("УСТ.УГОЛ",)',
        "#НС=>СА02",
        "#СЕЛЕКТ(3,12,128)",
        "#ПЕЧАТЬ(СА00,СА01,)",
        "#ПЕЧАТЬ(А00,А01,А02,А03,А04,)",
        "СЧЕТ",
    ]
    for number in [0, 1, 255]:
        inputs = (
            [str(number)]
            + ([] if number else ["AB", "CD"])
            + ["2", "0.75", "3", "6", "@51"]
        )
        paper = f"AB      CD      \n\r {number:.{7 - len(str(number)) + 1}f} 2.0000000 0.7500000 3.0000000 6.0000000\n\r"
        trial(
            "setup-" + str(number),
            setup + inputs,
            "T,F,S,K\n\r?2\r\n?0.75\r\n?3\r\n?6\r\nУCT.УГOЛ\n\r?\r\n:",
            paper,
            tape,
        )
        if runs.records[-1]["tape"][1] != (512 if number else 0):
            raise ValueError("wrong input path")

    repeat = [
        "#П01",
        '#ПЕЧАТЬ("DONE",)',
        "#П14",
        '#ПЕЧАТЬ("RESET",)',
        "#П02",
        '#ПЕЧАТЬ("ПОВТОР С ГР.ПО",)',
        "#Н=>А00",
        "#Н=>А01",
        '#ПЕЧАТЬ("0-Р,1-А",)',
        "#Н=>А02",
        "#А02=1ПЕРЕХ М03",
        '#ПЕЧАТЬ("УСТ.УГОЛ",)',
        "#НС=>СА00",
        "#М03",
        "#ПЕЧАТЬ(А00,А01,И09,)",
    ]
    for auto in [0, 1]:
        keys = (
            ["9=>И09", "@68", "0=>И09", "@5c", "5", "25", str(auto)]
            + ([] if auto else ["@51"])
            + ["@5b"]
        )
        trial(
            "repeat-" + str(auto),
            repeat + keys,
            "?"
            + str(auto)
            + "\r\n"
            + ("" if auto else "УCT.УГOЛ\n\r?\r\n")
            + " 5.0000000 25.000000  0\n\r:\r\nDONE\n\r:",
        )
        if "\r\nRESET\n\r:" not in runs.records[-1]["screen"]:
            raise ValueError("missing П14")
    lines = (
        ['#ПЕЧАТЬ("NO",)']
        + ["#1=>А00"] * 78
        + ["#ПЕЧАТЬ(А01,)", "7=>А01", "СЧЕТ 80", "СЧЕТ 80"]
    )
    trial("restart", lines, ":CЧET 80\r\n 7.0000000\n\r" * 2 + ":")
    runs.save("nord4-operator")


if __name__ == "__main__":
    verify()
