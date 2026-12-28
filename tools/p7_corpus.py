"""Capture the actual contact streams (including temporary media) of passing tests."""

import hashlib
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from .console import command, encode

OUT = Path("build/p7/audit")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def collect():
    OUT.mkdir(exist_ok=True, parents=True)
    for name in list(os.environ):
        if name.startswith("ISKRA_"):
            del os.environ[name]
    cases = {}
    seen = set()
    run = subprocess.run

    def capture(args, *pos, name=None, **kw):
        if list(map(str, args)) != list(map(str, command())):
            return run(args, *pos, **kw)
        env = kw.get("env", os.environ)

        def option(key):
            return env.get("ISKRA_" + key)

        def media(key):
            return Path(option(key)).read_bytes() if option(key) else b""

        contacts = kw["input"].split()
        adc = option("ADC")
        data = media("TAPE_IN")
        samples = media("ADC") if adc and adc != "demo" else b""
        result = run(args, *pos, **kw)
        config = [
            int(option("RAM_KIB") or 4),
            int(bool(option("RALLY"))),
            int(bool(option("PRINTER"))),
            2 if samples else int(bool(adc)),
            int(bool(data or option("TAPE_OUT"))),
            0,
        ]
        raw = b" ".join(contacts)
        key = digest(bytes(config) + data + samples + raw)
        if key in seen and not name:
            return result
        seen.add(key)
        name = name or f"probe-{len(cases):03}"
        cases[name] = {
            "config": config,
            "keys": raw.decode(),
            "tape": data.hex(),
            "samples": samples.hex(),
            "display": digest(result.stdout),
            "paper": digest(media("PRINTER")),
            "output": digest(media("TAPE_OUT")) if option("TAPE_OUT") else None,
            "success": result.returncode == 0,
        }
        return result

    # Catalog contact streams and configurations are the exported ones.
    import tempfile

    for item in json.loads(Path("build/workloads.json").read_text())["programs"]:
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(
                os.environ,
                ISKRA_RAM_KIB=str(item.get("ramKiB", 4)),
                ISKRA_LONG_RUN="1",
                ISKRA_PRINTER=tmp + "/paper",
            )
            if item.get("adc"):
                env["ISKRA_ADC"] = "demo"
            if item.get("emptyTape"):
                env["ISKRA_TAPE_OUT"] = tmp + "/cards.tap"
            if item.get("rally"):
                env["ISKRA_RALLY"] = "1"
            capture(
                command(),
                name=item["id"],
                env=env,
                input=" ".join(item["contacts"]).encode(),
                capture_output=True,
                check=True,
            )
    with patch.object(subprocess, "run", capture):
        for suite in ("test_compatibility.py", "test_media.py"):
            tests = unittest.defaultTestLoader.discover("tests", pattern=suite)
            if not unittest.TextTestRunner().run(tests).wasSuccessful():
                raise RuntimeError(suite)
    for fmt in (40, 50):
        sign = 128 if fmt == 40 else 32768
        for n in (0, 1, -1, sign - 1, 1 - sign, sign):
            literal = str(abs(n)) + ("ЗН" if n < 0 else "")
            src = f"#СЕЛЕКТ(1,8,16)\n#{literal}=>А00\n#F03(А00,1,СА00,1,{fmt})\n#ПЕЧАТЬ(СА00,)\nСЧЕТ"
            capture(
                command(),
                name=f"f03-{fmt}-{n}",
                input=b"".join(map(encode, src.splitlines())),
                capture_output=True,
            )
    for i, src in enumerate(
        [
            "",
            "СЧЕТ",
            "1",
            "1/0",
            "ПРОГР",
            "ПЕРЕХ",
            "ЦИКЛ",
            "СТОП",
            "ВВОД",
            "ВЫВОД",
            "1\nСЧЕТ",
            "ПРОГР\nСТОП\nСЧЕТ",
            "РЕД",
            "@4e",
            "@56 4f",
        ]
    ):
        if i in (7, 11):
            continue  # STOP without a scheduled restart never yields a prompt.
        capture(
            command(),
            name=f"entry-{i}",
            input=b"".join(map(encode, src.splitlines())),
            capture_output=True,
        )
    for name, entry in [("reset", 256), ("synthetic", 0x21F8)]:
        cases[name] = {
            "config": [4, 0, 1, 0, 0, entry],
            "keys": "",
            "tape": "",
            "samples": "",
        }
    (OUT / "cases.json").write_text(json.dumps(cases, indent=2))
    print(len(cases), "workloads")


if __name__ == "__main__":
    collect()
