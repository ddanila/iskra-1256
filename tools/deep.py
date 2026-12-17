"""Reproduce the sequence probes separately from the guarded opcode audit."""

import argparse
import csv
import json
import subprocess

from undocumented import NEGATIVE, OPS, OUT, PAIRS, encodings


def sequences(ops):
    with open("docs/deep-pins.csv") as f:
        pins = list(csv.DictReader(f))
    data = {}
    listed = sorted(encodings())
    assert len(listed) == 244 and set(listed).isdisjoint(OPS)
    mask = "".join("01"[i in listed] for i in range(256))
    with (OUT / "sequence.vec").open("w") as f:
        for op in ops:
            code = f"{op:02x}"
            peer = PAIRS.get(op, 0)
            mate = peer or NEGATIVE[op]
            paths = [
                p
                for p in pins
                if p["bytes"] == "*" or code.upper() in p["bytes"].split()
            ]
            assert any(p["sink"] == "open" for p in paths) == (not peer)
            result = subprocess.check_output(
                [OUT / "deep", code, f"{peer:x}", mask], text=True
            )
            *vectors, summary = result.splitlines()
            trace = [v[2:] for v in vectors if v.startswith("T ")]
            assert [int(t.split()[0]) for t in trace] == list(
                range(1, len(trace) + 1)
            ) and trace
            (OUT / f"{code}.edges").write_text("\n".join(trace) + "\n")
            alternatives = [v[2:] for v in vectors if v.startswith("H ")]
            assert len(alternatives) == (0 if peer else 7)
            vectors = iter(v for v in vectors if v.startswith("V "))
            for direction in (0, 1, 2):
                for i in listed if direction != 2 else [7]:
                    tag, offset, phases = next(vectors).split()
                    assert tag == "V"
                    print(
                        code,
                        f"{mate:02x}",
                        f"{i:02x}",
                        direction,
                        offset,
                        len(phases),
                        phases,
                        file=f,
                    )
            assert next(vectors, None) is None
            count, edges, waits, transactions, *feedback = map(int, summary.split())
            assert count == 2 * len(listed) + 1
            data[code] = {
                "count": count,
                "alternatives": alternatives,
                "trace": trace,
                "edges": edges,
                "waits": waits,
                "transactions": transactions,
                "feedback": feedback,
                "paths": paths,
                "control": f"{mate:02X}",
            }
    lines = subprocess.check_output(["vvp", OUT / "seq.vvp"], text=True).splitlines()
    assert lines.pop() == f"sequences {sum(r['count'] for r in data.values())}"
    feedback = set()
    for line in lines:
        tag, offset, elapsed = line.split()
        assert tag == "L"
        feedback.add((int(offset), int(elapsed)))
    for code, r in data.items():
        if r["feedback"]:
            assert set(enumerate(r["feedback"])) == feedback
        print(code, r["count"], "sequences per model", r["edges"], "C edges")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--opcode", type=lambda s: int(s, 16), choices=OPS)
    args = parser.parse_args()
    codes = OPS if args.opcode is None else [args.opcode]
    (OUT / "sequences.json").write_text(json.dumps(sequences(codes), indent=2) + "\n")
