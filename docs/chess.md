# Chess on the Iskra-1256

There are three new chess programs. Two run in the П7 interpreter:
[Шахматы](../software/chess.txt) on a machine expanded to 64 KiB, and
[a small version](../software/chess4.txt) in the standard 4 KiB. The third is
[in machine code](#chess-in-machine-code). Its ROM replaces П7 in a standard
4 KiB machine. We know of no earlier chess program for the Iskra.

At the menu, 1 plays White and 2 plays Black. The complete programs then ask
for a [level](#choose-a-level). After that:

| Key | П7, 64 KiB | Own ROM, 4 KiB | П7, 4 KiB |
|---|---|---|---|
| Arrow keys ← ↑ ↓ → | Move the `[ ]` cursor | The same | |
| ПУСК | Pick up the piece in the cursor, then put it down | The same. While the machine thinks, make it move at once | New game |
| Letters A–H, digits 1–8 | Type a move: `E2E4` or `5254` | The same | Type a move: `5254` |
| 0 | Cancel a move that you have begun, or take the last one back | The same, up to four moves in a row | Take the last move back |
| 9 | Change sides. The machine moves for the side you leave | The same | The same |
| СБРОС | New game | New game | |
| ОСТАН | Leave the program | While the machine thinks, make it move at once | Leave the program |

A piece that you have picked up blinks in the П7 program. Pick it again to put it back, or pick
another of your pieces instead. The cursor waits on the square that the
machine has just moved to, and `+` marks the square that it left. The letters
need no shift: А, В, С, Е and Н look like A, B, C, E and H, while D, F and G
share the keys of Д, Ф and Г.

In digits, a move is the file and rank of each square, so `5254` is e2–e4.
Castle by moving the king two squares. ПУСК also chooses the queen when a pawn
reaches the last rank of a complete program. Your side is always at the bottom,
and `*` marks a black piece. The letters are П pawn, К knight, С bishop,
Л rook, Ф queen and КР king.

| | П7, 64 KiB | Own ROM, 4 KiB | П7, 4 KiB |
|---|---|---|---|
| Check, mate, stalemate, en passant | Yes | Yes | Yes |
| Castling | Yes | Yes | No |
| Promotion | Any piece | Any piece | Queen only |
| Draws by repetition, 50 moves or bare kings | Announced | Announced | You must notice them |
| Refused move | НЕЛЬЗЯ and a bell | НЕЛЬЗЯ and a bell | The question mark returns |
| Openings | 36 lines and a tree of replies | [A tree of replies](#a-book-in-one-byte-a-move) | None |

Castling would need about 800 bytes in П7, and the small program leaves about 40.

## Choose a level

The rating and the waits stand beside each level on the screen of the Iskra.

| Program | Key and level | Rating | Typical wait | Nine in ten under | Longest seen |
|---|---|---:|---:|---:|---:|
| Own ROM | 1 | 1350 | 3 s | 3 s | 10 s |
| Own ROM | 2 | 1525 | 10 s | 13 s | 29 s |
| Own ROM | 3 | 1625 | 26 s | 34 s | 1 min 4 s |
| Own ROM | 4 | 1725 | 1 min 53 s | 2 min 20 s | 3 min 59 s |
| П7, 64 KiB | 1 Quick, БЫСТРО | 1250 | 32 s | 1 min 28 s | 3 min 3 s |
| П7, 64 KiB | 2 Strong, СИЛЬНО | 1350 | 1 min 40 s | 2 min 47 s | 4 min 54 s |
| П7, 64 KiB | 3 Deep, ГЛУБОКО | 1425 | 2 min 11 s | 6 min 28 s | 8 min 49 s |
| П7, 4 KiB | | 850 | 54 s | 1 min 55 s | 3 min 35 s |

The rating is an estimate on the scale of chess engines, for games from the
usual start with the opening book. The small П7 program has none. The rating is good to about 65 points either way.
The waits are [nominal](functional.md#continuous-execution) times of the
original machine, from the same games. Nobody has measured them on a real one.
Moves from the book take about 7 seconds in П7 and an instant in machine code.
They are left out. A viewer that runs
faster than the Iskra shortens every wait.

In П7, Quick suits a game in one sitting. Strong needs a minute or two for almost
every move. Deep usually takes little longer, because it often confirms its
first choice at once. But one move in ten holds it for more than six minutes.

## How strong they are

The listings themselves played these games on the emulator, through their
keys and screens. The rival is Stockfish 19 held to its lowest rating, 1320,
with 30 ms for a move. Most games begin after six random half-moves, so that no
two are alike, and each opening is played with both colours. The brackets hold two
standard errors.

| Program | Rival | Games | Won, drawn, lost | Difference |
|---|---|---:|---|---:|
| 64 KiB deep | Stockfish 1320 | 120 | 67, 5, 48 | +55 [−6, +121] |
| 64 KiB deep, normal start with its book | Stockfish 1320 | 120 | 77, 2, 41 | +108 [+45, +178] |
| 64 KiB strong | Stockfish 1320 | 120 | 56, 1, 63 | −20 [−85, +43] |
| 64 KiB strong, normal start with its book | Stockfish 1320 | 120 | 63, 6, 51 | +35 [−27, +99] |
| 64 KiB quick | Stockfish 1320 | 120 | 34, 5, 81 | −144 [−218, −81] |
| 64 KiB quick, normal start with its book | Stockfish 1320 | 120 | 48, 2, 70 | −64 [−131, −2] |
| 64 KiB quick | 64 KiB strong | 60 | 9, 20, 31 | −134 [−217, −63] |
| 4 KiB | Stockfish 1320 | 120 | 8, 1, 111 | −447 [−638, −351] |
| 4 KiB | 64 KiB quick | 80 | 3, 11, 66 | −370 [−507, −286] |
| ROM, level 1 | Stockfish 1320 | 120 | 55, 6, 59 | −12 [−74, +51] |
| ROM, level 1, normal start with its book | Stockfish 1320 | 120 | 60, 15, 45 | +44 [−15, +105] |
| ROM, level 2 | Stockfish 1500 | 120 | 56, 5, 59 | −9 [−72, +54] |
| ROM, level 2, normal start with its book | Stockfish 1500 | 120 | 65, 4, 51 | +41 [−21, +106] |
| ROM, level 3 | Stockfish 1500 | 120 | 70, 5, 45 | +73 [+12, +140] |
| ROM, level 3, normal start with its book | Stockfish 1500 | 120 | 75, 3, 42 | +98 [+36, +168] |
| ROM, level 4 | Stockfish 1700 | 120 | 60, 3, 57 | +9 [−54, +72] |
| ROM, level 4, normal start with its book | Stockfish 1700 | 120 | 61, 2, 57 | +12 [−52, +76] |

**With its book the deep П7 level is near 1425, the strong level near 1350 and
the quick level near 1250. The 4 KiB П7 program is near 850. Machine code
reaches 1350 in three seconds, 1525 in ten and 1725 in two minutes.** This is the scale
of chess engines. It does not translate into a FIDE rating, and nobody has rated these programs against people. The
figure for the small program is an extrapolation from few wins.

The [copy in C](#a-search-in-machine-code) of the ROM's search can play more
games. Without the book, 800 games each put level 1 at 1313, level 2 at 1520 and
level 3 at 1606, to within 24 points.

### Against a ZX Spectrum

Shatranj 1.6 is one of the strongest programs for the ZX Spectrum. Its own
Z80 code played these games in an emulator that counts the cycles of the 3.5
MHz processor, at its slowest level and without a book. It thought for 9
seconds a move on average.

| ROM level, with [PeSTO's values](#values-fitted-to-its-own-games) | Won, drawn, lost | Difference |
|---|---|---:|
| 2, about 10 s a move | 2, 1, 77 | −597 [−920, −455] |
| 4, about 2 min a move | 7, 5, 48 | −290 [−445, −196] |

Its author reports 77% against Quirkafleeg 2.9 for the 48K Spectrum and 55%
[against Stockfish 2100](https://github.com/IgnacioMonge/shatranj/blob/main/docs/engine.md).
So both are far ahead at equal time. Speed explains only a part. Shatranj
counts about 280 positions a second and the Iskra 119. But levels 2 and 3 above
show that 2.8 times the positions are worth about 85 points here. The rest
must come from the search and the evaluation, which the
[plan](../PLAN.md#chess-in-machine-code) takes up.

## How the large program thinks

The quick level looks at each of its moves and then at captures alone. The
strong level then adds every reply. Both stop taking up new moves once 100
positions have been expanded. Captures stop after four half-moves. A capture
that loses material on the next move is skipped.

The deep level also begins with the quick look. It then goes straight to the
favourite and tries every reply and every answer to it. If the favourite is
worth at least as much as it seemed, the machine plays it. Only otherwise does it look at the
other moves as deeply. After 295 positions it stops and plays the best move
found so far.

A copy of the search written in C tried other plans against the same rival.
Doing the strong level's step in between, or looking deeply at a short list of
moves, was no stronger for its time. Thinking during your turn would help
little, because the program foresees only a quarter of the moves. Values that
follow the position, for passed pawns or open files, gained about ten points
on the two faster levels. That is within the error, so they were left out.

Each square has a value for each piece at three stages of the game. The
values come from [PeSTO](https://www.chessprogramming.org/PeSTO%27s_Evaluation_Function)
by Ronald Friederich, scaled so that a piece on a square fits in one byte.
A move then changes the total by one lookup for each square it touches.

Three things made it fast enough for an interpreter that takes 2 ms to add.

- **Two boards in one array.** Black's view is stored beside White's, turned by
  180°. A square s in one is 289 − s in the other. One set of routines plays
  both sides, and one cell tells an own piece, an enemy, a gap and the edge.
- **A threshold.** A move is stored only if its gain could still matter. Most
  captures late in the search never reach the list.
- **A routine for each direction.** Unrolling the rays of the bishop, rook and
  queen costs memory that this machine has, and saves a call at each step.

Trying the reply that refuted the last move first is a common trick. Here it
made the search 4 to 8% slower, since the best capture is already first.

A bare king is hunted with other tables. They reward driving it to a corner
and bringing the own king close, and the search always looks two moves ahead.

## The opening book

Two books take most of the memory. The first holds 36 well-known lines of ten
half-moves, and the machine picks one at random. Real opponents soon leave
them. The second book is a tree that starts wherever those lines end. It holds
one reply to each of the likeliest moves. [The builder](../tools/chess_book.py)
takes the replies from Stockfish and expands the likeliest positions first.

An entry is five bytes: three from a hash of the digits typed so far and two for the
squares. Another hash picks one of 26 routines. That routine writes its entries
into strings that the search will need later, so the book is held only once.
A reply from the book takes about 7 seconds.

In a copy of the search written in C, 300 games from the normal start for each
row gave these differences from Stockfish at 1320. The brackets hold two
standard errors.

| Openings, strong level | Difference |
|---|---:|
| No book | −100 [−143, −60] |
| 36 lines | −20 [−60, +20] |
| 36 lines and a tree of 3311 replies | +5 [−35, +44] |
| A perfect move for the first six turns | +81 [+42, +123] |

The short lines clearly help. The step from them to the tree is within the
error. The last row shows what a much larger book could reach.

## How the small program thinks

It tries every legal move and subtracts the best capture that the enemy then
has. If the captured piece was defended, the capturer is counted as lost. The
best candidates are also checked for mate and stalemate. One routine finds
the moves for all of this and calls a different visitor each time. The board
is a string of 120 characters with a border two rows deep, because a knight
can jump over one.

## Mistakes worth knowing

- The keyboard drops a key pressed while the program draws. At four presses a
  second the cursor lost a quarter of them. The program now asks for the next
  key as soon as it has read one, and the keyboard holds it during the drawing.
- The editor accepts П0, but СЧЕТ then stops with error 17. Routines are
  numbered from 1.
- `(А05-(А05/А03)INT*А03)` with four-byte numbers fails for 2859 and 22. The
  quotient 129.95 is kept to four digits as 130. The opening book then waited
  for line 0 and never moved. The count is now kept below 97.
- The program once remembered positions for only 53 half-moves after a capture
  or a pawn move. In a long ending it then missed a threefold repetition. It
  now keeps all 100 that the 50-move rule needs.
- When every move loses to mate, the deep search rejects them all. The program
  must then keep the favourite from the quick look. An early version played
  the last move that it had tried, and that move was illegal.
- П7 names the numbers А00 to А31 only. The editor refuses a line with А34, so
  the first deep level ran without its limit.
- The square a1 has index 21 in the small program, and a knight there looks at
  index 0. That is error 34 and not a border.
- After a pawn's double step the right to take en passant belongs to one side.
  Looking ahead, the small program briefly gave it to both.
- П7 drops a line with a label above М15 and continues. Compare the free count
  or list the program after typing it.

## Chess in machine code

This program is written in [FAST](fast.md) for a ROM of its own. All of it,
with the book, takes 16 KiB. It runs in the 4 KiB of a standard machine.

### Moves in machine code

The [move generator in FAST](../examples/fast/chess/moves.fast) is the first
part of a chess program for a replacement ROM. It knows every rule of
movement, including castling, en passant and all four promotions. The
[search](#a-search-in-machine-code) chooses among them, and the
[game](../examples/fast/chess/game.fast) adds the screen, the keys, the levels
and the book. A harness can also load a position:

```sh
python3 -m tools.chess_fast
```

The command counts every line of play to a fixed depth from positions known
to expose faults, and compares each total with python-chess. It then checks
the move count in 200 positions from random games. On the nominal clock the
program makes, checks and takes back 740 to 1110 moves a second, depending on
the position. At about 35 moves a position, that is some 27 positions a second
with all their moves.

The code takes about 2 KB of the 16 KiB ROM. It uses six of the sixteen
256-byte pages of a 4 KiB machine, besides the variables in the first. Three
choices suit this processor:

- The board has a border, so a step off the edge reads as a blocked square
  and needs no separate test.
- The processor can test a bit against a constant but not against a
  variable. Adding a number that depends on the side to play moves the color
  of the enemy into one fixed bit.
- A page gives the direction between any two squares. After a quiet move only
  a line from the king through the square just left can have opened, so most
  moves need one lookup to prove that the king is safe.

Add `--fen`, `--depth` and `--profile` to see which source lines take the time
in one position.

### A search in machine code

The [search in FAST](../examples/fast/chess/search.fast) judges a position by
the men, their squares and [the files](#values-fitted-to-its-own-games). It deepens one half-move at a
time, follows captures to the end, looks one half-move further after a check,
remembers 128 positions and tries two earlier refutations first.

It visits about 119 positions a second. The deep level above expands about two
a second. The Iskra has no clock that a program can read, so the search stops
after a number of positions, and the times below follow from the average speed.

The [levels](#choose-a-level) stop after 256, 1280, 3584 and 14336 positions.
The last three do not begin to look a half-move deeper after about 60% of them.

A [copy in C](../cosim/chess_search.c) chooses the same move, with the same
value, after the same number of positions. It plays far faster, so new ideas
are tried there first. Its matches give both sides the same time,
estimated from the work done by a model fitted to the FAST program. The first command checks the FAST program against
the copy, the others play the copy.

```sh
python3 -m tools.chess_search agree 40
python3 -m tools.chess_search rate 100 10 --level 1500
python3 -m tools.chess_search match 2000 10 killer=0 vs killer=1
```

The search has no recursion, which FAST rejects. It keeps each half-move in
three pages and goes up and down through them. With the tables, the move lists
and the remembered positions it fills all sixteen pages of a 4 KiB machine. It
takes about 9 KB of ROM. The game keeps its moves to take back in cells that
the board and the list of pieces leave unused.

The copy also tried ideas that the search leaves out. Each row is at least 800 games
at equal time, with two standard errors.

| Change | At 10 s a move | At 1 min |
|---|---:|---:|
| No further look after a check, `extend=0` | −62 ± 12 | −57 ± 23 |
| No earlier refutations, `killer=0` | −8 ± 12 | −6 ± 23 |
| A shallower look at late moves, `reduce=1` | −8 ± 12 | −32 ± 23 |
| Passing a turn, `null=1` | +4 ± 12 | 0 ± 23 |
| Skipping hopeless quiet moves, `futile=1 near=15 far=30` | +2 ± 12 | −4 ± 23 |

Compared at an equal number of positions, the last of these gained 32 points.
The positions that it leaves out are the cheap ones, so equal time takes that back.
More remembered positions did not help either. With a 16-bit key, 1024 of
them lost 43 points to false matches.

Every value of a man must fit a byte. With a scale that let a queen on a good
square wrap to zero, the search was more than 200 points weaker, and it still
played sensible chess.

### Values fitted to its own games

The first version used PeSTO's values, like the П7 programs. Now
[a tool](../tools/chess_tune.py) fits them to this search. The C copy plays
itself and gives out some of the quiet positions at the ends of its lines.
Stockfish judges some 390,000 of them, and the fit moves each value toward
what those judgments suggest. PeSTO was already close. Values that were free to
follow the sample lost to it, and only a strong pull back to PeSTO made better
ones.

```sh
python3 -m tools.chess_tune label 18000
python3 -m tools.chess_tune fit
CHESS_VALUES=build/chess/values.txt python3 -m tools.chess_search match 2000 10 vs values=0
```

A value for each square cannot see pawns on other squares. Before each move the
program therefore adds two things to its tables. A rook gains on a file where a
side has no pawn, and a passed pawn gains by how far it has come. Both colors
read one table, so the gain belongs to the file. This costs 350 bytes of ROM and
no measurable time in the search, because it is done once a move.

| Thinking time, as on level | Games | Gain from both |
|---|---:|---:|
| 1 | 8000 | +35 [+28, +42] |
| 2 | 4000 | +32 [+21, +42] |
| 3 | 1600 | +37 [+21, +54] |
| 4 | 600 | +21 [−5, +47] |

These games are between copies of the program, from fresh openings that played
no part in the choice. Against Stockfish 1500 at ten seconds a move, 800 games
each gave +2 [−22, +26] before and +29 [+5, +53] after. Three more pairs of
800 games, at the first three levels, gained 32, 4 and 16. The gain against another program
is thus nearer 20 points. Judging pawns, rooks and
the pair of bishops afresh in every position, at no charge for the time, would
have gained about 15 points more (`shape=15`). On the Iskra it would not be free.

### A book in one byte a move

The П7 book spends five bytes on a reply. The ROM has some 2000 bytes left for
its book, so a move there is only its place in the list that the move
generator makes. Two more bits of the byte tell whether answers follow and
whether the list goes on. The tree has one reply to each likely move, which
comes to two bytes for each position. The program keeps its place in the tree
of each colour, so a move costs one step instead of a search. Taking back a
move restores the place too.

[The builder](../tools/chess_openings.py) takes the replies from Stockfish and
expands the likeliest positions first. After a change of the move generator,
encode the book again: `python3 -m tools.chess_openings 2040 --saved`.

### Faults found by playing

- A king seemed to give check from a knight's step away. The table of
  directions holds that step too, and only whole games led to such a position.
  Counting moves from the test positions had not.
- The program once announced a draw by repetition in a position that was new. It
  knew positions by 16 bits, and a long ending offers dozens to confuse. Two of
  240 rated games ended so. The game now keeps a third byte for each position, in cells
  between the tables of values.
- The first book answered some moves with nonsense. Its encoder had numbered
  them in a list that began above the moves of an earlier search. A move by
  number is only safe if both sides build the list from the same state.

## Verification

`make chess-test` plays complete games with
[python-chess](https://python-chess.readthedocs.io/) as the referee. It
presses the keys and reads the screen, so it checks the whole board after
every move, each move of the machine and the result announced. It enters moves
with digits, letters and the cursor in turn. A list of
special positions covers castling, en passant, promotion, pins, mate and
stalemate, each with moves that must be refused. Other games stay in the
opening book for as long as it has a reply, and compare each one. Positions
where every move loses and draws late in the 50-move count have their own
checks.

`make chess-rate RATE="strong sf1320 60"` repeats one row of the rating. It
needs Stockfish. `make chess-verify` replays a short game of the 4 KiB
П7 program and of the ROM on the [circuit model](circuit-boot.md). The circuit has no 64 KiB
memory board, so the large П7 program has run only on the fast model.

The [typing guides](distribution.md) page covers the tape files.
