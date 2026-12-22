"""Explain the checked entry invariant and the selector holes it leaves open."""

import argparse
import json
import subprocess
from collections import Counter, defaultdict

from . import trainer_context as ctx
from .trainer_reach import ALL, bits
from .trainer_rom import OUT, SIZE, digest, load, next_byte, require, rom, save

READERS = (0x26, 0x30, 0x38)
FOCUS = (0x2224, 0x3C3E, 0x3DC5, 0x2642, 0x2401, 0x293F, 0x39E4)


def mask(s):
    return s[0] | s[1] | s[2] | s[3]


def graph(image, states, exits):
    """Reverse graph with banked edges. Return edges name the matching call site."""
    result = defaultdict(set)
    roles = bytearray(SIZE)
    for (pc, bank), s in states.items():
        op = image[pc]
        for (dest, b), v in ctx.transfer(image, pc, bank, s, roles):
            kind = (
                "call"
                if op < 32
                else "dispatch"
                if op in (48, 56)
                else "branch"
                if 44 <= op <= 47
                else "next"
            )
            result[dest].add(
                (pc, bank, b, kind, hex(mask(v)), sum(1 << j for j in range(4) if v[j]))
            )
            if op < 32:
                ret = v if image[dest] in (0x33, 0x3B) else exits.get((dest, b))
                if ret:
                    result[next_byte(pc, 2)].add(
                        (
                            pc,
                            bank,
                            pc & 8192,
                            "return",
                            hex(mask(ret)),
                            sum(1 << j for j in range(4) if ret[j]),
                        )
                    )
    return {i: sorted(edges) for i, edges in result.items()}


def reader_masks(image, states):
    result = defaultdict(int)
    for (pc, _), s in states.items():
        if image[pc] in READERS:
            result[pc] |= mask(s)
    return result


def entries():
    image = rom()
    ctx.verify()
    states, exits, roles = ctx.solve(image)
    require(
        ctx.encode(states, exits, roles) == (OUT / "context.bin").read_bytes(),
        "different fixed point",
    )
    incoming = graph(image, states, exits)
    permitted = reader_masks(image, states)
    observed = defaultdict(set)
    for _, tag, pc, addr, _ in load("audit.json")["counts"]:
        if tag == "L":
            observed[pc].add(addr & 255 if image[pc] == 38 else (addr - pc - 2) & 255)
    require(observed.keys() <= permitted.keys(), "missing observed reader")
    report = {}
    for pc, domain in permitted.items():
        require(all(domain >> i & 1 for i in observed[pc]), ("lost selector", pc))
        report[pc] = {
            "observedAudit": sorted(observed[pc]),
            "permitted": list(bits(domain)),
            "eliminated": list(bits(ALL ^ domain)),
        }
    save(
        "entries.json",
        {
            "context": digest(OUT / "context.json"),
            "audit": digest(OUT / "audit.json"),
            "incoming": incoming,
            "readers": report,
        },
    )
    for pc in FOCUS:
        print(
            f"${pc:04X}",
            len(incoming.get(pc, [])),
            "incoming edges",
            permitted[pc].bit_count(),
            "possible selectors",
        )


