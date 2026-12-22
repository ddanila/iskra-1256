# Is the unused space in the trainer ROM padding?

The observed reads agree with the completed-session map. Keep the whole
16 KiB denominator. The unanswered question is which inputs, devices or
internal states could still use the remaining bytes.

In the [DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit),
select **П10 + П9 trainer** and **Unseen**. The following filters split
that set by the first evidence available.

* **Only in bounded recordings** covers actual instruction fetches,
  arguments and lookups up to the recorded stop. The broader **Bounded
  recordings** filter also links to guards and destinations for navigation.
* **Only with synthetic selector** shows the path through $06CB after
  changing A3 at $06C8 in the division experiment. No keyboard witness
  has established that state.
* **Still unresolved** includes declared slots and raw bytes. A forced
  single lookup or artificial subroutine entry remains in this group.

## Two misleading patterns

At $05A9 the value $38 is read as data by $05E6 in the bounded
`tail-columns` recording. The same reader consumes $05B5 and $05B6,
which spell TABLE RET if decoded as instructions. At $0B01 TABLE can
read its own opcode. At $15F8 a candidate TABLE precedes an independently
executed RET. Assign each role to the individual byte.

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

## DAC supplement

Use the [normal publication workflow](firmware-audit.md#publish-to-dac)
for a new reader or map. For a supplement to an unchanged export, run
`python3 -m tools.trainer_rom export` from the committed research revision
after verification. Copy `build/trainer-rom/trainer-evidence.json` to
`src/iskra-rom-evidence.json` in DAC. The map digest, reader revision and
audit module must match. A stale supplement disables the extra filters.
