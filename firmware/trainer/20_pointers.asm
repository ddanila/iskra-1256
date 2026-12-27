; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Two-byte pointers and the descending byte stack
; ===============================================
;
; Pairs begin at $66 + 2 × selector, high byte first on page zero.
; At runtime pointer zero descends from $0FFF. Pointer three grows
; towards it. $2200 compares them at different points in each write.
; Read firmware/capacity.md for successful and interrupted writes.
; The auxiliary stack here is in RAM. CALL and RET use the CPU stack.
;
; All four byte increment and decrement helpers leave ACC zero and
; W1/W2 from the last arithmetic operation. If the low byte wrapped,
; the flags are those of the high-byte adjustment. A0 and the page
; latch change in the indirect versions at $2014 and $2059.

; Focus · Pointer pairs · Split source and destination indices before copying both bytes.
.org $2000

; $366F can supply $80. In index-one, $BE + $80 gives $3E.
; $2002 overwrites both carry flags, so $2003 sees $3E + 1 and
; leaves the page alone. The following increment reaches $0040.
; Contract · Add ACC to the low byte of pointer two, truncating to eight bits. Increment that result and propagate only the second carry to $6A. Return with ACC zero. With ACC zero on entry this is a normal 16-bit increment.
advance_pointer_two:
    ADD [pointer_2_low]       ; 2000 +Я
    ADDK.ST 1                 ; 2002 +К↑
    BW2 .carry                ; 2003 УП2
    RET                       ; 2005 ВВ

.carry:
    ADD [pointer_2_high]      ; 2006 +Я
    ADDK.ST 1                 ; 2008 +К↑
    RET                       ; 2009 ВВ

; observed · Increment $68:$69
; Advance pointer one. In translation this moves to the next grammar byte.
; Contract · Advance pointer one at $68:$69. A wrap changes the page used by the translation reader.
advance_pointer_one:
    ADD [pointer_1_low]       ; 200A +Я
    ADDK.ST 1                 ; 200C +К↑
    BW2 .carry                ; 200D УП2
    RET                       ; 200F ВВ

.carry:
    ADD [pointer_1_high]      ; 2010 +Я
    ADDK.ST 1                 ; 2012 +К↑
    RET                       ; 2013 ВВ

; Contract · ACC identifies the low-byte cell on page zero. Increment it and propagate carry to the preceding cell.
increment_pointer:
.scope
.reg pair_cell, A0
    ST pair_cell              ; 2014 ↑А
    PAGE                      ; 2015 УСМ
    ADD [pair_cell]           ; 2016 +(А)
    ADDK.ST 1                 ; 2017 +К↑
    BW2 .carry                ; 2018 УП2
    RET                       ; 201A ВВ

.carry:
    ADD pair_cell             ; 201B +А
    SUBK.ST 1                 ; 201C −К↑
    ADD [pair_cell]           ; 201D +(А)
    ADDK.ST 1                 ; 201E +К↑
    RET                       ; 201F ВВ
.endscope

; Contract · Advance pointer four through the low-byte address at $6F. The shared helper uses A0.
advance_pointer_four:
    ADDI pointer_4_low        ; 2020 +С
    CALL increment_pointer    ; 2022 ПВ
    RET                       ; 2024 ВВ

; Contract · Advance the descending stack pointer after a read. Its low byte is at $67.
advance_stack_pointer:
    ADDI pointer_0_low        ; 2025 +С
    CALL increment_pointer    ; 2027 ПВ
    RET                       ; 2029 ВВ

; Contract · The first call folds incoming ACC into $6B before incrementing. The second call always starts at zero. With input $80 and pointer two at $0042 the two increments reach $00C4. Both calls return ACC zero.
advance_pointer_two_twice:
    CALL advance_pointer_two  ; 202A ПВ
    CALL advance_pointer_two  ; 202C ПВ
    RET                       ; 202E ВВ

; Contract · ACC holds a pointer number above a four-bit step. A0 keeps both fields. Form A1 = $67 + 2 × ACC.high. Select page zero and return the low byte in ACC without advancing the pointer. The two users at $2038 and $2049 apply the saved step.
fetch_pointer_low:
.scope
.reg pointer_and_step, A0
.reg pair_cell, A1
    ST pointer_and_step       ; 202F ↑А
    ADD.H pointer_and_step    ; 2030 +СА
    ADD.H pointer_and_step    ; 2031 +СА
    ADDI pointer_0_low        ; 2032 +С
    ST pair_cell              ; 2034 ↑А
    PAGE                      ; 2035 УСМ
    ADD [pair_cell]           ; 2036 +(А)
    RET                       ; 2037 ВВ

; Contract · ACC.H selects a pointer and ACC.L supplies the distance. Carry increments the adjacent high byte.
advance_pointer_by_digit:
    CALL fetch_pointer_low    ; 2038 ПВ
    ADD.L pointer_and_step    ; 203A +МА
    ST [pair_cell]            ; 203B ↑(А)
    BW2 .carry                ; 203C УП2
    RET                       ; 203E ВВ

.carry:
    ADD pair_cell             ; 203F +А
    SUBK.ST 1                 ; 2040 −К↑
    ADD [pair_cell]           ; 2041 +(А)
    ADDK.ST 1                 ; 2042 +К↑
    RET                       ; 2043 ВВ
.endscope

; Contract · With zero ACC add two to $6E:$6F modulo 65536. A0 holds $42. A1 ends at the low cell unless carry required a high update. Return with ACC and page zero.
advance_pointer_four_by_two:
    ADDI (4 << 4) | 2         ; 2044 +С
    CALL advance_pointer_by_digit ; 2046 ПВ
    RET                       ; 2048 ВВ

; Contract · ACC.H selects a pointer and ACC.L supplies the distance. Borrow decrements the adjacent high byte.
retreat_pointer_by_digit:
.scope
.reg pointer_and_step, A0
.reg pair_cell, A1
    CALL fetch_pointer_low    ; 2049 ПВ
    SUB.L pointer_and_step    ; 204B −МА
    ST [pair_cell]            ; 204C ↑(А)
    BW2 .done                 ; 204D УП2
    ADD pair_cell             ; 204F +А
    SUBK.ST 1                 ; 2050 −К↑
    ADD [pair_cell]           ; 2051 +(А)
    SUBK.ST 1                 ; 2052 −К↑

