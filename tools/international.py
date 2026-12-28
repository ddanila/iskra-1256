"""Small keyboard reconstructions of the published measurement methods."""

import cmath
import hashlib
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path

from .literature_run import OUT, Runs, contacts

SOURCES = json.loads(Path("docs/international.json").read_text())
# Melkikh et al., fig. 6. The status line is separate from the table.
GERMANIUM = [
    (21, 1220),
    (25, 1000),
    (30, 700),
    (35, 500),
    (40, 390),
    (45, 330),
    (50, 280),
    (55, 240),
    (60, 170),
    (65, 160),
]
# Ivashov et al., printed p. 153, table 1, water content (mean column).
WATER = [
    (1, 68.78),
    (3, 68.45),
    (5, 67.63),
    (7, 66.91),
    (9, 66.57),
    (11, 66.27),
    (13, 65.95),
    (15, 65.52),
    (17, 65.09),
    (20, 64.65),
]
# Synthetic instruments. Each pair is one latched measurement.
FIELD = [(3, 4), (6, 2), (1, 3)]
DENSITY = [160, 96, 64, 48, 40]
TRACE = [12, 22, 32, 62, 132, 72, 37, 22, 12]
ZERO = 2
# Synthetic ИТ-3 temperatures in hundredths of °C, plus a water channel.
TEMPERATURE = [190, 220, 230, 210, 200, 175, 175, 200]
LIQUID = [2, 3, 7, 9, 5, 4, 6, 8]


# The Reading Room sometimes serves a landing page at the PDF URL.
# This copy was independently checked against the pinned release digest.
MIRRORS = {
    "smirnov": "https://documents2.theblackvault.com/documents/cia/stargate/STARGATE%20%232%20174/Part0002/CIA-RDP96-00792R000500560007-5.pdf"
}


def archive(fetch=False):
    from .archive import download

    errors = []
    for key, row in SOURCES.items():
        path = OUT / row["file"]
        if "sha256" not in row:
            print(key, "reference only")
            continue
        if fetch and path.suffix == ".pdf" and not path.exists():
            path.parent.mkdir(exist_ok=True, parents=True)
            try:
                download(
                    "literature/" + row["file"][:-4],
                    MIRRORS.get(key, row["url"]),
                    row["sha256"],
                    strict=True,
                )
            except (subprocess.CalledProcessError, SystemExit) as exc:
                errors.append(f"{path}: {exc}")
                continue
        if path.suffix == ".html" and not path.exists():
            print(key, "optional web snapshot unavailable")
            continue
        if not path.is_file():
            errors.append(f"{path}: missing pinned edition")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            errors.append(f"{path}: wrong SHA-256")
        else:
            print(path, "verified")
    if errors:
        raise SystemExit("\n".join(errors))


def band_gap(rows):
    if len(rows) < 2 or any(
        not math.isfinite(t) or not math.isfinite(r) or t <= -273.15 or r <= 0
        for t, r in rows
    ):
        raise ValueError("absolute temperature and resistance must be positive")
    x, y = zip(*[(1 / (t + 273.15), math.log(r)) for t, r in rows])
    return 2 * 0.0000862 * statistics.linear_regression(x, y).slope


def rate(samples, dt):
    if (
        not math.isfinite(dt)
        or dt <= 0
        or len(samples) < 3
        or not all(map(math.isfinite, samples))
    ):
        raise ValueError("positive interval and at least three readings required")
    mid = [(i + 0.5) * dt for i in range(len(samples) - 1)]
    return -statistics.linear_regression(
        mid, [math.log(a - b) for a, b in zip(samples, samples[1:])]
    ).slope


def pattern(pairs):
    field = [complex(x, y) for x, y in pairs]
    return [
        abs(sum(v * cmath.exp(1j * i * step) for i, v in enumerate(field)))
        for step in (0, math.pi)
    ]


