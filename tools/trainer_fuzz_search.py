"""Campaign-wide feedback for the stock keyboard trainer."""

import random
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import trainer_explore as old
from . import trainer_fuzz_probe as fp
from .trainer_cases import Case, expression
from .trainer_rom import require

ROUND = 512


def grammar(rng, lang):
    a = rng.choice(["0", "1", "9", "21", "22", "99", "219", "220", "255", "9999999999"])
    b = rng.choice(["0", "1", "-1", "1.E-63", "9.E63", "1.", ""])
    term = rng.choice(
        [
            a + "*" + b,
            "(" + a + "/" + b + ")",
            "ENTIER(-" + a + "." + b + ")",
            "SQRT(" + b + ")",
        ]
    )
    if lang == "a":
        source = rng.choice(
            [
                expression("a", term),
                f"BEGIN ARRAY X[1:{a}]; X[{b}]:={term}; END",
                f"BEGIN REAL A; BEGIN A:={term} END; ВЫВОД(A) END",
                f"BEGIN PROCEDURE P(X); VALUE X; REAL X; X:=X+1; P({a}); END",
            ]
        )
    else:
        source = rng.choice(
            [
                expression("f", term),
                f"PROGRAM\nA={term}\nWRITE(7,1)A\n1FORMAT(F{a}.1)\nSTOP\nEND",
                f"PROGRAM\nDO1I=1,{a}\n1CONTINUE\nGO TO({a},1),I\n{a}STOP\nEND",
                f"PROGRAM\nDIMENSION X({a})\nX({b})={term}\nEND",
            ]
        )
    keys = Case(
        "fuzz",
        lang,
        source,
        keys=rng.choice(["<DISPLAY>", "<RUN>", "<D-RUN><DISPLAY>"]),
    ).stream()
    if rng.randrange(3) == 0:
        del keys[rng.randrange(len(keys)) :]
    return keys


def mutate(parent, other, rng):
    keys = list(parent)
    i = rng.randrange(len(keys) + 1)
    j = i + rng.randint(1, 8)
    kind = rng.choice(
        [
            "contact",
            "contact",
            "swap",
            "splice",
            "edit",
            "arithmetic",
            "interrupt",
            "a",
            "f",
            "delete",
        ]
    )
    if kind == "contact":
        keys = old.mutate(keys, rng)
    elif kind == "swap":
        keys[i:j] = reversed(keys[i:j])
    elif kind == "splice":
        keys[i:] = other[rng.randrange(len(other) + 1) :]
    elif kind == "edit":
        keys[i:j] = rng.choice(
            [["24", "50", "50"], ["25"], ["23", "24"], ["4f", "50", "51"]]
        )
    elif kind == "arithmetic":
        keys[i:j] = [rng.choice(["00", "01", "09", "0a", "0b", "0e"])] * rng.randint(
            2, 20
        )
    elif kind == "interrupt":
        keys[i:j] = rng.choice([["4d@6000"], ["53@6000"], ["reset"], ["4e", "4b"]])
    elif kind == "delete":
        del keys[i:j]
    else:
        keys[i:j] = grammar(rng, kind)
    return keys[:384], kind


def seeds():
    return sorted(
        {tuple(r["contacts"]) for r in fp.groups()["4 KiB keyboard"]}
        | {tuple(p.case.stream()) for p in fp.tr.trainer_prefixes.examples()}
    )


def priority(k):
    t, _p, _x, _y = fp.unpack(k)
    return "GOALBTCRXEF".index(t) if t in "GOALBTCRXEF" else 20


