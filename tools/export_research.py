"""Prepare the workbench supplement from one verified, committed build."""

import json
from pathlib import Path
from . import evidence

OUT = Path("build/browser")


def main():
    evidence.publication()
    revision = evidence.git("rev-parse", "HEAD")
    wasm = evidence.digest(OUT / "iskra.wasm")
    machine = json.loads((OUT / "machine.json").read_text())
    if machine["research"] != revision or machine["sha256"] != wasm:
        raise ValueError("different browser build")
    result = dict(revision=revision, wasm=wasm, glyphs=machine["screenGlyphs"])
    for name in ("defects", "configuration", "questions"):
        path = Path(f"build/research/{name}.json")
        result[name] = (
            json.loads(path.read_text())
            if name == "questions"
            else evidence.validate(path)
        )
    confidence = evidence.validate(Path("build/p7/confidence/full/report.json"))
    if confidence["options"]["budget"] or confidence["options"]["address"] is not None:
        raise ValueError("publication requires the complete reconstruction search")
    result["overlays"] = [r for r in confidence["addresses"] if r["origin"] != "dump"]
    result["checks"] = confidence["checks"]
    result["questions"] = {
        k: dict(question=r["question"], status=r["status"])
        for k, r in result["questions"].items()
    }
    (OUT / "research.json").write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
