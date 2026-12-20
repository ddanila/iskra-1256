# Arithmetic and data movement

Let a denote the incoming ACC and b the selected byte. For a nibble read, zero-extend the selected four bits into b. Both operations update the entire accumulator.

| Operation | ACC | W1 | W2 |
|---|---|---|---|
| Add | (a + b) mod 256 | lo(a) + lo(b) ≥ 16 | a + b ≥ 256 |
| Subtract | (a − b) mod 256 | lo(a) ≥ lo(b) | a ≥ b |

Here lo(x) is x mod 16. Subtraction reports **no borrow**. Subtracting 01 from 10 gives 0F with W1 clear and W2 set. Neither operation consumes the incoming flags.

## Stores

ST copies ACC to memory. ST.L and ST.H replace the selected nibble with lo(ACC) and preserve its neighbour. Each clears ACC and preserves both flags. For example, ST.H of 12 into 47 writes 27.

ADDK.ST and SUBK.ST perform arithmetic with K first. Write the byte result to the retained cell on page zero, clear ACC and keep the arithmetic flags. The reconstructed EA becomes that page-zero address.

## Logic

Use bitwise XOR, AND or OR with the immediate. W1 is set exactly when the result is zero. The manual leaves W2 unspecified. In the reconstructed profile, XORI uses carry from a + b, ANDI uses carry from a + (a AND complement(b)), and ORI clears W2. Complements are eight bits wide.

Rules · ARCH · K · LOG · FREE · CARRY
