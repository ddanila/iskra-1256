; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Two-byte pointers and the descending byte stack
; ===============================================

.org $2000

; observed · Increment $6A:$6B
; Advance pointer two. Carry out of its low byte advances the page.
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
; Recorded calls · changed on return A0
increment_pointer:
    ST A0                     ; 2014 ↑А
    PAGE                      ; 2015 УСМ
    ADD [A0]                  ; 2016 +(А)
    ADDK.ST 1                 ; 2017 +К↑
    BW2 .carry                ; 2018 УП2
    RET                       ; 201A ВВ

.carry:
    ADD A0                    ; 201B +А
    SUBK.ST 1                 ; 201C −К↑
    ADD [A0]                  ; 201D +(А)
    ADDK.ST 1                 ; 201E +К↑
    RET                       ; 201F ВВ

; observed · Increment the pair at $6E
; Recorded calls · changed on return A0
advance_pointer_four:
    ADDI pointer_4_low        ; 2020 +С
    CALL increment_pointer    ; 2022 ПВ
    RET                       ; 2024 ВВ

; observed · Increment the pair at $66
; Recorded calls · changed on return A0
advance_stack_pointer:
    ADDI pointer_0_low        ; 2025 +С
    CALL increment_pointer    ; 2027 ПВ
    RET                       ; 2029 ВВ

; observed · Increment the pair at $6A twice
advance_pointer_two_twice:
    CALL advance_pointer_two  ; 202A ПВ
    CALL advance_pointer_two  ; 202C ПВ
    RET                       ; 202E ВВ

; observed · Select a pair by the high nibble and read its low byte
; Recorded calls · changed on return A0, A1
fetch_pointer_low:
    ST A0                     ; 202F ↑А
    ADD.H A0                  ; 2030 +СА
    ADD.H A0                  ; 2031 +СА
    ADDI pointer_0_low        ; 2032 +С
    ST A1                     ; 2034 ↑А
    PAGE                      ; 2035 УСМ
    ADD [A1]                  ; 2036 +(А)
    RET                       ; 2037 ВВ

; observed · Low nibble addition
; Recorded calls · changed on return A0, A1
add_low_digit:
    CALL fetch_pointer_low    ; 2038 ПВ
    ADD.L A0                  ; 203A +МА
    ST [A1]                   ; 203B ↑(А)
    BW2 .carry                ; 203C УП2
    RET                       ; 203E ВВ

.carry:
    ADD A1                    ; 203F +А
    SUBK.ST 1                 ; 2040 −К↑
    ADD [A1]                  ; 2041 +(А)
    ADDK.ST 1                 ; 2042 +К↑
    RET                       ; 2043 ВВ

; observed · Packed selector $42 adds two to pointer four
advance_pointer_four_by_two:
    ADDI $42                  ; 2044 +С
    CALL add_low_digit        ; 2046 ПВ
    RET                       ; 2048 ВВ

; observed · Low nibble subtraction
; Recorded calls · changed on return A0, A1
subtract_low_digit:
    CALL fetch_pointer_low    ; 2049 ПВ
    SUB.L A0                  ; 204B −МА
    ST [A1]                   ; 204C ↑(А)
    BW2 .done                 ; 204D УП2
    ADD A1                    ; 204F +А
    SUBK.ST 1                 ; 2050 −К↑
    ADD [A1]                  ; 2051 +(А)
    SUBK.ST 1                 ; 2052 −К↑

.done:
    RET                       ; 2053 ВВ

; observed · Packed selector $32 subtracts two from pointer three
retreat_pointer_three_by_two:
    ADDI $32                  ; 2054 +С
    CALL subtract_low_digit   ; 2056 ПВ
    RET                       ; 2058 ВВ

; observed · Borrow across bytes via A0
; Recorded calls · changed on return A0
decrement_pointer:
    ST A0                     ; 2059 ↑А
    PAGE                      ; 205A УСМ
    ADD [A0]                  ; 205B +(А)
    SUBK.ST 1                 ; 205C −К↑
    BW2 .done                 ; 205D УП2
    ADD A0                    ; 205F +А
    SUBK.ST 1                 ; 2060 −К↑
    ADD [A0]                  ; 2061 +(А)
    SUBK.ST 1                 ; 2062 −К↑

