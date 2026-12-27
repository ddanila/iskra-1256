; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; П7 functional hypotheses, reader offsets. CALL13 leaves bank selection explicit.
; Entry points outside the reconstruction. Names describe the calling context.
.equ copy_tail_continue, $2184
.equ prompt_continue, $219A
.equ edit_continue, $21A6
.equ format_fixed_point, $228A
.equ test_transfer_count, $2283
.equ digit_continue, $2323
.equ test_input_format_flag, $2300
.equ magnitude_continue, $239F

; Physical targets for the standalone fragment build. CALL13 keeps the low
; 13 bits. The bank comes from execution. The rewind run confirms $20DE → $3600.
.equ rom_check_editor_boundary, $016B
.equ rom_enter_prompt, $01CC
.equ rom_read_index_from_program, $041F
.equ rom_report_program_entry_overflow, $0713
.equ rom_read_and_expand_input, $0C0C
.equ rom_increment_line_number, $0FE0
.equ rom_select_io_device, $11AA
.equ rom_check_return_stack_limit, $11B6
.equ rom_report_transfer_parameter_mismatch, $13CC
.equ rom_report_empty_string_constant, $13D1
.equ rom_report_variable_count_range, $13DA
.equ rom_report_negative_index_step, $13EA
.equ rom_set_statement_flags, $151D
.equ rom_toggle_operand_sign, $1632
.equ rom_read_digit_prefix_and_operand, $16DC
.equ rom_load_cursor_from_program, $16E5
.equ rom_initialize_long_group, $17BE
.equ rom_emit_buffered_line, $17E3
.equ rom_add_three_to_input_mode, $180D
.equ rom_colon_prompt, $1A00
.equ rom_load_b0_into_saved_start, $1AD4
.equ rom_process_computed_transfer, $1CDA
.equ rom_fetch_subroutine_operand, $1D1B
.equ rom_binary_format, $2040
.equ rom_clear_workspace, $214C
.equ rom_compare_cursors, $2153
.equ rom_copy_tail, $216A
.equ rom_buffered_output, $226C
.equ rom_init_expression, $22C0
.equ rom_redisplay_line, $22C7
.equ rom_restore_workspace, $22E4
.equ rom_decode_workspace_field, $2319
.equ rom_read_workspace_into_a5, $2381
.equ rom_read_binary_pair, $23A5
.equ rom_begin_read_workspace_byte, $28F6
.equ rom_read_editor_byte_and_step, $2BEB
.equ rom_extract_grammar_count, $2CCA
.equ rom_add_1_into_b2, $2E3C
.equ rom_copy_translation_argument, $2FD3
.equ rom_fetch_buffer_byte, $30C2
.equ rom_send_buffer_byte, $3144
.equ rom_previous_byte_across_banks, $31F9
.equ rom_restore_translation_registers, $3400
.equ rom_format_print, $3416
.equ rom_read_tape_variables, $3600
.equ rom_write_tape_variables, $3677
.equ rom_read_tape_array, $3757
.equ rom_prepare_math_copy, $3A26
.equ rom_read_workspace_byte, $3A57
.equ rom_restore_workspace_cursor, $3DA7
.equ rom_read_program_image, $3F00
.equ rom_write_program_image, $3F7E
.equ loop_index_sign, $56
.equ insert_page, $47
.equ edit_input_device, $7E
.equ edit_origin, $53
.equ startup_ram_limit, $50
.equ initial_line_page, $38

; Direct RAM cells in the editor and interpreter.
.var end_marker = $06
.var saved_start = $58
.var tail_low = $5B
.var tail_high = $5C
.var return_stack_cursor = $4A
.var pending_lines = $37
.var expression_cell = $60

; Register roles are local to the routines that use these aliases.
.reg count_minus_one, A5
.reg exponent_sign, A7
.reg digit, A5
.reg five_tens, A2

.kind 2
.expect $2080, $0D
.expect $2280, $1F

.org $2040  ; F02 binary format selector (40 or 50)
binary_format:
    ADD.H    A4                            ; 2040 +СА
    XORI     $0C                           ; 2041 ДС
    BW1      read_binary_byte              ; 2043 УП1
    CALL13   rom_read_binary_pair & $1FFF  ; 2045 ПВ

