# Iskra-1256 instruction set architecture · v0.2.0

[English manual (PDF)](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-isa.pdf) ·
[Offline searchable HTML](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-isa.html) ·
[Two-sided A4 card](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-card.pdf) ·
[Release files](https://github.com/ddanila/iskra-1256/releases/tag/isa-v0.2.0)

[Русское издание](ru) · [PDF](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-isa-ru.pdf) · [HTML](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-isa-ru.html) · [Памятка](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-card-ru.pdf)

Start with [scope and notation](en/01-scope.md), the [programmer’s model](en/02-state.md)
and [memory map](en/03-memory.md). The base machine has 4 KiB of RAM.
The HTML can be searched by mnemonic, original sign or opcode.

## Reading the evidence

English is the reference language. The [chapters](en) and
[instruction catalogue](instructions.json) follow 3.030.002 ТО, appendix 1,
printed pages 36–44. The [evidence register](evidence.json) ties rule IDs to
source locations, interpretations and project notes. Keep the printed operation
count discrepancy visible. Use the rows actually present in table 12.
The [limits chapter](en/10-limits.md) explains unlisted encodings, stale
returns and inputs outside the decimal and dispatch domains.

Both editions share rule IDs, instruction data and a
[bilingual glossary](glossary.json). `make isa-translation` flags chapters
whose translation needs review.

## Circuit audit

Read Appendix D for historical discrepancies and Appendix E for probe recipes.
The [audit register](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/register.json)
maps each raw byte to an entry or a decoding question. Follow an entry’s
`effects` keys to `findings` for the circuit, assumptions, model differences,
test command and related Lean theorems. Follow `drawings` to `sources` for the
scan URL and digest. The drawing suffix identifies the scan in this inventory.
The technical description is keyed by `TO`. Its sections are indexed in `rules`.

Classification describes the basis for a claim. Coverage describes the extent
of the circuit check. A traced connection can still depend on pulse timing.
A partial trace lacks a link or a timing observation. Conflicting results
are kept separately. Unsupported means the circuit check is missing.
No simulated output counts as a measurement on original hardware.

From the repository root with Icarus Verilog installed, run `make isa-audit`
for structural checks or `make isa-audit-report` for the directed comparison.
Results are in `build/isa/audit/`. Only the full run
compares both invalid-digit timing hypotheses exhaustively.

For the full local run, also install Verilator, use the prebuilt Lean toolchain
and initialize the pinned drawings. The Rattle adapter is restored from its
verified release on Linux x86-64. No compiler bootstrap is needed.

```sh
git submodule update --init third_party/schematics
make isa-audit-all
```

Manual workflow dispatch can reproduce the full checks in CI.

## Running the specification

Use the prebuilt toolchain pinned in [lean-toolchain](lean/lean-toolchain).
The [Lean package](lean) uses the standard library and runs independently of
the emulator, ROM images and hardware tools.

```sh
cd isa/lean
lake build isa-batch Iskra.Proofs
```

Import `Iskra` and open the `Iskra` namespace. [decode](lean/Iskra/Decode.lean)
keeps the raw bytes and classification. [encode](lean/Iskra/Encode.lean)
returns a canonical encoding when representable. Supply a [State and Environment](lean/Iskra/State.lean)
to [step](lean/Iskra/Step.lean) for an instruction fetch, ordered ROM read
addresses, outcome and resulting state. Use `execute` for a typed instruction
with operands already fetched.

* `.documented` takes unspecified flags from the environment. `Permitted`
  quantifies over both choices for each free flag.
* `.reconstructed` chooses concrete flag values and implements the recovered
  BANK, stack, memory and polling behavior.
* `.experimental` also accepts candidate alias bytes. An unsupported or
  invalid outcome marks a modeling boundary. It does not imply a hardware trap.

The [refinement theorem](lean/Iskra/Proofs.lean) shows that the reconstructed
typed step is permitted on the common domain. BANK requires BANK equal to PC
bit 13, CALL requires a free destination slot, memory requires an installed
address, DISPATCH requires page below 64 and ACC below 254 (decimal), and
POLL excludes a repeated poll without a request. This result relates two
specifications. Agreement with implementations is checked separately.

## Rebuilding and checking

From the repository root, use Python 3.11 or newer, Make, a C compiler and
the pinned Lean and Lake on PATH. Printing also needs Google Chrome, Poppler
utilities, Lato and DejaVu fonts. Set `CHROME` to select another Chrome binary.

```sh
git submodule update --init third_party/dac-emulation
python3 -m pip install --only-binary=:all: Markdown==3.10.2
make isa
```

`make isa` checks the catalogue against the transcription and C decoder,
builds the proofs, compares Lean with C and prints both editions. The
optional `make isa-peers` compares shared fields with the prebuilt Rattle
and Icarus RTL adapters.

Results go to `build/isa/`. Shared-field checks cover only the
observations exposed by the adapters. Replay a saved failing record from
the repository root with
`isa/lean/.lake/build/bin/isa-batch build/isa/failure.bin build/isa/replay.bin`.

For a revision, update the affected chapter, catalogue, evidence, English
[entry templates](../tools/isa_entries.py), model and tests together. Record
unsettled findings in [open questions](../docs/open-questions.md). Check
`make test`, `make isa` and the optional peer report, then inspect the printed
pages. The edition number comes from the Lean package version. Keep README
download links, edition labels and source links aligned with the release tag.