.done:
    RET                       ; 2063 ВВ

; observed · Decrement $66:$67
; Recorded calls · changed on return A0
retreat_stack_pointer:
    ADDI pointer_0_low        ; 2064 +С
    CALL decrement_pointer    ; 2066 ПВ
    RET                       ; 2068 ВВ

; observed · Decrement the pair at $6A
; Recorded calls · changed on return A0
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
; Recorded calls · changed on return A0, A1
compare_pointer_high:
    CALL split_pair_offsets   ; 207B ПВ

; observed · Subtract the bytes addressed by A1 and A0 and test zero
; Recorded calls · read before write A0, A1
compare_pointed_bytes:
    ADD [A0]                  ; 207D +(А)
    SUB [A1]                  ; 207E −(А)
    XORI $00                  ; 207F ДС
    RET                       ; 2081 ВВ

; observed · Check high bytes before comparing low bytes
; Recorded calls · changed on return A0, A1
compare_pointer_order:
    CALL compare_pointer_high ; 2082 ПВ
    BW1 .add_a1               ; 2084 УП1
    ADD [A0]                  ; 2086 +(А)
    SUB [A1]                  ; 2087 −(А)
    RET                       ; 2088 ВВ

.add_a1:
    ADD A1                    ; 2089 +А
    ADDK.ST 1                 ; 208A +К↑
    ADD A0                    ; 208B +А
    ADDK.ST 1                 ; 208C +К↑
    ADD [A1]                  ; 208D +(А)
    SUB [A0]                  ; 208E −(А)
    BW2 .addk_1               ; 208F УП2
    SUBK 1                    ; 2091 −К
    ADDK 1                    ; 2092 +К
    RET                       ; 2093 ВВ

.addk_1:
    ADDK 1                    ; 2094 +К
    RET                       ; 2095 ВВ

; observed · Test low bytes only when the high bytes match
; Recorded calls · changed on return A0, A1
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
; Recorded calls · changed on return A0, A1
copy_pointer_two_to_four:
    ADDI $24                  ; 20AD +С
    CALL copy_pointer         ; 20AF ПВ
    RET                       ; 20B1 ВВ

; observed · Use packed source and destination $38
; Recorded calls · changed on return A0, A1
copy_pointer_three_to_eight:
    ADDI $38                  ; 20B2 +С
    CALL copy_pointer         ; 20B4 ПВ
    RET                       ; 20B6 ВВ

; observed · Use packed source and destination $42
; Recorded calls · changed on return A0, A1
copy_pointer_four_to_two:
    ADDI $42                  ; 20B7 +С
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
; Recorded calls · changed on return B0
decode_digit:
    ST B0                     ; 20CA ↑В
    ADDI $39                  ; 20CB +С
    SUB B0                    ; 20CD −В
    BW2 .add_b0               ; 20CE УП2
    RET                       ; 20D0 ВВ

.add_b0:
    ADD B0                    ; 20D1 +В
    ADDI $D0                  ; 20D2 +С
    RET                       ; 20D4 ВВ

; observed · Test a digit first then check the letter bounds
; Recorded calls · changed on return B0
classify_digit_or_letter:
    CALL decode_digit         ; 20D5 ПВ
    BW2 .done                 ; 20D7 УП2
    ADDI $40                  ; 20D9 +С
    SUB B0                    ; 20DB −В
    BW2 .add_b0               ; 20DC УП2
    ADDI $5A                  ; 20DE +С
    SUB B0                    ; 20E0 −В
    BW2 .done                 ; 20E1 УП2

.add_b0:
    ADD B0                    ; 20E3 +В
    ADDI $A0                  ; 20E4 +С
    BW2 .addi_7e              ; 20E6 УП2
    RET                       ; 20E8 ВВ

.addi_7e:
    ADDI $7E                  ; 20E9 +С
    SUB B0                    ; 20EB −В

.done:
    RET                       ; 20EC ВВ

