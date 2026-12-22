"""Simulate header changes without changing another developer's timestamps."""

import subprocess

CORE = "third_party/dac-emulation/machines/iskra1256/"


def plan(target, *options):
    return subprocess.check_output(["make", "-n", *options, target], text=True)


def main():
    for target, header in [
        ("build/k-trace", CORE + "machine.h"),
        ("build/startup-edges", CORE + "machine.h"),
        ("build/keyboard-edges", CORE + "machine.h"),
        ("build/keyboard-edges", "cosim/device_option.h"),
        ("build/trainer-rtl/vectors", CORE + "screen.h"),
    ]:
        if "native_build.py" in plan(target) or "native_build.py" not in plan(
            target, "-W", header
        ):
            raise RuntimeError(f"invalid dependencies for {target} on {header}")
        print("PASS", target, header)


if __name__ == "__main__":
    main()