.done:
    RET                       ; 2053 ВВ
.endscope

; Contract · Zero ACC. Subtract two from $6C:$6D with borrow. A0 holds $32. A1 ends on the last changed byte. ACC and page return zero. The contents of the discarded pair remain in RAM.
retreat_pointer_three_by_two:
    ADDI (3 << 4) | 2         ; 2054 +С
    CALL retreat_pointer_by_digit ; 2056 ПВ
    RET                       ; 2058 ВВ

; Contract · ACC identifies the low-byte cell. Decrement it and propagate borrow to the preceding cell on page zero.
decrement_pointer:
.scope
.reg pair_cell, A0
    ST pair_cell              ; 2059 ↑А
    PAGE                      ; 205A УСМ
    ADD [pair_cell]           ; 205B +(А)
    SUBK.ST 1                 ; 205C −К↑
    BW2 .done                 ; 205D УП2
    ADD pair_cell             ; 205F +А
    SUBK.ST 1                 ; 2060 −К↑
    ADD [pair_cell]           ; 2061 +(А)
    SUBK.ST 1                 ; 2062 −К↑

.done:
    RET                       ; 2063 ВВ
.endscope

; Contract · Retreat pointer zero at $66:$67 to reserve the next stack byte.
retreat_stack_pointer:
    ADDI pointer_0_low        ; 2064 +С
    CALL decrement_pointer    ; 2066 ПВ
    RET                       ; 2068 ВВ

; Contract · Decrement pointer two through its low byte at $6B. Borrow propagates to $6A.
retreat_pointer_two:
    ADDI pointer_2_low        ; 2069 +С
    CALL decrement_pointer    ; 206B ПВ
    RET                       ; 206D ВВ

; observed · Convert A0 nibbles to two offsets from $66
; Contract · For ACC = $sd, set A1 to $66 + 2s and A0 to $66 + 2d. The pair offsets are on page zero. Return there with ACC zero. The last arithmetic flags come from adding $66 to twice d.
split_pair_offsets:
    ST A0                     ; 206E ↑А
    PAGE                      ; 206F УСМ
    ADD.H A0                  ; 2070 +СА
    ADD.H A0                  ; 2071 +СА
    ADDI pointer_0_high       ; 2072 +С
    ST A1                     ; 2074 ↑А
    ADD.L A0                  ; 2075 +МА
    ADD.L A0                  ; 2076 +МА
    ADDI pointer_0_high       ; 2077 +С
    ST A0                     ; 2079 ↑А
    RET                       ; 207A ВВ

; Contract · ACC selects two pairs. On page zero put the left cell offset in A1 and the right in A0. Return byte(right.high − left.high) after XOR with zero, so W1 reports equality. The subtraction carry does not survive XOR.
compare_pointer_high:
    CALL split_pair_offsets   ; 207B ПВ

; Contract · With ACC and page zero and cell offsets in A0 and A1, return byte(RAM[A0] − RAM[A1]). XOR zero sets W1 for equality and clears W2. Preserve offsets and memory.
compare_pointed_bytes:
    ADD [A0]                  ; 207D +(А)
    SUB [A1]                  ; 207E −(А)
    XORI $00                  ; 207F ДС
    RET                       ; 2081 ВВ

; observed · Check high bytes before comparing low bytes
; Equal page, left offset smaller. The subtraction borrows. BW2 clears
; ACC either way. SUBK 1 followed by ADDK 1 carries out of both digits.
; Otherwise $2094 adds one to zero and clears both carries. Across pages
; W1 compares only the low nibbles of the page numbers. W2 uses all bits.
; Contract · Packed ACC selects left and right pointers. A1 and A0 receive their offsets on page zero. For 4 KiB addresses W1 returns set when left < right. Unequal high bytes use right − left and return the difference. Equal high bytes compare left.low − right.low and return zero if less, one otherwise.
compare_pointer_order:
    CALL compare_pointer_high ; 2082 ПВ
    BW1 .compare_low_bytes    ; 2084 УП1
    ADD [A0]                  ; 2086 +(А)
; In the editor boundary trial the right page is $0D and the left
; page is $10. Subtraction gives $FD with W1 set and W2 clear.
    SUB [A1]                  ; 2087 −(А)
    RET                       ; 2088 ВВ

.compare_low_bytes:
    ADD A1                    ; 2089 +А
    ADDK.ST 1                 ; 208A +К↑
    ADD A0                    ; 208B +А
    ADDK.ST 1                 ; 208C +К↑
    ADD [A1]                  ; 208D +(А)
    SUB [A0]                  ; 208E −(А)
    BW2 .return_one           ; 208F УП2
    SUBK 1                    ; 2091 −К
    ADDK 1                    ; 2092 +К
    RET                       ; 2093 ВВ

.return_one:
    ADDK 1                    ; 2094 +К
    RET                       ; 2095 ВВ

; Contract · Compare the selected high bytes first. Only equal pages need a low-byte comparison.
compare_pointer_equality:
    CALL compare_pointer_high ; 2096 ПВ
    BW1 .compare_low_bytes    ; 2098 УП1
    RET                       ; 209A ВВ

.compare_low_bytes:
    ADD A1                    ; 209B +А
    ADDK.ST 1                 ; 209C +К↑
    ADD A0                    ; 209D +А
    ADDK.ST 1                 ; 209E +К↑
    CALL compare_pointed_bytes ; 209F ПВ
    RET                       ; 20A1 ВВ

