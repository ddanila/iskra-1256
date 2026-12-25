"""The seven supplements belong to separate catalogue records, outside item 359."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote
from .museum import OUT, BASE, fetch

INDEX = Path(__file__).with_name("supplement.json")


def inventory():
    rows = []
    for doc in json.loads(INDEX.read_text()):
        first = 1
        for last, kind, title in doc["sections"]:
            if not first <= last <= doc["pages"] or kind not in {
                "compare",
                "new",
                "context",
                "variant",
                "conflict",
            }:
                raise ValueError((doc["id"], last))
            for n in range(first, last + 1):
                rows.append(dict(id=doc["id"], page=n, kind=kind, title=title))
            first = last + 1
        if first != doc["pages"] + 1:
            raise ValueError(doc["id"])
    if len({(r["id"], r["page"]) for r in rows}) != len(rows):
        raise ValueError("duplicate scan")
    return rows


def acquire(doc):
    pdf = OUT / f"{doc['id']}.pdf"
    path = f"/Lists/DocumentList/Attachments/{doc['id']}/" + quote(doc["file"])
    target = pdf if pdf.exists() else pdf.with_suffix(".incoming")
    if target != pdf:
        fetch(path, target)
    if sha256(target.read_bytes()).hexdigest() != doc["sha256"]:
        raise ValueError(
            f"{target} differs from reviewed source. Check the revision separately."
        )
    meta = subprocess.check_output(["pdfinfo", target], text=True)
    if int(re.search(r"Pages:\s+(\d+)", meta)[1]) != doc["pages"]:
        raise ValueError(pdf)
    if target != pdf:
        target.replace(pdf)
    return dict(doc, url=BASE + path)


def preview(row, ocr, model):
    key = f"{row['id']}-{row['page']}"
    dest = OUT / "supplement" / key
    pdf = OUT / f"{row['id']}.pdf"
    n = str(row["page"])
    cmd = ["pdftoppm", "-f", n, "-singlefile"]
    if not dest.with_suffix(".jpg").exists():
        subprocess.run(cmd + ["-scale-to", "450", "-jpeg", pdf, dest], check=True)
    txt = dest.with_suffix(".txt")
    if not txt.exists() or (ocr and not dest.with_suffix(".ocr").exists()):
        data = (
            subprocess.check_output(
                ["pdftotext", "-layout", "-f", n, "-l", n, pdf, "-"]
            )
            .decode()
            .strip()
        )
        if ocr and (
            len(data) < 40
            or row["id"] in (932, 933, 934)
            or row["page"] in ROTATE.get(row["id"], ())
        ):
            scan = subprocess.check_output(cmd + ["-scale-to", "2400", "-gray", pdf])
            if row["page"] in ROTATE.get(row["id"], ()):
                scan = subprocess.check_output(
                    ["convert", "pgm:-", "-rotate", "90", "pgm:-"], input=scan
                )
            opts = ["--tessdata-dir", model] if model else []
            data = subprocess.check_output(
                ["tesseract", "stdin", "stdout", *opts, "-l", "rus"], input=scan
            ).decode()
        txt.write_text(data)
        if ocr:
            dest.with_suffix(".ocr").touch()
    return f'<details><summary>{key} · {row["kind"]} · {escape(row["title"])}</summary><a href="{row["id"]}.pdf#page={n}"><img loading="lazy" src="supplement/{key}.jpg" alt="{key}"></a><pre>{escape(txt.read_text())}</pre></details>'


ROTATE = {531: [4, 5], 533: [6, 7]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", action="store_true")
    parser.add_argument("--tessdata")
    args = parser.parse_args()
    if not args.tessdata and (OUT / "rus.traineddata").exists():
        args.tessdata = str(OUT)
    rows = inventory()
    (OUT / "supplement").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        docs = list(pool.map(acquire, json.loads(INDEX.read_text())))
        links = list(pool.map(lambda row: preview(row, args.ocr, args.tessdata), rows))
    (OUT / "supplement/manifest.json").write_text(
        json.dumps(dict(documents=docs, scans=rows), ensure_ascii=False, indent=2)
    )
    (OUT / "supplement.html").write_text(
        """<!doctype html><meta charset=utf-8><title>Искра 1256</title>
<h1>Искра 1256 · retro-computer.ru</h1><label>Find in titles and scan text <input type=search></label>
<p>Verify OCR against each linked scan.</p><script>document.querySelector('input').oninput=e=>{
for(const d of document.querySelectorAll('details'))d.hidden=!d.textContent.toLowerCase().includes(e.target.value.toLowerCase())}</script>
"""
        + "\n".join(links)
    )
    print(len(rows), "scans", OUT / "supplement.html")


if __name__ == "__main__":
    main()
