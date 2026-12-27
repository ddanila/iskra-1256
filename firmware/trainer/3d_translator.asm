; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Translation helpers and numeric result transfer
; ===============================================

; Focus · Result transfer · Follow the stacked pointer pair across the page boundary.
.org $3D00
    DISPATCH $35              ; 3D00 ПК
    .byte lo(announce_program_stop) ; 3D02 dispatch offset via $3D00

; Contract · With ACC zero pop the saved address into pointer three. A1 ends at
;   $6D, pointer zero advances twice, page and ACC return to zero. Continue at
;   $3D07.
restore_workspace_end:
    ADDI pointer_3_high       ; 3D03 +С
    CALL pop_pair             ; 3D05 ПВ

; Contract · An empty accumulator selects $3D09. Dispatch to $3949 for a fresh
;   expression selector. The field exit at $3D52 selects this path for execution
;   code $96.
route_expression_selection:
    DISPATCH $39              ; 3D07 ПК
    .byte lo(dispatch_expression_selector) ; 3D09 dispatch offset

; Contract · ACC zero. Reserve three bytes at pointer three and set
;   expression_flags to one. Append the two bytes of pointer two, push $1F below
;   pointer zero, then fetch the next selector. A0, A1, A7 and B0 are scratch.
;   Error 0013 can interrupt either stack operation.
save_expression_cursor:
    ADDI (3 << 4) | 3         ; 3D0A +С
    CALL advance_pointer_by_digit ; 3D0C ПВ
    ADDK 1                    ; 3D0E +К
    ST [expression_flags]     ; 3D0F ↑Я
    ADDI pointer_2_high       ; 3D11 +С
    CALL append_pair          ; 3D13 ПВ
    ADDI $1F                  ; 3D15 +С
    CALL push_byte            ; 3D17 ПВ
    JMP route_expression_selection ; 3D19 БП

; Observed from $39D1. See a-ne-0.
; Entry · The # selector at $39D6 still needs the stacked operand. Recover it and
;   test equality. A match will store false at $3D22.
evaluate_not_equal:
    CALL unwind_control_flags ; 3D1B ПВ
    CALL test_equal_fields    ; 3D1D ПВ

; Entry · W1 comes from zero minus the comparison byte at $3FE7. Clear ACC on
;   either exit. A match skips the increment. A failed test becomes true. This
;   complements < for ≥, > for ≤ and = for #.
complement_comparison:
    BW1 save_boolean_result   ; 3D1F УП1

; Entry · Both incoming paths have cleared ACC. Supply true for the common store.
select_boolean_true:
    ADDK 1                    ; 3D21 +К

; Entry · Store the Boolean in $42 and its class $20 in $3C. Continue at the
;   precedence test with zero ACC. Logical operators use the same exit as numeric
;   comparisons.
save_boolean_result:
    ST [expression_flags]     ; 3D22 ↑Я
    ADDI $20                  ; 3D24 +С
    ST [expression_bit_five]  ; 3D26 ↑Я

route_translation_precedence:
    DISPATCH $39              ; 3D28 ПК
    .byte lo(compare_operator_precedence) ; 3D2A dispatch offset

; $39D7 selects FORTRAN READ with A5 = $24. $39D8 selects ALGOL ВВОД
; with A5 = $25. See wait-f-trace and wait-trace. Neither entry pops a PC.
; Contract · ACC and page zero. Print the prompt, reduce the item count, select state three and save console_mode. Each field crosses to П10 for conversion and returns at $3D39 for storage through pointer seven. The scanner uses BE, BF and the digit group. More items advance the numeric address and reduce the count. Otherwise restore console_mode and join the output exit. A new EDIT, TRAN, RUN or D-RUN can abandon the scan.
read_named_fields:
    CALL print_field_prompt   ; 3D2B ПВ
    CALL reserve_first_item   ; 3D2D ПВ
    ADDK 3                    ; 3D2F +К
    ST [interpreter_state]    ; 3D30 ↑Я
    ADD [console_mode]        ; 3D32 +Я
    ST [saved_console_mode]   ; 3D34 ↑Я

.read_next_field:
    BANK                      ; 3D36 УСП
    CALL read_typed_field     ; 3D37 ПВ
    CALL store_typed_value    ; 3D39 ПВ

; Entry · When the item count is zero, restore the console mode before
;   reading the next selector. Otherwise step to the next array element
;   and return to the input routine in П10.
.check_input_count:
    ADDI items_left_high      ; 3D3B +С
    CALL test_pair_zero       ; 3D3D ПВ
    BW1 .restore_console_mode ; 3D3F УП1
    CALL advance_array_item   ; 3D41 ПВ
    JMP .read_next_field      ; 3D43 БП

.restore_console_mode:
    ADD [saved_console_mode]  ; 3D45 +Я
    ST [console_mode]         ; 3D47 ↑Я

; Entry · With ACC zero clear runtime_mode and put the interpreter back into state two. Both formatted and named output can enter here without restoring console_mode. XOR sets W1 for execution code $96. Fetch another selector in that case, otherwise resume the precedence comparison.
finish_field_list:
    ST [runtime_mode]         ; 3D49 ↑Я
    ADDK 2                    ; 3D4B +К
    ST [interpreter_state]    ; 3D4C ↑Я
    ADD [execution_code]      ; 3D4E +Я
    XORI $96                  ; 3D50 ДС
    BW1 route_expression_selection ; 3D52 УП1
    JMP route_translation_precedence ; 3D54 БП