; observed · Call $206E then copy two bytes from [A1] to [A0]
; Contract · ACC selects source in the high nibble and destination in the low. Copy high then low on page zero. A1 and A0 finish on the respective low cells. The final store returns ACC zero with both carries clear.
copy_pointer:
    CALL split_pair_offsets   ; 20A2 ПВ
    ADD [source_pair]         ; 20A4 +(А)
    ST [destination_pair]     ; 20A5 ↑(А)
    ADD destination_pair      ; 20A6 +А
    ADDK.ST 1                 ; 20A7 +К↑
    ADD source_pair           ; 20A8 +А
    ADDK.ST 1                 ; 20A9 +К↑
    ADD [source_pair]         ; 20AA +(А)
    ST [destination_pair]     ; 20AB ↑(А)
    RET                       ; 20AC ВВ

; Contract · ACC zero. Copy the program cursor at $6A:$6B to $6E:$6F and keep the original. A1 and A0 finish on the low cells, page and ACC zero.
copy_pointer_two_to_four:
    ADDI (2 << 4) | 4         ; 20AD +С
    CALL copy_pointer         ; 20AF ПВ
    RET                       ; 20B1 ВВ

; Contract · Packed selector $38 copies the two bytes of pointer three to pointer eight.
copy_pointer_three_to_eight:
    ADDI (3 << 4) | 8         ; 20B2 +С
    CALL copy_pointer         ; 20B4 ПВ
    RET                       ; 20B6 ВВ

; Contract · ACC zero. Set $6A:$6B to the saved cursor at $6E:$6F. The shared copy finishes with A1 = $6F, A0 = $6B, ACC zero and page zero.
copy_pointer_four_to_two:
    ADDI (4 << 4) | 2         ; 20B7 +С
    CALL copy_pointer         ; 20B9 ПВ
    RET                       ; 20BB ВВ

; Contract · B0 receives ACC. Reserve one byte below pointer zero, then compare pointer three with the new top. W2 set reports 0013 before storing, with the pointer already changed. Otherwise write B0, leaving the stack on that byte. A0 and A7 are scratch. Page and ACC return zero.
push_byte:
    ST B0                     ; 20BC ↑В
    CALL retreat_stack_pointer ; 20BD ПВ
    CALL compare_workspace_to_stack ; 20BF ПВ
; W2 set prevents even the first write. The reserved address is still in $66:$67.
    BW2 .stack_collision      ; 20C1 УП2
    ADDI pointer_0_high       ; 20C3 +С
    CALL write_pointed_byte   ; 20C5 ПВ
    RET                       ; 20C7 ВВ

.stack_collision:
    CALL report_pointer_limit ; 20C8 ПВ · layout-byte

; Contract · Save ACC in B0. Above $39 return with W2 clear. At or below it return byte(B0 − $30). The second addition sets W2 only for $30–39. W1 is the low carry of the last operation.
decode_digit:
    ST B0                     ; 20CA ↑В
    ADDI $39                  ; 20CB +С
    SUB B0                    ; 20CD −В
    BW2 .decode_digit_value   ; 20CE УП2
    RET                       ; 20D0 ВВ

.decode_digit_value:
    ADD B0                    ; 20D1 +В
    ADDI $D0                  ; 20D2 +С
    RET                       ; 20D4 ВВ

; Contract · ACC is the source byte. Return it in B0. W2 accepts $30–39, $41–5A and $60–7E. The latter range uses byte(B0 + $A0) to test its lower bound. Callers test W2 before reloading B0 to distinguish digits. No pointer changes.
classify_letter_or_digit:
    CALL decode_digit         ; 20D5 ПВ
    BW2 .done                 ; 20D7 УП2
    ADDI $40                  ; 20D9 +С
    SUB B0                    ; 20DB −В
    BW2 .test_lower_bound     ; 20DC УП2
    ADDI $5A                  ; 20DE +С
    SUB B0                    ; 20E0 −В
    BW2 .done                 ; 20E1 УП2

.test_lower_bound:
    ADD B0                    ; 20E3 +В
    ADDI $A0                  ; 20E4 +С
    BW2 .check_upper_bound    ; 20E6 УП2
    RET                       ; 20E8 ВВ

.check_upper_bound:
    ADDI $7E                  ; 20E9 +С
    SUB B0                    ; 20EB −В

.done:
    RET                       ; 20EC ВВ

; Contract · ACC zero selects 0013 TOO BIG. One from $21FA selects 0014 RECALL. Print through П10, then branch on the full-byte comparison of $31 with two. State two prints RUN and resets precision. Lower states clear $60, set $5E and poll. No observed path returns to the failed operation.
report_pointer_limit:
    ADDI $0B                  ; 20ED +С
    BANK                      ; 20EF УСП
    CALL select_diagnostic_token ; 20F0 ПВ
    ADD [interpreter_state]   ; 20F2 +Я
    SUBK 2                    ; 20F4 −К
; SUBK 2 sets W2 for $31 ≥ 2. State two restarts RUN.
; Both successors see zero ACC even when the subtraction borrowed.
    BW2 .reset_precision      ; 20F5 УП2
    ST [console_mode]         ; 20F7 ↑Я · layout-edit-full
    ADDK 1                    ; 20F9 +К · layout-edit-full
    ST [pointer_flag]         ; 20FA ↑Я · layout-edit-full
    CALL poll_keyboard_across_banks ; 20FC ПВ · layout-edit-full

.reset_precision:
    CALL report_and_reset_precision ; 20FE ПВ

; Focus · Pointer resolution · Follow pair 15 into the address calculation.
.org $2100

; Contract · ACC zero. Save pointer fifteen in A3:A4, copy six into fifteen and scan backward past letters and digits. Emit from the next byte through П10, advancing before testing equality with six. A zero-length name emits 65536 source bytes. Restore fifteen and return zero. A0, A1, A7 and B0 are scratch.
print_reference_name:
    ADD [pointer_15_high]     ; 2100 +Я
; The $84 above is both the address of pointer fifteen and ADD B4.
; Entry · From $230B in operand-name, take the saved page from B4.
;   ACC and B4 are zero. Continue into the ordinary name search.
.overlap $2101
    ADD B4                    ; 2101 +В · use_b4_as_spelling_page

; Entry · Save ACC as the page to restore. The second call from the
;   hundreds row at $230D supplies zero directly. Both walks begin
;   at $00A8 and end with the read at $00A7 before restoring fifteen.
save_spelling_page:
    ST A3                     ; 2102 ↑А
    ADD [pointer_15_low]      ; 2103 +Я
    ST A4                     ; 2105 ↑А
