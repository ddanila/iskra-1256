# Can the adapter share the buses?

The [one-page replay](exec-page.md) starts with complete logical
transactions. Here the question is what can actually appear at the
connectors. The three experiments below are independent. In particular,
a result on П2 3.055.147 cannot fill an undrawn connection on 3.055.003.

Run `make board-check adapter-paths` for the [KiCad checks](../tools/wiring.py)
and [circuit tests](../cosim/adapter_paths_check.sv). The
[Verilog](../rtl/adapter_paths.sv) uses physical signal levels, with
Z for an inactive driver and X for an unresolved value. It models
selected paths. Neither the simulated CPU nor the FAST ABI changes.

## Can one contact disconnect П7?

**After settling, probably yes on the v3 reconstruction.** Hold the
card side of X1:13 high while the processor side continues to issue
calls. This requires separating the two sides. A parallel card cannot
force the common call line high while the processor pulls it low.

The netlist shows two routes from X1:13. One inhibits D3. The other
passes through D12:4 to D13 pins 10 and 12. In the
[К155ТЛ1 NAND model](https://www.kontest.ru/catalog/item/207926)
either low input makes D13:8 high. D12:6 then goes low, disabling both
PROM banks at D14 pins 1 and 4 and releasing D14:10. R7 pulls up the
three joined inputs of the other half of D13.

D13:6 drives both the D14:13 open-collector reply stage and D27:2.
D27 is a [К589ИР12](https://gatchina.pw/datasheets/микросхемы/589/589ИР12.pdf)
with both select pins grounded. Using the
[8212 output-enable equation](https://www.parastream.com/downloads/datasheets/Intel%208212.pdf#page=2),
the select term is false and MD controls all eight outputs. Check
the actual device type before applying this assumption.

| Card call | D13:5 | PROM selects | X1:16 driver | X1:33–40 driver |
|---|---|---|---|---|
| Inactive | High | Both off | Released | High impedance |
| Inactive | Low | Both off | Pulling low | Driving the held byte |

The second row is a counterexample to **instant** isolation. Even with
the PROMs off, a low on D13:5 keeps MD high. The bench connects an
opposing test byte and observes eight unknown bits. This is a simulated
conflict, not a prediction that every card enters that state.
VD3, C40/J3 and C41/J2 affect this input. The reconstruction labels
J2 bridged and J3 open. The model sweeps the three thresholded inputs
at D13:13, D14:9 and D13:5 independently. It cannot infer their actual
waveforms, power-on charge or discharge paths from jumper names.

Select the mode before power-up. Keep the adapter outputs disabled
during startup. For a first prototype, physically disconnect the stock
returns or remove the selected card. Enabling the adapter as soon as
reply rises would also assume that the D27 output-disable delay is no
longer than the separate D14 reply delay. The netlist gives no such
guarantee.

## Can an expansion card see a local store?

The [logic unit manual](logic-unit.md) §6.7.3 distinguishes three ports
of the RAM data register РгИО. M1 faces the processor, M2 the memory
bus ИМП, and M3 the internal memory. The [К155ХЛ1 pinout](https://microshemca.ru/XL1)
assigns read control АС2 to pin 9. A valid local write at M3 alone
does not establish the level at M2.

### П2 3.055.147 revision 1

Use the control gates at the upper centre of the drawing and follow
D28:8 to D13–D16. D28 is К155ЛИ1, with a non-inverting AND output.
The following equations use 1 for a high voltage, independent of the
semantic polarity of the commands. The first term uses the sheet's
internal decode line 04 and connector net 137.

```text
06              = NOT (04 AND 137)
local_call_n    = NOT (228 AND NOT 06)
D27:6           = NOT (06 AND 228 AND 239)
D29:6           = NOT (NOT 239 AND NOT 229)
AC2             = D27:6 AND D29:6
```

With local call asserted, 06 is low. The result simplifies to
**AC2 = 239 OR 229**. When 229 is high the selected port presents
the register value for either level of 239. With both inputs low
the port is disabled. The bench checks every byte for all combinations
of the inputs, assuming high АС2 enables output. It does not derive
the register contents from the write strobes. A driven byte could be
old, or could conflict with another source. Capture both the data and
the strobes before trusting an expansion-side mirror. In particular,
an enabled port is not a write event.

### П2 3.055.003 and the 5.282.171 backplane

On [album 932](revision.md) scan 7 the РгИО packages D19, D20,
D22 and D23 show M2 data paths. I cannot identify a driver for АС2
at pin 9. The clearly marked pin 10 is АС3. The manual's figure 7
also shows АЗ3/АС3 for РгИО. The bench tries both АС2 levels and
propagates an unknown instead of assuming an unconnected input is high.

There is a second problem for an active expansion. On scan 17 X3:37
leads to X23:32, but scan 7 skips 137 in the connector list between
136 and 138. Net 228 goes through D1:6 into D4 in the start circuit.
Holding the other D4 inputs fixed, that fragment cannot distinguish
a local address from an expansion address. There is no basis here
to assume a hole at $2000. Check for an upstream qualifier or a local
alias before enabling another responder. A reply alone cannot identify
the responder on the shared return line.

For a shadow design the more reliable observation point remains the
[П1 write inputs](exec-page.md#could-the-write-side-be-passive) on
the matching original board. For a dual-port design require an
uncontested window on the particular configuration.

## How long may the ROM take?

[3.030.002 ТО](logic-unit.md), printed p. 8, describes two different
pauses. After t2 a still-asserted ROM reply can prevent t3. After t3
a missing reply can prevent t1. Both conditions matter, including
with a very fast replacement. П3 scan 21 shows reply 110 through
D13 and D34 to D15 pin 15. With the other sources idle, the inverted
multiplexer output on pin 6 holds the D20 pair clear via D9 at the
00 pause. The model uses the manual's ROM-only condition for D15 B6.
It omits DMA, I/O, stand mode and concurrent RAM holds in the sweep.

The sweep clocks the existing [D20/D7 model](../rtl/timing.sv) at a
nominal 6 MHz, starting in 00 at phase 0. This corresponds to an
idealized request at the end of t3 in the [fetch experiment](fetch.md).
Holding the two cleared stages is equivalent to suppressing clock
edges only during 00. Release must precede the rising edge, with ties
deferred to the next rise. The model samples settled levels and assigns
no recovery or metastability margin. First f0 is one half cycle after
the accepted rise. It is the candidate latch closure in that experiment.

| Reply at connector | Additional path to D20 | First accepted rise | First f0 |
|---:|---:|---:|---:|
| 450 ns | 0 ns | 583 ns | 667 ns |
| 550 ns | 0 ns | 583 ns | 667 ns |
| 550 ns | 40 ns | 750 ns | 833 ns |

The first two rows use the limits from the **015-93-П ROM** manual
§3.15. The third uses an illustrative path delay. Forty nanoseconds is
a sweep input, not a component specification. A later reply can cost
a 167 ns clock. An early one can be worse. A 100 ns reply with data
valid only at 550 ns permits f0 at 333 ns, too early for that data.
Make the new card present stable data before asserting reply.

The companion sweep starts at t1 f0 with call withdrawn. Release
through the blocking path at 580 ns permits the first t3 rise at
583 ns. At 590 ns the rise moves to 750 ns. Output disable and
reply release are independent timing constraints. The model makes
no guarantee that a released reply means a floating data bus.

See `build/fast/adapter-timing.csv` and `build/fast/adapter-release.csv`.
Times are in ps using a rounded 83,333 ps half cycle. The column
`data_lead_ps` is f0 minus the specified data-valid time. These
are sensitivity tests. Address settling, logic propagation, analog
thresholds and skew still need a board-specific budget.

## Decision before hardware

* Select the mode with power off. Isolate both return paths for the
  first trial. Keep call-only isolation as a simplification to test.
* Identify the П2 and backplane together. Before using $2000, rule out
  a second responder by comparing local select, write and reply for
  $0000 and $2000. A shared reply could conceal an alias.
* For passive capture on 3.055.147, observe D28:8, the data pins,
  the write trigger and both byte lanes together. Compare against
  the actual П1 writes, including nibble stores. On 3.055.003, first
  find continuity to pin 9 of the РгИО packages.
* On П7 compare call, D13:5, MD, reply, data release and D20 clocks.
  Use these observations to replace the threshold assumptions and
  the illustrative delays before choosing any live switching interval.
