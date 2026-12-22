"""Branch at TAPE and at the first resumed wait. Never promote a snapshot."""

import argparse
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor

from . import trainer_block as block
from .trainer_rom import OUT, digest, load, require, rom, save

KEYS = [83, 80, 77, 186, 34, 35, 36, 37, 81, 1, 13, 16, 75, 76, 82, 84]
PROGRAM = OUT / "media-search"
SOURCES = (
    "cold",
    "algol",
    "fortran",
    "grammar-width",
    "grammar-array",
    "true",
    "trial",
    "link",
)
FIELDS = (
    0x31,
    0x34,
    0x47,
    0x4D,
    0x52,
    0x60,
    0x5E,
    0x6A,
    0x70,
    0x72,
    0x80,
    0x82,
    0x86,
    0xD0,
    0xD7,
    0x20,
    0x21,
    0x22,
)


def variants(source, full=False):
    medium = block.record("p12-record-" + source)
    yield (0, 0, 0, 0, 0)
    yield (0, 0, 0, 0, 2)
    for field in FIELDS if full else [0x31]:
        pos = block.ADDRESSES.index(field)
        for mask in range(1, 256):
            for fix in (1, 0):
                yield (pos, mask, 0, 0, fix)
    # $60 selects the path to $15F2, which uses $31 as its index.
    for value in (4, *range(240, 252)):
        for mode in (1, 3):
            for fix in (1, 0):
                yield (41, value ^ medium[41], 88, mode ^ medium[88], fix)


def run(job):
    source, rows, targets = job
    medium = block.record("p12-record-" + source)
    text = " ".join(map(str, [len(KEYS), *KEYS])) + "\n"
    text += "".join(" ".join(map(str, row)) + "\n" for row in rows)
    data = rom() + targets + medium + text.encode()
    cache = (
        OUT
        / "media-cache"
        / hashlib.sha256(data + digest(PROGRAM).encode()).hexdigest()
    )
    if not cache.exists():
        output = subprocess.check_output([PROGRAM], input=data, timeout=240)
        tmp = cache.with_suffix(".tmp")
        tmp.write_bytes(output)
        tmp.replace(cache)
    hits = []
    totals = []
    for line in cache.read_text().splitlines():
        t, j, *rest = line.split()
        if t == "T":
            require(int(j) == len(totals), line)
            totals.append(int(rest[0]))
        else:
            key, pc, addr, role, step = rest
            hits.append(
                {
                    "source": source,
                    "change": rows[int(j)],
                    "key": int(key),
                    "pc": int(pc),
                    "address": int(addr),
                    "role": role,
                    "step": int(step),
                }
            )
    require(len(totals) == len(rows), "incomplete batch")
    return hits, sum(totals)


def program_rows(source):
    data = block.record("p12-record-" + source)
    # First stored statements, control tags and FORMAT fields.
    for pos in range(0xA8, 0xDA):
        if data[pos] >= 128 or data[pos] in (0x21, 0x24, 0x29):
            for mask in range(1, 256):
                yield (pos, mask, 0, 0, 1)


def campaign(jobs, full, program=False):
    (OUT / "media-cache").mkdir(parents=True, exist_ok=True)
    # Freeze discovery at the first campaign, independent of later promotions.
    from .trainer_closure import classify, media

    may = bytes.fromhex(load("proof.json")["roles"])
    cat = classify(*media(load("audit.json"), may)[:2], may)
    targets = bytes(
        k == "open" or (i >> 8 == 0x15 and k != "excluded") for i, k in enumerate(cat)
    )
    work = []
    for source in ("fortran", "algol", "lines", "link") if program else SOURCES:
        rows = list(program_rows(source) if program else variants(source, full))
        work.extend(
            (source, rows[i : i + 32], targets) for i in range(0, len(rows), 32)
        )
    hits = []
    waits = 0
    with ThreadPoolExecutor(jobs) as pool:
        for i, (new, n) in enumerate(pool.map(run, work)):
            hits.extend(h for h in new if cat[h["address"]] == "open")
            waits += n
            if i % 16 == 0:
                print(
                    i,
                    len(work),
                    len(hits),
                    sorted({hex(r["address"]) for r in hits}),
                    flush=True,
                )
    save(
        "program-search.json" if program else "media-search.json",
        {"trials": sum(len(r) for _, r, _ in work), "waits": waits, "hits": hits},
    )
    print("candidates", len(hits), sorted({hex(r["address"]) for r in hits}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--full", action="store_true")
    p.add_argument("--program", action="store_true")
    args = p.parse_args()
    campaign(args.jobs, args.full, args.program)