; The same $6F elsewhere is a cell address. Here it selects pairs 6 and 15.
    ADDI (6 << 4) | 15        ; 2106 +С
    CALL copy_pointer         ; 2108 ПВ

.find_name_start:
    ADDI pointer_15_low       ; 210A +С
    CALL decrement_pointer    ; 210C ПВ
    ADDI pointer_15_high      ; 210E +С
    CALL read_pointed_byte    ; 2110 ПВ
    CALL classify_letter_or_digit ; 2112 ПВ
; W2 comes from the range test, not the preceding read.
; Skip back over digits, uppercase letters and bytes $60…7E.
    BW2 .find_name_start      ; 2114 УП2
; If the first byte tested was already a delimiter, this increment
; returns fifteen to six. In token-tail-pr both equal $012A.
    ADDI pointer_15_low       ; 2116 +С
    CALL increment_pointer    ; 2118 ПВ

.print_next_character:
    ADDI pointer_15_high      ; 211A +С
    CALL read_pointed_byte    ; 211C ПВ
    CALL emit_name_character  ; 211E ПВ
    CALL compare_pointer_equality ; 2120 ПВ
; A nonempty spelling finishes at six on its first pass. An empty
; one must wrap through $FFFF first. Equality compares both bytes.
    BNW1 .print_next_character ; 2122 УП0
    CALL restore_spelling_cursor ; 2124 ПВ
    RET                       ; 2126 ВВ

; Contract · ACC gives the page-zero cell holding the high address byte. Set A0 to that offset and A7 to the following byte’s contents. Return the high byte in ACC on page zero. The read and write callers latch it with PAGE. Neither changes the pointer.
resolve_pointer:
    ST A0                     ; 2127 ↑А
    PAGE                      ; 2128 УСМ
    ADD A0                    ; 2129 +А
    ADDK 1                    ; 212A +К
    ST A7                     ; 212B ↑А
    ADD [A7]                  ; 212C +(А)
    ST A7                     ; 212D ↑А
    ADD [A0]                  ; 212E +(А)
    RET                       ; 212F ВВ

; observed · Call $2127, read [A7] and restore page zero
; Contract · ACC selects the high cell of a page-zero pointer. Read the addressed byte and restore page zero. Return that byte in A0 and ACC. A7 keeps the low offset. The final addition to zero leaves both carries clear.
read_pointed_byte:
    CALL resolve_pointer      ; 2130 ПВ
    PAGE                      ; 2132 УСМ
    ADD [A7]                  ; 2133 +(А)
    ST A0                     ; 2134 ↑А
    PAGE                      ; 2135 УСМ
    ADD A0                    ; 2136 +А
    RET                       ; 2137 ВВ

; Contract · ACC is an output character. Select П10 and call $09F1. In quoted-text the three calls send Y, E and S. The return at $213B resumes the П9 caller.
write_character_across_banks:
    BANK                      ; 2138 УСП
    CALL route_character_to_device ; 2139 ПВ
    RET                       ; 213B ВВ

; Contract · With ACC zero set editor_switch to one before reporting the position in pointer one. The shared exit sets pointer_flag and clears console_mode. Entered via $2EF5 on excess arguments.
enable_position_report:
    ADDK 1                    ; 213C +К
    ST [editor_switch]        ; 213D ↑Я

; Contract · Switch to П10 for $0D7B, which prints the position and ERROR. Resume in П9 at $2142, set pointer_flag to one, clear console_mode and return with ACC zero.
report_pointer_across_banks:
    BANK                      ; 213F УСП
    CALL report_pointer_position ; 2140 ПВ

set_pointer_flag:
    ADDK 1                    ; 2142 +К
    ST [pointer_flag]         ; 2143 ↑Я
    ST [console_mode]         ; 2145 ↑Я
    RET                       ; 2147 ВВ

; inferred · Preserve ACC while enabling editor_switch, then use the cross-bank diagnostic entry.
; Contract · Save the diagnostic in B0 and enable editor_switch before calling the reporter across banks.
report_with_editor_switch:
    ST B0                     ; 2148 ↑В
    ADDK 1                    ; 2149 +К
    ST [editor_switch]        ; 214A ↑Я
    ADD B0                    ; 214C +В

; Contract · ACC is the error number. Call П10 $0D82, then use the shared tail at $2142 to set pointer_flag, clear console_mode and return zero. Unlike $2148 this entry leaves editor_switch to the caller.
report_diagnostic_across_banks:
    BANK                      ; 214D УСП
    CALL report_diagnostic    ; 214E ПВ
    JMP set_pointer_flag      ; 2150 БП

; Contract · Read through pointer zero into B0 and advance the stack. The caller receives the popped byte in ACC.
pop_stack_byte:
    ADDI pointer_0_high       ; 2152 +С
    CALL read_pointed_byte    ; 2154 ПВ
    ST B0                     ; 2156 ↑В
    CALL advance_stack_pointer ; 2157 ПВ
    ADD B0                    ; 2159 +В
    RET                       ; 215A ВВ

; Contract · ACC addresses the low source cell on page zero. A2 holds the offset, B0 each byte. Push low before testing space. Reserve high and compare with pointer three. W2 set reports 0013 with only the low byte written. Otherwise write the previous source cell at the new top. Return zero on page zero. A0 and A7 are scratch.
push_pair:
.scope
.reg source_cell, A2
.reg stack_byte, B0
; Retreat is a 16-bit subtraction. In buffer-dot zero becomes $FFFF.
; The pointer changes even when the target byte is absent.
    ST source_cell            ; 215B ↑А
    CALL retreat_stack_pointer ; 215C ПВ
    ADD [source_cell]         ; 215E +(А)
    ST stack_byte             ; 215F ↑В
    ADDI pointer_0_high       ; 2160 +С
    CALL write_pointed_byte   ; 2162 ПВ
    CALL retreat_stack_pointer ; 2164 ПВ
    CALL compare_workspace_to_stack ; 2166 ПВ
