"""Identify the saved continuation and the edit cursor after an interrupted wait."""

from .reading_cases import TRAINER
from .reading_stops import ordered_stops

EDITOR = "After an editor error"
GROUPS = (EDITOR, "Returning from the keyboard")
RESTART = {"restart", "double", "fortran", "wrap", "f-wrap"}
COMMAND = {
    "exec": 0,
    "trace": 1,
    "f-trace": 1,
    "debug": 2,
}
REJECT = {
    "delete": (0x1023, 0x1016, "0026"),
    "char": (0x10CD, 0x1015, "0031"),
    "line": (0x10CD, 0x1015, "0031"),
    "display": (0x10CD, 0x1015, "0031"),
    "erase": (0x0FC6, 0x0F08, "0030"),
    "recall": (0x0FEE, 0x0F09, "0027"),
}


def guide_wait(name, rows, mark):
    case = name.removeprefix("wait-")
    if TRAINER[name]["group"] == EDITOR:
        return guide_editor(case, rows, mark)
    field = [i for i, r in enumerate(rows) if r[0] == 0x1112]
    first, pending = field[:2]
    slot = rows[pending][6]
    stop = ordered_stops(name, rows, mark)
    stop(
        0x3D30,
        "Request a field",
        "Both languages switch to state three before entering П10. The next two instructions save console_mode.",
        write=(0x31, 3),
    )
    stop(
        0x3D37,
        "Cross to the scanner",
        "Save $3D38 for a return to $3D39. The field type selects which scanner will consume the character.",
        dest=0x1131,
    )
    stop(
        0x1112,
        "Ask for the first digit",
        "BE equals three. The POLL loop can wait here indefinitely with console_mode clear.",
        dest=0x0F10,
    )
    stop(
        0x15F9,
        "Return with one",
        "State three selects the only RET in this table. It restores $1114.",
        dest=0x1114,
    )
    stop(
        0x1114,
        "Return to the first scan",
        "Pop again to classify the initial character.",
        dest=0x1173,
    )
    stop(
        0x11F0,
        "Keep one in the high digit",
        "The low half of this pair is still zero. The next character can complete it.",
        write=(7, 0x10),
    )
    stop(
        0x1112,
        "Leave the next read pending",
        f"Save $1113 in slot {slot} at step {pending + 1} for a return to $1114. Watch for a return from that slot or a CALL that writes it again.",
        dest=0x0F10,
    )
    if first >= pending or rows[first][6] != slot:
        raise ValueError(f"{name} first field slot changed")
    use = next(
        (
            i
            for i in range(pending + 1, len(rows))
            if rows[i][2] == 1
            and rows[i][6] == slot
            or rows[i][2] == 2
            and rows[i][5] == slot
        ),
        None,
    )
    if case in {"tran", "edit"}:
        edit = case == "edit"
        if use is not None:
            raise ValueError(f"{name} lost the pending word before the last poll")
        stop(
            0x22FB if edit else 0x26E1,
            "Leave field input",
            f"Select {'editor state one' if edit else 'translation state zero'}. Slot {slot} still holds $1113 for a return to $1114.",
            write=(0x31, int(edit)),
        )
        stop(
            0x25A3,
            "Wait for source",
            "A different CALL saves $25A4 for a return to $25A5 above the abandoned field.",
            dest=0x2293,
        )
        stop(
            0x2294,
            "Enter the same poll",
            "BANK has selected П10. The top word is now $2295, for a return to $2296.",
            dest=0x0F10,
        )
        if edit:
            stop(
                0x15F2,
                "Route Z to EDIT",
                "State one selects $15FA. The next dispatch jumps to $25A5 without a pop.",
                dispatch=(0x15F5, 0xFA),
            )
            stop(
                0x15FA,
                "Enter the source handler",
                "Both return slots remain occupied.",
                dest=0x25A5,
            )
        return
    if case in RESTART:
        stop(
            0x0F99,
            "Accept a new run",
            "Three minus two sets W1. Announce the command and select precision.",
        )
        stop(
            0x28EC,
            "Restart execution",
            "Set state two, leaving the field reader’s hardware return pending.",
            write=(0x31, 2),
        )
        stop(
            0x2908,
            "Poll from the executor",
            "The caller saves $2909 and the wrapper saves $2295. RET would increment each low byte.",
            dest=0x2293,
        )
        stop(
            0x15FD,
            "DISPLAY resumes execution",
            "State two dispatches directly to $290A. Repeated polls keep advancing the stack index.",
            dest=0x290A,
        )
        if use is None or rows[use][:3] != [0x222E, 0x2130, 1]:
            raise ValueError(
                f"{name} expected reuse at $222E, found {rows[use] if use else None}"
            )
        mark(
            use,
            "Overwrite the old return",
            f"This CALL writes $222F to slot {slot} for a return to $2230. No RET popped the $1113 saved at step {pending + 1}.",
        )
        fields = [i for i, r in enumerate(rows) if r[0] == 0x15F9]
        count = 16 if case.endswith("wrap") else 1
        stride = 9 if case in {"fortran", "f-wrap"} else 1
        expected = [(slot + stride * j) % 16 for j in range(count + 1)]
        if [rows[i][5] for i in fields] != [*expected, expected[-1]]:
            raise ValueError(f"{name} field slots changed")
        if count > 1:
            mark(
                fields[1],
                "A different stack slot",
                f"Each restart advances the first character’s return slot by {stride} modulo sixteen. This one uses slot {expected[1]}.",
            )
        last = fields[-2]
        stop = ordered_stops(name, rows, mark, start=last)
        stop(
            0x15F9,
            "A fresh first digit",
            f"The new field returns through slot {expected[-1]}. It has its own return to $1114.",
            dest=0x1114,
        )
        stop(
            0x1114,
            "Start the number again",
            "The second pop reaches the first character test at $1173.",
            dest=0x1173,
        )
        stop(
            0x11F0,
            "Two replaces one",
            "The high half receives two. The previous number is gone.",
            write=(7, 0x20),
        )
    else:
        if use is None or rows[use][:3] != [0x15F9, 0x1114, 2]:
            raise ValueError(f"{name} did not pop the pending word")
        if case in COMMAND:
            mode = COMMAND[case]
            stop(
                0x0F99,
                "Allow a mode change",
                "The guard accepts state three as well as state two.",
            )
            stop(
                0x0FB3,
                "Change the mode",
                f"Subtract five from the command code and store {mode}. Jump back to POLL without changing interpreter_state.",
                write=(0x58, mode),
            )
        elif case in REJECT:
            pc, dest, error = REJECT[case]
            stop(
                pc,
                "Reject the command",
                f"State three selects {error}. The diagnostic leaves the pending field in place.",
                dest=dest,
            )
        elif case in {"echo", "supp"}:
            echo = case == "echo"
            stop(
                0x0FB8 if echo else 0x0FBF,
                "Set printer echo" if echo else "Clear printer echo",
                "Leave state three active and poll again.",
                write=(0x62, int(echo)),
            )
        elif case != "enter":
            raise ValueError(f"{name} missing field control")
        end = case == "enter"
        stop(
            0x0F54,
            "Accept the terminator" if end else "Accept two",
            "State three goes straight to the key store, skipping the edit flag test.",
            dispatch=(0x0F59, 0x60),
        )
        stop(
            0x0F61,
            "Keep the translated byte",
            "ENTER supplies $21, the line terminator."
            if end
            else "BF and key_code both hold $32.",
            write=(0x50, 0x21 if end else 0x32),
        )
        stop(
            0x15F2,
            "Choose the return",
            "Slot $15F7 holds $F9. The next instruction is RET.",
            dispatch=(0x15F7, 0xF9),
        )
        stop(
            0x15F9,
            "Recover the pending word",
            f"Slot {slot} still holds $1113 from step {pending + 1}. Return to $1114. No intervening CALL reused that slot.",
            dest=0x1114,
        )
        stop(
            0x1114,
            "Continue the same number",
            "The second pop returns to $11CF, the continuation test. The initial scan would resume at $1173.",
            dest=0x11CF,
        )
        if not end:
            stop(
                0x11E6,
                "Complete the pair",
                "Write the low digit only. The first pair now contains $12.",
                write=(7, 0x12),
            )
    stop(
        0x3D39,
        "Store the parsed field",
        "The original typed read has returned to П9. Use the destination selected for this item.",
        dest=0x3F7C,
    )
    stop(
        0x3D45,
        "Restore console mode",
        "The item count is zero. Restore the saved display policy and clear runtime_mode.",
    )
    stop(
        0x3D4C,
        "Leave field input",
        "Return to state two before testing execution_code.",
        write=(0x31, 2),
    )


