"""Replay the reconstructed Д15 §5 loop on both processors."""

import os
from pathlib import Path
import subprocess
from .console import encode, display, command
from .credits import listing

ROOT = Path("build/adoption")
if os.getenv("ISKRA_ANALOG_MODEL") in ("sar", "sar-tolerance"):
    ROOT /= os.environ["ISKRA_ANALOG_MODEL"]
SOURCE = Path("software/factory-analog.txt")


def contacts(port=36):
    source = listing(SOURCE)
    if source.count("36=>И12") != 1:
        raise ValueError("expected one output assignment")
    source = source.replace("36=>И12", f"{port}=>И12")
    return b"".join(encode(line) for line in source.splitlines())


def guest(edge=False):
    ROOT.mkdir(exist_ok=True, parents=True)
    env = dict(os.environ, ISKRA_ANALOG_LOOP="1", ISKRA_LONG_RUN="1")
    env.pop("ISKRA_ADC", None)
    # Send the same writes to an unwired converter. The listing must
    # actually reach its first-channel error path on the lower range.
    negative = subprocess.run(
        command(),
        capture_output=True,
        check=True,
        input=contacts(37),
        env=env,
        timeout=60,
    )
    failed = display(negative.stdout).split(":CЧET")[-1]
    if "TECT AHAЛOГ HE ПPOШEЛ ДИAПAЗOH 0.5B KAHAЛ  1" not in failed:
        raise ValueError(failed[-200:])
    (ROOT / "unwired.txt").write_text(failed)
    r = subprocess.run(
        command(),
        capture_output=True,
        check=True,
        input=contacts(),
        env=env,
        timeout=60,
    )
    screen = display(r.stdout).split(":CЧET")[-1]
    if "TECT AHAЛOГ ПPOШEЛ" not in screen or "HE ПPOШEЛ" in screen:
        raise ValueError(screen[-200:])
    (ROOT / "analog.txt").write_text(screen)
    print(r.stderr.decode(), screen, flush=True)
    if edge:
        packet = b"".join(Path(x).read_bytes() for x in command()[1:]) + contacts()
        for engine in ("reference", "edge"):
            with (ROOT / f"{engine}.log").open("wb") as stream:
                subprocess.run(
                    [
                        f"build/circuit/library-{engine}",
                        "0",
                        "0",
                        "0",
                        "4",
                        "50000000",
                        "0",
                        "0",
                        "0",
                    ],
                    env=env,
                    check=True,
                    timeout=900,
                    input=packet,
                    stdout=stream,
                )
        ref = (ROOT / "reference.log").read_bytes()
        output = bytes(
            int(line.split()[2], 16)
            for line in ref.splitlines()
            if line.startswith(b"D ")
        )
        if (
            ref != (ROOT / "edge.log").read_bytes()
            or b"\nW " not in ref
            or output != r.stdout
        ):
            raise ValueError("check analog traces")
        print("Matched circuit and functional traces")


if __name__ == "__main__":
    guest(True)