; The low byte is already at top + 1. In layout-pair $0FF7 contains $08.
; Equality at $0FF6 suppresses only the high byte.
    BW2 .stack_collision      ; 2168 УП2
    ADD source_cell           ; 216A +А
    SUBK.ST 1                 ; 216B −К↑
    ADD [source_cell]         ; 216C +(А)
    ST stack_byte             ; 216D ↑В
    ADDI pointer_0_high       ; 216E +С
    CALL write_pointed_byte   ; 2170 ПВ
    RET                       ; 2172 ВВ
.endscope

.stack_collision:
    CALL report_pointer_limit ; 2173 ПВ · layout-pair

; observed · Read two successive stack bytes into the pair at A1
; Contract · ACC supplies the high destination cell. Read high then low at successive stack addresses, advancing pointer zero twice. A1 ends at the low cell. Return ACC and page zero. The opposite push at $215B reads the original source low first.
pop_pair:
.scope
.reg target_cell, A1
    ST target_cell            ; 2175 ↑А
    ADDI pointer_0_high       ; 2176 +С
    CALL read_pointed_byte    ; 2178 ПВ
    ST [target_cell]          ; 217A ↑(А)
    CALL advance_stack_pointer ; 217B ПВ
    ADD target_cell           ; 217D +А
    ADDK.ST 1                 ; 217E +К↑
    ADDI pointer_0_high       ; 217F +С
    CALL read_pointed_byte    ; 2181 ПВ
    ST [target_cell]          ; 2183 ↑(А)
    CALL advance_stack_pointer ; 2184 ПВ
    RET                       ; 2186 ВВ
.endscope

; Contract · Switch banks to the token and character output routine at $0CAE. ACC supplies the encoded byte.
emit_encoded_byte:
    BANK                      ; 2187 УСП
    CALL emit_encoded_character ; 2188 ПВ
    RET                       ; 218A ВВ

; Contract · With zero ACC increment the next free address at $6C:$6D modulo 65536. A0 points to the last byte changed. Carry from the low increment selects the high increment. Return ACC and page zero.
advance_pointer_three:
    ADDI pointer_3_low        ; 218B +С
    CALL increment_pointer    ; 218D ПВ
    RET                       ; 218F ВВ

; Contract · With zero ACC subtract one from $6C:$6D. A0 identifies the high cell if the low subtraction borrowed, otherwise the low cell. No data fetch. Return ACC and page zero.
retreat_pointer_three:
    ADDI pointer_3_low        ; 2190 +С
    CALL decrement_pointer    ; 2192 ПВ
    RET                       ; 2194 ВВ

; Contract · With ACC zero retreat pointer three and return the byte at its new position. Leave the address in $6C:$6D. A7 is its low offset, A0 and ACC hold the byte on return to page zero.
read_previous_byte:
    CALL retreat_pointer_three ; 2195 ПВ
    ADDI pointer_3_high       ; 2197 +С
    CALL read_pointed_byte    ; 2199 ПВ
    RET                       ; 219B ВВ

; Contract · With ACC zero copy BF via B0 to the cell addressed by pointer nine. Used while rebuilding the listing at $27C9. Return with ACC and page zero. A0 and A7 change. The caller advances the cursor separately.
place_listing_character:
    ADD BF                    ; 219C +В
    ST B0                     ; 219D ↑В
    ST A0                     ; 219E ↑А
    ADDI pointer_9_high       ; 219F +С
    CALL write_pointed_byte   ; 21A1 ПВ
    RET                       ; 21A3 ВВ

; Contract · ACC selects a pair on page zero. W1 from 0 minus the first byte tests only its low nibble. A nonzero nibble returns immediately. Otherwise advance A0 and test all eight bits of the second byte with XORI. Together W1 reports a zero 12-bit count.
test_pair_zero:
    ST A0                     ; 21A4 ↑А
    PAGE                      ; 21A5 УСМ
    SUB [A0]                  ; 21A6 −(А)
    BW1 .check_low_byte       ; 21A7 УП1
    RET                       ; 21A9 ВВ
    .byte $38                 ; 21AA unclassified

.check_low_byte:
    ADD A0                    ; 21AB +А
    ADDK.ST 1                 ; 21AC +К↑
    ADD [A0]                  ; 21AD +(А)
    XORI $00                  ; 21AE ДС
    RET                       ; 21B0 ВВ

; Contract · Advance pointer one, read a translation byte across banks and save it in current_byte.
translate_next_byte:
    CALL advance_pointer_one  ; 21B1 ПВ
    BANK                      ; 21B3 УСП
    CALL fetch_translation_table ; 21B4 ПВ
    ST [current_byte]         ; 21B6 ↑Я
    RET                       ; 21B8 ВВ

; Contract · With ACC zero after moving the source, call П10 $0E6E. Clear the editor flags, set pointer zero to $0FFF, one to $0080 and three to $0E01. Resume at $270C with zero ACC.
reset_editor_across_banks:
    BANK                      ; 21B9 УСП
    CALL initialize_editor_state ; 21BA ПВ
    RET                       ; 21BC ВВ
    .byte $38                 ; 21BD unclassified

; Contract · ACC zero. Retreat pointer three, recover the saved program byte in $42 and leave the cursor there. A0 also holds the value. ACC and page return zero. Paired with append_field_byte.
restore_program_byte:
    CALL read_previous_byte   ; 21BE ПВ
    ST [saved_program_byte]   ; 21C0 ↑Я
    RET                       ; 21C2 ВВ

; Contract · ACC zero. Pop the preceding workspace byte into control_flags at $44. Pointer three retreats once. A0 holds the recovered byte, A7 its offset. Page and ACC return zero.
restore_control_flags:
    CALL read_previous_byte   ; 21C3 ПВ
    ST [control_flags]        ; 21C5 ↑Я
    RET                       ; 21C7 ВВ

; Contract · With zero ACC retrieve the low cell at $75 first, then the high cell at $74. Pointer three retreats twice. A1 ends at $74. Page and ACC return zero.
pop_pointer_seven:
    ADDI pointer_7_low        ; 21C8 +С
    CALL read_pair_backwards  ; 21CA ПВ
    RET                       ; 21CC ВВ

