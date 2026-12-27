; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Statement execution and gaps in the reconstructed ROM
; =====================================================

; Focus · Statement formats · Read retained bytes alongside the reconstructed selectors.
.org $2000

; Contract · With ACC zero, set statement_marker to one before comparing the offsets in A2 and B6.
set_statement_marker:
    ADDK 1                    ; 2000 +К

; observed · Save ACC at $7D and compare A2 with B6
save_and_compare_destination:
    ST [statement_marker]     ; 2001 ↑Я
    ADD A2                    ; 2003 +А
    SUB B6                    ; 2004 −В
    SUBK 1                    ; 2005 −К
    BW2 .retreat              ; 2006 УП2
    ADD B0                    ; 2008 +В
    SUB BB                    ; 2009 −В
    SUBK 1                    ; 200A −К
    BNW1 .done                ; 200B УП0

.retreat:
    CALL retreat_destination_pointer ; 200D ПВ
    ADD [statement_marker]    ; 200F +Я
    ST [A2]                   ; 2011 ↑(А)
    PAGE                      ; 2012 УСМ
    CALL advance_destination_pointer ; 2013 ПВ

.done:
    RET                       ; 2015 ВВ

copy_a7_low_to_saved_start:
    ADD.L A7                  ; 2016 +МА
    ST [saved_start]          ; 2017 ↑Я
    ADDK 3                    ; 2019 +К
    ST B5                     ; 201A ↑В
    ADD.H A7                  ; 201B +СА
    CALL check_saved_offset   ; 201C ПВ
    ADDK 2                    ; 201E +К
    ST B5                     ; 201F ↑В
    ADD.L A1                  ; 2020 +МА
    CALL check_saved_offset   ; 2021 ПВ
    ADDK 1                    ; 2023 +К
    ST B5                     ; 2024 ↑В
    ADD.H A1                  ; 2025 +СА
    CALL check_saved_offset   ; 2026 ПВ
    ADD.H A1                  ; 2028 +СА
    ST B4                     ; 2029 ↑В

.compare_format:
    SUB B4                    ; 202A −В
    BW2 .save_format          ; 202B УП2
    ADDK 3                    ; 202D +К · fields-short
    ADD [format_nibble]       ; 202E +Я · fields-short
    ST [format_nibble]        ; 2030 ↑Я · fields-short
    ADD B4                    ; 2032 +В · fields-short
    SUBK.ST 1                 ; 2033 −К↑ · fields-short
    JMP .compare_format       ; 2034 БП · fields-short

.save_format:
    ST B5                     ; 2036 ↑В
    ADD.L A4                  ; 2037 +МА
    CALL check_saved_offset   ; 2038 ПВ
    ADD.L A4                  ; 203A +МА
    ST B4                     ; 203B ↑В
    SUB B4                    ; 203C −В
    BW2 exit_digit            ; 203D УП2
    .byte $23                 ; 203F unclassified

.org $2047
    .hole 2                   ; 2047 unresolved A6

.org $2059
    .hole 3                   ; 2059 unresolved A6

.org $2066
    .hole 1                   ; 2066 unresolved A6

.org $2077
    .hole 4                   ; 2077 unresolved A6

.org $207D
    .hole 1                   ; 207D unresolved A6

.org $2081

load_operand_cursor:
    BANK                      ; 2081 УСП
    CALL load_cursor_from_program ; 2082 ПВ
    CALL previous_byte_across_banks ; 2084 ПВ
    ADD A5                    ; 2086 +А
    ST [expression_cell]      ; 2087 ↑Я
    BANK                      ; 2089 УСП
    CALL decode_index_for_scan ; 208A ПВ
    BANK                      ; 208C УСП
    CALL prepare_second_group_copy ; 208D ПВ
    BANK                      ; 208F УСП
    CALL read_digit_prefix_and_operand ; 2090 ПВ
    ADD B3                    ; 2092 +В
    ST [index_sign]           ; 2093 ↑Я
    BANK                      ; 2095 УСП
    CALL add_path             ; 2096 ПВ
    ADD [expression_cell]     ; 2098 +Я
    ST A5                     ; 209A ↑А
    BANK                      ; 209B УСП
    CALL decode_index_by_high_nibble ; 209C ПВ
    BW2 .set_operand_descriptor ; 209E УП2
    ADD B2                    ; 20A0 +В
    ANDI sign_bit             ; 20A1 ∧
    BNW1 reject_negative_index_step ; 20A3 УП0
    ST [A2]                   ; 20A5 ↑(А)
    ADD A2                    ; 20A6 +А
    ST A5                     ; 20A7 ↑А
    ADD B2                    ; 20A8 +В
    ANDI $40                  ; 20A9 ∧
    BNW1 compare_limit        ; 20AB УП0
    BANK                      ; 20AD УСП
    CALL prepare_second_destination ; 20AE ПВ
    BANK                      ; 20B0 УСП
    CALL mask_b3_with_3f      ; 20B1 ПВ
    ADD A1                    ; 20B3 +А
    ST [A5]                   ; 20B4 ↑(А)
    BANK                      ; 20B5 УСП
    CALL prepare_second_group_copy ; 20B6 ПВ
    JMP compare_limit         ; 20B8 БП