start_formatted_output:
    CALL set_runtime_mode_high ; 3D56 ПВ
    ADD [output_list_done]    ; 3D58 +Я
    SUBK 1                    ; 3D5A −К
    BW2 finish_format_control ; 3D5B УП2

; Entry · A named output has already printed its prefix at $3D8C. Formatted output also reserves the first element here. Literal output at $3D8A enters after this call.
write_record_fields:
    CALL reserve_first_item   ; 3D5D ПВ

; Contract · Load and print through pointer seven. When $7E:$7F is nonzero, separate fields, advance the pointer, decrement the count and repeat. A zero count exits through $3D72.
write_next_element:
    CALL load_typed_value     ; 3D5F ПВ

; Entry · Both direct and named output call the formatter in П10 and test $7E:$7F for another item. See boolean-literal and array-io.
write_current_field:
    CALL advance_format_if_needed ; 3D61 ПВ
    BANK                      ; 3D63 УСП
    CALL write_typed_field    ; 3D64 ПВ
    ADDI items_left_high      ; 3D66 +С
    CALL test_pair_zero       ; 3D68 ПВ
    BW1 .use_code             ; 3D6A УП1
    CALL separate_array_items ; 3D6C ПВ
    CALL advance_array_item   ; 3D6E ПВ
    JMP write_next_element    ; 3D70 БП

; Entry · Only $A1 marks the end of the output list. Both $96 and $97
;   return through $3D49, where $96 fetches another selector. In io-inner,
;   each Y reaches $97 even before the outer index changes.
.use_code:
    ADD [execution_code]      ; 3D72 +Я
    XORI $A1                  ; 3D74 ДС
    BNW1 finish_field_list    ; 3D76 УП0
    ADDK 1                    ; 3D78 +К
    ST [output_list_done]     ; 3D79 ↑Я

finish_format_control:
    CALL advance_format_if_needed ; 3D7B ПВ
    JMP finish_field_list     ; 3D7D БП

; Dispatch $39D1 index $07
; Contract · Select output state four. A nonzero $3A routes through the named field. With $3A zero, emit a space and clear the remaining count for an immediate value.
select_output_source:
    CALL save_mode_and_set_state_four ; 3D7F ПВ
    ADD [named_field]         ; 3D81 +Я
    SUBK 1                    ; 3D83 −К
    BW2 .print_field_prompt   ; 3D84 УП2
    ADDI $20                  ; 3D86 +С
    CALL space_before_literal ; 3D88 ПВ
    JMP write_current_field   ; 3D8A БП

.print_field_prompt:
    CALL print_field_prompt   ; 3D8C ПВ
    JMP write_record_fields   ; 3D8E БП

route_pair_and_control:
    DISPATCH $37              ; 3D90 ПК
    .byte lo(restore_jump_context) ; 3D92 dispatch offset

; Contract · A5 = $2A. With the stacked operand already restored, multiply through
;   multiply_path and resume the precedence comparison in П9.
translator_multiply_path:
    CALL multiply_path        ; 3D93 ПВ
    JMP route_translation_precedence ; 3D95 БП

; Contract · A5 = $2B or $2D. Call $32F8 with ACC zero, the right operand in group
;   zero and the left in group eight. A subtraction has already changed B2. Both
;   reach $038A via $0857. Return to $3D28 for the next precedence decision.
translator_arithmetic_common:
    CALL arithmetic_common    ; 3D97 ПВ
    JMP route_translation_precedence ; 3D99 БП

; Contract · The $2C selector supplies ≤. Use $50 for right < left, then
;   complement W1 at $3D1F. The sign and digit operations can change both groups.
evaluate_less_or_equal:
    CALL test_right_less      ; 3D9B ПВ
    JMP complement_comparison ; 3D9D БП

; Contract · The $2D selector supplies subtraction. With ACC zero toggle the right
;   sign in B2, retaining the scale. In order-subnegative $80 becomes zero. Join
;   the adder at $3D97 with both groups otherwise intact.
subtract_right_operand:
.scope
.reg right_header, B2
    ADD right_header          ; 3D9F +В
    XORI sign_bit             ; 3DA0 ДС
    ST right_header           ; 3DA2 ↑В
.endscope
    JMP translator_arithmetic_common ; 3DA3 БП

; Observed from $39D1. See a-ge-0.
; Entry · Use $40 for left < right, then complement W1 at $3D1F. Equal values
;   satisfy ≥.
evaluate_greater_or_equal:
    CALL test_left_less       ; 3DA5 ПВ
    JMP complement_comparison ; 3DA7 БП

; Observed from $39D1. See a-eq-0.
; Entry · Use $60 for equality. The return through $3FE7 supplies W1 directly.
evaluate_equal:
    CALL test_equal_fields    ; 3DA9 ПВ

; Entry · A zero result sets W1. The branch clears ACC, so only the taken exit
;   produces one. Logical tests also enter here with their own flag writer.
take_boolean_from_zero:
    BW1 select_boolean_true   ; 3DAB УП1
    JMP save_boolean_result   ; 3DAD БП

; observed · Save the operand sign and resume at $3D28
save_sign_and_resume_translation:
    CALL prepare_loop_candidate    ; 3DAF ПВ
    JMP route_translation_precedence ; 3DB1 БП

; Contract · ALGOL FOR, limit in B2 and group zero. Unwind
;   the expression record to recover the counter in B3 and group
;   eight through pointer seven. $328F replaces $42 with the
;   decision. Return to precedence handling at $3D28. Unlike DO
;   at $3C2F there is no exchange on the initial pass.
compare_for_counter:
    CALL unwind_program_byte  ; 3DB3 ПВ
    CALL test_loop_limit ; 3DB5 ПВ
    JMP route_translation_precedence ; 3DB7 БП

