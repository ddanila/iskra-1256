# Which Iskra ROM bytes actually ran?

[Open the DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit).
Select a byte to inspect the assembled line, its provenance and the first
session that witnessed each role. Replay a discovery in a separate emulator.
The older machine-code lab and trainer panel retain their original corpora.

## Observations

| Image and sessions | Starts | Operands | Table reads | Distinct bytes | Unseen | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| П7 baseline, 108 | 7,495 | 3,343 | 2,417 | 13,255 | 3,129 | 80.90% |
| П7 audit, 241 | 7,727 | 3,466 | 2,552 | 13,744 | 2,640 | 83.89% |
| Trainer baseline, 604 | 6,718 | 4,056 | 3,870 | 14,644 | 1,740 | 89.38% |
| Trainer audit, 624 | 6,767 | 4,093 | 3,909 | 14,769 | 1,615 | 90.14% |

The 37 original trainer sessions are included in the 604. The search
added 489 and 125 distinct bytes. The 90% and 95% exploration targets
remain open. Of the visited conditional sites, 203 and 151 still have a
distinct second successor that the audit did not see.

A retirement proves that this emulator completed the instruction. We infer
the second byte from the instruction width, wrapping within its 256-byte
page. A table observation records the actual slot read. These roles can
overlap. Static targets, failed polls and bytes merely decoded by the
assembler do not count as executed instructions.

On П7, 301 reconstructed instruction starts and 142 reconstructed operands
were reached. Twelve experimental bytes remain unseen. All 57 missing
bytes remain guarded. The two CPU models share the image, so agreement
cannot recover the historical values of missing bits.

## Reproduce the completion message

From a cold П7 machine with 4 KiB, enter these lines separately.

```text
#1=>И01
#F01(И01,М05)
#М05
СЧЕТ
1
```

The last line alone gives error 1. With the handler installed, the
[trap-1 recording](../firmware/audit-runs.json) displays ВЫПОЛНЕН.
The observation establishes this particular error path. It does not imply
that the entered expression succeeded.

1. The input dispatch at $181D reads slot $1820 and enters $1827.
   B4 is zero. After SUB B4 the BW2 at $1828 transfers to $182E.
2. The call to [$1A3A](../firmware/p7/1a_prompts_math.asm) clears space,
   enters $052D for 1 + 7 characters and $0536 for offset 3 + 7.
3. The copier at $054B uses $0548 to read exactly $050A–0511. The call
   at $1A42 emits the line through $0762. RET at $1A44 returns to $1830.

The full string starts at $0507. Its three-byte prefix НЕ and a space
remain unread. The alternate path at $182A appears to call $1A45 and
jump to $1830. The proposed builder would use $052C and $0537 for eleven
characters at offset seven. Both blocks remain literal bytes. Tests with
missing labels, both outcomes of a direct conditional transfer and traps
for errors 1, 14, 25 and 28 did not demonstrate this path. Seek a direct
input with nonzero B4 at $1827 and a fallthrough at $1828.

## Source decisions

The [boundary manifest](../firmware/audit-boundaries.json) checks 50 newly
decoded starts in П7 and 38 in the trainer. The assembler verifies the
remaining boundaries against the prior hashes. Both 16 KiB images and
their validity masks must be unchanged. The sources still contain 935 and
973 bytes marked unclassified. Unseen regions also contain plausible
static instructions, tables and text.

* At П7 $37C9 the branch at $37C8 owns the operand in
  catalog-manual-delimiter. Session p7-318 also uses that byte as a
  dispatch slot at $37BA. Preserve both observations. Intent is unknown.
* П7 p7-942 reads two additional slots at $3810–3811 and runs the
  save and shift paths at $382F and $384E. Session p7-593 reaches the
  statement setting at $19BE and p7-1236 reaches the bank change at $2DFD.
