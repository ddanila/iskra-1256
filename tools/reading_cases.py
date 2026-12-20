"""Cold-start readings shared by the search, audit, reader and browser."""

import hashlib
import json
from pathlib import Path

from . import p7_keys, p7_printer, p7_quotes
from .console import display, encode
from .trainer_cases import Case, expression

# Keep each source and expected output in plain text. The audit independently
# checks the encoded contacts and the two model transcripts against saved hashes.
TRAINER = json.loads(
    (Path(__file__).resolve().parents[1] / "firmware/trainer-replays.json").read_text()
)
P7_LINES = {}
for group in ("quotient", "scientific"):
    path = Path(__file__).resolve().parents[1] / f"firmware/p7-{group}-replays.json"
    examples = json.loads(path.read_text())
    if P7_LINES.keys() & examples.keys():
        raise ValueError(f"duplicate П7 example in {path}")
    P7_LINES.update(examples)

ENTIER = {
    "entier-tail": ("-1.01", "13.0000"),
    "entier-half": ("-1.5", "-2.00000"),
    "entier-whole": ("-1.0", "-1.00000"),
}
CONVERSIONS = {
    "integer-real": ("3/2", "A=1.50000\r\n!0017 STOP"),
    "integer-half": ("1/2", "A=0.0\r\n!0017 STOP"),
    "integer-limit": ("1.0E6", "!0104 ERROR"),
    "floor-limit": ("ENTIER(1.0E6)", "!0130 ERROR"),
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


def substitute_contacts(contacts, changes):
    """Select equivalent keys after tokenization. Check the ROM at audit time."""
    for raw, replacement in changes.items():
        if raw not in contacts or raw == replacement:
            raise ValueError(f"Unused keyboard substitution {raw} to {replacement}")
        for value in (raw, replacement):
            code = int(value, 16)
            if not 0 <= code <= 255 or code & 127 >= 107 or value != f"{code:02x}":
                raise ValueError(f"Outside the key matrix at {value}")
    return [changes.get(raw, raw) for raw in contacts]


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
        for name, (value, _) in CONVERSIONS.items():
            source = (
                expression("a", value)
                if name == "floor-limit"
                else f"BEGIN\nINTEGER I;REAL A;I:={value};A:=I;ВЫВОД(A)\nEND"
            )
            yield {
                "id": name,
                "image": image,
                "ramKiB": 4,
                "contacts": Case(name, "a", source).stream(),
            }
        from .trainer_block import PENDING

        for name, example in TRAINER.items():
            source = example["source"]
            lang = "f" if source.startswith("PROGRAM") else "a"
            reset = False
            if name in PENDING:
                if source != PENDING[name] or example.get("keys") != "<RECORD>":
                    raise ValueError(f"{name} lost its unfinished source")
                case = Case(name, lang, "", keys=source + "<RECORD>")
            elif example.get("partial"):
                # The last contact itself provokes the syntax diagnostic.
                case = Case(name, lang, "", keys=source)
            else:
                # S108 is a dedicated line, outside the encoded key matrix.
                before, reset, after = example.get("keys", "<DISPLAY>").partition("<RESET>")
                case = Case(name, lang, source, keys=before)
            run = {"id": name, "image": image, "ramKiB": 4, "contacts": case.stream()}
            if reset:
                run["contacts"] += ["reset", *Case(name, lang, "", keys=after).stream()]
            if "substitute" in example:
                run["contacts"] = substitute_contacts(run["contacts"], example["substitute"])
            if "keyScan" in example:
                # The test reached through '?' reads the encoded matrix
                # directly. Do not tokenize a second source program.
                base = {"primary": 0, "shifted": 128}[example["keyScan"]]
                if run["contacts"] != ["9f"]:
                    raise ValueError(f"{name} missing the question mark")
                run["contacts"].extend(f"{base + k:02x}" for k in range(107))
            if example.get("disconnected"):
                run["disconnected"] = True
            if example.get("printerDisconnected"):
                run["printerDisconnected"] = True
            if "daro" in example:
                run["daro"] = example["daro"]
            if "p12" in example:
                run["p12"] = example["p12"]
            yield run
    elif image == "p7":
        yield from p7_quotes.runs()
        yield from p7_printer.runs()
        yield from p7_keys.EXAMPLES.values()
        for name, example in P7_LINES.items():
            yield {
                "id": name,
                "image": image,
                "ramKiB": 8,
                "adc": False,
                "contacts": b"".join(map(encode, example["lines"])).decode().split(),
            }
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
    if name in p7_keys.EXAMPLES:
        p7_keys.validate(name, output)
    if name in P7_LINES and display(output) != P7_LINES[name]["display"]:
        raise ValueError(f"{name} immediate display changed")
    if name in p7_printer.EXAMPLES or "paper" in TRAINER.get(name, {}):
        paper = b"" if run.get("printerDisconnected") else (path / "paper").read_bytes()
        if name in p7_printer.EXAMPLES:
            p7_printer.validate(name, output, paper)
        elif paper != TRAINER[name]["paper"].encode("ascii"):
            raise ValueError(f"{name} printer contents changed")
    if name in ENTIER and not display(output).endswith(
        f" A={ENTIER[name][1]}\r\n!0017 STOP\r\n"
    ):
        raise ValueError(f"{name} result changed")
    if name in CONVERSIONS and not display(output).rstrip().endswith(
        CONVERSIONS[name][1]
    ):
        raise ValueError(f"{name} conversion changed")
    if name in TRAINER and "consoleSha256" in TRAINER[name]:
        example = TRAINER[name]
        if (len(output) != example["consoleBytes"]
                or hashlib.sha256(output).hexdigest() != example["consoleSha256"]):
            raise ValueError(f"{name} changed the raw console output")
    if TRAINER.get(name, {}).get("group") == "Key codes in octal":
        # A question mark takes over the keyboard at the cold prompt.
        # $2529 polls for contacts directly, even for command keys.
        first, *data = run["contacts"]
        digits = "".join(f"{int(value, 16):03o} " for value in data)
        digits = "\n".join(digits[i : i + 64] for i in range(0, len(digits), 64))
        if (
            first != "9f"
            or output != ("\x03?\r\n" + digits).encode()
            or display(output).strip().split("\r\n") != TRAINER[name]["output"]
        ):
            raise ValueError(f"{name} changed the raw contact test")
    elif name in TRAINER and "diagnosticCount" in TRAINER[name]:
        # Two rows per error. Most of the messages scroll off the CRT.
        count = TRAINER[name]["diagnosticCount"]
        end = b"!0004 D-RUN" + b"\r\n\r\n!0115 ERROR  " * count + b"\r\n"
        if not output.endswith(end) or output.count(b"\x03") != 1:
            raise ValueError(f"{name} changed the error sequence")
    elif name in TRAINER and "cursorOutput" in TRAINER[name]:
        # Cursor commands overwrite cells. Keep clears visible in this
        # comparison. The browser separately checks the final screen.
        def command(item):
            if isinstance(item, str):
                return item
            if item == {"clear": True}:
                return "<03>"
            return "<01>" + "\n" * item["row"] + "\t" * item["column"]

        expected = "\r\n" + "".join(map(command, TRAINER[name]["cursorOutput"]))
        transcript = "<03>".join(map(display, output.split(b"\x03")))
        if not transcript.endswith(expected):
            raise ValueError(f"{name} cursor sequence changed")
    elif name in TRAINER and "outputBeforeDisplay" in TRAINER[name]:
        # A second DISPLAY sends a clear between the field and the STOP report.
        before, clear, after = output.rpartition(b"\x03")
        field = "\r\n" + "\r\n".join(TRAINER[name]["outputBeforeDisplay"])
        report = "\r\n" + "\r\n".join(TRAINER[name]["output"]) + "\r\n"
        if not clear or not display(before).endswith(field) or display(after) != report:
            raise ValueError(f"{name} screen change at DISPLAY changed")
    elif name in TRAINER:
        expected = "\r\n" + "\r\n".join(TRAINER[name]["output"])
        text = display(output).rstrip()
        # The editor repositions its cursor with SOH, LF and tabs on entry errors.
        if TRAINER[name].get("partial"):
            expected += "\r\n<01>"
        if not text.endswith(expected):
            raise ValueError(f"{name} terminal changed: {text[-120:]!r}")
    if run["image"] == "p7" and name.removeprefix("p7-") in p7_quotes.WORDS:
        p7_quotes.validate(name.removeprefix("p7-"), output)
    if name in FIELDS:
        tape = (path / "empty.tap").read_bytes()
        last = b"TWO" if name == "fields-pair" else b"OLD"
        if (
            hashlib.sha256(tape).hexdigest() != run["tapeSha256"]
            or not output.endswith(b"TEST    " + last + b"     \n\r:")
            or ("OШИБKA 46" in display(output)) != (name == "fields-short")
        ):
            raise ValueError(f"{name} record or output changed")
