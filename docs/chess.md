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
| Own ROM | 1 | 1350 | 3 s | 4 s | 6 s |
| Own ROM | 2 | 1600 | 11 s | 12 s | 19 s |
| Own ROM | 3 | 1700 | 28 s | 36 s | 53 s |
| Own ROM | 4 | 1875 | 1 min 57 s | 2 min 25 s | 3 min 33 s |
| П7, 64 KiB | 1 Quick, БЫСТРО | 1250 | 32 s | 1 min 28 s | 3 min 3 s |
| П7, 64 KiB | 2 Strong, СИЛЬНО | 1350 | 1 min 40 s | 2 min 47 s | 4 min 54 s |
| П7, 64 KiB | 3 Deep, ГЛУБОКО | 1425 | 2 min 11 s | 6 min 28 s | 8 min 49 s |
| П7, 4 KiB | | 850 | 54 s | 1 min 55 s | 3 min 35 s |

The rating is an estimate on the scale of chess engines, for games from the
usual start with the opening book. The small П7 program has none. It is good to about
65 points either way for П7 and 40 for the ROM.
The waits are [nominal](functional.md#continuous-execution) times of the
original machine, from games of the listings and the ROM. Nobody has measured them on a real one.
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

The [copy in C](#a-search-in-machine-code) chooses the same moves as the ROM and
plays far faster, so it played the games that rate the ROM. Its replies at the
start come from the book in the ROM.

| Program | Rival | Games | Won, drawn, lost | Difference |
|---|---|---:|---|---:|
| ROM, level 1 | Stockfish 1320 | 400 | 192, 14, 194 | −2 [−36, +32] |
| ROM, level 1, normal start with its book | Stockfish 1320 | 400 | 208, 23, 169 | +34 [0, +68] |
| ROM, level 2, normal start with its book | Stockfish 1600 | 500 | 228, 28, 244 | −11 [−41, +19] |
| ROM, level 3 | Stockfish 1700 | 400 | 210, 16, 174 | +31 [−3, +66] |
| ROM, level 3, normal start with its book | Stockfish 1700 | 500 | 255, 16, 229 | +18 [−12, +49] |
| ROM, level 4 | Stockfish 1800 | 300 | 161, 8, 131 | +35 [−5, +75] |
| ROM, level 4, normal start with its book | Stockfish 1800 | 400 | 224, 25, 151 | +64 [+30, +99] |
| ROM, level 4, normal start with its book | Stockfish 1900 | 400 | 184, 31, 185 | −1 [−34, +33] |

```sh
python3 -m tools.chess_search rate 150 0 nodes=14336 --level 1800 --book
python3 -m tools.chess_games rate rom4 copy4 4
```

The second command lets the ROM play whole games on its own screen and stops if one
of its moves differs from the copy.

**With its book the deep П7 level is near 1425, the strong level near 1350 and
the quick level near 1250. The 4 KiB П7 program is near 850. Machine code
reaches 1350 in three seconds, 1600 in eleven and 1875 in two minutes.** This is the scale
of chess engines. It does not translate into a FIDE rating, and nobody has rated these programs against people. The
figure for the small program is an extrapolation from few wins.

### Against a ZX Spectrum

Shatranj 1.6 is one of the strongest programs for the ZX Spectrum. Its own
Z80 code played these games in an emulator that counts the cycles of the 3.5
MHz processor, at its slowest level and without a book. It thought for 9
seconds a move on average.

| ROM level | Won, drawn, lost | Difference |
|---|---|---:|
| 2, about 11 s a move | 8, 6, 186 | −494 [−635, −413] |
| 4, about 2 min a move | 41, 17, 142 | −193 [−252, −143] |

Its author reports 77% against Quirkafleeg 2.9 for the 48K Spectrum and 55%
[against Stockfish 2100](https://github.com/IgnacioMonge/shatranj/blob/main/docs/engine.md).
So both are far ahead at equal time. Speed explains only a part. Shatranj
counts about 280 positions a second and the Iskra about 120. But levels 2 and 3
above show that 2.8 times the positions are worth about 100 points here. The rest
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

The code takes about 2 KB of the 16 KiB ROM. It uses five of the sixteen
256-byte pages of a 4 KiB machine, besides the variables in the first. Three
choices suit this processor:

- The board has a border, so a step off the edge reads as a blocked square
  and needs no separate test.
- The processor can test a bit against a constant but not against a
  variable. Adding a number that depends on the side to play moves the color
  of the enemy into one fixed bit.
- A table gives the direction between any two squares. After a quiet move only
  a line from the king through the square just left can have opened, so most
  moves need one lookup to prove that the king is safe.

Add `--fen`, `--depth` and `--profile` to see which source lines take the time
in one position.

### A search in machine code

The [search in FAST](../examples/fast/chess/search.fast) judges a position by
the men, their squares and [how these lie to pawns and kings](#values-fitted-to-its-own-games). It deepens one half-move at a
time, follows captures to the end, looks one half-move further after a check,
remembers 128 positions and tries two earlier refutations first.

It prepares its values for 0.9 seconds and then visits about 120 positions a second. The deep level above expands about two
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
takes about 10 KB of ROM. A line may be 16 half-moves long, which the longest
searches seldom reach. A limit of 24 was no stronger. The other half of two of the pages
then holds the [checks](#faults-found-by-playing) that tell positions apart. The game keeps
its moves to take back in cells that the board and the list of pieces leave unused.

The copy also tried ideas that the search leaves out. Each row is at least 800 games
at equal time, with two standard errors.

| Change | At 10 s a move | At 1 min |
|---|---:|---:|
| No further look after a check, `extend=0` | −74 ± 12 | −59 ± 23 |
| No earlier refutations, `killer=0` | −8 ± 12 | −19 ± 23 |
| Losing captures before quiet moves, `sink=0` | −12 ± 12 | −37 ± 23 |
| A shallower look at late moves, `reduce=1` | +1 ± 12 | −37 ± 23 |
| Passing a turn, `null=1` | 0 ± 12 | −8 ± 23 |
| Skipping hopeless quiet moves, `futile=1 near=20 far=40` | −1 ± 12 | +22 ± 23 |

The last three look up to 0.4 half-moves deeper in a minute. The last one gained only
7 ± 19 points in 1200 games at two minutes. With a slightly earlier version, a narrow
window around the last value gained 4 to 12 points, too few to be sure
of. Stopping early when the best move stays the same gained none.
Holding 256 positions instead of 128 gave +3 ± 17, and 64 gave −12 ± 17.

Every value of a man must fit a byte. With a scale that let a queen on a good
square wrap to zero, the search was more than 200 points weaker, and it still
played sensible chess.

### The order of moves

A search saves most when the move that refutes a position comes first. Counting
showed where this one lost time. The first move refuted in 81% of cases. In
most of the others an earlier refutation had waited behind captures that lose
material, such as a queen that takes a defended pawn. Quiet moves in a poor order
were only a tenth of them.

When the turn of a capture comes, the search now asks whether a knight or more takes
a lesser man on a defended square. If so, the capture goes back behind the good
quiet moves. The first move then refutes in 94%. The question takes 1.8 ms,
and asking only then keeps it rare. Against the version without it, at an equal number
of positions, the gain grows with depth:

| Positions, as on level | Games | Gain |
|---|---:|---:|
| 1 | 4000 | −4 [−14, +7] |
| 2 | 3000 | +6 [−6, +18] |
| 3 | 2400 | +22 [+9, +35] |
| 4 | 1000 | +92 [+71, +113] |

At an equal two minutes it is +71 [+48, +95]. Leaving such captures out altogether after the last
full half-move lost 35 points at ten seconds and 44 at a minute, because some of them are sound. Preferring
quiet moves that refuted other positions, that leave a square attacked by a pawn or that
avoid one gained nothing.

### Values fitted to its own games

A plain table gives a knight on e5 the same value whether pawns defend it or
attack it. Judging that in every position is slow. This program
does it once, before each search. It adds to every square what a man there gains
or loses by its distance from each pawn and king on the board, and what a passed
pawn gains by its row and by the distance of both kings. The search then
only looks up the sum, as with a plain table. Pawns that move during the search still
count where they stood. The idea is that of
[Shatranj](https://github.com/IgnacioMonge/shatranj); the code and numbers here
are new.

The weights take 312 bytes. A block of 26 serves one kind of man near one kind of pawn or
king: seven by rows apart, four by files apart and 15 for the nearest squares.
A byte holds two weights of four bits, for the early and the late game. Of 24 possible
blocks the program has 12. The most useful tell pawns, bishops and rooks where
the pawns are. Leaving out the enemy king hardly made the fit worse. The tables of squares hold files a to d and mirror the rest.

[A tool](../tools/chess_tune.py) fits all of this. The C copy plays itself
and gives out quiet positions from the ends of its lines, each with the position
from which that search began. Stockfish judges some 860,000 of them. The fit
starts from PeSTO.

```sh
python3 -m tools.chess_tune label
cp build/chess/search build/chess/before
python3 -m tools.chess_tune fit
python3 -m tools.chess_search duel 1500 10 build/chess/before
```

The last command plays the result against the copy as it was before the fit. The version before
this had a value for each square, also fitted, with
bonuses for passed pawns and for rooks on open files. Against it, after the same number of
positions and from fresh openings, the first with distances gained:

| Positions, as on level | Games | Gain |
|---|---:|---:|
| 1 | 4000 | +2 [−9, +13] |
| 2 | 3000 | +52 [+40, +64] |
| 3 | 1600 | +54 [+38, +71] |
| 4 | 600 | +53 [+26, +80] |

Level 1 takes 2.9 seconds instead of 2.3 for the preparation and is no
stronger. At an equal 2.7 seconds it would lose about 110 points, so the idea needs a
search of some length. From the normal start, 300 games each against Stockfish 1700 put
level 4 at +24 [−15, +64] before and +85 [+45, +127] after, although the new version
has half as large a book.

Three things about the fit were not obvious:

- It must see the position before the search and not only the one that is judged.
  Trained on the judged position alone, the distances of the kings from passed
  pawns lowered the error most and won few games.
- "A queen loses a little by every pawn on the board" and "a queen is worth less"
  look alike to the fit. It chose the first, the sums overflowed a byte, and the
  program lost 300 points. The rows and the files of a block must now come to
  about zero, and the copy stops if a sum overflows.
- A lower error does not promise a stronger program. Each version still has to
  win its games.

### A book in one byte a move

The П7 book spends five bytes on a reply. The ROM has almost a thousand bytes left for
its book, so a move there is only its place in the list that the move
generator makes. Two more bits of the byte tell whether answers follow and
whether the list goes on. The tree has one reply to each likely move, which
comes to two bytes for each position. The program keeps its place in the tree
of each colour, so a move costs one step instead of a search. Taking back a
move restores the place too.

[The builder](../tools/chess_openings.py) takes the replies from Stockfish and
expands the likeliest positions first. After a change of the move generator,
encode the book again: `python3 -m tools.chess_openings 940 --saved`.

### Faults found by playing

- A king seemed to give check from a knight's step away. The table of
  directions holds that step too, and only whole games led to such a position.
  Counting moves from the test positions had not.
- The program once announced a draw by repetition in a position that was new. It
  knew positions by 16 bits, and a long ending offers dozens to confuse. Two of
  240 rated games ended so. The game now keeps a third byte for each position.
- The machine gave its queen away for nothing in a queen ending. The table of positions
  searched before relied on the same 16 bits, and one value in sixty that it gave
  belonged to another position. It now also compares the low byte of the
  material and squares, which the search knows anyway, and only one in some 1800 is wrong.
  Asking why games against Stockfish were lost found this. Agreement between the ROM
  and its copy in C could not, because both made the same mistake.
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