test_expression_mode_one:
    ADD [expression_mode]     ; 3DB9 +Я
    SUBK 1                    ; 3DBB −К
    BW2 .push_pointer_pair    ; 3DBC УП2
    DISPATCH $3C              ; 3DBE ПК
    .byte lo(begin_retreat_pointer_three_by_two) ; 3DC0 dispatch offset

.push_pointer_pair:
    ADDI $73                  ; 3DC1 +С
    CALL push_pair            ; 3DC3 ПВ
    DISPATCH $3C              ; 3DC5 ПК
    .byte lo(begin_push_pointer_two) ; 3DC7 dispatch offset
    .byte $38                 ; 3DC8 unclassified

; Observed from $39E4. See a-equiv-0.
fetch_before_parity_test:
    CALL read_previous_byte   ; 3DC9 ПВ

; Observed from $39E4. See a-control-4.
isolate_expression_parity:
    ADD [expression_flags]    ; 3DCB +Я
    ANDI $01                  ; 3DCD ∧
    JMP take_boolean_from_zero ; 3DCF БП

; Observed from $39E4. See a-impl-0.
test_previous_flag_one:
    CALL read_previous_byte   ; 3DD1 ПВ
    SUBK 1                    ; 3DD3 −К
    BNW1 select_boolean_true  ; 3DD4 УП0
    JMP check_expression_flag_one ; 3DD6 БП
    .byte $38, $38, $38       ; 3DD8 unclassified

; Observed from $39E4. See a-or-0.
compare_previous_flag:
    CALL read_previous_byte   ; 3DDB ПВ
    SUBK 1                    ; 3DDD −К
    BW1 select_boolean_true   ; 3DDE УП1

check_expression_flag_one:
    ADD [expression_flags]    ; 3DE0 +Я
    SUBK 1                    ; 3DE2 −К
    JMP take_boolean_from_zero ; 3DE3 БП

; Observed from $39E4. See a-and-0.
route_previous_flag:
    CALL read_previous_byte   ; 3DE5 ПВ
    SUBK 1                    ; 3DE7 −К
    BW1 check_expression_flag_one ; 3DE8 УП1
    JMP save_boolean_result   ; 3DEA БП

; Observed from $39E4. See a-diagnostic-5.
advance_translation_selector:
    ADDK 1                    ; 3DEC +К

; Observed from $39E4. See a-diagnostic-5.
route_translation_result:
    DISPATCH $3F              ; 3DED ПК
    .byte lo(check_expression_marker) ; 3DEF dispatch offset from $3DED
    .byte lo(evaluate_previous_sign) ; 3DF0 dispatch offset from $3DED

; observed · Restore the left field and compare it with the right using $40
; Contract · ACC zero. Recover the stacked field. Request $40 to compare the right
;   group against the left and turn success into one through $3DAB. See order-lt-
;   lower.
evaluate_less_than:
    CALL unwind_control_flags ; 3DF1 ПВ
    CALL test_left_less       ; 3DF3 ПВ
    JMP take_boolean_from_zero ; 3DF5 БП

; Contract · The stacked assignment at $39F3 enters with zero ACC. Slot $3DF9 selects $3BEE. The next comparison decides when the pending destination can be written.
route_assignment:
    DISPATCH $3B              ; 3DF7 ПК
    .byte lo(reduce_assignment) ; 3DF9 dispatch offset

; observed · Restore the left field and compare it with the right using $50
; Contract · ACC zero. Recover the stacked field. Request $50 for the exchange
;   before comparison. Store true through $3DAB when the left operand is greater.
evaluate_greater_than:
    CALL unwind_control_flags ; 3DFA ПВ
    CALL test_right_less      ; 3DFC ПВ
    JMP take_boolean_from_zero ; 3DFE БП

; Focus · Array stride · Compare element 65 at four and seven bytes per numeric record.
.org $3E00

; Contract · Page zero, ACC zero, n in $7E:$7F. Use A1:A2 and A3:A4 for n → 2n → 3n → 6n → 7n. Return the 16-bit sum in A3:A4. Leave n and pointer seven intact.
scale_index_by_seven:
    ADD [size_high]           ; 3E00 +Я
    ST A1                     ; 3E02 ↑А
    ADD [size_low]            ; 3E03 +Я
    ST A2                     ; 3E05 ↑А
    ADD A1                    ; 3E06 +А
    ST A3                     ; 3E07 ↑А
    ADD A2                    ; 3E08 +А
    ST A4                     ; 3E09 ↑А
    CALL add_pointer_pairs    ; 3E0A ПВ
    CALL add_pointer_pairs    ; 3E0C ПВ
    ADD A3                    ; 3E0E +А
    ST A1                     ; 3E0F ↑А
    ADD A4                    ; 3E10 +А
    ST A2                     ; 3E11 ↑А
    CALL add_pointer_pairs    ; 3E12 ПВ
    ADD [size_high]           ; 3E14 +Я
    ST A1                     ; 3E16 ↑А
    ADD [size_low]            ; 3E17 +Я
    ST A2                     ; 3E19 ↑А
    CALL add_pointer_pairs    ; 3E1A ПВ
    RET                       ; 3E1C ВВ

