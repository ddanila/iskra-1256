; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Two-byte pointers and the descending byte stack
; ===============================================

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

; observed · Carry into the adjacent byte via A0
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

; observed · Increment the pair at $6E
; Contract · Advance pointer four through the low-byte address at $6F. The shared helper uses A0.
advance_pointer_four:
    ADDI pointer_4_low        ; 2020 +С
    CALL increment_pointer    ; 2022 ПВ
    RET                       ; 2024 ВВ

; observed · Increment the pair at $66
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

; observed · Select a pair by the high nibble and read its low byte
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

; observed · Low nibble addition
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

; observed · Packed selector $42 adds two to pointer four
advance_pointer_four_by_two:
    ADDI $42                  ; 2044 +С
    CALL advance_pointer_by_digit ; 2046 ПВ
    RET                       ; 2048 ВВ

; observed · Low nibble subtraction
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

; observed · Packed selector $32 subtracts two from pointer three
retreat_pointer_three_by_two:
    ADDI $32                  ; 2054 +С
    CALL retreat_pointer_by_digit ; 2056 ПВ
    RET                       ; 2058 ВВ

; observed · Borrow across bytes via A0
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

; observed · Decrement $66:$67
; Contract · Retreat pointer zero at $66:$67 to reserve the next stack byte.
retreat_stack_pointer:
    ADDI pointer_0_low        ; 2064 +С
    CALL decrement_pointer    ; 2066 ПВ
    RET                       ; 2068 ВВ

; observed · Decrement the pair at $6A
; Contract · Decrement pointer two through its low byte at $6B. Borrow propagates to $6A.
retreat_pointer_two:
    ADDI pointer_2_low        ; 2069 +С
    CALL decrement_pointer    ; 206B ПВ
    RET                       ; 206D ВВ

; observed · Convert A0 nibbles to two offsets from $66
; Packed ACC selects offsets from $66. High nibble → A1, low nibble → A0.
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

; observed · Split packed offsets and compare the first bytes
compare_pointer_high:
    CALL split_pair_offsets   ; 207B ПВ

; observed · Subtract the bytes addressed by A1 and A0 and test zero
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

; observed · Test low bytes only when the high bytes match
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
; Copy two bytes from the high selector pair to the low selector pair. Both offsets advance once.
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

; observed · Use packed source and destination $24
copy_pointer_two_to_four:
    ADDI (2 << 4) | 4         ; 20AD +С
    CALL copy_pointer         ; 20AF ПВ
    RET                       ; 20B1 ВВ

; observed · Use packed source and destination $38
; Contract · Packed selector $38 copies the two bytes of pointer three to pointer eight.
copy_pointer_three_to_eight:
    ADDI (3 << 4) | 8         ; 20B2 +С
    CALL copy_pointer         ; 20B4 ПВ
    RET                       ; 20B6 ВВ

; observed · Use packed source and destination $42
copy_pointer_four_to_two:
    ADDI (4 << 4) | 2         ; 20B7 +С
    CALL copy_pointer         ; 20B9 ПВ
    RET                       ; 20BB ВВ

; observed · Decrement pointer zero, check bounds and store B0 through it
; ACC → B0, decrement pointer zero, check against pointer three and write B0 on success.
push_byte:
    ST B0                     ; 20BC ↑В
    CALL retreat_stack_pointer ; 20BD ПВ
    CALL compare_pointers     ; 20BF ПВ
    BW2 .resume_report_pointer_limit ; 20C1 УП2
    ADDI $66                  ; 20C3 +С
    CALL write_pointed_byte   ; 20C5 ПВ
    RET                       ; 20C7 ВВ

.resume_report_pointer_limit:
    CALL report_pointer_limit ; 20C8 ПВ ?

; observed · Subtract the digit base after comparing with $39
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

; observed · Test a digit first then check the letter bounds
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

; inferred · Load error selector eleven and transfer to the lower bank
; Contract · Select diagnostic token $0B through the opposite bank and inspect interpreter_state on return.
report_pointer_limit:
    ADDI $0B                  ; 20ED +С
    BANK                      ; 20EF УСП
    CALL select_diagnostic_token ; 20F0 ПВ
    ADD [interpreter_state]   ; 20F2 +Я
    SUBK 2                    ; 20F4 −К
    BW2 .reset_precision      ; 20F5 УП2
    ST [console_mode]         ; 20F7 ↑Я ?
    ADDK 1                    ; 20F9 +К ?
    ST [pointer_flag]         ; 20FA ↑Я ?
    CALL poll_keyboard_across_banks ; 20FC ПВ ?

