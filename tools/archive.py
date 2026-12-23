"""Use the pinned viewer's catalog and decoder. Never edit its scans."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build"
SCANS = ROOT / "third_party/schematics"
HARDWARE = ROOT / "third_party/hardware"
MANUAL = "https://retro-computer.ru/Lists/DocumentList/Attachments/3/ISKRA-1256(1982)_Processor.pdf"


def inventory():
    records = []
    for repo in (SCANS, HARDWARE):
        def git(*args, repo=repo):
            return subprocess.check_output(["git", "-C", repo, *args]).decode().strip()

        if not (repo / ".git").exists():
            raise SystemExit("Initialize submodules with make sources")
        records.append(dict(path=str(repo.relative_to(ROOT)), revision=git("rev-parse", "HEAD"),
                            dirty=bool(git("status", "--porcelain"))))
        for name in git("ls-files", "-z").split("\0"):
            path = repo / name
            if path.is_symlink() or path.suffix.lower() not in {".jpg", ".djvu", ".bin", ".md", ".kicad_sch"}:
                continue
            records.append(dict(path=str(path.relative_to(ROOT)), size=path.stat().st_size,
                                sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (OUT / "inventory.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    print(len(records) - 2, "source files recorded")


def index():
    sys.path.insert(0, str(SCANS))
    import serve
    count = 0
    with (OUT / "index.jsonl").open("w") as out:
        for key, name in sorted(serve.paths.items(), key=lambda item: item[1]):
            doc = serve._read_ocr_document(SCANS / name)
            record = {"path": name, "viewer_id": key, "ocr": doc}
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            if doc:
                count += len(doc["b"])
    print(len(serve.paths), "viewer scans,", count, "OCR blocks")


def normalized(s):
    return "".join(unicodedata.normalize("NFC", s).casefold().split())


def search(term):
    needle = normalized(term)
    if not needle:
        raise SystemExit("Specify a non-empty label")
    with (OUT / "index.jsonl").open() as records:
        for line in records:
            entry = json.loads(line)
            doc = entry["ocr"]
            if not doc:
                continue
            for *box, label in doc["b"]:
                if needle in normalized(label):
                    print(entry["path"], box, label)
            for ref, details in doc["d"].items():
                if needle in normalized(" ".join([ref, *details])):
                    print(entry["path"], ref, *details)


FORTRAN_SITE = "https://retro-computer.ru/Lists/PrintedMediaList/"
FORTRAN_SCAN = FORTRAN_SITE + "Attachments/60/" + quote(
    "Краткий конспект по ФОРТРАНУ для программирования на ЭВМ Искра-1256. Учебное пособие. 1986.pdf"
)
FORTRAN_SHA = "4e2c1c181107002f92366a6da4676b10ac82c35a1d9bbb6f4f6396960a8e759a"


def fortran_manual():
    download("fortran-1986", FORTRAN_SCAN, FORTRAN_SHA, strict=True)


def manual():
    fortran_manual()
    download("processor", MANUAL,
             "b235d43c77d826dd44aba70c881864b80cf90472ff1a73f55a61c3b6a59a1da4")
    download("keyboard",
             "https://retro-computer.ru/Lists/DocumentList/Attachments/5/ISKRA-1256(1982)_Keyboard-007-30.pdf",
             "60d0b9984ebbfac055ac7f77ddae4066360c36879d4ed728988be97f802ef2c7")


def download(name, url, expected, *, strict=False):
    dest = OUT / (name + ".pdf")
    if not dest.exists():
        temp = dest.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", temp, url], check=True)
        if not temp.read_bytes().startswith(b"%PDF-"):
            raise SystemExit("Expected a PDF from the archive")
        if strict and hashlib.sha256(temp.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Changed edition: review {temp}")
        temp.replace(dest)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    if strict and digest != expected:
        raise SystemExit(f"Unexpected digest for {dest}: {digest}")
    print(dest, digest, "reference edition" if digest == expected else "check changed edition")


def literature(fetch=False):
    folder = OUT / "literature"
    folder.mkdir(parents=True, exist_ok=True)
    records = json.loads((ROOT / "docs/literature.json").read_text())
    for name, row in records.items():
        path = folder / (name + ".pdf")
        if not fetch and not path.exists():
            raise SystemExit(f"Missing {path}. Run make literature-fetch")
        download("literature/" + name, row["url"], row["sha256"], strict=True)
        info = subprocess.check_output(["pdfinfo", path], env=dict(os.environ, LC_ALL="C"))
        pages = int(next(line.split()[1] for line in info.splitlines() if line.startswith(b"Pages:")))
        first, last = row["pages"]
        if not 1 <= first <= last <= pages:
            raise SystemExit(f"Bad page range for {name}")
    if fetch:
        subprocess.run(["pdfseparate", "-f", "12", "-l", "12", folder / "sverdlov.pdf",
                        folder / "spread-%d.pdf"], check=True)
        (folder / "spread-12.pdf").replace(folder / "sverdlov-spread.pdf")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = {"inventory": inventory, "schematic-index": index, "manual": manual, "fortran": fortran_manual}
    commands.update({"literature-fetch": lambda: literature(True), "literature-verify": literature})
    sub = parser.add_subparsers(dest="command", required=True)
    for name in commands:
        sub.add_parser(name)
    sub.add_parser("search").add_argument("term")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if args.command == "search":
        search(args.term)
    else:
        commands[args.command]()
