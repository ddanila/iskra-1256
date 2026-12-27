# Running the adapter on the circuit CPU

The most promising passive experiment takes writes at the **original
П1 memory inputs**. A shadow SRAM supplies the instruction byte. The
original memory chips continue to serve data. This requires a second
copy of 256 bytes and leaves 3,840 bytes of local RAM for other uses.
It does not give П6 direct read access to the stock memory chips.

Run `make adapter-report` with ngspice, KiCad CLI and the usual circuit
tools installed. Open `build/adapter/report.md` for the comparisons,
timing table and waveform plots. The digital tests also run under
`make test`. Outputs are disposable. No physical measurements went
into the delay profiles.

## Which connections are enough?

All options need program address, selection, call, reply and eight
data signals on the matching program connector. The
[pin table](exec-page.md#evidence-for-two-sockets) is specific to
5.282.171. Take the selected stock program card out of the circuit
for the initial design. Its isolation is a separate experiment.

| Data connection | Result in simulation | Physical condition |
|---|---|---|
| Original П1 tap | Supported for the K507RU1 model | Observe ten XY signals, two bank selects, four write strobes and both sets of eight inverted inputs. Verify the sampling aperture. |
| Byte-only expansion tap | Ruled out for arbitrary masked writes in the tested model | Would need evidence of a complete merged byte or a visible mask and valid data. |
| Active dual-port page | Supported with exclusive decode | Requires data address and lane, call, direction, bidirectional data and reply. Rule out another responder at $2000. |
| Single-contact live takeover | Conditional | The simulated control and data outputs can release at different times. |

These are separate board hypotheses. The П1 connections come from the
original 5.282.351 combination. The X23 pin assignment comes from a
different backplane. Their digital interfaces can be compared on the
same CPU without asserting that the cards physically fit together.

## What the observer learns

`make adapter-capture` drives the [П2 transaction](../rtl/memory.sv)
through a latched request, delayed service, reply and withdrawal.
The [tap](../rtl/adapter_capture.sv) sees only the П1 bank, XY,
strobe and data pins at a simulated sampling edge. It undoes the XY
permutation and byte bit reversal. An enabled strobe updates four
bits, preserving the rest. The bench mirrors the full address space
for coverage. The live configuration stores only page $02.

The [tests](../cosim/adapter_capture_check.sv) compare both copies
with independent expected values at every byte address, including
both nibble selections. They also exercise a word store, repeated
writes, cancellation on reset and changing XY during a stalled
request with writes inhibited. This last test models the effect of
refresh on the pins. It does not derive refresh timing from a DRAM
controller.

For the expansion alternative, grant the observer a visible address,
direction and accepted-write event. Feed the register through the
[3.055.147 port gates](adapter-paths.md#п2-3055147-revision-1).
A complete byte is visible with 229 high in the tested cycle. During
a low-nibble store of 5 the other four input bits can be unknown.
An observer replacing the entire byte then loses information even
when АС2 is high. A stale register can also silently supply an old
byte. Whether the board ever presents a complete merged byte remains
open. For 3.055.003, preserve unknown АС2 and test the D4 fragment
with and without an upstream qualifier. Both aliasing and exclusive
selection are consistent with that fragment.

## Live cold boot

`make adapter-integrated` runs the [RTL CPU](../cosim/adapter_live.sv)
from $0000. Device 8 supplies two 256-byte zones through the existing
CPU command and exchange path. This is a byte-level fixture. The tape
motor, magnetic waveform and transport delays are outside the model.
The [loader](../tools/fast/ram_exec.py) accepts a single payload page
in this experiment. The ordinary FAST target still accepts up to 32.
The cassette header retains $2000 as its logical destination and entry.

* Passive mode writes and checksums $0200–02FF. Fetches at $2000–20FF
  see only captured data. No expansion reply is generated.
* Active mode selects $2000–20FF for both buses. The CPU waits for
  the page transaction and receives the readback from the same
  [array](../rtl/exec_page.sv) that supplies code. This assumes a free
  window. The standard second RAM board is disabled.

The [comparison](../tools/adapter_live.py) starts both processors
independently. Only the functional reference has an ideal page alias.
Every retirement up to entry into the stop loop must agree on PC,
opcode, next PC and accumulator. Ordered byte writes must also agree.
At stop, inspect the chip arrays and the executable page without
driving either. Compare all 4,096 local bytes and 256 code bytes
with the functional write history. Untouched cells must remain
unknown in this cold-start model.
The FAST loop sums 9 through 1 into $0020, giving 45. Loader calls,
returns and conditional branches execute on the circuit. The assembly
program patches the immediate at $200A through the selected data
page. Omitting just that write at the tap yields 1 in place of 42.
The loader checksum covers local readback and cannot detect a later
missed patch. There is no automatic coherence detector in the adapter.

## What the analog experiment establishes

`make adapter-spice` reads the [П7 v3 netlist](../tools/adapter_spice.py)
and checks diode orientation, RC nets and jumper endpoints. The pinned
revision 1 sheets 3.057.006 and 3.061.014 cover a different design.
I found no matching v3 parts list in the archive. Keep the reconstructed
30, 13, 13 and 11 nF values for C38 through C41. The pF runs divide all
four by 1,000 as a sensitivity check. They do not correct the drawing.

The deck assumes the selected bank, a lumped D12/D13 delay, hysteretic
D13 thresholds, open-collector D14, and a delayed D27 enable controlling
one opposing bit. The KD522 substitutes share an illustrative diode
model. TTL input loading, bus pull-ups, power ramp, thresholds and
gate delays are assumptions. Each deck uses two 1 µs calls a microsecond
apart, followed by a competing driver 25 ns after the second withdrawal.
J0 through J3 in filenames are masks. Bit 0 connects C40 via J3 and
bit 1 connects C41 via J2. Cold runs ramp the supply over 100 ns.
Warm runs start at the DC operating point.

The diode networks can retain charge between calls. With the nominal
J2 warm model the second reply arrived about 32 ns after call for
either capacitor scale. With cold nF capacitors the same model failed
to produce separate replies. A simple R times C calculation therefore
cannot identify a ROM access time. These control delays omit PROM
data readiness and cannot be equated to the 450–550 ns specification
for the separate 015-93-П module.

In the warm J2 nF skew case the reply crossed its release threshold
about 57 ns after withdrawal. The D27 model continued to drive until
about 144 ns. This is a counterexample to enabling a replacement as
soon as reply rises. No fixed safe takeover time follows from the
finite sweep, especially with incomplete cold-start releases.

The [report](../tools/adapter_report.py) feeds the second reply and
release delays of two warm profiles to the П3 blocking model. At each
modeled t1 gap it withholds oscillator edges until reply and at t3
until release. The CPU still uses settled data. A separate check
rejects data arriving at or after the candidate f0 sampling edge.
These are idealized timing windows per period, with no DMA or
metastability model. They do not determine latch setup time or the
exact number of hardware waits.

Before choosing a board layout, the outstanding work is to identify
the matching revisions and establish the [physical timing and decode
conditions](adapter-paths.md#decision-before-hardware).
