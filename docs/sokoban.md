# Sokoban on the standard machine

[Сокобан](../software/sokoban.txt) runs the first level of the DOS game on
a 4 KiB Искра-1256 with the П7 interpreter, its keyboard and its display.
Push every box onto a target. The worker cannot pull a box or push two.

| Key | Action |
|---|---|
| 4, 6, 8, 2 | Step left, right, up or down |
| 5 | Take back a step, up to the last 960 |
| ПУСК | Start the level again |
| ОСТАН | Leave the game |

Walls are `##`, boxes `[]`, targets `..`, boxes on a target `**` and the
worker `<>`. The bottom line counts steps and pushes as the DOS game does.
The DOS game also shows the time. A П7 program has no clock to read, so
this one leaves it out.

## The level

The layout agrees cell for cell with two frames of the DOS game in play,
showing level 01 at zero moves. The frames do not identify the release.
They are not part of this repository. Sokoban is a 1982 design by
Hiroyuki Imabayashi for Thinking Rabbit, whose levels these are. The П7
program is new.

Each map cell is a digit. Zero is floor and one a target. A box adds two,
so 2 stands on floor and 3 on a target. Four is a wall. A push is then one
addition and one subtraction, and digits need no shift when typing.
The space outside the walls is blank and is not drawn.

## Memory and time

Forty strings of 24 bytes hold the steps for undo, one byte each. They
form a ring, so the oldest step is lost when a new one needs its place.
`make sokoban-bench` finds how many more strings fit during play and
times the wait between keyboard polls. It gives 31 strings, 193 ms for
the longest step and 170 ms for the longest undo. Drawing the level
takes 3.9 seconds, during which keys are ignored. These are
[nominal instruction times](functional.md#continuous-execution),
unmeasured on a real machine.

## Verification

`make sokoban-test` plays complete solutions, wrong turns, undo past the
ring's limit and restarts, then compares the screen with a separate Python
model of the rules. `make sokoban-verify` repeats a short session on the
circuit model. `make distribution PROGRAM=sokoban` builds the
[typing guide and tape files](distribution.md).
