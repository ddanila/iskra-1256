"""Reconstructed П7 lessons from Информатика и образование. Replay before export."""

import json
from pathlib import Path

from .literature_run import Runs, contacts

GUIDE = "https://github.com/ddanila/iskra-1256/blob/main/docs/ino.md"


def lesson(key, title, source, note, code, inputs, expected):
    lines = ["#" + line for line in code.splitlines()] + ["СЧЕТ"]
    head = contacts(lines)
    data = dict(
        id="history-" + key,
        title=title,
        lines=lines,
        expected=expected,
        ramKiB=4,
        corrections=note,
        source="Информатика и образование · " + source,
        url=GUIDE + "#" + key,
        contacts=head + contacts(inputs),
    )
    if inputs:
        data.update(inputs=inputs, start=len(head))
    return data


def lessons():
    yield lesson(
        "ukhta",
        "Ukhta · Лунолет-1",
        "О. Туманова, Л. Лихачева · 1986 № 3, 86",
        "Vertical manoeuvres after А. Забалуев. Enter three thrust settings. "
        "Our model adds thrust minus 2 to velocity, then velocity to altitude.",
        """10=>А00
0=>А01
1=>А02
ЦИКЛ(А02,1,3)
Н=>А03
А01+А03-2=>А01
А00+А01=>А00
ПЕЧАТЬ(А00,А01,)
ЦИКЛ*""",
        ["0", "2", "4"],
        "6.0000000 0.0000000",
    )
    yield lesson(
        "kasmon",
        "КАСМОН · One shift",
        "В. Левадный · 1987 № 1, 104",
        "Count answer slots for complete groups. Enter group size, groups per shift "
        "and questions. No patient data or clinical decisions.",
        """Н=>А00
Н=>А01
Н=>А02
А00*А01=>А03
А03*А02=>А04
ПЕЧАТЬ(А03,А04,)""",
        ["20", "8", "67"],
        "160.00000 10720.000",
    )
    yield lesson(
        "miass",
        "ГРУША · Star closure",
        "М. Алексеев, Т. Алексеева · 1988 № 2, 69",
        "П7 translation of the nine teeth. Start at the centre. "
        "Read final heading and residual X and Y in mm.",
        """9=>А00
30=>А01
20=>А02
60=>А03
0=>А04
0=>А05
1=>А06
ЦИКЛ(А06,1,9)
А03*PI/180=>А07
А04+А01*А07SIN=>А04
А05+А01*А07COS=>А05
А03+А02=>А03
А03*PI/180=>А07
А04-А01*А07SIN=>А04
А05-А01*А07COS=>А05
А03-(360/А00+А02)=>А03
ЦИКЛ*
ПЕЧАТЬ(А03,А04,А05,)""",
        [],
        "-300.00000 0.0000000 0.0000010",
    )

    yield lesson(
        "inpo",
        "ИНПО-86 · Column statistics",
        "Е. Большаков, Н. Перцовский, А. Трушников · 1991 № 3, 41",
        "Enter three pairs of dimensions. Compute areas, then print their sum, "
        "arithmetic mean and root mean square. Our sample construction data.",
        """0=>А00
0=>А01
1=>А02
ЦИКЛ(А02,1,3)
Н=>А03
Н=>А04
А03*А04=>А05
А00+А05=>А00
А01+А05*А05=>А01
ЦИКЛ*
А00/3=>А06
А01/3=>А07
А07SQR=>А08
ПЕЧАТЬ(А00,А06,А08,)""",
        ["3", "4", "4", "4", "4", "5"],
        "48.000000 16.000000 16.329932",
    )

    for key, title, first, result in [
        ("minimum", "Product", "5", "8.0000000 18.000000 4.0000000"),
        ("minimum-equal", "Quotient", "3", "6.0000000 2.0000000 4.0000000"),
    ]:
        yield lesson(
            key,
            "ЯМБ · " + title,
            "А. А. Самбиев · 1994 № 1, 86–87, fig. 3",
            "Enter a, b, e, f, h, i. Both paths share the sum and final quotient. "
            "Only a > b selects multiplication. Keep f and i nonzero.",
            """Н=>А00
Н=>А01
Н=>А04
Н=>А05
Н=>А07
Н=>А08
А00+А01=>А02
А00>А01ПЕРЕХ М01
А04/А05=>А03
ПЕРЕХ М02
М01
А04*А05=>А03
М02
А07/А08=>А06
ПЕЧАТЬ(А02,А03,А06,)""",
            [first, "3", "6", "3", "8", "2"],
            result,
        )


def main():
    runs = Runs(compare=True)
    for program in lessons():
        screen, _, _ = runs.run(program["id"], program["contacts"])
        result = screen.split("CЧET")[-1]
        print(program["id"], result)
        if "OШИБKA" in screen or program["expected"] not in result:
            raise ValueError(screen)
        runs.examples.append(program)
    runs.save("ino")
    Path("build/ino.json").write_text(
        json.dumps(runs.examples, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
