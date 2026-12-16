"""Cache the public attachments and photographs for museum item 359."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

BASE = "https://retro-computer.ru"
CODE = "ISKRA1256_1982"
OUT = Path(__file__).resolve().parents[1] / "build/retro"


def fetch(path, dest):
    temp = dest.with_suffix(dest.suffix + ".part")
    subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "600",
                    "-H", "Accept: application/json; odata=verbose", BASE + path,
                    "-o", temp], check=True)
    temp.replace(dest)


def query(name, path):
    file = OUT / (name + ".json")
    if not file.exists():
        fetch("/_api/web/" + path, file)
    data = json.loads(file.read_bytes())["d"]
    if "__next" in data:
        raise ValueError(f"{name} incomplete, check pagination")
    return data["results"]


def catalog():
    def records(name, table, condition, fields):
        return query(name, f"getList('/Lists/{table}')/items?$filter={condition}"
                     f"&$top=500&$select=Id,Title,{fields}")

    item, = records("detail", "ItemList", "Id%20eq%20359",
                    "Code,Description,YearFrom,YearTo,RAMFrom,RAMTo,Price,TestingState,"
                    "UnitsProduced,Video,Storage,OrganizationLookupId,FactoryLookupId,PlaqueDescription")
    if item["Code"] != CODE:
        raise ValueError("unexpected specimen")
    linked = "ItemLookupId%20eq%20359"
    for name, table in [("serial", "SerialNumberList"), ("links", "ItemExternalLinksList"),
                        ("files", "ItemFileList")]:
        records(name, table, linked, "Attachments")
    records("related", "ItemLinksList", linked + "%20or%20LinkToItemLookupId%20eq%20359",
            "Attachments")
    docs = records("docs", "DocumentList", linked, "AttachmentFiles&$expand=AttachmentFiles")
    for doc in docs:
        for entry in doc["AttachmentFiles"]["results"]:
            suffix = Path(entry["FileName"]).suffix.lower()
            if suffix not in (".pdf", ".gif"):
                raise ValueError(entry["FileName"])
            yield (str(int(doc["Id"])) + suffix,
                   quote(entry["ServerRelativeUrl"], safe="/()"), doc["Title"])
    photos = query("photos", f"GetFolderByServerRelativeUrl('/Photo/{CODE}')/Files?"
                   "$select=Name,Title,ListItemAllFields/ComponentType&$orderby=Name&$expand=ListItemAllFields")
    for photo in photos:
        name = photo["Name"]
        if not re.fullmatch(CODE + r"[-0-9]*\.jpg", name):
            raise ValueError(name)
        yield "photos/" + name, f"/photo/{CODE}/{name}", photo["ListItemAllFields"]["ComponentType"]


def cache(entry):
    name, path, title = entry
    file = OUT / name
    if not file.exists():
        fetch(path, file)
    data = file.read_bytes()
    if file.suffix == ".jpg":
        valid = data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")
    elif file.suffix == ".gif":
        valid = data.startswith(b"GIF8")
    else:
        valid = data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]
    if not valid:
        raise ValueError(f"check truncated or invalid file {file}")
    return dict(name=name, url=BASE + path, title=title, bytes=len(data),
                sha256=sha256(data).hexdigest())


# Landscape tables and amendment sheets bound sideways in ТУ 25-01.1125-79.
SIDEWAYS = [(22, 25), (47, 48), (75, 80), (104, 107), (109, 111), (115, 118),
            (121, 126), (132, 132), (138, 142), (152, 157), (163, 165), (168, 175),
            (229, 230), (233, 249), (258, 262), (276, 281), (297, 306), (310, 312),
            (315, 317), (320, 329), (331, 331), (347, 348)]


def recognize(pdf, tessdata):
    folder = OUT / "text"
    folder.mkdir(exist_ok=True)
    stem = pdf.stem
    info = subprocess.check_output(["pdfinfo", pdf], text=True)
    count = int(re.search(r"Pages:\s+(\d+)", info)[1])
    pages = []
    for n in range(1, count+1):
        output = folder / f"{stem}-{n:0{len(str(count))}d}.txt"
        if not output.exists():
            scan = subprocess.check_output(["pdftoppm", "-singlefile", "-f", str(n),
                                            "-scale-to", "2400", "-gray", pdf])
            if stem == "153" and any(a <= n <= b for a, b in SIDEWAYS):
                scan = subprocess.check_output(
                    ["magick", "pgm:-", "-rotate", "90", "pgm:-"], input=scan)
            options = ["--tessdata-dir", tessdata] if tessdata else []
            text = subprocess.check_output(["tesseract", "stdin", "stdout", *options,
                                            "-l", "rus"], input=scan)
            output.write_bytes(text)
        pages.append(output.read_text())
    (folder / f"{stem}.txt").write_text("\f".join(pages))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", action="store_true")
    parser.add_argument("--tessdata")
    args = parser.parse_args()
    (OUT / "photos").mkdir(parents=True, exist_ok=True)
    entries = list(catalog())
    if len({name for name, _, _ in entries}) != len(entries):
        raise ValueError("duplicate local names")
    with ThreadPoolExecutor(4) as pool:
        assets = list(pool.map(cache, entries))
    index = OUT / "manifest.json"
    if index.exists() and json.loads(index.read_text()) != assets:
        raise ValueError("archive changed, compare with the previous manifest before replacing it")
    index.write_text(json.dumps(assets, ensure_ascii=False, indent=2) + "\n")
    lines = ['<!doctype html><meta charset="utf-8"><title>Искра 1256</title>',
             f'<h1><a href="{BASE}/home.aspx#/item/{CODE}">Искра 1256 · retro-computer.ru</a></h1>']
    group = None
    for asset in assets:
        name = asset["name"]
        title = escape(asset["title"])
        if name.endswith(".pdf"):
            if args.ocr:
                recognize(OUT / name, args.tessdata)
            lines.append(f'<p><a href="{name}">{name} · {title}</a>')
            text = "text/" + name.replace(".pdf", ".txt")
            if (OUT / text).exists():
                lines.append(f' <a href="{text}">OCR</a>')
        elif name.endswith(".jpg"):
            if group != title:
                lines.append(f"<h2>{title}</h2>")
                group = title
            lines.append(f'<a href="{name}"><img width="180" loading="lazy" src="{name}" '
                         f'alt="{name}" title="{name}"></a>')
    (OUT / "index.html").write_text("\n".join(lines))
    print(len(assets), "files,", sum(a["bytes"] for a in assets), "bytes", OUT)


if __name__ == "__main__":
    main()
