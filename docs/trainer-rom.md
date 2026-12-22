# Is the unused space in the trainer ROM padding?

The observed reads agree with the completed-session map. Keep the whole
16 KiB denominator. The unanswered question is which inputs, devices or
internal states could still use the remaining bytes.

In the [DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit),
select **П10 + П9 trainer** and **Unseen**. The original map remains the baseline.
Use the additional filters to inspect evidence collected beyond it.

* **Only in bounded recordings** covers actual instruction fetches,
  arguments and lookups up to the recorded stop. The broader **Bounded
  recordings** filter also links to guards and destinations for navigation.
* **Stock keyboard** separates additional completed waits from bounded
  reads. The $06CB recording reaches the alternate division exit without
  forcing A3 or mounting a cassette.
* **Cassette fault** separates completed waits and bounded reads after
  loading a damaged copy of an actual recording.
* **Edited cassette** uses an altered payload with a recalculated
  checksum. These experiments require the П12 model.
* **Proven unreachable** shows bytes excluded by a checked invariant.
* **Still unresolved** covers bytes without a verified read or exclusion.
  Forcing a lookup or manufacturing a caller cannot settle reachability.

## Two misleading patterns

At $05A9 the value $38 is read as data by $05E6 in the bounded
`tail-columns` recording. The same reader consumes $05B5 and $05B6,
which spell TABLE RET if decoded as instructions. At $0B01 TABLE can
read its own opcode. At $15F8 the same byte serves as a TABLE opcode and as data
for a different input. Assign each role to the individual byte.

A $38 opcode would be an experimental DISPATCH alias. A page argument
above $3F stops the model after attempted reads. The guard tells us
nothing about the byte's use as a table value. At $0040 and $0041,
for example, the source identifies SIN and COS diagnostic columns.
The page-end TABLE RET at $01FE could serve as a lookup subroutine
with a caller and a live stack. Successful artificial entry establishes
only that the sequence works. Neither pattern proves filler.

## Reproduce locally

