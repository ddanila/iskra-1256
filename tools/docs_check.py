"""Check links, heading anchors and index coverage in the Markdown sources."""

import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
FRONT = "README.md"
CHAPTERS = "firmware/README.md"
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")


def prose(text):
    """Drop code, where brackets and hashes are not Markdown."""
    lines, fence = [], None
    for line in text.splitlines():
        mark = re.match(r"\s*(```+|~~~+)", line)
        if mark:
            if fence is None:
                fence = mark[1]
            elif mark[1].startswith(fence):
                fence = None
            lines.append("")
        else:
            lines.append("" if fence else line)
    return "\n".join(lines)


def anchors(text):
    """Reproduce GitHub's heading slugs, including the suffix for repeats."""
    text = prose(text)
    result = set(re.findall(r'<\w+[^>]*\b(?:id|name)="([^"]+)"', text))
    seen = {}
    for title in re.findall(r"^#{1,6}\s+(.*?)\s*#*$", text, re.M):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).lower()
        slug = "".join(
            c for c in title if c in "-_ " or unicodedata.category(c)[0] in "LMN"
        ).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        result.add(f"{slug}-{count}" if count else slug)
    return result


def check(root, names, submodules=()):
    root = root.resolve()
    pages = {name: (root / name).read_text() for name in names}
    slugs = {name: anchors(text) for name, text in pages.items()}
    absent = tuple(
        root / s for s in submodules if not any((root / s).glob("[!.]*"))
    )
    errors, links = [], {name: set() for name in names}
    for name, text in pages.items():
        clean = re.sub(r"`[^`\n]*`", "``", prose(text))
        for href in LINK.findall(clean):
            if re.match(r"[a-z][a-z0-9+.-]*:|//", href, re.I):
                continue
            path, _, anchor = href.partition("#")
            target = ((root / name).parent / unquote(path)).resolve() if path else root / name
            if any(s == target or s in target.parents for s in absent):
                continue
            if not target.exists():
                errors.append(f"{name}: missing {href}")
                continue
            page = target.relative_to(root).as_posix() if root in target.parents else None
            if target.is_dir() and page and f"{page}/README.md" in pages:
                page += "/README.md"
            links[name].add(page)
            if anchor and page in slugs and unquote(anchor) not in slugs[page]:
                errors.append(f"{name}: no heading for {href}")
    reached, queue = {FRONT}, [FRONT]
    while queue:
        for page in links.get(queue.pop(), ()):
            if page in pages and page not in reached:
                reached.add(page)
                queue.append(page)
    for name in names:
        folder = name.rpartition("/")[0]
        if folder == "firmware" and name not in {CHAPTERS, *links.get(CHAPTERS, ())}:
            errors.append(f"{name}: not listed in {CHAPTERS}")
        elif folder in ("docs", "firmware") and name not in reached:
            errors.append(f"{name}: cannot be reached from {FRONT}")
    return errors


def sources():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True)

    raw = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md")
    names = sorted({n for n in raw.split("\0") if n and (ROOT / n).is_file()})
    modules = re.findall(r"^\s*path = (.+)$", (ROOT / ".gitmodules").read_text(), re.M)
    return names, modules


def main():
    names, modules = sources()
    errors = check(ROOT, names, submodules=modules)
    if errors:
        sys.exit("\n".join(errors))
    print("checked", len(names), "documents")


if __name__ == "__main__":
    main()