.org $2049  ; exit digit conversion for small line numbers
exit_digit:
    RET  ; 2049 ВВ

.org $204A  ; unresolved post-transfer setup
; hypothesis · Reconstructed return with unconfirmed caller
return_after_transfer:
    RET  ; 204A ВВ

.org $204B  ; skip header to first iteration
enter_loop:
    CALL13   rom_previous_byte_across_banks & $1FFF     ; 204B ПВ
    BANK                                                ; 204D УСП
    CALL13   rom_read_digit_prefix_and_operand & $1FFF  ; 204E ПВ
    BANK                                                ; 2050 УСП
    CALL13   rom_read_digit_prefix_and_operand & $1FFF  ; 2051 ПВ
repeat_header:
    CALL13   rom_previous_byte_across_banks & $1FFF  ; 2053 ПВ
    CALL13   rom_previous_byte_across_banks & $1FFF  ; 2055 ПВ
    JMP      loop_body                               ; 2057 БП

.org $205C  ; input count exhausted before end marker, error 37
; observed · ВВОД М / ВЫВОД М parameters disagree, ОШИБКА 37
reject_transfer_mismatch:
    BANK                                                     ; 205C УСП
    CALL13   rom_report_transfer_parameter_mismatch & $1FFF  ; 205D ПВ

.org $205F  ; numeric variable at 041F, R4 to RE, then read the count
read_count:
    BANK                                          ; 205F УСП
    CALL13   rom_read_index_from_program & $1FFF  ; 2060 ПВ
    ADD      B4                                   ; 2062 +В
    ST       BE                                   ; 2063 ↑В
    JMP      check_count                          ; 2064 БП

.org $2067  ; count minus one must fit in B0, otherwise error 23
check_count:
    CALL13   rom_previous_byte_across_banks & $1FFF   ; 2067 ПВ
    ADD      count_minus_one                          ; 2069 +А
    SUBK     1                                        ; 206A −К
    ST       count_minus_one                          ; 206B ↑А
    ADD      A0                                       ; 206C +А
    SUB      count_minus_one                          ; 206D −А
    BW2      .fits                                    ; 206E УП2
    BANK                                              ; 2070 УСП
    CALL13   rom_report_variable_count_range & $1FFF  ; 2071 ПВ
.fits:
    ADD      count_minus_one  ; 2073 +А
    RET                       ; 2074 ВВ

.org $2075  ; F02 one-byte input
read_binary_byte:
    CALL13   rom_read_workspace_into_a5 & $1FFF  ; 2075 ПВ

.org $207B  ; enter ЦИКЛ
; Dispatch $1550 index $08
execute_loop_header:
    JMP      enter_loop  ; 207B БП

.org $207E  ; surviving 2080 completes call to 180d
; Contract · The reconstructed bank switch calls the mode ladder at $180D. The low operand at $2080 is retained.
loop_body:
    BANK                                          ; 207E УСП
    CALL13   rom_add_three_to_input_mode & $1FFF  ; 207F ПВ
; R2=40 is zero. A fractional difference can have bit 6 set too.
; Mask the step exponent before combining signs. Share the pointer
; skip at 2053 to keep the dispatch table entries from 20DE free.

.org $20C0  ; compare to limit, follow exit or repeat
compare_limit:
    BANK                                                ; 20C0 УСП
    CALL13   rom_read_digit_prefix_and_operand & $1FFF  ; 20C1 ПВ
    BANK                                                ; 20C3 УСП
    CALL13   rom_toggle_operand_sign & $1FFF            ; 20C4 ПВ
    ADD      B2                                         ; 20C6 +В
    XORI     $40                                        ; 20C7 ДС
    BW1      .repeat_loop                               ; 20C9 УП1
    ADD      [loop_index_sign]                          ; 20CB +Я
    ANDI     $80                                        ; 20CD ∧
    ADD      B2                                         ; 20CF +В
    ANDI     $80                                        ; 20D0 ∧
    BNW1     .repeat_loop                               ; 20D2 УП0
    BANK                                                ; 20D4 УСП
    CALL13   rom_load_cursor_from_program & $1FFF       ; 20D5 ПВ
    JMP      loop_body                                  ; 20D7 БП
