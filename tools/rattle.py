"""Reproduce the optional Iskra logic and branch proof experiment."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "formal/rattle"
OUT = ROOT / "build/rattle"
FORK = ROOT.parent / "rattle"
PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
PACKAGE = ROOT.parent / ".iskra-tools/packages" / f"rattle-{PIN[:9]}-linux-x86_64.tar.gz"
PACKAGE_SHA256 = "8d340c99a0e5428d0867e42c5c3ab8a4949a02995f79a84ef346674d47a799e0"
TOOLS = ("rattle/build/rattle", "rattle/build/cargo/release/antt")
NATIVE = OUT / "native"
BINARY = PILOT / "bazel-bin/iskra"
INPUT = OUT / "inputs.bin"
LOGIC = 3 * 256 * 256 * 2 * 2
BRANCH = 4 * 4 * 256 * 64 * 2


def run(*args, cwd=ROOT, **kw):
    return subprocess.run(args, cwd=cwd, check=True, **kw)


def revision(path):
    return run("git", "rev-parse", "HEAD", cwd=path, capture_output=True, text=True).stdout.strip()


def check_fork():
    if not FORK.is_dir() or revision(FORK) != PIN:
        raise SystemExit(f"Expected sibling ddanila/rattle at {PIN}. See formal/rattle/README.md")


def restore():
    """Recover missing executables only. Never fetch, bootstrap or replace a local build."""
    check_fork()
    missing = [name for name in TOOLS if not (FORK / name).exists()]
    if not missing:
        print("Both local tools are present. Nothing to restore.")
        return
    archive = Path(os.environ.get("RATTLE_PACKAGE", PACKAGE))
    if not archive.is_file():
        raise SystemExit(f"Missing {archive}. Set RATTLE_PACKAGE to the saved archive.")
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PACKAGE_SHA256:
            raise SystemExit("Rattle package checksum mismatch")
        stream.seek(0)
        run("tar", "--extract", "--gzip", "--keep-old-files", "--file=-", *missing,
            cwd=FORK, stdin=stream)


def spec(mutations=False):
    """Check the very same AnTT text before the self-hosted compiler is ready."""
    check_fork()
    project = OUT / "antt"
    project.mkdir(parents=True, exist_ok=True)
    lib = FORK / "antt/lib"
    config = {"name": "pilot", "mounts": {"std": str(lib), "native": str(lib / "native")},
              "native-extensions": ["nat"]}
    checker = FORK / "rattle/build/cargo/release/antt"
    if not os.access(checker, os.X_OK):
        raise SystemExit("Missing AnTT. Try make rattle-restore.")
    cmd = (checker, "check", "--no-cache", "src")
    source = (PILOT / "specs/Lib.antt").read_text()
    with tempfile.TemporaryDirectory(dir=project) as directory:
        work = Path(directory)
        (work / "src").mkdir()
        (work / "antt-project.json").write_text(json.dumps(config) + "\n")
        target = work / "src/Lib.antt"
        target.write_text(source)
        run(*cmd, cwd=work)
        if mutations:
            for before, after, lemma in (
                ("not (g || (p && not cn))", "g || (p && not cn)", "xor0"),
                ("d10 true m.4 t.2", "m.4", "flags"),
                ("cond c d ((i + 2) % 256)", "cond c d (i + 2)", "jumps"),
            ):
                if source.count(before) != 1:
                    raise ValueError(f"update mutation for {lemma}")
                target.write_text(source.replace(before, after))
                result = subprocess.run(cmd, cwd=work, text=True, capture_output=True, check=False)
                if result.returncode != 1 or f"TypeMismatch: in `{lemma}`" not in result.stderr + result.stdout:
                    raise ValueError(f"mutation did not fail as expected at {lemma}")
                print(f"PASS rejected mutation at {lemma}")


def check():
    if platform.system() != "Linux" or platform.machine() != "x86_64" or "avx2" not in Path("/proc/cpuinfo").read_text():
        raise SystemExit("Rattle requires x86-64 Linux and AVX2")
    check_fork()
    for tool in ("bazel", "cc", "iverilog", "vvp"):
        if not shutil.which(tool):
            raise SystemExit(f"Missing {tool}. See formal/rattle/README.md")
    compiler = FORK / "rattle/build/rattle"
    if not os.access(compiler, os.X_OK):
        raise SystemExit(f"Missing {compiler}. Try make rattle-restore.")
    version = run("bazel", "version", cwd=PILOT, text=True, capture_output=True)
    expected = (PILOT / ".bazelversion").read_text().strip()
    if f"Build label: {expected}" not in version.stdout.splitlines():
        raise SystemExit(f"Expected Bazel {expected}, got {version.stdout}")
    print(f"Rattle {PIN}, {shutil.disk_usage(ROOT).free / 2**30:.1f} GiB free")


def vectors():
    for op in range(32, 35):
        for a in range(256):
            for b in range(256):
                for cn in range(2):
                    for prior in range(2):
                        yield bytes((op, b, 58, 155, a, 1-prior, prior, cn))
    for op in range(44, 48):
        for flags in range(4):
            for dest in range(256):
                for page in range(64):
                    for pc in (254, 255):
                        yield bytes((op, dest, page, pc, 165, flags & 1, flags >> 1, 0))
    for a in range(256):
        yield bytes((46, 174, 58, 157, a ^ 128, int(a == 128), a >> 7, 0))


def compare(rows, expected, actual):
    if len(actual) != len(rows) or len(expected) != len(rows):
        raise ValueError(f"byte counts: inputs {len(rows)}, native {len(expected)}, pilot {len(actual)}")
    if actual != expected:
        first = next(i for i, (x, y) in enumerate(zip(expected, actual)) if x != y)
        i = first // 8 * 8
        raise ValueError(f"record {i//8} {rows[i:i+8].hex(' ')}: native {expected[i:i+8].hex(' ')}, "
                         f"pilot {actual[i:i+8].hex(' ')}")


def evidence(rows, results):
    # The SV bench consumes these exact 11-bit words, in selector,A,B,Cn order.
    words = (ROOT / "build/w2/pins.hex").read_text().splitlines()
    if len(words) != LOGIC // 2:
        raise ValueError("incomplete pin evidence")
    for n, word in enumerate(words):
        for prior in (0, 1):
            i = 16*n + 8*prior
            v, c4, c8 = results[i+5:i+8]
            if (v << 3 | (v == 0) << 2 | c4 << 1 | c8) != int(word, 16):
                raise ValueError(f"pin mismatch at {rows[i:i+8].hex(' ')}")
    for a in range(256):
        # The state of XORI $80 becomes the input to BW2 at $3A9D.
        i = (a * 256 + 128) * 32
        j = (LOGIC + BRANCH + a) * 8
        if results[i:i+5] != rows[j+2:j+7] or results[j:j+5] != bytes(
            (58, 174 if a >= 128 else 159, 0, int(a == 128), a >> 7)
        ):
            raise ValueError(f"trainer sign test failed for A={a:02x}")


def differential():
    run("make", "-B", "build/rattle/native", "flag-timing")
    with INPUT.open("wb") as stream:
        stream.writelines(vectors())
    rows = INPUT.read_bytes()
    native, pilot = (run(binary, INPUT, "1", stdout=subprocess.PIPE).stdout for binary in (NATIVE, BINARY))
    compare(rows, native, pilot)
    evidence(rows, pilot)
    counts = dict(logical=LOGIC, branches=BRANCH, trainer=256)
    print("PASS", counts)
    return counts


def benchmark():
    rounds = 8
    times = {"native": [], "pilot": []}
    binaries = {"native": NATIVE, "pilot": BINARY}
    checksum = None
    for trial in range(6):
        for name in (list(binaries) if trial % 2 == 0 else list(reversed(binaries))):
            start = time.perf_counter()
            value = int(run(binaries[name], INPUT, str(rounds), stdout=subprocess.PIPE).stdout)
            elapsed = time.perf_counter() - start
            if checksum is not None and value != checksum:
                raise ValueError("benchmark checksum mismatch")
            checksum = value
            if trial:
                times[name].append(elapsed)
    count = INPUT.stat().st_size // 8 * rounds
    return dict(checksum=checksum, records=count, seconds=times,
                records_per_second={k: round(count/statistics.median(v)) for k, v in times.items()},
                binary_bytes={k: v.stat().st_size for k, v in binaries.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["restore", "spec", "check", "prove", "diff", "bench", "report"])
    task = parser.parse_args().task
    if task == "restore":
        restore()
        return
    if task == "spec":
        spec(mutations=True)
        return
    check()
    if task == "check":
        return
    OUT.mkdir(parents=True, exist_ok=True)
    if task == "report":
        spec(mutations=True)
    start = time.perf_counter()
    run("bazel", "build", "//:iskra", cwd=PILOT)
    report = dict(rattle=PIN, build_seconds=time.perf_counter()-start,
                  iskra=revision(ROOT), core=revision(ROOT / "third_party/dac-emulation"),
                  binary_sha256=hashlib.sha256(BINARY.read_bytes()).hexdigest(),
                  lines={str(p.relative_to(PILOT)): len(p.read_text().splitlines())
                         for folder in ("src", "specs", "proofs")
                         for p in (PILOT / folder).iterdir() if p.is_file()})
    if task != "prove":
        report["comparisons"] = differential()
    if task in ("bench", "report"):
        report["benchmark"] = benchmark()
    print(json.dumps(report, indent=2))
    if task == "report":
        report["checks"] = ["AnTT without cache", "three rejected mutations", "Bazel verdict", "flag-timing"]
        (OUT / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
