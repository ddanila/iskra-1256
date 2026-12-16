# Stock 4 KiB software survey

After `make sources`, run these from the repository root.

```sh
make software-index
make play PROGRAM=library-03
make compatibility CASE=factory-04
make compatibility-report
make compatibility FETCH=1
```

Play includes the worked inputs. For other values, copy the session text
and change the replies after СЧЕТ. Feed the file to `python3 tools/console.py`
after `make functional`. For example, the last six lines of
[library-03](../software/library-03.txt) supply the two vectors. The printed
product is (−14, 0, 7). The regression also checks (1, 0, 0) × (0, 1, 0).

Both compatibility targets write `build/compatibility/report.md` and
`report.json`. CASE writes a separate pair named for that case and exits
nonzero on a failure, П7 gap or transcription error. The full survey
reports all outcomes and exits normally. Use `make test` for offline
regression checks. FETCH=1 downloads the community listing into the build
cache. Subsequent surveys use the cache if present.

## Results and sources

The bulk run with the community source available has 26 passes, two partial
results, one П7 gap, one failure, one unverified listing and ten groups
requiring external hardware. Each pass covers a particular keyboard session.
The handwritten [transcriptions](../software) use the instructions, input
values and labels in the scans, with the qualifications below. No PDF,
game listing, compiled program or memory snapshot is bundled.

### [Д14 software library](https://retro-computer.ru/Lists/DocumentList/Attachments/8/ISKRA-1256%281982%29_Software_Library.pdf)

All 17 examples in §§2.1–2.17 match the worked results. Case numbers follow
section order. The [checks](../tools/compatibility.py) compare the ordered
decimal fields at display precision, headings where present and final prompt.
Shared Cyrillic and Latin glyphs follow the device character table. For §2.2
a faint multiplication sign was read using the formula. The angle label
in §2.4 uses the zero glyph. Punctuation in faint headings is uncertain.

* §2.9 runs continuously. The session stops it after ten generator values.
* §§2.10–2.12 wait for another argument at `?`.
* §2.11 on printed p. 18 enters the degree into А00 and later compares
  against И00. The printed example (5, 1) gives 1. Changing only the
  argument to 0.5 still gives 1. As a separate experiment, changing the
  first destination to И00 gave 0.0898437, consistent with P₅(0.5) =
  0.08984375. The checked-in listing keeps А00.

### [Д15 factory diagnostics](https://retro-computer.ru/Lists/DocumentList/Attachments/9/ISKRA-1256%281982%29_Software_Tests.pdf)

| Case | Outcome | Evidence and limits |
|---|---|---|
| 01 | Pass | Success message and strings of 1, 10, 40, 80, 160 and 254 stars. Exercises loops, calls and memory. |
| 02 | Pass | Five precisions of 20/3 and success message. Read ambiguous 6/E glyphs as `123.456+1.23456E+04` using the comparison later in the listing. |
| 03 | Partial | Counts 1 through 20, completion message and two bells. Instruction timing is uncalibrated. |
| 04 | Pass | Insert and list, verify 2829 free bytes, observe the intentional failure, interrupt, delete and edit through contacts, rerun successfully. |
| 06 | Partial | Column sequence, H fills in both modes, bell code and six grid rows. Exact lengths of faint control runs, physical cursor position and sound remain uncertain. |
| 07 | Pass | Firmware reports 4 КБАЙТ and successful RAM test. |
| КЛАВ | П7 gap | Compiling line 7, `ВВОД М(,,,СА00,1)`, stops at 2140. The queued 00–6A and 80–EA sweep never starts. The second pass uses shift per key. |

Tests 5 and 8 require test media (scans 8 and 10). The index groups
remaining hardware requirements by printer, plotter, analog conversion,
timer, tape, БСОИ interface and integrated endurance tests. A group
represents a dependency and can cover several listings.

### [Programming appendix 681](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)

Five sessions cover figure 5, selected numerical examples from figures
10–20 and degree conversions, error handling, figure 28 and figures 31–32.
The recovery session checks errors 1, 25, 28 and 28 followed by a valid
multiplication. The survey samples the manual. Other examples and the
full error table remain to be checked. External I/O in §8 is catalogued.

### Community sources

[99 Bottles](https://bolknote.ru/all/99-butylok-vhodnoy-yazyk-pevm-iskra-1256)
fails. The first diagnostic is ОШИБКА 1 on line 19, `""=>СА01`. Execution
then reaches the instruction budget. The listing uses a zero step and
subtracts 99 from the index. Establish the intended behavior on hardware
before attributing the failure to the emulator. The fetcher strips web
numbering and supplies the statement key and СЧЕТ.

[Остров сокровищ](https://ru.djvu.online/file/OqY0VCUnFdx93) remains
unverified. The magazine scan has no verified keyboard session or expected
screen sequence in this survey.

## How to inspect a run

Each case starts the [functional model](functional.md) cold. The runner
presses keys at firmware waits. `@` introduces hex contacts without an
implicit ПУСК. A suffix such as `СЧЕТ ~35` schedules ОСТАН at the first
armed opportunity after 35 display bytes from the final contact. This
reproduces operator intervention independently of host speed.

Under `build/compatibility/<case>/`, inspect `display.bin` for the raw
device 5 stream, `console.txt` for readable output and `screens.json`
for screen snapshots at keyboard waits. Each snapshot records the output
offset, rows, dimensions, zero-based cursor and cumulative bells. The C
screen uses 64×16 and 32×8 modes, with x equal to the width while wrapping
is pending. The console transcript retains control codes and key echo.
Failed runs are repeated with a 128-instruction trace in `tail.csv`.
The original П7 reads remain unchanged. See [open questions](open-questions.md)
for unresolved transitions and hardware comparisons.