; Contract · For a twelve-digit numeric array, add seven times the zero-based index to pointer seven. A1:A2 holds the base, A3:A4 the new address. See array-long.
offset_long_element:
    CALL scale_index_by_seven ; 3E1D ПВ
    ADD [pointer_7_high]      ; 3E1F +Я
    ST A1                     ; 3E21 ↑А
    ADD [pointer_7_low]       ; 3E22 +Я
    ST A2                     ; 3E24 ↑А
    CALL add_pointer_pairs    ; 3E25 ПВ
    ADD A3                    ; 3E27 +А
    ST [pointer_7_high]       ; 3E28 ↑Я
    ADD A4                    ; 3E2A +А
    ST [pointer_7_low]        ; 3E2B ↑Я
    RET                       ; 3E2D ВВ

; Contract · For a six-digit numeric array, double the index twice and add the base. Write A3:A4 back to pointer seven. See array-stride.
offset_short_element:
    ADD [size_high]           ; 3E2E +Я
    ST A1                     ; 3E30 ↑А
    ADD [size_low]            ; 3E31 +Я
    ST A2                     ; 3E33 ↑А
    ADD A1                    ; 3E34 +А
    ST A3                     ; 3E35 ↑А
    ADD A2                    ; 3E36 +А
    ST A4                     ; 3E37 ↑А
    CALL add_pointer_pairs    ; 3E38 ПВ
    ADD A3                    ; 3E3A +А
    ST A1                     ; 3E3B ↑А
    ADD A4                    ; 3E3C +А
    ST A2                     ; 3E3D ↑А
    CALL add_pointer_pairs    ; 3E3E ПВ
    ADD [pointer_7_high]      ; 3E40 +Я
    ST A1                     ; 3E42 ↑А
    ADD [pointer_7_low]       ; 3E43 +Я
    ST A2                     ; 3E45 ↑А
    CALL add_pointer_pairs    ; 3E46 ПВ
    ADD A3                    ; 3E48 +А
    ST [pointer_7_high]       ; 3E49 ↑Я
    ADD A4                    ; 3E4B +А
    ST [pointer_7_low]        ; 3E4C ↑Я
    RET                       ; 3E4E ВВ

; observed · Read through A0 and write through A1:A2. Advance the destination page on wrap.
; Contract · ACC zero. Copy pairs from page zero downward through A0 to ascending A1:A2. Entry assumes positive even precision in B4. Return after B4 reaches zero, leaving A1:A2 at the header.
copy_paged_digit_bytes:
.scope
.reg result_source, A0
.reg result_page, A1
.reg result_offset, A2
.reg result_byte, B0
.reg digits_left, B4
    PAGE                      ; 3E4F УСМ
    ADD [result_source]       ; 3E50 +(А)
    ST result_byte            ; 3E51 ↑В
    ADD result_page           ; 3E52 +А
    PAGE                      ; 3E53 УСМ
    ADD result_byte           ; 3E54 +В
    ST [result_offset]        ; 3E55 ↑(А)
    ADD result_offset         ; 3E56 +А
    ADDK.ST 1                 ; 3E57 +К↑
    BW2 .carry_page           ; 3E58 УП2

.count_digit_pair:
    ADD result_source         ; 3E5A +А
    SUBK.ST 1                 ; 3E5B −К↑
    ADD digits_left           ; 3E5C +В
    SUBK.ST 2                 ; 3E5D −К↑
    ADD digits_left           ; 3E5E +В
    SUBK 1                    ; 3E5F −К
    BW2 copy_paged_digit_bytes ; 3E60 УП2
    RET                       ; 3E62 ВВ

.carry_page:
    ADD result_page           ; 3E63 +А
    ADDK.ST 1                 ; 3E64 +К↑
    JMP .count_digit_pair     ; 3E65 БП
.endscope

; observed · Copy the packed digits and append B1 at $3E83. Compare FORTRAN A at $DD and ALGOL A at $D0 in the recorded 9+3 programs.
; Contract · ACC selects a destination pair. Store three or six packed digit pairs through it, then append B1. The 9+3 runs write 12 00 00 01 in hex.
store_numeric_result:
.scope
.reg result_header, B1
.reg signed_exponent, B2
.reg digits_left, B4
    ST A2                     ; 3E67 ↑А
    ADD signed_exponent       ; 3E68 +В
    ST result_header          ; 3E69 ↑В
    ADDI $07                  ; 3E6A +С
    JMP .load_precision       ; 3E6C БП
    .byte $F2, $83, $C1, $23, $0F ; 3E6E unclassified

.load_precision:
    ST A0                     ; 3E73 ↑А
    ADD [precision_digits]    ; 3E74 +Я
    ST digits_left            ; 3E76 ↑В
    PAGE                      ; 3E77 УСМ
    ADD [A2]                  ; 3E78 +(А)
    ST A1                     ; 3E79 ↑А
    ADD A2                    ; 3E7A +А
    ADDK.ST 1                 ; 3E7B +К↑
    ADD [A2]                  ; 3E7C +(А)
    ST A2                     ; 3E7D ↑А
    CALL copy_paged_digit_bytes ; 3E7E ПВ
    ADD A1                    ; 3E80 +А
    PAGE                      ; 3E81 УСМ
    ADD result_header         ; 3E82 +В
    ST [A2]                   ; 3E83 ↑(А) · header completes a six-digit store after three writes at $3E55
; For precision six, A1:A2 points to the header after three packed digit pairs.
; $40 also encodes exponent −64. Inspect all three digit pairs before identifying zero.
    RET                       ; 3E84 ВВ
.endscope

