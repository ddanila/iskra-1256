"""Checked physical keyboard continuations from a shared wait."""

import json
import re
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from . import rtl_trials as trials
from . import trainer, trainer_rtl

OUT = Path("build/rtl-explore")


def schedule(keys, p7):
    return trainer_rtl.contact_schedule(keys, p7).splitlines(keepends=True)


def groups(streams, p7, steps=None):
    """Choose disjoint trie nodes maximizing avoided contact work.

    Use measured wait steps, or contact equivalents without a profile.
    A final contact must remain in every child.
    """
    tree = {}
    for index, keys in enumerate(streams):
        node = tree
        for line in schedule(keys, p7)[:-1]:
            node = node.setdefault(line, {})
        node.setdefault(None, []).append(index)

    def visit(node, depth):
        ids = list(node.get(None, []))
        score = 0
        parts = [(0, [i]) for i in ids]
        for line, child in node.items():
            if line is None:
                continue
            children, gain, groups = visit(child, depth + 1)
            ids.extend(children)
            score += gain
            parts.extend(groups)
        # Keep unrelated inputs cold. Budget 20k steps for opening
        # files and cloning, or two contacts without a measured profile.
        saving = depth * (len(ids) - 1) - 2
        if steps is not None and depth:
            saving = steps[ids[0]][depth] * (len(ids) - 1) - 20000
        if saving > score:
            return ids, saving, [(depth, sorted(ids))]
        return ids, score, parts

    return visit(tree, 0)[2]


def verify(native, rtl, count):
    waits = re.findall(r"wait (....) after (\d+)", native)
    if (
        len(waits) != count + 1
        or waits != re.findall(r"Armed at (....) after (\d+)", rtl)
        or re.findall(r"^STOP .*", native, re.MULTILINE)
        != re.findall(r"^STOP .*", rtl, re.MULTILINE)
        or "PASS integrated startup" not in rtl
    ):
        raise ValueError("incomplete continuation or wait/stop divergence")
    return bytes.fromhex("".join(re.findall("^D (..)$", native, re.MULTILINE)))


def execute(streams, prefix, p7, ram, check=False):
    if not streams or ram not in (4, 8) or prefix < 0:
        raise ValueError("batch profile")
    first = streams[0]
    shared = schedule(first, p7)[:prefix]
    if any(
        len(keys) <= prefix or schedule(keys, p7)[:prefix] != shared for keys in streams
    ):
        raise ValueError("incompatible schedule")
    OUT.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp).resolve()
        (folder / "build").symlink_to(trials.ROOT / "build", target_is_directory=True)
        for i, keys in enumerate(streams, 1):
            for ext, rows in [
                ("keys", [k + "\n" for k in keys]),
                ("schedule", schedule(keys, p7)),
            ]:
                (folder / f"branch{i}.{ext}").write_text(
                    str(len(keys)) + "\n" + "".join(rows[prefix:])
                )
        image = trials.rom_image(p7)
        profile = ["p7" if p7 else "trainer", ram, 1, None]

        def run(label, keys, batch):
            trials.prepare(folder, label, keys, p7)
            return trials.simulate(
                folder,
                label,
                keys,
                prefix + 1 if batch else len(keys) + 2,
                image,
                profile,
                batch=batch,
            )

        def data(name, ext):
            return (folder / f"{name}.{ext}").read_bytes()

        start = time.monotonic()
        run("parent", first, len(streams) if len(streams) > 1 else 0)
        elapsed = time.monotonic() - start
        rows = []
        for i, keys in enumerate(streams, 1):
            label = f"branch{i}"

            def combine(ext, label=label):
                return data("parent", ext) + (
                    data(label, ext) if len(streams) > 1 else b""
                )

            log = re.sub(r"checkpoint \d+ \d+\n", "", combine("rtl").decode())
            ref = re.sub(r"checkpoint \d+ \d+\n", "", combine("native").decode())
            output = verify(ref, log, len(keys))
            if check:
                cold, cold_native = run("cold", keys, 0)
                if (
                    cold.split("elapsed")[0] != log.split("elapsed")[0]
                    or cold_native != ref
                    or any(
                        combine(ext) != data("cold", ext) for ext in ("obs", "trace")
                    )
                ):
                    raise ValueError((label, "cold replay mismatch"))
            rows.append(
                (
                    output,
                    set(combine("obs").decode().splitlines()),
                    int(re.search(r"in (\d+) steps", log)[1]),
                    ref,
                )
            )
        return rows, {
            "batchSeconds": elapsed,
            "coldSeconds": time.monotonic() - start - elapsed if check else None,
            "prefix": prefix,
            "contacts": streams,
            "ram": ram,
            "p7": p7,
        }


def main():
    deck = json.loads(Path("build/workloads.json").read_text())["programs"]
    life = next(row["contacts"] for row in deck if row["id"] == "life")
    _, _, source, _ = next(trainer_rtl.programs())
    keys = [f"{k:02x}" for k in trainer.contacts(trainer.program(source) + "<DISPLAY>")]
    results = []
    for ram in [4, 8]:
        for p7, streams, prefix in [
            (
                False,
                [keys, keys[:-1] + ["4d"], keys[:-1] + ["4d", "53"], keys[:-2]] * 2,
                len(keys) - 3,
            ),
            (
                True,
                [life[:i] for i in [12, 13, 14, 15, 12, 16, 17, 18]],
                9 if ram == 4 else 2,
            ),
        ]:
            _, row = execute(streams, prefix, p7, ram, True)
            row["speedup"] = row["coldSeconds"] / row["batchSeconds"]
            print(ram, p7, row["speedup"], flush=True)
            results.append(row)
    (OUT / "benchmark.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
