"""Compare converter profiles against identical free-running sources on stock П7."""

import json
from pathlib import Path
import subprocess
import sys

from . import analog_loader as lab

ROOT = Path("build/fidelity")
MODELS = ("ideal", "sar", "sar-tolerance")


def block(data, model, start, phase, drift, edge=False):
    expected = lab.frame(data)
    path = lab.pcm(
        "grid",
        lab.encode_levels(expected),
        start,
        phase=phase,
        drift=drift,
    )
    row, events, ram = lab.capture(
        None, lab.RX, VOLTAGE=path, ANALOG_MODEL=model, edge=edge
    )
    got = lab.sample_values(events)
    errors = [i for i in range(127) if got[i] != expected[i] * 10]
    exact = expected[:-1][::-1] in ram
    if not errors and not (row["ok"] and exact):
        raise ValueError(row)
    return dict(
        phaseTicks=phase,
        drift=drift,
        errors=len(errors),
        first=errors[0] if errors else None,
        accepted=row["ok"],
        exact=exact,
        seconds=row["seconds"],
        circuit=edge,
    )


def program(model, baseline):
    n = baseline["lines"]
    label = f"rows-{n}"
    raw = lab.OUT / (label + ".tap")
    listing, expected, start = lab.prepare(label, raw)
    if start != baseline["startTicks"]:
        raise ValueError("receiver timing changed")
    path = lab.OUT / (label + ".mv")
    sequence = listing + ["F04(2)", "СБРОС", *lab.LOAD]
    screen, events, times, _, _ = lab.run(
        model + "-" + label,
        sequence,
        VOLTAGE=path,
        ANALOG_MODEL=model,
        limit=20000000,
        TAPE_MODEL="physical",
        edge=n == 2,
    )
    reads = lab.reads(events)
    got = bytes(x[5] for x in reads[1::2])
    valid = got == expected and all(x[5] == 0 for x in reads[::2])
    loaded = screen.endswith(" 5.0000000\n\r:") and "OШИБKA" not in screen
    if loaded and not valid:
        raise ValueError("unexpected program acceptance")
    last = sum(len(lab.encode(x).split()) for x in sequence[:-2])
    seconds = (
        (times[last][0] - times[baseline["contacts"] - 1][0]) / 1e7 if loaded else None
    )
    if loaded and seconds != baseline["totalSeconds"]:
        raise ValueError("check timing drift")
    return dict(
        lines=n,
        exact=valid,
        loaded=loaded,
        seconds=seconds,
        cassette=baseline["loadSeconds"],
        circuit=n == 2,
        screen=screen[-80:],
    )


def replay(model, reference):
    data = bytes.fromhex(reference["payload"])
    start = reference["receiver"]["startTicks"]
    grid = [
        block(data, model, start, p, d, not (p or d))
        for d in (-0.001, 0, 0.001)
        for p in (-800, -400, 0, 400, 800)
    ]
    if not all(
        row["exact"] and row["accepted"] for row in grid if not row["phaseTicks"]
    ):
        raise ValueError("nominal frame")
    damaged, _, _ = lab.capture(
        None, lab.RX, VOLTAGE=lab.OUT / "corrupt.mv", ANALOG_MODEL=model
    )
    if "BAD BLOCK" not in damaged["screen"]:
        raise ValueError("checksum control")
    _, events, *_ = lab.run(
        model + "-projection",
        lab.DIRECT[:6],
        limit=250000,
        VOLTAGE=lab.OUT / "projected.mv",
        ANALOG_MODEL=model,
        edge=True,
    )
    got = bytes(x[5] for x in lab.reads(events)[:256])
    raw = (lab.OUT / "calibration.tap").read_bytes()
    if len(got) != 256 or got == raw[:256] or any(v & 126 for v in got[::2]):
        raise ValueError("high byte control")
    staged = {}
    for label, _ in lab.programs():
        image = (lab.OUT / (label + ".tap")).read_bytes()
        s, e, _, _, m = lab.run(
            None,
            lab.staging_lines(image),
            VOLTAGE=lab.OUT / (label + "-stage.mv"),
            ANALOG_MODEL=model,
            limit=12000000,
        )
        staged[label] = dict(
            complete=s.endswith("STAGED\n\r:"),
            exact=m[768 : 768 + len(image)][::-1] == image,
            bytesRead=len(lab.reads(e)) // 2,
        )
    return dict(
        grid=grid,
        projection=got[:25].hex(),
        staged=staged,
        stress=lab.stress(data, start, model),
        symbols=lab.audio_trials(start, model),
        programs=[program(model, b) for b in reference["bridges"]],
    )


def main():
    if sys.argv[1:] == ["export"]:
        result = json.loads((ROOT / "loader.json").read_text())
        example = json.loads((ROOT / "converter.json").read_text())["example"]
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        audit = json.loads(Path("build/revision/report.json").read_text())
        if not all(
            p["exact"] and p["loaded"]
            for stats in result.values()
            for p in stats["programs"]
        ):
            raise ValueError("unverified program transfer")
        flags = {
            k: dict(matches=row["powerRuns"], differences=row["disagreements"])
            for k, row in audit["flag-report"].items()
        }
        profiles = {
            m: dict(
                trace=example[m],
                grid=result[m]["grid"],
                late=result[m]["stress"]["late"],
                programs=result[m]["programs"],
            )
            for m in MODELS
        }
        (ROOT / "example.json").write_text(
            json.dumps(
                dict(revision=revision, profiles=profiles, flags=flags),
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        return
    ROOT.mkdir(exist_ok=True, parents=True)
    reference = json.loads((lab.OUT / "report.json").read_text())
    result = {}
    for model in MODELS:
        result[model] = replay(model, reference)
        print(model, [p["loaded"] for p in result[model]["programs"]], flush=True)
    (ROOT / "loader.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
