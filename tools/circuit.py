"""Reproduce the two edge boots and independently compare their observable effects."""

import hashlib
import json
import os
import subprocess
import sys
from itertools import zip_longest
from pathlib import Path

OUT = Path("build/circuit")
IMAGES = {"p7": "functional/p7", "trainer": "trainer/rom"}
SEEDS = ["unknown", "00", "ff", "aa", "55", *[f"rng{i}" for i in range(1, 9)]]
STAGES = ["cold", "immediate Reset", "Reset after run"]


def image(name):
    path = Path("build", IMAGES[name] + ".bin")
    data = path.read_bytes() + path.with_name("valid.bin").read_bytes()
    assert len(data) == 32768
    return data


def run(name, seed=1, stage=0, verbose=False, engine="edge", data=None, **options):
    return subprocess.check_output(
        [OUT / engine, name, str(seed), str(stage), str(int(verbose))],
        input=data or image(name),
        env={**os.environ, **options},
    ).decode()


def outcome(log):
    lines = log.split("RESET\n")[-1].splitlines()
    last = lines[-1].split()
    if last[0] == "S":
        return {
            "stop": last[-1],
            "pc": last[1],
            "bus": last[2],
            "retired": int(last[3]),
        }
    assert last[0] == "I" and last[3:] == ["1", "0", "0"]
    return {"stop": "idle", "pc": last[1], "retired": int(last[2])}


def check_prefix(edge, concrete):
    """Check all defined edge bits against one completion of unknown SRAM."""
    a, b = edge.split(), concrete.split()
    assert a[0] == b[0] == "R" and len(a) == len(b)
    for i in (4, 8):
        assert not (int(a[i], 16) ^ int(b[i], 16)) & int(a[i + 1], 16)
    for i in (6, 7):
        assert a[i] == "0" or a[i] == b[i]
    assert a[1:4] == b[1:4] and a[10:20] == b[10:20]
    for x, y in zip(a[21:], b[21:]):
        kind, addr, value, mask, known = x.split(":")
        k, ad, v, m, _ = y.split(":")
        assert (kind, addr, mask) == (k, ad, m)
        assert not (int(value, 16) ^ int(v, 16)) & int(known, 16)


def witnesses(name):
    edge = run(name, 0, 1, True)
    stop = outcome(edge)
    assert stop["stop"] == "P4_D5_condition"
    prefix = [line for line in edge.splitlines() if line.startswith("R ")]
    targets = {}
    for i in (1, 2):
        ref = run(name, i, 1, True, "reference", CIRCUIT_LIMIT=str(len(prefix) + 1))
        lines = [line for line in ref.splitlines() if line.startswith("R ")]
        for a, b in zip_longest(prefix, lines[:-1]):
            check_prefix(a, b)
        branch = lines[-1].split()
        assert branch[1] == stop["pc"]
        targets[SEEDS[i]] = branch[3]
    assert len(set(targets.values())) == 2
    return dict(stop, witnesses=targets)


def startup(case):
    name, i, j = case
    row = {"image": name, "seed": SEEDS[i], "stage": STAGES[j]}
    if not i and j == 1:
        return dict(row, **witnesses(name))
    edge, ref = [
        run(name, i, j, 2, engine, CIRCUIT_LIMIT="14000000", CIRCUIT_CYCLES="1")
        for engine in ("edge", "reference")
    ]
    if edge != ref:
        diff = next(
            (a, b)
            for a, b in zip_longest(edge.splitlines(), ref.splitlines())
            if a != b
        )
        raise ValueError((case, diff))
    row.update(outcome(edge))
    row["digest"] = hashlib.sha256(edge.encode()).hexdigest()
    if j == 2:
        row["before"] = outcome(edge.split("RESET\n")[0])
        assert row["before"]["stop"] == "idle"
    if j == 0:
        assert "\nK " in edge
        row["key"] = True
    period = {("p7", 3, 1): 74, ("p7", 11, 1): 1424}.get(case)
    if period:
        assert row["stop"] == "cycle"
        _, pc, start, length, frames = edge.splitlines()[-2].split()
        assert pc == row["pc"] and int(length) == period and frames == "0"
        row.update(checkpoint=int(start), period=period, frames=int(frames))
    else:
        assert row["stop"] == "idle", row
    return row


def matrix():
    from collections import Counter
    from concurrent.futures import ThreadPoolExecutor

    cases = [
        (name, i, j)
        for name in IMAGES
        for i in range(len(SEEDS))
        for j in range(len(STAGES))
    ]
    with ThreadPoolExecutor(int(os.environ.get("CIRCUIT_JOBS", "6"))) as pool:
        rows = list(pool.map(startup, cases))
    (OUT / "matrix.json").write_text(json.dumps(rows, indent=2))
    print(Counter((r["image"], r["stop"]) for r in rows))


