# A one-page executable RAM adapter

Can a 4 KiB Iskra load and run a native program without rewiring its
processor? The best first experiment is a removable adapter with a
256-byte loader ROM and a 256-byte dual-port RAM. It needs access to
two buses. In experimental mode it takes the place of the selected
program card and answers as one additional page of data memory.

This tests a small part of the [FAST executable RAM model](fast.md#executable-ram-experiment).
It leaves the original 4 KiB as data memory. Executing from the original
chips themselves would require giving the fetch path access to П1.

The [circuit investigation](adapter-paths.md) tests call isolation,
data visibility and both ROM waits. The availability of $2000 on
the actual expansion bus remains conditional on local address decoding.

## Evidence for two sockets

Use the 5.282.171 backplane in [album 932](revision.md), scans 17–21.
The numbers below refer to that drawing. Confirm the installed revision,
card population and connector accessibility before assuming a spare slot.
The processor manual is [record 3](museum.md), §7, tables 7–8.
Record 4, 3.061.013 ТО §2.1, identifies 015-93-П as **ROM**.

| Signal | Program side X13, scan 19 | Data side X23, scan 20 |
|---|---|---|
| Call on 13 | Вызов ПЗУ | Вызов памяти from X5:17 |
| 14 | Unused here | Write/read from X5:19 |
| 15 | Low program address bit | Low/high byte from X4:17 |
| Reply on 16 | To X5:10 | Via X20:12 to X6:12 |
| Address | 17–29 plus contact 15 | 17–32 plus contact 15 |
| Byte data | 33–40 toward П6 | 33–40 bidirectional |

These are separate signals even where pin numbers match. The
[transcription](revision-932.csv) covers the low 14 program bits,
the byte command and АМП1–15. Scan 17 also pairs X3:37 with X23:32
(АМП16). Check its idle level. The [remaining ROM select](revision.md#the-remaining-bit)
on contact 30 is separate from the program counter.

The manual uses negative logic. For byte transfers the low eight bus
lines carry **either** byte of a word. Form the logical byte address
from the inverted word address shifted left once and the inverted
МЛ/СТ bit. For example $200A and $200B share word $1005. Pin 15 is
high for the first and low for the second. Both use data contacts
33–40. Table 8 gives 8/16 on pin 9, but X23:9 and X25:9 are blank
on scan 20 and the upper eight data contacts are blank at X23.
The experiment assumes byte cycles only. Confirm that assumption on
the actual expansion interface, including any DMA devices.

On scan 21 the ROM reply at П3 net 110 passes through D13, D34 and
the D15 blocking logic. The memory reply is a separate input at 212.
On the [П7 v3 reconstruction](p6.md), X1:16 is called BBUSY and
connects to open-collector D14 pin 13. Treat it as a reply from a
selected card. Pulling it low to request extra time could acknowledge
a fetch prematurely. Record 4 §§3.13–3.18 specifies a low reply
450–550 ns after ROM call, inverted data and open-collector outputs
for that module. This gives a reference waveform for comparison.
Measure the installed card independently. For RAM, §7.2 of the
processor manual specifies the call/reply sequence. The 1 µs bound
there concerns call withdrawal after reply.

## Cold boot without a П7 patch

Select the adapter before power-on. For the first bench test remove
the selected ROM card and ensure no other card can answer. A later
pass-through interposer could isolate the card's call input on 13
if measurement shows that an inactive call releases both reply and
all eight data lines. Otherwise switch the returns as well. Never
assume an open-collector bus gives priority to the new card.

| Byte range | Program reads | Data accesses |
|---|---|---|
| $0000–00FF | Loader | Stock RAM |
| $0100–0FFF | Unused | Stock RAM |
| $1000–1FFF | Unused | No responder |
| $2000–20FF | Shared page | Same page |
| Above $20FF | Unused | No adapter response |

The loader reads device 8, writes the page, reads it back for the sum
and dispatches to $2000. It supplies its own entry at $0000, so no
jump out of the stock interpreter is required. [Reset](fetch.md)
can start at $0100. Provide a reset stub before using that path.
Use only a one-page tape for this experiment. A real loader should
reject larger page counts before writing. The standard loader accepts
up to 32. The sparse map is sufficient for the test program only.
For the general 16 KiB FAST target add 4 KiB at $1000 and expand
the shared region to $2000–3FFF, assuming only 4 KiB already installed.

## Reproduce the test

Run `make fast-bus`. The [test program](../tools/fast/bus.py) changes
the immediate operand at $200A from 1 to 42 and stores the result
at $0020. The functional CPU runs on the full simulated machine and
produces `build/fast/bus.txt`. The [bench](../cosim/exec_page_check.sv)
then reconstructs active-low transactions from those logical events
and checks a separate [one-page model](../rtl/exec_page.sv) against
the trace. The page starts unknown. Only data writes populate it.

The trace needs 256 loader writes, 256 readbacks, one patch and 12
program byte fetches from the page. Every other data address fits
in the base 4 KiB. The bench checks all address selections, delayed
acknowledgement, simultaneous reads of the patch and disabled outputs.
It would fail if the CPU needed another expansion page.

This is a trace replay. It cannot establish physical signal visibility,
propagation delays, collision behavior or that a stock machine boots
the cassette. The ready and write-commit events are test inputs.
A prototype needs a single write pulse per call, settled data before
reply, release after call withdrawal and a defined same-address policy.

## Could the write side be passive?

A shadow adapter needs only to observe stores. It still needs to drive
the program bus. If local writes are absent at X23 there is a second
place to look. On the original 5.282.351 and K507RU1 П1 combination,
a pass-through under П1 can observe the chip inputs directly. This
is a separate wiring option from the 5.282.171 experiment.

Run `make board-check` to check the [KiCad nets](../tools/wiring.py).
The П1 connectors expose ten address coordinates, two bank selects
(X2:10 and X1:42), four write controls (X2:4,6 and X1:44,46)
and two groups of eight inverted data inputs paired on the backplane.
Capture the four write controls independently. A nibble write must
leave the opposite nibble alone. Verify the [coordinate permutation](datapath.md)
and bank polarity with known stores. The later П1 v2 design has
different signals. Do not apply this pin list to it.

For example, mirror local $0200–02FF to program $2000–20FF. Change
both the loader destination and the patching program's data page to
$02 while keeping the jump target at $2000. Reserve the local page,
initialize every byte before fetching and compare a readback with
the observed program bytes. The [live circuit experiment](adapter-simulation.md) tests this alias.
The replay above uses matching addresses on the two buses.

The board check also follows П7 v3 X1:13 to D3 pins 2 and 14 and
D12 pin 3. D13 pin 6 feeds both D27 pin 2 and D14 pins 11–12.
D14 pin 13 returns to X1:16. These connections make call isolation
worth testing. They do not establish release times or compatibility
with a particular backplane.

## What to measure before layout

1. With stock cards installed, compare X13:13, 16, 15, 29 and 33–40
   during power-up and НУ. Establish the address, data and reply
   sequence, selected card and the level on 30. Check the connector
   and mechanical clearance for a reversible adapter.
2. Passively capture X23:13–16, address and data during the
   [startup RAM probe](startup.md). Compare a write in local RAM with
   an unpopulated-page request. Scan 17 gives X5:17 for the expansion
   call and a separate X6:20 path for the local interface. Visibility
   of local writes at the expansion connector remains an open question.
3. If every local write is visible, try shadowing one initialized local
   page. Its mirror needs no RAM reply driver, but must see all writers
   and use a loader that writes to the local page. A missed store leaves
   stale code. If only expansion calls are visible, use the dual-port
   page with its own data reply. Confirm that no installed RAM answers
   the same address.
4. Test isolated reads and writes to even and odd bytes, then power-on
   boot and the patch. Capture the write to $200A and its next fetch.
   If a prefetched byte survives the write, insert a control transfer
   before executing the modified location and repeat.
