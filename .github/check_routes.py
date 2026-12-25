"""Exercise the path filters used here against representative changes."""

from fnmatch import fnmatchcase
from pathlib import Path

import yaml


def match(path, patterns):
    # These workflows use only literal names, * within a component and
    # trailing /**. **.md includes Markdown at any depth.
    selected = False
    for pattern in patterns:
        glob = pattern.removeprefix("!")
        if ("**" in glob or glob.count("/") == path.count("/")) and fnmatchcase(path, glob):
            selected = not pattern.startswith("!")
    return selected


def routes():
    for path in Path(".github/workflows").glob("*.yml"):
        events = yaml.load(path.read_text(), Loader=yaml.BaseLoader)["on"]
        push, pr = events["push"], events["pull_request"]
        if push["branches"] != ["main"] or pr != {k: v for k, v in push.items() if k != "branches"}:
            raise ValueError(f"{path} push/PR filters disagree")
        yield path.stem, pr


def selected(path):
    return {
        name for name, filters in workflows.items()
        if (match(path, filters["paths"]) if "paths" in filters
            else not match(path, filters["paths-ignore"]))
    }


workflows = dict(routes())
all_code = set(workflows) - {"docs"}
for path, expected in {
    ".github/actions/z3/action.yml": {"regression", "rtl-formal", "equivalence"},
    "docs/p12.md": {"docs"},
    ".github/summary.py": set(workflows),
    "tools/console.py": {"regression", "trainer", "peripherals"},
    "software/night.txt": {"regression", "peripherals"},
    "tools/trainer_block.py": {"regression", "trainer"},
    "tools/equivalence.py": {"regression", "equivalence", "quorum"},
    "rtl/alu.sv": {"regression", "equivalence", "rtl-formal", "isa", "quorum"},
    "rtl/p12.sv": {"regression", "peripherals"},
    "formal/rtl/peripheral.sv": {"regression", "peripherals"},
    "rtl/scanout.sv": {"regression", "peripherals"},
    "isa/lean/Iskra/Proofs.lean": {"regression", "isa"},
    "software/game.txt": {"regression"},
    "third_party/dac-emulation": all_code,
    "Makefile": all_code,
}.items():
    actual = selected(path)
    if actual != expected:
        raise ValueError(f"{path} expected {sorted(expected)}, got {sorted(actual)}")
    print(path, *sorted(actual))
