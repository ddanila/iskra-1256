# Program cassettes and memory

The functional model defaults to 4 KiB. Choose 4, 8, 16, 32, 48 or
64 with `ISKRA_RAM_KIB` before power-on. Д15 test 07 detects each size
with the same firmware. The hardware-level model still represents the
local board. No additional board wiring has been inferred.

For the drive, waveforms and timed transport see the
[005-33 study](cassette.md). For original programs see the
[recovered П7 cassette](../captures/cassettes/recovered/). Its
relationship to the forum links below is unknown.

For a timed 015-11 source and a stock receiver, see the [analog loading benchmark](analog-loader.md).

## Replaying a cassette

DAC's **Memory & cassette** section loads a local .tap file on a cold
start. Enter RUN after the colon. For the island demo, type 123 at the
question mark. The museum also replays the listing from the keyboard.
Saving at an empty colon prompt writes the program in RAM to a fresh
image. Keep downloaded files before cold starting again.

From the repository root, with a new output filename on each run:

```sh
make functional
ISKRA_RAM_KIB=64 make play PROGRAM=factory-07
(sed '/^СЧЕТ$/,$d' software/treasure-island.txt; echo 'ВЫВОДП(,)') |
  ISKRA_TAPE_OUT=build/demo.tap python3 tools/console.py
printf 'ВВОДП(,)\nСЧЕТ\n123\n@06060202\n' |
  ISKRA_TAPE_IN=build/demo.tap python3 tools/console.py
```

The native terminal mounts device 8/136 when either tape variable is
set. The browser starts with a blank cassette. F04(2) rewinds. F04(1)
moves to the end of recorded zones. The model accepts at most 1 MiB,
an implementation limit. An image is the uncompressed sequence of
256-byte zones, with no host header. The firmware writes the file
structure including 01, 1F, 17 and 1C markers. A closing zone can
contain data. The importer relies on firmware parsing. Only use
reviewed input. The tests cover sequential whole programs and a string
variable. Numeric ВЫВОД А still hits the 22F1 guard.
[Named searches and damage tests](literature-deep.md#cassette-grammar)
cover forward lookup, duplicates, append, rewind and partial loads.
Physical positioning, arbitrary skipping, drive faults and factory media
need further checks.

## Store and reload a string

Use a blank virtual cassette and 4 KiB of RAM. This is session
`p7-string-rewind`, also in the [media regression](../tests/test_media.py).

```text
"TEST"=>СА01
ВЫВОДА(,СА01,1)
F04(2)
ВВОДА(,СА02,1)
ПЕЧАТЬ(СА02,)
```

The native run retires 472,953 instructions. The circuit comparison
matches the display, checkpoints, final RAM and both 256-byte zones.
This replay revealed instructions previously marked as data. At $1F70 the
selector 2 reads $1F74 and enters $1F75. The reconstructed calls at
$20E4 and $20DE reach $3677 and $3600. See the [copy loop](../firmware/reading-paths.md#follow-a-cassette-field-in-both-directions).
The string tag $2F bypasses the numeric path at $3610. This example
cannot establish the bytes taken by numeric input or the behavior of
a physical cassette drive.

## Evidence and limits

[Programming manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§§2.4, 3.3, 5.12 and 6.1.11 describe the transport, language and file
format. The ROM dispatch table at 1550 orders А, П and М by direction.
Experimental calls at 20DE, 20E0, 20E4 and 20E6 enter the surviving
routines at 3600, 3F00, 3677 and 3F7E. Device selection, parsing and
compilation stay in the ROM. Bus commands 8/9 start and continue a write.
C primes reading and D requests bytes. Status polling at 32BF and 33B7
informs the instantaneous replies. These replies need physical comparison.

The [curator’s post](https://phantom.sannata.org/viewtopic.php?p=679711#p679711)
and [Sinus’s reply](https://phantom.sannata.org/viewtopic.php?p=680486#p680486)
identify a cassette found inside the machine. Both the
[individual link](https://cloud.mail.ru/public/A4MN/hXwEf3rMg) and
[collection](https://cloud.mail.ru/public/YzAg/5q6TW7yyq) returned HTTP 404
and the public folder API reported not_exists. Sinus described one
channel. The [processor manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3)
§8.6 describes two tracks and four recording positions. A mono capture
alone cannot identify the original format. Seek the unprocessed recording
of both sides with channel separation. The [drive manual](cassette.md)
identifies the base variant as CRB.
Preserve the audio independently and validate recovered zones against
the file markers and a ROM load before cataloguing their contents.

[Sinus’s archive](https://yadi.sk/d/lyMwL58zuExSD) has two WAV examples
identified as FRMJ in its January 2026 inventory. The two ZIPs named
for mig_25 contain no WAV or FLAC recording. The November 2023 batch
concerns different Д3-28 cassettes. Neither original Mail.ru URL returned
a snapshot through the Wayback availability API. The best leads for
the June 2022 recording are mig_25 via the [museum](https://retro-computer.ru/index.html)
and Sinus via the forum. The [Д3-28 archive](https://d3-28.ru/kassety-s-programmami-d3-28/)
takes requests for unpublished audio, but its possession of this cassette
is unconfirmed.

The generated island.tap is a modern firmware recording of the supplied
magazine listing. It has no connection to that physical cassette.

## Text printer

Section 5.10.5 of the programming manual selects device 12 for paper.
Set `ISKRA_PRINTER=build/paper.bin` before `make play` to capture a new
file of raw print bytes. DAC attaches the printer automatically. For example,
enter these three lines in the draft editor.

```
СЕЛЕКТ(3,12,136)
ПЕЧАТЬ("ABC",)
СЕЛЕКТ(3,5,64)
```

The ROM handles column positions and width. A ready reply to command 4
and byte transfers on commands 8, 9 and A are sufficient for this text
path. The browser ignores carriage returns and keeps line feeds. Paper
sensors, graphics, overstrikes and mechanical timing are unverified.
The 64 KiB browser configuration increases the per-contact instruction
limit to 600 million to allow the mooring calculation to finish.
