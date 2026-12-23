"""Reconstruction of ВИМС 249-Ф appendix §§2–3. Synthetic counts only."""

import csv
import itertools
from decimal import Decimal as D

from .literature_run import Runs, contacts, example

STEP = D("0.05")


def background(samples, start=5, factor=D("0.75")):
    """Minimum five-point mean in each degree. Apply the printed signed slope."""
    if (
        start < 5
        or start + len(samples) * STEP > 80
        or len(samples) < 60
        or len(samples) % 20
        or min(samples) < 0
    ):
        raise ValueError(
            "use whole degrees in [5,80), at least three, with nonnegative counts"
        )
    candidates = []
    for i in range(0, len(samples), 20):
        total, center = min(
            (sum(samples[j - 2 : j + 3]), j) for j in range(i + 2, i + 18)
        )
        candidates.append((start + center * STEP, D(total) / 5))
    kept = [candidates[0]]
    pending = []
    for x, y in candidates[1:]:
        a, b = kept[-1]
        slope = (y - b) / (x - a)
        if slope < factor * y.sqrt():
            kept.append((x, y))
            pending.clear()
        else:
            pending.append((slope, x, y))
    if pending:
        kept.append(min(pending)[1:])
    return kept


def scan(samples, width=6, height=3):
    """Report both interpretations of (8), keeping unresolved crests visible."""
    for i in range(1, len(samples) - 1):
        if not samples[i - 1] < samples[i] > samples[i + 1]:
            continue

        def flank(direction, i=i):
            j = i + direction
            crests = []
            while (
                0 <= j + direction < len(samples)
                and samples[j + direction] < samples[j - direction]
            ):
                if samples[j] >= samples[j - direction]:
                    crests.append(j)
                j += direction
            while j != i and samples[j] >= samples[j - direction]:
                j -= direction
            return j, crests

        left, l = flank(-1)
        right, r = flank(1)
        edge = D(samples[left] + samples[right]) / 2
        rise = samples[i] - edge
        limit = height * edge.sqrt()
        wide = right - left > width
        yield {
            "index": i,
            "left": left,
            "right": right,
            "crests": l + r,
            "wide": wide,
            "printed": wide and rise < limit,
            "exceeds": wide and rise > limit,
            "integral": sum(samples[left : right + 1]) - edge,
        }


def intensity(values, mode, n=None):
    if not values or min(values) < 0:
        raise ValueError("invalid interval")
    if mode == 0:
        return D(sum(values)) - D(values[0] + values[-1]) / 2
    if mode == 1 and n and 1 <= n <= len(values):
        return D(sum(sorted(values, reverse=True)[:n]))
    if mode == 2:
        return D(sum(values))
    raise ValueError("unknown mode or invalid n")


def interpolate(left, right, x):
    a, b = map(D, left)
    c, d = map(D, right)
    if not a <= x <= c or a == c:
        raise ValueError("background must bracket the reflection")
    return b + (d - b) * (x - a) / (c - a)


def concentration(k, peak, blank, n, standard, base, m):
    delta = standard - base * m
    if not delta:
        raise ZeroDivisionError("no net standard")
    return D(k) * (peak - blank * n) / delta


def synthetic(peaks):
    values = [100] * 60
    for center, amplitude in peaks:
        for i in range(len(values)):
            values[i] += max(0, 4 - abs(i - center)) * amplitude
    return values