def plan(state, deck, n):
    rng = random.Random((state["seed"] << 32) + state["trials"])
    owners = state["owners"]
    pool = sorted(owners, key=int)
    weights = [(13 - priority(int(k))) / state["freq"][k] ** 0.5 for k in pool]
    # A single long excursion into ROM data can produce thousands of
    # correlated features. Keep its witnesses without starving fast seeds.
    long = [i for i, k in enumerate(pool) if owners[k]["steps"] > 1000000]
    if len(long) > 32 and len(long) < len(pool):
        for i in long:
            weights[i] *= 1 / len(long)
    parents = rng.choices(pool, weights=weights, k=n) if pool else []
    rows = []
    for i in range(n):
        q = rng.randrange(10)
        if q == 9:
            keys = [
                f"{rng.randrange(107) + 128 * rng.randrange(2):02x}"
                for _ in range(rng.randint(1, 20))
            ]
            kind = "random"
        else:
            parent = (
                owners[parents[i]]["contacts"] if q < 7 and pool else rng.choice(deck)
            )
            keys, kind = mutate(parent, rng.choice(deck), rng)
        rows.append((keys, kind))
    return sorted(rows)


def initial(seed, stamp):
    return {
        "seed": seed,
        "stamp": stamp,
        "trials": 0,
        "owners": {},
        "freq": {},
        "outcomes": {},
        "operators": {},
        "yield": {},
        "exceptions": {},
        "shared": 0,
        "growth": [],
        "seconds": 0,
    }


def update(state, rows, results):
    owners = state["owners"]
    freq = Counter(state["freq"])
    outcomes = Counter(state["outcomes"])
    operators = Counter(state["operators"])
    gains = Counter(state["yield"])
    for (keys, kind), r in zip(rows, results, strict=True):
        status = r["status"]
        outcomes[status] += 1
        operators[kind] += 1
        state["shared"] += r["shared"]
        case = {"contacts": keys, "status": status, "steps": r["steps"], "pc": r["pc"]}
        if status != "wait":
            signature = f"{status}-{r['pc']:04x}"
            exceptions = state["exceptions"]
            if signature not in exceptions or len(keys) < len(
                exceptions[signature]["contacts"]
            ):
                exceptions[signature] = case
        for feature, step in r["features"].items():
            k = str(feature)
            freq[k] += 1
            prev = owners.get(k)
            if not prev:
                gains[kind] += 1
            if not prev or (len(keys), step) < (len(prev["contacts"]), prev["step"]):
                owners[k] = {**case, "step": step}
    state.update(freq=dict(freq), operators=dict(operators), outcomes=dict(outcomes))
    state["yield"] = dict(gains)
    state["trials"] += len(rows)
    state["growth"].append([state["trials"], len(owners)])


def campaign(base, jobs, seed, count, resume=False, root=fp.ROOT):
    deck = seeds()
    stamp = fp.identity(
        [base["stamp"], fp.digest(Path(__file__)), fp.digest(Path(old.__file__)), deck]
    )
    folder = root / f"stock-{seed}"
    path = folder / "state.json"
    state = initial(seed, stamp)
    if resume:
        state = fp.read(path)
        require(state["stamp"] == stamp, "changed campaign inputs")
        require(count >= state["trials"], "cannot shrink a resumed campaign")
        if state["trials"] % ROUND and count > state["trials"]:
            state = fp.read(folder / "previous.json")
            require(state["stamp"] == stamp, "stale partial round")
    known = fp.pack(set().union(*base["groups"].values()))

    def batch(rows):
        return fp.probe([{"contacts": k} for k, _ in rows], known)

    with ThreadPoolExecutor(jobs) as pool:
        while state["trials"] < count:
            start = time.monotonic()
            n = min(ROUND, count - state["trials"])
            if n < ROUND:
                fp.write(folder / "previous.json", state)
            rows = plan(state, deck, n)
            results = [
                v
                for part in pool.map(batch, [rows[i : i + 64] for i in range(0, n, 64)])
                for v in part
            ]
            update(state, rows, results)
            state["seconds"] += time.monotonic() - start
            fp.write(path, state)
            if state["trials"] % 4096 == 0 or state["trials"] == count:
                print(
                    seed,
                    state["trials"],
                    len(state["owners"]),
                    state["outcomes"],
                    round(state["seconds"], 2),
                    flush=True,
                )
    return state
