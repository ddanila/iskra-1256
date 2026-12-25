# Peripheral drawings and commissioning checks

Start with the [museum records](museum.md#additional-museum-scans).
Run `make museum-supplement` with Poppler installed, then open
`build/retro/supplement.html`. Use `OCR=1` for Russian search with
Tesseract and ImageMagick. Set `TESSDATA` to a directory containing
`rus.traineddata` if needed. Read the scan when checking a part number,
polarity bar or command. The index counts PDF pages from one, including covers.

[The inventory](../tools/supplement.json) gives the final page of each
inclusive range, attachment name and SHA-256. The fetcher verifies cached
copies too. A changed attachment needs review before replacing its entry.
PDFs, OCR, previews, local traces and checkpoints stay under build/.

## Converters

Use `make analog-test` for independent C and RTL command logic. The C
bench supplies digitized input and the sample clock to RTL. This checks
the registers, replies and data path. Quantization and time are tested
in C. All addresses and commands below are decimal.

| Evidence | Implemented behavior |
|---|---|
| 531 scans 3–5, 3.048.115 ТО tables 1–2 | Device 32, command 11 selects channel minus one and bit 5 selects 1 or 10 mV steps. First conversion uses the upper bound of 100 µs for a changed channel at ±0.5 V and 50 µs otherwise. First selection counts as a change. |
| 531 scans 11–12, §§7.1–7.2 | Conversion repeats every 16 × 3 µs. Command 12 holds the buffer and returns negative polarity in bit 7 and magnitude bit 8 in bit 0. Command 14 reads the low byte and releases it. Reset clears the hold. |
| 533 scans 6–7 and 11–12, 3.048.114 ПС tables 4–5 | Each of 36–39 stores its own range (11) and first byte (8). The last byte (10) commits the code. Command 1 returns the output to zero. The bench allows 100 µs for settling. |
| 531 and 533 command tables | Select (0) and status (4) report 2, unsupported commands report 0. An absent unit gives no reply. |

For a changing input, try the [successive approximation experiment](conversion.md).
The following assumptions apply to the default model.

For example, −300 mV on the lower range gives hex `81 2C`. The caller
supplies integer millivolts or routes an output to a channel. Sampling
uses the level at completion. Magnitudes round to nearest, ties up, and
clip at 511. A simultaneous settled output is visible at that sample.
These are idealizations. The calibration procedures in 531 scans 19–21
and 533 scans 15–16 require real reference levels. Offset, gain error,
dynamic error during conversion, overload and power supply effects are
outside the digital checks.

### АНАЛОГ on П7

Run `make analog-guest` or `make analog-circuit`. The latter compares
the complete functional and edge logs including the final RAM and checks
display bytes against the terminal run. Both processors use the same
peripheral fixture. `ISKRA_ANALOG_LOOP=1` wires output 36 to every input.
As a negative control the runner sends the same writes to unwired output
37 and requires a channel 1 failure on the lower range.
The [1988 capture](compatibility.md#two-channel-acquisition-1988) remains
a separate, mutually exclusive source.

[The program](../software/factory-analog.txt) reconstructs Д15 §5, record 9
scan 15 fig. 13, with the related sequence in scan 30 fig. 18. It steps
through both ranges and all channels with both signs, powers of two from
1 through 256 and the endpoint 500. It keeps the printed tolerance
branches. И05 is explicitly initialized, П01 avoids a duplicate label
with М00, М12 identifies the exit and success stops explicitly. Repeated
display formatting is simplified. This is a reconstructed test on the
existing 4 KiB П7 image. It cannot certify physical calibration.

## Two transports

* **933** scans 2–7 give the 005-33 transport, read and write amplifiers,
  connector and controls. Compare [П12 pins](p12-pins.csv) and run
  `make cassette-physical-report` for synthetic writes and captured reads.
  The timing comparison uses [the existing physical model](p12.md).
* **1010** scan 3 §3.11 specifies optional 0.6 mm holes 430 ± 30 mm from
  each end. At nominal 200 mm/s the first block starts at least 165 ms
  after the first marker. The placement helper is for whole media.
  A clipped recording lacks that origin. Scan 4 lists maintenance faults,
  which cannot be diagnosed from a decoded byte stream.
* **934** scans 2–6 describe the external 005-36-01. Scan 3 and 933 scan 4
  both show 5.282.310 Э3. `make connector-test` drives X1 forward, reverse
  and select (1–3), checks protection and readiness (4–5), strobes the
  tracks (6, 8), enables recording and playback (7, 9), reads tracks
  (11–12) and checks limits (15–16). X3 4–5 control winding.
  X1 10 and X3 9–10 use the transport sensor estimates. The bench uses
  asserted functions and its own drive instance. Protection wiring by
  variant, external motor timing and the 015-22 exchange need evidence.
  It is never registered as an internal П12. Neither connector establishes
  a faster cassette stream.

Run `make knml-entry` to replay the [entry extract](../software/factory-knml-entry.txt)
from Д15 scan 16 fig. 15 on both processors. It preserves lines 1–10
and the start of П37 (52–56) with stops around the extracted routine.
The listing routes selectors to 9 and 137 and attempts F07 with И12 = 9,
И13 = 15 and И14 = 11. The absent interface should produce error 43.
These guest values alone do not define how the interface drives the
connector. The rest of the КНМЛ program and its successful result
depend on that connection.

## Album 932

| Scans | Comparison and consequence |
|---|---|
| 2–6 | БОСИ-1024 5.104.068 uses sweep 2.051.002 and synchronization 2.051.003. The pinned 5.104.144 has 2.051.000 and 2.050.007. Fig. 2 shows character RAM, character generator, raster and sound. No separate bitmap path is shown. |
| 7–11 | RAM interface 3.055.003 differs from the .147 baseline. Address 3.093.353, interface 3.055.162, memory 3.065.101 and generator 3.093.354 share identifiers with the [display model](bosgi.md). Test 06 checks character cells in both modes. Physical timing and glyphs remain revision dependent. |
| 12–13, 16–20 | The cover names 3.030.002 ТО. The interconnection drawing says 3.030.003 Э3. The .003-01 option lists A10 3.065.127-01 (16384 × 8 mask ROM) and A1 5.282.171-01. Keep 5.282.170 and .171 separate from .350 and .351. |
| 14–15 | П12 3.055.146. The active-low decoder at +2 and the register at +16 with outputs 56–59 agree with the decode and Рг1 grouping in the pin table. This does not resolve separator edge timing. |
| 21–25 | П3 3.093.356, П11 3.055.148, П6 3.055.150, П5 3.093.358 and П4 3.093.357. Scan 23 labels 11рАП at 131 and 13рАП at 134. Compare the other [П6 numbering](p6.md) before tracing ROM pins. The sheet alone does not resolve X1:30 or [flag clocking](flags.md). |

See the [connector and flag comparisons](revision.md) for traced paths.

Run `make isa-audit-report` against the pinned machine. Board identifiers
and visible net groups support comparisons only. Pin equivalence across
all revisions has not been established.

## 1256 acceptance

Record 532 scans 6–8 §§7–8 separates installation tests from the system
trial. Use `make acceptance-smoke` for processor checks or
`make acceptance-full` for all runnable processor and keyboard checks,
the converter and connector benches and the reconstructed circuit run.
`make adoption-report` summarizes local reports and maps the peripheral
checks to [executions](configurations.json) in `build/adoption/report.json`.
It does not run missing workloads. Processor subtests 5 and 8 need test
media. System program 8 is a different program.

Section 8.8 specifies 8 → 10 for ten hours → 8. The 226 procedure is
separate. Original system programs 8 and 10 are unavailable here.
`make acceptance-soak` runs an alternative endurance experiment. It
checks processor cases 01, 02 and 07 before and after repeated АНАЛОГ
runs on one persistent machine. It counts nominal CPU time, finishes
the last cycle, checks each success message and requires stable RAM
digest and cycle duration after warmup. The surrounding checks use
fresh machines. A shorter run accepts `SOAK_SECONDS=120`. Extend an
interrupted run with `RESUME=1` using the same build and local checkpoint.
After a fault start fresh per §8.10. Neither the system trial nor the
physical voltage tests in §8.9 are claimed.

For DAC, run `make adoption-export` on a committed revision with the
WASI compiler set by `VIDEO_WASI`. Copy `build/adoption/lab.wasm` into
DAC's `public/iskra-1256/` and `lab.json` into `src/iskra-lab.json`.
The interactive device fixtures run separately from the verified guest
transcript and character patterns. They do not change the live machine.
