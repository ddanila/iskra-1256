"""Trace both hardware return words across a load that changes the interpreter state."""

from .reading_cases import TRAINER
from .reading_stops import ordered_stops

GROUP = "Returning after TAPE"
CALLERS = {
    "cold": (0x25A3, 0, "Cold source entry"),
    "bound": (0x2386, 0, "After the failed grammar test"),
    "reject": (0x20FC, 1, "After TOO BIG"),
    "run": (0x2908, 2, "After translating FORTRAN"),
}


def guide_media(name, rows, mark):
    cfg = TRAINER[name]["p12"]
    changed = "flipBit" in cfg
    checksum = cfg.get("badChecksum", False)
    failed = changed or checksum
    case = name.split("-")[-1]
    caller, state, label = CALLERS.get(case, CALLERS["cold"])
    if (
        cfg.get("loadFrom") != "p12-record-algol"
        or changed
        and cfg["flipBit"] != {"offset": 0x29, "bit": 0}
    ):
        raise ValueError(f"{name} incorrect cassette")
    tape = next(i for i, r in enumerate(rows) if r[0] == 0x160D)
    wait = next(i for i in range(tape - 1, -1, -1) if rows[i][0] == 0x2294)
    slot = rows[wait][6]
    stop = ordered_stops(name, rows, mark, start=wait - 2)
    if rows[wait - 2][:3] != [caller, 0x2293, 1]:
        raise ValueError(f"{name} changed caller")
    stop(
        caller,
        label,
        f"State {state}. This CALL saves ${caller + 1:04X} in slot {(slot - 1) % 16} for a return to ${caller + 2:04X}. TAPE will replace RAM but neither of the saved return words.",
        dest=0x2293,
    )
    stop(
        0x2294,
        "Save the inner return",
        f"The banked CALL at step {wait + 1} saves $2295 in slot {slot} and polls in П10.",
        dest=0x0F10,
    )
    stop(
        0x10F5,
        "TAPE is permitted",
        f"State {state} passes the test before the transfer. No typed read has called $1112.",
        read=(0x31, state),
    )
    stop(
        0x1618,
        "Select the drive",
        "This block comes from a different machine running ALGOL 9+3. Only the cassette bytes cross over.",
        acc=0,
    )
    state_byte = 3 if changed else 2
    stop(
        0x15A5,
        "Load state three" if changed else "Load state two",
        "Bit zero of payload byte $29 changed in transit. Because $18…$1F are skipped, it writes $03 to interpreter_state."
        if changed
        else "The receiver skips $18…$1F. Payload byte $29 therefore goes to $31 and restores execution state two.",
        write=(0x31, state_byte),
    )
    stop(
        0x15AF,
        "Check the medium",
        "The received sum is $60 but the accumulated sum is $61."
        if changed
        else "The received sum is $61 but the accumulated sum is $60."
        if checksum
        else "Both sums are $60. Subtracting one from zero borrows.",
        dest=0x156C if failed else 0x15B1,
    )
    if failed:
        stop(
            0x15C0,
            "Retry limit reached",
            "All three reads copied the same bytes. Cleanup compares once more without another load.",
            dest=0x15C6,
        )
        stop(
            0x15CA,
            "Report 0145",
            f"The interpreter state stays {state_byte}. There is no rollback.",
            dest=0x0D82,
        )
    stop(
        0x150C,
        "Poll with the loaded state",
        "The jump to $0F10 keeps the two pending CALLs. A fresh keyboard request now sees the new state.",
        dest=0x0F10,
    )
    if case == "display":
        stop(
            0x10CD,
            "DISPLAY is a command",
            "State three sends DISPLAY to error 0031. It never takes the character path at $0F54.",
            dispatch=(0x10D2, 0x15),
        )
        stop(
            0x101B,
            "Report 0031",
            "Return to the poll with both saved words intact.",
            dest=0x0D82,
        )
    elif not changed:
        stop(
            0x0F54,
            "Reject the digit",
            "State two selects $0F07, even after 0145 when just the checksum byte changed.",
            dispatch=(0x0F58, 7),
        )
        stop(
            0x0F0C,
            "Report 0032",
            "No transfer through $15F9 or $2296. The saved return words stay on the stack.",
            dest=0x0D82,
        )
    else:
        stop(
            0x0F54,
            "Accept the digit",
            "The restored state selects the field path and bypasses the pointer flag.",
            dispatch=(0x0F59, 0x60),
        )
        stop(
            0x0F61,
            "Save one",
            "The key code is $31. The interpreter state at RAM address $31 still holds three.",
            write=(0x50, 0x31),
        )
        stop(
            0x15F2,
            "Choose RET",
            "State three selects offset $F9 independently of the CALL site.",
            dispatch=(0x15F7, 0xF9),
        )
        r = stop(
            0x15F9,
            "Pop the inner word",
            f"Slot {slot} holds $2295 from step {wait + 1}. Incrementing the low byte gives $2296. A field scanner would have saved $1113.",
            dest=0x2296,
        )
        q = stop(
            0x2296,
            "Return through the wrapper",
            f"Pop slot {(slot - 1) % 16} as well. The original caller resumes at ${caller + 2:04X}.",
            dest=caller + 2,
        )
        if r[5:7] != [slot, (slot - 1) % 16] or q[5:7] != [
            (slot - 1) % 16,
            (slot - 2) % 16,
        ]:
            raise ValueError(f"{name} return slots changed")
        if case == "cold":
            stop(
                0x25A5,
                "Choose keyboard input",
                "console_mode is zero. Shift the restored program and insert the typed digit.",
                read=(0x60, 0),
            )
            stop(
                0x223F,
                "Write one at the front",
                "The old first byte $8B moves to $00A9. The byte at $00A8 becomes $31.",
                write=(0xA8, 0x31),
            )
            stop(
                0x25D3,
                "Echo one",
                "State three has led to source insertion without a preceding EDIT.",
                acc=0x31,
            )
        elif case == "reject":
            stop(
                0x20FE,
                "Reach the restart call",
                "The original failure had cleared console_mode and left a poll pending here. Call the routine that announces RUN.",
                dest=0x28D9,
            )
            stop(
                0x28EC,
                "Set state two",
                "The restart replaces the state from the damaged medium before the next request.",
                write=(0x31, 2),
            )
        elif case == "bound":
            stop(
                0x2389,
                "Resume the workspace scan",
                "Pointer one comes from the medium. It points into a two-byte record.",
                dest=0x1647,
            )
            stop(
                0x16C6,
                "Look up offset $87",
                "The argument of $1686 becomes a descriptor. Zero means a call on page $16.",
                slot=(0x1687, 0),
            )
            stop(
                0x16C6,
                "Read the destination",
                "In an ordinary scan $1688 is an option. Here it supplies the low byte of a call.",
                slot=(0x1688, 0x3F),
            )
            stop(
                0x2593,
                "Redirect the grammar cursor",
                "The saved position is on the offset. Pointer one now holds $003F relative to ROM page $16.",
                write=(0x69, 0x3F),
            )
            stop(
                0x16C6,
                "Read the byte before startup",
                "The byte just before $1640 is $38. The processor reads it as data.",
                slot=(0x163F, 0x38),
            )
            stop(
                0x2597,
                "Clear the workspace option",
                "The descriptor takes the option path. The branch clears ACC before the store.",
                write=(0x5B, 0),
            )
            stop(
                0x25A3,
                "Wait for another key",
                "Pointers two and fifteen match. The next CALL goes back through the same wrapper.",
                dest=0x2293,
            )
        elif case == "run":
            stop(
                0x290A,
                "Read the restored program",
                "Pointer two now names $00A8 in the ALGOL block. The saved PC belongs to a FORTRAN wait.",
                dest=0x222C,
            )
            stop(
                0x2133,
                "Read $8B",
                "Use the first byte on the medium, independently of the digit at key_code.",
                read=(0xA8, 0x8B),
            )
            stop(
                0x290E,
                "Save the execution code",
                "Write the fetched $8B to RAM $40.",
                write=(0x40, 0x8B),
            )
    if sum(r[0] == 0x2296 for r in rows) != int(changed and case != "display"):
        raise ValueError(f"{name} wrong number of wrapper returns")
