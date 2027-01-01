"""Portable project linker. The host supplies expansion and the C assembler."""

import re
from .cassette import zones
from .compiler import Compiler
from .flow import smallest, static_cost
from .layout import render
from .modules import imported, in_order, sources
from .targets import resolve
from .united import STRIDE, United

from .relocation import RAM, fail, split, declarations, assemble, probe
from .placement import place
from .segments import join, split as split_segments
from .syntax import in_display_codes
from .metadata import metadata


def project(spec, expanded, check):
    """Compile and link a project. If DATA names one of its files, the cassette holds that
    text behind the program. The other FAST files may be more such texts."""
    name = spec.get("data")
    if not name:
        return _segments(spec, expanded, check)
    entry, files = spec["entry"], spec["files"]
    if name not in files:
        raise ValueError("missing data file " + name)
    if not resolve(spec.get("target", "rom")).cassette:
        raise ValueError("data needs the unharvard target")
    # What this text imports stands before it.
    texts = in_order(name, files).values() if name.endswith(".fast") else [files[name]]
    data = b"".join(zones(in_display_codes(text)) for text in texts)
    own = imported(entry, files) if entry.endswith((".fast", ".fi")) else ()
    code = {n: text for n, text in files.items() if n in own or n[-5:] != ".fast"}
    result = _segments(dict(spec, files=code), expanded, check)
    result["debug"]["tape"] += data
    return result


def _segments(spec, expanded, check):
    files, entry = spec["files"], spec["entry"]
    texts = split_segments(spec)
    if not texts:
        return _smallest(spec, expanded, check)
    projects = [dict(files, **{entry: text}) for text in texts]
    if not resolve(spec.get("target", "rom")).cassette:
        return _smallest(dict(spec, _parts=projects), expanded, check)
    # All segments look at the sources of all, which the first one works out here.
    spec = dict(spec, _siblings=projects, _sources=[])
    parts = [
        _smallest(dict(spec, files=part, _segment=k), expanded, check)
        for k, part in enumerate(projects)
    ]
    return join(parts)


def _smallest(spec, expanded, check):
    if spec.get("opt") == "s":

        def build(level):
            image = _project(dict(spec, opt=level), expanded, check)
            image["debug"]["decisions"].append(f"size selected O{level}")
            return image

        return smallest(
            build,
            lambda r: (
                -r["link"]["free"],
                static_cost(r["bytes"], r["debug"]["pcs"], r["debug"]["paired"]),
            ),
        )
    try:
        return _project(spec, expanded, check)
    except ValueError as exc:
        if spec.get("opt", 2) != 2 or not any(
            msg in str(exc)
            for msg in (
                "exceeds 16 KiB",
                "overlaps",
                "exceeds page",
                "no contiguous ROM space",
                "unstable page",
            )
        ):
            raise
        image = _project(dict(spec, opt=1), expanded, check)
        image["debug"]["decisions"].append("layout fallback O1")
        return image


def _compile_all(spec, modules, opt, kib):
    """The compiler, or what stands for those of all segments in one ROM, and the file and
    line of each line that it has read."""
    parts = spec.get("_parts")
    if not parts:
        return _compile(spec, modules, opt, kib)
    spec = dict(spec, _siblings=parts, _sources=[])
    made = [
        _compile(dict(spec, files=part, _segment=k), modules, opt, kib)
        for k, part in enumerate(parts)
    ]
    return United([c for c, _ in made]), {
        n + k * STRIDE: place
        for k, (_, places) in enumerate(made)
        for n, place in places.items()
    }


