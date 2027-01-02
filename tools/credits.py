"""Stamp and read the credit at the top of each program.

The table in docs/attribution.md is the source. A credit is one line that starts
with a comment sign and ©. It is never typed on the keyboard."""

from dataclasses import dataclass
from fnmatch import fnmatchcase
from functools import cache
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/ddanila/iskra-1256"
MODERN = "© LLM, Danila Sukharev, 2026"
SCREEN = "(C) LLM, DANILA SUKHAREV, 2026"  # БОСГИ has no © and no small letters
RECORD = ROOT / "docs/attribution.md"
MARK = re.compile(r"(?:;|//) ©.*\n?")


@dataclass(frozen=True)
class Credit:
    kind: str
    author: str
    year: str
    source: str

    @property
    def notice(self):
        if self.kind == "modern":
            return f"© {self.author}, {self.year}. Modern program. {self.source}"
        period, _, prepared = self.year.partition(" / ")
        work = {
            "original": "Period work, transcribed",
            "adapted": "Period work, reconstructed",
        }[self.kind]
        return (
            f"© {self.author}, {period}. {work} by LLM, Danila Sukharev, "
            f"{prepared or '2026'}. Source: {self.source}"
        )


@cache
def rows():
    found = []
    for line in RECORD.read_text().splitlines():
        cells = [cell.strip() for cell in line.strip("|").split(" | ")]
        if len(cells) == 5 and cells[0].startswith("`"):
            found.append((re.findall(r"`([^`]+)`", cells[0]), Credit(*cells[1:])))
    return found


def credit(name):
    """The first row that matches a path from the repository root."""
    for patterns, found in rows():
        if any(name.count("/") == p.count("/") and fnmatchcase(name, p) for p in patterns):
            return found
    raise KeyError(f"{name} has no row in docs/attribution.md")


def strip(text):
    """Drop the credit lines and leave the program."""
    return "".join(s for s in text.splitlines(keepends=True) if not MARK.fullmatch(s))


def listing(path):
    return strip(Path(path).read_text())


def stamp(name, text):
    sign = "//" if name.endswith(".fast") else ";"
    lines = strip(text).splitlines(keepends=True)
    # The first comment of a lesson is its title.
    at = int(name.startswith("examples/assembly/") and lines[0].startswith(";"))
    lines.insert(at, f"{sign} {credit(name).notice}\n")
    return "".join(lines)


def film(asm):
    """Credit a generated film player."""
    return stamp("software/film/player.asm", asm)


def files():
    """Every tracked or new file that the table covers."""
    names = subprocess.check_output(
        ["git", "-c", "core.quotePath=false", "ls-files", "-co", "--exclude-standard",
         "software", "examples", "firmware"], cwd=ROOT, text=True).splitlines()
    for name in names:
        if Path(name).suffix in (".txt", ".asm", ".inc", ".fast") and name != "examples/mooring/inputs.txt":
            yield name


def main():
    wrong = []
    for name in files():
        path = ROOT / name
        old = path.read_text()
        new = stamp(name, old)
        if new != old:
            wrong.append(name)
            if "--check" not in sys.argv:
                path.write_text(new)
    print("\n".join(wrong) or "Every notice agrees with docs/attribution.md")
    return bool(wrong) and "--check" in sys.argv


if __name__ == "__main__":
    sys.exit(main())