.repeat_loop:
    JMP      repeat_header  ; 20D9 БП
; 1550 groups input then output in А, П, М order. The surviving
; routines select the matching physical device and direction.

.org $20DE  ; input А and П
tape_input:
    CALL13   rom_read_tape_variables & $1FFF  ; 20DE ПВ
    CALL13   rom_read_program_image & $1FFF   ; 20E0 ПВ

.org $20E4  ; output А and П
tape_output:
    CALL13   rom_write_tape_variables & $1FFF  ; 20E4 ПВ
    CALL13   rom_write_program_image & $1FFF   ; 20E6 ПВ

.org $20E2  ; ВВОД М, input direction at 3757
; Dispatch $1550 index $02
input_tape_array:
    CALL13   rom_read_tape_array & $1FFF  ; 20E2 ПВ

.org $20EA  ; direct subroutine
; Dispatch $1550 index $06
execute_direct_subroutine:
    BANK                                           ; 20EA УСП
    CALL13   rom_fetch_subroutine_operand & $1FFF  ; 20EB ПВ

.org $20ED  ; PRINT dispatch to formatter
; Dispatch $1550 index $09
; Contract · ПЕЧАТЬ transfers to the formatter at $3416 through the banked CALL at $20ED.
execute_print:
    CALL13   rom_format_print & $1FFF  ; 20ED ПВ

.org $20EF  ; computed branch or subroutine
; Dispatch $1550 index $0A
execute_computed_transfer:
    BANK                                            ; 20EF УСП
    CALL13   rom_process_computed_transfer & $1FFF  ; 20F0 ПВ
    BANK                                            ; 20F2 УСП
    CALL13   rom_process_computed_transfer & $1FFF  ; 20F3 ПВ

.org $20FB  ; negative index result at 20A3, error 7
; observed · Negative index step, ОШИБКА 7
reject_negative_index_step:
    BANK                                             ; 20FB УСП
    CALL13   rom_report_negative_index_step & $1FFF  ; 20FC ПВ
; At grammar cursor 2740, skip A8 (emit count) if R1 is zero.
; The second visit at 2745 precedes a mandatory comma.

.org $2140
; hypothesis · Add A0 and B1 at the reconstructed entry
sum_cursor_offsets:
    ADD      A0          ; 2140 +А
    ADD      B1          ; 2141 +В
    XORI     $40         ; 2142 ДС
    BNW1     save_start  ; 2144 УП0
    ADD      A0          ; 2146 +А
    ADDK.ST  1           ; 2147 +К↑
    ADD      B9          ; 2148 +В
    SUBK.ST  1           ; 2149 −К↑
    RET                  ; 214A ВВ

.org $214C  ; clear via 17BE and start at RAM 0F
clear_workspace:
    BANK                                        ; 214C УСП
    CALL13   rom_initialize_long_group & $1FFF  ; 214D ПВ
    ADDI     $0F                                ; 214F +С
    ST       A0                                 ; 2151 ↑А
    RET                                         ; 2152 ВВ

.org $2153  ; compare program cursors, moved out of F02/F03
; hypothesis · Compare BD:A7 with BA:BC
compare_cursors:
    ADD      BD       ; 2153 +В
    SUB      BA       ; 2154 −В
    XORI     $00      ; 2155 ДС
    BNW1     .return  ; 2157 УП0
    ADD      A7       ; 2159 +А
    SUB      BC       ; 215A −В
    XORI     $00      ; 215B ДС
.return:
    RET  ; 215D ВВ
; End delimiter sets RAM 06 to 3, even without a start delimiter.
; R5 = end * 4 + saved start * 2 + count presence.

.org $215E
encode_delimiters:
    ADD      [end_marker]   ; 215E +Я
    ADDK     1              ; 2160 +К
    ANDI     $04            ; 2161 ∧
    ADD      [saved_start]  ; 2163 +Я
    ADD      [saved_start]  ; 2165 +Я
    ADD      B1             ; 2167 +В
    ST       B5             ; 2168 ↑В
    RET                     ; 2169 ВВ