.reset_precision:
    CALL report_and_reset_precision ; 20FE ПВ

; Focus · Pointer resolution · Follow pair 15 into the address calculation.
.org $2100

load_pointer_15_high_into_a3:
    ADD [pointer_15_high]     ; 2100 +Я
    ST A3                     ; 2102 ↑А
    ADD [pointer_15_low]      ; 2103 +Я
    ST A4                     ; 2105 ↑А
    ADDI pointer_4_low        ; 2106 +С
    CALL copy_pointer         ; 2108 ПВ

.retreat_pointer:
    ADDI pointer_15_low       ; 210A +С
    CALL decrement_pointer    ; 210C ПВ
    ADDI pointer_15_high      ; 210E +С
    CALL read_pointed_byte    ; 2110 ПВ
    CALL classify_letter_or_digit ; 2112 ПВ
    BW2 .retreat_pointer      ; 2114 УП2
    ADDI pointer_15_low       ; 2116 +С
    CALL increment_pointer    ; 2118 ПВ

.fetch_pointed_byte:
    ADDI pointer_15_high      ; 211A +С
    CALL read_pointed_byte    ; 211C ПВ
    CALL begin_emit_character_across_banks ; 211E ПВ
    CALL compare_pointer_equality ; 2120 ПВ
    BNW1 .fetch_pointed_byte  ; 2122 УП0
    CALL save_workspace_pointer ; 2124 ПВ
    RET                       ; 2126 ВВ

; observed · Resolve page and A7 from pointer pair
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
; ACC selects a two-byte pointer. Returns the addressed byte in ACC with page zero restored.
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

; observed · Switch banks to call $0D82 with the diagnostic code in ACC.
report_diagnostic_across_banks:
    BANK                      ; 214D УСП
    CALL report_diagnostic    ; 214E ПВ
    JMP set_pointer_flag      ; 2150 БП

; observed · Indirect fetch using $66
; Contract · Read through pointer zero into B0 and advance the stack. The caller receives the popped byte in ACC.
pop_stack_byte:
    ADDI pointer_0_high       ; 2152 +С
    CALL read_pointed_byte    ; 2154 ПВ
    ST B0                     ; 2156 ↑В
    CALL advance_stack_pointer ; 2157 ПВ
    ADD B0                    ; 2159 +В
    RET                       ; 215A ВВ

; observed · Push two adjacent bytes through descending pointer zero
; Contract · ACC supplies a pair address in page zero. Retreat the stack for each byte and check the pointer limit.
push_pair:
.scope
.reg source_cell, A2
.reg stack_byte, B0
    ST source_cell            ; 215B ↑А
    CALL retreat_stack_pointer ; 215C ПВ
    ADD [source_cell]         ; 215E +(А)
    ST stack_byte             ; 215F ↑В
    ADDI pointer_0_high       ; 2160 +С
    CALL write_pointed_byte   ; 2162 ПВ
    CALL retreat_stack_pointer ; 2164 ПВ
    CALL compare_pointers     ; 2166 ПВ
    BW2 .resume_report_pointer_limit ; 2168 УП2
    ADD source_cell           ; 216A +А
    SUBK.ST 1                 ; 216B −К↑
    ADD [source_cell]         ; 216C +(А)
    ST stack_byte             ; 216D ↑В
    ADDI pointer_0_high       ; 216E +С
    CALL write_pointed_byte   ; 2170 ПВ
    RET                       ; 2172 ВВ
.endscope

.resume_report_pointer_limit:
    CALL report_pointer_limit ; 2173 ПВ ?

; observed · Read two successive stack bytes into the pair at A1
; ACC supplies the destination offset. Read two consecutive bytes and advance pointer zero twice.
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

; observed · Select the lower bank and output an encoded character
; Contract · Switch banks to the token and character output routine at $0CAE. ACC supplies the encoded byte.
emit_encoded_byte:
    BANK                      ; 2187 УСП
    CALL emit_encoded_character ; 2188 ПВ
    RET                       ; 218A ВВ

