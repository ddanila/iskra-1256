"""Reproduce the two short decimal layouts using ROM assignment writes."""

import json
from decimal import Decimal as D
from decimal import localcontext

from .console import encode
from .interpreters import OUT, replay
from .trainer_cases import Case, algol, candidates, fortran


def decode(image, raw):
    if image not in ("p7", "trainer") or len(raw) != (5 if image == "p7" else 4):
        raise ValueError("wrong layout")
    ordered = raw[::-1] if image == "p7" else raw
    digits = ordered[:-1].hex()
    sign = ordered[-1] & 128
    exp = ordered[-1] & 127
    if exp == 64 and image == "trainer" and int(digits, 16) == 0:
        return D("-0" if sign else 0)
    if exp == 64 and not sign and int(digits, 16) == 0:
        return D(0)
    if (exp == 64 and image == "p7") or not digits.isdigit() or digits[0] == "0":
        raise ValueError("not a normalized short decimal")
    return D(
        (
            int(bool(sign)),
            tuple(map(int, digits)),
            (exp if exp < 64 else exp - 128) - len(digits) + 1,
        )
    )


def pack(image, value):
    if (
        image not in ("p7", "trainer")
        or not value.is_finite()
        or (image == "p7" and value.is_zero() and value.is_signed())
    ):
        raise ValueError("unverified number")
    width = 8 if image == "p7" else 6
    exp = value.adjusted()
    digits = "".join(map(str, value.as_tuple().digits)).rstrip("0")
    if not value:
        header = 192 if value.is_signed() else 64
    elif len(digits) > width or not (-64 if image == "trainer" else -63) <= exp <= 63:
        raise ValueError("not exactly representable")
    else:
        header = (exp & 127) | (128 if value.is_signed() else 0)
    raw = bytes.fromhex(digits.ljust(width, "0")) + bytes([header])
    return raw[::-1] if image == "p7" else raw


def capture(image, path, steps):
    sites = {0x1791} if image == "p7" else {0x3E55, 0x3E83}
    addresses = (
        {0x1590, 0x167B, 0x168F, 0x39F1, 0x3E6A, 0x3E7D, 0x3EC6, 0x3DBB, 0x2E39, 0x3C74}
        if image == "p7"
        else {
            0x854,
            0x302,
            0x334,
            0x0308,
            0x032A,
            0x0337,
            0x1F5,
            0x930,
            0x955,
            0x738,
            0x7A1,
            0x7A5,
            0x7A2,
            0x8A3,
            0x3CE,
            0x3EA,
            0x640,
            0x5E5,
            0x5E6,
            0x89B,
        }
    )
    high, low = (0x39FD, 0x39FB) if image == "p7" else (0x93A, 0x938)
    reader = 0x39F1 if image == "p7" else 0x1F5
    selectors = []
    pending = None
    addresses.update({low, high})
    ops = {}
    stores = []
    table = {}
    assignment_pc = 0x17A0 if image == "p7" else 0x3E84
    expected_ptr = None
    regs = {}
    address_regs = (0x19, 0x1A) if image == "p7" else (0x1A, 0x19)
    step = 0
    with path.open() as stream:
        for line in stream:
            if line.startswith("K "):
                continue
            step += 1
            pc = int(line.partition(" ")[0])
            r = list(map(int, line.split()))
            if pc == assignment_pc:
                lo, hi = address_regs
                expected_ptr = regs[hi] * 256 + regs[lo] - (5 if image == "p7" else 3)
                if image == "trainer" and regs[0x5B] != 6:
                    raise ValueError("unexpected precision")
            if r[2] < 3:
                for j in range(7, len(r), 5):
                    if r[j] == 1 and r[j + 1] < 0x60:
                        regs[r[j + 1]] = r[j + 4]
            if pc not in sites and pc not in addresses:
                continue
            if pc == reader:
                pending = (r[7], r[8])
            if pc in (low, high) and pending:
                slot, pair = pending
                selected = pair >> 4 if pc == high else pair & 15
                if selected != r[4] & 255:
                    raise ValueError((step, pc, pair, selected))
                selectors.append([step, slot, int(pc == low), selected])
                pending = None
            if r[2] == 4:
                table.setdefault((pc, r[7]), [step, pc, r[7], r[8]])
            if pc in sites:
                if r[-5] != 1:
                    raise ValueError("unexpected writer")
                stores.append([step, pc, r[-4], r[-1]])
            else:
                point = ops.setdefault((pc, r[1]), [step, pc, r[1], 0])
                point[-1] += 1
    n = 5 if image == "p7" else 4
    last = stores[-n:]
    if (
        step != steps
        or len(last) != n
        or expected_ptr != last[0][2]
        or any(v[2] != last[0][2] + i for i, v in enumerate(last))
        or (image == "trainer" and last[-1][1] != 0x3E83)
    ):
        raise ValueError(("missing assignment", last))
    raw = bytes(v[3] for v in last)
    value = decode(image, raw)
    if pack(image, value) != raw:
        raise ValueError(raw)
    return {
        "stores": last,
        "selectors": selectors,
        "tables": list(table.values()),
        "value": str(value.normalize()),
        "operations": list(ops.values()),
    }