def guide_editor(case, rows, mark):
    stop = ordered_stops(case, rows, mark)
    if case == "syntax":
        stop(
            0x2143,
            "Flag a grammar error",
            "The incomplete array bound has failed. Set pointer_flag before looking for another workspace byte.",
            write=(0x5E, 1),
        )
        stop(
            0x2386,
            "The grammar waits",
            "The nonzero flag sends this call through the BANK wrapper. Its saved word $2387 gives a return to $2388.",
            dest=0x2293,
        )
    else:
        if case in {"again", "source"}:
            stop(
                0x21FB,
                "The translated text catches up",
                "One in ACC will bias the message to 0014 RECALL. This call is in state zero.",
                acc=1,
                dest=0x20ED,
            )
        else:
            stop(
                0x2639,
                "Reject the next A",
                "The end has advanced to $0E00. Zero in ACC selects 0013 TOO BIG before writing this character.",
                acc=0,
                dest=0x20ED,
            )
        stop(
            0x20F5,
            "Stay in the source handler",
            "Subtracting two from state zero or one requires a borrow. W2 is clear.",
            dest=0x20F7,
        )
        stop(
            0x20FA,
            "Inhibit further input",
            "Clear console_mode and set pointer_flag. DISPLAY now takes the error branch.",
            write=(0x5E, 1),
        )
        stop(
            0x20FC,
            "The caller saves $20FD",
            "The CALL enters the upper-bank wrapper.",
            dest=0x2293,
        )
    stop(
        0x2294,
        "Save $2295 above it",
        "Keyboard dispatch resumes the operation selected by the new key.",
        dest=0x0F10,
    )
    if case in {"again", "reject"}:
        stop(
            0x10D6,
            "Reject DISPLAY",
            "The pointer flag is still one. W1 is set by subtracting one.",
            dest=0x1017,
        )
        stop(
            0x101B,
            "Report 0025",
            "After formatting the error the console jumps back to the same poll.",
            acc=0x15,
            dest=0x0D82,
        )
        stop(
            0x101D,
            "Keep the original stack depth",
            "Dispatch through $0F0E to clear console_mode. Neither saved return has been consumed.",
            dest=0x0F0E,
        )
        return
    if case in {"source", "syntax", "replace"}:
        stop(
            0x22FB,
            "Start editing",
            "EDIT selects state one. The cursor will be placed at the start of the source.",
            write=(0x31, 1),
        )
        stop(
            0x25FC,
            "Permit text again",
            "Clear pointer_flag before waiting for Z.",
            write=(0x5E, 0),
        )
        stop(
            0x25A3,
            "A new source wait",
            "This CALL saves $25A4 for a return to $25A5 above the old wait.",
            dest=0x2293,
        )
    elif case in {"full", "two"}:
        stop(
            0x2062,
            "Step back to $0DFF",
            "DELETE borrows across the page boundary. Now the next end increment can reach $0E00 again.",
            write=(0x82, 13),
        )
        stop(
            0x10C2,
            "Allow another key",
            "DELETE clears the error flag without discarding the saved words.",
            write=(0x5E, 0),
        )
        if case == "two":
            stop(
                0x205C,
                "Step back again",
                "The second DELETE takes the end to $0DFE.",
                write=(0x83, 0xFE),
            )
    elif case in {"bump", "through"}:
        stop(
            0x0FFB,
            "Recall the line",
            "Restore the start of the current line at $0DE8 and clear pointer_flag. The end still points to $0E00.",
            write=(0x5E, 0),
        )
    else:
        raise ValueError(f"{case} missing editor control")
    stop(
        0x0F61,
        "Accept the key Z",
        "The edit flag now permits the $5A key code.",
        write=(0x50, 0x5A),
    )
    stop(
        0x15F2,
        "Select state one",
        "The table byte is $FA. The next dispatch chooses the source handler.",
        dispatch=(0x15F5, 0xFA),
    )
    stop(
        0x15FA,
        "Jump to $25A5",
        "The jump bypasses both RETs, even when the caller would also have resumed at $25A5.",
        dest=0x25A5,
    )
    stop(
        0x2604,
        "There is a suffix",
        "The insertion point differs from the end. Save pointer fifteen and start copying at the end itself.",
        dest=0x2606,
    )
    stop(
        0x2614,
        "Shift before testing capacity",
        "W1 is clear. Copy this byte one position higher before moving back towards the cursor.",
        dest=0x2616,
    )
    if case in {"bump", "replace", "through", "full"}:
        if case != "full":
            stop(
                0x223F,
                "Write beyond the old end",
                "Copy the byte at $0E00 to $0E01. The capacity check has yet to run.",
                write=(0x0E01, 0),
            )
            stop(
                0x2017,
                "Retain that increment",
                "The end now points to $0E01. Testing only the page leaves it there on failure.",
                write=(0x83, 1),
            )
        stop(
            0x2637,
            "Reject Z",
            "XOR with $0E sets W1. Neither the backwards copy nor the increment is undone.",
            dest=0x2639,
        )
        stop(
            0x2639,
            "Report TOO BIG again",
            "The attempted character has no store. A later key can encounter the changed end.",
            dest=0x20ED,
        )
        if case != "through":
            return
        if sum(r[0] == 0x2639 for r in rows) != 256:
            raise ValueError(f"{case} wrong rejection count")
        stop(
            0x201E,
            "Advance to $0F00",
            "The first rejected A and 255 rejected Z attempts exhausted page $0E. Another RECALL and Z carry the end into the next page.",
            write=(0x82, 15),
        )
        stop(0x2635, "Compare the page", "$0F XOR $0E gives one, so W1 clears.", acc=15)
    stop(
        0x2637,
        "Permit this insertion",
        "The page is not equal to $0E. The branch skips the error call.",
        dest=0x263B,
    )
    address = 0x0DE8 if case == "through" else 0x0DFD if case == "two" else 0x00A8
    stop(
        0x223F,
        "Store Z",
        f"The character reaches ${address:04X}. The cursor and end pointer have separate jobs.",
        write=(address, 0x5A),
    )
    stop(
        0x25D3, "Display Z", "Echo follows the successful write.", acc=0x5A, dest=0x2187
    )
