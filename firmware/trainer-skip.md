# Why a skipped grammar action can execute later

The same byte at П10 $1EC9 means “clear the count” on one pass and
“advance” on another. First predict the reader of the offset. At
[the fetch](trainer/23_workspace.asm), П9 $2389 calls П10 to return a
byte selected by $68:$69. $238B copies it into A0 and $238D saves a
second copy at $4A. These direct accesses also work with the page still
at $0F in [the incomplete array bound](trainer-waits.md#how-tape-reaches-2296).

Subtract one from $36. W1 records no borrow from the **low digit**.
$2392 clears ACC on either exit.

* Zero low digit takes $2359. Its single offset $235B selects $2564
  for ordinary decoding. A matched action uses the low five bits of
  A0 at $2430 after any argument has been read.
* Otherwise, continue at $2394. A failed alternative still needs
  the correct record lengths, return stack and end markers. A call
  below $20 skips two bytes. Outside $80…$BF the rest skip one.
  Within that range test bit four before bit five. Thus $B8 skips two,
  $A8 skips one and $88 reaches the low-digit table at $23AB.

## Two paused programs

Use the **Skipping grammar alternatives** group in the reader.
The [senders](../tools/trainer_block.py) press RECORD with a program
still open. A fresh receiver loads a copy using TAPE. In each series
compare `-clean`, `-sum` and `-skip`. Only the last changes a payload
bit, keeping the old checksum. The checksum-only control increments
the checksum byte. Both faults make three attempts and report 0145.
The experiments depend on the receiver retaining the last copy.
No key changes the held cursor between that transfer and $200A.

| Series | Type before RECORD | Payload $61 → RAM $69 | First grammar read |
|---|---|---|---|
| finish | BEGIN, newline, END$ | $9E → $9A, bit 2 | $169F → $169B |
| common | PROGRAM, newline, COMMON | $C6 → $C7, bit 0 | $1EC7 → $1EC8 |

### The second dollar

After TAPE press $ and DISPLAY. The intact cursor reaches $F4 at
[$169F](trainer/16_startup.asm). With the payload fault it reaches
$91 at $169B. The reader is $2690, still looking for a **lower
bound**. The dollar in BF is $24. Subtracting either lower bound
borrows, so $2698 falls through and the next advance passes over the
upper bound unread. $269F finds mode one and $250D sets $36 to one.
The changed copy has three more records in front of it.

1. [$169D supplies $87](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=23AB&recording=p12-pause-finish-skip&step=4092624#machine-code).
   Index seven reads $7F from $23B4. Resume at $237F, without saving
   the alternative as the ordinary action at $2439 would.
2. $169E supplies $80. $23BD advances once and $237F again. This
   treats $F4 as an argument and lands on $F9 at $16A0. The comparison
   at $239C sends that byte down the one-byte path.
3. [Compare the next dispatch with the intact copy](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=23AB&recording=p12-pause-finish-skip&step=4092742&compare=p12-pause-finish-clean&comparePc=23AB&compareStep=1367359#machine-code).
   All copies have reached $88 at $16A1. $23F6 adds $7D. The byte
   wraps from $105 to five, selecting $2428 via $2408. Set $35 to one,
   then restore the saved stack position and input cursor through
   $2490. The $84 at $16A4 discards a stacked pair and clears $35
   and $36. $16A5 is the literal dollar. The machine stops normally.

### A second reading of COMMON

After TAPE enter the following text and press DISPLAY. The program
prints 2 and stops in all three cases.

```text
X
A=2.
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END$$
```

With the damaged cursor, the advance skips [$1EC7](trainer/1d_selectors.asm).
The marker $81 would have cleared $36. $89 now skips the cursor
save and [$8E reads $23BB](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=23AB&recording=p12-pause-common-skip&step=4092641#machine-code).
Both offsets give $7F. After stepping over the call at $1ECA and
the increment at $1ECC, $83 selects the scanner at $2409. It ends
on $84 at $1ED6. $8A clears the switch at $24AA. $82 at $1EDA
returns through $23CA. The two stores at $217A and $2183 restore
$0657 to the grammar cursor.

Watch $36 through $23C6, $250D and a second $23C6. That last clear
is the one from $1EC7. Now $89 copies pointers nine and two to eleven
and ten, then sets the switch. [Compare the second $8E with the
intact copy](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2430&recording=p12-pause-common-skip&step=4093945&compare=p12-pause-common-clean&comparePc=2430&compareStep=1367477#machine-code).
Both read $AE at $2440. $24AE clears $43, which counts characters
here. $24F2 increments it to one for X.

## The unused column

The route through $23FB has its own index, separate from A0.

| Entry | ACC at $23FB | Effect |
|---|---:|---|
| $23C4 after $81 with zero low digit in $35 | 0 | Restore the pair at $244B |
| $23FA from $8A | 1 | Clear the switch at $24AA |
| $23F5 through both increments | 2 | Use A0 at $2400 |

Only the last row reaches $2401. The input to $23F5 is one of
$83, $84, $85, $86, $88. Adding $7D modulo 256 gives 0, 1, 2, 3, 5.
Column four would need $87, whose row goes straight to $237F.
Changing the byte at $2407 alone would have no effect on these
paths. To change the treatment of $87 inspect $23B4 for a skip
and $2439 for a match.

Run `make firmware-reader RESTORED=1`. The [selector check](../tools/skip-algorithms.mjs)
compares the instructions, incoming edges and W1 writers, enumerates
all byte values and rejects a conflicting read. This argument assumes
the reviewed caller graph. An independent transfer into the middle of
the calculation would need a new analysis. The [chronological checks](../tools/trainer_pause.py)
also require the last TAPE store to supply the first advance. The
damaged recordings prove that the two skips can run. Whether an intact
program can take either path remains open.
