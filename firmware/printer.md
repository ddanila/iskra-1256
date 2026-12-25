# Why does LIST print DEBUGSUPPRES after a printer failure?

In the trainer, press LIST with a printer that answers selection but
reports a fault. **paper-list-fault** prints `!0142 ERROR` on the CRT,
then another 0142 and `DEBUGSUPPRES`. It sends nothing to the printer.
A FORTRAN WRITE to the same device reports 0142 twice without printing
either command name. The difference is in the caller's use of B6.

The [trainer inputs](trainer-replays.json) and [П7 inputs](p7-printer-replays.json)
preserve the source, keys and expected output. The printer transcript
distinguishes carriage return ␍ from line feed ␊. It includes only data
transfers, even when a command can also move the paper.

## What device 12 promises

Table 3 of the 1982 Искра-1256 [015-30 interface manual, pp. 7–8](https://retro-computer.ru/Lists/DocumentList/Attachments/6/ISKRA-1256%281982%29_BIF_015_30-DARO%20Printer%20Interface.pdf#page=5)
and [its continuation](https://retro-computer.ru/Lists/DocumentList/Attachments/6/ISKRA-1256%281982%29_BIF_015_30-DARO%20Printer%20Interface.pdf#page=6)
distinguish the reply to a command from a later readiness check.

| Command in ACC | Operation | Reply in these controls |
|---|---|---|
| 0 | Select the device named in OUT | 2, with W1 set |
| 1 | Initialize the printer | 1 when accepted |
| 4 | Ask for status | 1 while busy, 2 when complete, 0 on failure |
| 8, 9, 10 | Send the first, interior or last byte from OUT | 1 when accepted |

No reply clears W1. A reply of zero still sets it. The model can
therefore separate a disconnected cable from a printer reporting a
fault. The manual groups end of paper and other failures under zero.
The specific cause is a choice of test input.

Other devices can return more. The [programming manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§7.3.10 defines 0 failure, 1 busy, 2 complete, 3 complete with an error and
6 complete with an interrupt request. The [cassette board](../docs/logic-unit.md#cassette-interface)
uses 3. What П7 does with 3 or 6 in its output tables is untested.

The `daro` parameters set the number of busy answers to command four
after initialization and after a character. A value of zero means
that the first poll sees completion. It does not change the acceptance
reply. The controls measure order and count, without assigning a
duration to an instruction or modelling the carriage. Table 6 gives
[the actual control codes and mechanical operations](https://retro-computer.ru/Lists/DocumentList/Attachments/6/ISKRA-1256%281982%29_BIF_015_30-DARO%20Printer%20Interface.pdf#page=8).
The original always-ready model is a separate control. It returns zero
for initialization and two for a write.

## How the trainer chooses between commands nine and ten

[П10 $0C18](trainer/0c_console.asm) saves the byte in B0, sets B4 to
one and selects the printer. For the CRT, $0C12 sets B4 to zero.
Both issue command zero at $0C1F. Silence goes to $0C3B. Otherwise
[$1FC6](trainer/1d_selectors.asm) tests B4 by subtracting it from
zero. Full carry bypasses the printer code for the CRT.

The byte at $86 remembers the result of the **first** poll. Follow
$1FCB on each pass.

| State | Action |
|---|---|
| 0 | Initialize, save the reply in B1 and poll. A reply of two makes $1FD9 and $1FDA each add one. Other replies use only $1FDA. Store the resulting state and enter the selector again. |
| 1 | Read $FD at $1FCE and return at $1FFD. B4 still holds one. |
| 2 | Count ready replies at $1FE0 using B4 as the high byte and B1 as the low byte. Leave the loop on a different reply or when B4 reaches $A8. |

In **paper-list-busy** the first poll says busy. Back at $0C25,
$0C26 dispatches status one through $0C29 to poll again. Completion
uses $0C2A to continue at $0C2B. Codes above $5F have $80 added
modulo 256. $0C38 sends the result with command `9 + B4` and saves
the reply in B0. Here every character uses ten.

In **paper-list-first** the first poll already says ready. The
counter starts at $0101. It takes $A800 − $0101 = 42,751 more ready
replies to reach $1FF2. Reinitialize, clear B4 and send the first CR
with command nine. A new selection after that byte encounters a busy
printer. Now $1FE3 branches to the comparison at $1FF8. For CR, B4
stays one. LF and all other characters clear it. A later CR therefore
uses ten while LF uses nine. To change only the distinction for CR,
inspect $1FF9, leaving the completion poll at $0C25 intact.

The always-ready control starts each count at $0100. Each character
takes 167 groups of 256 polls. In **echo-during-busy**, remove only the
`daro` setting. The same 42 bytes then require 1,795,584 polls at
$1FE0. Both engines reach the keyboard wait after 21,833,358 instructions.
Run `python3 -m tools.trainer_devices` to check this long control
separately from the recordings.

## Selection without a reply

**printer-offline** uses the same 29 contacts as **f-printer**. Only
the reply from device 12 changes. The connected printer accepts
`WRITE(6,1)A` for A = 2 and prints `0.200000E+01`. With it disconnected,
the newline call at $09F9 tries a carriage return and a line feed
separately. Each selection at [$0C1F](trainer/0c_console.asm#L50)
leaves W1 clear. $0C20 then takes $0C3B, clearing printer_state at $86
and printer_echo at $62. The immediate $62 sent to the diagnostic routine
is a separate number, octal 0142. The CRT displays the error twice.
$0C43 clears console_mode and $0C45 returns to $09FB both times.

## Interrupted echo

LIST sets the gate at $62 before announcing itself. **paper-clear-busy**
sends the LIST and SUPPRES announcements to both devices. SUPPRES
clears the gate at the end of its message, leaving the value of A
and STOP on the CRT only. In **paper-report-busy**, `WRITE(6,1)A`
goes directly to the printer. STOP stays on the CRT.

In **paper-list-fault** status zero uses $0C28. In **paper-list-off**
there is no reply at $0C20. Both enter $0C3B, clear $86 and $62,
then pass the *number* $62 to the diagnostic routine. Octal 0142
happens to equal the address of the gate.

1. The error message uses the [same formatter](trainer/0d_editor.asm)
   as the interrupted announcement. It leaves $62 in BA and its final
   space, $20, in B6. $0C45 returns to $0C4F. The outer formatter
   resumes with changed registers.
2. At $0DAE the pending LIST token $C5 has been replaced by $20.
   [The length reader](trainer/0a_tables.asm) adds $B5 and reads $7C
   at $0BD5. That byte normally gives the offset of IMPL. As a length
   it forces a line break.
3. $0BBB uses $20 − 1 as an offset into page $0B. The first R in
   ARRAY at $0B1F supplies $52. The page comparison chose page $0A,
   so the first character is the D at $0A52.
4. The test at $0D17 uses only the low digit of B7. Starting at $7C
   it first sees that digit reach zero at $70. Exactly twelve letters
   from $0A52 through $0A5D appear, spanning DEBUG and SUPPRES.

Compare **paper-report-fault**. Now $0C45 returns to $09FB. The
unsuccessful CR still leaves an LF to try, causing the second 0142.
There is no suspended token to resume.

## Why the number waits on the last row

In [index-shift](trainer-cursors.md) the value is calculated but
the first DISPLAY ends before it appears. $0C76 prevents advancing
past row fifteen. With echo off, $0CE1 falls through and $0CE3
clears console_mode. The next DISPLAY at $10EE sends a screen clear
before resuming.

In **echo-before-busy**, press LIST first. With echo on, $0CE1
skips the clear of console_mode and output continues. In
**echo-during-busy**, press LIST between two DISPLAY keys. The
second DISPLAY keeps the last row. In **echo-during-fault** the
failed selection clears the gate, so the second DISPLAY clears
the screen. Compare the [key handler](trainer/10_translation.asm)
and [the console writer](trainer/0c_console.asm) before changing
either branch.

## П7 has two output paths

The [programming appendix, scan 42](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
uses СЕЛЕКТ to change devices. Compare the effect of replacing 3 by
16 in the first line of **print-busy**.

```text
СЕЛЕКТ(3,12,100)
ПЕЧАТЬ("ABC",)
```

For 3, the [buffer loop](p7/30_output.asm) at $3100 sends A, B and C
with commands 8, 9 and 10. The line ending is a separate transfer,
LF with 8 then CR with 10. Two commas suppress the line ending.
In **print-single** the remaining count becomes zero on the first
fetch. $3114 sends A with command ten alone.

* $312C interprets a **poll** reply of one as a request to repeat.
  Two returns to the loop to fetch at BD:A7. Zero uses $312E,
  switches bank at $3136 and calls $13C5 for error 44.
* $314D interprets a **write** reply of one as success. Both one
  and two return through $3140. The next fetch gets its own poll.
  The offset for zero also points to $3136. The fault control reaches
  that code through the poll, before sending a byte.
* A silent device takes a different path after the selection at
  $11AC, reporting 43. Compare **print-off** and **print-fault**.

For 16, **print-console** sends prompts and echoed commands through
[the console path](p7/1e_display_adc.asm) at $1E6B. It uses nine
even for the first byte. The poll at $1E58 retries on one. The write
at $1E6B accepts either one or two. The buffer still sends `ABC`
followed by LF and CR to device five.

A fault on this redirected console produces a different problem.
$1E64 calls the error path at $1EF5. Printing error 42 requires the
same failing device. Starting at step 35,463 the poll repeats every
103 instructions. Each attempt writes $2A to $2E and moves the return
stack by four slots modulo sixteen. No diagnostic character gets out.
`python3 -m tools.p7_printer` compares twelve passes from a cold start.
This bounded prefix receives no credit as a completed session.

## Reproduce the comparisons

To try busy and fault replies in the terminal, attach a printer file and set
`ISKRA_DARO=2,2,0`. The first two values count busy polls and the third
reports a paper fault. Omit it for the always-ready device.

Run `make firmware-reader RESTORED=1`. The [command checks](../tools/printer-algorithms.mjs)
compare choices and counts with the pre-instruction state. The
[trainer stops](../tools/trainer_devices.py) and [П7 stops](../tools/p7_printer.py)
compare the actual bytes and the caller after a failure.