; inferred · Load error selector eleven and transfer to the lower bank
report_pointer_limit:
    ADDI $0B                  ; 20ED +С
    BANK                      ; 20EF УСП
    CALL begin_store_ba_and_clear_a2 ; 20F0 ПВ
    ADD [interpreter_state]   ; 20F2 +Я
    SUBK 2                    ; 20F4 −К
    BW2 .call                 ; 20F5 УП2
    ST [console_mode]         ; 20F7 ↑Я ?
    ADDK 1                    ; 20F9 +К ?
    ST [pointer_flag]         ; 20FA ↑Я ?
    CALL poll_keyboard_across_banks ; 20FC ПВ ?

.call:
    CALL begin_store_ba_and_clear_a2_with_3 ; 20FE ПВ

.org $2100

; catalog-boiler · from $3390 to RET $2126 · ACC $00 → $00
load_pointer_15_high_into_a3:
    ADD [pointer_15_high]     ; 2100 +Я
    ST A3                     ; 2102 ↑А
    ADD [pointer_15_low]      ; 2103 +Я
    ST A4                     ; 2105 ↑А
    ADDI pointer_4_low        ; 2106 +С
    CALL copy_pointer         ; 2108 ПВ

.addi_85:
    ADDI pointer_15_low       ; 210A +С
    CALL decrement_pointer    ; 210C ПВ
    ADDI pointer_15_high      ; 210E +С
    CALL read_pointed_byte    ; 2110 ПВ
    CALL classify_digit_or_letter ; 2112 ПВ
    BW2 .addi_85              ; 2114 УП2
    ADDI pointer_15_low       ; 2116 +С
    CALL increment_pointer    ; 2118 ПВ

.addi_84:
    ADDI pointer_15_high      ; 211A +С
    CALL read_pointed_byte    ; 211C ПВ
    CALL begin_emit_character_across_banks ; 211E ПВ
    CALL compare_pointer_equality ; 2120 ПВ
    BNW1 .addi_84             ; 2122 УП0
    CALL save_workspace_pointer ; 2124 ПВ
    RET                       ; 2126 ВВ

; observed · Resolve page and A7 from pointer pair
; Recorded calls · changed on return A0, A7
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

; catalog-boiler · from $3457 to RET $213B · ACC $0D → $00
begin_device_read:
    BANK                      ; 2138 УСП
    CALL save_b0_and_read_device ; 2139 ПВ
    RET                       ; 213B ВВ

; Static call candidate. Bank selection and return path need a trace.
add_1_into_editor_switch:
    ADDK 1                    ; 213C +К ?
    ST [editor_switch]        ; 213D ↑Я ?

; Static call candidate. Bank selection and return path need a trace.
invoke_add_pointer_1_low_into_ba:
    BANK                      ; 213F УСП ?
    CALL add_pointer_1_low_into_ba ; 2140 ПВ ?

set_pointer_flag:
    ADDK 1                    ; 2142 +К
    ST [pointer_flag]         ; 2143 ↑Я
    ST [console_mode]         ; 2145 ↑Я
    RET                       ; 2147 ВВ

; Static call candidate. Bank selection and return path need a trace.
save_b0_then_addk_1:
    ST B0                     ; 2148 ↑В ?
    ADDK 1                    ; 2149 +К ?
    ST [editor_switch]        ; 214A ↑Я ?
    ADD B0                    ; 214C +В ?

; Static call candidate. Bank selection and return path need a trace.
invoke_editor_store_ba_and_clear_a2:
    BANK                      ; 214D УСП
    CALL editor_store_ba_and_clear_a2 ; 214E ПВ
    JMP set_pointer_flag      ; 2150 БП

; observed · Indirect fetch using $66
; Recorded calls · changed on return A0, A7, B0
fetch_stack_pointer:
    ADDI pointer_0_high       ; 2152 +С
    CALL read_pointed_byte    ; 2154 ПВ
    ST B0                     ; 2156 ↑В
    CALL advance_stack_pointer ; 2157 ПВ
    ADD B0                    ; 2159 +В
    RET                       ; 215A ВВ