.org $21FA  ; save start presence at cursor 2745
save_start:
    ADD      [end_marker]   ; 21FA +Я
    ST       [saved_start]  ; 21FC ↑Я
    RET                     ; 21FE ВВ

.org $216A  ; copy edited tail back via 2184
; Contract · Seed A0 from B6 and A4 from BC. Compare tail_low with the destination before continuing the copy.
copy_tail:
    ADD      B6                             ; 216A +В
    ST       A0                             ; 216B ↑А
    ADD      BC                             ; 216C +В
    ST       A4                             ; 216D ↑А
    ADD      [tail_low]                     ; 216E +Я
    SUB      A0                             ; 2170 −А
    XORI     $00                            ; 2171 ДС
    BNW1     copy_tail_continue             ; 2173 УП0
    ADD      [tail_high]                    ; 2175 +Я
    SUB      B0                             ; 2177 −В
    XORI     $00                            ; 2178 ДС
    BNW1     copy_tail_continue             ; 217A УП0
    CALL13   rom_restore_workspace & $1FFF  ; 217C ПВ
    PAGE                                    ; 217E УСМ

.org $217F  ; load R6 before C7 80 CB 3B
; hypothesis · Read B6 at the end of the reconstructed copy
load_tail_offset:
    ADD      B6  ; 217F +В

.org $21C0  ; finish line insertion and re-prompt
finish_insertion:
    ST       [insert_page]                      ; 21C0 ↑Я
    BANK                                        ; 21C2 УСП
    CALL13   rom_increment_line_number & $1FFF  ; 21C3 ПВ
    JMP      prompt_continue                    ; 21C5 БП

.org $21C7  ; immediate cursor from RA:RC, set RF
immediate_cursor:
    ADD      BA                               ; 21C7 +В
    ST       BD                               ; 21C8 ↑В
    ADD      BC                               ; 21C9 +В
    ST       A7                               ; 21CA ↑А
    BANK                                      ; 21CB УСП
    CALL13   rom_set_statement_flags & $1FFF  ; 21CC ПВ

.org $21CE  ; return from subroutine
return_sub:
    BANK                                           ; 21CE УСП
    CALL13   rom_check_return_stack_limit & $1FFF  ; 21CF ПВ

.org $21D1  ; end check, leaving 21D8 for 2A04/2A0F
end_check:
    CALL13   rom_compare_cursors & $1FFF  ; 21D1 ПВ
    BNW1     next_statement               ; 21D3 УП0
    JMP      check_return_stack           ; 21D5 БП

.org $21D8  ; compiler cleanup and error 2
; Contract · From $2A0F with ACC zero restore the saved translator state at $3400, then switch banks for error 2 at $0713 and prompt entry at $01CC. In quote-limit the failed byte at $012C is never stored by $2C9F. Neither call resumes the interrupted copy.
compiler_cleanup:
    CALL13   rom_restore_translation_registers & $1FFF  ; 21D8 ПВ
    BANK                                                ; 21DA УСП
    CALL13   rom_report_program_entry_overflow & $1FFF  ; 21DB ПВ
    BANK                                                ; 21DD УСП
    CALL13   rom_enter_prompt & $1FFF                   ; 21DE ПВ

.org $21E2  ; warm prompt after diagnostic
warm_prompt:
    BANK                               ; 21E2 УСП
    CALL13   rom_enter_prompt & $1FFF  ; 21E3 ПВ

.org $21E5  ; next statement
next_statement:
    CALL13   rom_init_expression & $1FFF  ; 21E5 ПВ

.org $21E7  ; edit entry from 00A2
edit_entry:
    CALL13   rom_redisplay_line & $1FFF  ; 21E7 ПВ
    JMP      edit_continue               ; 21E9 БП

.org $21EC  ; check subroutine stack before warm prompt
check_return_stack:
    ADD      [return_stack_cursor]     ; 21EC +Я
    XORI     $EF                       ; 21EE ДС
    BNW1     return_sub                ; 21F0 УП0
    BANK                               ; 21F2 УСП
    CALL13   rom_enter_prompt & $1FFF  ; 21F3 ПВ

.org $21F5  ; command dispatch
command_dispatch:
    BANK                                        ; 21F5 УСП
    CALL13   rom_check_editor_boundary & $1FFF  ; 21F6 ПВ
    JMP      prompt_continue                    ; 21F8 БП