def compare(name):
    edge = run(name, verbose=True)
    ref = run(name, verbose=True, engine="reference")
    for engine, log in [("edge", edge), ("reference", ref)]:
        (OUT / f"{name}-{engine}.txt").write_text(log)
    idle, key, crt, trace = [], [], [], []
    n = unknown_flags = unknown_page = accesses = 0
    history = []
    vectors = []
    acc = "0"
    for actual, expected in zip_longest(
        edge.splitlines(), ref.splitlines(), fillvalue=""
    ):
        a, b = actual.split(), expected.split()
        history.append([actual, expected])
        if a[:1] == b[:1] == ["R"]:
            op = int(a[2], 16)
            n += 1
            if op in (0x27, 0x28, 0x29):
                keys = int("".join(b[15:18]), 2)
                vectors.append(
                    " ".join([b[2], acc, b[4], b[18], b[19], str(keys), *b[6:8]])
                )
            acc = b[4]
            accesses += len(a) - 21
            ticks = int(a[20], 16)
            a[20] = b[20]
            if a[9] == "0" and n == unknown_page + 1:
                unknown_page += 1
                a[8:10] = b[8:10]
            if a[6:8] == ["0", "0"] and n == unknown_flags + 1:
                unknown_flags += 1
                a[6:8] = b[6:8]
        else:
            if a[:1] == ["I"]:
                idle.append([a[1], int(a[2])])
            if a[:1] == ["K"]:
                key.append(a[1:])
                vectors.append(f"0 {a[1]} 0 0 0 3 0 0")
            if a[:1] == ["D"]:
                crt.append(int(a[2], 16))
            trace.append(" ".join(a[:8]))
        if a != b:
            (OUT / "difference.json").write_text(json.dumps(history[-32:], indent=2))
            run(
                name,
                verbose=True,
                CIRCUIT_AT=str(max(n, 1)),
                CIRCUIT_SNAPSHOT=str(OUT / "state.bin"),
            )
            raise ValueError(
                f"{name} retirement {n}: {actual[:180]} vs {expected[:180]}"
            )
    if name == "p7":
        assert idle == [["183a", 9958], ["2ba", 12301]] and bytes(crt) == b":1"
    else:
        assert idle == [["f10", 745], ["f10", 3016]] and bytes(crt) == b"\x03 PROGRAM "
    assert key == [["1" if name == "p7" else "63", "0", "1", "1"]]
    assert (unknown_flags, unknown_page) == ((1, 2) if name == "p7" else (9, 86))
    (OUT / f"{name}.vec").write_text("\n".join(vectors) + "\n")
    assert outcome(edge)["retired"] == n
    assert run(name, verbose=True, CIRCUIT_DELAY="3") == edge
    absent = run(name, CIRCUIT_ABSENT="1")
    assert outcome(absent)["stop"] != "idle" and "\nD " not in absent
    return {
        "idle": idle,
        "contact": key[0][0],
        "display": bytes(crt).decode().removeprefix("\x03"),
        "retired": n,
        "edges": ticks,
        "accesses": accesses,
        "trace": trace,
        "unknownFlags": unknown_flags,
        "unknownPage": unknown_page,
        "logicalW2Differences": 0,
        "sha256": hashlib.sha256(edge.encode()).hexdigest(),
        "inputSha256": hashlib.sha256(image(name)).hexdigest(),
    }


def guards():
    data = image("p7")
    sparse = data[:16384] + bytes(v == 1 for v in data[16384:])
    stop = outcome(run("p7", data=sparse))
    print("Sparse П7", stop)
    assert stop["stop"] == "ROM_hole" and stop["bus"] == "216a"
    for addr in [3, 4, 5]:
        data = bytearray(image("trainer"))
        data[16384 + addr] = 0
        stop = outcome(run("trainer", data=data))
        assert stop["stop"] == "ROM_hole" and stop["bus"] == str(addr)


if __name__ == "__main__":
    assert (
        "iskra_functional" not in subprocess.check_output(["nm", OUT / "edge"]).decode()
    )
    mode = sys.argv[1]
    if mode == "matrix":
        matrix()
    elif mode == "boot":
        for name in sys.argv[2:] or IMAGES:
            print(name, outcome(run(name)))
    else:
        guards()
        boots = {name: compare(name) for name in IMAGES}
        (OUT / "boots.json").write_text(json.dumps(boots, indent=2))