; Digit groups in RAM run backwards. The leading byte is $0F for
; the second operand or $07 for the first. Both use the same source
; format, with the exponent and sign AFTER the packed digits.
; Contract · Enter from $3264 with ACC pointing to the high byte of a pointer. Save that address in A2, select group two and join $3E8D. The caller uses pointer seven. The returned header is in B3.
load_second_digit_group:
    ST A2                     ; 3E85 ↑А
    ADDI $0F                  ; 3E86 +С
    JMP load_packed_field     ; 3E88 БП

; Contract · Enter from $32D3 with ACC $74. Load group one and B2 via $3E8D. The caller tests $07 for the unassigned marker $FF before using the value.
load_first_digit_group:
    ST A2                     ; 3E8A ↑А
    ADDI $07                  ; 3E8B +С

; Entry · ACC selects the group end. Follow the big-endian pointer at A2 in page zero. Read one byte per two digits, then clear unused places via П10. Leave A1:A2 and PAGE on the header. B0 and B2 or B3 retain that byte. ACC and B4 return zero. Preserve the pointer in RAM.
load_packed_field:
.scope
.reg group_cursor, A0
.reg value_page, A1
.reg value_offset, A2
.reg digits_left, B4
.reg pair_or_header, B0
.reg first_header, B2
.reg second_header, B3
    ST group_cursor           ; 3E8D ↑А
    ADD [precision_digits]    ; 3E8E +Я
    ST digits_left            ; 3E90 ↑В
    PAGE                      ; 3E91 УСМ
    ADD [value_offset]        ; 3E92 +(А)
    ST value_page             ; 3E93 ↑А
    ADD value_offset          ; 3E94 +А
    ADDK.ST 1                 ; 3E95 +К↑
    ADD [value_offset]        ; 3E96 +(А)
    ST value_offset           ; 3E97 ↑А

.fetch_paged_pair:
; In letter-i the first pair is at $0FFF. Carry advances the
; page too. The next pair and the header read zero beyond 4 KiB.
    ADD value_page            ; 3E98 +А
    PAGE                      ; 3E99 УСМ
    ADD [value_offset]        ; 3E9A +(А)
    ST pair_or_header         ; 3E9B ↑В
; ST cleared ACC. PAGE now selects page zero for the digit store.
    PAGE                      ; 3E9C УСМ
    ADD pair_or_header        ; 3E9D +В
; The guard cases array-scalar and repeat-below transfer $FF from
; $011A and $0F from $00FE respectively. This copy does not test
; whether either digit is above nine.
    ST [group_cursor]         ; 3E9E ↑(А)
    ADD value_offset          ; 3E9F +А
    ADDK.ST 1                 ; 3EA0 +К↑
; W2 is the carry from adding one to A2. A low digit carry alone
; does not change pages. Either path counts exactly one pair.
    BW2 .advance_value_page      ; 3EA1 УП2

.count_digit_pair:
    ADD group_cursor          ; 3EA3 +А
    SUBK.ST 1                 ; 3EA4 −К↑
    ADD digits_left           ; 3EA5 +В
    SUBK.ST 2                 ; 3EA6 −К↑
    ADD digits_left           ; 3EA7 +В
    SUBK 1                    ; 3EA8 −К
; B4 was six or twelve and lost two per pair. Subtracting one
; borrows at zero. There are still five or two places to clear.
    BW2 .fetch_paged_pair     ; 3EA9 УП2
    CALL fill_and_restore_page ; 3EAB ПВ
    ADD [value_offset]        ; 3EAD +(А)
    ST pair_or_header         ; 3EAE ↑В
    ADD group_cursor          ; 3EAF +А
    ADDI $08                  ; 3EB0 +С
; The clear stopped with A0 at $FF or $07. Only $FF + 8 carries
; out of the low digit, so group one falls through to B2.
    BNW1 .save_second_header  ; 3EB2 УП0
    ADD pair_or_header        ; 3EB4 +В
    ST first_header           ; 3EB5 ↑В
    RET                       ; 3EB6 ВВ

.advance_value_page:
    ADD value_page            ; 3EB7 +А
    ADDK.ST 1                 ; 3EB8 +К↑
    JMP .count_digit_pair     ; 3EB9 БП

.save_second_header:
    ADD pair_or_header        ; 3EBB +В
    ST second_header          ; 3EBC ↑В
    RET                       ; 3EBD ВВ
.endscope

; Contract · Save B2 in B1 and enter $3EC8 with offset seven. A numeric placeholder copies its header too. In common-pad that header is still $21 from $2E40.
copy_first_digit_group:
    ADD B2                    ; 3EBE +В
    ST B1                     ; 3EBF ↑В
    ADDI $07                  ; 3EC0 +С
    JMP copy_digits_to_pointer_three ; 3EC2 БП

; Contract · Save B3 in B1. Fall into $3EC8 with offset fifteen for the second group. Like the first group, the digit pairs are read from high to low offsets.
copy_second_digit_group:
    ADD B3                    ; 3EC4 +В
    ST B1                     ; 3EC5 ↑В
    ADDI $0F                  ; 3EC6 +С