; observed · Push two adjacent bytes through descending pointer zero
; Recorded calls · changed on return A0, A2, A7, B0
push_pair:
    ST A2                     ; 215B ↑А
    CALL retreat_stack_pointer ; 215C ПВ
    ADD [A2]                  ; 215E +(А)
    ST B0                     ; 215F ↑В
    ADDI pointer_0_high       ; 2160 +С
    CALL write_pointed_byte   ; 2162 ПВ
    CALL retreat_stack_pointer ; 2164 ПВ
    CALL compare_pointers     ; 2166 ПВ
    BW2 .resume_report_pointer_limit ; 2168 УП2
    ADD A2                    ; 216A +А
    SUBK.ST 1                 ; 216B −К↑
    ADD [A2]                  ; 216C +(А)
    ST B0                     ; 216D ↑В
    ADDI pointer_0_high       ; 216E +С
    CALL write_pointed_byte   ; 2170 ПВ
    RET                       ; 2172 ВВ

.resume_report_pointer_limit:
    CALL report_pointer_limit ; 2173 ПВ ?

; observed · Read two successive stack bytes into the pair at A1
; ACC supplies the destination offset. Read two consecutive bytes and advance pointer zero twice.
pop_pair:
    ST A1                     ; 2175 ↑А
    ADDI pointer_0_high       ; 2176 +С
    CALL read_pointed_byte    ; 2178 ПВ
    ST [A1]                   ; 217A ↑(А)
    CALL advance_stack_pointer ; 217B ПВ
    ADD A1                    ; 217D +А
    ADDK.ST 1                 ; 217E +К↑
    ADDI pointer_0_high       ; 217F +С
    CALL read_pointed_byte    ; 2181 ПВ
    ST [A1]                   ; 2183 ↑(А)
    CALL advance_stack_pointer ; 2184 ПВ
    RET                       ; 2186 ВВ

; observed · Select the lower bank and output an encoded character
emit_character_across_banks:
    BANK                      ; 2187 УСП
    CALL emit_encoded_character ; 2188 ПВ
    RET                       ; 218A ВВ

; observed · Increment the pair at $6C
; Recorded calls · changed on return A0
advance_pointer_three:
    ADDI pointer_3_low        ; 218B +С
    CALL increment_pointer    ; 218D ПВ
    RET                       ; 218F ВВ

; observed · Decrement the pair at $6C
; Recorded calls · changed on return A0
retreat_pointer_three:
    ADDI pointer_3_low        ; 2190 +С
    CALL decrement_pointer    ; 2192 ПВ
    RET                       ; 2194 ВВ

; observed · Retreat pointer three before fetching a byte
; Recorded calls · changed on return A0, A7
read_previous_byte:
    CALL retreat_pointer_three ; 2195 ПВ
    ADDI pointer_3_high       ; 2197 +С
    CALL read_pointed_byte    ; 2199 ПВ
    RET                       ; 219B ВВ

; inferred · Store BF via B0 through pointer nine
write_bf_at_pointer_nine:
    ADD BF                    ; 219C +В ?
    ST B0                     ; 219D ↑В ?
    ST A0                     ; 219E ↑А ?
    ADDI pointer_9_high       ; 219F +С ?
    CALL write_pointed_byte   ; 21A1 ПВ ?
    RET                       ; 21A3 ВВ ?

; observed · Test both bytes of the pair addressed by ACC
; Recorded calls · changed on return A0
test_pair_zero:
    ST A0                     ; 21A4 ↑А
    PAGE                      ; 21A5 УСМ
    SUB [A0]                  ; 21A6 −(А)
    BW1 .add_a0               ; 21A7 УП1
    RET                       ; 21A9 ВВ
    .byte $38                 ; 21AA unclassified

.add_a0:
    ADD A0                    ; 21AB +А
    ADDK.ST 1                 ; 21AC +К↑
    ADD [A0]                  ; 21AD +(А)
    XORI $00                  ; 21AE ДС
    RET                       ; 21B0 ВВ

; observed · Advance pointer one, fetch via the lower bank and save at $47
; Recorded calls · changed on return B0
advance_and_fetch:
    CALL advance_pointer_one  ; 21B1 ПВ
    BANK                      ; 21B3 УСП
    CALL fetch_translation_table ; 21B4 ПВ
    ST [current_byte]         ; 21B6 ↑Я
    RET                       ; 21B8 ВВ

