"""One-site overlays. Compare original and substituted traces in both engines."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
from circuit import OUT, image
from undocumented import PAIRS

manifest = json.loads(Path("build/workloads.json").read_text())
sessions = json.loads(Path("build/isa-profile/sessions.json").read_text())
images = {k: image(k) for k in ("p7", "trainer")}
cases = {item["id"]: (key, item) for key in images
         for item in (manifest if key == "p7" else manifest[key])["programs"]}
assert set(cases) == set(sessions)


def run(name, engine, pc=None, collect=False):
    key, item = cases[name]
    rom = bytearray(images[key])
    if pc is not None:
        assert rom[pc] ^ 8 in PAIRS and rom[pc+16384]
        rom[pc] ^= 8
    limit = sum(sessions[name]["counts"].values())
    args = [int(key == "trainer"), int(bool(item.get("rally"))), int(bool(item.get("adc"))),
            item.get("ramKiB", 4), limit+1, 0]
    # Printer, entry mode and a blank cassette. They add two trailing records.
    options = [1, 0, 0] if item.get("emptyTape") else []
    log = subprocess.check_output(
        [OUT / ("library-"+engine), *map(str, args + options)],
        input=rom + " ".join(item["contacts"]).encode(), timeout=240,
        env={**os.environ, **({"ISKRA_SITES": "1"} if collect else {})})
    lines = log.splitlines()
    assert lines[-args[3]*16-1-2*bool(options)].startswith(f"W {limit} ".encode()), (name, engine, pc, lines[-5:])
    if collect:
        return [int(x[2:]) for x in lines if x.startswith(b"C ")]
    return log


def check(pair):
    (key, pc), name = pair
    ref = baseline[name]
    for engine in ("reference", "edge"):
        assert run(name, engine, pc) == ref, (key, hex(pc), name, engine)
    return dict(image=key, address=f"{pc:04X}", session=name,
                alias=f"{images[key][pc]^8:02x}", reconstructed=images[key][16384+pc]==2)


def original(name):
    ref = run(name, "reference")
    assert run(name, "edge") == ref, name
    return ref


with ThreadPoolExecutor(6) as pool:
    sites, selected, groups = {}, {}, set()
    names = sorted(cases, key=lambda n: (sum(sessions[n]["counts"].values()), n))
    for name, pcs in zip(names, pool.map(lambda n: run(n, "reference", collect=True), names)):
        key = cases[name][0]
        rom = images[key]
        for pc in pcs:
            op = rom[pc]
            if op ^ 8 not in PAIRS:
                continue
            sites.setdefault((key, pc), name)
            group = (key, op, pc >> 13)
            if group not in groups or (key == "p7" and op == 0x31 and rom[16384+pc] == 2):
                selected.setdefault((key, pc), name)
                groups.add(group)
    controls = sum(k == "p7" and images[k][pc] == 0x31 and images[k][16384+pc] == 2
                   for k, pc in selected)
    # The catalog misses three reconstructed BANK sites. Supplement with
    # keyboard probes from the independent audit corpus.
    from tools.p7_crosscheck import execute, load_base, supported
    base = load_base()
    extra = []
    rom = images["p7"]
    for pc in range(16384):
        if rom[pc]!=0x31 or rom[16384+pc]!=2 or ("p7",pc) in selected:
            continue
        choices = [n for n,b in base.items() if supported(n) and b["reads"].get(pc, [0])[0] & 1]
        name = min(choices, key=lambda n: (base[n]["steps"], n))
        cap = base[name]["steps"]+200000
        ref = execute(name, (), cap, "reference")
        assert not any(line.startswith(b"S ") for line in ref.splitlines())
        for engine in ("edge","reference"):
            for task in ((), (pc,0x39)):
                assert execute(name,task,cap,engine)==ref
        extra.append(dict(image="p7", address=f"{pc:04X}", session=name,
                          alias="39", reconstructed=True))
    controls += len(extra)
    assert controls == 29
    assert {(key, mate) for key in images for mate in PAIRS.values()} <= {g[:2] for g in groups}
    print(len(sites), "sites", len(selected), "selected", controls, "BANK controls", flush=True)
    names = sorted(set(selected.values()))
    baseline = dict(zip(names, pool.map(original, names)))
    rows = list(pool.map(check, selected.items())) + extra
    result = {f"{op:02x}": dict(
        sites={k: sum(key == k and images[key][pc] == mate for key, pc in sites)
               for k in images},
        overlays=[r for r in rows if r["alias"] == f"{op:02x}"])
        for op, mate in PAIRS.items()}
    Path("build/undocumented/aliases.json").write_text(json.dumps(result, indent=2))
    print("PASS", len(rows), "four-way overlay comparisons")
