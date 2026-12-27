# Taking a program to a standard Iskra

Start with [Calibration](https://ddanila.github.io/dac/iskra-1256/distribution/calibration/calibration.html).
It exercises arithmetic, a shifted command and the built-in drive. Once the
operator can save and recover it, use the [Cascade guide](https://ddanila.github.io/dac/iskra-1256/distribution/cascade/cascade.html).
Both include an offline HTML download and printable A4 sheets. Progress is
a local bookmark in the guide. The computer needs its own copy on cassette
to survive a loss of power.

The [games page](https://ddanila.github.io/dac/iskra-games.html) links every
guide. For rules, design and timing see [Cascade](cascade.md),
[Sokoban](sokoban.md), the [maze](maze.md), [2048](game2048.md), the
[laser](laser.md), [Xonix](xonix.md), [Junkyard](junkyard.md),
[sea battle](seabattle.md) and [chess](chess.md).

## How to reproduce a release

From a clean Iskra commit with the usual native dependencies, Google Chrome
(or set `CHROME` to Chromium) and Poppler's pdftotext, run
`make distribution PROGRAM=cascade` or another name from `PROGRAMS` in the
[generator](../tools/distribution.py). Each builds the
practice kit too. Copy the directories under `build/distribution/` into the DAC exhibit's
`public/iskra-1256/distribution/` without renaming them.
The new kit replaces the previous edition, which stays in the DAC history.
Each manifest identifies the research revision and hashes the files in its directory.
Chrome can change PDF metadata between renders. Check the hashes of the
published files against their accompanying manifest.

Every page, printed sheet and data file names its [author and year](attribution.md).

The [generator](../tools/distribution.py) reads the shared workload catalog.
It accepts numbered П7 statements followed by a separate СЧЕТ, on 4 KiB or, for the large chess program, 64 KiB.
That kit leaves out the printed sheets and the pulse recording, which would
take hundreds of pages and most of 60 MB.
The source hash identifies the edition. Entry time counts keyboard contacts
through the last ПУСК and excludes modifier changes, checks, repairs and
running the program. Long groups stop early so repeated HEX patterns can
be checked in smaller batches.

The [007-30 contact table](../firmware/keyboard.md#what-the-switch-numbers-mean)
uses execution 1. In quoted text the source encoder uses S33. Substituting
the spacebar S16 for those contacts produced the same program tape.
The guide distinguishes the immediate echo from the stored listing. For
example, the branch to П03 in [Cascade 1.0](../software/cascade-1.0.txt) lists as
П3. Compare characters even if the free count agrees. A changed HEX digit
can keep the same size.

## Verification

For a game such as Xonix, `make xonix-test` compares play with a separate
Python model of the rules, and `make xonix-verify` repeats a short session on
the circuit model. The kits have their own checks.

Run `make distribution-test` without a browser or museum checkout. It
replays the printed key choices, checks repairs against a clean listing
and compares the [firmware-written zones](media.md) with the timed
[П12 recording](p12.md). It checks cold reception under the base, 01 and
02 CRB profiles and compares the base bus and instruction traces on both
CPU models. The 64 KiB chess program runs on one, since the circuit has
no such memory board. The screen digests cover four different screens of each
game, reached by the keys in `PLAYS`. The tape files represent emulator data and connector events.
Neither is audio for a domestic recorder.

## Physical check

The guide draws the 007-30. On a 007-30М1 follow the lower П7 legend of each
divided cap and the [comparison of the two](../firmware/keyboard.md#two-keyboards-in-photographs).
Record the edition, machine revision, installed RAM, keyboard model and execution
and drive suffix. Begin with unused media and an empty machine. Record the
initial free count, then photograph the first discrepancy with its statement
number, key sequence and ЛИСТ output. Try the practice calculation before
committing a long listing to RAM. Preserve the only typed copy until backup
recordings have been made. Prefer loading a write-protected copy into a
second empty machine. Record whether a cold reload reproduces the listing,
the final free count and the expected result. For Cascade check the initial
board, movement, rotation, drop and ОСТАН. Preserve failures alongside
successes. Physical confirmation remains [open](open-questions.md).
