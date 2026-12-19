"""Matched controls for alternate arithmetic entries and short string records."""

import hashlib

from .console import display, encode
from .trainer_cases import Case, expression

ENTIER = {
    "entier-tail": ("-1.01", "13.0000"),
    "entier-half": ("-1.5", "-2.00000"),
    "entier-whole": ("-1.0", "-1.00000"),
}
FIELDS = {
    "fields-pair": ('"ABC"', 2, 2),
    "fields-short": ("", 1, 2),
    "fields-single": ("", 1, 1),
}
TAPES = {
    1: "0c02ef781ffe47383c7f93578eda53109477486e845c786e69e28a6356a64973",
    2: "34754c68c7443a764f7c9b5eb3631567241914135e927f842f49f4153154d044",
}


def runs(image):
    if image == "trainer":
        for name, (value, _) in ENTIER.items():
            source = expression("a", f"ENTIER({value})")
            yield {
                "id": name,
                "image": image,
                "contacts": Case("a", "a", source).stream(),
                "ramKiB": 4,
            }
    elif image == "p7":
        for name, (label, written, requested) in FIELDS.items():
            lines = [
                '"TEST"=>СА01',
                '"TWO"=>СА02',
                '"OLD"=>СА06',
                f"ВЫВОДА({label},СА01,{written})",
                "F04(2)",
                f"ВВОДА({label},СА05,{requested})",
                "ПЕЧАТЬ(СА05,СА06,)",
            ]
            yield {
                "id": name,
                "image": image,
                "ramKiB": 4,
                "emptyTape": True,
                "contacts": b"".join(map(encode, lines)).decode().split(),
                "tapeSha256": TAPES[written],
            }


def validate(run, output, path):
    name = run["id"]
    if name in ENTIER and not display(output).endswith(
        f" A={ENTIER[name][1]}\r\n!0017 STOP\r\n"
    ):
        raise ValueError(f"{name} result changed")
    if name in FIELDS:
        tape = (path / "empty.tap").read_bytes()
        last = b"TWO" if name == "fields-pair" else b"OLD"
        if (
            hashlib.sha256(tape).hexdigest() != run["tapeSha256"]
            or not output.endswith(b"TEST    " + last + b"     \n\r:")
            or ("OШИБKA 46" in display(output)) != (name == "fields-short")
        ):
            raise ValueError(f"{name} record or output changed")
