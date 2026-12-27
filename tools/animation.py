"""Compile panoramic layers and two-pose sprites to a stock П7 listing."""

from collections import Counter
import json
from pathlib import Path
from .credits import SCREEN
from .video_codec import check

W, H = 32, 8
PALETTE = " .+#"
CODES = b" .+v"
BLANK = " " * W


def load(name):
    check(name.isidentifier(), "bad scene name")
    return json.loads(Path(f"software/animation/{name}.json").read_text())


def art(spec, key):
    check(key in spec["art"], f"unknown art {key}")
    rows = spec["art"][key]
    check(
        isinstance(rows, list)
        and rows
        and all(
            isinstance(row, str) and len(row) <= W and set(row) <= set(PALETTE)
            for row in rows
        ),
        f"bad art {key}",
    )
    return [row.ljust(W) for row in rows]


def invert(row):
    return row.translate(str.maketrans(PALETTE, PALETTE[::-1]))


def shots(spec):
    check(spec["shots"], "empty production")
    total = 0
    for shot in spec["shots"]:
        repeat = shot.get("repeat", 1)
        hold = shot.get("hold", 0)
        shifts = shot.get("panY", [0])
        check(shot.get("name") and shot.get("layers"), "empty shot")
        check(
            type(repeat) is int
            and 1 <= repeat <= 99
            and type(hold) is int
            and 0 <= hold <= 12,
            "bad timing",
        )
        check(shifts and all(type(y) is int for y in shifts), "bad panY")
        total += repeat * len(shifts) * span(shot)
        check(total <= 1200, f"{total} frames exceed the 1200 frame replay budget")
        for shift in shifts:
            yield shot, shift


def span(shot):
    if shot.get("bounce"):
        return 64
    return 33 if any("wipe" in l for l in shot["layers"]) else 32


def render(spec):
    # Compose in screen coordinates. A sprite owns its entire row band.
    for shot, shift in shots(spec):
        for _ in range(shot.get("repeat", 1)):
            for step in range(span(shot)):
                t = min(step, 64 - step)
                screen = [list(BLANK) for _ in range(H)]
                for layer in shot["layers"]:
                    kind = next(k for k in ("pan", "sprite", "wipe") if k in layer)
                    key = layer[kind]
                    if "pose" in layer and t // 4 % 2:
                        key = layer["pose"]
                    for j, row in enumerate(art(spec, key)):
                        y = layer["y"] + j + (shift if kind == "sprite" else 0)
                        if not 0 <= y < H:
                            continue
                        for x in range(W):
                            u = x - layer["dx"] * t
                            c = row[u % W]
                            if (
                                kind == "wipe"
                                and not 0 <= (u + W if layer["dx"] == 1 else u) < W
                            ):
                                c = destination(spec, layer, row, j)[u % W]
                            screen[y][x] = c
                yield (
                    shot["name"],
                    bytes(CODES[PALETTE.index(c)] for row in screen for c in row),
                )


def destination(spec, layer, row, j):
    if "to" in layer:
        return art(spec, layer["to"])[j]
    return invert(row) if layer.get("invert") else BLANK


