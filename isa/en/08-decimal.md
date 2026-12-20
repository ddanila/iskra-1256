# Packed decimal fields

D, O1 and O2 store 16 decimal digits each. The least significant digit is the low nibble of the first byte. Valid nibbles range from zero to nine.

## Control in ACC

| Bits | Meaning |
|---|---|
| 2–0 | Source byte offset s |
| 3 | One selects O1, zero selects O2 |
| 6–4 | Ignored by the reconstruction |
| 7 | Inject one unit of carry or borrow |

Process 8 − s bytes. Pair D[i] with O[s+i], starting at i = 0. Read the source and destination and write the resulting destination before moving to the next byte. Higher destination bytes are unchanged. The last participating source is always byte seven.

## One digit

For addition, add both digits and incoming carry. Emit the residue modulo ten and pass one if the sum reaches ten. For subtraction, subtract the source and incoming borrow from the destination. Emit the nonnegative residue modulo ten and pass one when the difference is negative. Process the low digit before the high digit.

ACC clears. The reconstruction retains W1 from the final low digit and W2 from the final high digit, reporting carry for addition and no borrow for subtraction. For BCDSUB using O2, copy the final W1 to W2.

## A one-byte field

With ACC = 8F, D[0] = 99 and O1[7] = 00, BCDADD adds a rounding unit. D[0] becomes 00. Both digits carried. D[1] through D[7] stay untouched.

Rules · BCD · OPEN