; $223F reads the numeric index from BD. $2240 saves it in B4.
; A4.H supplies the mode. Test bit 2 first (binary), then bit 3
; (input), then bit 1 on output (exponential). See docs/functional.md.
; 228A formats fixed-point values. 2E3C also handles E notation.

.org $2240
; hypothesis · Decode direction and format from A4
select_transfer_format:
.reg staged_index, B4
.reg transfer_mode, A4
.equ binary_mode_bit, $04
.equ input_mode_bit, $08
.equ exponent_mode_bit, $02
    ST       staged_index          ; 2240 ↑В
    ADD.H    transfer_mode         ; 2241 +СА
    ANDI     binary_mode_bit       ; 2242 ∧
    BNW1     check_binary          ; 2244 УП0
    ADD.H    transfer_mode         ; 2246 +СА
    ANDI     input_mode_bit        ; 2247 ∧
    BNW1     begin_variable_input  ; 2249 УП0

.org $224B
; hypothesis · Decrement A6 and branch on borrow
decrement_format_count:
    ADD      A6                                     ; 224B +А
    SUBK.ST  1                                      ; 224C −К↑
    BW2      select_numeric_format                  ; 224D УП2
    CALL13   rom_copy_translation_argument & $1FFF  ; 224F ПВ

.org $2251
; hypothesis · Choose fixed or exponential formatting
select_numeric_format:
    CALL13   rom_prepare_math_copy & $1FFF      ; 2251 ПВ
    CALL13   rom_extract_grammar_count & $1FFF  ; 2253 ПВ
    ADD      [pending_lines]                    ; 2255 +Я
    ST       B5                                 ; 2257 ↑В
    ADD.H    transfer_mode                      ; 2258 +СА
    ANDI     exponent_mode_bit                  ; 2259 ∧
    BW1      format_fixed_point                 ; 225B УП1
    ADDK     1                                  ; 225D +К
    ST       B2                                 ; 225E ↑В
    CALL13   rom_add_1_into_b2 & $1FFF          ; 225F ПВ
    JMP      advance_variable                   ; 2261 БП

.org $2263
; hypothesis · Read the input descriptor into A2
begin_variable_input:
    CALL13   rom_clear_workspace & $1FFF         ; 2263 ПВ
    ST       A2                                  ; 2265 ↑А
    ADD      [pending_lines]                     ; 2266 +Я
    ST       B5                                  ; 2268 ↑В
    CALL13   rom_decode_workspace_field & $1FFF  ; 2269 ПВ

.org $226C  ; buffered output, moved out of F02
buffered_output:
    CALL13   rom_fetch_buffer_byte & $1FFF  ; 226C ПВ
    CALL13   rom_send_buffer_byte & $1FFF   ; 226E ПВ
    ADD      A1                             ; 2270 +А
    SUBK     1                              ; 2271 −К
    BW2      .complete                      ; 2272 УП2
    JMP      buffered_output                ; 2274 БП
.complete:
    RET  ; 2276 ВВ

.org $227A  ; advance numeric variable
advance_variable:
    ADD      BD                ; 227A +В
    ADDK.ST  1                 ; 227B +К↑
    JMP      format_separator  ; 227C БП

.org $227F  ; separator 1F, operand survives at 2280
separator:
    ADDI     $1F  ; 227F +С

.org $22C0  ; initialize expression
init_expression:
    ST       A4                               ; 22C0 ↑А
    ADDK     1                                ; 22C1 +К
    ST       [expression_cell]                ; 22C2 ↑Я
    BANK                                      ; 22C4 УСП
    CALL13   rom_set_statement_flags & $1FFF  ; 22C5 ПВ