* In the trainer, compare WRITE(7,1) followed by 1FORMAT(5HHELLO)
  with 1FORMAT(2(5HHELLO)). The first exposes the counted field loop at
  $3480. The second additionally visits the repeat paths at $3436 and
  $3444. The new names describe these examples. An input may contribute
  coverage even if it ends in a diagnostic.
* The only remaining executed starts stored as data directives are the
  deliberately split trainer BW2 at $0807 and JMP at $094F. The second
  bytes $0808 and $0950 have possible alternative incoming transfers.
  Neither has retired as an instruction in these runs.

### Trainer entries still awaiting execution

| Candidate | Next experiment |
|---|---|
| $0100 | Compare reset-line entry with a cold boot. Keep a forced reset vector outside keyboard coverage. |
| $07AA | Vary exponent limits and inspect the carry at $0485 before the $0489 call. |
| $0808 | Confirm the bank at $0949 and whether a transfer actually enters the operand. |
| $0DF6 and $31F6 | Vary runtime mode and translation input until the zero-pair test at $3D6A falls through. Trace both banked calls. |
| $1F6E | Vary field and buffer lengths across the B8 threshold at $2F87. |
| $2DB1 | Try input formats with different expression modes and trace $3D84–3D88. |
| $33D3 | Vary nested expression result counts and watch for the adjustment at $3B39. |

## Run the investigation

Use the [restored build prerequisites](../firmware/README.md#reproduce-the-review)
and WASI SDK 34. If the restored workbook inputs are absent, this example
recovers them from a sibling DAC checkout. The browser build checks all
three expected SHA-256 digests before tracing.

```sh
python3 - <<'PY'
import json
from pathlib import Path
root = Path("build/compatibility")
root.mkdir(parents=True, exist_ok=True)
data = json.loads(Path("../dac/public/iskra-1256/machine.json").read_text())
for item in data["programs"]:
    if item["id"] in {"workbook-error", "workbook-fit", "bottles-adapted"}:
        path = root / (item["id"] + ".txt")
        if not path.exists():
            path.write_text("\n".join(item["lines"]) + "\n")
PY
export WASI_CC=/path/to/wasi-sdk/bin/clang
make firmware-audit
make firmware-search FIRMWARE_SEED=1256 FIRMWARE_COUNT=2048
cmp firmware/audit-runs.json build/firmware-audit/audit-runs.json
make firmware-audit-report
make test firmware-expanded RESTORED=1
```

The audit target writes baseline results. The report target replaces them
with the verified union and preserves the baseline in each byte record.
The search writes a candidate corpus under build without changing the
reviewed sessions. The default search profiles 2,048 inputs per image,
including both keyboard planes, arithmetic limits, editing, stored programs,
device commands, and mutations of the catalog and trainer programs.
It keeps new retirements, transfers and indexed reads, prefers shorter
inputs, and tries bounded chunk deletion. Operand coverage follows the
retired instruction. This procedure does not guarantee a global minimum.

The first search excluded 117 П7 inputs that did not finish at a keyboard
wait. The circuit runner supports 4 and 8 KiB. Searches at larger RAM
sizes must reproduce a gain at 8 KiB to qualify. Handwritten F01 and
FORTRAN probes supplement the search. No promoted input forces a PC,
patches memory or bypasses startup. The verification target replays the
retained contacts on the functional and circuit models, checks the recorded
digest and retirement count, and exercises the browser build. A mismatch
fails verification. Inspect the first divergent trace in build/circuit/library.

Under build/firmware-audit, each image has bytes.csv, bytes.json, map.svg
and report.md. The latter lists next experiments for each unseen interval.
The role bits are 1 for a start, 2 for an operand and 4 for a table read.
Addresses in the address column are hexadecimal. Reference arrays contain
decimal ROM offsets. Edges cover observed control transfers, excluding
ordinary sequential execution. Witnesses use corpus order.

For DAC, publish the verified p7.json and trainer.json from this directory
as roles-p7.json and roles-trainer.json alongside the existing exhibit.
Generate them from a committed checkout for permanent source links.
The panel verifies their digests and requires the same WebAssembly hash.