.set_operand_descriptor:
    ADDI $C0                  ; 20BA +С
    ST BF                     ; 20BC ↑В
    BANK                      ; 20BD УСП
    CALL load_1_into_b5       ; 20BE ПВ

.org $20DB
    .hole 3                   ; 20DB unresolved A6

.org $20E8
    .hole 2                   ; 20E8 unresolved A6

.org $20F5
    .hole 6                   ; 20F5 unresolved A6

.org $20FE
    .hole 2                   ; 20FE unresolved A6

; Focus · Editor continuations · Locate the copy, prompt and edit re-entry points.
.org $2100

initialize_grammar_page:
    ST A0                     ; 2100 ↑А
    ADDI $0E                  ; 2101 +С
    ST [grammar_page_code]    ; 2103 ↑Я
    CALL reload_cursor_before_operand ; 2105 ПВ
    ADD B6                    ; 2107 +В
    ST A2                     ; 2108 ↑А
    ADD B0                    ; 2109 +В
    ST BB                     ; 210A ↑В
    ADDI $17                  ; 210B +С
    ST A6                     ; 210D ↑А
    ST.L A3                   ; 210E ↑МА
    ST A4                     ; 210F ↑А
    ST BF                     ; 2110 ↑В
    ST [grammar_state]        ; 2111 ↑Я
    ST [$07]                  ; 2113 ↑Я
    ST [format_nibble]        ; 2115 ↑Я
    ST [end_marker]           ; 2117 ↑Я
    ST [$05]                  ; 2119 ↑Я
    ST [$6C]                  ; 211B ↑Я
    ST [operator_flag]        ; 211D ↑Я
    ST [saved_start]          ; 211F ↑Я
    ADD [editor_flags]        ; 2121 +Я
    ADDK.ST 1                 ; 2123 +К↑
    ST [saved_output_setting] ; 2124 ↑Я
    ADD B9                    ; 2126 +В
    ST [translation_b9]       ; 2127 ↑Я
    ADD B1                    ; 2129 +В
    ST [translation_b1]       ; 212A ↑Я
    ST B1                     ; 212C ↑В
    ADD B2                    ; 212D +В
    ST [translation_b2]       ; 212E ↑Я
    CALL enter_grammar_lookup ; 2130 ПВ
    RET                       ; 2132 ВВ

; observed · Decrement BB:A2 with borrow and select the new page
; Contract · Retreat BB:A2 and select the resulting destination page. Borrow crosses the page boundary.
retreat_destination_pointer:
    ADD A2                    ; 2133 +А
    SUBK.ST 1                 ; 2134 −К↑
    BW2 .select_page          ; 2135 УП2
    ADD BB                    ; 2137 +В
    SUBK.ST 1                 ; 2138 −К↑

.select_page:
    ADD BB                    ; 2139 +В
    PAGE                      ; 213A УСМ
    RET                       ; 213B ВВ

check_cursor_wrap:
    ADD B1                    ; 213C +В
    ADDK 1                    ; 213D +К
    BW2 finish_cursor_check   ; 213E УП2

.org $214B
    .hole 1                   ; 214B unresolved A6

.org $2180
    ST B7                     ; 2180 ↑В
    ADD B0                    ; 2181 +В
    ST BB                     ; 2182 ↑В
    RET                       ; 2183 ВВ

    ADD A4                    ; 2184 +А
    SUBK.ST 1                 ; 2185 −К↑
    BW2 .retreat_copy_source  ; 2186 УП2
    ADD BA                    ; 2188 +В
    SUBK.ST 1                 ; 2189 −К↑

