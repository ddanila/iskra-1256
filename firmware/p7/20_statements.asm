; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Statement execution and gaps in the reconstructed ROM
; =====================================================

.org $2000

; Recorded calls · read before write A2, B0, B6, BB, BD
set_statement_marker:
    ADDK 1                    ; 2000 +К

; observed · Save ACC at $7D and compare A2 with B6
; Recorded calls · read before write A2, B6, BB, BD
save_and_compare_destination:
    ST [statement_marker]     ; 2001 ↑Я
    ADD A2                    ; 2003 +А
    SUB B6                    ; 2004 −В
    SUBK 1                    ; 2005 −К
    BW2 .call                 ; 2006 УП2
    ADD B0                    ; 2008 +В
    SUB BB                    ; 2009 −В
    SUBK 1                    ; 200A −К
    BNW1 .done                ; 200B УП0

.call:
    CALL retreat_destination_pointer ; 200D ПВ
    ADD [statement_marker]    ; 200F +Я
    ST [A2]                   ; 2011 ↑(А)
    PAGE                      ; 2012 УСМ
    CALL advance_destination_pointer ; 2013 ПВ

.done:
    RET                       ; 2015 ВВ

; catalog-factory-04 · from $3841 to RET $2049 · ACC $00 → $00
copy_a7_low_to_saved_start:
    ADD.L A7                  ; 2016 +МА
    ST [saved_start]          ; 2017 ↑Я
    ADDK 3                    ; 2019 +К
    ST B5                     ; 201A ↑В
    ADD.H A7                  ; 201B +СА
    CALL save_b4_then_sub_b4  ; 201C ПВ
    ADDK 2                    ; 201E +К
    ST B5                     ; 201F ↑В
    ADD.L A1                  ; 2020 +МА
    CALL save_b4_then_sub_b4  ; 2021 ПВ
    ADDK 1                    ; 2023 +К
    ST B5                     ; 2024 ↑В
    ADD.H A1                  ; 2025 +СА
    CALL save_b4_then_sub_b4  ; 2026 ПВ
    ADD.H A1                  ; 2028 +СА
    ST B4                     ; 2029 ↑В

.sub_b4:
    SUB B4                    ; 202A −В
    BW2 .st_b5                ; 202B УП2
    ADDK 3                    ; 202D +К ?
    ADD [format_nibble]       ; 202E +Я ?
    ST [format_nibble]        ; 2030 ↑Я ?
    ADD B4                    ; 2032 +В ?
    SUBK.ST 1                 ; 2033 −К↑ ?
    JMP .sub_b4               ; 2034 БП ?

.st_b5:
    ST B5                     ; 2036 ↑В
    ADD.L A4                  ; 2037 +МА
    CALL save_b4_then_sub_b4  ; 2038 ПВ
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

; catalog-life · first entry from $1550 with ACC $00
invoke_load_cursor_from_program:
    BANK                      ; 2081 УСП
    CALL load_cursor_from_program ; 2082 ПВ
    CALL previous_byte_across_banks ; 2084 ПВ
    ADD A5                    ; 2086 +А
    ST [expression_cell]      ; 2087 ↑Я
    BANK                      ; 2089 УСП
    CALL program_editor_add_high_a5 ; 208A ПВ
    BANK                      ; 208C УСП
    CALL copy_b3_and_reset_index ; 208D ПВ
    BANK                      ; 208F УСП
    CALL previous_program_byte_then_add_a5 ; 2090 ПВ
    ADD B3                    ; 2092 +В
    ST [index_sign]           ; 2093 ↑Я
    BANK                      ; 2095 УСП
    CALL add_path             ; 2096 ПВ
    ADD [expression_cell]     ; 2098 +Я
    ST A5                     ; 209A ↑А
    BANK                      ; 209B УСП
    CALL editor_add_high_a5   ; 209C ПВ
    BW2 .addi_c0              ; 209E УП2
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
    CALL decimal_add_b2       ; 20AE ПВ
    BANK                      ; 20B0 УСП
    CALL mask_b3_with_3f      ; 20B1 ПВ
    ADD A1                    ; 20B3 +А
    ST [A5]                   ; 20B4 ↑(А)
    BANK                      ; 20B5 УСП
    CALL copy_b3_and_reset_index ; 20B6 ПВ
    JMP compare_limit         ; 20B8 БП

.addi_c0:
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

.org $2100

; catalog-library-01 · from $21AD to RET $2132 · ACC $00 → $00
save_a0_then_addi_0e:
    ST A0                     ; 2100 ↑А
    ADDI $0E                  ; 2101 +С
    ST [grammar_page_code]    ; 2103 ↑Я
    CALL load_bc_into_a7      ; 2105 ПВ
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
; Recorded calls · read before write A2, BB · changed on return A2, BB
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

; Recorded calls · read before write A0, B1, B9 · changed on return A0, B9
statements_add_b1:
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
    BW2 .add_a0               ; 2186 УП2
    ADD BA                    ; 2188 +В
    SUBK.ST 1                 ; 2189 −К↑

