"""Publish only named checks and their outcomes, never raw action outputs."""

import json
import os
from pathlib import Path
import time

env = os.environ
duration = int(time.time()) - int(env["CI_STARTED"])
lines = [
    f"### {env['GITHUB_JOB']} · {env['CI_RESULT']} · {duration}s",
    "",
    "| Check | Result |",
    "|---|---|",
]
for name, step in json.loads(env["CI_STEPS"]).items():
    if not name.startswith("__"):
        lines.append(f"| {name.replace('_', ' ')} | {step['outcome']} |")
proof = Path("build/equivalence/evidence/report.json")
if env["GITHUB_JOB"] == "equivalence" and proof.is_file():
    checks = json.loads(proof.read_text())["checks"]
    for row in checks:
        if row["status"] == "FAILED":
            lines.append(f"| {row['name']} | {row.get('failure', 'failed')} |")
    lines.extend(["", "Longest proofs"])
    for row in sorted(checks, key=lambda x: -x["seconds"])[:5]:
        lines.append(f"- {row['name']} · {row['seconds']:.1f}s")
with open(env["GITHUB_STEP_SUMMARY"], "a") as out:
    print("\n".join(lines), file=out)