def compile_show(spec, extra=0):
    atlas = []
    pairs = []
    joins = []
    blocks = []

    def index(row):
        if row not in atlas:
            atlas.append(row)
        return atlas.index(row)

    # Static rows may use the left half of any moving strip.
    for shot, _ in shots(spec):
        for layer in shot["layers"]:
            if "wipe" in layer and "to" not in layer:
                for row in art(spec, layer["wipe"]):
                    index(row + (invert(row) if layer.get("invert") else BLANK))
    for shot, shift in shots(spec):
        rows = [(BLANK * 2, BLANK * 2, 0)] * H
        for layer in shot["layers"]:
            kinds = set(layer) & {"pan", "sprite", "wipe"}
            check(
                len(kinds) == 1
                and type(layer.get("y")) is int
                and layer.get("dx") in (-1, 0, 1),
                "invalid layer",
            )
            kind = kinds.pop()
            dx = layer["dx"]
            image = art(spec, layer[kind])
            pose = art(spec, layer.get("pose", layer[kind]))
            check(len(image) == len(pose), "pose height")
            if kind == "wipe":
                check(
                    dx and "pose" not in layer,
                    "a wipe needs a direction and one source",
                )
                if "to" in layer:
                    check(
                        not layer.get("invert")
                        and len(art(spec, layer["to"])) == len(image),
                        "wipe height or inversion",
                    )
            else:
                check(
                    not layer.get("invert") and "to" not in layer,
                    "only wipes have a target",
                )
            for j, (a, b) in enumerate(zip(image, pose, strict=True)):
                y = layer["y"] + j + (shift if kind == "sprite" else 0)
                if 0 <= y < H:
                    if kind == "wipe":
                        target = destination(spec, layer, a, j)
                        rows[y] = (a + target, a + target, dx)
                        if "to" in layer and a != target and a + target not in joins:
                            joins.append(a + target)
                    else:
                        rows[y] = (a * 2, b * 2, dx)
        args = []
        for a, b, dx in rows:
            if dx == 0 and a == b:
                a = b = next((x for x in atlas if x.startswith(a[:W])), a)
            offset = {0: "1", -1: "И01", 1: "И02"}[dx]
            if a in joins and a == b:
                args.append(f"STR(СА@{joins.index(a)}@,{offset},32)")
                continue
            i, j = index(a), index(b)
            if i == j:
                slot = f"{i:02}"
            else:
                if (i, j) not in pairs:
                    pairs.append((i, j))
                slot = f"И{pairs.index((i, j)) + 4:02}"
            args.append(f"STR(СА{slot},{offset},32)")
        blocks.append((shot, args))
    # Join halves of existing strips once at startup. The same scratch
    # row serves both the skyline transition and its later reversal.
    setup_joins = []
    for row in joins:
        indices = []
        for half in [row[:W], row[W:]]:
            indices.append(
                index(next((r for r in atlas if r.startswith(half)), half * 2))
            )
        setup_joins.append(indices)
    check(
        0 < len(atlas) + extra + len(joins) <= 45,
        f"{len(atlas)} art + {len(joins)} joined rows + {extra} scratch slots exceed 45 x 64",
    )
    check(len(pairs) <= 10, f"{len(pairs)} pose pairs exceed ten index registers")
    setup = f"СЕЛЕКТ(1,64,{len(atlas) + extra + len(joins)})"
    writer = (
        ["СЕЛЕКТ(1,64,%d)" % len(atlas)]
        + [f'"{s.replace("#", "Ж")}"=>СА{i:02}' for i, s in enumerate(atlas)]
        + [f'ВЫВОДА("ИК",СА00,{len(atlas)})']
    )
    lines = [
        "СЕЛЕКТ(0,0,0)",
        "СЕЛЕКТ(3,5,255)",
        setup,
        f'ПЕЧАТЬ(HEX(0E03),"{SCREEN}",,)',
        f'ВВОДА("ИК",СА00,{len(atlas)})',
    ]
    for k, (i, j) in enumerate(setup_joins):
        slot = len(atlas) + k
        lines.extend(
            [f"СА{i:02}=>СА{slot:02}", f"STR(СА{j:02},1,32)=>STR(СА{slot:02},33,32)"]
        )
    lines += ["ПЕЧАТЬ(HEX(0E03),,)", "М00"]
    label = 9
    for shot, args in blocks:
        for k in range(len(joins)):
            args = [s.replace(f"@{k}@", str(len(atlas) + k).zfill(2)) for s in args]
        repeat = shot.get("repeat", 1)
        if repeat > 1:
            lines += ["1=>И14", f"ЦИКЛ(И14,1,{repeat})"]
        lines += ["1=>И00", f"ЦИКЛ(И00,1,{span(shot)})", "ПЕРЕХ П1"]
        if any("САИ" in a for a in args):
            lines += ["ПЕРЕХ П2"]
        # A four-row print costs about 40 ms. A conditional branch is
        # cheaper when the entire lower band stays fixed during a pass.
        keep = all(",1,32)" in a and "САИ" not in a for a in args[4:])
        if keep:
            # П7 stores no line with a label above М15.
            label += 1
            check(label <= 15, "more than six still lower bands")
        for y in [0, 4]:
            if y and keep:
                lines.append(f"И00>1ПЕРЕХ М{label:02}")
            parts = ["HEX(01)"] if not y else []
            for j in range(y, y + 4):
                parts.append(args[j])
                if j < 7:
                    parts.append("HEX(0D0A)")
            lines.append("ПЕЧАТЬ(" + ",".join(parts) + ",,)")
        if keep:
            lines.append(f"М{label:02}")
        if shot.get("hold"):
            lines += ["1=>И15", f"ЦИКЛ(И15,1,{shot['hold']})", "ЦИКЛ*"]
        lines += ["ЦИКЛ*"] * (1 + (repeat > 1))
    lines += [
        "ПЕРЕХ М00",
        "П1",
        "И00=>И01",
        "И00<34ПЕРЕХ М01",
        "66-И00=>И01",
        "М01",
        "34-И01=>И02",
    ]
    if pairs:
        lines += [
            "П2",
            *(f"И01<{5 + 4 * i}ПЕРЕХ М0{2 + i % 2}" for i in range(8)),
            "М02",
        ]
        lines += [f"{i}=>И{k + 4:02}" for k, (i, j) in enumerate(pairs)]
        lines += ["ПЕРЕХ М04", "М03"]
        lines += [f"{j}=>И{k + 4:02}" for k, (i, j) in enumerate(pairs)]
        lines += ["М04"]
    # Move identical print blocks into implicit-return П7 subroutines.
    repeated = [
        s for s, n in Counter(lines).items() if n > 1 and s.startswith("ПЕЧАТЬ")
    ]
    for proc, stmt in enumerate(repeated[:7], 3):
        lines = [f"ПЕРЕХ П{proc}" if s == stmt else s for s in lines] + [
            f"П{proc}",
            stmt,
        ]
    check(
        len(lines) <= 240,
        f"{len(lines)} statements exceed the 240 statement compiler budget",
    )
    return ["#" + line for line in lines] + ["СЧЕТ"], writer
