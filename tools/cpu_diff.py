"""Compare independent cold starts at instruction boundaries."""

import csv
import json
import os
import subprocess
import sys
from collections import Counter, defaultdict, namedtuple
from pathlib import Path

OUT = Path("build/accuracy")
State = namedtuple(
    "State", "pc a w1 w2 page addr bank sp used top inp out request armed size"
)
Access = namedtuple("Access", "kind addr value mask present")


def sample(line):
    v = [int(x, 16) for x in line.split()]
    return (
        State(*v[:15]),
        State(*v[15:30]),
        v[30],
        v[31],
        [Access(*v[i : i + 5]) for i in range(32, len(v), 5)],
    )


def circuit(image, bias, valid, flags="", log=None):
    env = dict(os.environ)
    env.pop("ISKRA_BIAS", None)
    env.pop("ISKRA_FLAG_TRACE", None)
    env["ISKRA_FLAGS"] = flags
    if log:
        env["ISKRA_FLAG_TRACE"] = str(log)
    env["ISKRA_GUARDED"] = "1"
    image += valid + bytes(16384)
    if bias:
        env["ISKRA_BIAS"] = bias
    rows = subprocess.check_output(["build/startup", "--matrix"], input=image, env=env)
    runs = defaultdict(list)
    for row in csv.DictReader(rows.decode().splitlines()):
        runs[row["seed"], row["stage"]].append(row)
    assert len(runs) == 39
    return runs


def functional(image, valid, runs):
    limits = [sum(r["event"] == "capture" for r in rows) for rows in runs.values()]
    data = image[:16384] + valid + " ".join(map(str, limits)).encode()
    traces = defaultdict(list)
    for line in (
        subprocess.check_output([OUT / "boundary", "matrix"], input=data)
        .decode()
        .splitlines()
    ):
        if line.startswith("@"):
            key = tuple(line[1:].split())
        else:
            traces[key].append(sample(line))
    return traces


def compare(rows, trace):
    history, flags = [], {}
    n = transactions = unknown = 0
    pending = []

    def h(key):
        return int(r[key], 16)

    def finish(reason, **details):
        return dict(
            reason=reason,
            pc=r["pc"],
            edge=int(r["edge"]),
            captures=n,
            transactions=transactions,
            masked=unknown,
            flags=flags,
            recent=history[-8:],
            **details,
        )

    for r in rows:
        event = r["event"]

        if event == "capture":
            if pending or n >= len(trace):
                return finish("missing event", expected=pending)
            b, _, status, _, accesses = trace[n]
            n += 1
            history.append(
                [
                    r["pc"],
                    "??" if not accesses[0].present else r["op"],
                    r["acc"],
                    r["mask"],
                    r["edge"],
                ]
            )
            if h("pc") != b.pc:
                return finish("pc", expected=b.pc)
            if status == 3:
                return finish("firmware hole", address=accesses[-1].addr)
            if h("op") != accesses[0].value:
                return finish("opcode")
            for key, mask, value in (("acc", "mask", b.a), ("rso", "rso_mask", b.page)):
                unknown += h(mask) != 255
                if (~h(key) ^ value) & h(mask):
                    return finish(key, expected=value)
            # P5 saves the operand address, RET increments AP. Written slots
            # remain electrically readable after pop, unlike the safety bitmap.
            top = (h("top") & 0x3F00) | ((h("top") + 1) & 255)
            if (
                h("sp") != b.sp
                or b.used & ~h("written")
                or (b.used & (1 << b.sp) and top != b.top)
            ):
                return finish("stack", expected=b.top, actual=h("top"))
            if h("bank_known") and h("bank") != b.bank >> 13:
                return finish("bank")
            for flag in ("w1", "w2"):
                if not h(flag):
                    unknown += 1
                elif h(flag) - 1 != getattr(b, flag):
                    d = flags.setdefault(
                        flag,
                        {
                            "first": r["pc"],
                            "count": 0,
                            "circuit": h(flag) - 1,
                            "functional": getattr(b, flag),
                            "recent": history[-8:],
                        },
                    )
                    d["count"] += 1
                    if h("op") in ((44, 45) if flag == "w1" else (46,)):
                        return finish(
                            "branch flag",
                            flag=flag,
                            circuit=h(flag) - 1,
                            functional=getattr(b, flag),
                        )
            pending = accesses[1:]
        elif event in ("read", "write", "operand", "timeout"):
            if not pending:
                return finish("extra event", actual=event)
            e = pending.pop(0)
            want = (
                {1: "operand", 2: "lookup", 3: "read", 4: "write"}[e.kind]
                if e.present
                else "timeout"
            )
            if (
                event != want
                or h("address") != e.addr
                or (e.present and (h("data") ^ e.value) & h("known") & e.mask)
            ):
                return finish(
                    "access", expected=e, actual=[event, r["address"], r["data"]]
                )
            unknown += e.present and h("known") != 255
            transactions += event != "operand"
        else:
            return finish(event, incomplete=pending)
    raise ValueError("missing stop")


