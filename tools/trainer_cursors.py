"""Keyboard evidence for two ways of treating workspace bytes as program tags."""

from .reading_stops import ordered_stops
from .trainer_calls import display

CURSORS = {"Resuming a local call", "Computed GO TO and the cursor"}


def guide_cursors(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    family, _, variant = name.partition("-")
    if family == "index":
        computed(variant, rows, stop)
    else:
        resume(variant, rows, stop)


def computed(variant, rows, stop):
    halt = variant.startswith(("stop", "spaces"))
    device = {
        "input": (0x6F, 1),
        "key": (0x6F, 1),
        "redirect": (0x71, 0xE7),
        "other-key": (0x71, 0xE7),
        "redirect-again": (0x73, 0xE7),
    }.get(variant)
    target, value = device or ((0x50, 0x24) if halt else (0x40, 0x86))
    if halt:
        stop(
            0x0F61,
            "Save the dollar sign",
            "At the end of entry the two dollar keys write $24 twice to key_code.",
            write=(0x50, 0x24),
        )
        stop(
            0x0F61,
            "Last text key",
            "DISPLAY takes a different path, leaving this second copy intact.",
            write=(0x50, 0x24),
        )
    stop(
        0x366F,
        "Add the mode",
        f"Pointer two has reached ${target + 0x7E:04X}. Load $80 and pass it to the first increment.",
        read=(0x38, 128),
    )
    stop(
        0x2002,
        "Discard the first carry",
        f"The preceding ADD wrapped to ${target - 2:02X}. Only the carry from adding one here could increment the high byte.",
        write=(0x6B, target - 1),
        acc=target - 2,
    )
    stop(
        0x2002,
        "Finish the skip",
        f"One more increment puts the cursor at ${target:04X}.",
        write=(0x6B, target),
    )
    stop(
        0x2133,
        "Read the workspace",
        f"This fetch sees ${value:02X} at ${target:04X}. The interpreter will classify it as a program byte.",
        read=(target, value),
    )
    if halt:
        stop(
            0x3572,
            "A dollar sign means STOP",
            "Use low digit four to read the $A2 offset.",
            dispatch=(0x3578, 0xA2),
        )
        stop(
            0x35A5,
            "Retreat the cursor",
            "The saved address now points back to key_code instead of a STOP in the program.",
            dest=0x2069,
        )
        stop(
            0x35AA,
            "Announce STOP",
            "Code $0F prints as 0017. The output statement was never reached.",
            acc=15,
        )
        return
    if device:
        if target == 0x6F:
            stop(
                0x2133,
                "Next pointer",
                "The next execution byte comes from the low half of pointer five, $E5 in this recording.",
                read=(0x71, 0xE5),
            )
        code = 5 if value == 1 else 7
        stop(
            0x3897,
            "Device operation",
            f"The $E{code} byte selects the shared entry for device operations.",
            dest=0x38C4,
            acc=code,
        )
        stop(
            0x38C5,
            "Select the unit",
            f"The interpreter records unit {code} at $45. It has not yet asked for a numeric field.",
            write=(0x45, code),
        )
        if any(row[0] == 0x3D37 for row in rows):
            raise ValueError(f"{variant} entered numeric input")
    else:
        stop(
            0x366F,
            "Second class six",
            "The execution_code cell still contains $86. Add $80 again, now to $0042.",
            read=(0x38, 128),
        )
        stop(
            0x2002,
            "Back in the list",
            "The second skip reaches the spelling of 2. Compare index-one.",
            write=(0x6B, 0xC4),
        )
        stop(
            0x20AB,
            "Use the last target",
            "The last list entry sets the cursor to $00F0 for either value of I.",
            write=(0x6B, 0xF0),
        )
    stop(
        0x0CE3,
        "Pause on row fifteen",
        "The printer gate is clear. Output stops before the next character and console_mode becomes zero.",
        write=(0x60, 0),
    )
    if variant in ("resume", "resume-two"):
        stop(
            0x10EE,
            "Another DISPLAY",
            "No echo, so clear the last row and the rest of the screen before resuming.",
            dest=0x10F0,
        )
        stop(
            0x35AA,
            "Program stop",
            "The formatted three has now gone to the CRT.",
            acc=15,
        )
    if variant.endswith("key"):
        for key in ["1", "space"]:
            stop(
                0x0D82,
                "Reject " + key,
                "Still in execution state two, the keyboard reports 0032. No field consumes the key.",
                acc=26,
            )


# Low byte of the first address given to W, followed by the first
# new low byte that the scanner actually accepts as a class-eight tag.
ALLOCATIONS = {
    "two": (0x46, 0x85),
    "late": (0x4A, 0x83),
    "pair": (0x45, 0x84),
    "space": (0x47, 0x86),
    "zero": (0x4B, 0x80),
    "moved-zero": (0x4B, 0x80),
    "four": (0x4F, 0x84),
    "first": (0x42, 0x85),
    "reverse": (0x46, 0x89),
    "assigned": (0x4B, 0x80),
    "no-output": (0x3D, None),
    "group": (0x47, None),
}


def resume(variant, rows, stop):
    first, tag = ALLOCATIONS[variant]
    late = variant == "late"
    paired = variant in ("pair", "moved-zero")
    link = 0x10A if late else 0xC9 if paired else 0xCB
    low = link & 255
    body = 0xF0 if late else 0xFE if paired else 0x100
    stop(
        0x223F,
        "Bind W",
        f"Write the low byte of $01{first:02X} at ${link:04X}. This is part of an address.",
        write=(link, first),
    )
    if variant == "group":
        stop(
            0x20AB,
            "Evaluate F",
            "Parentheses force evaluation first. F starts at $00DA.",
            write=(0x6B, 0xDA),
        )
        stop(
            0x3A21,
            "Read three",
            "F has stored its result. Bind it before entering P.",
            dest=0x32BD,
        )
    else:
        stop(
            0x3BCB,
            "Pass a function name",
            "The class-four test routes the bare name through the pending formal.",
            dest=0x3BDC,
        )
        stop(
            0x20AB,
            "Run P first",
            f"Enter P at ${body:04X} before binding T.",
            write=(0x6B, body & 255),
        )
        stop(
            0x32DC,
            "Unset result",
            "The class-four return requests a value that F never stored. Report 0102.",
            dest=0x34C6,
        )
        display(stop)
    stop(
        0x3C96,
        "Delayed binding" if variant != "group" else "Bind the value",
        "Pop the actual and formal addresses. The next body search uses pointer four.",
    )
    if not tag:
        stop(
            0x20AB,
            "Find P",
            f"The formal still positions the search to reach ${body:04X}.",
            write=(0x6B, body & 255),
        )
        stop(
            0x35AA,
            "Stop after output",
            "A contains "
            + ("three from F." if variant == "group" else "zero after the error."),
            acc=15,
        )
        return
    last_z = variant in ("first", "reverse")
    origin = 0xC2 if last_z else link - 1
    found = 0xC8 if last_z else 0x10C if late else 0xD0 if paired else 0xD2
    byte = 0x82 if last_z else 0x8B if late else 0x84
    stop(
        0x3A61,
        "The last displayed name",
        f"The last reference was {'Z' if last_z else 'W'}. Pointer four is at ${origin:04X}, so the search starts there.",
        dest=0x2A92,
    )
    stop(
        0x2133,
        "Read the high byte",
        "The first byte belongs to the address of the displayed variable. It is below $80, so advance by one.",
        read=(origin, 1),
    )
    stop(
        0x2133,
        "Next class-eight byte",
        f"The scanner accepts ${byte:02X} at ${found:04X}. The original body was at ${body:04X}.",
        read=(found, byte),
    )
    stop(
        0x20AB,
        "Move the execution cursor",
        "The found address becomes pointer two.",
        write=(0x6B, found & 255),
    )
    if not last_z:
        stop(
            0x3A61,
            "Search again",
            "The marker still requests a body. Eventually the scan reaches W’s declaration from the preceding local.",
        )
    stop(
        0x360D,
        "Declare W again",
        "Selector two allocates another fresh slot. Its address replaces the previous one in the same declaration.",
        dispatch=(0x3611, 0x43),
    )
    stop(
        0x223F,
        "New low byte",
        f"The address written at ${link - 1:04X} now ends in ${tag:02X}. A scan starting one byte earlier can accept this as a tag.",
        write=(link, tag),
    )
    stop(
        0x2133,
        "Read the new address",
        "The high byte is still one. Compare the next read with the low byte just written.",
        read=(link - 1, 1),
    )
    stop(
        0x2133,
        "An address becomes a tag",
        f"The read at ${link:04X} sees ${tag:02X} in the range $80 through $8F.",
        read=(link, tag),
    )
    stop(
        0x20AB,
        "Enter the link",
        f"The cursor receives ${link:04X} itself, not the address stored there.",
        write=(0x6B, low),
    )
    stop(
        0x360D,
        "Interpret the low nibble",
        f"Selector {tag & 15} uses slot ${0x360F + (tag & 15):04X}.",
        acc=tag & 15,
    )
    if variant in ("two", "first", "four", "pair"):
        stop(
            0x223F,
            "Reach $018F",
            "A later allocation supplies $8F as the low address byte.",
            write=(link, 0x8F),
        )
        stop(
            0x2133,
            "Read selector fifteen",
            "$8F is the last byte accepted by the scanner.",
            read=(link, 0x8F),
        )
        stop(
            0x3603,
            "No control byte",
            "Nine minus fifteen borrows in the low nibble. Skip the control read.",
            dest=0x360C,
        )
        stop(
            0x360D,
            "Last slot",
            "Offset $DA at $361E goes to the three-byte skip.",
            dispatch=(0x361E, 0xDA),
        )
        stop(
            0x203B,
            "Skip three",
            f"After the tag, add three to ${link + 1:04X}.",
            write=(0x6B, low + 4),
        )
    if late:
        stop(
            0x2088,
            "Unequal pages",
            "The comparison now sees $2058 and $0000 as its pointer pair. $20 minus zero gives ACC $20 with both carries.",
            dest=0x3B23,
            acc=32,
        )
        stop(
            0x3B23,
            "Take the copy path",
            "W1 is set. Copy pointer thirteen to twelve.",
            dest=0x3B25,
        )
    if variant in ("zero", "moved-zero", "space", "assigned"):
        stop(
            0x3BCB,
            "Repeat the bare call",
            "The scan returns to the call site.",
            dest=0x3BDC,
        )
        stop(
            0x32DC,
            "Another 0102",
            "Again F has no result. Stop at the next wait.",
            dest=0x34C6,
        )
    else:
        stop(
            0x20ED,
            "TOO BIG",
            "The growing storage area meets the descending stack. The diagnostic is 0013 and RUN follows.",
            acc=0,
        )