; Contract · Push current_byte through the shared descending stack helper. The source cell is unchanged.
push_current_byte:
    ADD [current_byte]        ; 21CD +Я
    CALL push_byte            ; 21CF ПВ
    RET                       ; 21D1 ВВ

; Contract · Pop the two bytes of pointer four into the pair beginning at $6E.
pop_pointer_four:
    ADDI pointer_4_high       ; 21D2 +С
    CALL pop_pair             ; 21D4 ПВ
    RET                       ; 21D6 ВВ

; Contract · ACC zero. Append both bytes of pointer seven in high-first order at pointer three and advance it twice. $2724 uses them for a record address. Shares the space check and possible diagnostic with append_pair.
append_pointer_seven:
    ADDI pointer_7_high       ; 21D7 +С
    CALL append_pair          ; 21D9 ПВ
    RET                       ; 21DB ВВ

; Contract · With ACC zero write the saved program byte at $42 through pointer three. Advance and test for stack collision after the store. A0, A7 and B0 change. Success returns zero on page zero.
append_field_byte:
    ADD [saved_program_byte]  ; 21DC +Я
    CALL append_byte          ; 21DE ПВ
    RET                       ; 21E0 ВВ

; Contract · With ACC zero save the entire control byte at $44 in the next workspace cell. Increment pointer three and test against the stack. On success return zero on page zero. The inverse at $21C3 retreats first.
append_control_flags:
    ADD [control_flags]       ; 21E1 +Я
    CALL append_byte          ; 21E3 ПВ
    RET                       ; 21E5 ВВ

; Contract · ACC zero. Save the program cursor on the descending stack, low first. Pointer zero addresses the high byte on success. A2 finishes at $6A. Failure at $2168 leaves the low byte in place.
push_pointer_two:
    ADDI pointer_2_low        ; 21E6 +С
    CALL push_pair            ; 21E8 ПВ
    RET                       ; 21EA ВВ

; Contract · Save ACC in B0, write through pointer nine, then increment and compare with unread input at pointer two. W1 set returns zero. Equality instead supplies a bias of one at $21FA for 0014 RECALL. The write stands. A0, A1 and A7 are scratch. Compare П7 $2C26, which checks before writing.
append_translation_byte:
    ST B0                     ; 21EB ↑В
    ADDI pointer_9_high       ; 21EC +С
    CALL write_pointed_byte   ; 21EE ПВ
    ADDI pointer_9_low        ; 21F0 +С
    CALL increment_pointer    ; 21F2 ПВ
    ADDI (9 << 4) | 2         ; 21F4 +С
    CALL compare_pointer_order ; 21F6 ПВ
; On the 4 KiB trainer the high bytes fit in a nibble.
; W1 tests strict order across pages too. See $2082.
    BW1 .done                 ; 21F8 УП1
    ADDK 1                    ; 21FA +К · layout-recall
    CALL report_pointer_limit ; 21FB ПВ · layout-recall

.done:
    RET                       ; 21FD ВВ
    .byte $38, $38            ; 21FE unclassified

; Focus · Pointer comparison · Check the pair order before reading backwards.
.org $2200

; Contract · With ACC and page zero subtract stack from workspace. Return the high-byte difference if pages differ, otherwise the low-byte difference. W2 set means pointer three has reached or passed pointer zero. W1 compares only the final low nibbles. A0 holds the stack byte used. Neither pointer changes.
compare_workspace_to_stack:
    ADD [pointer_0_high]      ; 2200 +Я
    ST A0                     ; 2202 ↑А

; Entry · Compare the page of pointer three with A0. The entry
;   through $230F keeps $73 in A0 instead of the stack page.
;   The unequal-page return supplies $8D to the CALL at $2311.
compare_workspace_page:
    ADD [pointer_3_high]      ; 2203 +Я
    SUB A0                    ; 2205 −А
; Equality here is a full-byte test. XOR also destroys the subtraction
; carry, so different pages require another subtraction at $220C.
    XORI $00                  ; 2206 ДС
    BW1 .compare_offsets      ; 2208 УП1
    ADD [pointer_3_high]      ; 220A +Я
    SUB A0                    ; 220C −А
    RET                       ; 220D ВВ

.compare_offsets:
    ADD [pointer_0_low]       ; 220E +Я
    ST A0                     ; 2210 ↑А
    ADD [pointer_3_low]       ; 2211 +Я
    SUB A0                    ; 2213 −А
    RET                       ; 2214 ВВ

; Contract · ACC selects the low destination cell. Retreat pointer three before each read, storing low and then high on page zero. A1 ends at the high cell. ACC returns zero. A0 and A7 change. Used to undo a high-first append.
read_pair_backwards:
    ST A1                     ; 2215 ↑А
    CALL retreat_pointer_three ; 2216 ПВ
    ADDI pointer_3_high       ; 2218 +С
    CALL read_pointed_byte    ; 221A ПВ
    ST [A1]                   ; 221C ↑(А)
    ADD A1                    ; 221D +А
    SUBK.ST 1                 ; 221E −К↑
    CALL retreat_pointer_three ; 221F ПВ
    ADDI pointer_3_high       ; 2221 +С
    CALL read_pointed_byte    ; 2223 ПВ
    ST [A1]                   ; 2225 ↑(А)
    RET                       ; 2226 ВВ

; Contract · Select the pointer pair beginning at $6E and return the addressed byte in ACC.
read_pointer_four:
    ADDI pointer_4_high       ; 2227 +С
    CALL read_pointed_byte    ; 2229 ПВ
    RET                       ; 222B ВВ

; Contract · With zero ACC use $6A:$6B to return the current program byte in ACC and A0. A7 holds the low address. Restore page zero without moving the cursor.
read_pointer_two:
    ADDI pointer_2_high       ; 222C +С
    CALL read_pointed_byte    ; 222E ПВ
    RET                       ; 2230 ВВ