def local(image):
    """Prove the reviewed grammar path only. Other entries stay in the graph."""
    expected = {
        0x2394: "b021e02dbdb021c020802c7fb021102cbdb021202c7f903023",
        0x23AD: "bdc1caf5f5f5f57ff57ffa7f7f7f7f7f",
        0x23F5: "b0237df06c6c30244baa00",
        0x2400: "b03024",
        0x39E3: "95303d",
        0x293D: "24523029",
    }
    for pc, code in expected.items():
        require(
            image[pc : pc + len(code) // 2].hex() == code, ("changed selector path", pc)
        )
    heads = [i for i in range(128, 144) if image[0x23AD + (i & 15)] == 0xF5]
    indices = [(i + image[0x23F7]) & 255 for i in heads]
    require(indices == [0, 1, 2, 3, 5], "changed skip range")
    return indices


def selectors():
    image = rom()
    indices = local(image)
    table = int.from_bytes(image[0x23AD:0x23BD], "little")
    src = OUT / "selector.v"
    src.write_text(f"""module selector(input [7:0] head, input [7:0] a5, saved,
    output bad, output [7:0] grammar, listing, expression);
wire [127:0] offsets=128'h{table:032x};
wire [7:0] target=offsets[head[3:0]*8 +: 8];
wire biased=(head[7:4]==4'h8 && target==245);
wire [7:0] action=head+8'h7d;
assign grammar=8'h03+action;
assign listing=8'h41+saved;
assign expression=8'he6+{{4'b0,a5[3:0]}};
assign bad=biased && (grammar==7 || action>5);
endmodule
""")
    script = f"read_verilog {src}; prep -top selector; sat -verify -prove bad 0; sat -verify -set listing 66 -prove saved 1; sat -verify -set expression 234 -prove a5[3:0] 4"
    subprocess.run(["yosys", "-q", "-p", script], timeout=30, check=True)
    save(
        "selector.json",
        {
            "context": digest(OUT / "context.json"),
            "conditional": True,
            "skipColumns": indices,
            "listing52": 1,
            "expressionA5Low": 4,
        },
    )


def current():
    summary = load("closure.json")
    data = load("entries.json")
    for name in ("context", "audit"):
        require(
            summary[name] == data[name] == digest(OUT / (name + ".json")),
            "rebuild closure and entries",
        )
    return summary, data


def incoming(data, i):
    return sorted({edge[0] for edge in data["incoming"].get(str(i), [])})


def padding():
    summary, data = current()
    image = rom()
    rows = {}
    inventory = load("inventory.json")
    for key, v in summary["obligations"].items():
        i = int(key)
        pair = inventory[i].get("pair")
        if image[i] != 56 and pair is None:
            continue
        status = summary["categories"][i]
        adjacent = any(image[next_byte(i, d)] == 56 for d in (-1, 1))
        sources = incoming(data, i)
        verdict = (
            "observed"
            if status in ("completed", "bounded")
            else "excluded"
            if status == "excluded"
            else "suspected padding"
            if image[i] == 56 and adjacent and not sources and v["operandOf"] is None
            else "unresolved"
        )
        rows[i] = {
            **v,
            "incoming": sources,
            "pair": pair,
            "status": status,
            "classification": verdict,
            "window": bytes(image[next_byte(i, k)] for k in range(-2, 3)).hex(),
            "adjacent38": adjacent,
        }
    save("padding.json", {"closure": digest(OUT / "closure.json"), "rows": rows})
    print(Counter(v["classification"] for v in rows.values()))


def counts(values):
    return ", ".join(f"{n:,} {k}" for k, n in sorted(values.items()))


def searches():
    from .trainer_holes import ENGINE, stamp
    from .trainer_holes import OUT as directory

    if not all(p.exists() for p in (ENGINE, OUT / "closure.json")):
        return []
    lines = []
    for name in ("holes", "completion"):
        path = directory / (name + ".json")
        if not path.exists():
            continue
        data = json.loads(path.read_bytes())
        try:
            if data["inputs"] != stamp():
                continue
        except FileNotFoundError:
            continue
        if name == "holes":
            for v in data["readers"].values():
                lines.append(
                    f"* ${v['target']:04X} had {v['candidates']} candidates ({counts(v['stops'])})."
                )
        else:
            lines.append(
                f"* Keyboard alternatives produced {len(data['completed'])} confirmed targets ({counts(data['stops'])})."
            )
            extensions = directory / "extensions.json"
            if extensions.exists() and digest(extensions) == data["extensions"]:
                statuses = Counter(
                    "circuit stop" if "circuit_stop" in r else r["functional"]
                    for r in json.loads(extensions.read_bytes()).values()
                )
                lines.append(
                    f"* Original keyboard continuations gave {counts(statuses)}."
                )
            statuses = Counter(
                "wait" if r.get("retired") else r["stop"].split()[2]
                for r in data["cassette"]
            )
            lines.append(f"* Cassette continuations gave {counts(statuses)}.")
    return lines


def report():
    summary, data = current()
    audit = load("padding.json")
    require(audit["closure"] == digest(OUT / "closure.json"), "stale padding audit")
    rows = list(audit["rows"].values())
    proof = load("selector.json")
    require(
        proof["context"] == summary["context"] and proof["conditional"],
        "stale local proof",
    )
    c = summary["counts"]
    lines = [
        "# Trainer instruction entries",
        "",
        f"All reviewed configurations have {counts(c)}.",
        f"Observed reads cover {c['completed'] + c['bounded']:,} bytes. Including exclusions accounts for {SIZE - c['open']:,} of {SIZE:,}.",
        "",
        "## Pattern audit",
        "",
        f"Outside the original recordings, $38 and TABLE RET candidates include {counts(Counter(v['classification'] for v in rows))}.",
        f"{sum(bool(v['p7']) for v in rows)} have a five-byte P7 match. Patterns and historical matches earn no exclusion credit.",
        "",
        "| PC | Incoming sources | Possible selector count |",
        "|---|---|---:|",
    ]
    for p in FOCUS:
        origins = data["incoming"].get(str(p), [])
        sources = ", ".join(
            sorted({f"${pc:04X} ({kind})" for pc, _, _, kind, _, _ in origins})
        )
        reader = data["readers"].get(str(p))
        lines.append(
            f"| ${p:04X} | {sources or 'none'} | {len(reader['permitted']) if reader else '—'} |"
        )
    lines += [
        "",
        f"Through the reviewed grammar path the columns are {', '.join(map(str, proof['skipColumns']))}. At zero entry ACC the listing needs RAM[$52] = 1 and the expression path needs A5.low = 4. Other transfers remain possible.",
        "",
        *searches(),
        "",
        "| Open byte | Remaining lookup readers | Incoming PCs | Operand owner |",
        "|---|---|---|---|",
    ]
    for i, category in enumerate(summary["categories"]):
        if category != "open":
            continue
        v = summary["obligations"][str(i)]
        readers = ", ".join(f"${p:04X} [{x:02X}]" for p, x in v["readers"])
        sources = ", ".join(f"${p:04X}" for p in incoming(data, i))
        owner = v["operandOf"]
        lines.append(
            f"| ${i:04X} | {readers} | {sources} | {'' if owner is None else f'${owner:04X}'} |"
        )
    (OUT / "entries.md").write_text("\n".join(lines) + "\n")
    print(summary["counts"])


if __name__ == "__main__":
    commands = {f.__name__: f for f in (entries, selectors, padding, report)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    commands[parser.parse_args().command]()
