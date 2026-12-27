"""Run the 1987 mooring transcription as a compatibility probe."""
import os
import subprocess

import credits
from console import command, display, encode
from functional import ROOT


def main():
    source = ROOT / "examples/mooring"
    listing = credits.listing(source / "listing.txt").splitlines()
    replies = (source / "inputs.txt").read_text().splitlines()
    if len(listing) != 359 or len(replies) != 65:
        raise ValueError("Check statement and input counts")
    crt = listing.copy()
    for line in (35, 44, 223):
        if crt[line - 1] != "#СЕЛЕКТ(3,12,136)":
            raise ValueError(f"Check printer selection at {line}")
        crt[line - 1] = "#СЕЛЕКТ(3,5,136)"
    out = ROOT / "build/mooring"
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    for label, kib, program, count, expected in (
        ("stock", 4, listing, 0, "OШИБKA 20"),
        ("disconnected", 64, listing, 11, "OШИБKA 43"),
        ("printer", 64, listing, len(replies), "ДEФOPMAЦИЯ ШBAPTOBA"),
        ("screen", 64, crt, len(replies), "ДEФOPMAЦИЯ ШBAPTOBA"),
    ):
        lines = program + ["ЛИСТ", "СЧЕТ"] + replies[:count]
        (out / f"{label}.txt").write_text("\n".join(lines) + "\n")
        if label == "printer":
            spool = out / "device12.bin"
            spool.unlink(missing_ok=True)
            env["ISKRA_PRINTER"] = str(spool)
        result = subprocess.run(
            command(), input=b"".join(map(encode, lines)), capture_output=True,
            env=dict(env, ISKRA_RAM_KIB=str(kib), ISKRA_LONG_RUN="1"), timeout=60, check=False,
        )
        if env.pop("ISKRA_PRINTER", None):
            paper = display(spool.read_bytes()).replace("\n\r", "\n")
            (out / "device12.txt").write_text(paper)
            if "2360.0" not in paper or "90 ГPAД." not in paper:
                raise SystemExit("Check device 12 printout")
        text = display(result.stdout)
        (out / f"{label}.log").write_text(text)
        before, _, after = text.rpartition(":CЧET")
        if (result.returncode or not before or "OШИБKA" in before or
                expected not in after or not after.endswith(":") or
                (label in ("screen", "printer") and "OШИБKA" in after)):
            raise SystemExit(f"Review {label}. {result.stderr.decode()} {text[-160:]}")
        print(label, kib, "KiB", expected, result.stderr.decode().strip())
    print("PARTIAL — Printer and CRT replays complete. Figure 4 remains unverified.")


if __name__ == "__main__":
    main()