; catalog-product · from $270A to RET $21BC · ACC $00 → $00
pointers_editor_store_workspace_mode:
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
; Recorded calls · changed on return A0, A7
read_previous_into_flags:
    CALL read_previous_byte   ; 21C3 ПВ
    ST [control_flags]        ; 21C5 ↑Я
    RET                       ; 21C7 ВВ

; observed · Read into the pair ending at $75
; Recorded calls · changed on return A0, A1, A7
pop_pointer_seven:
    ADDI pointer_7_low        ; 21C8 +С
    CALL read_pair_backwards  ; 21CA ПВ
    RET                       ; 21CC ВВ

; observed · Push the byte held at $47
; Recorded calls · changed on return A0, A7, B0
push_current_byte:
    ADD [current_byte]        ; 21CD +Я
    CALL push_byte            ; 21CF ПВ
    RET                       ; 21D1 ВВ

; observed · Pop into $6E and $6F
; Recorded calls · changed on return A0, A1, A7
pop_pointer_four:
    ADDI pointer_4_high       ; 21D2 +С
    CALL pop_pair             ; 21D4 ПВ
    RET                       ; 21D6 ВВ

; observed · Append the pair starting at $74
; Recorded calls · changed on return A0, A1, A7, B0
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
; Recorded calls · changed on return A7, B0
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
; Recorded calls · changed on return A0, A1, A7, B0
append_byte_at_pointer_nine:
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

.org $2200

; observed · Compare pairs at $66 and $6C
; Recorded calls · changed on return A0
compare_pointers:
    ADD [pointer_0_high]      ; 2200 +Я
    ST A0                     ; 2202 ↑А
    ADD [pointer_3_high]      ; 2203 +Я
    SUB A0                    ; 2205 −А
    XORI $00                  ; 2206 ДС
    BW1 .add_pointer_0_low    ; 2208 УП1
    ADD [pointer_3_high]      ; 220A +Я
    SUB A0                    ; 220C −А
    RET                       ; 220D ВВ

.add_pointer_0_low:
    ADD [pointer_0_low]       ; 220E +Я
    ST A0                     ; 2210 ↑А
    ADD [pointer_3_low]       ; 2211 +Я
    SUB A0                    ; 2213 −А
    RET                       ; 2214 ВВ

; observed · Read two bytes in reverse through pointer three
; Recorded calls · changed on return A0, A1, A7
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
; Recorded calls · changed on return A0, A7
read_pointer_four:
    ADDI pointer_4_high       ; 2227 +С
    CALL read_pointed_byte    ; 2229 ПВ
    RET                       ; 222B ВВ

; observed · Fetch the byte addressed by $6A
; Recorded calls · changed on return A0, A7
read_pointer_two:
    ADDI pointer_2_high       ; 222C +С
    CALL read_pointed_byte    ; 222E ПВ
    RET                       ; 2230 ВВ

; observed · Read pointer two into BF
; Recorded calls · changed on return A0, A7, BF
load_bf_from_pointer_two:
    CALL read_pointer_two     ; 2231 ПВ
    ST BF                     ; 2233 ↑В
    RET                       ; 2234 ВВ
    .byte $38                 ; 2235 unclassified

; observed · Read pointer four into BF
; Recorded calls · changed on return A0, A7, BF
load_bf_from_pointer_four:
    CALL read_pointer_four    ; 2236 ПВ
    ST BF                     ; 2238 ↑В
    RET                       ; 2239 ВВ
    .byte $38                 ; 223A unclassified

; observed · Store B0 through [A7]
; Recorded calls · read before write B0 · changed on return A0, A7
write_pointed_byte:
    CALL resolve_pointer      ; 223B ПВ
    PAGE                      ; 223D УСМ
    ADD B0                    ; 223E +В
    ST [A7]                   ; 223F ↑(А)
    PAGE                      ; 2240 УСМ
    RET                       ; 2241 ВВ
    .byte $38, $38            ; 2242 unclassified

