# Memory and register windows

ROM and RAM have independent address spaces. The ROM reader addresses 64 pages of 256 bytes. Each installed image supplies 16 KiB. X1:30 selects an external image in the reader experiment. The BANK instruction changes a call latch within that image.

The base machine has 16 RAM pages of 256 bytes, or 4 KiB. The architecture allows up to 256 pages. The model accepts a contiguous installed capacity in bytes, with profiles of 4, 8, 16, 32, 48 or 64 KiB.

| RAM, inclusive | Name | Role |
|---|---|---|
| 0000–0007 | D | Decimal accumulator |
| 0008–000F | O1 | First decimal operand |
| 0010–0017 | O2 | Second decimal operand |
| 0018–001F | A0–A7 | Short cells and indirect pointers |
| 0020–002F | B0–BF | Short byte cells |
| 0030 onward | General | Remaining installed memory |

## Address calculation

A direct operand selects 00 followed by its byte. An A index selects 0018 plus the index. A B index selects 0020 plus the index. For [Aj], read the pointer byte at 0018 + j first. Join PAGE to this byte, then perform the data access. If the result aliases the pointer, the old pointer determines the destination.

PAGE changes only through the PAGE instruction. Ordinary data accesses retain the final address in EA. The decimal loop uses the same address counter. With c the ACC value before BCDADD or BCDSUB, EA becomes 70 + (7 − c mod 8) for O2 and F0 + (7 − c mod 8) for O1. The drawings and the manual support this. It has not been measured on a board.

Rules · ARCH · A · IND · B · DIRECT · K
