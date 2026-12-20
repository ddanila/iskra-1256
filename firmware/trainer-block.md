# A trainer program on cassette

In the [DAC byte map](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer#rom-audit),
select **П10 + П9 trainer** and **Record and load both programs**.
RECORD saves each version of [9+3](walkthroughs.md) and reads it back.
For a block written before the end of a statement, compare
[the class saved for an assignment](trainer-pause.md) and
[the workspace address saved by COMMON](trainer-grammar-faults.md).
A new machine receives just the bytes, then TAPE and DISPLAY. The
ALGOL program prints `A=12.0000` and the FORTRAN program prints
`0.120000E+02`. A second load of the ALGOL block reports `!0145 ERROR`
and still runs the program. Only the checksum changed.

To change the payload instead, compare [two copies of the same block](trainer-record-fields.md).
The DEBUG listing can print its own end word. A function can finish
its calculation and replace part of the address that should receive it.

## What the drive reports

The [logic unit manual](../docs/logic-unit.md#cassette-interface),
3.030.002 ТО §6.9, describes the 3.055.146 cassette interface for
005-33-01. Table 10 on printed pp. 30–32 distinguishes a command,
its reply on the state lines and the value on the information bus.
Numbers here are hexadecimal. In particular, a reply of two and an
input of zero can both be true in the same transaction.

| Command | Information | Use in П10 |
|---|---|---|
| $00 | OUT = $08 | [Select device eight](trainer/16_startup.asm#L34) after announcing TAPE or RECORD |
| $0B | OUT = $0F, $04, $00, $0C or $08 | Rewind, write forward, stop writing, play forward or stop playback |
| $0F | IN = extended status | Check ready ($01), beginning after reverse motion ($02), moving ($08) or write protection ($10) |
| $08, $09 | OUT = data | Start a recording, then supply continuation bytes |
| $0C, $0D | Read request | Find the first separator, then prepare a byte |
| $04 | State = busy, complete or fault | On a completed $0D, take the byte on IN |

In §6.9.3 the third command bit participates in the read gate. Table 11
on p. 34 selects the extended status for ВУС ($0F). For a forward read
without ВУС, the eight information bits come from positions 2…9 of
Рг2. This explains the order in [the poll](trainer/10_translation.asm#L1365).
The trainer sends $0D, checks ready with $0F, then polls with $04.
Only **after** the final $04 does $158F exchange IN. Supplying the
byte at $0D alone loses it to the later calls. See the [short TAP
control](../docs/firmware-audit.md#record-and-automatic-verification).

[П7 at $3285](p7/32_tape.asm#L136) captures IN **before** dispatching
on A0.low. Its [poll](p7/32_tape.asm#L170) stores the reply without
changing W1 and tests for a missing interface right there. П10 masks
ACC at $1562. This writes new flags and uses the masked value to
select one of four offsets at $1566.

| Low bits | Slot → destination | What to watch |
|---|---|---|
| 0 | $1566 → $156A | [Interface timeout](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=156A&recording=p12-interface#machine-code). IO cleared W1, ANDI set it again and the first offset entry calls $0115 |
| 1 | $1567 → $155B | [Busy](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1564&recording=p12-load-fortran#machine-code). DISPATCH clears ACC and the next store clears B0. Test readiness again |
| 2 | $1568 → $156F | Add zero to zero. W1 and W2 clear. The reader can take the byte |
| 3 | $1569 → $156C | [Framing fault](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1564&recording=p12-separator#machine-code). One minus one sets both flags. Return to the test before the next store |

Zero models the CPU timeout when no interface answers. Table 10 lists
one, two and three for an answering controller. For command $0C a data
bit before the first separator can cause status three. For $0D the
separator must be tenth. In **p12-separator** the controller rejects
frame 27. The initial separator was frame one, so only 25 data bytes
reached RAM in each attempt. The last went to $0020.

## What RECORD saves

[Select the command](trainer/10_translation.asm#L1281) with BF = $10
for TAPE or $11 for RECORD. During numeric input the earlier test
at $10F5 diverts both commands to 0035. Otherwise A0 starts at zero
and counts retries. [Rewind](trainer/1d_selectors.asm#L452) only if
the beginning flag is absent. Wait while the motion bit is set.
A fresh $0F after the settling delay checks readiness again. RECORD
checks write protection separately. A reply of two with IN = $13
takes [the 0144 path](trainer/10_translation.asm#L1310) before
the first write.

[The delay](trainer/10_translation.asm#L1244) stores ACC in A4 and
clears A5…A7. A7 must wrap 256 times to wrap A6 once. Each A6 wrap
advances A5. The final subtract-one borrows when A5 reaches A4.
The loop takes `9 + 393990 × ACC` retired instructions including RET.
For example the FORTRAN load enters with one at step 1,841 and returns
at 395,839. That count includes both endpoints. The same registers
become data, sum, page and offset when the transfer starts.

The [loop calculation](../tools/trainer_record_end.py) counts the visits
to each instruction. In one interval A7 increments 65,536 times.
Of those increments 256 reach the middle loop, so $14F0 executes
65,280 times. Exactly one increment of A6 reaches the outer loop.
Weight the visits by table 1 of 3.030.002 ТО, printed p. 4, to obtain
997,917.8 μs from entry through RET. This is a nominal time, subject
to the [timing limits](../docs/accuracy.md). The reader checks the
individual counts in **p12-record-algol**. Look for one interval
before the write, five at start, one after the sum, one after the
second rewind test and two at playback.

Why wait after the sum? At the documented 500 μs per bit, ten time
slots take 5 ms. Even if the checksum has only just started when
the preceding byte finishes, the delay allows many such periods
before the stop request. This is consistent with letting the
last byte finish. It does not measure when the tape is magnetized.

| Block offset | RAM or source | Treatment |
|---|---|---|
| $0000…0017 | $0000…0017 | Three eight-byte decimal groups |
| $0018…0FF7 | $0020…0FFF | Skip the live A registers. B0 is included |
| $0FF8 | A5 | Sum of the preceding 4,088 bytes modulo 256 |

[Advance](trainer/10_translation.asm#L1488) tests the low borrow from
zero minus A6. It recognizes page zero because every payload page
is below $10. At $0017 it substitutes $1F before incrementing A7.
A full carry from $FF increments A6. At page $10 the sender takes
the sum instead of reading another RAM page. [The continuation
helper](trainer/06_arithmetic.asm#L1296) sends both the remaining
payload bytes and the sum. The final send goes through the delay
without testing W1 at $1538.

The firmware samples RAM while it works. In **p12-record-fast** the
initial reply of one stays in B0 until $1541 reads $0020. In
**p12-record-cold** a single busy poll makes $155B overwrite B0 with
zero. Compare these two files. Only offset $18 and the checksum differ.
The sum falls from $22 to $21. This is a useful check on any model
that snapshots the whole memory before the first write.

## One reader, two uses

[Read or verify](trainer/10_translation.asm#L1396) stores the incoming ACC
in A2, rewinds if necessary and starts playback. The $0C request consumes
no payload. The loop issues one $0D per data or checksum byte.

```text
for each received byte in A4
    if A6 = $10
        stop playback
        difference ← byte(A4 − A5)
        return failure if difference − 1 has no full borrow
        return success
    PAGE ← A6
    if A2 = 0
        RAM[PAGE:A7] ← A4
    else if RAM[PAGE:A7] differs from A4
        return failure
    add A4 to A5 modulo 256 and advance A6:A7
```

PAGE clears ACC. At $1598, zero minus zero sets W1 for TAPE and
zero minus one clears W1 for RECORD. Step through [RECORD at
$159B](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=159B&recording=p12-record-algol#machine-code)
to see the comparison at B0. The just-written ALGOL block agrees
through $0FFF and has sum $60. The FORTRAN block has sum $C6.
On a successful read $15B2 falls through. $12 plus $BD selects
the dictionary token $CF and prints **0022 END OF FILE**. This
message also appears at the end of a successful RECORD.
On a cold load, the first message is **0020 TAPE**, followed by
cursor home ($01). The final message overwrites that banner.
Compare the transcript with the [display cells](../docs/bosgi.md).

### Why DISPLAY works after 0145

Follow [the changed sum](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=15AF&recording=p12-checksum#machine-code).
TAPE has already stored the last byte. The received sum is $61
and the recomputed sum is $60. The [difference](trainer/10_translation.asm#L1448)
is one. Subtracting one gives zero **without** a borrow, so W2 takes
$156C. Equal sums would have produced $FF **with** a borrow.

$15BA checks A3 before testing A0. For a transfer error A3 is zero.
A0 values zero and one request another attempt. At two, [cleanup](trainer/10_translation.asm#L1481)
stops playback and computes the comparison again. That fourth
comparison produces no fourth read. The caller discards the result
and reports 0145. No step restores the old program. DISPLAY runs
the program left by the last load. This result is specific to
changing the sum alone. A partial or damaged payload need not run.
In [a second control](trainer-waits.md#how-tape-reaches-2296) the
recorded sum stays intact. A single bit in the payload changes the
state used by the next key and exposes the return at $2296.

Compare **p12-drive** with **p12-interface**. Both print 0143 and
skip retries. In the first, the drive drops ready on the separator
request. The interface still answers $0F with two and gives zero
on IN. $1F59 falls through to the call at $1F5B. In the second,
selection, the two ready checks, the play command, the separator
request and the next ready check all receive replies. The seventh
request, $04, times out. Both paths reach [the same handler](trainer/01_runtime.asm#L22)
and set A3 to one.

## Two reports of 0143 in one RECORD

Start with **p12-record-fast**. Press RECORD immediately after
power-on. The control writes the 4,088 payload bytes and the sum
$22. Move the loss one request at a time. The counts below are
bytes accepted by the forward model. The number of reports counts
calls at $011F. Cursor home makes the second message overwrite the
first.

| Recording | Change | Bytes accepted | Verification | Reports |
|---|---|---:|---|---:|
| p12-end-payload | Ready drops on the final RAM byte | 4,087 | Skipped | 1 |
| p12-end-sum | Ready drops on the checksum | 4,088 | Tests device five | 2 |
| p12-end-poll | No answer to the checksum completion poll | 4,088 | Tests device five | 2 |
| p12-end-stop | No answer from stop write onward | 4,089 | Tests device eight | 1 |
| p12-end-verify | Ready drops on the verification separator | 4,089 | Rewinds to position zero | 1 |

The sender at $09E8 returns through $09EF in both cases. For a
payload byte, the [return to $1548](trainer/10_translation.asm#L1346)
jumps to $1538 with W1 set and RECORD ends. For the checksum the
return goes to [$154D](trainer/10_translation.asm#L1355). ACC is zero
even after a fault. Adding one clears both carries. The delay
preserves A3 and the device selection. $1550 sends stop write, then
$1552 ignores that reply too. Verification begins at $1553.

Follow [the timeout on the sum](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F62&recording=p12-end-poll#machine-code).
With one rewind poll and no busy replies, eight commands precede
the first write. Each byte takes three requests, so the checksum
poll is request `8 + 3 × 4089 = 12275`. Status zero dispatches to
$156A. The handler returns through $156C and $156E to $09EF.

The first 0143 changes the recipient. [Selecting the CRT](trainer/0c_console.asm#L50)
for the final cursor home leaves device five selected. Command zero
disconnects other devices from the bus, without canceling work they
have already accepted. See [3.050.187 ТО §6.3.2, p. 20](https://retro-computer.ru/Lists/DocumentList/Attachments/3/ISKRA-1256%281982%29_Processor.pdf#page=12).
No selection intervenes before these four commands.

| Instruction | Command | OUT | How the firmware uses it |
|---|---|---|---|
| $1F62 | $0B | $00 | Stop write. Ignore the reply |
| $1F53 | $0F | $00 | Check bit zero of IN |
| $1F62 | $0B | $08 | Stop playback in the error handler |
| $1F62 | $0B | $0F | Rewind in the same handler |

The second 0143 comes from a clear bit **on the display path**.
The [status code and IN](https://retro-computer.ru/Lists/DocumentList/Attachments/3/ISKRA-1256%281982%29_Processor.pdf#page=13)
travel on separate lines. At [$1F54](trainer/1d_selectors.asm#L480)
XCHG moves the status to OUT and takes IN. The store saves IN in
A1, ADD reloads it and AND tests its low bit. Neither the status
code nor the IO flags reach the branch. A3 is one at $15BA and
there is no retry.

In the model XCHG clears IN and the CRT leaves it at zero.
The CRT answers two even for $0B and $0F. The [processor manual
§6.3.11](https://retro-computer.ru/Lists/DocumentList/Attachments/3/ISKRA-1256%281982%29_Processor.pdf#page=14)
specifies status zero for an unsupported command. Changing only that
code cannot change this branch. Setting bit zero on the information
bus could. See the [display interface drawing](../docs/bosgi.md#configuration-boundary)
and [open question 133](../docs/open-questions.md) for the limit of
this interpretation.

## Reproduce the comparison

```sh
make firmware-cassette-verify RESTORED=1
cmp -l build/firmware-cassette/p12-record-{fast,cold}.block
```

Expect `cmp` to report differences at one-based positions 25 and 4089
and exit with status one. Its byte values are octal. See
`build/firmware-cassette/p12.json` for each command and status count,
dispatch slots in order, retry counters, checksum comparisons,
final position and hashes. The ALGOL recording also gives nominal
delay times in `delayByCount`. [The generator](../tools/trainer_block.py)
creates the medium by sending a [keyboard program](trainer-replays.json)
to an unmodified trainer. The reader starts with cleared RAM and only
that medium. The native [forward model](../third_party/dac-emulation/machines/iskra1256/cassette.h)
and a [separate circuit stimulus](../cosim/p12_trial.h) agree on the
recorded transactions. The [checked algorithms](../tools/block-algorithms.mjs)
use the pre-instruction state to predict the stores and branches.
The [reader export](../docs/firmware-audit.md#publish-to-dac) also replays
the transfer in fresh browser instances.

These are logical byte and status experiments. Table 10 ties completion
of the first write to erasing a gap, and completion of a continuation
to the **previous** byte finishing. The model accepts a byte at the
completion poll. It does not time the physical commit, reproduce the
write pulses or decide what survives a power loss. The busy counts,
initial marker and faults are explicit inputs. The raw `.block` files
do not encode tracks or separators. Keep them separate from [П7
TAP zones and audio](../docs/cassette.md).
