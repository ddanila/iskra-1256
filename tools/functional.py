"""Experimental, guarded П7 reconstruction and native console."""
from pathlib import Path
import sys
if __package__:
    from .p7 import ROOT, DUMPS, SIZE, sparse
else:
    from p7 import ROOT, DUMPS, SIZE, sparse

OUT = ROOT / "build/functional"
# Reader offsets, all in missing high-A6 windows. No substitutions in surviving code.
FRAGMENTS = {
    0x2049: "3b",                 # exit digit conversion for small line numbers
    0x204a: "3b",                 # unresolved post-transfer setup
    0x207e: "31 18",              # surviving 2080 completes call to 180d
    0x20ed: "14 16",              # PRINT dispatch to formatter
    0x216a: "3b",                 # unresolved setup
    0x217f: "86",                 # load R6 before C7 80 CB 3B
    0x21c0: "25 47 31 0f e0 2f 9a", # finish line insertion and re-prompt
    0x21c7: "8a cd 8c f7 31 15 1d", # immediate cursor from RA:RC, set RF
    0x21d1: "8d 4a 20 00 2c e5 b7 4c 20 00 2c e5 31 01 cc", # end check
    0x21e2: "31 01 cc",           # warm prompt after diagnostic
    0x21e5: "22 88 cf 31 15 27",  # reset RF for next statement
    0x21f5: "31 01 6b 2f 9a",     # command dispatch
    0x2340: "10 c2 11 44 b1 68 2e 4a 2f 40 3b", # buffered output loop
    0x23e3: "3b",                 # unresolved reset setup
    0x23ec: "31 11 aa 2f 40",     # select output device
    0x23f5: "1d a7 3b",           # restore program cursor before buffer reset
}


def image():
    seen = sparse((DUMPS / "p7-utp-cut.bin").read_bytes(),
                  (DUMPS / "p7-utp.bin").read_bytes(), 0)
    candidate = bytearray(SIZE)
    valid = bytearray(SIZE)
    for i, b in seen.items():
        candidate[i] = b
        valid[i] = 1
    for start, data in FRAGMENTS.items():
        for i, b in enumerate(bytes.fromhex(data), start):
            if valid[i]:
                raise ValueError(f"overlapping replacement at {i:04X}")
            candidate[i] = b
            valid[i] = 2
    return candidate, valid


def export():
    OUT.mkdir(exist_ok=True, parents=True)
    data, valid = image()
    (OUT / "p7.bin").write_bytes(data)
    (OUT / "valid.bin").write_bytes(valid)
    print(valid.count(1), "retained,", valid.count(2), "experimental,",
          valid.count(0), "unresolved", file=sys.stderr)


if __name__ == "__main__":
    export()