; observed · Increment the pair at $6C
advance_pointer_three:
    ADDI pointer_3_low        ; 218B +С
    CALL increment_pointer    ; 218D ПВ
    RET                       ; 218F ВВ

; observed · Decrement the pair at $6C
retreat_pointer_three:
    ADDI pointer_3_low        ; 2190 +С
    CALL decrement_pointer    ; 2192 ПВ
    RET                       ; 2194 ВВ

; observed · Retreat pointer three before fetching a byte
read_previous_byte:
    CALL retreat_pointer_three ; 2195 ПВ
    ADDI pointer_3_high       ; 2197 +С
    CALL read_pointed_byte    ; 2199 ПВ
    RET                       ; 219B ВВ

; inferred · Store BF via B0 through pointer nine
write_bf_at_pointer_nine:
    ADD BF                    ; 219C +В
    ST B0                     ; 219D ↑В
    ST A0                     ; 219E ↑А
    ADDI pointer_9_high       ; 219F +С
    CALL write_pointed_byte   ; 21A1 ПВ
    RET                       ; 21A3 ВВ

; observed · Test both bytes of the pair addressed by ACC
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

; observed · Advance pointer one, fetch via the lower bank and save at $47
; Contract · Advance pointer one, read a translation byte across banks and save it in current_byte.
translate_next_byte:
    CALL advance_pointer_one  ; 21B1 ПВ
    BANK                      ; 21B3 УСП
    CALL fetch_translation_table ; 21B4 ПВ
    ST [current_byte]         ; 21B6 ↑Я
    RET                       ; 21B8 ВВ

reset_editor_across_banks:
    BANK                      ; 21B9 УСП
    CALL initialize_editor_state ; 21BA ПВ
    RET                       ; 21BC ВВ
    .byte $38                 ; 21BD unclassified

; observed · Read through pointer three into $42
read_previous_into_field:
    CALL read_previous_byte   ; 21BE ПВ
    ST [saved_program_byte]   ; 21C0 ↑Я
    RET                       ; 21C2 ВВ

; observed · Read through pointer three into $44
read_previous_into_flags:
    CALL read_previous_byte   ; 21C3 ПВ
    ST [control_flags]        ; 21C5 ↑Я
    RET                       ; 21C7 ВВ

; observed · Read into the pair ending at $75
pop_pointer_seven:
    ADDI pointer_7_low        ; 21C8 +С
    CALL read_pair_backwards  ; 21CA ПВ
    RET                       ; 21CC ВВ

; observed · Push the byte held at $47
; Contract · Push current_byte through the shared descending stack helper. The source cell is unchanged.
push_current_byte:
    ADD [current_byte]        ; 21CD +Я
    CALL push_byte            ; 21CF ПВ
    RET                       ; 21D1 ВВ

; observed · Pop into $6E and $6F
; Contract · Pop the two bytes of pointer four into the pair beginning at $6E.
pop_pointer_four:
    ADDI pointer_4_high       ; 21D2 +С
    CALL pop_pair             ; 21D4 ПВ
    RET                       ; 21D6 ВВ

; observed · Append the pair starting at $74
; Contract · ACC zero. Append both bytes of pointer seven in high-first order at pointer three and advance it twice. $2724 uses them for a record address. Shares the space check and possible diagnostic with append_pair.
append_pointer_seven:
    ADDI pointer_7_high       ; 21D7 +С
    CALL append_pair          ; 21D9 ПВ
    RET                       ; 21DB ВВ

; observed · Append $42 through pointer three
append_field_byte:
    ADD [saved_program_byte]  ; 21DC +Я
    CALL append_byte          ; 21DE ПВ
    RET                       ; 21E0 ВВ

; observed · Append $44 through pointer three
append_control_flags:
    ADD [control_flags]       ; 21E1 +Я
    CALL append_byte          ; 21E3 ПВ
    RET                       ; 21E5 ВВ

; observed · Push the pair ending at $6B
push_pointer_two:
    ADDI pointer_2_low        ; 21E6 +С
    CALL push_pair            ; 21E8 ПВ
    RET                       ; 21EA ВВ

