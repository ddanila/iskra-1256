# Why does RECORD fail on the short tape?

The trainer saves 4,089 bytes in one block. The simple cassette adapter
accepts zones of 256 bytes, as П7 writes them, so it cannot complete a
trainer save. Its failures show how the firmware retries and reports.
To save a program and run it on a fresh machine, use the
[П12 model](trainer-block.md).

## END OF FILE

Start with 4 KiB and an empty virtual cassette, then press TAPE once
(contact $27). The trainer prints `!0020 TAPE` followed by
`!0022 END OF FILE`. Both CPU models agree through the final keyboard
wait at 1,366,056 retirements. The browser repeats the result in
`dictionary-eof`. With the cassette disconnected, both models print
`!0143 ERROR` after 3,058 retirements.

1. $1506 calls $1572, which calls $1F36. Command $0F at $1F53 queries
   **device 8**. A disconnected device gives a zero low bit and $1F59
   falls through to $1F5B. The attached drive supplies 1, returning
   via $1F5D. Execution continues at $1F3A.
2. On the empty adapter, command $0C fails to open a zone. Command $04
   still returns 2, so the dispatch at $1564 reads $1568 and goes to
   $156F. Command $0D at $158A supplies zero on 4,089 reads. The
   first 4,088 bytes reach $0000–0017 and $0020–0FFF via $15A5.
   The final byte, the accumulated sum and the subtraction of one
   produce $FF. $15AF falls through to the return at $15B1.
3. $1508 calls $15B2. W1 is clear, so $15B4 loads $12 and $15B6
   calls $0D89. Adding $BD selects $CF. $0DAF calls $0CE7, which
   reads length 11 at $0B84 and offset $2D at $0BCE. $0A07 reads
   $0A2D–0A37 in order. The first E also ends PAUSE and the last E
   begins ERASE. $0DE9 returns to $15B8 with stack depth restored.

The [logical cassette adapter](../third_party/dac-emulation/machines/iskra1256/cassette.h)
has a 256-byte service inferred from П7. Both processors use that
service in this comparison. The [separate П12 model](trainer-block.md)
uses the command and data selection in the [logic-unit manual](../docs/logic-unit.md#cassette-interface).
It also reaches END OF FILE after a nonzero, verified block. The
message alone cannot identify the physical end of a recording.

| Additional native control | Observation |
|---|---|
| TAPE twice on empty media | Two EOF messages, 2,732,332 instructions |
| RECORD on empty media | !0145 ERROR after 12,369,059 instructions |
| RECORD then TAPE | Polling at the second contact's 20 million instruction limit |
| One zero zone, a two-zone П7 save, two consecutive saves or a save missing its final zone | Still polling at the limit. The adapter reports busy after 256 bytes |
| Save missing one byte | Host rejects the partial zone before boot |

A П7 save is a format control. No verified trainer recording is available
here, so an exhausted valid trainer file remains untested.

## RECORD and automatic verification

| Session | Contact | Last line | Retirements |
|---|---|---|---:|
| dictionary-disconnected | $27 | !0143 ERROR | 3,058 |
| dictionary-eof | $27 | !0022 END OF FILE | 1,366,056 |
| cassette-record | $29 | !0145 ERROR | 12,369,059 |

One press of RECORD produces `!0021 RECORD` and starts three write
and readback attempts. The native and circuit logs agree through the
last keyboard wait, including RAM and the bytes left on the cassette.

1. **Write.** The [transfer loop](trainer/10_translation.asm)
   sends RAM $0000–0017 and $0020–0FFF in order. It skips A0–A7 at
   $0018–001F. $1535 sends the first byte with command $08.
   [The helper at $09E8](trainer/06_arithmetic.asm) sends
   the remaining bytes with $09. $154A reads A5, the sum of all 4,088
   bytes modulo 256, and $154B sends it as byte 4,089. The cold sum is
   $23. Entering the FORTRAN and ALGOL examples changes it to $DA and
   $C7 respectively. The transfer length stays the same with 8 KiB RAM.
2. **Media.** On each cold attempt the logical adapter accepts 256
   bytes, then returns zero for 3,833 more writes including the sum.
   Its command $04 still returns 2, sending $1564 to $156F. The saved
   zone matches the first 256 RAM reads byte for byte. Its sum is $9E.
3. **Compare.** The call at $1553 sets up readback with A2 = 1.
   $1599 falls through to the comparison at $159B. The first 24 bytes
   are zero. On byte 25 command $0D at $158A actually returns $02 from
   zone offset $18, matching RAM $0020. However the status query at
   $1F53 and poll at $1561 replace the adapter input before $158F
   exchanges it. A4 therefore holds zero. Subtracting zero and then
   one from $02 leaves $01 with W2 set. $159E branches to $156C.
4. **Retry.** $15B2 takes $15BA with W1 set. A3 is zero. $15C0 tests
   A0 against 2. At 0 and 1, $15C3 increments A0 and $1557 restarts at
   $150F. At 2, $15C6 calls $15A8 to finish the transfer. $15CA calls
   $0D82 with ACC = $65 (octal 0145), increasing stack depth from 3 to
   4. $0DE9 returns to $15CC at depth 3. The last $1557 falls through.

## Reachable cassette branches

| Selector | Destination | Evidence |
|---|---|---|
| $1566, status 0 | $156A | `p12-interface` loses the interface after six answered requests. `p12-drive` loses readiness earlier and bypasses this slot. |
| $1567, status 1 | $155B | `p12-load-fortran` repeats once for every read and completes. |
| $1568, status 2 | $156F | Both adapters reach this slot. Compare IN at $158F with `p12-load-algol`. |
| $1569, status 3 | $156C | `p12-leading` rejects the first frame and `p12-separator` rejects frame 27. |
| $15AF, W2 clear | $15B1 | `p12-record-algol` verifies $60 against $60. |
| $15AF, W2 set | $156C | `p12-checksum` compares the changed $61 against $60. |

[The checksum walk](trainer-block.md#why-display-works-after-0145)
explains why the last subtraction sets W2 even when the arithmetic
result is zero. Compare [the drive manual](../docs/cassette.md#evidence)
with [the interface table](../docs/logic-unit.md#cassette-interface) before
interpreting the media. These trials test a logical stream and
explicit reply sequences. They leave the physical zone format open.

## Reproduce the cassette investigation

`make firmware-cassette-search` explores the short adapter and
`make firmware-cassette-verify` replays the retained controls on the circuit
and runs [the П12 comparison](trainer-block.md#reproduce-the-comparison).
No run supplies a PC, patches RAM or forces device replies.

Reading back a trainer-generated zone hits the 20 million instruction limit per
contact. After the first 256 bytes the adapter stays busy, and a queued second
TAPE contact is never consumed. Protected RECORD leaves the medium empty and
first mismatches at RAM $0026. The timed transport gives the same final
diagnostics as the instant adapter.

Each case under `build/firmware-cassette/` has an aggregate `events` file and a
`transfer` trace. The trace columns are:

- PC and successor, in hexadecimal. The rest are decimal.
- Input ACC with W1/W2 in bits 8/9, then output ACC.
- Stack depths, device input and output.
- Last RAM address (65536 if absent) and value, A4, A5 and media position.

Detailed rows stop at 150,000. Rows C, D and T summarize all commands,
dispatches and the final media state.
