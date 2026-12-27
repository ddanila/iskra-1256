"""Generate fresh tapes in П7, record synthetic audio and compare ROM replays."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from .cassette import ROOT, encode, recover
from .console import command, display
from .console import encode as contacts
from .credits import listing


def session(keys, **options):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update({"ISKRA_" + k: str(v) for k, v in options.items()})
    p = subprocess.run(
        command(),
        input=b"".join(map(contacts, keys)),
        env=env,
        capture_output=True,
        timeout=60,
        check=False,
    )
    if p.returncode or "OШИБKA" in display(p.stdout):
        raise ValueError(
            (keys[-4:], p.returncode, display(p.stdout)[-120:], p.stderr[-180:])
        )
    return p.stdout, p.stderr.decode()


def replay(folder, name, keys, kib=4, rally=0):
    opts = {"RAM_KIB": kib, "RALLY": rally} if rally else {"RAM_KIB": kib}
    original = folder / (name + ".tap")
    wav = folder / (name + ".wav")
    restored = folder / (name + ".decoded.tap")
    if name == "string":
        program = ['"TEST"=>СА01', "ВЫВОДА(,СА01,1)"]
        commands = ["ВВОДА(,СА02,1)", "ПЕЧАТЬ(СА02,)"]
    else:
        if name == "arithmetic":
            program = ["#372*123=>А00", "#ПЕЧАТЬ(А00,)"]
        else:
            lines = listing(ROOT / "software" / (name + ".txt")).splitlines()
            program = lines[: lines.index("СЧЕТ")]
        program = program + ["ВЫВОДП(,)"]
        commands = ["ВВОДП(,)", "СЧЕТ", *keys]
    session(program, TAPE_OUT=original, TAPE_MODEL="transport", **opts)
    data = original.read_bytes()
    meta = encode(data, wav, analog=True, drift=0.02, noise=0.015, skew=65)
    decoded, report = recover(wav)
    if decoded != data:
        raise ValueError((name, report["errors"][:4], report["candidates"][:1]))
    restored.write_bytes(decoded)
    before, _ = session(commands, TAPE_IN=original, **opts)
    after, clock = session(commands, TAPE_IN=restored, TAPE_MODEL="transport", **opts)
    assert before == after and f"position={len(data)} " in clock
    expected = {
        "arithmetic": "45756.000",
        "string": "TEST",
        "treasure-island": "*<08>",
        "ochko": "500.00",
        "pong": "#--#",
        "bega": "БИЛETOB      5",
        "piton": "Ж<08>",
    }
    assert expected[name] in display(after), name
    return {
        "name": name,
        "kib": kib,
        "zones": meta["zones"],
        "tap": meta["sha256"],
        "output": hashlib.sha256(after).hexdigest(),
        "clock": clock.splitlines()[-1],
    }


def main():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for args in [
            ("arithmetic", []),
            ("string", []),
            ("treasure-island", ["123", "@06060202"]),
            ("ochko", ["1234567", "ДА"]),
            ("pong", ["АЛЕКС", "ИРА", "@01"], 4, 1),
            ("bega", ["1256", "9", "2", "1", "<", "3", "0"]),
            ("piton", ["@" + "01" * 4 + "04" * 14], 8),
        ]:
            rows.append(replay(Path(tmp), *args))
            print("PASS", args[0], rows[-1]["zones"], "zones", flush=True)
    (ROOT / "build/cassette/replay.json").write_text(
        json.dumps(
            {
                "profile": "Synthetic CRB playback pulses, MSB first, even parity, 48 kHz, seed 1256",
                "noise": 0.015,
                "drift": 0.02,
                "skew_us": 65,
                "cases": rows,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