.org $22C7  ; redisplay line for editing and resume input
redisplay_line:
    BANK                                           ; 22C7 УСП
    CALL13   rom_colon_prompt & $1FFF              ; 22C8 ПВ
    BANK                                           ; 22CA УСП
    CALL13   rom_emit_buffered_line & $1FFF        ; 22CB ПВ
    ADD      [edit_input_device]                   ; 22CD +Я
    ST       [expression_cell]                     ; 22CF ↑Я
    ADDK     1                                     ; 22D1 +К
    ST       [edit_origin]                         ; 22D2 ↑Я
    ADDK     1                                     ; 22D4 +К
    ST       A7                                    ; 22D5 ↑А
    ADDK     1                                     ; 22D6 +К
    ST.H     A3                                    ; 22D7 ↑СА
    BANK                                           ; 22D8 УСП
    CALL13   rom_load_b0_into_saved_start & $1FFF  ; 22D9 ПВ
    BANK                                           ; 22DB УСП
    CALL13   rom_read_and_expand_input & $1FFF     ; 22DC ПВ
    RET                                            ; 22DE ВВ

.org $22DF  ; clear numeric workspace before binary decode
binary_decode:
    CALL13   rom_clear_workspace & $1FFF  ; 22DF ПВ
    CALL13   rom_binary_format & $1FFF    ; 22E1 ПВ

.org $22E4  ; restore end and workspace
restore_workspace:
    ADD      A4  ; 22E4 +А
    ST       BC  ; 22E5 ↑В
    ADD      A0  ; 22E6 +А
    ST       B6  ; 22E7 ↑В
    RET          ; 22E8 ВВ

.org $22E9  ; insert separator for formats 1 and 3
format_separator:
    ADD.H    A4                   ; 22E9 +СА
    ANDI     $01                  ; 22EA ∧
    BW1      test_transfer_count  ; 22EC УП1
    JMP      separator            ; 22EE БП

.org $22F3  ; count remaining characters for delete
count_delete:
    ADD      A1  ; 22F3 +А
    SUB      B2  ; 22F4 −В
    ST       B1  ; 22F5 ↑В
    ADD      A1  ; 22F6 +А
    SUB      B2  ; 22F7 −В
    ST       B0  ; 22F8 ↑В
    RET          ; 22F9 ВВ

.org $22FA  ; F02 binary only, stop at 22FF for F03 binary
check_binary:
    ADD.H    A4             ; 22FA +СА
    ANDI     $08            ; 22FB ∧
    BNW1     binary_decode  ; 22FD УП0

.org $2340  ; advance exponent before decimal point
advance_exponent:
    BW2      increment_exponent  ; 2340 УП2
    JMP      decrement_exponent  ; 2342 БП

.org $2344  ; recognize decimal point
decimal_point:
    ADD      A5           ; 2344 +А
    XORI     '.'          ; 2345 ДС
    BW1      mark_point   ; 2347 УП1
    JMP      skip_zeroes  ; 2349 БП
; 2319 consumes the sign and packs digits into the decimal workspace.
; B4 low counts digits, B2 high marks the point. In exponential input
; the two exponent digits give 2*(5*tens)+units, negated for '-'.

.org $234C
; hypothesis · Increment B2 in the reconstructed number parser
increment_exponent:
    ADD      B2  ; 234C +В
    ADDK.ST  1   ; 234D +К↑
decrement_exponent:
    ADD.L    A4              ; 234E +МА
    SUBK     1               ; 234F −К
    ST.L     A4              ; 2350 ↑МА
    BW2      digit_continue  ; 2351 УП2

.org $2353
; hypothesis · Test bit one of the format nibble
test_exponent_format:
    ADD.H    A4                ; 2353 +СА
    ANDI     $02               ; 2354 ∧
    BW1      combine_exponent  ; 2356 УП1

.org $2358
; hypothesis · Read and scale the tens digit
read_exponent_tens:
    CALL13   rom_read_workspace_byte & $1FFF        ; 2358 ПВ
    CALL13   rom_begin_read_workspace_byte & $1FFF  ; 235A ПВ
    ST       exponent_sign                          ; 235C ↑А
    CALL13   rom_read_workspace_byte & $1FFF        ; 235D ПВ
    ADD.L    digit                                  ; 235F +МА
    ADD.L    digit                                  ; 2360 +МА
    ADD.L    digit                                  ; 2361 +МА
    ADD.L    digit                                  ; 2362 +МА
    ADD.L    digit                                  ; 2363 +МА
    ST       five_tens                              ; 2364 ↑А

