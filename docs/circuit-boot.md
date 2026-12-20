# Independent 4 KiB circuit boots

The C edge model fetches each instruction from the ROM and advances the
sequencer through half cycles, RAM service and peripheral replies. Its link
line excludes the functional CPU. The playable museum still uses the fast
core. Both engines use the same keyboard and screen components. This
comparison checks CPU behavior with modeled peripherals.

| Zeroed RAM | Armed PC / instructions | Contact / code | CRT bytes | Rearmed PC / total | Additional bus accesses¹ |
|---|---|---|---|---|---:|
| Guarded П7 | 183A / 9,958 | S2 / 01 | 3A 31 | 02BA / 12,301 | 12,701 |
| П10 + П9 | 0F10 / 745 | S100 / 63 | 03 then ` PROGRAM ` | 0F10 / 3,016 | 2,954 |

¹ Operand, table and RAM events beyond opcode fetches. Counts exclude
the final waiting instruction. The terminal sends exactly one press and
release after an armed wait. Poll detection requires a repeated PC and,
for the trainer, two successive five-instruction gaps. An armed blocking
keyboard read also qualifies. The expected PCs and screen bytes are
assertions in the comparison tool, never inputs to the edge executable.

## Reproduce

From the repository root with the pinned submodules initialized, run

```sh
make circuit-boot FIRMWARE=trainer
make circuit-diff circuit-matrix
make circuit-memory circuit-dispatch circuit-io
make circuit-report RESTORED=1
```

