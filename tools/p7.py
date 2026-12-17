"""Reconstruct sparse П7 images in reader order and check independent D6 reads."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DUMPS = ROOT / "third_party/hardware/p-rom-dumper-firmware/software/dumps"
START, END, SIZE, A6 = 0x2000, 0x2400, 0x4000, 64


def acquisition_evidence():
    """Report the hardware account separately from measurable file properties."""
    reads = []
    for name, fault in (("p7-utp.bin", "intermittent"), ("p7-utp-cut.bin", "disconnected")):
        data = (DUMPS / name).read_bytes()
        if len(data) != SIZE:
            raise ValueError(f"expected a 16 KiB reader file: {name}")
        differing = {
            f"{base:04X}": sum(
                data[i] != data[i | A6] for i in range(base, base + 1024) if not i & A6
            )
            for base in range(0, SIZE, 1024)
        }
        reads.append({
            "file": name,
            "reportedA6": fault,
            "differingPairs": sum(differing.values()),
            "bySelection": differing,
        })
    return reads


def scores(data, base, half):
    """Count possible short forward conditional branches in both placements."""
    sites = [i for i in range(base, base + 1024)
             if i & A6 == half and i % A6 != A6 - 1 and 0x2c <= data[i] <= 0x2e]
    return [sum(3 <= (data[i+1] - (i ^ shift)) % 256 <= 32 for i in sites)
            for shift in (0, A6)]


def sparse(cut, first, half):
    if len(cut) != SIZE or len(first) != SIZE or half not in (0, A6):
        raise ValueError("expected two 16 KiB reads and a valid A6 placement")
    if any(cut[i] != cut[i ^ A6] for i in range(START, END)):
        raise ValueError("D6 mirror changed, re-evaluate the fault model")
    if any(first[i] != cut[i & ~A6] for i in range(SIZE)):
        raise ValueError("first read contains evidence outside the A6 model")
    return {i: b for i, b in enumerate(cut)
            if not START <= i < END or i & A6 == half}


def merge(cut, donor):
    if len(donor) == END - START:
        donor = cut[:START] + donor + cut[END:]
    if len(donor) != SIZE:
        raise ValueError("expected a 1024-byte D6 or 16384-byte P7 read")
    for i, b in enumerate(cut):
        if not START <= i < END and b != donor[i]:
            raise ValueError(f"different P7 outside D6 at {i:04X}")
    matches = [half for half in (0, A6)
               if all(donor[(i & ~A6) | half] == cut[i] for i in range(START, END))]
    if len(matches) != 1:
        raise ValueError("donor conflicts with both placements or still mirrors D6")
    for i in range(START, END, 2*A6):
        if donor[i:i+A6] == donor[i+A6:i+2*A6]:
            raise ValueError(f"unresolved mirrored window at {i:04X}")
    return donor, matches[0]


def intel_hex(data):
    """Emit only populated 16-byte rows. No default byte for missing addresses."""
    for i in range(0, SIZE, 16):
        if i in data:
            row = bytes([16, i >> 8, i & 255, 0] + [data[j] for j in range(i, i+16)])
            yield ":" + row.hex().upper() + f"{-sum(row) & 255:02X}\n"
    yield ":00000001FF\n"


def reconstruct(out, donor_path=None):
    raw = {name: (DUMPS / name).read_bytes() for name in ("p7-utp-cut.bin", "p7-utp.bin")}
    cut, first = raw.values()
    out.mkdir(parents=True, exist_ok=True)
    full = out / "candidate.bin"
    report = out / "report.json"
    if donor_path and donor_path.resolve() in {
            path.resolve() for path in (full, report, out / "low.hex", out / "high.hex")}:
        raise ValueError("store the donor outside generated outputs")
    full.unlink(missing_ok=True)
    report.unlink(missing_ok=True)
    placements = {}
    for half, label in [(0, "low"), (A6, "high")]:
        data = sparse(cut, first, half)
        (out / f"{label}.hex").write_text("".join(intel_hex(data)))
        placements[label] = dict(covered=len(data), missing=SIZE-len(data),
                                 gap_starts_64=[f"{i:04X}" for i in range(START, END, A6)
                                                if i not in data])
    controls = {f"{base:04X}-{half//A6}": scores(cut, base, half)
                for base in range(0, SIZE, 1024) if base != START for half in (0, A6)}
    result = dict(acquisitions=acquisition_evidence(), placements=placements, low_high=scores(cut, START, 0),
                  controls_original_swapped=controls,
                  controls_correct=sum(a > b for a, b in controls.values()),
                  changed_outside_d6=sum(a != b for a, b in zip(cut, first)))
    if donor_path:
        raw["donor"] = donor_path.read_bytes()
        candidate, half = merge(cut, raw["donor"])
        result["surviving_a6"] = half // A6
        result["candidate_sha256"] = hashlib.sha256(candidate).hexdigest()
        full.write_bytes(candidate)
    result["sources_sha256"] = {k: hashlib.sha256(v).hexdigest() for k, v in raw.items()}
    report.write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor", type=Path)
    args = parser.parse_args()
    directory = ROOT / "build/p7"
    try:
        result = reconstruct(directory, args.donor)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("D6 short branches low/high", result["low_high"],
          "controls correct", result["controls_correct"], "/ 30")
    if args.donor:
        print(directory / "candidate.bin", result["candidate_sha256"])
    else:
        print(directory, "two sparse placements, 512 bytes missing in each")
