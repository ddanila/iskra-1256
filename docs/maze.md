# A first-person maze on the standard machine

[Лабиринт](../software/maze.txt) builds a random maze and shows it from
inside, on a 4 KiB Искра-1256 with the П7 interpreter, its keyboard and
its display. Find the way out. `ВЫХОД` appears ahead within three steps.

| Key | Action |
|---|---|
| 8 | Step ahead |
| 4, 6 | Turn left or right |
| 5 | Show the map, with `*` for you and `X` for the exit |
| ПУСК | Build a new maze |
| ОСТАН | Leave the game |

## The view

Walls beside you are `#`, `:` or `.` by distance and end in a diagonal.
Walls that face you are `=`, whether ahead or across a side passage.
The view is 42 columns by 15 rows and shows three cells. Row 16 stays
empty because a line feed there would scroll the picture.

A П7 print statement costs about 11 ms before its first character, a slice
2 ms and a character 0.17 ms. A first version drew fourteen narrow strips
and took a second. This one prints each wall in one statement. The
diagonal edges are literals in the program. Only wall segments three
rows high are kept in strings, where the left and right sides share them.
One statement may send at most 255 characters before П7 starts a new line,
which limits the right wall.

Each П7 procedure has room for sixteen labels, М00–М15. A draft used higher
numbers. It ran without an error message but drew both walls of a branch.

## The maze

Seven by seven rooms stand on a grid of 15 by 15 cells, one byte each.
The generator walks to a random unvisited neighbour and marks the new
room with the direction it came from. When it is stuck it follows the
marks back, erasing them, so it needs no stack. The exit is the room
where the walk was deepest. That gives one route between any two rooms
and an exit at the end of the longest one.

The direction comes from A → 7A mod 997. The first value counts keyboard
polls until you press ПУСК. `make maze-bench` compares all 996 mazes. They
differ and need 48 to 96 steps. It also gives these
[nominal times](functional.md#continuous-execution), which nobody has
measured on a real machine:

| Work | Time |
|---|---:|
| A view, median and longest | 460 and 482 ms |
| The map | 563 ms |
| Building a maze | 11.7–12.4 s |

A dot appears for each finished room meanwhile. Keys pressed during any of
this are ignored. At least 337 bytes remain free during play.

## Verification

`make maze-test` compares the screen with separate Python models of the
generator, the view and the map. It walks complete routes, routes that
stop short of the exit and random detours. `make maze-verify` repeats a
short session on the circuit model. `make distribution PROGRAM=maze`
builds the [typing guide and tape files](distribution.md).
