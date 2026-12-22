"""Generate a grouped register from the questions themselves."""

from collections import Counter
import json
from pathlib import Path
import re
import sys

REGISTER = Path("docs/open-questions.md")
STATES = ("local", "formal", "history", "physical", "partial", "resolved")


def parse(text):
    rows = {}
    for line in text.splitlines():
        if line.startswith("|") and not line.startswith(("| #", "|---")):
            fields = line.strip("|").split(" | ")
            key, question, *details, status = (s.strip() for s in fields)
            if not re.fullmatch(r"[1-9]\d*|E\d+", key) or not details:
                raise ValueError(line)
            evidence = " | ".join(details)
        elif line.startswith("- "):
            key, status, question = line[2:].split(" ", 2)
            if not re.fullmatch("M[0-9]+", key):
                raise ValueError(line)
            status = status.strip("[]")
            evidence = question
        else:
            continue
        if key in rows or status not in STATES or not question or not evidence:
            raise ValueError(line)
        links = re.findall(r"\]\(([^)#]+)", evidence)
        if status == "resolved" and not links:
            raise ValueError("missing resolution evidence " + key)
        for link in links:
            if "://" not in link and not (REGISTER.parent / link).exists():
                raise ValueError(f"{key} missing {link}")
        rows[key] = dict(question=question, status=status, evidence=evidence)
    if not rows:
        raise ValueError("empty research register")
    return rows


def main():
    rows = parse(REGISTER.read_text().replace("\n  ", " "))
    print(Counter(r["status"] for r in rows.values()))
    if "--check" in sys.argv:
        return
    out = Path("build/research")
    out.mkdir(parents=True, exist_ok=True)
    (out / "questions.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    )
    lines = ["# Research register"]
    for state in STATES:
        lines.extend(["", "## " + state.title(), ""])
        for key, row in rows.items():
            if row["status"] == state:
                title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", row["question"])
                lines.append(f"- [{key}](../../docs/open-questions.md) {title}")
    (out / "status.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
