# Fetch and sequencing

Split PC into a six-bit page and an eight-bit offset. The following definitions use mathematical integers. The result is a 14-bit address.

    page(p)    = floor(p / 256)
    offset(p)  = p mod 256
    next(p, n) = 256 × page(p) + ((offset(p) + n) mod 256)

Read the opcode at PC. If its header has two bytes, fetch the second at next(PC, 1). A normal instruction resumes at next(PC, header length). Treat read failure as a model outcome before retirement. The effect of a missing byte on a historical board is unresolved.

## Fetch across a boundary

At 12FF, the byte 23 selects ADDI. Its immediate comes from 1200. If that byte is EE and ACC is 12, the new ACC is 00, W1 and W2 are set and PC becomes 1201. The next physical page is never selected.

## Indexed reads

TABLE reads the byte at the old page and old ACC offset. PC still advances by one. DISPATCH reads its page byte first and its indexed byte second. Repeated addresses denote the same ROM cell. Each read still occurs in order.

## Time

The entry times are nominal microseconds at 6 MHz. The logic-unit manual describes an additional 1 µs refresh after more than 46 µs of continuous RAM accesses. Device waits and field lengths also affect timing. An instruction count is insufficient to reconstruct elapsed time.

Rules · ARCH · SEQ · OTHER
