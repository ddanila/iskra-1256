"""Bind reusable measurements to their inputs, independently of prose commits."""

import hashlib
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from tools.rtl_formal import Z3

CORE = Path("third_party/dac-emulation")
HARDWARE = Path("third_party/hardware")
SOURCES = (
    "Makefile",
    "mk",
    "tools",
    "cosim",
    "rtl",
    "firmware",
    "examples",
    "software",
)
GENERATED = (
    "functional/p7.bin",
    "functional/valid.bin",
    "trainer/rom.bin",
    "trainer/valid.bin",
    "workloads.json",
)
REQUIRED = ("git", "make", "cc", "iverilog", "vvp", "node")
OPTIONAL = ("verilator", "yosys", "kicad-cli", "wasm32-wasi-clang")
RTL = Path("build/rtl-coverage/coverage.json")
COMBINED = Path("build/rtl-search/combined/coverage.json")


def git(*args, root="."):
    return subprocess.check_output(["git", "-C", root, *args], text=True).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(root, *paths):
    raw = git(
        "ls-files",
        "-z",
        "--cached",
        "--others",
        "--exclude-standard",
        "--",
        *paths,
        root=root,
    )
    return [Path(root) / name for name in raw.split("\0") if name]


def inputs(catalog=True):
    paths = files(".", *SOURCES) + files(CORE, "machines/iskra1256")
    paths += [Path("build") / p for p in (GENERATED if catalog else GENERATED[:2])]
    return {
        str(p): digest(p) if p.is_file() else None
        for p in paths
        if p.suffix not in (".md", ".rst")
    }


def versions():
    result = {"python": platform.python_version()}
    for name, flag in [
        ("cc", "--version"),
        ("iverilog", "-V"),
        ("verilator", "--version"),
    ]:
        if shutil.which(name):
            result[name] = subprocess.check_output(
                [name, flag], text=True, stderr=subprocess.DEVNULL
            ).splitlines()[0]
    return result


def sidecar(path):
    return path.with_name(path.name + ".evidence.json")


def stamp(path, command, parameters=None, catalog=True):
    data = {
        "format": 1,
        "revision": git("rev-parse", "HEAD"),
        "pins": {str(p): git("rev-parse", "HEAD", root=p) for p in (CORE, HARDWARE)},
        "inputs": inputs(catalog),
        "catalog": catalog,
        "tools": versions(),
        "parameters": parameters or {},
        "output": digest(path),
        "command": command,
    }
    sidecar(path).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


def validate(path):
    fallback = "rtl-extended-verify" if path == COMBINED else "rtl-coverage-verify"
    if not sidecar(path).is_file():
        raise ValueError(f"{path} lacks provenance. Run make {fallback}")
    data = json.loads(sidecar(path).read_text())
    old = data["inputs"]
    now = inputs(data["catalog"])
    changed = sorted(k for k in old.keys() | now.keys() if old.get(k) != now.get(k))
    if data["format"] != 1 or versions() != data["tools"]:
        changed.append("format or toolchain")
    if not path.is_file() or digest(path) != data["output"]:
        changed.append(str(path))
    for repo, rev in data["pins"].items():
        if git("rev-parse", "HEAD", root=repo) != rev:
            changed.append(repo)
    if changed:
        raise ValueError(
            f"{path} incompatible inputs {changed[:10]}. Run make {data['command']}"
        )
    return json.loads(path.read_text())


def publication():
    for repo in (CORE, HARDWARE):
        if git("rev-parse", f"HEAD:{repo}") != git("rev-parse", "HEAD", root=repo):
            raise ValueError(f"uncommitted pin {repo}")
        if git(
            "status",
            "--porcelain",
            "--",
            ".",
            ":(exclude)**/__pycache__/*.pyc",
            root=repo,
        ):
            raise ValueError(f"uncommitted sources in {repo}")
    if git(
        "status",
        "--porcelain",
        "--",
        *SOURCES,
        "isa",
        "captures",
        "docs/open-questions.md",
    ):
        raise ValueError("commit research inputs before publication")


def reports(build):
    # Ignore independent build trees kept alongside the current measurements.
    for folder in (
        "compatibility",
        "rtl-coverage",
        "rtl-search",
        "firmware-audit",
        "p7",
        "research",
    ):
        for path in (build / folder).rglob("*.evidence.json"):
            yield path.with_name(path.name.removesuffix(".evidence.json"))


def problems(python, tools, submodules):
    """Explain what will stop the native tests on this checkout."""
    found = []
    if python < (3, 11):
        version = ".".join(map(str, python[:2]))
        found.append(
            f"Python {version} is too old. Pass PYTHON=/path/to/python3.11 or newer to make"
        )
    found += [f"{name} is missing" for name in REQUIRED if not tools.get(name)]
    for line in submodules.splitlines():
        path = line[1:].split()[1]
        if line[0] == "-":
            found.append(f"{path} is not initialized. Run make sources")
        elif line[0] == "+":
            found.append(
                f"{path} differs from the pinned commit. Run git submodule update {path}"
                " unless you are testing another revision, then rebuild the native tools"
            )
        elif line[0] == "U":
            found.append(f"{path} has merge conflicts")
    return found


def solver(path):
    """Describe the proof solver, which no native test needs."""
    if not path:
        return f"missing, optional. Proofs need {Z3}, installed by make sources"
    found = subprocess.check_output([path, "--version"], text=True).strip()
    if found.startswith(f"Z3 version {Z3} "):
        return path
    return f"{path} is {found}. Proofs need {Z3}, installed by make sources"


def doctor():
    tools = {name: shutil.which(name) for name in (*REQUIRED, *OPTIONAL)}
    print("python", platform.python_version(), sys.executable)
    for name, path in tools.items():
        print(name, path or ("missing" if name in REQUIRED else "missing, optional"))
    print("z3", solver(shutil.which("z3")))
    # The first column carries the state, so keep the leading space.
    modules = subprocess.check_output(["git", "submodule", "status"], text=True)
    print(modules, end="")
    for path in GENERATED:
        exists = (Path("build") / path).exists()
        print(path, "available" if exists else "not generated")
    print("Verilator accelerates replay. WASI is required only for browser export.")
    found = problems(sys.version_info, tools, modules)
    for text in found:
        print("PROBLEM", text)
    if not found:
        print("No problems found.")


def main(action):
    if action == "publish":
        publication()
    elif action == "doctor":
        doctor()
    elif action == "check":
        paths = set(reports(Path("build")))
        for path in sorted(paths | {p for p in (RTL, COMBINED) if p.exists()}):
            validate(path)
            print("verified", path)
    else:
        raise ValueError(action)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except ValueError as exc:
        sys.exit(str(exc))
