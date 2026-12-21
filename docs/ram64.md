# Why a 64 KiB Iskra can show 64352 free bytes and error 20

[Sergei Frolov’s photograph](https://commons.wikimedia.org/wiki/File:Soviet_made_computer_ISKRA-1256%27s_display_with_internal_interpreter_in_progress.JPG)
shows 64352 free bytes, then 674530.61 and −11695575. The reconstructed
П7 can reproduce all three numbers. **The free count alone cannot tell
us how the machine reached that screen.** The photo leaves the power-on
sequence and ROM revision open.

## Reproduce the display

Start each trial with a fresh 64 KiB session. Enter the preparation in
the table, then these lines in order. The variable names use Cyrillic А.

```text
ЛИСТ
1.0000001^(2^27)=>А01
А01-12370106=>А02
```

| Preparation | Workspace limit | First result | Second result |
|---|---|---|---|
| None | `$0000` | error 20 | −12370106 |
| СБРОС | `$0000` | error 20 | −12370106 |
| СЧЕТ on an empty program | `$FFDF` | 674530.61 | −11695575 |
| Enter `#1=>А00` then СБРОС | `$FFFE` | 674530.61 | −11695575 |

All four sessions display 64352. СБРОС here is a typed command.
**Use СЧЕТ only on an empty program before entering data** for this
experiment. It clears numeric variables and runs any stored program.

The [programming manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681),
table 16, row 15, p. 145 (scan 73), defines error 20 as
“Переполнение памяти при вычислениях”. The first assignment fails,
leaving А01 at zero for the subtraction.

## Isolate the failure

On cold 64 KiB, `1+2*3=>А01` also gives error 20. The interpreter needs
to save an unfinished addition while it evaluates the multiplication.
`1*2+3`, `1+2+3` and `(1+2)*3` succeed. So does running the first
expression as a stored line, including after a cassette round trip.

Computing `2^27=>А00` and then `1.0000001^А00=>А01` gives 674530.61
even from cold. Substituting the literal 134217728 gives 674530.47.
Keep those two rounding cases separate when comparing machines.

## Follow the limit through П7

1. At `$0008–$0015` the boot probe tries `$FF00`, then successively
   lower pages in 4 KiB steps. At 48 KiB the first hit is `$BF00`.
   At 64 KiB the first read already returns `$FF`. Adding one sets W2
   and `$000F` branches to `$0017`. The exclusive upper page in BD is
   `$C0` or `$00` respectively. The latter encodes the wrap past `$FFFF`.
2. `$0018` stores BD at `$50`. `$02E6–$02E8` load BA.
   `$27FA/$27FD` initialize the low byte and page at `$46/$47`.
   An empty [program scan](../firmware/p7/14_interpreter.asm) instead
   steps down one byte and reserves another 32. `$1416/$141D` save
   the resulting limit. `$1429` writes a comma at the last installed byte.
3. `$14EA–$14EF` copy the page to A6 and the low byte to B8.
   The [expression guard](../firmware/p7/10_decimal.asm) checks the
   cursor after reserving six bytes at `$04A0–$04A5`. For SUB, W1
   indicates no low-nibble borrow and W2 no byte borrow. See the
   [arithmetic rules](../isa/en/06-arithmetic.md) and
   [branch circuitry](datapath.md).

| Trial | `$1210`, cursor page minus A6 | W1 | W2 | `$1211` goes to |
|---|---|---|---|---|
| 48 KiB cold | `$04 − $C0 = $44` | 1 | 0 | `$1213` |
| 64 KiB cold | `$04 − $00 = $04` | 1 | 1 | `$1215` |
| 64 KiB after СЧЕТ | `$04 − $FF = $05` | 0 | 0 | `$1213` |

The path through `$1213` writes at `$04A0` via `$121E`. On cold 64 KiB,
`$1216` computes B8 minus B7, `$00 − $A6 = $5A`. Both flags clear.
`$1217` falls through to `$1219`, which calls the error handler at `$13DD`.
The guard treats page zero as an ordinary unsigned value.

Other direct users of the same bytes include the program cursor
(`$0BAC/$0BB2`), decimal checks (`$114B/$1152` and `$13A9–$13B9`),
scan adjustment (`$14AE–$14B6`) and scientific cursor comparison
(`$3E24/$3E2B`). The editor stores the limit at PCs `$21BD/$21C0` using the alias
`insert_page` for `$47`. A global reinterpretation of zero would
affect more than expression evaluation.

## Verify the evidence

Run `make ram64-investigate`. Inspect `build/ram64/report.json` for the
image and validity hashes, contacts, display lines, retired instruction
counts, selected memory transactions and per-model results. The traces
cover the photograph and the short expression across the supported
memory sizes. The checks use the first expression's guard before the
second assignment can reload the registers.

The fast C interpreter drives the sessions. The C edge model replays
the short probe at 4 and 8 KiB. C, prebuilt Rattle and RTL compare the
traced subtraction flags and branch decisions. Synthetic memory cases
check address selection in all three. Only C and Rattle check expanded
memory presence and contents. These checks do not simulate a physical
64 KiB expansion board.

The boot probe and expression guard are retained bytes. The surrounding
[reconstruction](../firmware/p7.asm) includes experimental code for the
immediate cursor at `$21C7`, program restoration at `$23E3` and the
editor store at `$21C0`. Agreement on the instructions leaves the
original firmware history unresolved.

**Real-machine check.** On an empty 64 KiB machine, record the board
and ROM markings and film from power-on. Try `1+2*3=>А01` immediately.
Power on afresh and try СЧЕТ followed by the same expression. Record
either the full error or the result in both trials. Repeat with the
photographed lines on fresh starts. If cold hardware gives 7, compare
the ROM and initial contents of `$46/$47` before changing the emulator.