def _compile(spec, modules, opt, kib):
    """One compiler with its instructions, and the file and line of each line."""
    entry, files = spec["entry"], spec["files"]
    combined, locations = sources(entry, files)
    source, imports = declarations(combined, modules, entry, locations)
    homes = locations
    if "_written" in spec:
        origins = {int(i): n for i, n in spec["_written"][1].items()}
        locations = {
            n: (f, origins.get(i, 0) if f == entry else i)
            for n, (f, i) in locations.items()
        }
    siblings = spec.get("_sources", [])
    if not siblings:
        siblings += [
            declarations(sources(entry, part)[0], modules, entry)[0]
            for part in spec.get("_siblings", ())
        ]
    try:
        c = Compiler(
            source,
            opt,
            kib,
            segment=spec.get("_segment", 0),
            siblings=siblings,
            modules=imports,
            generate=False,
            checked=bool(spec.get("checked")),
            card=resolve(spec.get("target", "rom")).cassette,
            origins=homes,
        )
    except ValueError as exc:
        match = re.match(r"line (\d+): (.*)", str(exc))
        if match:
            file, line = locations.get(int(match[1]), (entry, 0))
            raise ValueError(f"{file}:{line}: {match[2]}") from exc
        raise ValueError(entry + ":" + str(exc)) from exc
    if re.search(r"\bdecimal\b", source) and any(
        RAM[x] < 24
        for module in imports.values()
        for _, cells in module.frame["args"]
        for x in cells
    ):
        raise ValueError("decimal scratch cannot hold persistent arguments")
    for proc, frame in c.frames.items():
        if proc in c.externals:
            continue
        for key, line in frame["declarations"].items():
            frame["declarations"][key] = locations[line][1]
    return c, locations