def acquisition(reflections, intervals, standard, repeats=()):
    """Synthetic §3.3–5 console. Angles include the final whole degree."""
    if not 1 <= len(reflections) <= 25 or standard not in range(len(reflections)):
        raise ValueError("invalid array or standard")
    if any(a[0] <= b[0] for a, b in itertools.pairwise(reflections)):
        raise ValueError("d must decrease")
    selected = {}
    readings = []
    log = []
    for repeat, steps in ((False, intervals), (True, repeats)):
        for start, end, counts in steps:
            if not (
                isinstance(start, int)
                and isinstance(end, int)
                and 5 <= start <= end <= 79
                and end - start >= 2
            ):
                raise ValueError("invalid interval")
            if counts is None:
                log.append([start, end, "skip"])
                continue
            if len(counts) != 20 * (end - start + 1):
                raise ValueError("incomplete synthetic scan")
            anchors = background(counts, start)
            for i, (_, _k, mode, n, angle) in enumerate(reflections):
                if not start <= angle < end + 1:
                    continue
                pos = int((angle - start) / STEP)
                # Synthetic fixture supplies the calibrated position instead of a motor.
                if not 4 <= pos < len(counts) - 4:
                    raise ValueError("unbracketed window")
                lower = max(pt for pt in anchors if pt[0] <= angle)
                upper = min(pt for pt in anchors if pt[0] >= angle)
                blank = lower[1] if lower == upper else interpolate(lower, upper, angle)
                window = counts[pos - 4 : pos + 5]
                if mode != 2 and not any(
                    p["index"] == pos and p["wide"] and p["exceeds"]
                    for p in scan(counts)
                ):
                    continue
                total = intensity(window, mode, n)
                net = total - blank * ({0: 8, 1: n, 2: 9}[mode])
                selected[i] = net
                if i == standard:
                    readings.append(net)
            log.append([start, end, "repeat" if repeat else "scan"])
    if not readings:
        raise ValueError("missing standard")
    mean = sum(readings) / len(readings)
    if not mean:
        raise ZeroDivisionError("no net standard")
    return log, {
        i: reflections[i][1] * value / mean
        for i, value in selected.items()
        if i != standard
    }


def stage(name, title, inputs, formula, expected, note, printer=False):
    lines = [f"#Н=>А{i:02}" for i in range(len(inputs))]
    if printer:
        lines += ["#СЕЛЕКТ(3,12,128)"]
    lines += ["#" + formula + "=>А20", "#ПЕЧАТЬ(А20,)"]
    return example(
        "nord-" + name,
        "nord4",
        "НОРД-4 · " + title,
        lines,
        [str(x) for x in inputs],
        str(expected),
        "Reconstruction · synthetic spectrum · " + note,
    )