.retreat_copy_source:
    ADD A0                    ; 218A +А
    SUBK.ST 1                 ; 218B −К↑
    BW2 .read_source_byte     ; 218C УП2
    ADD B0                    ; 218E +В ?
    SUBK.ST 1                 ; 218F −К↑ ?

.read_source_byte:
    ADD B0                    ; 2190 +В
    PAGE                      ; 2191 УСМ
    ADD [A0]                  ; 2192 +(А)
    ST A2                     ; 2193 ↑А
    ADD BA                    ; 2194 +В
    PAGE                      ; 2195 УСМ
    ADD A2                    ; 2196 +А
    ST [A4]                   ; 2197 ↑(А)
    JMP compare_tail_low      ; 2198 БП

; prompt_continue · switch banks for the colon prompt, then select input.
    BANK                      ; 219A УСП
    CALL colon_prompt         ; 219B ПВ
    CALL select_prompt_input  ; 219D ПВ
    ADD [selected_input]      ; 219F +Я
    ST [expression_cell]      ; 21A1 ↑Я
    BANK                      ; 21A3 УСП
    CALL initialize_input_buffer ; 21A4 ПВ

; edit_continue · take the saved editor boundary as the next offset.
    ADD [editor_boundary]     ; 21A6 +Я
    ST A1                     ; 21A8 ↑А
    ADD B2                    ; 21A9 +В
    SUB A1                    ; 21AA −А
    BW2 prompt_continue       ; 21AB УП2
    CALL initialize_grammar_page ; 21AD ПВ
    SUBK 3                    ; 21AF −К
    ADD.H A3                  ; 21B0 +СА
    BW1 command_dispatch      ; 21B1 УП1
    ADD [editor_boundary]     ; 21B3 +Я
    ADDK 1                    ; 21B5 +К
    BW2 immediate_cursor      ; 21B6 УП2
    ADD A7                    ; 21B8 +А
    ST BC                     ; 21B9 ↑В
    ADD BD                    ; 21BA +В
    ST BA                     ; 21BB ↑В
    ADD A7                    ; 21BC +А
    ST [window_low]           ; 21BD ↑Я
    ADD BD                    ; 21BF +В

.org $21D7
    .hole 1                   ; 21D7 unresolved A6

.org $21E0
    .hole 2                   ; 21E0 unresolved A6

.org $21EB
    .hole 1                   ; 21EB unresolved A6

.org $21FF
    .hole 1                   ; 21FF unresolved A6

; Focus · Numeric format · Compare the count test with fixed-point conversion.
.org $2200

begin_read_count:
    CALL read_count           ; 2200 ПВ
    ADDK 1                    ; 2202 +К
    ST A6                     ; 2203 ↑А
    CALL tape_program_previous_program_byte ; 2204 ПВ

read_transfer_pair:
    ST A0                     ; 2206 ↑А
    CALL previous_byte_across_banks ; 2207 ПВ
    CALL save_and_switch_cursor ; 2209 ПВ
    ADD A5                    ; 220B +А
    ST A2                     ; 220C ↑А
    BANK                      ; 220D УСП
    CALL pack_decimal_digits  ; 220E ПВ
    ADD.L A2                  ; 2210 +МА
    SUBK 1                    ; 2211 −К
    ST B5                     ; 2212 ↑В
    BW2 .save_grammar_page    ; 2213 УП2
    CALL test_doubled_count_for_fourteen ; 2215 ПВ

.save_grammar_page:
    ADD B5                    ; 2217 +В
    ST [grammar_page_code]    ; 2218 ↑Я
    ADD.H A0                  ; 221A +СА
    ADD.H A2                  ; 221B +СА
    ST.H A4                   ; 221C ↑СА
    BANK                      ; 221D УСП
    CALL select_first_digit_group ; 221E ПВ
    ADDK 4                    ; 2220 +К
    SUB.H A4                  ; 2221 −СА
    BW2 .write_transfer_header ; 2222 УП2
    ADDI $32                  ; 2224 +С
    CALL store_and_retreat_offset ; 2226 ПВ
    ADDI $64                  ; 2228 +С

.write_transfer_header:
    ADDI $12                  ; 222A +С
    CALL store_and_retreat_offset ; 222C ПВ
    ADDI $80                  ; 222E +С
    CALL store_and_retreat_offset ; 2230 ПВ
    ADD BE                    ; 2232 +В
    ST BD                     ; 2233 ↑В
    ADD [$39]                 ; 2234 +Я
    ST BE                     ; 2236 ↑В
    ADDK 1                    ; 2237 +К
    ST [transfer_count_flag]  ; 2238 ↑Я
    JMP stage_variable_index  ; 223A БП