def _project(spec, expanded, check):
    if spec.get("version", 1) != 1:
        raise ValueError("unsupported project version")
    entry = spec["entry"]
    files = spec["files"]
    if entry not in files or not entry.endswith((".fast", ".fi", ".asm")):
        raise ValueError("missing entry file")
    if entry.endswith(".asm") and any(n.endswith((".fast", ".fi")) for n in files):
        raise ValueError("assembly entry cannot import FAST")
    if sum(len(s.encode()) for s in files.values()) >= 1048576:
        raise ValueError("project exceeds 1 MiB")
    opt = spec.get("opt", 2)
    target = resolve(spec.get("target", "rom"))
    base = target.origin
    kib = spec.get("kib", 4)
    target.validate(kib)
    if opt not in (0, 1, 2):
        raise ValueError("invalid optimization level")
    fixed, modules = split(expanded, target.cassette)
    shared = [r for r in fixed if r["text"].split()[0].lower() in (".equ", ".reg")]
    fast = entry.endswith((".fast", ".fi"))
    c, locations = _compile_all(spec, modules, opt, kib) if fast else (None, {})
    frames = c.frames if fast else {}
    if "_written" in spec:
        # Messages and maps show what the user has written.
        files = {**files, entry: spec["_written"][0]}
        spec = dict(spec, files=files)
    cache = {}

    def settled(start):
        """Place the modules, beginning as if all of them stood there."""
        far = {name: set() for name in ["", *modules]}
        positions = dict.fromkeys(modules, start)
        for attempt in range(64):
            blocks = {}
            links = {}
            prepared = {}
            for name, body in [("", fixed), *((k, m.body) for k, m in modules.items())]:
                if not body:
                    continue
                key = (name, tuple(sorted(far[name])))
                if key not in cache:
                    cache[key] = probe(body, modules, far[name], check, name, shared)
                prepared[name], addresses, links[name] = cache[key]
                if name:
                    blocks[name] = max(addresses, default=-1) + 1
                else:
                    reserved = addresses
            if not fixed:
                reserved = set()
            if (
                fast
                and fixed
                and reserved
                and not any(r["text"].lower().startswith(".org ") for r in fixed)
            ):
                fail(fixed[0], "fixed code alongside FAST needs .org")
            rows = []
            if fast:
                generated, origins = render(c.groups, positions, reserved, base)
                owner = "startup"
                for i, text in enumerate(generated.splitlines(), 1):
                    if text.startswith("fn_") and text.endswith(":"):
                        owner = text[3:-1]
                    origin = origins[i].copy()
                    file, origin["line"] = locations[origin["line"]]
                    if origin.get("original"):
                        original, origin["original"] = locations[origin["original"]]
                        if original != file:
                            origin["originalFile"] = original
                    rows.append(dict(file=file, text=text, proc=owner, **origin))
                fake = [
                    dict(r, text="CALL13 0")
                    if r["text"].strip().startswith("CALL13 ")
                    or r["text"].strip().removeprefix("CALL ") in modules
                    and r["text"].strip().startswith("CALL ")
                    else r
                    for r in rows
                ]
                provisional, _ = assemble(fake, check)
                used = set(map(int, provisional["lines"]))
                if used & reserved:
                    raise ValueError("fixed ROM overlaps FAST image")
                reserved = reserved | used
            # Vote by static call sites. Ties prefer the lower bank.
            votes = {name: [0, 0] for name in modules}
            if fast:
                for pc, n in provisional["lines"].items():
                    call = re.fullmatch(
                        r"CALL(?:13)? (\w+)(?: & \$1FFF)?", rows[n - 1]["text"].strip()
                    )
                    if call and call[1] in votes:
                        votes[call[1]][int(pc) // 8192] += 1
            for name, calls in links.items():
                for offset, callee in calls.values():
                    votes[callee][(positions.get(name, 0) + offset) // 8192] += 2
            # A module moves its callers, which can send it back. After a while
            # keep its half of the ROM and its greatest length, and avoid every
            # address used since.
            if attempt < 16:
                preference = {k: int(b > a) for k, (a, b) in votes.items()}
                avoid = set()
                longest = {}
            avoid |= reserved
            if attempt >= 16:
                blocks = {k: max(n, longest.get(k, 0)) for k, n in blocks.items()}
                longest = blocks
            placed = place(avoid, blocks, preference, target)
            newfar = {name: set() for name in far}
            for name, calls in links.items():
                for index, (offset, callee) in calls.items():
                    if (placed.get(name, 0) + offset) // 8192 != placed[callee] // 8192:
                        newfar[name].add(index)
            if placed == positions and far == newfar:
                break
            positions, far = placed, newfar
        else:
            raise ValueError("unstable ROM placement")
        length = sum(blocks.values()) + (
            sum(map(bool, provisional["kind"])) if fast else 0
        )
        return length, positions, rows, prepared, links

    found = settled(0)
    if len({at // 8192 for at in found[1].values()}) > 1:
        # A call to the other half takes a byte more, and how many there are depends on where
        # the search begins.
        found = min(found, settled(8192), key=lambda x: x[0])
    _, positions, rows, prepared, links = found
    rows.extend(dict(r, proc="entry") for r in prepared.get("", []))
    for name, addr in positions.items():
        m = modules[name]
        rows.extend(
            [
                dict(m.at, text=f".org {addr}", proc=name),
                dict(m.at, text=name + ":", proc=name),
            ]
        )
        rows.extend(dict(r, proc=name) for r in prepared[name])
        frames[name] = m.frame
    if not rows:
        raise ValueError("empty project")
    result, source = assemble(rows, check)
    starts = {int(p): n for p, n in result["starts"].items()}
    if target.cassette and (
        base not in starts or any(int(a) < base for a in result["lines"])
    ):
        raise ValueError("UnHarvard requires entry at $2000 and all code in $2000–3FFF")
    if not base and 0 not in starts:
        raise ValueError("expected entry instruction at 0000")
    rom, kind, symbols = result["bytes"], result["kind"], result["symbols"]
    link, debug = metadata(
        spec,
        result,
        rows,
        starts,
        modules,
        positions,
        frames,
        links,
        c if fast else None,
    )
    if fast and "_written" in spec and spec["_written"][2]:
        debug["sourceNames"] = spec["_written"][2]
    if target.cassette:
        end = max(map(int, result["lines"])) + 1
        if end > target.limit or debug["initial"]:
            raise ValueError(
                "UnHarvard requires a parameterless entry and at most 8 KiB of code"
            )
        debug.update(target.boot(check, rom[base:end]))
        link["capacity"] = target.capacity
        link["free"] -= 16384 - link["capacity"]
    image = dict(
        source=source, link=link, debug=debug, bytes=rom, kind=kind, symbols=symbols
    )
    if fast and "_siblings" in spec:
        image["shared"] = c.common_env
    return image
