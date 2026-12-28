"""Generate reproducible evidence, keeping browser exports optional."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from . import applied, international, lpi, nord4, rostov
from .literature_run import APPLIED, OUT, SOURCES, link


def report(compare, publish=False):
    summary = [
        "# Historical source comparison",
        "",
        "Model check | Scenario | Evidence",
        "---|---|---",
    ]
    examples = []
    sources = {**SOURCES, **APPLIED, **international.SOURCES} if compare else SOURCES
    for group in ("nord4", "rostov", "lpi") + (applied.GROUPS if compare else ()):
        data = json.loads((OUT / (group + ".json")).read_text())
        examples += data["programs"]
        for run in data["runs"]:
            status = "native + circuit" if run["circuit"] else "native"
            if compare and not run["circuit"]:
                raise ValueError(run["id"])
            note = " ".join(run.get("stops", []) + run.get("sites", []))
            if group == "nord4" and "printed" in run:
                note = f"Net estimate {run['calculated']}, printed {run['printed']}, within 0.05 = {run['withinHalfLastPlace']}"
            summary.append(f"{status} | {run['id']} | {note}")
    for source in sources.values():
        summary += [
            "",
            "## " + source["title"],
            "",
            f"[Source]({link(source)})",
            "",
        ]
        for state, text in source["claims"]:
            summary.append(f"- **{state}** {text}")
    if len({x["id"] for x in examples}) != len(examples):
        raise ValueError("duplicate exhibit")
    if compare:
        files = []
        for row in json.loads((OUT / "basic.json").read_text()):
            files.append(
                {**row, "lineCount": len(row["lines"]), "lines": row["lines"][:3]}
            )
        summary += ["", "## Side 2", ""]
        for f in files:
            summary.append(
                f"- {f['name']} · {f['lineCount']} lines · {f['crcBlocks']} checked blocks · {f['verdict']}"
            )
    if publish:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        module = Path("build/browser/iskra.wasm")
        maps = [
            json.loads((module.parent / f"roles-{image}.json").read_text())
            for image in ("p7", "trainer")
        ]
        digest = hashlib.sha256(module.read_bytes()).hexdigest()
        if any(m["revision"] != revision or m["wasm"] != digest for m in maps):
            raise ValueError("Run firmware-export from the committed research revision")
        export = {
            "research": revision,
            "wasm": digest,
            "programs": examples,
            "files": files,
            "sources": sources,
            **applied.exhibits(),
        }
        (module.parent / "literature.json").write_text(
            json.dumps(export, ensure_ascii=False, indent=2) + "\n"
        )
    (OUT / "report.md").write_text("\n".join(summary) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--circuit", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not (args.publish or args.report):
        for module in (nord4, rostov, lpi):
            module.verify(args.circuit)
    report(args.publish or args.report, args.publish)