signal_invalid_binary_format:
    BANK                      ; 223C УСП ?
    CALL report_invalid_binary_format ; 223D ПВ ?

; Contract · ACC zero and BD = numeric index. Fall through to reconstructed $2240, which saves the index in B4. The output loop jumps here, while $230E calls with a return address.
stage_variable_index:
    ADD BD                    ; 223F +В

.org $226B
    .hole 1                   ; 226B unresolved A6

.org $2277
    .hole 3                   ; 2277 unresolved A6

.org $227E
    .hole 1                   ; 227E unresolved A6

.org $2281
    CALL store_workspace_byte ; 2281 ПВ ?

; Only $FF in ACC before ADDK carries into the A6 gap at $22F1.
; The 60 completed visits continue at $2288 and repeat without a call.
    ADD [transfer_count_flag] ; 2283 +Я
    ADDK 1                    ; 2285 +К
    BW2 missing_output_count_carry ; 2286 УП2
    JMP stage_variable_index  ; 2288 БП

    CALL test_translation_class_bit ; 228A ПВ
    BNW1 .resume_complement_exponent ; 228C УП0
    SUB B5                    ; 228E −В
    SUBK 1                    ; 228F −К
    ADD B2                    ; 2290 +В
    BW2 signal_invalid_binary_format ; 2291 УП2
    ADD B2                    ; 2293 +В
    CALL add_1_into_b2        ; 2294 ПВ
    JMP advance_variable      ; 2296 БП

.resume_complement_exponent:
    CALL complement_exponent  ; 2298 ПВ · p7-1824
    JMP advance_variable      ; 229A БП · p7-1824
    .byte $6D, $6D, $C2, $78, $2E, $D9, $0B, $FC ; 229C unclassified
    .byte $2C, $3C, $31, $1C, $00, $B0, $F5, $31 ; 22A4 unclassified
    .byte $11, $73, $68, $2E, $3C, $31, $1C, $1D ; 22AC unclassified
    .byte $B7, $F2, $F7, $F1, $D4, $83, $30, $22 ; 22B4 unclassified
    .byte $D5, $C5, $CF, $C1  ; 22BC unclassified

.org $22E3
    .hole 1                   ; 22E3 unresolved A6

.org $22F0
    .hole 1                   ; 22F0 unresolved A6

missing_output_count_carry:
    .hole 2                   ; 22F1 unresolved A6

.org $22FF
    .hole 1                   ; 22FF unresolved A6

; Focus · Input format · Follow the digit and magnitude continuations across gaps.
.org $2300

    ADD.H A4                  ; 2300 +СА
    ANDI $01                  ; 2301 ∧
    BW1 begin_input_transfer ; 2303 УП1
    CALL read_workspace_byte  ; 2305 ПВ ?

begin_input_transfer:
    CALL start_eight_byte_transfer ; 2307 ПВ
; Same carry test as $2285. This side calls $223F on no carry,
; saving $2310 as its continuation. The $23C5 bytes remain unknown.
    ADD [transfer_count_flag] ; 2309 +Я
    ADDK 1                    ; 230B +К
    BW2 missing_input_count_carry ; 230C УП2
    CALL stage_variable_index ; 230E ПВ

; observed · Read a byte through the upper bank helper before switching banks
fetch_and_switch_bank:
    CALL tape_program_previous_program_byte ; 2310 ПВ
    BANK                      ; 2312 УСП
    CALL read_count_preserving_registers ; 2313 ПВ
    ADDI $80                  ; 2315 +С
    CALL read_transfer_pair ; 2317 ПВ

