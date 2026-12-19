"""Check the work area, stack and source cursors at the instant they meet."""

from .reading_stops import ordered_stops

CAPACITY = {"Stack capacity", "Editor capacity"}


def guide_capacity(name, rows, mark):
    stop = ordered_stops(name, rows, mark)

    def report(state, recall=False):
        token = 12 if recall else 11
        stop(
            0x20ED,
            "Select the diagnostic",
            f"Add $0B to {token - 11} and pass ${token:02X} to П10. The display writes the code in octal.",
            acc=token - 11,
        )
        stop(
            0x20F0,
            "Cross to П10",
            "Select " + ("0014 RECALL." if recall else "0013 TOO BIG."),
            dest=0x0D89,
            acc=token,
        )
        stop(
            0x20F2,
            "Read the interpreter state",
            f"State {state} after the diagnostic.",
            read=(0x31, state),
        )
        stop(
            0x20F5,
            "Choose recovery",
            "State two reaches RUN."
            if state == 2
            else "Subtracting two borrows. Stay at the keyboard.",
            dest=0x20FE if state == 2 else 0x20F7,
            acc=(state - 2) & 255,
        )
        if state == 2:
            stop(
                0x28DB,
                "Restart RUN",
                "Send 0003 to П10. The failed write is not retried here.",
                acc=3,
                dest=0x0D89,
            )
        else:
            stop(
                0x20F7,
                "Clear console mode",
                "The branch cleared ACC. Write zero at $60.",
                write=(0x60, 0),
            )
            stop(
                0x20FA,
                "Set the pointer flag",
                "Store one at $5E before crossing to П10.",
                write=(0x5E, 1),
            )
            stop(
                0x2294,
                "Wait for a key",
                "The lower bank polls for the next contact. Compare the return through $2296 after a damaged block in p12-wait-reject.",
                dest=0x0F10,
            )

    if name == "layout-edit-full":
        stop(
            0x2633,
            "The end reaches page fourteen",
            "After 3,415 accepted letters the next increment reaches $0E00.",
            read=(0x82, 14),
        )
        stop(
            0x2637,
            "Reject this character",
            "XOR $0E sets W1. Skip the store at $2640 by taking the diagnostic path.",
            dest=0x2639,
        )
        report(1)
        return
    if name in {"layout-clamp", "layout-before-clamp", "layout-recall"}:
        end = {
            "layout-before-clamp": 0x9FF,
            "layout-clamp": 0xA00,
            "layout-recall": 0xDFF,
        }[name]
        proposed = end + 0x400
        clamp = proposed >= 0xE00
        stop(
            0x26F2,
            "Cold start",
            "Before EDIT the proposal is $04A8. It fits below $0E00.",
            dest=0x26F4,
            acc=0xF6,
        )
        stop(
            0x26EB,
            "End of typed text",
            f"The first free cell is ${end:04X}. Add four pages to move the text out of the translator’s way.",
            read=(0x6A, end >> 8),
        )
        stop(
            0x26F2,
            "Test the proposed end",
            f"Adding $F2 to the page of ${proposed:04X} "
            + (
                "carries. Set the end to $0E00."
                if clamp
                else "leaves W2 clear. Keep $0DFF."
            ),
            acc=((proposed >> 8) + 0xF2) & 255,
            dest=0x26F6 if clamp else 0x26F4,
        )
        if clamp:
            stop(
                0x26FA,
                "Zero the low byte",
                "The preceding store wrote $0E and cleared ACC. The second store completes $0E00.",
                write=(0x6B, 0),
            )
        stop(
            0x20AB,
            "Save the upper bound",
            "Copy the low byte from pointer two to pointer fourteen before the backwards move.",
            write=(0x83, 0 if clamp else 255),
        )
        stop(
            0x270C,
            "After the move",
            "Pointer two now addresses "
            + (
                "$00A9. Only one byte is free."
                if name == "layout-recall"
                else "$04A8. The 1,024-byte gap is intact."
            ),
            dest=0x0F91,
        )
        if name == "layout-recall":
            stop(
                0x21EB,
                "Translate BEGIN",
                "Append $8B in the gap between the output and unread input.",
                acc=139,
            )
            stop(
                0x223F,
                "Use the last cell",
                "Store at $00A8 before advancing pointer nine.",
                write=(168, 139),
            )
            stop(
                0x21F8,
                "Cursors meet",
                "Both cursors are at $00A9. W1 is clear, so do not return.",
                dest=0x21FA,
            )
            stop(
                0x21FA,
                "Bias the code",
                "Add one to the zero left by the branch. This changes TOO BIG to RECALL.",
                acc=0,
            )
            report(0, True)
        return

    # Use the actual pair of reads and the return to the correct caller.
    # A pointer offset can also occur earlier during translation.
    top, end, test, dest = {
        "layout-fit": (0xF1, 0xEF, 0x20C1, 0x20C3),
        "layout-first": (0xF3, 0xF3, 0x225A, 0x225D),
        "layout-pair": (0xF6, 0xF6, 0x2168, 0x2173),
        "layout-byte": (0xFA, 0xFA, 0x20C1, 0x20C8),
        "layout-full": (0xFB, 0xFC, 0x225A, 0x225D),
        "layout-algol": (0xEF, 0xEC, 0x20C1, 0x20C3),
        "layout-algol-byte": (0xF0, 0xF0, 0x20C1, 0x20C8),
        "layout-algol-pair": (0xF6, 0xF7, 0x2168, 0x2173),
    }[name]
    candidates = [
        i
        for i, row in enumerate(rows)
        if row[:2] == [test, dest]
        and i >= 11
        and rows[i - 5][0] == 0x220E
        and rows[i - 5][-1] == top
        and rows[i - 3][0] == 0x2211
        and rows[i - 3][-1] == end
        and rows[i - 11][0] == 0x2200
        and rows[i - 11][-1] == 15
        and rows[i - 9][0] == 0x2203
        and rows[i - 9][-1] == 15
    ]
    if len(candidates) != 1:
        raise ValueError(
            f"{name} expected one specific stack comparison, found {candidates}"
        )
    i = candidates[0]
    start, committed, note = {
        0x20C1: (
            0x20BC,
            0,
            "Decrement the stack before testing. No byte has been written there yet.",
        ),
        0x2168: (
            0x215B,
            1,
            "Write the low byte first, then decrement the stack a second time before testing.",
        ),
        0x225A: (
            0x2251,
            1,
            "Store through pointer three, then increment and test against the stack.",
        ),
    }[test]
    first = next(j for j in range(i - 1, i - 90, -1) if rows[j][0] == start)
    mark(first, "Order of writes", note)
    writes = [j for j in range(first, i) if rows[j][0] == 0x223F]
    if len(writes) != committed:
        raise ValueError(f"{name} unexpected write order")
    if committed:
        cell = 0xF00 + (top + 1 if test == 0x2168 else end - 1)
        address, _, _, value = rows[writes[0]][-4:]
        if address != cell:
            raise ValueError(f"{name} wrong cell before check")
        mark(
            writes[0],
            "Already written",
            f"The store of ${value:02X} at ${cell:04X} precedes the limit test.",
        )
    mark(
        i - 5,
        "Stack offset",
        f"Both high bytes are $0F. The stack points to $0F{top:02X}.",
    )
    mark(
        i - 3,
        "Workspace offset",
        f"Pointer three is $0F{end:02X}. Subtract the stack offset from ${end:02X}.",
    )
    if top > end:
        mark(
            i,
            "Space remains",
            f"The subtraction borrows. W2 is clear. The distance is {top - end} bytes.",
        )
        row = rows[i + 15]
        if row[0] != 0x223F or row[-5:-2] != [1, 0xF00 + top, 255] or row[-1] != 11:
            raise ValueError(f"{name} missing marker")
        mark(
            i + 15,
            "Commit the marker",
            f"The successful push writes $0B at $0F{top:02X}.",
        )
    else:
        mark(
            i,
            "Stack collision",
            "W2 is set. "
            + (
                "The two addresses coincide."
                if top == end
                else "Pointer three is one byte above the stack."
            ),
        )
        report(2)
