"""Score fixed ROMs, then evaluate the selected engine on fresh inputs."""

import hashlib
import json
import random
from pathlib import Path
from statistics import geometric_mean as mean
from ..fast.bench import CASES, EX, oracle, benchmark
from ..trainer import upper_rom, contacts, program
from ..console import display
from ..credits import listing
from .profile import run, images, measure, OUT
from .language import Program
from .bytecode import ENGINES
from .numeric import mandelbrot, decimal
from .micro import micro
from .circuit import replay

FAMILIES = dict(
    arithmetic=["sum", "multiply", "fibonacci"],
    control=["gcd", "primes"],
    arrays=["bubble", "copy", "checksum", "sieve"],
)
HOLDOUT = dict(
    sum=[(21,)], gcd=[(97, 13)], fibonacci=[(10,)], sieve=[(50,)], bubble=[(9,)]
)


def trainer_source(name, args, lang):
    if name == "sieve":
        if args != (50,):
            raise ValueError("the trainer listing counts through 50")
        return listing(Path(f"examples/trainer/{lang.lower()}-primes.txt"))
    n = args[0]
    variables = "I,A"
    if name == "sum":
        alg = f"A:=0;\nFOR I:=1 STEP 1 UNTIL {n} DO A:=A+I"
        fort = f"A=0.\nDO1I=1,{n}\n1A=A+I"
    elif name == "fibonacci":
        variables += ",B,T"
        alg = f"A:=0;B:=1;\nFOR I:=1 STEP 1 UNTIL {n} DO\nBEGIN T:=A+B;A:=B;B:=T END"
        fort = f"A=0.\nB=1.\nDO1I=1,{n}\nT=A+B\nA=B\n1B=T"
    else:
        variables += ",B"
        alg = f"A:={n};B:={args[1]};"
        fort = f"A={n}.\nB={args[1]}.\n"
        if name == "multiply":
            alg += "A:=A*B"
            fort += "A=A*B"
        elif name == "gcd":
            alg += "\nFOR I:=1 WHILE A#B DO\nIF A>B THEN A:=A-B ELSE B:=B-A"
            fort += "1IF(A=B)GO TO3\nIF(A<B)GO TO2\nA=A-B\nGO TO1\n2B=B-A\nGO TO1\n3CONTINUE"
        else:
            raise ValueError(name)
    if lang == "ALGOL":
        return f"BEGIN\nINTEGER {variables};\n{alg};\nВЫВОД(A)\nEND"
    return f"PROGRAM\n{fort}\nWRITE(7,4)A\n4FORMAT(F8.1)\nSTOP\nEND"


def trainer(name, args, lang):
    src = trainer_source(name, args, lang)
    expected = oracle(name, args, [])
    algol = lang == "ALGOL"
    keys = bytes(contacts(program(src) + "<DISPLAY>"))
    _, _, ev = run((upper_rom(), bytes([1]) * 16384, {}), bytes(4096), "trainer", keys)
    screen = display(bytes(c for c, t in ev["D"]))
    start = ev["T"][0]
    stop = next(row for row in ev["T"] if row[1] == (0xE7 if algol else 0xE6))
    result = screen.split("!0003 RUN")[-1].split("!0017 STOP")[0].strip()
    if (
        start[:2] != (168, 139 if algol else 224)
        or any(c != 3 for c, _ in ev["D"][start[2] : stop[2]])
        or "!0017 STOP" not in screen
        or result != (f"A={expected}" if algol else f"{expected}.0")
    ):
        raise ValueError((start, stop, result[-60:]))
    return dict(
        ticks=stop[3] - start[3],
        instructions=stop[4] - start[4],
        source=src,
        result=result,
        start=start,
        stop=stop,
    )


def cases(inputs, engines, baseline):
    rows = {}
    for name, args_list in inputs.items():
        p = Program((EX / (name + ".fast")).read_text())
        rng = random.Random(1256)
        data = bytes(
            rng.randrange(100 if name == "bubble" else 256) for _ in range(256)
        )
        arrays = {k: data for k in ("data", "source") if k in p.arrays}
        for args in args_list:
            key = "-".join(map(str, (name, *args)))
            folder = OUT / key
            folder.mkdir(exist_ok=True)
            base = baseline[key] if baseline else benchmark(name, args, folder / key)
            row = {
                tag: {
                    k: b[k]
                    for k in ("ticks", "instructions", "rom", "cells", "depth")
                    if k in b
                }
                for tag, b in base.items()
                if tag in ("asm", "O2", "П7")
            }
            if name in ("sum", "multiply", "gcd", "fibonacci") or key == "sieve-50":
                for lang in ("ALGOL", "FORTRAN"):
                    row[lang] = trainer(name, args, lang)
            for e in engines:
                row[e], out = measure(p, e, p.memory(args, arrays), folder)
                expected = oracle(name, args, data)
                if name in ("bubble", "copy"):
                    address = 256 * p.arrays["data" if name == "bubble" else "dest"][0]
                    actual = list(out[address : address + len(expected)])
                else:
                    actual = out[256 + p.result]
                if actual != expected:
                    raise ValueError((key, e, actual, expected))
            rows[key] = row
    return rows


def rank(rows):
    scores = {}
    for e in ENGINES:
        kernels = {
            name: mean(
                row[e]["ticks"] / row["asm"]["ticks"]
                for key, row in rows.items()
                if key.split("-")[0] == name
            )
            for name in CASES
        }
        groups = {
            family: mean(kernels[k] for k in names)
            for family, names in FAMILIES.items()
        }
        scores[e] = dict(
            **groups,
            score=mean(groups.values()),
            bytes=mean(row[e]["bytes"] for row in rows.values()),
            rom=next(iter(rows.values()))[e]["rom"],
        )
    best = min(v["score"] for v in scores.values())
    winner = min(
        (e for e in ENGINES if scores[e]["score"] <= best * 1.05),
        key=lambda e: (scores[e]["bytes"], scores[e]["rom"]),
    )
    return winner, scores


def main():
    images()
    baseline = json.loads(Path("build/fast/bench/results.json").read_text())
    rows = cases(CASES, ENGINES, baseline["rows"])
    winner, scores = rank(rows)
    print(winner, scores[winner], flush=True)
    holdout = cases(HOLDOUT, [winner], None)
    results = dict(
        winner=winner,
        scores=scores,
        rows=rows,
        holdout=holdout,
        mandelbrot=mandelbrot(winner),
    )
    results.update(
        decimal=decimal(winner, baseline["decimal"]),
        micro=micro(),
        core=baseline["core"],
        functionalSha256=baseline["functionalSha256"],
        firmware={
            **baseline["firmware"],
            "trainer": hashlib.sha256(bytes(upper_rom())).hexdigest(),
        },
        engines={
            e: hashlib.sha256((OUT / (e + ".rom")).read_bytes()).hexdigest()
            for e in ENGINES
        },
        circuit={
            e: replay(e, (EX / "sum.fast").read_text(), (5,), 15) for e in ENGINES
        },
    )
    (OUT / "results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
