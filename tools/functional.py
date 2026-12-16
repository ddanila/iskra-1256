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
    0x204b: "11 f9 31 16 dc 31 16 dc 11 f9 11 f9 2f 7e",  # skip header to first iteration
    0x205c: "31 13 cc",  # input count exhausted before end marker, error 37
    0x2067: "11 f9 b5 68 3b",  # variable count minus one for 32F4
    0x207b: "2f 4b",  # enter ЦИКЛ
    0x207e: "31 18",              # surviving 2080 completes call to 180d
    0x20c0: "31 16 dc 31 16 32 82 21 40 2c d7 82 24 56 21 80 2c d7 31 16 e5 2f 7e 11 f9 11 f9 2f 7e",  # compare to limit, follow exit or repeat
    0x20e2: "17 57",  # ВВОД М, input direction at 3757
    0x20ea: "31 1d 1b",  # direct subroutine
    0x20ed: "14 16",              # PRINT dispatch to formatter
    0x20ef: "31 1c da 31 1c da",  # computed branch or subroutine
    0x20fb: "31 13 ea",  # negative index result at 20A3, error 7
    # ВВОД М delimiter flags. Save start presence before the end field,
    # combine with end presence and the emitted count slot in R5.
    0x2140: "24 06 25 58 3b 24 58 24 58 6c c5 3b",
    0x215e: "24 06 21 02 2d 65 6f 2f 45",
    0x216a: "86 f0 8c f4 24 5b 70 20 00 2c 84 24 5c 40 20 00 2c 84 02 e4 3f",  # copy edited tail back via 2184
    0x217f: "86",                 # load R6 before C7 80 CB 3B
    0x21c0: "25 47 31 0f e0 2f 9a", # finish line insertion and re-prompt
    0x21c7: "8a cd 8c f7 31 15 1d", # immediate cursor from RA:RC, set RF
    0x21ce: "31 11 b6",  # return from subroutine
    0x21d1: "02 40 2c e5 2f ec",  # end check, leaving 21D8 for 2A04/2A0F
    0x21d8: "14 00 31 07 13 31 01 cc",  # compiler cleanup and error 2
    0x2240: "8d 4a 20 00 2c 4a b7 4c 20 00 3b",  # compare program cursors
    0x21e2: "31 01 cc",           # warm prompt after diagnostic
    0x21e5: "02 c0",  # next statement
    0x21e7: "02 c7 2f a6",  # edit entry from 00A2
    0x21ec: "24 4a 20 ef 2c ce 31 01 cc",  # check subroutine stack before warm prompt
    0x21f5: "31 01 6b 2f 9a",     # command dispatch
    0x22c0: "f4 6c 25 60 31 15 1d",  # initialize expression
    0x22c7: "31 1a 00 31 17 e3 24 7e 25 60 6c 25 53 6c f7 6c e3 31 1a d4 31 0c 0c 3b",  # redisplay line for editing and resume input
    0x22e4: "b4 cc b0 c6 3b",  # restore end and workspace
    0x22f3: "b1 42 c1 b1 42 c0 3b",  # count remaining characters for delete
    0x2340: "10 c2 11 44 b1 68 2e 4a 2f 40 3b", # buffered output loop
    # Compare saved length-slot pointer with B7. Empty strings require
    # compiler cleanup (3400) before error 32, otherwise resume via 2BEB.
    0x23c7: "3f b6 5c be 77 20 01 2d d5 b6 58 0b eb 3b 14 00 31 13 d1",
    0x23e3: "01 6a 25 37 24 50 25 38 3b",  # restore pending lines and program start
    0x23ec: "31 11 aa 2f 40",     # select output device
    0x23f5: "1d a7 3b",           # restore program cursor before buffer reset
    0x23f9: "3b",                 # provisional return from 3860 during compilation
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