; observed · Write two adjacent bytes through pointer three
; Recorded calls · changed on return A0, A1, A7, B0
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
; Recorded calls · changed on return A0, A7, B0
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
; Recorded calls · changed on return A0, A1, A2, A7, B0
append_pair_at_pointer_nine:
    ST A2                     ; 2260 ↑А
    PAGE                      ; 2261 УСМ
    ADD [A2]                  ; 2262 +(А)
    CALL append_byte_at_pointer_nine ; 2263 ПВ
    ADD A2                    ; 2265 +А
    ADDK.ST 1                 ; 2266 +К↑
    ADD [A2]                  ; 2267 +(А)
    CALL append_byte_at_pointer_nine ; 2268 ПВ
    RET                       ; 226A ВВ

; observed · Packed selector $35 subtracts five
retreat_pointer_three_by_five:
    ADDI $35                  ; 226B +С
    CALL subtract_low_digit   ; 226D ПВ
    RET                       ; 226F ВВ
    .byte $23, $72, $02, $60, $3B ; 2270 unclassified

; observed · Append two bytes from $80 and $81
; Recorded calls · changed on return A0, A1, A2, A7, B0
append_pair_from_workspace:
    ADDI $80                  ; 2275 +С
    CALL append_pair_at_pointer_nine ; 2277 ПВ
    RET                       ; 2279 ВВ
    .byte $C0, $23, $6C, $02, $3B, $3B ; 227A unclassified

; observed · Initialize an indirect pair to $00A8
; Recorded calls · changed on return A0, B0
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
; Recorded calls · changed on return A0, B0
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
    ST [pointer_4_high]       ; 2297 ↑Я ?
    ST [pointer_4_low]        ; 2299 ↑Я ?
    RET                       ; 229B ВВ ?

; observed · Write ACC through pointer four
; Recorded calls · changed on return A0, A7, B0
write_pointer_four:
    ST B0                     ; 229C ↑В
    ADDI pointer_4_high       ; 229D +С
    CALL write_pointed_byte   ; 229F ПВ
    RET                       ; 22A1 ВВ

; Recorded calls · changed on return A0, B0, B5, B6
begin_emit_character_across_banks:
    CALL emit_character_across_banks ; 22A2 ПВ
    ADDI pointer_15_low       ; 22A4 +С
    CALL increment_pointer    ; 22A6 ПВ
    ADDI $F6                  ; 22A8 +С
    RET                       ; 22AA ВВ

; observed · Save A3 and A4 at $84 and $85
; Recorded calls · read before write A3, A4
save_workspace_pointer:
    ADD A3                    ; 22AB +А
    ST [pointer_15_high]      ; 22AC ↑Я
    ADD A4                    ; 22AE +А
    ST [pointer_15_low]       ; 22AF ↑Я
    RET                       ; 22B1 ВВ
    .byte $38                 ; 22B2 unclassified

; observed · Return bit seven from $44
test_control_bit_seven:
    ADD [control_flags]       ; 22B3 +Я
    ANDI sign_bit             ; 22B5 ∧
    RET                       ; 22B7 ВВ

; observed · Return bit five from $44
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
; Recorded calls · changed on return A0, A1
copy_then_advance_pointer:
    CALL copy_pointer_two_to_four ; 22D2 ПВ
    CALL advance_pointer_two  ; 22D4 ПВ
    RET                       ; 22D6 ВВ

; Recorded calls · changed on return B0
begin_advance_and_fetch:
    CALL advance_and_fetch    ; 22D7 ПВ
    ADD [current_byte]        ; 22D9 +Я
    ANDI $E0                  ; 22DB ∧
    BW1 .advance_pointer_one  ; 22DD УП1
    ADD [current_byte]        ; 22DF +Я
    ANDI $C0                  ; 22E1 ∧
    XORI $80                  ; 22E3 ДС
    BNW1 begin_advance_and_fetch ; 22E5 УП0
    ADD [current_byte]        ; 22E7 +Я
    ANDI $10                  ; 22E9 ∧
    BNW1 .advance_pointer_one ; 22EB УП0
    RET                       ; 22ED ВВ

.advance_pointer_one:
    CALL advance_pointer_one  ; 22EE ПВ
    JMP begin_advance_and_fetch ; 22F0 БП
    .byte $24, $31, $20, $01, $2D, $FA, $07, $56 ; 22F2 unclassified
    .byte $6C, $25, $31, $30, $0F, $82 ; 22FA unclassified
