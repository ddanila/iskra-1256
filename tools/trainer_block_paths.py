"""Link a cold TAPE or RECORD to the byte and the flags it consumes."""

from . import trainer_block
from . import trainer_record_end as ending
from .reading_stops import ordered_stops

GROUP = trainer_block.GROUP


def guide_block(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    protected = name == "p12-protected"
    saving = name == "p12-record-algol"
    last_write = name in ending.CASES
    bad_frame = name == "p12-separator"
    bad_sum = name == "p12-checksum"
    writing = protected or saving or last_write
    fortran = name == "p12-load-fortran"
    stopped = name in {"p12-drive", "p12-interface"}

    def io(pc, cmd, answer, data, title, note):
        row = stop(pc, title, note, acc=cmd)
        if (
            row[2] != 5
            or row[7:9] != [8, data]
            or row[4] & 511 != (256 | answer if answer else 0)
        ):
            raise ValueError(f"{name} changed device eight reply at {pc:04X}")

    io(
        0x1618,
        0,
        2,
        0,
        "Select device eight",
        "OUT holds eight. The CPU sends command zero after printing the command name.",
    )
    stop(
        0x1504,
        "Choose RECORD" if writing else "Choose TAPE",
        "BF is $11. The XOR with $10 gives one."
        if writing
        else "BF is $10. The XOR sets W1 for LOAD, with A2 about to receive zero.",
        dest=0x150F if writing else 0x1506,
    )
    if writing or bad_frame or name == "p12-load-algol":
        stop(
            0x1F3D,
            "Request rewind",
            "Bit one of the first extended status is clear. Send $0F through command $0B.",
            dest=0x1F3F,
        )
        if not bad_frame:
            stop(
                0x1F49,
                "Still moving",
                "Bit three of the $0F input keeps this loop running.",
                dest=0x1F43,
            )
        stop(
            0x1F49,
            "Motion stopped",
            "The same test now falls through. Delay one interval and retest ready.",
            dest=0x1F4B,
        )
    else:
        stop(
            0x1F3D,
            "At the beginning",
            "The first status has bit one set. Skip rewind but still wait for the drive to settle.",
            dest=0x1F4B,
        )
    if last_write:
        guide_end(name, stop, rows)
    elif saving:
        ending.verify_delays(rows)
        guide_save(stop, io)
    elif protected:
        io(
            0x1515,
            15,
            2,
            0x13,
            "Read the interlock",
            "The command completes with two. IN is $13, carrying ready, beginning and write protection.",
        )
        stop(
            0x1519,
            "Refuse the write",
            "Mask $10 gives a nonzero result, clearing W1. No command eight is sent.",
            dest=0x151B,
        )
        stop(
            0x151D,
            "Print 0144",
            "The diagnostic argument $64 is octal 0144. Return to the jump at $151F.",
            dest=0xD82,
            acc=0x64,
        )
    else:
        io(
            0x1580,
            12,
            1,
            0,
            "Request the separator",
            "The starting reply is one. The firmware reads extended status before asking for completion.",
        )
        if name == "p12-drive":
            io(
                0x1F53,
                15,
                2,
                0,
                "The interface answers",
                "W1 is set for a reply. IN is zero because the drive has dropped ready.",
            )
            stop(
                0x1F59,
                "Report the drive fault",
                "Masking with one sets W1 on zero. Call $0115 without polling command four.",
                dest=0x1F5B,
            )
        elif name == "p12-interface":
            io(
                0x1F53,
                15,
                2,
                9,
                "Ready and moving",
                "The sixth request still succeeds. The input has bits zero and three set.",
            )
            io(
                0x1561,
                4,
                0,
                0,
                "Lose the interface",
                "No reply to the seventh request. IO clears W1. ANDI at $1562 will set W1 again.",
            )
            stop(
                0x1564,
                "Take slot zero",
                "The masked reply is zero. Use the first offset at $1566.",
                dispatch=(0x1566, 0x6A),
            )
            stop(
                0x156A,
                "Reach the same diagnostic",
                "Call $0115 from the poll instead of from the drive test.",
                dest=0x115,
            )
        if bad_sum or bad_frame:
            guide_retries(stop, bad_sum)
        elif stopped:
            stop(
                0x122,
                "Remember 0143",
                "Store one in A3 after the diagnostic.",
                write=(0x1B, 1),
            )
            stop(
                0x15BB,
                "End the attempt",
                "Zero minus one borrows. Skip the retry counter.",
                dest=0x156F,
            )
        else:
            if fortran:
                stop(
                    0x1564,
                    "Poll again",
                    "Status one gives the offset at $1567. The dispatch clears ACC before the store to B0.",
                    dispatch=(0x1567, 0x5B),
                )
                stop(
                    0x155B,
                    "Change the working byte",
                    "The second entry stores zero at $0020. A fresh ready test precedes the second poll.",
                    write=(0x20, 0),
                )
            stop(
                0x1564,
                "Complete the separator",
                "Status two gives $156F. Clear both flags before returning to the payload loop.",
                dispatch=(0x1568, 0x6F),
            )
            stop(
                0x15A5,
                "Write the first byte",
                "The first $0D request supplies zero after its completion poll. A2 is zero, so the byte goes to RAM.",
                write=(0, 0),
            )
            stop(
                0x15D4,
                "Skip the working registers",
                "After $0017, set the offset to $1F before incrementing it.",
                dest=0x15D6,
            )
            stop(
                0x15A5,
                "Resume at B0",
                "The next incoming byte is one. Later polls can overwrite this location.",
                write=(0x20, 1),
            )
            byte = 0xA2 if fortran else 0x21
            stop(
                0x15A5,
                "Compare the saved programs",
                f"This image puts ${byte:02X} at $00AD. The other language supplies a different byte at the same address.",
                write=(0xAD, byte),
            )
            stop(
                0x15A5,
                "Finish RAM",
                "This is the final payload byte. The offset wraps and the page advances to $10.",
                write=(0xFFF, 0),
            )
            checksum = 0xC6 if fortran else 0x60
            stop(
                0x15AC,
                "Read the checksum",
                f"The last received byte in A4 is ${checksum:02X}. Compare it with the running sum in A5.",
                read=(0x1C, checksum),
            )
            stop(
                0x15AF,
                "Accept the sum",
                "Subtracting one from zero borrowed. W2 is clear and the caller also sees W1 clear.",
                dest=0x15B1,
            )
            stop(
                0x15B6,
                "Print END OF FILE",
                "Select token $CF by adding $BD to $12. The next physical contact is DISPLAY.",
                acc=0x12,
                dest=0xD89,
            )
    stop(
        0x150C,
        "Return to the keyboard",
        "Dispatch through $150E to $0F10 with ACC zero.",
        dispatch=(0x150E, 0x10),
    )
    if not writing and not stopped and not bad_frame:
        stop(
            0x2919,
            "Run the loaded program",
            "DISPLAY reaches the execution directory in П9. No source was typed into this machine.",
        )


def guide_save(stop, io):
    stop(
        0x1519,
        "Permit the write",
        "The drive is ready with a clear write-protect bit. Send motion four.",
        dest=0x1521,
    )
    stop(
        0x14DE,
        "Allow five intervals",
        "A4 receives five. Each pass through the outer counter waits for 65,536 inner increments.",
        acc=5,
    )
    stop(
        0x152B,
        "Read address zero",
        "Send the first byte with command eight. The offset advances before the request.",
        read=(0, 0),
    )
    io(
        0x1535,
        8,
        1,
        0,
        "Start the block",
        "OUT is zero. Reply one starts the operation. Completion requires a separate status request.",
    )
    stop(
        0x155B,
        "Store the reply",
        "B0 at $0020 receives one. A busy poll could change this value before the firmware records it.",
        write=(0x20, 1),
    )
    stop(
        0x15D4,
        "Exclude A0 through A7",
        "Advance directly from $0017 to $0020 so the live page, offset and sum are not sent.",
        dest=0x15D6,
    )
    stop(
        0x1541,
        "Include B0",
        "Read one from $0020 as the twenty-fifth byte. This block includes the live reply.",
        read=(0x20, 1),
    )
    stop(
        0x1541,
        "Last RAM byte",
        "Read the byte at the end of page fifteen. A7 wraps and A6 reaches $10.",
        read=(0xFFF, 0),
    )
    stop(
        0x154A,
        "Append the checksum",
        "A5 holds $60. It travels through the same command-nine sender as the continuation bytes.",
        read=(0x1D, 0x60),
    )
    stop(0x09EC, "Send the sum", "Command nine transfers $60 on OUT.", acc=9)
    stop(
        0x1553,
        "Select comparison",
        "After stopping the writer pass one to $1572. This time A2 will block RAM replacement.",
        acc=1,
        dest=0x1572,
    )
    stop(
        0x1599,
        "Skip the store",
        "Zero minus one borrows. Fall through to the compare path.",
        dest=0x159B,
    )
    stop(
        0x159B,
        "Read B0 again",
        "The RAM value one agrees with the byte in A4. The short TAP adapter fails here instead.",
        read=(0x20, 1),
    )
    stop(
        0x159B,
        "Verify the final byte",
        "The comparison has reached $0FFF without a mismatch.",
        read=(0xFFF, 0),
    )
    stop(
        0x15AF,
        "Accept the sum",
        "Both A4 and A5 are $60. W2 is clear after subtracting one from the difference.",
        dest=0x15B1,
    )
    stop(
        0x1557,
        "Finish RECORD",
        "The diagnostic path has printed END OF FILE and cleared W1. Do not retry.",
        dest=0x1559,
    )


def guide_retries(stop, bad_sum):
    stop(
        0x15A5,
        "Write before validation",
        "The first byte is stored before the firmware can check the whole block.",
        write=(0, 0),
    )
    stop(
        0x15A5,
        "Cross the register gap",
        "The twenty-fifth byte goes to $0020. The next frame is the first one after this position.",
        write=(0x20, 1),
    )
    if bad_sum:
        stop(
            0x15A5,
            "End of payload",
            "Even the last destination has been written before checksum comparison.",
            write=(0xFFF, 0),
        )
        stop(
            0x15AC,
            "Read the damaged sum",
            "The saved $60 has been incremented to $61. No payload byte changed.",
            read=(0x1C, 0x61),
        )
        stop(
            0x15AD,
            "Subtract the running sum",
            "The payload still sums to $60. Subtracting one from the difference will give zero without borrow.",
            read=(0x1D, 0x60),
        )
        stop(
            0x15AF,
            "Reject the sum",
            "W2 is set. Return failure even though the arithmetic result is zero.",
            dest=0x156C,
        )
    else:
        stop(
            0x1564,
            "Reject the next frame",
            "The next poll returns three. Use $1569 to select failure without exchanging the input.",
            dispatch=(0x1569, 0x6C),
        )
        stop(
            0x158D,
            "Leave the byte loop",
            "W1 is set before the next store. No byte from this frame goes to $0021.",
            dest=0x15B1,
        )
    for count in range(3):
        stop(
            0x15BD,
            f"Check attempt {count + 1}",
            f"The retry counter is {count}. Compare with two before incrementing.",
            read=(0x18, count),
        )
        if count < 2:
            stop(
                0x150A,
                "Repeat TAPE",
                "W1 set calls the whole reader again, including its initial rewind test.",
                dest=0x1506,
            )
    stop(
        0x15C6,
        "Stop playback",
        "On the third failure the cleanup calls the same checksum routine again.",
        dest=0x15A8,
    )
    stop(
        0x15AF,
        "Discard the comparison",
        "The cleanup result goes unused. The caller has already chosen the diagnostic.",
        dest=0x156C,
    )
    stop(
        0x15CA,
        "Print 0145",
        "The diagnostic uses $65. Earlier stores remain in RAM.",
        acc=0x65,
        dest=0xD82,
    )


def guide_end(name, stop, rows):
    case = ending.CASES[name]
    redirected = case["messages"] == 2
    if redirected:
        # Check the whole interval between calls, including the absence of
        # any intervening re-selection of device eight.
        first, second = [i for i, row in enumerate(rows) if row[0] == 0x11F]
        commands = [
            (row[0], row[3] & 255, row[7], row[8], row[9], row[4] & 511)
            for i in range(first, second)
            if (row := rows[i])[2] == 5
        ]
        if commands[-7:] != [
            (0x0C1F, 0, 5, 0, 5, 258),
            (0x0C25, 4, 5, 0, 5, 258),
            (0x0C38, 9, 5, 0, 1, 258),
            (0x1F62, 11, 5, 0, 0, 258),
            (0x1F53, 15, 5, 0, 0, 258),
            (0x1F62, 11, 5, 0, 8, 258),
            (0x1F62, 11, 5, 0, 15, 258),
        ]:
            raise ValueError(f"{name} changed device after the first 0143")
    stop(
        0x1541,
        "Take the last payload byte",
        "The page is $0F and A7 is $FF. The next increment reaches the checksum page.",
        read=(0xFFF, 0),
    )
    if not case["readback"]:
        stop(
            0x1F5B,
            "Lose ready before the sum",
            "The final payload request has started. The drive reports zero on IN before the completion poll.",
            dest=0x115,
        )
        stop(
            0x11F,
            "One 0143",
            "The handler sets A3 and both flags before it returns.",
            acc=0x63,
            dest=0xD82,
        )
        stop(
            0x09EF,
            "Return from the byte sender",
            "The saved address is $1548. Its jump preserves W1.",
            dest=0x1548,
        )
        stop(
            0x1538,
            "Use the error flag",
            "W1 is still set. Return directly to the keyboard with no checksum or verification.",
            dest=0x150C,
        )
        return
    stop(
        0x154A,
        "Take the checksum",
        "The cold recording contains one at B0. Its sum is $22.",
        read=(0x1D, 0x22),
    )
    stop(
        0x154B,
        "Change the return address",
        "Use the same sender but push $154D instead of $1548.",
        dest=0x9E8,
        acc=0x22,
    )
    if redirected:
        if name == "p12-end-poll":
            stop(
                0x156A,
                "Time out on the sum",
                "Ready was still set. A missing completion reply takes the zero slot.",
                dest=0x115,
            )
        else:
            stop(
                0x1F5B,
                "Lose ready on the sum",
                "The transfer request was accepted. The next $0F says the drive is offline.",
                dest=0x115,
            )
        stop(
            0x11F,
            "First 0143",
            "Print the error. The console routine selects device five before sending each character.",
            acc=0x63,
            dest=0xD82,
        )
        stop(
            0x0C1F,
            "Select the CRT",
            "Command zero selects device five. Nothing reselects eight after the message.",
            acc=0,
        )
        stop(
            0x0122,
            "Remember the first error",
            "The diagnostic ends with cursor home. A3 holds one across the following delay.",
            write=(0x1B, 1),
        )
        if name == "p12-end-poll":
            stop(
                0x156E,
                "Return from the timeout",
                "After $0115 the timeout slot falls through to one minus one. Return with W1 and W2 set.",
                dest=0x9EF,
            )
        stop(
            0x09EF,
            "Return to the checksum caller",
            "The caller never tests the two flags.",
            dest=0x154D,
        )
        r = stop(
            0x154D,
            "Replace the error flags",
            "ADDK produces one from zero, clearing both carries. The delay uses the result.",
            acc=0,
        )
        if (r[3] & 1023, r[4] & 1023) != (768, 1):
            raise ValueError(f"{name} expected both carries to be overwritten")
    else:
        stop(
            0x154D,
            "Finish the sum",
            "The poll succeeded. Add one to set up the settling delay.",
            acc=0,
        )
    stop(
        0x1550,
        "Issue stop write",
        "Send motion zero through command $0B. This caller does not test the reply.",
        acc=0,
        dest=0x1F5E,
    )
    if redirected:
        stop(
            0x1F62,
            "Send stop write to the CRT",
            "OUT is zero. Device five receives command $0B and the model answers two. The drive sees nothing.",
            acc=11,
        )
    elif name == "p12-end-stop":
        r = stop(
            0x1F62,
            "Lose the stop reply",
            "The sum is complete. The interface stops answering at command $0B.",
            acc=11,
        )
        if r[4] & 511:
            raise ValueError("Unexpected stop response")
    stop(
        0x1553,
        "Try verification",
        "Enter the reader with A2 about to receive one.",
        dest=0x1572,
        acc=1,
    )
    if name == "p12-end-verify":
        stop(
            0x1580,
            "Reach playback",
            "The drive still answered the rewind checks. It drops ready on the separator request.",
            acc=12,
        )
    if redirected:
        stop(
            0x1F53,
            "Read status from the CRT",
            "Device five answers $0F with two and IN zero in this model. The firmware tests the low bit of IN.",
            acc=15,
        )
    stop(
        0x1F5B,
        "Reject the readback",
        "Zero from the CRT looks like a clear ready bit. The handler also sends stop and rewind to device five."
        if redirected
        else "Device eight has supplied zero on IN. The low bit is clear, so the handler reports 0143.",
        dest=0x115,
    )
    stop(
        0x11F,
        "Second 0143" if redirected else "One 0143",
        "Home returns the cursor to the same location. Count the diagnostic calls separately from the visible lines.",
        acc=0x63,
        dest=0xD82,
    )
    stop(
        0x15BB,
        "End without retrying",
        "A3 is one, so zero minus A3 borrows and exits without incrementing A0.",
        dest=0x156F,
    )
    stop(
        0x1557,
        "Leave RECORD",
        "The caller now sees W1 clear. The whole operation ran only once.",
        dest=0x1559,
    )