; observed · Fetch pointer three into A1:A2 and copy the requested precision from the selected digit group.
; Contract · With the last group offset in ACC and the header in B1, copy precision_digits divided by two pairs in descending order to ascending addresses at pointer three. Advance three and append B1. A0–A2, A7, B0 and B4 are scratch. Return zero on page zero or report 0013 at $225D if three has reached the stack. Even the header is already in RAM in layout-full.
copy_digits_to_pointer_three:
    ST A0                     ; 3EC8 ↑А
    ADD [precision_digits]    ; 3EC9 +Я
    ST B4                     ; 3ECB ↑В
    ADD [pointer_3_high]      ; 3ECC +Я
    ST A1                     ; 3ECE ↑А
    ADD [pointer_3_low]       ; 3ECF +Я
    ST A2                     ; 3ED1 ↑А
    CALL copy_paged_digit_bytes ; 3ED2 ПВ
    ADD A1                    ; 3ED4 +А
    ST [pointer_3_high]       ; 3ED5 ↑Я
    ADD A2                    ; 3ED7 +А
    ST [pointer_3_low]        ; 3ED8 ↑Я
    ADD B1                    ; 3EDA +В
    CALL append_byte          ; 3EDB ПВ
    RET                       ; 3EDD ВВ

; Contract · Read the preceding byte into B2, start at A0 = 5 and load the precision from $5B into B4. Fetch digits using pointer three. The second entry at $3EE5 uses B3 and starts eight bytes higher.
read_first_group_prefix:
    CALL read_previous_byte   ; 3EDE ПВ
    ST B2                     ; 3EE0 ↑В
    ADDI $05                  ; 3EE1 +С
    JMP fetch_pointer_three   ; 3EE3 БП

read_second_group_prefix:
    CALL read_previous_byte   ; 3EE5 ПВ
    ST B3                     ; 3EE7 ↑В
    ADDI $0D                  ; 3EE8 +С
    JMP fetch_pointer_three   ; 3EEA БП

; Observed from $3C2A. See fortran-primes.
save_byte_and_read_precision:
    CALL read_previous_byte   ; 3EEC ПВ
    ST [saved_execution_b2]   ; 3EEE ↑Я
    ADDI $95                  ; 3EF0 +С

fetch_pointer_three:
    ST A0                     ; 3EF2 ↑А
    ADD [precision_digits]    ; 3EF3 +Я
    ST B4                     ; 3EF5 ↑В
    ADD [pointer_3_high]      ; 3EF6 +Я
    ST A1                     ; 3EF8 ↑А
    ADD [pointer_3_low]       ; 3EF9 +Я
    ST A2                     ; 3EFB ↑А
    DISPATCH $05              ; 3EFC ПК
    .byte lo(fill_from_group_boundary) ; 3EFE dispatch offset
    .byte $38                 ; 3EFF unclassified

; Focus · Pointer setup · Follow the B4 test and the transfer from pair three to eight.
.org $3F00

; Contract · Through $05A6 with page and ACC zero. A1:A2 points just past the low
;   end of the packed field. Read backwards by one byte per two digits in B4.
;   Store forwards from B0 for six digits or B0 − 3 for twelve. Leave B4 zero, A0
;   just past the last destination and B0 holding the last pair read. Return the
;   reduced source address in pointer three, A1:A2 and page zero.
pop_packed_pairs:
.scope
.reg digits_left, B4
.reg source_page, A1
.reg source_offset, A2
.reg destination, A0
    ADD digits_left           ; 3F00 +В
    XORI $06                  ; 3F01 ДС
    BW1 .retreat_source       ; 3F03 УП1
    SUBK 3                    ; 3F05 −К

.retreat_source:
    ADD B0                    ; 3F06 +В
    ST destination            ; 3F07 ↑А

.retreat_pointer:
    ADD source_offset         ; 3F08 +А
    SUBK.ST 1                 ; 3F09 −К↑
    BW2 .fetch_paged_byte     ; 3F0A УП2
    ADD source_page           ; 3F0C +А
    SUBK.ST 1                 ; 3F0D −К↑

.fetch_paged_byte:
    ADD source_page           ; 3F0E +А
    PAGE                      ; 3F0F УСМ
    ADD [source_offset]       ; 3F10 +(А)
    ST B0                     ; 3F11 ↑В
    PAGE                      ; 3F12 УСМ
    ADD B0                    ; 3F13 +В
    ST [destination]          ; 3F14 ↑(А)
    ADD destination           ; 3F15 +А
    ADDK.ST 1                 ; 3F16 +К↑
    ADD digits_left           ; 3F17 +В
    SUBK.ST 2                 ; 3F18 −К↑
    ADD digits_left           ; 3F19 +В
    SUBK 1                    ; 3F1A −К
    BW2 .retreat_pointer      ; 3F1B УП2
    ADD source_page           ; 3F1D +А
    ST [pointer_3_high]       ; 3F1E ↑Я
    ADD source_offset         ; 3F20 +А
    ST [pointer_3_low]        ; 3F21 ↑Я
.endscope
    RET                       ; 3F23 ВВ

; Observed from $3DED. See a-eq-0.
check_expression_marker:
    ADD BF                    ; 3F24 +В
    XORI $DA                  ; 3F25 ДС
    BNW1 route_final_expression ; 3F27 УП0
    DISPATCH $36              ; 3F29 ПК
    .byte lo(advance_pointer_two_by_three) ; 3F2B dispatch offset from $3F29

; Observed from $3DED. See a-diagnostic-5.
evaluate_previous_sign:
    CALL unwind_control_flags ; 3F2C ПВ
    CALL check_arithmetic_sign ; 3F2E ПВ
    CALL copy_pointer_three_to_eight ; 3F30 ПВ
    CALL copy_long_operand    ; 3F32 ПВ
    BANK                      ; 3F34 УСП
    CALL save_b0_and_reset_page ; 3F35 ПВ
    CALL copy_first_digit_group ; 3F37 ПВ