; Contract · Read through pointer two and save the byte in BF. This entry does not advance the pointer.
fetch_source_character:
    CALL read_pointer_two     ; 2231 ПВ
    ST BF                     ; 2233 ↑В
    RET                       ; 2234 ВВ
    .byte $38                 ; 2235 unclassified

; Contract · With ACC zero fetch the byte at pointer four into BF and A0 without moving the pointer. A7 holds the offset. Return ACC and page zero. The entry at $2BFA advances afterwards.
peek_record_byte:
    CALL read_pointer_four    ; 2236 ПВ
    ST BF                     ; 2238 ↑В
    RET                       ; 2239 ВВ
    .byte $38                 ; 223A unclassified

; Contract · ACC supplies a pointer address. Store B0 through the resolved page and A7, then restore page zero.
write_pointed_byte:
.scope
.reg output_byte, B0
.reg target_offset, A7
    CALL resolve_pointer      ; 223B ПВ
    PAGE                      ; 223D УСМ
    ADD output_byte           ; 223E +В
    ST [target_offset]        ; 223F ↑(А)
    PAGE                      ; 2240 УСМ
.endscope
    RET                       ; 2241 ВВ
    .byte $38, $38            ; 2242 unclassified

; Contract · ACC selects the high source cell on page zero. Write high then low, incrementing pointer three after each. Only the final increment is checked against the descending stack. A1 advances to the low source, A0, B0 and A7 are scratch. Success returns zero.
append_pair:
    ST A1                     ; 2244 ↑А
    PAGE                      ; 2245 УСМ
    ADD [A1]                  ; 2246 +(А)
    ST B0                     ; 2247 ↑В
    ADDI pointer_3_high       ; 2248 +С
    CALL write_pointed_byte   ; 224A ПВ
    CALL advance_pointer_three ; 224C ПВ
    ADD A1                    ; 224E +А
    ADDK.ST 1                 ; 224F +К↑
    ADD [A1]                  ; 2250 +(А)

; Contract · Stage ACC in B0, write it at pointer three and increment the pointer. W2 set after comparison with pointer zero leads to 0013. The data and pointer writes precede that test. Return zero on success, page zero, A0 and A7 changed.
append_byte:
    ST B0                     ; 2251 ↑В
    ADDI pointer_3_high       ; 2252 +С
    CALL write_pointed_byte   ; 2254 ПВ
    CALL advance_pointer_three ; 2256 ПВ
    CALL compare_workspace_to_stack ; 2258 ПВ
; Unlike the stack pushes, this limit test follows all the data stores.
    BW2 .stack_collision      ; 225A УП2
    RET                       ; 225C ВВ

.stack_collision:
    CALL report_pointer_limit ; 225D ПВ
    .byte $38                 ; 225F unclassified

; Contract · ACC selects adjacent cells on page zero. A2 walks high to low. Append each byte with a separate comparison against pointer two. RECALL can interrupt after either write. Success advances pointer nine twice and returns ACC zero.
append_pair_at_pointer_nine:
    ST A2                     ; 2260 ↑А
    PAGE                      ; 2261 УСМ
    ADD [A2]                  ; 2262 +(А)
    CALL append_translation_byte ; 2263 ПВ
    ADD A2                    ; 2265 +А
    ADDK.ST 1                 ; 2266 +К↑
    ADD [A2]                  ; 2267 +(А)
    CALL append_translation_byte ; 2268 ПВ
    RET                       ; 226A ВВ

; Contract · ACC zero. Drop five bytes from the growing workspace by subtracting five from pointer three. Borrow retreats the page. Return ACC and page zero, using A0 and A1.
retreat_pointer_three_by_five:
    ADDI (3 << 4) | 5         ; 226B +С
    CALL retreat_pointer_by_digit ; 226D ПВ
    RET                       ; 226F ВВ

; Observed from $2DA6. See f-diagnostic-3.
; Entry · With ACC zero pass $72, the address of pointer six, to $2260. Append both address bytes high first through pointer nine with a limit test after each. See the call at $2DA6.
append_reference_address:
    ADDI pointer_6_high       ; 2270 +С
    CALL append_pair_at_pointer_nine ; 2272 ПВ
    RET                       ; 2274 ВВ

; Contract · With ACC zero append $80:$81, the two cells of pointer thirteen, through pointer nine. Leave A2 at $81 if both space tests succeed. Return zero on page zero.
append_pair_from_workspace:
    ADDI pointer_13_high      ; 2275 +С
    CALL append_pair_at_pointer_nine ; 2277 ПВ
    RET                       ; 2279 ВВ

; Observed from $10AC. See cold-editor-1.
write_through_pair_three:
    ST B0                     ; 227A ↑В
    ADDI pointer_3_high       ; 227B +С
    CALL write_pointed_byte   ; 227D ПВ
    RET                       ; 227F ВВ

; Contract · ACC is the high cell of a page-zero pair. Clear B0, write zero, then $A8 at the next cell. A0 ends at the low cell. Return zero. $00A8 is the first source address, also used to reset translation cursors.
reset_source_cursor:
    ST A0                     ; 2280 ↑А
    PAGE                      ; 2281 УСМ
    ST B0                     ; 2282 ↑В
    ST [A0]                   ; 2283 ↑(А)
    ADD A0                    ; 2284 +А
    ADDK.ST 1                 ; 2285 +К↑
    ADDI listing_origin       ; 2286 +С
    ST [A0]                   ; 2288 ↑(А)
    RET                       ; 2289 ВВ

; Contract · With ACC zero initialize pointers fifteen and two to $00A8. Leave A0 at $6B, B0 zero, ACC zero and page zero. Neither text nor the saved editor position is erased.
initialize_workspace_pointers:
    ADDI pointer_15_high      ; 228A +С
    CALL reset_source_cursor  ; 228C ПВ
    ADDI pointer_2_high       ; 228E +С
    CALL reset_source_cursor  ; 2290 ПВ
    RET                       ; 2292 ВВ