.add_a0:
    ADD A0                    ; 218A +А
    SUBK.ST 1                 ; 218B −К↑
    BW2 .add_b0               ; 218C УП2
    ADD B0                    ; 218E +В ?
    SUBK.ST 1                 ; 218F −К↑ ?

.add_b0:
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
    CALL add_1_into_editor_origin ; 21A4 ПВ

; edit_continue · take the saved editor boundary as the next offset.
    ADD [editor_boundary]     ; 21A6 +Я
    ST A1                     ; 21A8 ↑А
    ADD B2                    ; 21A9 +В
    SUB A1                    ; 21AA −А
    BW2 prompt_continue       ; 21AB УП2
    CALL save_a0_then_addi_0e ; 21AD ПВ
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

.org $2200

; catalog-manual-pack · first entry from $1FF0 with ACC $00
begin_read_count:
    CALL read_count           ; 2200 ПВ
    ADDK 1                    ; 2202 +К
    ST A6                     ; 2203 ↑А
    CALL tape_program_previous_program_byte ; 2204 ПВ

; catalog-adc · first entry from $2317 with ACC $80
statements_store_a0:
    ST A0                     ; 2206 ↑А
    CALL previous_byte_across_banks ; 2207 ПВ
    CALL invoke_save_work_position ; 2209 ПВ
    ADD A5                    ; 220B +А
    ST A2                     ; 220C ↑А
    BANK                      ; 220D УСП
    CALL mask_a2_with_f8      ; 220E ПВ
    ADD.L A2                  ; 2210 +МА
    SUBK 1                    ; 2211 −К
    ST B5                     ; 2212 ↑В
    BW2 .add_b5               ; 2213 УП2
    CALL sum_b1_and_b1        ; 2215 ПВ

.add_b5:
    ADD B5                    ; 2217 +В
    ST [grammar_page_code]    ; 2218 ↑Я
    ADD.H A0                  ; 221A +СА
    ADD.H A2                  ; 221B +СА
    ST.H A4                   ; 221C ↑СА
    BANK                      ; 221D УСП
    CALL begin_digit_clear    ; 221E ПВ
    ADDK 4                    ; 2220 +К
    SUB.H A4                  ; 2221 −СА
    BW2 .addi_12              ; 2222 УП2
    ADDI $32                  ; 2224 +С
    CALL save_via_a0_then_add_a0 ; 2226 ПВ
    ADDI $64                  ; 2228 +С

.addi_12:
    ADDI $12                  ; 222A +С
    CALL save_via_a0_then_add_a0 ; 222C ПВ
    ADDI $80                  ; 222E +С
    CALL save_via_a0_then_add_a0 ; 2230 ПВ
    ADD BE                    ; 2232 +В
    ST BD                     ; 2233 ↑В
    ADD [$39]                 ; 2234 +Я
    ST BE                     ; 2236 ↑В
    ADDK 1                    ; 2237 +К
    ST [transfer_count_flag]  ; 2238 ↑Я
    JMP load_bd_into_b4       ; 223A БП

signal_invalid_binary_format:
    BANK                      ; 223C УСП ?
    CALL report_invalid_binary_format ; 223D ПВ ?

; catalog-manual-table · first entry from $223A with ACC $00
load_bd_into_b4:
    ADD BD                    ; 223F +В

.org $226B
    .hole 1                   ; 226B unresolved A6

.org $2277
    .hole 3                   ; 2277 unresolved A6

.org $227E
    .hole 1                   ; 227E unresolved A6

.org $2281
    CALL store_workspace_byte ; 2281 ПВ ?

    ADD [transfer_count_flag] ; 2283 +Я
    ADDK 1                    ; 2285 +К
    BW2 branch_22F1           ; 2286 УП2
    JMP load_bd_into_b4       ; 2288 БП

    CALL test_b3_bit_six      ; 228A ПВ
    BNW1 .resume_complement_exponent ; 228C УП0
    SUB B5                    ; 228E −В
    SUBK 1                    ; 228F −К
    ADD B2                    ; 2290 +В
    BW2 signal_invalid_binary_format ; 2291 УП2
    ADD B2                    ; 2293 +В
    CALL add_1_into_b2        ; 2294 ПВ
    JMP advance_variable      ; 2296 БП

.resume_complement_exponent:
    CALL complement_exponent  ; 2298 ПВ ?
    JMP advance_variable      ; 229A БП ?
    .byte $6D, $6D, $C2, $78, $2E, $D9, $0B, $FC ; 229C unclassified
    .byte $2C, $3C, $31, $1C, $00, $B0, $F5, $31 ; 22A4 unclassified
    .byte $11, $73, $68, $2E, $3C, $31, $1C, $1D ; 22AC unclassified
    .byte $B7, $F2, $F7, $F1, $D4, $83, $30, $22 ; 22B4 unclassified
    .byte $D5, $C5, $CF, $C1  ; 22BC unclassified