def acquire(samples, zero, step_mv=10, period_us=150):
    """Synthetic drift channel followed by one measurement per position."""
    if step_mv not in (1, 10) or period_us < 150 or not samples:
        raise ValueError("allow 100 µs for switching and 50 µs for conversion")
    if any(not isinstance(v, int) or abs(v) > 500 for v in [zero, *samples]):
        raise ValueError("outside the selected nominal range")
    return [(i * period_us, 4 * i, (v - zero) * step_mv) for i, v in enumerate(samples)]


def align(a, b):
    if len(a) < 5 or len(a) != len(b) or len(set(a)) == 1 or len(set(b)) == 1:
        raise ValueError("two nonconstant traces of equal length required")
    # Same central window for each candidate, so edges cannot win by length.
    lag = max(
        (-1, 0, 1),
        key=lambda d: statistics.correlation(a[1:-1], b[1 + d : len(b) - 1 + d]),
    )
    return lag, [(x + b[i + lag]) / 2 for i, x in enumerate(a) if 0 <= i + lag < len(b)]


def antenna_samples(pulses, pairs):
    """Sample coordinates are latched by trigger number, even at irregular times."""
    if (
        len(pulses) != len(pairs)
        or any(t < 0 for t in pulses)
        or any(b - a < 100 for a, b in zip(pulses, pulses[1:]))
    ):
        raise ValueError("two 50 µs conversions per trigger in this fixture")
    return [
        (n, t, abs(complex(x, y)), cmath.phase(complex(x, y)))
        for n, (t, (x, y)) in enumerate(zip(pulses, pairs), 1)
    ]


def recorder(cue, channels):
    """Two deterministic event streams sampled at one millisecond intervals."""
    if (
        len(channels) != 2
        or len(channels[0]) != len(channels[1])
        or not 0 <= cue < len(channels[0])
    ):
        raise ValueError("expected two synchronous channels and a cue")
    try:
        return [next(i for i, v in enumerate(row[cue:]) if v >= 1) for row in channels]
    except StopIteration:
        raise TimeoutError("no event after cue") from None


def calibration(density):
    # Synthetic step wedge, sampled at the spacing in the paper.
    return 1 + 2 * density + 3 * density**2 + 4 * density**3


def thermals(temp, water):
    """Contiguous deviations from the pass mean. Keep first tied extremum."""
    if not temp or len(temp) != len(water):
        raise ValueError("one water reading per temperature")
    baseline = statistics.mean(temp)
    result = []
    start = None
    for i, t in enumerate([*temp, baseline]):
        if abs(t - baseline) > 10:
            if start is None:
                start = i
        elif start is not None:
            peak = max(range(start, i), key=lambda j: abs(temp[j] - baseline))
            result.append(
                (start, i - 1, peak, temp[peak] - baseline, max(water[start:i]))
            )
            start = None
    return result


def exhibits():
    points = acquire(TRACE, ZERO)
    mv = [v for _, _, v in points]
    shifted = [90] + [x + 10 for x in mv[:-1]]
    lag, mean = align(mv, shifted)
    return dict(
        germanium=GERMANIUM,
        bandGap=band_gap(GERMANIUM),
        scanner=points,
        raw=TRACE,
        zero=ZERO,
        shifted=shifted,
        lag=lag,
        average=mean,
        calibration=[(i * 0.012, calibration(i * 0.012)) for i in range(11)],
        field=FIELD,
        triggers=antenna_samples([0, 160, 410], FIELD),
        water=WATER,
        clouds=dict(
            samples=TEMPERATURE,
            liquid=LIQUID,
            hz=1.8,
            regions=thermals(TEMPERATURE, LIQUID),
        ),
    )


