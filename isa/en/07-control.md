# Transfers and return stack

JMP preserves ACC. BNW1, BW1 and BW2 test the old flags and clear ACC on both paths. A taken branch substitutes the operand for the PC offset. Otherwise continue after the operand. All four preserve both flags.

## Calls across halves

CALL supplies 13 bits. The selected half comes from BANK. The assembler checks a symbolic CALL against its bank assumptions. CALL13 spells the encoded portion directly. Both names describe the same machine operation.

The manual describes УСП as complementing a latch. The reconstruction sets BANK to the complement of the **current PC bit 13**. Repeating BANK within a half leaves that selection unchanged. An implementation following the literal toggle description can differ when the latch already differs from PC.

At 12FD, BANK selects half one. At 12FE, bytes 03 45 then call 2345. The physical stack saves 12FF. RET increments the low byte, reaching 1200 and restoring BANK to zero. A logical stack can store 1200 directly.

## Stack discipline

The documented depth is 16. The reconstruction increments SP modulo 16 before writing. RET reads first and decrements afterwards. Within a matched nesting, older frames survive if no push overwrites them. Do not rely on an additional return after a full unwind.

## Indexed transfer

DISPATCH takes a six-bit destination page and indexes a following vector with ACC. The manual describes 2 + n bytes, with n at most 254. Only two bytes form the header. Firmware must supply a valid entry. The reconstructed reader also permits a wrapped lookup into the header.

Rules · BR · OTHER · SEQ · OPEN