route_final_expression:
    DISPATCH $39              ; 3F39 ПК
    .byte lo(compare_operator_precedence) ; 3F3B dispatch offset from $3F39

; Contract · Index one at $3CC5. Copy pointer three to eight before initializing
;   long digits and copying both groups. If expression_state is nonzero, resume
;   selector dispatch. Otherwise take $3F4C to reload control flags through
;   pointer zero.
save_expression_operands:
    CALL copy_pointer_three_to_eight ; 3F3C ПВ
    BANK                      ; 3F3E УСП
    CALL initialize_long_digits ; 3F3F ПВ
    CALL copy_second_digit_group ; 3F41 ПВ
    CALL copy_first_digit_group ; 3F43 ПВ
    ADD [expression_state]    ; 3F45 +Я
    SUBK 1                    ; 3F47 −К
    BW2 route_translated_selector ; 3F48 УП2
    DISPATCH $3C              ; 3F4A ПК
    .byte lo(fetch_pair_66_into_control_flags) ; 3F4C dispatch offset

; Dispatch $3CC5 index $00
pop_stack_pointer:
    CALL pop_control_flags    ; 3F4D ПВ
    ADDI $74                  ; 3F4F +С
    CALL pop_pair             ; 3F51 ПВ
    CALL pop_pair_with_72     ; 3F53 ПВ
    ST [expression_flag_b]    ; 3F55 ↑Я
    ADD [expression_mode]     ; 3F57 +Я
    XORI $00                  ; 3F59 ДС
    BW1 .check_zero_exponent ; 3F5B УП1
    CALL extract_selector_count ; 3F5D ПВ

.check_zero_exponent:
    CALL check_zero_exponent_code ; 3F5F ПВ
    BW1 .clear_size           ; 3F61 УП1
    CALL decode_dimension     ; 3F63 ПВ
; Entry · Bit six set or twelve digits selects seven bytes. Otherwise
;   use four. Add the scaled index to pointer seven and clear the pair
;   at $7E. Even a Boolean follows this path. In init-bool-ab and
;   init-bool-ba the second element aliases the high byte of A’s address.
.choose_index_stride:
    CALL test_control_bit_six ; 3F65 ПВ
    BNW1 .include_high        ; 3F67 УП0
    ADD [precision_digits]    ; 3F69 +Я
    XORI $06                  ; 3F6B ДС
    BNW1 .include_high        ; 3F6D УП0
    CALL offset_short_element ; 3F6F ПВ
    JMP .clear_size           ; 3F71 БП

.include_high:
    CALL offset_long_element  ; 3F73 ПВ

.clear_size:
    ST [size_high]            ; 3F75 ↑Я · pointer seven holds the indexed address before the transfer
    ST [size_low]             ; 3F77 ↑Я

route_translated_selector:
    DISPATCH $39              ; 3F79 ПК
    .byte lo(dispatch_expression_selector) ; 3F7B dispatch offset

; Contract · On page zero in П9, test destination bit five of $44.
;   W1 clear means Boolean. Copy $42 through B0 to pointer seven,
;   keeping the pointer, and RET at $3F87. For B:=1 accepted after
;   a tape fault, $42 still belongs to the preceding literal for C.
;   See p12-pause-class and p12-pause-reverse. W1 set selects a
;   numeric conversion and RET at $3F90. Both stores use A0, A7 and
;   flags. ACC and page return to zero. A conversion can report an
;   error in П10 before the store.
store_typed_value:
    CALL test_control_bit_five ; 3F7C ПВ
    BW1 .store_number           ; 3F7E УП1
    ADD [boolean_value]       ; 3F80 +Я
    ST B0                     ; 3F82 ↑В
    ADDI $74                  ; 3F83 +С
    CALL write_pointed_byte   ; 3F85 ПВ
    RET                       ; 3F87 ВВ

; Entry · From $3F7E with ACC zero. Apply the requested conversion
;   to the number in group zero and B2. Clear the previous Boolean
;   at $42 and store the pairs then header through pointer seven.
;   For A in p12-pause-class write 10 00 00 00 at $00F8…$00FB.
.store_number:
    CALL apply_pending_conversion ; 3F88 ПВ
    ST [expression_flags]     ; 3F8A ↑Я
    ADDI $74                  ; 3F8C +С
    CALL store_numeric_result ; 3F8E ПВ
    RET                       ; 3F90 ВВ

; Contract · ACC zero. Preserve the value if control bit four is set or $3D is zero. Otherwise clear $3D and select ALGOL mode two ($38 zero) or FORTRAN mode one ($38 nonzero).
apply_pending_conversion:
    CALL test_control_bit_four ; 3F91 ПВ
    BNW1 .done                ; 3F93 УП0
    ADD [pending_real]        ; 3F95 +Я
    XORI $00                  ; 3F97 ДС
; A stored INTEGER result can carry zero through $32DE. After
; addition $33DA merges the two type bits before this test.
    BW1 .done                 ; 3F99 УП1
    ST [pending_real]         ; 3F9B ↑Я
; At this point $38 is the language selector, zero for ALGOL
; and $80 for FORTRAN. The destination can be scalar or indexed.
    ADD [language_mode]       ; 3F9D +Я
    SUBK 1                    ; 3F9F −К
    BW2 .mode_one             ; 3FA0 УП2
    BANK                      ; 3FA2 УСП
    CALL convert_algol_integer ; 3FA3 ПВ
    RET                       ; 3FA5 ВВ