.org $22E3
    .hole 1                   ; 22E3 unresolved A6

.org $22F0
    .hole 1                   ; 22F0 unresolved A6

branch_22F1:
    .hole 2                   ; 22F1 unresolved A6

.org $22FF
    .hole 1                   ; 22FF unresolved A6

.org $2300

    ADD.H A4                  ; 2300 +СА
    ANDI $01                  ; 2301 ∧
    BW1 repeat_begin_load_08_into_bf ; 2303 УП1
    CALL read_workspace_byte  ; 2305 ПВ ?

repeat_begin_load_08_into_bf:
    CALL begin_load_08_into_bf ; 2307 ПВ
    ADD [transfer_count_flag] ; 2309 +Я
    ADDK 1                    ; 230B +К
    BW2 branch_23C5           ; 230C УП2
    CALL load_bd_into_b4      ; 230E ПВ

; observed · Read a byte through the upper bank helper before switching banks
fetch_and_switch_bank:
    CALL tape_program_previous_program_byte ; 2310 ПВ
    BANK                      ; 2312 УСП
    CALL read_count_preserving_registers ; 2313 ПВ
    ADDI $80                  ; 2315 +С
    CALL statements_store_a0  ; 2317 ПВ

; catalog-manual-table · first entry from $2269 with ACC $00
begin_read_workspace_byte_into_b3:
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
    BW2 .add_l_a5             ; 2334 УП2
    ADD.L A5                  ; 2336 +МА
    ST.H [A0]                 ; 2337 ↑С(А)
    ADDK 1                    ; 2338 +К
    ST.L A2                   ; 2339 ↑МА
    JMP .sub_h_a2             ; 233A БП

.add_l_a5:
    ADD.L A5                  ; 233C +МА
    CALL translation_store_low_via_a0 ; 233D ПВ

.sub_h_a2:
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
    CALL load_be_into_a7      ; 2384 ПВ

repeat_sub_l_a2:
    SUB.L A2                  ; 2386 −МА
    BW2 sub_a1                ; 2387 УП2

increase_b3_by_2:
    ADD B3                    ; 2389 +В
    ADDK.ST 2                 ; 238A +К↑
    ADD.L A2                  ; 238B +МА
    ST.H [A0]                 ; 238C ↑С(А)
    ADD.H A1                  ; 238D +СА
    CALL translation_store_low_via_a0 ; 238E ПВ

add_l_a1:
    ADD.L A1                  ; 2390 +МА
    ST.H [A0]                 ; 2391 ↑С(А)
    JMP repeat_begin_load_08_into_bf ; 2392 БП

addi_40:
    ADDI $40                  ; 2394 +С
    ST B3                     ; 2396 ↑В
    JMP repeat_begin_load_08_into_bf ; 2397 БП

sub_a1:
    SUB A1                    ; 2399 −А
    BW2 addi_40               ; 239A УП2
    SUB.H A1                  ; 239C −СА
    BW2 add_l_a1              ; 239D УП2

    ADD B3                    ; 239F +В
    ADDK.ST 1                 ; 23A0 +К↑
    ADD A1                    ; 23A1 +А
    ST [A0]                   ; 23A2 ↑(А)
    JMP repeat_begin_load_08_into_bf ; 23A3 БП

; observed · Read a workspace byte into BF followed by another through BE
read_binary_pair:
    CALL save_bf_then_read_workspace_byte ; 23A5 ПВ
    ST BF                     ; 23A7 ↑В
    CALL read_workspace_byte  ; 23A8 ПВ
    PAGE                      ; 23AA УСМ
    PAGE                      ; 23AB УСМ
    CALL load_be_into_a7      ; 23AC ПВ
    SUB.L A4                  ; 23AE −МА
    BW2 .sub_h_a2             ; 23AF УП2
    ADD.L A4                  ; 23B1 +МА
    ST.H [A0]                 ; 23B2 ↑С(А)
    ADD.H A2                  ; 23B3 +СА
    CALL translation_store_low_via_a0 ; 23B4 ПВ
    ADDK 2                    ; 23B6 +К
    JMP increase_b3_by_2      ; 23B7 БП

.sub_h_a2:
    SUB.H A2                  ; 23B9 −СА
    BW2 repeat_sub_l_a2       ; 23BA УП2
    ADD A2                    ; 23BC +А ?
    CALL save_via_a0_then_add_a0 ; 23BD ПВ ?
    ADDK 2                    ; 23BF +К ?

.org $23C4
    .hole 1                   ; 23C4 unresolved A6

branch_23C5:
    .hole 2                   ; 23C5 unresolved A6

.org $23DF
    .hole 4                   ; 23DF unresolved A6

.org $23F2
    .hole 3                   ; 23F2 unresolved A6

.org $23F8
    .hole 1                   ; 23F8 unresolved A6

.org $23FE
    .hole 2                   ; 23FE unresolved A6