def trial(lang, name, expr):
    image = "p7" if lang == "p" else "trainer"
    if lang == "p":
        lines = ["#" + expr + "=>А00", "#ПЕЧАТЬ(А00,)", "СЧЕТ"]
        keys = b"".join(map(encode, lines)).decode().split()
        src = "\n".join(lines)
    else:
        src = algol("A:=" + expr) if lang == "a" else fortran("A=" + expr)
        keys = Case(name, lang, src).stream()
    data = replay(image, "num-" + name, keys, lambda path, n: capture(image, path, n))
    result = data["screen"].strip().splitlines()[-2].strip().removeprefix("A=")
    shown = D(result)
    if abs(D(data["value"]) - shown) > D(1).scaleb(shown.as_tuple().exponent):
        raise ValueError((name, data["value"], result))
    print(name, expr, data["value"], result, flush=True)
    return {**data, "source": src, "output": result}


def series(x, cos=False):
    """Sine and cosine on the small test arguments, including 64 radians."""
    with localcontext() as ctx:
        ctx.prec = 96
        term = D(1) if cos else x
        total = term
        for n in range(1, 240):
            j = 2 * n + int(not cos)
            term *= -x * x / (j * (j - 1))
            total += term
        return total


def atan_small(x):
    return sum((-1) ** i * x ** (2 * i + 1) / (2 * i + 1) for i in range(100))


def references():
    with localcontext() as ctx:
        ctx.prec = 50
        quarter = 4 * atan_small(D("0.2")) - atan_small(1 / D(239))
        return {
            17: series(42 - series(D(9), True)),
            19: quarter + series(D(4)),
            231: series(1 / series(D(6))),
            278: series(D(64), True) - (2 * quarter - atan_small(D(".25")) - 1),
            359: series(series(D(6)) - 28),
        }


PARTS = {
    17: ["COS(9.0)", "42.0-COS(9.0)"],
    19: ["ARCTAN(SIGN(4.0))", "SIN(9.0-5.0)"],
    231: ["SIN(6.0)", "1.0/SIN(6.0)"],
    278: ["COS(64.0)", "ARCTAN(4.0)-SIGN(4.0)"],
    359: ["SIN(6.0)", "SIN(6.0)-28.0"],
}


