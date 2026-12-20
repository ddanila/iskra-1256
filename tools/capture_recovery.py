"""Reproduce the archived Iskra tape. No program is executed."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .capture_signal import ALT, FIRST, OUT, RATE, SIDE, SOURCE, clock, marks, save
from .cassette_replay import session
from .circuit import OUT as CIRCUIT
from .circuit import image
from .console import encode

ARCHIVE = SOURCE / "recovered"
NAMES = (FIRST, SIDE, ALT)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack(bits):
    return np.packbits(bits[:, :8], axis=1, bitorder="little").tobytes()


def combine(one, zero):
    # Both stereo channels observe the same track. A peak on either counts.
    left, right = one.any(axis=0), zero.any(axis=0)
    if not (left[:, 9] & right[:, 9]).all():
        raise ValueError("Missing separator")
    if not (left[:, :9] ^ right[:, :9]).all() or left[:, 8].any():
        raise ValueError("Conflicting or absent pulses, or unexpected ninth bit")
    return unpack(left)


def load_tracks():
    tracks = []
    for name in NAMES:
        with (
            np.load(OUT / f"{name}-0.npz") as left,
            np.load(OUT / f"{name}-1.npz") as right,
        ):
            tracks.append(list(zip(left.values(), right.values(), strict=True)))
    return list(zip(*tracks, strict=True))


def bounds(g):
    return [int(min(g[0], g[-1])), int(max(g[0], g[-1]))]


def conventions(one, zero):
    """Compare mappings on the same nine measured positions of each word."""
    report = []
    for name, bits in (("first", one), ("side2", zero)):
        words = bits.any(axis=0)[:, :9]
        for reverse in (False, True):
            trial = words[::-1, ::-1] if reverse else words
            for order in ("little", "big"):
                data = np.packbits(trial[:, :8], axis=1, bitorder=order).tobytes()
                report.append(
                    {
                        "ones": name,
                        "reverse": reverse,
                        "order": order,
                        "header": data[:2].hex(),
                        "ninth_ones": int(trial[:, 8].sum()),
                        "odd_words": int((trial.sum(axis=1) % 2).sum()),
                    }
                )
    return report


def zones():
    tracks = load_tracks()
    data, rows = [], []
    for j, trio in enumerate(tracks):
        one, zero, alt = [np.array([marks(p) for p in stereo]) for stereo in trio]
        starts = [[int(clock(p)[0]) for p in stereo] for stereo in trio]
        row = {
            "zone": j,
            "frames": [bounds(s[0]) for s in trio],
            "start_slots": starts,
            "disagreements": [
                np.flatnonzero(m[0] != m[1]).tolist() for m in (one, zero, alt)
            ],
        }
        row["cells_per_second"] = [
            round(RATE * (2570 - start[0]) / (end - begin), 3)
            for start, (begin, end) in zip(starts, row["frames"], strict=True)
        ]
        row["conventions"] = conventions(one, zero)
        rows.append(row)
        if j == 16:
            np.save(OUT / "damaged.npy", np.array([one, zero, alt]))
            data.append(None)
            continue
        if j == 70:
            # Leading separator and first bit lost. Keep the complementary
            # reading as a candidate only, never promote it as a complete file.
            candidate = unpack(~zero[0])
            if not all(unpack(~z) == candidate for z in [*zero, *alt]):
                raise ValueError("Conflicting fragment readings")
            row["candidate_vs_forward"] = [
                np.flatnonzero(m[:, :8] == zero[0, :, :8]).tolist() for m in one
            ]
            data.append(candidate)
            continue
        if np.any(starts) or any(clock(g)[1] < 11 for pair in trio for g in pair):
            raise ValueError(f"Unaligned zone {j}")
        value = combine(one, zero)
        if value != combine(one, alt):
            raise ValueError(f"Side 2 disagreement at {j}")
        data.append(value)
    save(OUT / "zones.json", rows)
    if len(tracks) != 217:
        raise ValueError("Unexpected capture inventory")
    damaged = np.load(OUT / "damaged.npy")
    observed = unpack(damaged[0, 0])
    donor = data[51]
    if (
        data[:16] != data[35:51]
        or data[17:35] != data[52:70]
        or observed[:62] + observed[86:] != donor[:62] + donor[86:]
    ):
        raise ValueError("Repeated file does not match outside the dropout")
    data[16] = observed[:62] + donor[62:86] + observed[86:]
    repair = {
        "zone": 16,
        "source_zone": 51,
        "byte_range": [62, 86],
        "observed_forward": observed[62:86].hex(),
        "observed_reverse": [unpack(~v)[62:86].hex() for v in damaged[1]],
        "replacement": donor[62:86].hex(),
        "frames": rows[16]["frames"],
        "donor_frames": rows[51]["frames"],
    }
    return data, rows, repair


def fields(zone):
    payload = zone.rstrip(b"\0")
    if not payload.endswith(b"\x1f\x17"):
        raise ValueError("Missing field terminator")
    start = 2 if payload.startswith(b"\x01\x1f") else 1
    return payload[start:-2].split(b"\x1f")


def files(data):
    start = None
    for j, d in enumerate(data):
        if len(d) != 256 or d[0] not in (1, 31, 28):
            raise ValueError(f"Invalid record {j}")
        if d.startswith(b"\x01\x1f"):
            if start is not None:
                raise ValueError("Unclosed file")
            start = j
        elif d[0] == 1:
            raise ValueError("Invalid opening")
        if d[0] == 28:
            if start is not None:
                yield start, j + 1
            start = None
    if start is not None:
        raise ValueError("Truncated file")


def replay(path, command):
    data = path.read_bytes()
    commands = [command]
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "saved.tap"
        if command == "ВВОДП(,)":
            commands.append("ВЫВОДП(,)")
        _, trace = session(
            commands, TAPE_IN=path, TAPE_OUT=target, RAM_KIB=4, TAPE_MODEL="transport"
        )
        if (
            f"position={len(data) * len(commands)} " not in trace
            or target.read_bytes() != data * len(commands)
        ):
            raise ValueError(f"{path}: ROM transfer or program re-save mismatch")

    # Compare from cold start through the final keyboard wait, including RAM,
    # CPU digest, device output, media and position. Never issue СЧЕТ.
    def run(engine):
        args = [
            CIRCUIT / ("library-" + engine),
            "0",
            "0",
            "0",
            "4",
            "5000000",
            "0",
            "1",
            "0",
            str(len(data)),
        ]
        return subprocess.check_output(
            args,
            input=image("p7") + data + encode(command),
            env={k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")},
            timeout=180,
        )

    ref = run("reference")
    waits = [line.split() for line in ref.splitlines() if line.startswith(b"W ")]
    if (
        not waits
        or waits[-1][2] != b"183a"
        or not ref.splitlines()[-1].startswith(f"T {len(data)} {len(data)} ".encode())
        or run("edge") != ref
    ):
        raise ValueError(f"{path}: circuit replay failed")
    return {
        "command": command,
        "ram_KiB": 4,
        "retired": int(waits[-1][1]),
        "program_resaved": len(commands) == 2,
    }


def text(lines):
    return "\n".join(line.decode("koi8-r").rstrip() for line in lines) + "\n"


def period_inventory():
    rows = json.loads((OUT / "periods.json").read_text())
    results = []
    for row in rows[SIDE][1::2]:
        path = row["name"] + ".bin"
        body = (OUT / SIDE / path).read_bytes()
        if body != (OUT / ALT / path).read_bytes():
            raise ValueError(f"{path}: Side 2 copies disagree")
        if not row["truncated"] and (
            row["linked_bytes"] != len(body) - 3 or body[-3:-1] != b"\0\0"
        ):
            raise ValueError(f"{path}: invalid line links")
        results.append(
            {
                "name": row["name"],
                "frames": [row["start"], row["end"]],
                "declared": row["declared"],
                "bytes": len(body),
                "sha256": digest(body),
                "classification": "partial" if row["truncated"] else "experimental",
                "repair": row["repair"],
            }
        )
    return results


def fragment(data, rows):
    raw = b"".join(data[70:80])
    (OUT / "fragment.bin").write_bytes(raw)
    (OUT / "fragment.txt").write_text(text([f for z in data[70:80] for f in fields(z)]))
    if raw[0] != 31 or raw[255] != 0:
        raise ValueError("Cannot wrap the surviving continuation")
    path = OUT / "experimental/070-fragment.tap"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(b"\x01" + raw[:255] + raw[256:])
    return {
        "classification": "partial",
        "zones": [70, 80],
        "sha256": digest(raw),
        "start_frames": rows[70]["frames"],
        "candidate_vs_forward": rows[70]["candidate_vs_forward"],
        "experimental_wrapper": "Insert 01 before zone 70 and discard its final padding zero",
        "replay": replay(path, "ВВОДП(,)"),
    }


def recover():
    data, rows, repair = zones()
    (OUT / "sequence.bin").write_bytes(b"".join(data))
    catalog = {
        "sources": NAMES,
        "rate": RATE,
        "repair": repair,
        "fragment": fragment(data, rows),
        "other_format": period_inventory(),
        "files": [],
    }
    folder = OUT / "recovered"
    replays = {}
    covered = set()
    for start, stop in files(data):
        covered.update(range(start, stop))
        payload = b"".join(data[start:stop])
        kind = "reconstructed" if start == 0 else "verified"
        if start in (33, 68):
            # Character input exercises the transport only. Numeric conversion
            # reaches an unmapped ROM byte and must remain unverified.
            kind = "experimental"
            command = "ВВОДА(,СА01,16)"
            name = "numbers"
            lines = fields(data[start])
            if not all(
                float(field) == (0 if i else 46) for i, field in enumerate(lines)
            ):
                raise ValueError("Unexpected numeric values")
            if len(lines) != 16 or data[start + 1].rstrip(b"\0") != b"\x1c\x17":
                raise ValueError("Invalid numeric file")
        else:
            lines = [f for z in data[start:stop] for f in fields(z)]
            if start in (0, 35):
                name = "pribor-2a"
                command = "ВВОДА(,СА01,46)"
            else:
                command = "ВВОДП(,)"
                name = "months"
        root = OUT if kind == "experimental" else folder
        path = root / kind / f"{start:03}-{name}.tap"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        (OUT / (path.stem + ".txt")).write_text(text(lines))
        key = (digest(payload), command)
        if key not in replays:
            print("Cold load", path, flush=True)
            replays[key] = replay(path, command)
            if name == "numbers":
                try:
                    session(["ВВОДА(,А01,16)"], TAPE_IN=path, TAPE_MODEL="transport")
                except ValueError as exc:
                    if "fault=23c5" not in str(exc):
                        raise
                    replays[key]["numeric_input"] = "stopped at $23C5"
                else:
                    raise ValueError(
                        "Numeric ROM input changed. Review classification."
                    )
        spans = [
            [
                min(row["frames"][i][0] for row in rows[start:stop]),
                max(row["frames"][i][1] for row in rows[start:stop]),
            ]
            for i in range(3)
        ]
        catalog["files"].append(
            {
                "path": str(path.relative_to(root)),
                "classification": kind,
                "zones": [start, stop],
                "frames": spans,
                "sha256": key[0],
                "replay": replays[key],
            }
        )
    if (
        data[33:35] != data[68:70]
        or data[80:93] != data[93:106]
        or data[80:93] != data[106:119]
    ):
        raise ValueError("Repeated records disagree")
    if set(range(len(data))) - covered != set(range(70, 80)):
        raise ValueError("Unexpected gaps in file coverage")
    save(folder / "catalog.json", catalog)
    return folder


def check(folder):
    expected = {
        p.relative_to(ARCHIVE)
        for p in ARCHIVE.rglob("*")
        if p.is_file() and p.name != "README.md"
    }
    actual = {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()}
    if expected != actual:
        raise ValueError(f"Archive differs: {expected ^ actual}")
    for p in actual:
        if (folder / p).read_bytes() != (ARCHIVE / p).read_bytes():
            raise ValueError(f"Changed recovery: {p}")
    print("Archive reproduced")


if __name__ == "__main__":
    result = recover()
    if "--check" in sys.argv:
        check(result)