def hdl(name, rows, image, trace):
    prefix = OUT / name
    prefix.with_suffix(".hex").write_text("".join(f"{v:02x}\n" for v in image))
    with prefix.with_suffix(".vec").open("w") as f:
        for r in rows:
            event = r["event"]
            if event == "capture":
                print(0, r["pc"], r["op"], r["acc"], r["w2"], file=f)
                if int(r["op"], 16) < 32:
                    break
                if r["op"] == "30":
                    assert trace[-1][1].pc == 0x1640
                    print(4, "1640", file=f)
                    break
            elif event in ("read", "write"):
                print(1 if event == "read" else 2, r["address"], r["data"], file=f)
            elif event == "timeout":
                print(3, r["address"], 0, file=f)
    subprocess.run(
        [
            "vvp",
            "build/startup.vvp",
            "+manual",
            f"+ROM={prefix}.hex",
            f"+VEC={prefix}.vec",
        ],
        check=True,
    )


def run(name):
    if name not in ("p7", "sparse", "trainer"):
        raise ValueError(name)
    folder = Path("build/trainer" if name == "trainer" else "build/functional")
    image = (
        folder / ("rom.bin" if name == "trainer" else "p7.bin")
    ).read_bytes() + bytes(16384)
    valid = (folder / "valid.bin").read_bytes()
    if name == "sparse":
        valid = bytes(v == 1 for v in valid)
    runs = circuit(image, "manual", valid)
    traces = functional(image, valid, runs)
    results = {" ".join(k): compare(rows, traces[k]) for k, rows in runs.items()}
    key = ("unknown", "power")
    for seed, stage in runs:
        result = results[seed + " " + stage]
        if stage == "power":
            expected = {
                "p7": ("2170", "unverified_bus_controls", 1198, 1092),
                "trainer": ("0003", "P4_D27_M2", 3, 2),
                "sparse": ("216a", "firmware hole", 1193, 1087),
            }[name]
            assert (
                tuple(result[k] for k in ("pc", "reason", "captures", "transactions"))
                == expected
            ), result
        if stage == "reset_after_stop" and name == "sparse":
            # Never continue a physical run past an unavailable byte.
            results[seed + " " + stage] = {"reason": "excluded after hole"}
    if name == "p7":
        for seed, stage in runs:
            r = results[seed + " " + stage]
            if stage == "power":
                assert {k: (v["first"], v["count"]) for k, v in r["flags"].items()} == {
                    "w1": ("0006", 653),
                    "w2": ("0005", 321),
                }
            elif stage == "reset_after_stop":
                assert r["reason"] == "unverified_bus_controls" and r["pc"] == "2170"
            elif r["reason"] == "branch flag":
                assert (r["pc"], r["flag"]) == ("1806", "w2")
        assert Counter(
            results[s + " " + t]["reason"] for s, t in runs if t == "immediate_reset"
        ) == {"P4_D5_condition": 1, "branch flag": 7, "unverified_bus_controls": 5}
    if name != "sparse":
        hdl(name, runs[key], image, traces[key])
    for bias in (None, "unknown"):
        results[bias or "legacy"] = compare(
            circuit(image, bias, valid)[key], traces[key]
        )
    assert results["legacy"]["reason"] == "access" and results["unknown"][
        "reason"
    ].startswith("P2_")
    (OUT / (name + ".json")).write_text(json.dumps(results, indent=2))
    print(
        name,
        results["unknown power"],
        "bias",
        results["legacy"]["reason"],
        results["unknown"]["reason"],
    )
    print(sorted({(v["reason"], v.get("pc", "")) for v in list(results.values())[:39]}))


if __name__ == "__main__":
    for name in sys.argv[1:] or ["p7", "sparse", "trainer"]:
        run(name)
