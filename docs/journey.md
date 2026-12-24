# Night Journey

Open [Night Journey in DAC](https://ddanila.github.io/dac/iskra-1256.html#journey),
click **Load Night Journey** and press **ПУСК**. A steam train, a sailboat
and a balloon cross the screen and turn back. **ОСТАН** returns to the prompt.

The browser enters the [player](../software/journey.txt) from the keyboard
and mounts an eight-zone data cassette. Stock П7 reads the artwork once on
startup. You can leave the loop running without further tape access.
The browser uses the fast cassette interface.

## How it fits in 4 KiB

Each scene uses eight 80-character strips. The [recorder](../tools/video_journey.py)
enters the strips into 24 string variables and asks П7 to save them as an array
named ИК. The 1,920 characters occupy 2,048 bytes on tape with framing.
This is a data tape. Loading it with ВВОДП would ask for a program.

The player calls ВВОДА, selects the 32 × 8 display and moves a 32-character
window along each strip with STR. The middle five rows move one way while
the sky and ground move the other way. The window advances by one cell
per frame and reverses at the ends. Each pass through the three scenes
uses 78,048 display writes, including cursor commands.

| Measurement | Result |
| --- | ---: |
| Modeled П12 read, first to last bus command | 12.25 s |
| One complete loop, first home command to next loop | 26.53 s |
| Mean rate across 288 frames | 10.85 fps |
| Longest frame interval | 94.05 ms |

The nominal emulator timings exclude keyboard entry. The timed tape read
and the loop were measured separately. No physical machine was involved.
The [earlier video experiment](video.md) measured the cost of streaming
individual frames. This player trades freedom of motion for storage by
reusing the same scenery in every frame of a scene.

## Reproduce

Run `make journey-demo` from the repository root for a terminal preview.
The following commands also work without a DAC checkout.

- `make journey-test` records a fresh tape through П7, mounts it on a cold
  machine and compares every display write with the expected windows.
  It checks the loop boundary and the slowest frame.
- `make journey-verify` also records and reloads the array through the
  [modeled tape connector](p12.md). It checks pulse framing, recovered
  bytes and both CPU traces through ОСТАН in the second loop.
- `make check-journey-browser` runs the committed listing with the same tape
  in WebAssembly and checks the screen, CPU progress and tape position.

Find the recording commands in `build/video/journey/record.txt`, the medium
in `journey.tap` and the measurements in `timing.json` or `verified.json`
in the same directory. To change the artwork, edit the three groups of
eight rows in `ART`. Dots become Ж and spaces stay blank. Keep each row
within 80 characters. Run the tests again to regenerate the tape.

Saving the listing with ВЫВОДП reaches an unresolved П7 instruction at
$23DF in the current reconstruction. The [open question](open-questions.md)
is E28. The verified recording uses ВЫВОДА for the artwork.
