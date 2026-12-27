# A writable program card for one П7 slot

The simulated CPU can load, patch and execute 4 KiB of program SRAM
through the program connector alone. It keeps all 4 KiB of stock RAM for
data. There is no П1 tap, expansion responder, CPU instruction extension
or host write to the program array. Ordinary stores still go to data RAM.
The tradeoff is that software has to send each program write explicitly.

Run `make adapter-v3-report` to build the [experiment](../tools/slot.py).
The full Verilator run takes minutes. Open `build/slot/report.md` for the
raster, loading cost, synthesis counts, schematic, BOM and test logs.
Alongside the usual project tools this needs Verilator, Yosys with ECP5
support, Icarus, ngspice, ImageMagick, KiCad CLI and the system Python
with pcbnew and KiCad footprints. The carrier generator uses the Linux
installation under /usr/share/kicad. The initial runs used KiCad 10.

## Why a read can transmit a byte

On П6 3.055.150 (1), D11 and D12 drive the low counter, and РгСП
provides the page. Follow the [reader map](p6.md) from X11 to the
program connector. The Тг ПЗУ output at D16 pin 9, line 78, goes to
D25.4. The inverter output at pin 8 is 107, Вызов ПЗУ. The right
margin shows I:42. On 5.282.351 sheet 3, X13:13 leads to X11:42
and X15:13. X13:16 leads back to X5:10 and continues to X15:16.
This is a shared return. Remove the selected program card and
exclude other responders in this experiment.