.mode_one:
    BANK                      ; 3FA6 УСП
    CALL truncate_fortran_integer ; 3FA7 ПВ

.done:
    RET                       ; 3FA9 ВВ

; Contract · With ACC zero, BA.low zero returns with W1 clear. Otherwise compare selector_count with the low nibble of control_flags at $29F8. A6 receives the flags byte. W1 then tests a nonzero low-nibble difference.
check_argument_arity:
    ADD BA                    ; 3FAA +В
    SUBK 1                    ; 3FAB −К
    BNW1 .done                ; 3FAC УП0
    CALL compare_selector_count ; 3FAE ПВ

.done:
    RET                       ; 3FB0 ВВ

; inferred · Check the output mode then copy pointer three into pointer eight
check_mode_and_copy_pointer:
    CALL emit_percent_in_mode_two ; 3FB1 ПВ
    CALL copy_pointer_three_to_eight ; 3FB3 ПВ
    ADD [expression_flags]    ; 3FB5 +Я
    ST A4                     ; 3FB7 ↑А
    CALL append_typed_value   ; 3FB8 ПВ
    RET                       ; 3FBA ВВ

append_forward_address_tag:
    ADDI $8A                  ; 3FBB +С
    CALL append_translation_byte ; 3FBD ПВ
    RET                       ; 3FBF ВВ

; Contract · Advance pointer seven by one numeric record, decrement $7E:$7F and return. $3C81 uses the repeat count, independently of $7E:$7F. At precision six the stride is four even in COMMON, where a later indexed access uses seven.
advance_array_item:
    CALL advance_numeric_record ; 3FC0 ПВ
    CALL decrement_item_count ; 3FC2 ПВ
    RET                       ; 3FC4 ВВ

; Contract · At RUN copy fourteen to three. While the pointer comparison at $2082 puts three below nine, append an unassigned value. For six digits skip three more bytes. A numeric slot therefore occupies seven bytes at either precision. Return zero at $3FCF with three at the end in the COMMON examples.
initialize_shared_slots:
    ADDI (14 << 4) | 3        ; 3FC5 +С
    CALL copy_pointer         ; 3FC7 ПВ

.test_end:
    ADDI $39                  ; 3FC9 +С
    CALL compare_pointer_order ; 3FCB ПВ
    BW1 .fill_slot            ; 3FCD УП1
    RET                       ; 3FCF ВВ

.fill_slot:
    CALL append_unassigned_value ; 3FD0 ПВ
    ADD [precision_digits]    ; 3FD2 +Я
    XORI $06                  ; 3FD4 ДС
    BNW1 .test_end            ; 3FD6 УП0
; A six-digit placeholder writes four bytes. Adding three more
; keeps X(2) at X(1) plus seven. The initializer at $3C81 uses
; only the four-byte step in RUN.
    ADDI (3 << 4) | 3         ; 3FD8 +С
    CALL advance_pointer_by_digit ; 3FDA ПВ
    JMP .test_end             ; 3FDC БП

; Observed from $3D1D, $3DA9. See a-eq-0.
; Entry · With ACC zero, add two lots of $10 before the last $40. This selects the
;   equality test at $0370.
test_equal_fields:
    ADDI $10                  ; 3FDE +С

; Contract · With ACC zero request $50 for right < left via $033C. An extra $10
;   from $3FDE selects equality. Both use the same return as $3FE2.
test_right_less:
    ADDI $10                  ; 3FE0 +С

; Contract · Add $40 to ACC. Zero at entry requests left < right. BANK selects П10
;   for $0847, where the comparison changes A0…A3, B2…B4 and the digit groups.
;   Page zero. RET to П9 leaves ACC zero and B4 zero or one. SUB B4 gives $00 or
;   $FF with W1 and W2 set only on success. Return on the hardware stack.
test_left_less:
    ADDI $40                  ; 3FE2 +С
    BANK                      ; 3FE4 УСП
    CALL select_decimal_operation ; 3FE5 ПВ
    SUB B4                    ; 3FE7 −В
    RET                       ; 3FE8 ВВ

set_runtime_mode_high:
    ADDI $82                  ; 3FE9 +С

save_mode_and_set_state_four:
    ST [runtime_mode]         ; 3FEB ↑Я
    ADDK 4                    ; 3FED +К
    ST [interpreter_state]    ; 3FEE ↑Я
    RET                       ; 3FF0 ВВ

; Contract · ACC and page zero. Test the low twelve bits at items_left_high and items_left_low. If zero keep the pair for a single field. Otherwise spend one item now so the count after the field measures the remaining transfers. A0 and the flags are scratch.
reserve_first_item:
    ADDI items_left_high                  ; 3FF1 +С
    CALL test_pair_zero       ; 3FF3 ПВ
    BW1 return_from_item_count ; 3FF5 УП1

; Contract · Direct entry from $3B2D or $3FC2 skips the zero test. Decrement the pair with borrow into its high byte and return through the original caller.
decrement_item_count:
    ADDI items_left_low       ; 3FF7 +С
    CALL decrement_pointer    ; 3FF9 ПВ

return_from_item_count:
    RET                       ; 3FFB ВВ

; Contract · $36BD enters with ACC zero. Select П10 to read a field from the stored program. The scanner copies $31 to BE. With state two it advances pointer two instead of waiting for a key. Return through $3FFF to $36BF.
scan_stored_field_across_banks:
    BANK                      ; 3FFC УСП
    CALL read_typed_field     ; 3FFD ПВ
    RET                       ; 3FFF ВВ