; observed · Write through pointer nine and check the new position
; Contract · Stage ACC in B0, store through pointer nine and advance that pointer after the write.
append_translation_byte:
    ST B0                     ; 21EB ↑В
    ADDI pointer_9_high       ; 21EC +С
    CALL write_pointed_byte   ; 21EE ПВ
    ADDI pointer_9_low        ; 21F0 +С
    CALL increment_pointer    ; 21F2 ПВ
    ADDI $92                  ; 21F4 +С
    CALL compare_pointer_order ; 21F6 ПВ
    BW1 .done                 ; 21F8 УП1
    ADDK 1                    ; 21FA +К ?
    CALL report_pointer_limit ; 21FB ПВ ?

.done:
    RET                       ; 21FD ВВ
    .byte $38, $38            ; 21FE unclassified

; Focus · Pointer comparison · Check the pair order before reading backwards.
.org $2200

; observed · Compare pairs at $66 and $6C
compare_pointers:
    ADD [pointer_0_high]      ; 2200 +Я
    ST A0                     ; 2202 ↑А
    ADD [pointer_3_high]      ; 2203 +Я
    SUB A0                    ; 2205 −А
    XORI $00                  ; 2206 ДС
    BW1 .load_stack_pointer   ; 2208 УП1
    ADD [pointer_3_high]      ; 220A +Я
    SUB A0                    ; 220C −А
    RET                       ; 220D ВВ

.load_stack_pointer:
    ADD [pointer_0_low]       ; 220E +Я
    ST A0                     ; 2210 ↑А
    ADD [pointer_3_low]       ; 2211 +Я
    SUB A0                    ; 2213 −А
    RET                       ; 2214 ВВ

; observed · Read two bytes in reverse through pointer three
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

; observed · Fetch the byte addressed by $6E
; Contract · Select the pointer pair beginning at $6E and return the addressed byte in ACC.
read_pointer_four:
    ADDI pointer_4_high       ; 2227 +С
    CALL read_pointed_byte    ; 2229 ПВ
    RET                       ; 222B ВВ

; observed · Fetch the byte addressed by $6A
read_pointer_two:
    ADDI pointer_2_high       ; 222C +С
    CALL read_pointed_byte    ; 222E ПВ
    RET                       ; 2230 ВВ

; observed · Read pointer two into BF
; Contract · Read through pointer two and save the byte in BF. This entry does not advance the pointer.
fetch_source_character:
    CALL read_pointer_two     ; 2231 ПВ
    ST BF                     ; 2233 ↑В
    RET                       ; 2234 ВВ
    .byte $38                 ; 2235 unclassified

; observed · Read pointer four into BF
load_bf_from_pointer_four:
    CALL read_pointer_four    ; 2236 ПВ
    ST BF                     ; 2238 ↑В
    RET                       ; 2239 ВВ
    .byte $38                 ; 223A unclassified

; observed · Store B0 through [A7]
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

; observed · Write two adjacent bytes through pointer three
; Contract · ACC selects a page-zero source pair. Copy its bytes through pointer three in sequence.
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

; observed · Write B0 through pointer three and check the new position
; Contract · Stage ACC in B0, write it through pointer three and advance the destination.
append_byte:
    ST B0                     ; 2251 ↑В
    ADDI pointer_3_high       ; 2252 +С
    CALL write_pointed_byte   ; 2254 ПВ
    CALL advance_pointer_three ; 2256 ПВ
    CALL compare_pointers     ; 2258 ПВ
    BW2 .resume_report_pointer_limit ; 225A УП2
    RET                       ; 225C ВВ

.resume_report_pointer_limit:
    CALL report_pointer_limit ; 225D ПВ
    .byte $38                 ; 225F unclassified

; observed · Write two adjacent bytes through pointer nine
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

; observed · Packed selector $35 subtracts five
retreat_pointer_three_by_five:
    ADDI $35                  ; 226B +С
    CALL retreat_pointer_by_digit ; 226D ПВ
    RET                       ; 226F ВВ

; Observed from $2DA6. See f-diagnostic-3.
append_pair_seven:
    ADDI $72                  ; 2270 +С
    CALL append_pair_at_pointer_nine ; 2272 ПВ
    RET                       ; 2274 ВВ

; observed · Append two bytes from $80 and $81
append_pair_from_workspace:
    ADDI $80                  ; 2275 +С
    CALL append_pair_at_pointer_nine ; 2277 ПВ
    RET                       ; 2279 ВВ

