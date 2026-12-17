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
    0x2040: "a4 20 0c 2d 75 03 a5",  # F02 binary format selector (40 or 50)
    0x2049: "3b",                 # exit digit conversion for small line numbers
    0x204a: "3b",                 # unresolved post-transfer setup
    0x204b: "11 f9 31 16 dc 31 16 dc 11 f9 11 f9 2f 7e",  # skip header to first iteration
    0x205c: "31 13 cc",  # input count exhausted before end marker, error 37
    0x205f: "31 04 1f 84 ce 2f 67",  # numeric variable at 041F, R4 to RE, then read the count
    0x2067: "11 f9 b5 68 f5 b0 75 2e 73 31 13 da b5 3b",  # count minus one must fit in B0, otherwise error 23
    0x2075: "03 81",  # F02 one-byte input
    0x207b: "2f 4b",  # enter ЦИКЛ
    0x207e: "31 18",              # surviving 2080 completes call to 180d
    # R2=40 is zero. A fractional difference can have bit 6 set too.
    # Mask the step exponent before combining signs. Share the pointer
    # skip at 2053 to keep the dispatch table entries from 20DE free.
    0x20c0: "31 16 dc 31 16 32 82 20 40 2d d9 24 56 21 80 82 21 80 2c d9 31 16 e5 2f 7e 2f 53",  # compare to limit, follow exit or repeat
    # 1550 groups input then output in А, П, М order. The surviving
    # routines select the matching physical device and direction.
    0x20de: "16 00 1f 00",  # input А and П
    0x20e4: "16 77 1f 7e",  # output А and П
    0x20e2: "17 57",  # ВВОД М, input direction at 3757
    0x20ea: "31 1d 1b",  # direct subroutine
    0x20ed: "14 16",              # PRINT dispatch to formatter
    0x20ef: "31 1c da 31 1c da",  # computed branch or subroutine
    0x20fb: "31 13 ea",  # negative index result at 20A3, error 7
    # At grammar cursor 2740, skip A8 (emit count) if R1 is zero.
    # The second visit at 2745 precedes a mandatory comma.
    0x2140: "b0 81 20 40 2c fa b0 5c 89 58 3b",
    0x214c: "31 17 be 23 0f f0 3b",  # clear via 17BE and start at RAM 0F
    0x2153: "8d 4a 20 00 2c 5d b7 4c 20 00 3b",  # compare program cursors, moved out of F02/F03
    # End delimiter sets RAM 06 to 3, even without a start delimiter.
    # R5 = end * 4 + saved start * 2 + count presence.
    0x215e: "24 06 6c 21 04 24 58 24 58 81 c5 3b",
    0x21fa: "24 06 25 58 3b",  # save start presence at cursor 2745
    0x216a: "86 f0 8c f4 24 5b 70 20 00 2c 84 24 5c 40 20 00 2c 84 02 e4 3f",  # copy edited tail back via 2184
    0x217f: "86",                 # load R6 before C7 80 CB 3B
    0x21c0: "25 47 31 0f e0 2f 9a", # finish line insertion and re-prompt
    0x21c7: "8a cd 8c f7 31 15 1d", # immediate cursor from RA:RC, set RF
    0x21ce: "31 11 b6",  # return from subroutine
    0x21d1: "01 53 2c e5 2f ec",  # end check, leaving 21D8 for 2A04/2A0F
    0x21d8: "14 00 31 07 13 31 01 cc",  # compiler cleanup and error 2
    0x21e2: "31 01 cc",           # warm prompt after diagnostic
    0x21e5: "02 c0",  # next statement
    0x21e7: "02 c7 2f a6",  # edit entry from 00A2
    0x21ec: "24 4a 20 ef 2c ce 31 01 cc",  # check subroutine stack before warm prompt
    0x21f5: "31 01 6b 2f 9a",     # command dispatch
    # 223F loads the one-based numeric index from RD. B4 high carries
    # direction (8) and format (0..5). The original reader uses RE:78.
    # 228A formats fixed-point values. 2E3C also handles E notation.
    0x2240: "c4 a4 21 04 2c fa a4 21 08 2c 63",
    0x224b: "b6 58 2e 51 0f d3",
    0x2251: "1a 26 0c ca 24 37 c5 a4 21 02 2d 8a 6c c2 0e 3c 2f 7a",
    0x2263: "01 4c f2 24 37 c5 03 19",
    0x226c: "10 c2 11 44 b1 68 2e 76 2f 6c 3b",  # buffered output, moved out of F02
    0x227a: "8d 5c 2f e9",  # advance numeric variable
    0x227f: "23",  # separator 1F, operand survives at 2280
    0x22c0: "f4 6c 25 60 31 15 1d",  # initialize expression
    0x22c7: "31 1a 00 31 17 e3 24 7e 25 60 6c 25 53 6c f7 6c e3 31 1a d4 31 0c 0c 3b",  # redisplay line for editing and resume input
    0x22df: "01 4c 00 40",  # clear numeric workspace before binary decode
    0x22e4: "b4 cc b0 c6 3b",  # restore end and workspace
    0x22e9: "a4 21 01 2d 83 2f 7f",  # insert separator for formats 1 and 3
    0x22f3: "b1 42 c1 b1 42 c0 3b",  # count remaining characters for delete
    0x22fa: "a4 21 08 2c df",  # F02 binary only, stop at 22FF for F03 binary
    0x2340: "2e 4c 2f 4e",  # advance exponent before decimal point
    0x2344: "b5 20 2e 2d 79 2f da",  # recognize decimal point
    # 2319 consumes the sign and packs digits into the decimal workspace.
    # B4 low counts digits, B2 high marks the point. In exponential input
    # the two exponent digits give 2*(5*tens)+units, negated for '-'.
    0x234c: "82 5c 94 68 d4 2e 23",
    0x2353: "a4 21 02 2d 72",
    0x2358: "1a 57 08 f6 f7 1a 57 95 95 95 95 95 f2",
    0x2365: "1a 57 95 b2 b2 c2 b7 20 00 2d 72 42 c2",
    0x2372: "82 21 7f 83 c3 2f 00 6c e2 2f 23",
    0x23c0: "83 c3 2f 9f",  # four-digit binary magnitude, finish via 239F
    # Compare saved length-slot pointer with B7. Empty strings require
    # compiler cleanup (3400) before error 32, otherwise resume via 2BEB.
    0x23c7: "3f b6 5c be 77 20 01 2d d5 b6 58 0b eb 3b 14 00 31 13 d1",
    0x23da: "82 62 c2 2f 4e",  # skip leading zeroes, decrement exponent only after decimal point
    0x23e3: "01 6a 25 37 24 50 25 38 3b",  # restore pending lines and program start
    0x23ec: "31 11 aa 02 6c 3b",  # select output device then enter buffered loop
    0x23f5: "1d a7 3b",           # restore program cursor before buffer reset
    0x23f9: "b0 5f 89 5b 3b",  # skip the four square-rewrite tokens at 2E0E for longer exponents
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