.org $2365
; hypothesis · Combine the units digit with twice five_tens
combine_exponent_digits:
    CALL13   rom_read_workspace_byte & $1FFF  ; 2365 ПВ
    ADD.L    digit                            ; 2367 +МА
    ADD      five_tens                        ; 2368 +А
    ADD      five_tens                        ; 2369 +А
    ST       B2                               ; 236A ↑В
    ADD      exponent_sign                    ; 236B +А
    XORI     $00                              ; 236C ДС
    BW1      combine_exponent                 ; 236E УП1
    SUB      B2                               ; 2370 −В
    ST       B2                               ; 2371 ↑В

.org $2372
combine_exponent:
    ADD      B2                      ; 2372 +В
    ANDI     $7F                     ; 2373 ∧
    ADD      B3                      ; 2375 +В
    ST       B3                      ; 2376 ↑В
    JMP      test_input_format_flag  ; 2377 БП
mark_point:
    ADDK     1               ; 2379 +К
    ST.H     A2              ; 237A ↑СА
    JMP      digit_continue  ; 237B БП

.org $23C0  ; four-digit binary magnitude, finish via 239F
binary_magnitude:
    ADD      B3                  ; 23C0 +В
    ST       B3                  ; 23C1 ↑В
    JMP      magnitude_continue  ; 23C2 БП
; Compare saved length-slot pointer with B7. Empty strings require
; compiler cleanup (3400) before error 32, otherwise resume via 2BEB.

.org $23C7
; Contract · With ACC zero select page zero. Advance A6. Compare the saved end offset with A7 + 1 modulo 256. Equality routes to empty-string cleanup. Otherwise restore A6 and step the editor reader before returning. The instruction at $23CC still owns its operand at $23CD.
check_next_offset:
    PAGE           ; 23C7 УСМ
    ADD      A6    ; 23C8 +А
    ADDK.ST  1     ; 23C9 +К↑
    ADD      [A6]  ; 23CA +(А)
    SUB      A7    ; 23CB −А
; An inferred transfer from $3009 lands on the operand at $23CD. Keep this boundary.
    XORI     $01                                    ; 23CC ДС
    BW1      .finish                                ; 23CE УП1
    ADD      A6                                     ; 23D0 +А
    SUBK.ST  1                                      ; 23D1 −К↑
    CALL13   rom_read_editor_byte_and_step & $1FFF  ; 23D2 ПВ
    RET                                             ; 23D4 ВВ
.finish:
    CALL13   rom_restore_translation_registers & $1FFF  ; 23D5 ПВ
    BANK                                                ; 23D7 УСП
    CALL13   rom_report_empty_string_constant & $1FFF   ; 23D8 ПВ

.org $23DA  ; skip leading zeroes, decrement exponent only after decimal point
skip_zeroes:
    ADD      B2                  ; 23DA +В
    SUB.H    A2                  ; 23DB −СА
    ST       B2                  ; 23DC ↑В
    JMP      decrement_exponent  ; 23DD БП

.org $23E3  ; restore pending lines and program start
restore_program_start:
    CALL13   rom_copy_tail & $1FFF  ; 23E3 ПВ
    ST       [pending_lines]        ; 23E5 ↑Я
    ADD      [startup_ram_limit]    ; 23E7 +Я
    ST       [initial_line_page]    ; 23E9 ↑Я
    RET                             ; 23EB ВВ

.org $23EC  ; select output device then enter buffered loop
select_output:
    BANK                                   ; 23EC УСП
    CALL13   rom_select_io_device & $1FFF  ; 23ED ПВ
    CALL13   rom_buffered_output & $1FFF   ; 23EF ПВ
    RET                                    ; 23F1 ВВ

.org $23F5  ; restore program cursor before buffer reset
restore_cursor:
    CALL13   rom_restore_workspace_cursor & $1FFF  ; 23F5 ПВ
    RET                                            ; 23F7 ВВ

.org $23F9  ; skip the four square-rewrite tokens at 2E0E for longer exponents
skip_square_tokens:
    ADD      A0  ; 23F9 +А
    ADDK.ST  4   ; 23FA +К↑
    ADD      B9  ; 23FB +В
    SUBK.ST  4   ; 23FC −К↑
    RET          ; 23FD ВВ
