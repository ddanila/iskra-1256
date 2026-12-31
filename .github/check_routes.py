"""Keep automatic CI limited to prose checks and the fast regression."""

from pathlib import Path

import yaml


automatic = {
    "docs": {"paths": ["**.md", ".github/workflows/docs.yml"]},
    "regression": {"paths-ignore": ["**.md"]},
}
workflows = {path.stem: path for path in Path(".github/workflows").glob("*.yml")}
for name in automatic.keys() - workflows.keys():
    raise ValueError(f"Missing automatic workflow: {name}")

for name, path in workflows.items():
    events = yaml.load(path.read_text(), Loader=yaml.BaseLoader)["on"]
    expected = {"workflow_dispatch"}
    if name in automatic:
        expected.update(("push", "pull_request"))
        filters = automatic[name]
        if events.get("pull_request") != filters or events.get("push") != {"branches": ["main"], **filters}:
            raise ValueError(f"{path} expected main and PR filters {filters}")
    if set(events) != expected:
        raise ValueError(f"{path} expected {sorted(expected)}, got {sorted(events)}")
    print(name, *sorted(events))
