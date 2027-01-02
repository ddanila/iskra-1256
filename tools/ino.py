"""© LLM, Danila Sukharev, 2027. Exporter for П7 lessons from the magazines. Replay before export."""

import json
from pathlib import Path

from . import credits
from .literature_run import Runs, contacts

GUIDE = "https://github.com/ddanila/iskra-1256/blob/main/docs/ino.md"


def lesson(key, title, note, inputs, expected):
    name = f"examples/ino/{key.removesuffix('-equal')}.txt"
    attribution = credits.credit(name)
    lines = credits.listing(credits.ROOT / name).splitlines()
    head = contacts(lines)
    data = dict(
        id="history-" + key,
        title=title,
        lines=lines,
        expected=expected,
        ramKiB=4,
        corrections=note,
        kind=attribution.kind,
        credit=attribution.notice,
        source=attribution.source,
        url=GUIDE + "#" + key,
        contacts=head + contacts(inputs),
    )
    if inputs:
        data.update(inputs=inputs, start=len(head))
    return data


def lessons():
    yield lesson(
        "lottery",
        "Лотерея · Weighted score",
        "Enter earned points and the positive total available. "
        "Four points out of six give a grade of four.",
        ["4", "6"],
        "4.0000000",
    )

    yield lesson(
        "ukhta",
        "Ukhta · Лунолет-1",
        "Vertical manoeuvres after А. Забалуев. Enter three thrust settings. "
        "Our model adds thrust minus 2 to velocity, then velocity to altitude.",
        ["0", "2", "4"],
        "6.0000000 0.0000000",
    )
    yield lesson(
        "kasmon",
        "КАСМОН · One shift",
        "Count answer slots for complete groups. Enter group size, groups per shift "
        "and questions. No patient data or clinical decisions.",
        ["20", "8", "67"],
        "160.00000 10720.000",
    )
    yield lesson(
        "miass",
        "ГРУША · Star closure",
        "П7 translation of the nine teeth. Start at the centre. "
        "Read final heading and residual X and Y in mm.",
        [],
        "-300.00000 0.0000000 0.0000010",
    )

    yield lesson(
        "inpo",
        "ИНПО-86 · Column statistics",
        "Enter three pairs of dimensions. Compute areas, then print their sum, "
        "arithmetic mean and root mean square. Our sample construction data.",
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
            "Enter a, b, e, f, h, i. Both paths share the sum and final quotient. "
            "Only a > b selects multiplication. Keep f and i nonzero.",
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