def regression(n, x, y):
    # Centre x before accumulation to avoid subtracting two large nearly equal sums.
    return [
        "0=>А24",
        "0=>А25",
        "0=>А26",
        "0=>А27",
        "0=>И00",
        "М00",
        "АИ00=>А20",
        "И00+1=>И00",
        "АИ00=>А21",
        "И00+1=>И00",
        x + "=>А22",
        y + "=>А23",
        "А24+А22=>А24",
        "А25+А23=>А25",
        "А26+А22*А22=>А26",
        "А27+А22*А23=>А27",
        f"И00<{2 * n}ПЕРЕХ М00",
        f"({n}*А27-А24*А25)/({n}*А26-А24*А24)=>А28",
    ]


def verify(runs, program):
    def run(key, source, title, body, values, want, note, **kw):
        program(runs, key, source, title, body, values, want, note, **kw)

    fit = regression(10, "1000/(А20+273.15)-3", "А21LN")
    run(
        "germanium",
        "resistor",
        "Germanium · band gap",
        fit + ["А28*0.1724=>А29", "ПЕЧАТЬ(А29,)"],
        [v for pair in GERMANIUM for v in pair],
        [band_gap(GERMANIUM)],
        "Ten °C, Ω pairs from fig. 6. Positive resistance, different temperatures. Result in eV.",
    )
    x, y = zip(*WATER)
    run(
        "moisture",
        "hides",
        "Storage · water loss",
        regression(10, "А20", "А21") + ["ПЕЧАТЬ(А28,)"],
        [v for pair in WATER for v in pair],
        [statistics.linear_regression(x, y).slope],
        "Ten day, water % pairs from table 1. Slope in percentage points per day.",
    )
    run(
        "kinetics",
        "tartu",
        "Tartu · first-order rate",
        [f"(А0{i}-А0{i + 1})LN=>А1{i}" for i in range(4)]
        + ["(3*А10+А11-А12-3*А13)/(10*А05)=>А14", "ПЕЧАТЬ(А14,)"],
        DENSITY + [2],
        [rate(DENSITY, 2)],
        "Five decreasing synthetic density readings and a positive time step. Rate per time unit.",
    )
    run(
        "aperture",
        "antenna",
        "Antenna · field samples",
        [
            "(А00^2+А01^2)SQR=>А10",
            "(А01/А00)ARCTAN=>А11",
            "А00+А02+А04=>А12",
            "А01+А03+А05=>А13",
            "А12-2*А02=>А14",
            "А13-2*А03=>А15",
            "(А12^2+А13^2)SQR=>А16",
            "(А14^2+А15^2)SQR=>А17",
            "ПЕЧАТЬ(А10,А11,А16,А17,)",
        ],
        [v for pair in FIELD for v in pair],
        [5, math.atan2(4, 3), *pattern(FIELD)],
        "Three synthetic real, imaginary pairs. First real component positive. First magnitude and phase (rad), then two array magnitudes.",
    )
    scanner = [
        "0=>И00",
        "0=>А12",
        "М00",
        "(АИ00-А09)*А10=>А11",
        "А12+А11=>А12",
        "И00+1=>И00",
        "И00<9ПЕРЕХ М00",
        "А12/9=>А13",
        "(А03+А04+А05-3*А09)*А10/3=>А14",
        "ПЕЧАТЬ(А13,А14,)",
    ]
    data = exhibits()
    mv = [v for _, _, v in data["scanner"]]
    for kib in (4, 64):
        target = runs if kib == 4 else Runs()
        program(
            target,
            "scanner" if kib == 4 else "scanner-64",
            "crimea",
            "Crimea · scanner",
            scanner,
            TRACE + [ZERO, 10],
            [statistics.mean(mv), statistics.mean(mv[3:6])],
            "Nine synthetic signal codes, zero code and mV per count (10 or 1). Mean and smoothed centre in mV.",
            show=kib == 4,
            kib=kib,
        )
        if kib == 64:
            runs.records[-1]["functional64"] = target.records[-1]
    run(
        "prominence",
        "solar",
        "Solar spectrum · normalized profile",
        [
            "(А00-А03)/(А04-А03)=>А10",
            "(А01-А03)/(А04-А03)=>А11",
            "(А02-А03)/(А04-А03)=>А12",
            "ПЕЧАТЬ(А10,А11,А12,)",
        ],
        [30, 60, 90, 10, 110],
        [0.2, 0.5, 0.8],
        "Three synthetic intensities, scattered light and maximum. Output before the logarithmic plot.",
    )
    run(
        "wedge",
        "crimea",
        "Crimea · calibration",
        ["А00*0.012=>А05", "((А04*А05+А03)*А05+А02)*А05+А01=>А06", "ПЕЧАТЬ(А05,А06,)"],
        [5, 1, 2, 3, 4],
        [0.06, calibration(0.06)],
        "Table index and four synthetic coefficients, constant first. Returns density and calibration value.",
    )
    regions = thermals(TEMPERATURE, LIQUID)
    run(
        "clouds",
        "clouds",
        "IL-14 · cloud pass",
        [
            "0=>А16",
            "0=>И00",
            "М00",
            "А16+АИ00=>А16",
            "И00+1=>И00",
            "И00<8ПЕРЕХ М00",
            "А16/8=>А16",
            "0=>А17",
            "0=>А18",
            "0=>А19",
            "0=>И00",
            "М01",
            "(АИ00-А16)ABS=>А20",
            "А20>10ПЕРЕХ М02",
            "0=>А19",
            "ПЕРЕХ М04",
            "М02",
            "А19>0ПЕРЕХ М03",
            "А17+1=>А17",
            "1=>А19",
            "М03",
            "И00+8=>И01",
            "АИ01<А18ПЕРЕХ М04",
            "АИ01=>А18",
            "М04",
            "И00+1=>И00",
            "И00<8ПЕРЕХ М01",
            "А16/100=>А21",
            "ПЕЧАТЬ(А21,А17,А18,)",
        ],
        TEMPERATURE + LIQUID,
        [statistics.mean(TEMPERATURE) / 100, len(regions), max(r[-1] for r in regions)],
        "Eight synthetic temperatures (0.01 °C) then eight nonnegative water levels. Mean °C, region count and highest selected level.",
    )
    cue = 100
    channels = [[int(t >= start) for t in range(180)] for start in [125, 160]]
    delays = recorder(cue, channels)
    run(
        "event",
        "smirnov",
        "Recorder · two channels",
        ["А01-А00=>А05", "А02-А00=>А06", "А04-А03=>А07", "ПЕЧАТЬ(А05,А06,А07,)"],
        [cue, 125, 160, 20, 28],
        [*delays, 8],
        "Synthetic cue and two event times in ms, followed by two signal levels. Two delays and level difference.",
    )

    for item in runs.examples:
        if item["id"] in ("history-germanium", "history-aperture"):
            values = item["inputs"].copy()
            logarithm = item["id"] == "history-germanium"
            values[1 if logarithm else 0] = "0"
            code = 28 if logarithm else 25
            screen, _, _ = runs.run(
                item["id"] + "-invalid", contacts(item["lines"] + values)
            )
            if f"OШИБKA {code}\r" not in screen:
                raise ValueError(screen)
            runs.records[-1]["diagnostic"] = str(code)
    # Exercise the actual П7 device error independently of keyboard replays.
    probe = [
        "#СЕЛЕКТ(1,0,10)",
        "#СЕЛЕКТ(12,32,0)",
        "#32=>И12",
        "#11=>И14",
        "#32=>И13",
        "#F07",
        "СЧЕТ",
    ]
    screen, _, _ = runs.run("scanner-disconnected", contacts(probe))
    if "OШИБKA 43" not in screen:
        raise ValueError(screen)
    runs.records[-1]["diagnostic"] = "43"


if __name__ == "__main__":
    archive("--fetch" in sys.argv)