decode_workspace_field:
    CALL begin_read_workspace_byte ; 2319 ПВ
    ST B3                     ; 231B ↑В
    ADD B5                    ; 231C +В
    ST.L A4                   ; 231D ↑МА
    ADDI $30                  ; 231E +С
    ST A7                     ; 2320 ↑А
    SUBK 1                    ; 2321 −К
    ST B2                     ; 2322 ↑В

    CALL read_workspace_byte  ; 2323 ПВ
    ADD A7                    ; 2325 +А
    SUB A5                    ; 2326 −А
    BW2 decimal_point         ; 2327 УП2
    ADDI $07                  ; 2329 +С
    SUB A0                    ; 232B −А
    BW2 increment_exponent    ; 232C УП2
    ADDI $2E                  ; 232E +С
    ST A7                     ; 2330 ↑А
    ADD.L A2                  ; 2331 +МА
    SUBK 1                    ; 2332 −К
    ST.L A2                   ; 2333 ↑МА
    BW2 .write_low_nibble     ; 2334 УП2
    ADD.L A5                  ; 2336 +МА
    ST.H [A0]                 ; 2337 ↑С(А)
    ADDK 1                    ; 2338 +К
    ST.L A2                   ; 2339 ↑МА
    JMP .check_high_nibble    ; 233A БП

.write_low_nibble:
    ADD.L A5                  ; 233C +МА
    CALL translation_store_low_via_a0 ; 233D ПВ

.check_high_nibble:
    SUB.H A2                  ; 233F −СА

.org $234B
    .hole 1                   ; 234B unresolved A6

.org $237D
    .hole 3                   ; 237D unresolved A6
    .byte $00                 ; 2380 unclassified

; observed · Preserve the workspace result in A5
read_workspace_into_a5:
    CALL save_bf_then_read_workspace_byte ; 2381 ПВ
    ST A5                     ; 2383 ↑А
    CALL prepare_decimal_conversion ; 2384 ПВ

check_binary_low_nibble:
    SUB.L A2                  ; 2386 −МА
    BW2 check_binary_value    ; 2387 УП2

increase_b3_by_2:
    ADD B3                    ; 2389 +В
    ADDK.ST 2                 ; 238A +К↑
    ADD.L A2                  ; 238B +МА
    ST.H [A0]                 ; 238C ↑С(А)
    ADD.H A1                  ; 238D +СА
    CALL translation_store_low_via_a0 ; 238E ПВ

write_binary_high_nibble:
    ADD.L A1                  ; 2390 +МА
    ST.H [A0]                 ; 2391 ↑С(А)
    JMP begin_input_transfer ; 2392 БП

mark_binary_group:
    ADDI $40                  ; 2394 +С
    ST B3                     ; 2396 ↑В
    JMP begin_input_transfer ; 2397 БП

check_binary_value:
    SUB A1                    ; 2399 −А
    BW2 mark_binary_group     ; 239A УП2
    SUB.H A1                  ; 239C −СА
    BW2 write_binary_high_nibble ; 239D УП2

    ADD B3                    ; 239F +В
    ADDK.ST 1                 ; 23A0 +К↑
    ADD A1                    ; 23A1 +А
    ST [A0]                   ; 23A2 ↑(А)
    JMP begin_input_transfer ; 23A3 БП

; observed · Read a workspace byte into BF followed by another through BE
read_binary_pair:
    CALL save_bf_then_read_workspace_byte ; 23A5 ПВ
    ST BF                     ; 23A7 ↑В
    CALL read_workspace_byte  ; 23A8 ПВ
    PAGE                      ; 23AA УСМ
    PAGE                      ; 23AB УСМ
    CALL prepare_decimal_conversion ; 23AC ПВ
    SUB.L A4                  ; 23AE −МА
    BW2 .check_binary_prefix  ; 23AF УП2
    ADD.L A4                  ; 23B1 +МА
    ST.H [A0]                 ; 23B2 ↑С(А)
    ADD.H A2                  ; 23B3 +СА
    CALL translation_store_low_via_a0 ; 23B4 ПВ
    ADDK 2                    ; 23B6 +К
    JMP increase_b3_by_2      ; 23B7 БП

.check_binary_prefix:
    SUB.H A2                  ; 23B9 −СА
    BW2 check_binary_low_nibble ; 23BA УП2
    ADD A2                    ; 23BC +А · p7-1833
    CALL store_and_retreat_offset ; 23BD ПВ · p7-1833
    ADDK 2                    ; 23BF +К · p7-1833

.org $23C4
    .hole 1                   ; 23C4 unresolved A6

missing_input_count_carry:
    .hole 2                   ; 23C5 unresolved A6

.org $23DF
    .hole 4                   ; 23DF unresolved A6

.org $23F2
    .hole 3                   ; 23F2 unresolved A6

.org $23F8
    .hole 1                   ; 23F8 unresolved A6

.org $23FE
    .hole 2                   ; 23FE unresolved A6
