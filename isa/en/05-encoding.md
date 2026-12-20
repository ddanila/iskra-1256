# Encoding grammar

The first byte selects a family. In the reference diagrams a fixed digit belongs to the opcode. Each x is a variable low bit. Read the field as an unsigned integer. The second byte, if present, follows in ROM.

| First byte | Field | Second byte |
|---|---|---|
| 000xxxxx | Five low target page bits | Target offset |
| 20–23 | Logic or addition | Literal |
| 24–25 | Direct RAM | Cell number |
| 26–29 | Table or bus | None |
| 2C–2F | In-page transfer | Target offset |
| 30 | Indexed dispatch | Destination page |
| 31–3F | Selected singleton operations and gaps | See map |
| 40–FF | Memory or constant operation | None |

## Read the regular part

In the upper three quarters of the map, the top pair 01, 10 and 11 usually selects subtract, add and store respectively. The next pair selects B byte, low nibble, high nibble or A byte. The low four bits select a B cell. For the other three forms, bit 3 selects indirection and the remaining bits select A.

Two ranges break the pattern. At 58–5F and 68–6F, bit 2 selects addition when set and subtraction when clear. The low two bits encode K minus one. The first range writes back. This explains the missing indirect nibble subtract operations.

## A byte in two radices

The byte BB is 273 in octal, or 10111011 in binary. Split it as 10 · 11 · 1 · 011. This is addition, byte A, indirect, index three. The assembly is `ADD [A3]`.

Rules · ENC · A · B · IND · K
