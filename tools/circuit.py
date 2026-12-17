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


def matrix():
    rows = []
    for name in IMAGES:
        for i, seed in enumerate(SEEDS):
            for j, stage in enumerate(STAGES):
                log = run(name, i, j)
                row = dict(image=name, seed=seed, stage=stage, **outcome(log))
                if j == 2:
                    row["before"] = outcome(log.split("RESET\n")[0])
                if j == 0 and "\nK " in log:
                    row["key"] = True
                rows.append(row)
    (OUT / "matrix.json").write_text(json.dumps(rows, indent=2))
    from collections import Counter

    print(Counter((r["image"], r["stop"]) for r in rows))


def compare(name):
    edge = run(name, verbose=True)
    ref = run(name, verbose=True, engine="reference")
    for engine, log in [("edge", edge), ("reference", ref)]:
        (OUT / f"{name}-{engine}.txt").write_text(log)
    idle, key, crt, trace = [], [], [], []
    logical = False
    n = unknown_flags = unknown_page = ignored = accesses = 0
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
            if op in (0x20, 0x21, 0x22):
                logical = True
            if op in (0x23, 0x24, 0x28, 0x29, 0x35, 0x36) or 0x40 <= op < 0xC0:
                logical = False
            if logical:
                assert op != 0x2E
                ignored += a[7] != b[7]
                a[7] = b[7]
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
    assert (unknown_flags, unknown_page, ignored) == (
        (1, 2, 0) if name == "p7" else (9, 86, 111)
    )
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
        "logicalW2Differences": ignored,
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
    elif mode == "report":
        path = Path("build/browser/accuracy.json")
        data = json.loads(path.read_text())
        data["circuit"] = {
            k: json.loads((OUT / (k + ".json")).read_text())
            for k in ("boots", "matrix")
        }
        path.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
    elif mode == "boot":
        for name in sys.argv[2:] or IMAGES:
            print(name, outcome(run(name)))
    else:
        guards()
        boots = {name: compare(name) for name in IMAGES}
        (OUT / "boots.json").write_text(json.dumps(boots, indent=2))