; Contract · Select П10 for $0F10. Save the operand address $2295 above the caller. Its low byte increments on RET. With no key and console_mode zero, five instructions lead back to POLL. States zero through two resume by dispatch. If TAPE restores state three here, accepting text can pop both saved words through $15F9 and $2296.
poll_keyboard_across_banks:
    BANK                      ; 2293 УСП
    CALL keyboard_poll        ; 2294 ПВ
; p12-wait-reject → $20FE, p12-wait-bound → $2388,
; p12-wait-cold → $25A5 and p12-wait-run → $290A.
; Each has one flipped cassette bit and the original checksum. The
; intact controls report 0032. See trainer-waits.md for the trace.
    RET                       ; 2296 ВВ · p12-wait-cold

; Contract · Write the incoming ACC as the page at $6E and zero as the offset at $6F. The first store clears ACC. Preserve the flags. From $2DCA both bytes become zero.
set_pointer_four:
    ST [pointer_4_high]       ; 2297 ↑Я
    ST [pointer_4_low]        ; 2299 ↑Я
    RET                       ; 229B ВВ

; Contract · Write ACC through pointer four using B0 as the data register. Leave the pointer in place.
write_pointer_four:
    ST B0                     ; 229C ↑В
    ADDI pointer_4_high       ; 229D +С
    CALL write_pointed_byte   ; 229F ПВ
    RET                       ; 22A1 ВВ

; Contract · Emit the byte in ACC via $2187, then increment fifteen including a carry into its high byte. Return packed selectors $F6 for the comparison at $2120. Keep six fixed.
emit_name_character:
    CALL emit_encoded_byte    ; 22A2 ПВ
    ADDI pointer_15_low       ; 22A4 +С
    CALL increment_pointer    ; 22A6 ПВ
    ADDI (15 << 4) | 6        ; 22A8 +С
    RET                       ; 22AA ВВ

; Contract · With ACC zero restore $84:$85 from A3:A4 after printing the name. The last store clears ACC. Both adds started at zero, leaving W1 and W2 clear.
restore_spelling_cursor:
    ADD A3                    ; 22AB +А
    ST [pointer_15_high]      ; 22AC ↑Я
    ADD A4                    ; 22AE +А
    ST [pointer_15_low]       ; 22AF ↑Я
    RET                       ; 22B1 ВВ
    .byte $38                 ; 22B2 unclassified

; Contract · With ACC zero, mask control_flags to bit seven. W1 reports a clear bit.
test_control_bit_seven:
    ADD [control_flags]       ; 22B3 +Я
    ANDI sign_bit             ; 22B5 ∧
    RET                       ; 22B7 ВВ

; Contract · With ACC zero, mask control_flags to bit five. W1 reports a clear bit.
test_control_bit_five:
    ADD [control_flags]       ; 22B8 +Я
    ANDI $20                  ; 22BA ∧
    RET                       ; 22BC ВВ

; Contract · With ACC zero return $44 AND $40 without changing RAM. W1 set means bit six was clear. This is the third of four independent masks on the same control byte.
test_control_bit_six:
    ADD [control_flags]       ; 22BD +Я
    ANDI $40                  ; 22BF ∧
    RET                       ; 22C1 ВВ

; Contract · With ACC zero, test bit four of control_flags. The power routine uses it to select real arithmetic.
test_control_bit_four:
    ADD [control_flags]       ; 22C2 +Я
    ANDI $10                  ; 22C4 ∧
    RET                       ; 22C6 ВВ
    .byte $24, $4F, $20, $0F, $3B ; 22C7 unclassified

; Contract · With ACC zero isolate bit seven of B2 and XOR with $80. Return zero with W1 set for a set bit, $80 otherwise. B2 remains intact. W2 is the carry of the final addition used by XOR.
invert_sign_mask:
    ADD B2                    ; 22CC +В
    ANDI sign_bit             ; 22CD ∧
    XORI $80                  ; 22CF ДС
    RET                       ; 22D1 ВВ

; Contract · With ACC zero preserve the old program cursor in pointer four, then increment pointer two. A0 and A1 are scratch. Return zero with flags from the last increment. The saved position addresses the byte just skipped.
save_program_position:
    CALL copy_pointer_two_to_four ; 22D2 ПВ
    CALL advance_pointer_two  ; 22D4 ПВ
    RET                       ; 22D6 ВВ

; Contract · From zero ACC advance grammar pointer one and fetch through П10 into $47. For a call or an action with an argument skip one extra byte. For an option fetch the next record. Return at a no-argument action with ACC zero, W1 set and pointer one on its head.
classify_workspace_byte:
    CALL translate_next_byte  ; 22D7 ПВ
    ADD [current_byte]        ; 22D9 +Я
    ANDI $E0                  ; 22DB ∧
    BW1 .advance_pointer_one  ; 22DD УП1
    ADD [current_byte]        ; 22DF +Я
    ANDI $C0                  ; 22E1 ∧
    XORI $80                  ; 22E3 ДС
    BNW1 classify_workspace_byte ; 22E5 УП0
    ADD [current_byte]        ; 22E7 +Я
    ANDI $10                  ; 22E9 ∧
    BNW1 .advance_pointer_one ; 22EB УП0
    RET                       ; 22ED ВВ

.advance_pointer_one:
    CALL advance_pointer_one  ; 22EE ПВ
    JMP classify_workspace_byte ; 22F0 БП

; Observed from $0F7F. See cold-editor-3.
; Entry · EDIT compares the entire state with one. Only the first request after a run rebuilds the listing. In repeat-edit the second request jumps over $22F8 and keeps the inserted byte.
enter_source_editor:
    ADD [interpreter_state]   ; 22F2 +Я
    XORI $01                  ; 22F4 ДС
    BW1 activate_source_editor ; 22F6 УП1
    CALL initialize_workspace_scan ; 22F8 ПВ

; Entry · Both paths supply ACC zero. Select editor state one and dispatch to П10 to reset the input pointers.
activate_source_editor:
    ADDK 1                    ; 22FA +К
    ST [interpreter_state]    ; 22FB ↑Я
    DISPATCH $0F              ; 22FD ПК
    .byte lo(set_mode_and_reset_pointers) ; 22FF dispatch offset from $22FD
