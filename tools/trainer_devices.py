"""Follow the printer handshake and a command interrupting a numeric field."""

from .reading_cases import TRAINER
from .reading_stops import ordered_stops

DEVICES = {"Trainer printer selection", "Commands during numeric input"}


def guide_devices(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    example = TRAINER[name]
    if name.startswith("input-"):
        numeric_command(name, rows, stop)
        return
    family, timing, driver = name.split("-")
    if timing == "during":
        stop(
            0x0CE3,
            "Wait at the last row",
            "Without LIST the first DISPLAY clears console mode at row fifteen. The number has yet to appear.",
            write=(0x60, 0),
        )
    if timing != "report":
        stop(
            0x0FB8,
            "Begin printer echo",
            "LIST enables echo before announcing itself. Its own carriage return goes to the printer.",
            write=(0x62, 1),
        )
    stop(
        0x0C18,
        "Select the printer",
        "Save the carriage return in B0. Start with command bias one and select device twelve.",
        acc=13,
    )
    if driver == "off":
        stop(
            0x0C20,
            "Silent device",
            "Command zero receives no reply. W1 is clear. Skip all printer status polls.",
            dest=0x0C3B,
        )
    else:
        stop(
            0x1FCB,
            "New selection",
            "State zero at $86 selects initialization.",
            dispatch=(0x1FCD, 0xD0),
        )
        stop(
            0x1FD1,
            "Initialize",
            "Command one starts the operation. Store its status as the low byte of the counter.",
            acc=1,
        )
        if driver == "first":
            stop(
                0x1FD7,
                "Already complete",
                "The first command four returns two, so execute both additions.",
                dest=0x1FD9,
            )
            stop(
                0x1FDB,
                "Remember state two",
                "The second count begins at $0101. It will need $A800 − $0101 ready replies.",
                write=(0x86, 2),
            )
            stop(
                0x1FE7,
                "First carry",
                "B1 has wrapped to zero. Increment B4, the high byte of the count.",
                dest=0x1FEB,
            )
            stop(
                0x1FF0,
                "Hit the limit",
                "B4 has reached $A8. Reinitialize once, then discard the high byte.",
                dest=0x1FF2,
            )
        else:
            stop(
                0x1FD7,
                "First status",
                "The poll reports "
                + ("a fault" if driver == "fault" else "busy")
                + ". One increment is enough.",
                dest=0x1FDA,
            )
            stop(
                0x1FCB,
                "State one",
                "The return at $1FFD skips the ready counter. B4 still holds one.",
                dispatch=(0x1FCE, 0xFD),
            )
    if driver in ("fault", "off"):
        printer_error(timing, driver, rows, stop)
        return
    sent = [r for r in rows if r[0] == 0x0C38 and r[7] == 12]
    paper = example["paper"].encode("ascii")
    if bytes(r[9] for r in sent) != paper:
        raise ValueError(f"{name} bytes differ from the paper")
    if driver == "first":
        commands = [9] + [10 if c == 13 else 9 for c in paper[1:]]
        count = sum(r[0] == 0x1FE3 and r[1] == 0x1FE5 for r in rows)
        if count != 0xA800 - 0x101:
            raise ValueError(f"{name} unexpected ready count {count}")
        stop(
            0x0C38,
            "First carriage return",
            "The count reached the limit. Send the first CR with command nine.",
            acc=9,
        )
        stop(
            0x1FE3,
            "Busy on the next byte",
            "This time the first poll is busy. Compare B0 with carriage return.",
            dest=0x1FF8,
        )
        stop(
            0x1FFB,
            "Line feed",
            "B0 contains $0A. Clear B4 to use command nine.",
            dest=0x1FF5,
        )
        stop(
            0x0C26,
            "Wait for completion",
            "Another busy reply reads $24 from $0C29. Poll again before sending LF.",
            dispatch=(0x0C29, 0x24),
        )
        if 13 in paper[1:]:
            stop(
                0x1FFB,
                "Another carriage return",
                "B0 contains $0D and B4 remains one. This CR uses command ten.",
                dest=0x1FFD,
            )
            stop(0x0C38, "Send the CR", "The new command is nine plus one.", acc=10)
    else:
        commands = [10] * len(sent)
        stop(
            0x0C26,
            "Busy",
            "Status one at $0C25 repeats command four. State one avoids the long count.",
            dispatch=(0x0C29, 0x24),
        )
        stop(
            0x0C26,
            "Complete",
            "Status two reads $2B and enters the character conversion.",
            dispatch=(0x0C2A, 0x2B),
        )
        stop(
            0x0C38,
            "Send the first byte",
            "The bias remains one, so the trainer sends CR with command ten.",
            acc=10,
        )
    if [r[3] & 255 for r in sent] != commands:
        raise ValueError(f"{name} unexpected write commands")
    if family == "echo":
        stop(
            0x10EE,
            "Keep the last row",
            "The low digit of printer_echo is one. DISPLAY does not send a clear.",
            dest=0x10CB,
        )
        stop(
            0x0CE1,
            "Keep running",
            "Full carry now leaves console_mode intact, so the next character can follow without another DISPLAY.",
            dest=0x0CE5,
        )
    elif timing == "clear":
        stop(
            0x0FBF,
            "Cancel echo",
            "SUPPRES clears the gate after printing its own message. A=2 and STOP go only to the CRT.",
            write=(0x62, 0),
        )
    elif timing == "report":
        stop(
            0x0C18,
            "First numeric digit",
            "WRITE(6,1) sends the formatted value to device twelve. LIST is off, so STOP goes only to the CRT.",
            acc=48,
        )


def printer_error(timing, driver, rows, stop):
    if any(r[0] == 0x0C38 and r[7] == 12 for r in rows):
        raise ValueError("unexpected printer write on a failed selection")
    if driver == "fault":
        stop(
            0x0C26,
            "Answered fault",
            "Status zero reads $3B at $0C28. From this point the result is the same as a missing reply.",
            dispatch=(0x0C28, 0x3B),
        )
    stop(
        0x0C3B,
        "Forget the printer state",
        "The next selection must initialize again.",
        write=(0x86, 0),
    )
    stop(
        0x0C3D,
        "Disable echo",
        "The diagnostic must go to the CRT. Clearing this gate keeps it from trying to print itself.",
        write=(0x62, 0),
    )
    stop(
        0x0C41,
        "Report 0142",
        "Save $62 in BA and use token $DE for ERROR.",
        dest=0x0D82,
        acc=98,
    )
    if timing == "report":
        stop(
            0x0C45,
            "Resume direct output",
            "The unsuccessful carriage return still leaves LF to try.",
            dest=0x09FB,
        )
        stop(
            0x0C18,
            "Try the line feed",
            "Unit six bypasses the echo gate. The second failure prints 0142 again.",
            acc=10,
        )
        stop(0x0C41, "Repeat the error", "No payload byte reached the printer.", acc=98)
        return
    stop(
        0x0C45,
        "Resume the interrupted LIST",
        "The nested formatter has replaced BA and B6. Its final character was a space.",
        dest=0x0C4F,
    )
    stop(
        0x0DAE,
        "Read the space as a token",
        "Instead of $C5 the interrupted formatter finds $20 in B6.",
        read=(0x26, 0x20),
    )
    stop(
        0x0B71,
        "Width from an offset",
        "$20 + $B5 indexes the IMPL offset at $0BD5. $7C as a width also forces a newline.",
        slot=(0x0BD5, 0x7C),
    )
    stop(
        0x0BBB,
        "Offset from a letter",
        "$20 − 1 reaches the first R in ARRAY, $52. The page comparison selected $0A.",
        slot=(0x0B1F, 0x52),
    )
    for k, c in enumerate(b"DEBUGSUPPRES"):
        if k in (0, 5, 11):
            stop(
                0x0A07,
                (
                    "Start DEBUG"
                    if k == 0
                    else "Continue into SUPPRES"
                    if k == 5
                    else "Last letter"
                ),
                f"Offset ${0x52 + k:02X} supplies {chr(c)}.",
                slot=(0x0A52 + k, c),
            )
    stop(
        0x0D17,
        "Twelve letters",
        "B7 is $70. Zero minus its low digit has no borrow, so the next branch finishes the loop.",
        read=(0x27, 0x70),
    )
    if timing in {"before", "during"}:
        stop(
            0x10EE,
            "The gate stayed clear",
            "The next DISPLAY now sends a screen clear before resuming the output.",
            dest=0x10F0,
        )


def numeric_command(name, rows, stop):
    _, _, key, when = name.split("-")
    record = key == "record"
    stop(
        0x3D30,
        "Open the field",
        "State three lets the field reader ask for keys instead of scanning the stored program.",
        write=(0x31, 3),
    )
    stop(
        0x3D37,
        "Enter П10",
        "Call read_typed_field. Its return address in П9 is $3D39.",
        dest=0x1131,
    )
    if when != "empty":
        stop(
            0x11F0,
            "High digit",
            "The first digit 1 writes the upper half of the byte at $0007.",
            write=(7, 16),
        )
    if when == "done":
        stop(
            0x3D39,
            "Store the value",
            "The space has ended the numeric read. The program displays one and stops before the next command.",
            dest=0x3F7C,
        )
    stop(
        0x100C,
        key.upper(),
        "BF holds "
        + ("$11" if record else "$10")
        + ". Subtract twelve to select the shared state check.",
        dispatch=(0x1013 if record else 0x1012, 0xF5),
    )
    if when == "done":
        stop(
            0x10F9,
            "Outside input",
            "The comparison with three fails. Announce the command and try the cassette.",
            dest=0x10FB,
        )
        stop(
            0x0D82,
            "Disconnected cassette",
            "The device access reports $63, octal 0143.",
            acc=99,
        )
        return
    stop(
        0x10F9,
        "Command during input",
        "Equality branches with ACC cleared. The pending keyboard call stays on the return stack.",
        dest=0x1014,
    )
    stop(
        0x1014,
        "Extra four",
        "Add four before the 0031 ladder. This selects 0035.",
        acc=0,
    )
    stop(
        0x101B,
        "Report 0035",
        "The diagnostic code is $1D. Neither cassette command runs.",
        acc=29,
        dest=0x0D82,
    )
    returns = [r for r in rows if r[0] == 0x1114]
    if len(returns) != {"empty": 0, "digit": 1, "next": 3}[when]:
        raise ValueError(f"{name} wrong character count")
    if when == "next":
        stop(
            0x1114,
            "Return with 2",
            "The original call now returns a digit to the scanner, which was waiting for a second character.",
            dest=0x11CF,
        )
        stop(
            0x11E6,
            "Low digit",
            "The low nibble becomes 2. The same byte now contains $12.",
            write=(7, 18),
        )
        stop(
            0x3D39,
            "Store twelve",
            "Only the space ends input. Both languages read the same two digits.",
            dest=0x3F7C,
        )


def ready_control():
    """Repeat the last-row test with the original always-ready printer."""
    from .firmware_search import profile, verify
    from .reading_cases import runs

    job = next(r for r in runs("trainer") if r["id"] == "echo-during-busy")
    del job["daro"]
    # The long timeout does not change the contacts or the expected output.
    job["baseline"] = True
    run, _ = profile(job)
    _, events, digest = verify(run)
    size = len(TRAINER[job["id"]]["paper"])
    if events["P", 0x1FE0] != size * (0xA8 - 1) * 256:
        raise ValueError("unexpected poll count for the always-ready printer")
    if digest != "0b71bbf4f8d487ffbe7ccc30d41f6c268db628524c21cd03044a5e416a79f831":
        raise ValueError(f"always-ready transcript differs {digest}")
    print(
        f"{size} bytes, {events['P', 0x1FE0]} polls and {run['retired']} instructions"
    )


if __name__ == "__main__":
    ready_control()
