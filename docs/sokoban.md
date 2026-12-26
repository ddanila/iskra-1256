# Sokoban on the standard machine

[Сокобан](../software/sokoban.txt) has four levels for
a 4 KiB Искра-1256 with the П7 interpreter, its keyboard and its display.
Push every box onto a target. The worker cannot pull a box or push two.

| Key | Action |
|---|---|
| 4, 6, 8, 2 | Step left, right, up or down |
| 5 | Take back a step, up to the last 576 |
| 7, 9 | Previous or next level |
| ПУСК | Start the level again, or the next one once solved |
| ОСТАН | Leave the game |

Walls are `##`, boxes `[]`, targets `..`, boxes on a target `**` and the
worker `<>`. The bottom line counts steps and pushes as the DOS game does.
The DOS game also shows the time. A П7 program has no clock to read, so
this one leaves it out.

## The levels

Level 1 agrees cell for cell with two frames of the DOS game in play,
showing level 01 at zero moves. The frames do not identify the release
and are not part of this repository. Levels 2 to 4 come from the screen
files of [XSokoban 3.3c](https://www.cs.cornell.edu/andru/xsokoban.html),
which is in the public domain. Its first level is the same as the DOS one.
No DOS frames of the other three were available to compare. Sokoban is a
1982 design by Hiroyuki Imabayashi for Thinking Rabbit. The П7 program
is new.

Each map cell is a digit. Zero is floor and one a target. A box adds two,
so 2 stands on floor and 3 on a target. Four is a wall. A push is then one
addition and one subtraction, and digits need no shift when typing.
The space outside the walls is blank and is not drawn.

## Memory and time

Each level is a subprogram that fills the map strings, so only the level
in play takes up variables. Going from one to four levels used most of the
spare memory and shortened undo from 960 steps to 576.

Twenty-four strings of 24 bytes hold the steps for undo, one byte each.
They form a ring, so the oldest step is lost when a new one needs its place.
`make sokoban-bench` finds how many more strings fit during play and
times the wait between keyboard polls. It gives 3 strings, 201 ms for
the longest step and 175 ms for the longest undo. Drawing a level
takes 4.4 to 5.5 seconds, during which keys are ignored. These are
[nominal instruction times](functional.md#continuous-execution),
unmeasured on a real machine.

## Verification

`make sokoban-test` plays a complete solution of every level, wrong turns,
undo past the ring's limit, restarts and level changes, then compares the screen with a separate Python
model of the rules. The levels and solutions are in
[sokoban-levels.txt](../tools/sokoban-levels.txt).

The [typing guides](distribution.md) page covers the circuit replay and
tape files.