Start with `make sources` and an existing [firmware reader](firmware-audit.md#from-audit-events-to-the-instruction-reader).
Run `make firmware-reader` once if the reviewed paths, audit maps or
source CSVs are absent or stale. Then run `make trainer-rom-verify`.
Use `CIRCUIT_JOBS=2` to limit parallel session replays. No browser, DAC
checkout, compiler bootstrap or WebAssembly export is needed.

For individual stages run these in order after preparing the reader.

1. `make trainer-rom-audit` replays completed sessions and bounded
   recordings from power-on. The CPU observer records opcode, argument
   and lookup addresses, values, counts and first and last steps per
   reader. Lowercase tags denote non-retiring attempts. Compare the
   counts with instruction widths and semantic lookup events.
2. `make trainer-rom-gaps` compares the completed masks, witnesses,
   retirement counts and readers. It checks the selector experiment
   against direct reads. In `build/trainer-rom/inventory.json` look up
   a byte by decimal address. Each possible read gives reader PC and
   required ACC. Each possible dispatch gives PC, ACC and slot. The
   graph enumerates all ACC values at observed readers. It cannot
   establish feasible input states or exclude unknown entry points.
3. `make trainer-rom-search` tries normal and shifted matrix contacts
   and arithmetic boundary cases. Inspect `search.json` for contacts and
   results. The separate sweeps clone a cold replay at each selected
   reader and vary ACC. Artificial TABLE RET tests seed a return slot.
   The [matrix](../firmware/keyboard.md) ends before the indices for
   $0E6B and $0EEB.
4. `make trainer-rom-mutations` compares the instruction model with
   clocked circuit bus events for `catalog-product` and `letter-p`.
   It flips bit zero simultaneously in every byte still unseen after
   bounded recordings and checks both replays again. Changing the live
   page byte at $0004 is the positive control. An unchanged trace only
   constrains those inputs. See `mutations.json` for the injected errors.
5. `make trainer-rom-verify` runs all stages and independently expands
   saved reader paths, checks their hashes and recalculates slot addresses
   from ACC. `make trainer-rom-report` regenerates `build/trainer-rom/report.md`
   from the verified files. Recheck any new contact witness on the circuit
   before promoting it to the [official audit](firmware-audit.md).

## Accounting for every byte

Read `build/trainer-rom/closure.md` after `make trainer-rom-verify`. Each
byte belongs to the first applicable category below. The sum always
uses all 16 KiB.

1. Completed cold sessions, including marked faults and edited cassettes.
2. Further reads in cold recordings stopped at a verified boundary.
3. Bytes unreachable under the functional CPU model.
4. Open questions, including synthetic-only execution.

The first two categories measure execution. Adding the third measures
accountability. The original completed-session map and reader retain
their own revision and totals. The stock profile includes the disconnected
cassette trials because no tape was mounted. Configuration rows overlap.
Large RAM and peripheral controls are recorded separately in
`configurations.json`. Both models support 4 and 8 KiB. Trials at 16, 32,
48 and 64 KiB use the functional CPU alone and cannot promote a witness.

### A keyboard route into the division exit

In DAC choose **Stock keyboard · completed**, enter `06CB` and select
**Replay keyboard sequence**. The recording starts on a cold 4 KiB
trainer. The input combines editing and recall with incomplete source.
It reaches the next keyboard wait. It does not establish that the trainer
offers the П7 INT function.

In [recording 07df](../firmware/trainer-keyboard-routes.json) the ADD at
$0F52 reads $F3 from RAM $31. The index wraps within the page, so
DISPATCH at $0F54 reads $8F at $0F49. CALL at $0F8F enters $06D9.
This jumps to $06C7, bypassing the usual division setup. With A3.low
equal to five, subtracting from zero clears W2. The branch at $06C9
falls through to $06CB. This also explains why the earlier
[conditional argument](../firmware/trainer-quotient.md#can-operation-six-keep-a-nonzero-mode)
cannot exclude this exit globally.

To target a neighbouring lookup, keep the same entry and solve for
the low digit at the $07D8 dispatch. The observed path needs a nonzero
digit at $06C9 and diverts digit four at $09D1. Slots $07DF and $07DD
require five and three respectively. Changing only contact 32 from
$B0 to $03 supplies three. Recording 07dd ends at the matched table read.
The SAT check in `make trainer-rom-routes` solves these local conditions.
The paired cold runs independently establish the contact effect.

The [replay check](../tools/trainer_keyboard_routes.py) reads each
recording's contacts, one-based steps, roles, addresses, reader PCs and
reference digest. It compares both models from power through the last
listed read or the final keyboard wait. Detailed bus events start twelve
instructions before the first target. The two loggers flush RAM and
output on different sides of ROM events, so the comparison preserves
timestamps and order within each stream. Completed evidence takes
precedence when several inputs read the same byte.

Only the selected deterministic inputs enter this supplement. A C read
after a circuit guard is insufficient. In the initial investigation this
left $003A, $0042, $004B, $004C and $0EFF open. A different input can
still supply a witness, as happened at $07DD. No random campaign runs
during verification.

### A zero-filled run can be read

In DAC choose **Cassette fault · completed**, enter `0FD6`, then click
**Replay cassette fault**. RECORD on a newly started trainer supplies
the original block. Flip only bit seven of payload $29, keeping its
checksum. Load the copy on another trainer and type A. The controller
retries, reports 0145 and leaves the changed byte at RAM $31. The
dispatch at $0F54 reads $0F56 plus $80, wrapping within the page.
The zero at $0FD6 routes execution to $0F00 and the machine eventually
waits for another key. For $0FD8 the original ALGOL recording already
contains two at $31. A single bit flip again suffices.

The remaining trials use one damaged payload byte, which can differ
in several bits. They exercise every zero in $0FCF–$0FDB. The same
method reaches $0F70 and $0FFF as bounded reads. This explains how
$0F70 can be read even though no ordinary key selects command zero
at $0F6E. These are controlled input faults. The firmware's original
intent and the response of physical hardware remain open.

[The recorded checks](../firmware/trainer-media-witnesses.json) give
status, one-based read step, final retirement count (null for a bounded
stop) and the digest of the matched trace with that address selected.
[The generator](../tools/trainer_media_roles.py) reproduces the block
and contacts. Run `make trainer-rom-closure` to repeat these comparisons
against an already verified audit. Neither model receives a RAM patch.

### Edited recordings

Start with **Edited cassette · completed** at `15F8` in DAC. Replay both
roles. A copy of the ALGOL block with payload $29 XOR $34 followed by
TAPE and A fetches the opcode. On a cold block set payload $29 to four
and $58 to three. Recompute the low byte of the payload sum. TAPE alone
now reaches ADD [$31] at $15F0 with ACC zero. DISPATCH at $15F2 reads
$15F4 + 4. With $F0 in place of four, the index wraps to $15E4.
Both cold models read that slot at retirement 1,365,994 and reach the
next keyboard wait at 1,768,405. Allowing 500,000 instructions after
the read also confirms waits for the recordings at $15E5–$15EA. A wait
does not establish the validity of the loaded program.

The payload skips A registers in RAM $18–$1F, so offsets $29 and $58
supply $31 and $60. [Inputs](../firmware/trainer-routes.json) list
the RECORD source, two offset and XOR mask pairs (zero mask skips the
second edit), checksum repair flag, contact after TAPE (256 means none),
reader PC, role, step and digests. Completed runs reach a further wait.
Other runs stop at the matched instruction. The functional and circuit
logs must agree on ROM and RAM transactions, retirements, output and final
memory. RAM events can print on different sides of a ROM event at the
same retirement. Compare those streams separately in retirement order.
The published digest omits verbose retirement and RAM lines.

After verification, use `make trainer-rom-media-search` to rediscover
candidates from saved states and program tags. The native scanner copies
the CPU, keyboard, controller and tape at waits, then tries each contact
independently. It also tries intact copies and checksum faults.
`python3 -m tools.trainer_media_search --full` extends the field sweep.
Search budgets and snapshot hits earn no credit. Inspect `candidates.json`
before changing the reviewed inputs. Use `make trainer-rom-routes` to
repeat just the cold comparisons and local SAT checks.

Install a prebuilt Yosys for these checks and `make trainer-rom-verify`.
[Dispatch constraints](../tools/trainer_dispatch.py) solve for $31
at $0F54, $10CD and $15F2 assuming entry with zero before ADD. Compare
each solution with the actual recording. A separate check shows that
$06CB requires a nonzero A3 low digit via $06C7. Neither calculation
proves that the machine can reach its assumed entry state.

### Search from actual keyboard waits

```sh
make trainer-rom-smoke
make trainer-rom-targets TRAINER_ROM_KIB=4
make trainer-rom-explore TRAINER_ROM_COUNT=65536 TRAINER_ROM_SEED=1256 CIRCUIT_JOBS=6
```

Increase the count for a longer run. The same seed reuses complete
rounds under `build/trainer-rom/cache`. CPU snapshots preserve RAM,
keyboard state, polling history and the accumulated role mask. The
search ranks seeds by new roles, branches, caller and destination pairs,
lookup indices and distance to unseen slots. Its feature hash affects
ranking only. A repeated state between contacts, a missed stop, a guard
and an instruction budget are separate outcomes. RESET can be pressed
at the normal console wait. It cannot rescue an arbitrary tight loop.

Check `targets-4.json` and `explore-4.json` for minimized completed
inputs, unconfirmed hits and selector alerts. Alert bits 1, 2 and 4
flag unexpected product entries, quotient states and candidate indirect
writes to A3 or A5. They prompt review of the [conditional division
argument](../firmware/trainer-quotient.md). Only cold replay and circuit
agreement qualify a candidate for review. New search results stay out
of published counts until retained as regression inputs.

### What the exclusion check establishes

`make trainer-rom-prove` starts at $0000 and reset $0100 and propagates
sets of accumulator values and W1/W2 combinations at each PC and bank.
The [analysis](../tools/trainer_reach.py) uses the ROM itself. It allows
every value of a memory field, even after indirect writes, and arbitrary
device replies. Each CALL admits its continuation with arbitrary
registers. This covers any valid RET because only CALL writes a return
slot. The argument relies on the functional model's unwritten-slot stop.
A fetched invalid instruction and an attempted alias read still count
against exclusion.

The search ends when no set grows. The [C checker](../cosim/trainer_certificate.c)
reads the resulting `proof.json` certificate, checks both entries, steps
the CPU over represented inputs, widens memory and device effects, and
requires all successors to remain covered. It checks every possible
ROM role against the certificate. A new ROM, changed proof dependencies
or a contradictory witness invalidates the result. The guarantee applies
to the model, with any of the tested RAM sizes and equipment. It cannot
establish why a programmer left a byte there.

The [second analysis](../tools/trainer_context.py) partitions ACC by
both flags and follows individual nibbles of selected page-zero cells.
RAM starts arbitrary. For an indirect store the checker reads the A
register before the write and widens only matching offsets. It retains
the old value because the page may differ. Address-latch writeback
still discards all tracked memory facts. At each PC and bank the analysis also collects
possible states at matching returns. A CALL can resume only through
its callee’s return set, with the bank restored from the saved PC.
An unbounded stack covers every successful functional pop. Wrapping
can overwrite an older slot and cause an earlier stop because RET clears
validity. This argument does not cover stale returns on physical hardware.

A [separate checker](../cosim/trainer_context.c) validates both entries,
successors, return sets and read roles in `context.bin`. The report
intersects the two checked role masks. This rules out the holes on
page $0D and $27FF even with arbitrary device replies. The stock
keyboard row takes no execution credit for cassette experiments.

In particular the candidate TABLE RET at $14FE and the sequence
$3E6E–$3E72 are excluded. At $07CD a stock keyboard recording now confirms a fetch.
At $3675 the analysis still permits transfers and indexed reads. Inspect `closure.json`
under `obligations` by decimal address for the reader and required ACC,
possible predecessors, operand owner and five-byte matches in П7.
These are leads, including transfers admitted by overapproximation.
No match or a timeout is never a proof.

## Targeted keyboard lookups

Start with `make trainer-rom-verify` to populate the local evidence directory.
Use `make trainer-symbolic-pilot` with Yosys and the existing
[Iskra Rattle executable](../formal/rattle/README.md). It never builds the
compiler. CI runs only the native smoke check and unit tests for this pilot.

* `make trainer-symbolic-baseline` ranks open bytes by observed reader and
  checks the 4 KiB keyboard sessions against their original stop conditions.
  The census records writer PCs even on repeated reads. The detailed records
  keep the first lookup of each slot per session.
* `make trainer-symbolic-trace READER=01F5` replays from power-on. Each slice
  follows both halves of RAM cells, indirect pointers, ACC, flag producers
  and recent control transfers. Links are retirement numbers. Zero means no
  recorded producer. Missing edges stay concrete. Decimal arithmetic and
  device replies are boundaries. A slice stops at 256 instructions and
  offers at most eight contact positions for changes.
* `make trainer-symbolic-solve TARGET=01FA` checks the local inverse with
  Yosys under the observed zero entry ACC. At $01F3, adding B5 then three
  wraps within page $01. B5 = $FF explains the $0102 read in tail-zero.
  Reaching $01FA would instead require $F7. A solution says nothing about
  whether a keyboard session can produce it.
* `make trainer-symbolic-search READER=0059 BUDGET=1024` ranks single-contact
  substitutions by propagating legal key bytes along each slice. It rejects
  predictions that change a tracked branch or pointer and tries deterministic
  alternatives within the same budget. The limit is per reader, divided
  across seeds, at most 10,000 trials. Each trial stops at the original read
  plus 16,000 instructions or earlier. Only the search reuses prefix snapshots.
  Inspect `build/trainer-symbolic/` for per-seed results and circuit stops.
  Use `make trainer-symbolic-report` after the full pilot.
* `make trainer-symbolic-verify` checks all entry ACC and source bytes against
  C and Rattle for each fragment, including the lookup address, returned byte
  and flags. It also checks the paired $07D8 dispatch recordings. The full
  pilot adds an equal-budget comparison in `benchmark.json` using just the
  old 0040 recording as the seed. Compare first-hit ranks for that seed only.

The two paths to TABLE at $0059 differ. With zero entry ACC, $0053 adds
RAM[$35], masks to four bits and adds $38. The other path starts at $004E,
adds A3.high and then $47. Neither a local contradiction nor a failed search
changes the global exclusion mask.

In [recording 0040](../firmware/trainer-keyboard-routes.json), change only
contact 63 (one-based) from $2A to $02, $1C or $34. The write at $223F
leaves $32, $3A or $7D in RAM[$35]. The resulting reads are $003A, $0042
and $0045 respectively. Both cold models agree through each read. These
recordings stop at the lookup and carry no completed-session credit.

Changing contact 57 from $04 to $0A instead sends the functional model to
$004B. The circuit stops 23 instructions earlier at $07A1. See
[question 195](open-questions.md). The trial remains local. Only reviewed
keyboard recordings accepted by `make trainer-rom-closure` enter the map.

### Completed diagnostic recordings

Run `make trainer-refine` to reproduce the search from recording 0040.
Keep the first 58 contacts, replace 57 and 58 with $D9 and $10 and stop
typing. The search tries replacements at 57 that reach the target and
return to a functional wait, then varies 58. A native digit probe screens
candidates before the independent circuit replay.

Removing unnecessary contacts produces recording 004b. Trace the high
nibble consumed at $004E back through the write at $223F to contact 33.
Substituting $20 or $2C there produces 004c and 004d. The selectors are
four, five and six. Each recording reaches a keyboard wait on both cold
models. In DAC select **Stock keyboard** and replay the corresponding byte.

The same command continues the original bounded inputs for up to another
500,000 instructions. Inspect `build/trainer-symbolic/extensions.json`.
A functional wait alone is insufficient. For example, continuing 07dd
encounters a circuit guard at $0738 immediately after the matched lookup.

### What the decimal guard leaves open

Run `make trainer-guard-verify` with the existing Rattle executable. This
checks the [П3 correction paths and П4 rail 109](../cosim/decimal_physical.sv)
and compares the exhaustive byte sweep with Rattle for both source banks.
Rattle reports unresolved for canonical invalid digits. Neither correction
path establishes the hardware's sampling order.

In the original $0A experiment the control is $6D. After $07A1 C leaves
$89 in RAM[$02]. Both RTL hypotheses leave $E9 with the same flags as C.
The experimental replays apply the corresponding RTL table to every
canonical decimal operation from power-on, including the addition at $07A5.
Both still read $004B. These counterfactuals stay in `guard.json`. The
strict circuit still stops at $07A1. The completed recordings above use
different contacts and do not resolve that hardware question.

### Dispatch entry proofs

After `make trainer-rom-verify`, run `make trainer-dispatch-proof`. For
each candidate incoming conditional branch or DISPATCH the native checker
enumerates both banks, all flag pairs and all values of ACC. It checks
that taking the edge clears ACC and that the next dispatch actually reads
the slot at PC + 2, wrapping within the page. Other incoming edges and
possible CALL continuations stay explicit in `edges.json`.

For example both exits of $08A6 clear ACC. The entry from $08A7 to $08A8
is a separate possibility. The branch proof cannot exclude an entire
ROM byte. These local results never change the global access certificate.

`make trainer-dispatch-search READERS=3 BUDGET=256` collects selectors for
all dispatches in one pass over the stock deck. It prioritizes readers with
multiple observed selectors, then more open targets. It traces up to 1,024
dependencies for a representative per selector and divides the per-reader
budget among them. Inspect `rank.json` and `dispatch-*.json` in
`build/trainer-symbolic/`. Only reviewed cold replays can enter the audit.

### Overlapping entries and remaining gaps

Start with `make trainer-rom-verify`. Run the following locally. Only the
full-image certificate and reviewed recordings affect the published totals.

* `make trainer-entry-proof` writes `build/trainer-rom/entries.json`.
  Each incoming edge records its source, banks, kind, ACC mask and flag
  mask. A return names its matching CALL. Reader domains separate the
  original audit observations from allowed and ruled-out selectors.
* `make trainer-selector-proof` uses prebuilt Yosys to check the local
  equations below against fixed ROM sequences. With zero entry ACC,
  $293D requires RAM[$52] = 1 to select $2942 and $39E3 requires
  A5.low = 4 to select $39EA. On the [grammar path](../firmware/trainer-skip.md)
  from $2394, head $87 selects $237F. It cannot reach $23F5 to produce
  column four at $2401. Other entries still leave $2407 open.
* `make trainer-selector-search` tries stock 4 KiB keyboard sessions
  with shifted listings, DEBUG, FORTRAN and ALGOL expressions, and
  contact substitutions near observed selectors. Inspect `holes.json`
  in `build/trainer-symbolic/` for the tested values and stop conditions.
* `make trainer-completion-search` continues the bounded keyboard inputs,
  varies modes and layout, and gives each remaining cassette input up
  to two million extra instructions. Inspect `extensions.json` and
  `completion.json` in the same directory. Recheck any candidate with
  the full cold replay before updating the fixtures.
* `make trainer-padding-audit` writes `build/trainer-rom/padding.json`.
  For $38 and TABLE RET patterns outside the original recordings, check
  the adjacent bytes, incoming edges, operand owners, possible lookups
  and matching P7 windows. Repetition alone cannot justify exclusion.
* `make trainer-closure-report` combines these checks in
  `build/trainer-rom/entries.md`. It includes local searches when their
  input digests match. A guard, cycle or timeout leaves the question open.

The key distinction is visible at $2241. A shared RET can receive
different ACC values from unrelated paths. On the edge from PAGE at
$2240 it returns zero. Preserving that edge through the call to $223B
restricts both $2642 and the path through $215B. At $3DC5 both the
return from $3DC3 and the store at $3DC4 supply zero. The apparent
overlapping CALL at $3C3E loses its entry.

Byte $2224 is an observed operand of the CALL at $2223. As an opcode
it is DISPATCH with page $F9. The remaining entry from $0F7F supplies
zero, so the reader can touch $2226 before the out-of-image stop.
The full check excludes $2235, $2242–$2243, $22B2, $22C7–$22CB,
$26AF and $26FF in every read role. It still permits opcode entries
at $223A and $225F.

## DAC supplement

Use the [normal publication workflow](firmware-audit.md#publish-to-dac)
for a new reader or map. For a supplement to an unchanged export, run
`make trainer-rom-export` from the committed research revision
after verification. Copy `build/trainer-rom/trainer-evidence.json` to
`src/iskra-rom-evidence.json` in DAC. The map digest, reader revision and
audit module must match. A stale supplement disables the extra filters.