The [fetch model](fetch.md) sets the request at the end of t3.
П4 D25.3 and П6 D28.3 participate in clearing it. The [П3 pause
model](adapter-paths.md#how-long-may-the-rom-take) describes the
two waits. For TABLE the [preset trial](circuit-boot.md) substitutes
the accumulator for the low address and restores the continuation.
The bench uses a settled request at the t3/t1 boundary as a candidate
call. The ordinary opcode, lookup and return produced three requests
at $0700, $07xx and $0701. No lookup flag reaches the card. The
model assumes that the connector offers a distinct stable window for
each request. That remains the critical physical question.

The execution alternative in `make adapter-channel` uses five real
BANK/CALL13 pairs to addresses in $0680–06FF, with RET at each target
on a diagnostic ROM. It transmits the same fixed sequence that would
unlock, write 42 and lock. A variable token would need dispatch to
different call sites. TABLE handles a variable at one site and can
also return the addressed byte. The separate [П1 shadow
experiment](adapter-simulation.md) remains the alternative when
ordinary stores must change executable memory.

## Monitor protocol

The [decoder](../rtl/p7_slot.sv) receives only active-low address,
call, local sampling and power-on reset. Contact 30 must be high
for this candidate. Monitor code occupies the low 8 KiB. Entry is
$0000 and keyboard reset enters $0100. Page $02 holds the display and
restart routines. $0700 contains TABLE followed by RET. A write command
is a pair of qualified reads, first $0700, then $0700 plus the token.
The upper SRAM window is $2000–2FFF. $3000–3FFF has no monitor reply.

| Token | Operation |
|---|---|
| F1, F2 | Unlock and set the SRAM cursor to zero |
| Ax, By, Cz | Set the cursor to $zyx, low nibble first |
| 8x, 9y | Write $yx once and advance the cursor modulo 4096 |
| F4 | Return the byte at the cursor without advancing |
| F5 | Return the preceding byte, including across wrap |
| F3 | Lock |
| F6, F7 while locked | Arm the firmware mapping at the next $0000 request |

Each token uses its own TABLE call. Other command replies are zero.
A malformed token sequence locks the port. F1 can restart a sequence.
The $0000 and $0100 entries discard partial writes. There is no
separate reset wire or authenticated mode. A power cycle returns to
the adapter monitor. Software that deliberately issues the same reads
can program the card. A held request must produce only one acceptance.

The [bootstrap](../tools/fast/ram_exec.py) accepts the existing FAST
cassette format with one through sixteen payload zones. It checks
the header, issues two tokens per byte and sums the actual F5 readback.
A failure locks and stops before dispatch. The additive checksum can
miss compensating errors. Only read initialized bytes and execute
within the loaded region. Uninitialized block RAM is unspecified.
The functional runner reports an error for an unwritten read.

## Build a program

```sh
python3 -m tools.fast build examples/fast/projects/slot.fast --target p7-adapter --asm examples/fast/lib/p7-slot.asm -o build/slot/example
python3 -m tools.fast run examples/fast/projects/slot.fast --target p7-adapter --asm examples/fast/lib/p7-slot.asm --cassette build/slot/example.tap
```

Use a parameterless main and 4 KiB data RAM. The build writes the
monitor to .boot.bin and the application to .tap. The functional run
always uses the loader. Its command oracle interprets the accumulator
at $0700 independently of the connector decoder. The existing FAST
trace engine supports the other targets. Use the slot RTL targets
below for the connector experiment.

The [assembly library](../examples/fast/lib/p7-slot.asm) exports
`slot_patch(page_id, offset, value)` and `slot_read(page_id, offset)`.
Use pages 0–15 and byte offsets 0–255. Only the low four page bits
are transmitted. The [FAST example](../examples/fast/projects/slot.fast)
writes and reads 42 at $2FFF. Reserve that byte when using the example.
Inside a relocatable assembly routine, P7TOKEN expands to BANK and
CALL13 $0700 and consumes one extra stack slot. The loader demonstrates
sequential writes. Avoid changing the active routine or a live return
target.

## What runs on each model

* `make adapter-4k` checks the [synchronous card](../rtl/p7_card.sv)
  at all 4096 locations, including wrap, 256 addressed patches, a short
  call, held calls, malformed tokens, reset, wrong selection and firmware
  entry. The live CPU loads sixteen zones with all 256 byte values in
  each zone. It also loads the FAST example, changes the operand at
  $203F in a separate guest, executes that operand and rejects a corrupt tape.
* `make adapter-mandelbrot` first runs the unmodified FAST application
  through the functional CPU. It then adds a guest display call and
  executes the entire program through the [RTL CPU](../cosim/slot_live.sv)
  and settled connector decoder. The image is 2082 bytes, padded to
  nine zones. The executable is assembled with its two output arrays at
  $0100 and $0200 in **data** memory. All 512 counts are compared with
  the Q4.12 integer oracle after rendering. Device 5 prints two characters
  per pixel at 64 × 16. The raster check separately decodes the БОСГИ
  ROM masks. This is a glyph image without analog beam effects.
* The guest waits on device 1. A simulated ПУСК switches to a guarded
  onboard copy of [reconstructed П7](p7.md) and dispatches to $0000.
  It retains the current RAM contents. The test waits for $183A and
  enters `2+3=>A00` via keyboard contacts, checking for `= 5.0000000`
  and a new prompt. This restarts initialization. It cannot restore a
  previous calculator session. `make adapter-return` repeats the return
  with a short cassette and the synchronous card.
* The short board tests use each buffered response to drive the CPU,
  allowing six local clocks per request and three idle clocks. The long
  run samples the same decoder once per request with a settled byte.
  The reported CPU time counts oscillator half cycles at 6 MHz and
  excludes service stalls. The tape fixture serves logical zones.
  Neither test predicts real tape time or models asynchronous clock drift.

## Preliminary circuit

`make adapter-carrier` builds an [unrouted KiCad study](../tools/slot_kicad.py).
The board outline and X1 footprint come from the pinned П7 v3 board.
The generator compares exported nets, pad layers, positions and sizes.
The v3 reconstruction and the 5.282.351 drawing are separate evidence.
Verify the actual slot population, orientation, supply contacts, select
level and clearance before considering a layout.

| X1 | Carrier connection |
|---|---|
| 15, 17–30, 13 | Inverted address 0–14 and call via two [SN74LVC244A](https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf) receivers |
| 33–40, 16 | Inverted byte and reply via two [SN74LVC07A](https://www.ti.com/lit/ds/symlink/sn74lvc07a.pdf) open-drain buffers |
| 2, 4, 46, 48 | V5 input for the proposed module |
| 1, 3, 45, 47 | Ground |

J1 specifies a **custom module interface**. It assumes a regulated 3.3 V
return for the buffers, a 24 MHz oscillator, configuration storage,
power-on reset and an [ECP5](https://www.latticesemi.com/Products/FPGAandCPLD/ECP5)
such as LFE5U-25F. Internal block RAM holds monitor, stock bytes,
presence bits and program SRAM. Nine 10 kΩ pull-ups request released
outputs during configuration. Four 100 nF capacitors bypass the buffers.
The carrier BOM excludes the module internals. No FPGA ball assignment,
regulator design, programming interface or routed board is supplied.

`make adapter-synthesis` maps this design into ECP5 primitives. A discrete
alternative needs at least a 32 KiB ROM partitioned between monitor and
stock, one SRAM of at least 4096 × 8, three cascaded four-bit counters,
a low-nibble latch, address multiplexing, command sequencing, write-pulse
generation, output buffering and a firmware-validity map. A small CPLD
could combine the counters and sequencer with external memories. Only
the FPGA version has been synthesized. Its main disadvantage is that it
must configure before the first CPU request. Test the first-call behavior
with a delayed card before assuming the CPU will wait through configuration.

## Timing limits

The board synchronizes the request, checks adjacent address samples,
accepts once, drives the data and asserts reply one local clock later.
Withdrawal gates both outputs off. `make adapter-electrical` uses
[ngspice](../tools/slot_electrical.py) to vary line capacitance, pull-ups,
supply and buffer delay. The deck assumes four local clocks before data
and another before reply. The roughly 42 ns lead is a consequence of
that choice. It uses identical loads for data and reply, a source model
for one address line and an illustrative 18 Ω switch. It is not a
guaranteed margin. Opposing-driver controls deliberately violate exclusive
selection. Keep all other program responders isolated.

Actual call separation, the available setup and hold interval, rail
sequencing, current budget, startup release and bus loading still require
board-specific evidence. No physical machine was modified.