; Observed from $10AC. See cold-editor-1.
write_through_pair_three:
    ST B0                     ; 227A ↑В
    ADDI $6C                  ; 227B +С
    CALL write_pointed_byte   ; 227D ПВ
    RET                       ; 227F ВВ

; observed · Initialize an indirect pair to $00A8
set_pair_to_a8:
    ST A0                     ; 2280 ↑А
    PAGE                      ; 2281 УСМ
    ST B0                     ; 2282 ↑В
    ST [A0]                   ; 2283 ↑(А)
    ADD A0                    ; 2284 +А
    ADDK.ST 1                 ; 2285 +К↑
    ADDI $A8                  ; 2286 +С
    ST [A0]                   ; 2288 ↑(А)
    RET                       ; 2289 ВВ

; observed · Set the pairs at $84 and $6A to $00A8
initialize_workspace_pointers:
    ADDI pointer_15_high      ; 228A +С
    CALL set_pair_to_a8       ; 228C ПВ
    ADDI pointer_2_high       ; 228E +С
    CALL set_pair_to_a8       ; 2290 ПВ
    RET                       ; 2292 ВВ

; observed · Select the lower bank for the keyboard polling loop
poll_keyboard_across_banks:
    BANK                      ; 2293 УСП
    CALL keyboard_poll        ; 2294 ПВ
    RET                       ; 2296 ВВ ?

; inferred · Store ACC and zero in $6E and $6F
set_pointer_four:
    ST [pointer_4_high]       ; 2297 ↑Я
    ST [pointer_4_low]        ; 2299 ↑Я
    RET                       ; 229B ВВ

; observed · Write ACC through pointer four
; Contract · Write ACC through pointer four using B0 as the data register. Leave the pointer in place.
write_pointer_four:
    ST B0                     ; 229C ↑В
    ADDI pointer_4_high       ; 229D +С
    CALL write_pointed_byte   ; 229F ПВ
    RET                       ; 22A1 ВВ

begin_emit_character_across_banks:
    CALL emit_encoded_byte    ; 22A2 ПВ
    ADDI pointer_15_low       ; 22A4 +С
    CALL increment_pointer    ; 22A6 ПВ
    ADDI $F6                  ; 22A8 +С
    RET                       ; 22AA ВВ

; observed · Save A3 and A4 at $84 and $85
save_workspace_pointer:
    ADD A3                    ; 22AB +А
    ST [pointer_15_high]      ; 22AC ↑Я
    ADD A4                    ; 22AE +А
    ST [pointer_15_low]       ; 22AF ↑Я
    RET                       ; 22B1 ВВ
    .byte $38                 ; 22B2 unclassified

; observed · Return bit seven from $44
; Contract · With ACC zero, mask control_flags to bit seven. W1 reports a clear bit.
test_control_bit_seven:
    ADD [control_flags]       ; 22B3 +Я
    ANDI sign_bit             ; 22B5 ∧
    RET                       ; 22B7 ВВ

; observed · Return bit five from $44
; Contract · With ACC zero, mask control_flags to bit five. W1 reports a clear bit.
test_control_bit_five:
    ADD [control_flags]       ; 22B8 +Я
    ANDI $20                  ; 22BA ∧
    RET                       ; 22BC ВВ

; observed · Return bit six from $44
test_control_bit_six:
    ADD [control_flags]       ; 22BD +Я
    ANDI $40                  ; 22BF ∧
    RET                       ; 22C1 ВВ

; observed · Return bit four from $44
; Contract · With ACC zero, test bit four of control_flags. The power routine uses it to select real arithmetic.
test_control_bit_four:
    ADD [control_flags]       ; 22C2 +Я
    ANDI $10                  ; 22C4 ∧
    RET                       ; 22C6 ВВ
    .byte $24, $4F, $20, $0F, $3B ; 22C7 unclassified

; observed · Isolate and toggle bit seven in B2
invert_sign_mask:
    ADD B2                    ; 22CC +В
    ANDI sign_bit             ; 22CD ∧
    XORI $80                  ; 22CF ДС
    RET                       ; 22D1 ВВ

; observed · Copy pointer two to four and advance pointer two
copy_then_advance_pointer:
    CALL copy_pointer_two_to_four ; 22D2 ПВ
    CALL advance_pointer_two  ; 22D4 ПВ
    RET                       ; 22D6 ВВ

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
