"""Bind verified native evidence to a specific DAC browser build."""

import argparse
import hashlib
import json
from pathlib import Path


def export(kind, build=Path("build")):
    browser = build / "browser"
    raw = (browser / "machine.json").read_bytes()
    manifest = json.loads(raw)
    digest = hashlib.sha256((browser / "iskra.wasm").read_bytes()).hexdigest()
    if digest != manifest["sha256"]:
        raise ValueError("WebAssembly digest differs from the browser manifest")
    catalog = json.loads((build / "workloads.json").read_text())
    for bank, source in [
        (manifest, catalog),
        (manifest["trainer"], catalog["trainer"]),
    ]:
        if bank["programs"] != source["programs"]:
            raise ValueError("Browser workloads differ from the native catalog")

    if kind == "firmware":
        files = {
            f"roles-{image}.json": build / "firmware-audit" / f"{image}.json"
            for image in ("p7", "trainer")
        }
    elif kind == "p7":
        files = {"p7-audit.json": build / "p7/audit/p7-audit.json"}
    elif kind == "accuracy":
        files = {"accuracy.json": build / "accuracy/accuracy.json"}
    else:
        raise ValueError(f"Unknown export {kind}")

    outputs = {}
    for name, path in files.items():
        data = json.loads(path.read_text())
        if kind == "firmware":
            if (
                data["revision"] != manifest["research"]
                or name != f"roles-{data['image']}.json"
            ):
                raise ValueError(f"{path} differs from the browser revision or image")
            if not data["discoveries"]:
                raise ValueError(f"{path} contains only baseline observations")
            if data.get("prefixes"):
                # The byte map can be opened without loading the explorer.
                # Include links to each additional use, even the instructions
                # between the selected dispatch and the last retirement.
                index = json.loads((build / "semantic" / f"{data['image']}.json").read_text())
                if index["research"] != data["revision"] or index["reader"]["runs"] != data["runs"]:
                    raise ValueError(f"{path} differs from the firmware reader")
                data["prefixUses"] = {
                    pc: [[index["paths"][i]["name"], step, role] for i, step, role in entries]
                    for pc, entries in index["reader"]["prefixes"].items()
                }
        else:
            keys = (
                ("research", "core", "hardware")
                if kind == "accuracy"
                else ("research", "core")
            )
            if any(data[key] != manifest[key] for key in keys):
                raise ValueError(f"{path} differs from the browser revision")
        if kind == "accuracy":
            reach = data["coverage"]
            if (reach["experimental"], reach["holes"]) != (
                manifest["experimental"],
                manifest["unresolved"],
            ):
                raise ValueError("Browser and native ROM masks differ")
            data.update(sha256=digest, manifest=hashlib.sha256(raw).hexdigest())
        else:
            data["wasm"] = digest
        outputs[name] = data

    for name, data in outputs.items():
        (browser / name).write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("firmware", "p7", "accuracy"))
    export(parser.parse_args().kind)