def main():
    from . import circuit_library as circuit

    circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    report = {"p7": {}, "trainer": {}}
    for lang in "paf":
        target = report["p7" if lang == "p" else "trainer"]
        for i, x in enumerate(
            [
                "0",
                "1",
                "0.1",
                "0.01",
                "0.00001",
                "0.00999",
                "123.45",
                "1000",
                "999999",
                "3-9",
                "9.1+3",
                "9*3",
                "1/3" if lang == "p" else "1.0/3.0",
                "9/3",
                "9-9",
                "1.0-0.99999",
                "9SQR" if lang == "p" else "SQRT(9.0)",
                "9SIN" if lang == "p" else "SIN(9.0)",
                "9LN" if lang == "p" else "LN(9.0)",
            ]
        ):
            key = f"{lang}-{i}"
            target[key] = trial(lang, key, x)
        for i, x in enumerate(
            ["9COS", "1EXP", "9^2", "9^3", "2SQR", "1/7", "1/6", "1/8", "3/2"]
            if lang == "p"
            else [
                "COS(9.0)",
                "EXP(1.0)",
                "9.0**2",
                "9.0**3",
                "SQRT(2.0)",
                "1.0/7.0",
                "1.0/6.0",
                "1.0/8.0",
                "3.0/2.0",
                "ARCTAN(1.0)",
                "ARCSIN(0.5)",
                "ARCCOS(0.5)",
                "SH(0.5)",
                "CH(0.5)",
                "TH(0.5)",
                "TAN(0.5)",
                "-0.01",
            ]
        ):
            key = f"{lang}-math-{i}"
            target[key] = trial(lang, key, x)
        for i, x in enumerate(
            ["0ЗН", "1.23456789"]
            if lang == "p"
            else ["-0.0", "1.0E-64", "1.0E63", "1.0E-63/10.0", "1.234565", "1.234569"]
        ):
            key = f"{lang}-edge-{i}"
            target[key] = trial(lang, key, x)
        if lang != "p":
            for j, (x, expected) in enumerate(
                [("1.0E63*10.0", "0117"), ("1.0E-63/100.0", "0127")]
            ):
                key = f"{lang}-error-{j}"
                src = algol("A:=" + x) if lang == "a" else fortran("A=" + x)
                keys = Case(key, lang, src).stream()
                result = replay("trainer", "limit-" + key, keys, lambda path, n: {})
                if "!" + expected + " ERROR" not in result["screen"]:
                    raise ValueError(key)
                target[key] = {**result, "source": src, "output": "ERROR " + expected}
    refs = references()
    for i, c in enumerate(candidates(1987, 512)):
        if i not in refs:
            continue
        expr = (
            c.source.split("A:=" if c.lang == "a" else "A=")[1]
            .splitlines()[0]
            .rstrip(";")
        )
        if abs(float(refs[i]) - c.expected[0]) > 1e-13:
            raise ValueError(i)
        key = f"search-1987-{i}"
        run = trial(c.lang, key, expr)
        run["reference"] = str(refs[i])
        run["parts"] = [
            trial(c.lang, key + "-" + str(j), x) for j, x in enumerate(PARTS[i])
        ]
        left, right = [r["value"] for r in run["parts"]]
        retry = (
            f"SIN({right})"
            if i in (17, 231, 359)
            else f"({left}){'+' if i == 19 else '-'}({right})"
        )
        run["retry"] = trial(c.lang, key + "-repeat", retry)
        run["reproduced"] = run["retry"]["value"] == run["value"]
        if not run["reproduced"]:
            raise ValueError(f"{key} intermediate replay changed")
        report["trainer"][key] = run
    for lang in "paf":
        samples = report["p7" if lang == "p" else "trainer"]
        expected = {
            "0": "0",
            "6": "123.45",
            "9": "-6",
            "14": "0",
            "15": "0.00001",
            "16": "3",
            "math-3": "729",
            "math-6": "0.16666667" if lang == "p" else "0.166667",
        }
        expected.update(
            {"edge-0": "0", "edge-1": "1.2345678"}
            if lang == "p"
            else {
                "edge-0": "-0",
                "edge-1": "1E-64",
                "edge-2": "1E+63",
                "edge-3": "1E-64",
                "edge-4": "1.23456",
                "edge-5": "1.23456",
            }
        )
        for suffix, value in expected.items():
            name = lang + "-" + suffix
            if samples[name]["value"] != value:
                raise ValueError((name, value))
    for key, p7 in report["p7"].items():
        if not p7["selectors"]:
            continue
        for lang in "af":
            other = report["trainer"][lang + key[1:]]

            def stream(run, base):
                return [
                    (a - base, half, value) for _, a, half, value in run["selectors"]
                ]

            same = stream(p7, 0x3900) == stream(other, 0x103)
            if same != (key != "p-math-3"):
                raise ValueError(f"{key} selector comparison changed")
            other["matchesP7"] = same
            p7.setdefault("trainer", {})[lang] = same
            print(
                "selectors",
                key,
                lang,
                len(p7["selectors"]),
                len(other["selectors"]),
                same,
                flush=True,
            )
    for image, runs in report.items():
        p = OUT / (image + ".json")
        d = json.loads(p.read_text())
        d["numbers"] = runs
        p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
