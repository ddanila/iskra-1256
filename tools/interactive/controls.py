"""Measure resident code on the same initial data as the FAST controls."""

import random
from bisect import bisect_right
from collections import Counter
from functools import cache
from statistics import geometric_mean as mean

from .. import assembler
from ..fast.bench import CASES, oracle
from .bench import FAMILIES, HOLDOUT
from .console_rom import RAM, build, routines
from .examples import program
from .profile import run
from .session import keys

# Input cells, result cell (or array) and complete computation.
KERNELS = {
    "sum": ("N", "X", "X=0;FOR I=1 UNTIL N;X=X+I;END"),
    "multiply": ("AB", "X", "X=A*B"),
    "gcd": ("AB", "A", "WHILE A#B;IF A>B;A=A-B;ELSE;B=B-A;END;END"),
    "fibonacci": ("N", "A", "A=0;B=1;FOR I=1 UNTIL N;T=A+B;A=B;B=T;END"),
    "primes": (
        "N",
        "C",
        "C=0;WHILE N>=2;D=N-1;WHILE D>1;R=N;WHILE R>=D;R=R-D;END;IF R=0;D=0;ELSE;D=D-1;END;END;C=C+D;N=N-1;END",
    ),
    "sieve": (
        "N",
        "C",
        "C=0;FOR I=2 UNTIL N;IF A[I]=0;C=C+1;J=I+I;WHILE J<=N;A[J]=1;J=J+I;END;END;END",
    ),
    "checksum": ("", "S", "BYTE S;S=0;FOR I=0 UNTIL 255;S=S+A[I];END"),
    "copy": ("", None, "FOR I=0 UNTIL 255;B[I]=A[I];END"),
    "bubble": (
        "N",
        None,
        "WHILE N>1;I=1;WHILE I<N;J=I-1;IF A[J]>A[I];T=A[J];A[J]=A[I];A[I]=T;END;I=I+1;END;N=N-1;END",
    ),
}


def slot(name):
    return 256 + 2 * (ord(name) - 65)


def images(firmware=None):
    src, (data, mask, symbols) = firmware or build()
    # The observer always powers up at address zero. Use a single transfer
    # instead of cold boot to resume the translator's RAM at DISPATCH.
    jump = src.replace(
        "entry:\nST A0\n", "entry:\nDISPATCH page(dispatch)\n.byte lo(dispatch)\n"
    )
    rom, kind, _, _, names = assembler.assemble(jump)
    if bytes(rom[256:]) != data[256:] or names["DISPATCH"] != symbols["DISPATCH"]:
        raise ValueError("control transfer relocated the runtime")
    return (
        (data, mask, dict(symbols, DONE=symbols["DISPATCH"])),
        (rom, kind, dict(names, DONE=names["VM_HALT"])),
    )


def translate(image, listing):
    _, initial, _ = run(image, bytes(4096), "demo", bytes(keys(listing + "<RUN>")))
    if not initial[RAM["valid"]] or initial[RAM["err"]]:
        raise ValueError(listing)
    return bytearray(initial)


@cache
def routine_map():
    # The assembler places one contiguous block per routine.
    symbols = build()[1][2]
    starts = sorted((symbols[k.upper()], k) for k, _ in routines())
    return tuple(zip(*starts))


def execute_vm(image, ram):
    stats, out, events = run(image, ram)
    names = image[2]
    profile = {pc: (count, t) for pc, count, t in events["P"]}
    steps, ticks = profile.pop(0)
    if steps != 1 or out[RAM["err"]]:
        raise ValueError("invalid VM execution")
    addresses, labels = routine_map()
    costs = Counter()
    for pc, (_, t) in profile.items():
        costs[labels[bisect_right(addresses, pc) - 1]] += t
    operations = {
        label[8:].lower(): profile[pc][0]
        for label, pc in names.items()
        if label.startswith("GATES_S_") and pc in profile
    }
    return dict(
        ticks=stats["ticks"] - ticks,
        instructions=stats["instructions"] - steps,
        lineChecks=sum(
            t
            for pc, (_, t) in profile.items()
            if names["VM_LINE"] <= pc < names["VM_LINE_RESUME"]
        ),
        opCounts=operations,
        routineTicks=dict(costs.most_common()),
    ), out


def measure(controls):
    translator, vm = images()
    rows = {}
    for name, (params, result, body) in KERNELS.items():
        listing = program(body)
        initial = translate(translator, listing)
        rng = random.Random(1256)
        payload = bytes(
            rng.randrange(100 if name == "bubble" else 256) for _ in range(256)
        )
        for args in CASES[name] + HOLDOUT.get(name, []):
            ram = bytearray(initial)
            if name in ("bubble", "checksum", "copy"):
                ram[1536:1792] = payload
            for var, n in zip(params, args, strict=True):
                ram[slot(var)] = n
            stats, out = execute_vm(vm, ram)
            expected = oracle(name, args, payload)
            if result:
                actual = int.from_bytes(out[slot(result) : slot(result) + 2], "little")
            elif name == "copy":
                actual = list(out[1792:2048])
            else:
                actual = list(out[1536 : 1536 + args[0]])
            if actual != expected:
                raise ValueError((name, args, actual, expected))
            key = "-".join(map(str, (name, *args)))
            base = controls["rows"] if args in CASES[name] else controls["holdout"]
            rows[key] = dict(
                source=listing,
                execution=stats["ticks"],
                lineChecks=stats["lineChecks"],
                **{
                    tag: v["ticks"]
                    for tag, v in base[key].items()
                    if tag in ("asm", "П7", "O2", "ALGOL", "FORTRAN")
                },
            )
    main = {k: rows[k] for k in controls["rows"]}
    kernel = {
        name: mean(
            v["execution"] / v["asm"]
            for k, v in main.items()
            if k.split("-")[0] == name
        )
        for name in CASES
    }
    families = {
        family: mean(kernel[k] for k in group) for family, group in FAMILIES.items()
    }
    return dict(
        cases=rows,
        families=families,
        asmRatio=mean(families.values()),
        p7Speedup=mean(v["П7"] / v["execution"] for v in main.values() if "П7" in v),
    )