def verify(compare=False):
    runs = Runs(compare)

    def check(item, value, *, printer=False, exhibit=False):
        screen, paper, _ = runs.run(item["id"], item["contacts"])
        if "OШИБKA" in screen:
            raise ValueError(screen)
        result = paper if printer else screen.rsplit("?", 1)[-1].split()[1]
        # One unit of the last printed place at the default eight significant digits.
        got = D(result.strip())
        if abs(got - value) > D(1).scaleb(max(0, D(value).adjusted()) - 7):
            raise ValueError((item["id"], result, value))
        if exhibit:
            runs.examples.append(item)

    # Table 4 gives no raw counts. Test the net-intensity reading separately.
    with open("examples/nord4/table4.csv") as f:
        rows = list(csv.DictReader(f))
    standard = D(rows[0]["J"])
    for idx, row in enumerate(rows[1:], 2):
        k, peak, printed = map(D, (row["K"], row["J"], row["printed"]))
        value = k * peak / standard
        item = stage(
            f"table-{idx}",
            "Quartz · table 4",
            [k, peak, standard],
            "А00*А01/А02",
            value,
            "Printed p. 10. Assuming net intensities, K × J / Jstd. Row 3 prints 6.0%.",
        )
        item["url"] = item["url"].split("#")[0] + "#page=12"
        item["expected"] = f"{value:.5f}"
        item["corrections"] = item["corrections"].replace(
            "synthetic spectrum", "net intensity hypothesis"
        )
        check(item, value, exhibit=idx == 3)
        runs.records[-1].update(
            printed=row["printed"],
            calculated=str(value),
            withinHalfLastPlace=abs(printed - value) <= D(".05"),
        )
    for name, pair, expected in [
        ("fluorite", ["22.4", "21.4"], "21.9"),
        ("hematite", ["21.2", "19.2"], "20.2"),
        ("barite", ["11.1", "11.4"], "11.25"),
        ("quartz", ["6", "7.1"], "6.55"),
    ]:
        check(
            stage(
                name,
                "Paired reflections",
                pair,
                "(А00+А01)/2",
                expected,
                "Table 4 means",
            ),
            D(expected),
        )
    # Repeated standard, §3.5. Second reading is synthetic.
    check(
        stage(
            "repeat",
            "Repeated standard",
            [1982, 1984],
            "(А00+А01)/2",
            1983,
            "Repeat scan",
        ),
        D(1983),
    )
    for height in (112, 148):
        score = height - 100 - 3 * D(100).sqrt()
        check(
            stage(
                f"height-{height}",
                "Peak threshold",
                [height, 100, 3],
                "А00-А01-А02*А01SQR",
                score,
                "Negative satisfies the printed (8).",
            ),
            score,
        )
    # Two synthetic reflections selected from table 3. Angles are supplied separately.
    reflections = [
        (D("4.26"), D("28.72"), 1, 4, D("6.50")),
        (D("2.55"), 1, 1, 4, D("12.50")),
    ]
    log, values = acquisition(
        reflections,
        [(5, 7, synthetic([(30, 12)])), (8, 10, None), (11, 13, synthetic([(30, 20)]))],
        1,
        [(11, 13, synthetic([(30, 24)]))],
    )
    # Each top four has weights 4,3,3,2 above a blank of 100.
    check(
        stage(
            "rescan",
            "Repeated standard",
            [28.72, 144, 240, 288],
            "А00*А01/((А02+А03)/2)",
            values[0],
            "Repeat the standard. K, net quartz, standard 1, standard 2.",
        ),
        values[0],
        exhibit=True,
    )
    runs.records[-1]["scan"] = log
    flat = synthetic([])
    isolated = synthetic([(30, 12)])
    overlap = synthetic([(28, 12), (33, 10)])
    for name, spectrum in [
        ("flat", flat),
        ("single", isolated),
        ("sloping", list(range(100, 160))),
        ("overlap", overlap),
        ("boundary", synthetic([(0, 8)])),
    ]:
        anchors = background(spectrum)
        peaks = list(scan(spectrum))
        window = spectrum[26:35]
        total = intensity(window, 2)
        item = stage(
            name,
            "Interval sum",
            window,
            "+".join(f"А{i:02}" for i in range(9)),
            total,
            "§2.5 mode 2, nine counts in scan order.",
        )
        check(item, total, exhibit=name == "single")
        runs.records[-1].update(anchors=str(anchors), peaks=str(peaks))
    if len(list(scan(isolated))) != 1 or list(scan(flat)):
        raise ValueError("synthetic control failure")
    examples = [
        (
            "average",
            "Background mean",
            [100] * 5,
            "(А00+А01+А02+А03+А04)/5",
            background(flat)[0][1],
            "§2.3, five adjacent samples.",
        ),
        (
            "background",
            "Background interpolation",
            [5, 100, 7, 110, 6],
            "А01+(А03-А01)/(А02-А00)*(А04-А00)",
            interpolate((5, 100), (7, 110), 6),
            "§2.6, left angle/count, right angle/count, midpoint.",
        ),
        (
            "integral",
            "Peak integral",
            isolated[26:35],
            "+".join(f"А{i:02}" for i in range(9)) + "-(А00+А08)/2",
            intensity(isolated[26:35], 0),
            "§2.4, equation 9.",
        ),
        (
            "strongest",
            "Strongest three",
            [148, 136, 136],
            "А00+А01+А02",
            intensity(isolated[26:35], 1, 3),
            "§2.5, preselected samples.",
        ),
    ]
    for args in examples:
        check(stage(*args), args[4], exhibit=args[0] == "background")
    for name, standard in [("ratio", 1200), ("fraction", 1207), ("zero", 900)]:
        args = [10, intensity(isolated[26:35], 2), 100, 9, standard, 100, 9]
        formula = "А00*(А01-А02*А03)/(А04-А05*А06)"
        info = "§2.6, K, peak sum, background, count, standard sum, background, count."
        if name == "zero":
            item = stage(name, "Zero standard", args, formula, "error 25", info)
            if "OШИБKA 25" not in runs.run(name, item["contacts"])[0]:
                raise ValueError("division diagnostic")
            continue
        value = concentration(*args)
        check(
            stage(name, "Concentration", args, formula, value, info),
            value,
            exhibit=name == "ratio",
        )
        if name == "ratio":
            check(
                stage("paper", "Printer", args, formula, value, info, True),
                value,
                printer=True,
            )

    fields = ['"123"=>СА00', '"456"=>СА01']
    literal = 'ВЫВОД("ИК",СА00,2)'
    if "OШИБKA 1" not in runs.run("literal", contacts(fields + [literal]), tape=b"")[0]:
        raise ValueError("review printed §3.4")
    _, _, tape = runs.run(
        "save-array", contacts(fields + ['ВЫВОДА("ИК",СА00,2)']), tape=b""
    )
    screen, _, _ = runs.run(
        "read-array", contacts(['ВВОДА("ИК",СА00,2)', "ПЕЧАТЬ(СА00,СА01,)"]), tape=tape
    )
    if "123     456" not in screen or "OШИБKA" in screen:
        raise ValueError(screen)
    runs.save("nord4")