Omit FIRMWARE to run both. The last target includes the full
[CPU report](accuracy.md) and needs the [restored inputs](../README.md#native-firmware-research).
Raw traces and JSON are in build/circuit. The CPU report includes the
ordered terminal events, input and trace SHA-256 digests and startup outcomes.
For example, reproduce the П7 trace alone with

```sh
cat build/functional/p7.bin build/functional/valid.bin | build/circuit/edge p7 1 0 1
```

Input is the 16 KiB image followed by its presence map. Arguments select
image fixture, seed index, Reset stage and verbosity. R records contain
hexadecimal PC, opcode, successor, accumulator and known mask, W1 and W2
(0 unknown, 1 low, 2 high), RAM page and mask, bank, SP, live stack mask,
normalized return address at top, address latch, armed/request/ready,
input, output and cumulative edge count. Remaining fields give kind,
address, data, mask and known bits. Kinds 1 through 4 are operand, lookup,
read and write. Add four for an absent transaction. B records carry
device, command, output, status and input. D gives PC, byte, width, height,
cursor, bell count and the entire screen in the raw trace. K gives key
code and keyboard flags. I gives PC, decimal retirement count and flags.
S gives PC, bus, counts and stop reason. On a difference inspect
difference.json and the native state.bin replay snapshot at the last
available retirement. The snapshot is specific to the C build.

## What agrees

The harness compares ordered records including known state, masks, stack
top, terminal traffic and all screen cells at every display write. Edge
counts have no instruction-level equivalent. Initial W latches remain
unknown for 1 and 9 retirements, respectively. RAM page is unknown for 2
and 86. The tool pins those prefixes. Both models agree on [logical W2](w2.md)
from the first write. This includes all 111 previously different samples.

The manual ties W1 to Ответ ВВ (§1.9). At 1854 П7 selects absent device
zero four times. The fast CPU previously returned W1 high. Both engines
now separate timeout from an answered zero status. The next logical
operation replaces W1. Three extra wait calls per transaction leave the
trace unchanged. Removing all devices prevents both boots. Removing the
П7 reconstruction stops at reader offset 216A. Removing the trainer
opcode, operand or slot at 0003–0005 stops on the respective missing byte.

## Hypotheses and limits

The default research profile remains conservative. The named
`iskra_circuit_boot()` settings extend the [flag trials](flags.md) with
the FC/E0/D0 address biases, released-high bus, empty expansion timeout,
read-plus and preset K paths. The experiment switches are in machine.h.

- `fields` selects reversed physical nibble enables and right-justifies
  reads. `subtract` selects the П3 subtract path.
- `indexed_rom` uses П6 M2 preset for 26 and 30. The former restores AP
  after the lookup. The latter adds the accumulator and carry-in to the
  page operand address within the current page, then loads target low
  byte, page and bank. Save latches and strobe placement are provisional.
- `peripheral` enables exchange, poll and command. Device 1 preserves an
  unread interrupt on a repeated read. Device 5 acknowledges immediately.
  Device service freezes the CPU until reply. No physical wait length,
  raster timing or refresh rate is inferred.
- `retire` marks the completion boundary and guards unlisted opcodes
  except the experimental 39 alias. Unknown conditions still stop.

## Integrated Verilog

`make boot-integrated-diff` clocks the guarded П7 image from 0000 to
the first armed wait at 183A. `make keyboard-integrated-diff` continues
through an S2 press and release. The fixture latches code 01. The CPU
reads the key, sends 31 after the initial 3A to device 5 and rearms at
02BA. The host detects a repeated armed poll or a pending blocking read.
It checks the PCs only after detecting the waits.

Both runs load `build/functional/p7.bin` and `valid.bin`. The latter
permits retained and reconstructed bytes and blocks missing opcodes,
operands and lookup slots. See the [original reader trial](startup.md#independent-verilog-checks)
for the independent stop at 216A. Agreement here tests the experimental
profile and leaves the original contents of D6 unresolved.

The RTL generates its own bus cycles. `cosim/keyboard_edges.c` supplies
expected observations after each half-cycle or service step. Checks
include the active stack entry, accumulator, carries, RAM transfers,
device transactions and the full RAM image at each wait. The keyboard
and logical CRT in [console.sv](../rtl/console.sv) implement the device
side independently of the C models.

Run `make -j4 boot-integrated-matrix` to delay RAM and device replies
across the power patterns in `cosim/power.h`. Inserted service pulses
must leave the CPU and outstanding request stable. For short diagnostic
ROMs run

```sh
make subtract-integrated-diff fields-integrated-diff
make peripheral-integrated-diff dispatch-integrated-diff
```

### Trainer through the keyboard

Run `make trainer-rtl-smoke` for the guarded П10 + П9 boot, S100 and
the ALGOL calculation `2+3`. The firmware reads contacts only after an
armed wait. It prints `A=5.00000`, stops and returns to 0F10. The case
directory under `build/trainer-rtl/cases/` retains the source, contact
codes, logs, CRT byte stream and successful run summary.

Run `make trainer-rtl-verify` for the full check. To isolate a failure use

```sh
make keyboard-rtl crt-rtl decimal-rtl
make trainer-boot-integrated-diff trainer-keyboard-integrated-diff
make trainer-rtl-matrix
make trainer-rtl-arithmetic trainer-rtl-programs
```

Icarus checks boot and S100 at each step. The matrix varies power-on RAM,
delays RAM and I/O replies separately and exercises Reset immediately
and after the first wait. The peripheral checks cover shifted contacts,
interrupts, held keys, scrolling and БОСГИ pixel serialization. The CRT
uses logical character positions and the shared glyph masks. Physical
scan timing and Reset wiring remain open.

For [longer programs](../tools/trainer_rtl.py), the fast core checks
the expected result. The C circuit model streams retirement, RAM answer
and I/O records to the RTL checker. It compares step numbers, control
flow, the active stack entry, known accumulator and flag bits, transfers
and replies. Each wait includes a RAM comparison. The final checks cover
the CRT stream, cells, cursor, bell count and visible raster.

Long programs use Verilator when installed. This path assumes resolved
П2 pins and cannot establish unknown-state behavior. Set
`TRAINER_SIM=iverilog` for four-state simulation and `TRAINER_JOBS=1`
to run programs sequentially. Both simulators use the same compact
observations for programs and the same [decimal trial](flags.md#decimal-arithmetic).

### Second П1 board

Run `make expansion-rtl` for the address sweep, stalls, power patterns and
Reset. The page $10 probe stores $5A and reads it back under both memory
profiles. Only the expanded profile responds there. A12 selects the
board at request capture and both chip arrays survive handshake reset.
Unknown pins still block the transaction.

`make expansion-integrated-diff` checks the trainer array and capacity
cases. `make expansion-programs` runs Жизнь and Питон from cold power,
including scheduled ОСТАН and the 4 KiB error 20 controls. Allow a long
run for Жизнь. The harness checks both physical RAM images at keyboard
waits and compares the display with the fast model. In the contact file,
`51+1800` schedules ОСТАН after 1,800 display bytes. The two circuit
models inject the contact independently at an armed instruction capture.
For the trainer, `52@6000` schedules the same interrupt after 6,000
retirements. The paired input without the suffix reaches STOP instead
of PAUSE.

### Execution evidence

Run `make rtl-coverage-verify` to profile the trainer programs on the
fast CPU, greedily select examples that cover distinct native events,
then measure the selected sessions in Verilog. The П7 runs use the
S2 fixture and manual examples from `build/workloads.json`. Both images
have independent address spaces. The fast model cross-checks the sets
of fetch and table addresses for complete programs.

The RTL samples operand and lookup addresses before commit, when the
ROM still sees the requested address. Capture and retirement are separate
observations. A byte may have several roles. A missing witness says
nothing about whether a byte is executable. Decoder masks, branch
decisions, RAM direction, field and lane, decimal paths and device
replies come from the simulated machine.

`make rtl-verify` includes the full trainer suite, guarded decimal
prefixes, external devices and an Icarus replay of the accelerated
addition case. Allow several minutes for cassette motion loops with
Verilator. The full report compares these additional paths with the
ordinary programs. The standalone `make rtl-coverage-report` regenerates
the smaller program report.

Run `make rtl-discoveries-verify` to search for new witnesses against
the existing report. A clean checkout builds the program baseline first.
Use `make rtl-verify` to refresh it with the full corpus. The fast core tries
П7 manual sessions and generated trainer expressions. It ranks new
retirements, opcodes, branch outcomes and lookups separately for each
image. Contact deletion preserves the target observations, so the shorter
input may have different program semantics. Only a matching C circuit
and RTL replay can contribute new observations.

Set `TRAINER_SEED`, `TRAINER_COUNT` and `RTL_SEARCH_LIMIT` to vary the
generator and replay budget per image. Inspect `build/rtl-search/report.md`
and `discoveries.json`. Use `make rtl-replay CASE=<name>` with a generated
case name. The intermediate targets are `rtl-gaps`, `rtl-search` and
`rtl-minimize`. The search keeps its results separate from the baseline.
`make rtl-extended-verify` includes the clocked decimal and expansion
runs before selecting candidates. The combined witness map goes to
`build/rtl-search/combined/coverage.json`.

- `build/rtl-coverage/report.md` summarizes observations and gaps.
- `build/rtl-coverage/coverage.json` maps each observation to a witness.
  The greedy cover need not be globally minimal.
- `build/trainer-rtl/cases/` holds contacts, options and logs. A trace
  mismatch stops the comparison and prints recent RTL events with
  PC, flags, accumulator and RAM. The negative control corrupts a step
  in the expected stream and keeps its failure in `boot/negative.log`.

### External devices

Run `make printer-rtl cassette-rtl` for direct bus checks. Use
`make printer-integrated-diff` or `make cassette-integrated-diff`
for firmware sessions. `make peripherals-rtl-verify` runs both layers.

Device 12 follows [015-30 table 3](../firmware/printer.md). A completed
write while ready accepts one byte. Poll counts specify busy duration.
The checks distinguish immediate completion, delayed completion, paper
out and an absent interface. Compare the output in `rtl.paper` with
the captured C bytes.

Device 8 models the [П12 forward block](../firmware/trainer-block.md).
RECORD writes an ALGOL program for `9+3` and verifies it. The checker
runs the resulting `rtl.block` through the [serial trial](cassette.md)
under each bit-order and parity hypothesis. A fresh machine mounts
`playback.block` and executes TAPE followed by DISPLAY. Only medium
bytes cross sessions. Fault cases exercise checksum and framing retries,
write protection, loss of readiness and disconnection. The fixture
holds up to 8192 bytes and models motion through commands and poll
counts. Serial loopback leaves the original drive convention and
analog timing open.

## Native matrix

The matrix uses unknown RAM, 00, FF, AA, 55 and xorshift seeds 1–8.
For each seed the cold run includes the key. Immediate Reset starts at
the Reset vector before initialization. Reset after run preserves RAM
from a separate run to the first wait or stop. Both Reset stages end at
the next wait or stop without injecting a key. All cold and post-run
trials reached a wait. Immediate Reset reached a wait in 22 of 26 cases.
The longest, trainer FF, retired 10,618,194 instructions. The limit is
14 million. No case exhausted it.

For 76 runs the two independent executions produce matching rolling
digests and outcomes. Two immediate П7 Resets repeat full CPU and RAM
state, checked by direct comparison within each engine. Only elapsed
counters are normalized. Device 5 is output-only and neither cycle writes
a frame. AA repeats at $0A06 after instruction 128 with period 74.
Seed rng7 repeats at $13D3 after 131,072 with period 1,424.

Immediate Reset with unknown RAM stops on a condition in each image.
The tool checks all known prefix bits against fast runs with 00 and FF.
At П7 $02CB the successors are $02CD and $02FD. At trainer $0C4A
they are $0C4F and $0C4C. Both guards are intentional. A wait alone does not establish a correct
screen or initialized workspace. Only the two zero-filled cold runs gate
the boot claim. See [open questions 71–74](open-questions.md).

## Whole-library regression

Both engines completed the exported П7 and trainer scenarios through
their scheduled stops. They
cover a sample of each program's possible inputs.

```sh
make circuit-library RESTORED=1
python3 tools/circuit_library.py life pong adc
```

The first command prepares the workload catalog and ISA profile. See
[the restored inputs](../README.md#native-firmware-research) for restored
listings. Omit RESTORED for the offline catalog. The second command
reuses that build for individual session IDs. Omit the IDs to time
the entire replay without preparation. Six workers on an Apple M3 Pro
took about 40–44 seconds for replay and comparison. Set CIRCUIT_JOBS
for make or pass --jobs to Python to change the worker count.

Both circuit-report and cpu-accuracy-report require this check.
The current full run writes build/circuit/library/results.json.
A subset writes subset.json separately. Each result includes SHA-256
of the reference checkpoint and output stream, including final RAM.
A comparison failure exits nonzero and repeats that session with
instruction and memory details starting just before the last checkpoint
interval. The first difference and recent history go to a session-specific
.txt file in the same folder, cleared on the next replay of that session.

### What the comparison covers

- Two separately linked executables read identical ROMs, presence maps,
  RAM sizes and contacts. Neither consumes the other's execution trace.
  The reference must also reproduce the ISA profile's instruction count
  and reach exactly one more keyboard wait than the supplied contacts.
- At each retirement a rolling 64-bit checksum incorporates PC, next PC,
  accumulator, stack pointer, bank, input/output latches, keyboard flags,
  initialized RAM page and defined W flags. Local RAM accesses contribute
  direction, address, mask and selected data in bus order. The machines
  compare checksums every 4,096 instructions and at every input wait.
  Only unknown startup fields follow the boot
  exclusions above. These checksums can collide. They do not prove
  identity of every internal signal.
- CRT and printer bytes and their positions in the instruction stream
  compare directly. Waits include screen checksum, dimensions, cursor
  and bell count. The final RAM comparison reads every byte through
  the P1 interface and compares it with the reference RAM.
- The library profile enables the experimental decimal transaction.
  The sequencer holds while separate P1 reads supply РгО and РгС,
  two П3 low-slice operations process the digits, and P1 stores the
  corrected byte. The carry or borrow feeds the next digit. РгО2
  subtraction copies W1 to W2. Unknown inputs and digits above nine
  stop the trial. The actual correction circuit and timing are open.
- Life and Piton use a second independent P1 array at 1000–1FFF.
  Other sessions retain the 4 KiB timeout behavior. The ADC example
  uses the catalog's synthetic channels. The two surveys use a ready
  printer. Pong uses the existing 150,000-instruction quiet interval.
  The trainer uses its repeated idle poll. Both engines use the same
  keyboard and CRT components. No new ROM bytes or CPU fallback are
  needed for these sessions.

### Profiling and branching a replay

`make rtl-performance-verify` compares text and binary trainer addition,
profiles the C trace producer and RTL replay with and without coverage,
and checks a Linux process checkpoint. `make rtl-benchmark` also times
Жизнь and Питон on the expanded machine. Inspect `quick.json` and
`benchmark.json` under `build/rtl-performance/`. Compare CPU time as
well as wall time when other simulations share the host. Timings are
measurements. The reference build uses the original compiler defaults.
The addition profile also measures optimized text replay. Pass criteria include identical waits, output, step count
and RTL coverage sets.

Resolved compact Verilator runs use the ISK1 stream. Its big-endian
records carry the same event, memory and I/O fields as the text stream.
At each wait it transports every resolved RAM word. Four-state runs,
guard stops and full traces retain text. The standalone checks also
reject a bad header, a truncated event and a changed step number.

The checkpoint is a live, single-threaded Verilator process paired
with a native circuit snapshot. Each child reopens its own input and
output files. `make rtl-checkpoint-verify` changes the last contact and
checks both continuations against cold runs, including the coverage
suffix. A checkpoint lasts only for the parent process. Restart after
any change to the image, power pattern, profile or contact prefix.

`make rtl-research-verify` combines the extended suite with the short
performance check, [pin audit and invalid-digit trials](flags.md#following-the-terminal-count).
It needs Linux, Verilator with process cloning, Icarus and Yosys.

### Comparing replay costs

Run `make rtl-profile` for repeated addition and initial П7 program
entry windows. In `build/rtl-performance/windows.json`, compare
`medianCpuSpeedup` and the separate native producer CPU time.
The instrumented build samples every 251st step. Clock, RAM-pending
and I/O-pending samples include evaluation and scheduling. Coverage,
comparison and device handling have separate timers. Snapshot and final
video times are measured on every invocation. Timer overhead and nested
snapshot work prevent summing these values into a wall-time estimate.
Execution begins at the last contact of each window.

Run `make rtl-fast` for packed addition, Жизнь and Питон alone.
`make rtl-performance-extended` also compares complete chip-level
and packed replays. The optional packed build replaces the storage
lanes under the resolved П2 controller with physical words. It preserves
the XY wiring, nibble enables and ROM delay. The ordinary chip path
remains the reference. Compare the timings in `extended.json` on an
otherwise idle machine. Equal waits, native logs, displays, coverage
sets and step counts are required even when timings vary.

`make rtl-checkpoint-extended` exercises both ROMs and memory sizes.
For a custom pair, pass `prefix` (number of contacts already delivered),
`alternate` (complete second stream), `p7` and `ram` to
`tools.rtl_trials.run(name, keys, None, ...)`. Both streams must
share that prefix and supply at least one further contact. Each
continuation is checked against its own cold replay. Reusing the
startup and entry work helps most when the remaining suffix is short.

### Searching from a shared keyboard wait

Run `make rtl-discovery-verify` on Linux with Verilator, Icarus,
Yosys and the Z3 CLI. This checks RAM equivalence, compares forked
continuations with cold executions and replays the tracked keyboard
witnesses. It does not need a previous search.

`make rtl-ram-proof` translates the П2 controller and both П1 storage
implementations into SMT arrays. Clear establishes idle correspondence
from arbitrary latch contents and equal physical words. The
[RTL suite](../formal/rtl/README.md) checks idle and pending states
separately. Request latches must agree while pending, along with
defined read answers. The proof checks
one arbitrary transition at an arbitrary word, including preservation
outside the write and the invariant that an answer implies a pending
request. The argument applies independently to each installed board.
Icarus exercises board selection, cancellation and unresolved pins.
The proof concerns settled digital behavior. It makes no claim about
floating buses or physical delays. Inspect the solver queries and
fault witnesses in `build/ram-proof/`.

Use `make rtl-explore` for iterative search. The first run builds
the extended coverage baseline if absent. Regenerate it with
`make rtl-extended-verify` after changing inputs or the model.
For a smaller run, use
`make rtl-explore EXPLORE_ARGS="--generations 2 --count 96 --limit 2"`.
Use `make rtl-explore-extended` to include 8 KiB candidates.
Run `python3 -m tools.rtl_explore --help` for budget and seed controls.

The native core proposes inputs and minimizes them. Cold chip replays
identify strict hardware stops and measure work up to each wait.
A prefix tree groups compatible schedules for packed replay. The fork
parent stays at the wait while each child opens its own suffix. Only
matching results feed the next generation. A newly reached branch can
create a new target even as earlier gaps close.

`make rtl-explore-report` summarizes the last search. Keep the generated
corpus, blocked inputs, timings and coverage under `build/rtl-explore/`.
Preserve useful minimized contacts and their expected branch outcomes
in `tests/rtl-witnesses.json`. Use `make rtl-checkpoint-benchmark`
to compare complete batches with separate cold runs on the same host.
