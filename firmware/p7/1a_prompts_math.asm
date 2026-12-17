; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Prompts, conversions and mathematical arguments
; ===============================================

.org $1A00

; observed · Load ':' into A5 and call $125C
; Recorded calls · changed on return A2, A3, A5, B4
colon_prompt:
    CALL set_column_limit     ; 1A00 ПВ
    ADDI prompt_colon         ; 1A02 +С
    ST A5                     ; 1A04 ↑А
    CALL emit_character       ; 1A05 ПВ
    RET                       ; 1A07 ВВ

; observed · Input prompt '?'
question_prompt:
    CALL set_column_limit     ; 1A08 ПВ
    ADDI prompt_question      ; 1A0A +С
    ST A5                     ; 1A0C ↑А
    CALL emit_character       ; 1A0D ПВ
    RET                       ; 1A0F ВВ

; observed · Fill spaces and select the starting offset for editing
prepare_blank_editor_line:
    CALL blank_and_back_up_editor ; 1A10 ПВ
    CALL add_07_into_a4       ; 1A12 ПВ
    CALL editor_add_11        ; 1A14 ПВ
    CALL load_1_into_a7       ; 1A16 ПВ
    CALL prepare_editor_index ; 1A18 ПВ
    RET                       ; 1A1A ВВ

; observed · ЛИСТ shows 2912 free initially and 2908 with a line stored
; Recorded calls · read before write BA, BC
list_capacity:
    CALL blank_and_back_up_editor ; 1A1B ПВ
    CALL editor_add_06        ; 1A1D ПВ
    CALL editor_add_08        ; 1A1F ПВ
    CALL load_1_into_a7       ; 1A21 ПВ
    ADD [tail_high]           ; 1A23 +Я
    ST BF                     ; 1A25 ↑В
    ADD BA                    ; 1A26 +В
    SUB BF                    ; 1A27 −В
    ST BF                     ; 1A28 ↑В
    ADD [tail_low]            ; 1A29 +Я
    ST BE                     ; 1A2B ↑В
    ADD BC                    ; 1A2C +В
    SUB BE                    ; 1A2D −В
    ST BE                     ; 1A2E ↑В
    BW2 .begin_store_a0_and_clear_a0 ; 1A2F УП2
    ADD BF                    ; 1A31 +В
    SUBK.ST 1                 ; 1A32 −К↑

.begin_store_a0_and_clear_a0:
    CALL binary_to_packed_decimal ; 1A33 ПВ
    CALL begin_leading_digit_test ; 1A35 ПВ
    CALL prepare_editor_index ; 1A37 ПВ
    RET                       ; 1A39 ВВ
    .byte $05, $40, $05, $2D, $05, $36, $05, $4B ; 1A3A unclassified
    .byte $07, $62, $3B, $05, $40, $05, $2C, $05 ; 1A42 unclassified
    .byte $37, $05, $4B, $07, $62, $3B ; 1A4A unclassified

; observed · Count BF:BE down while carrying decimal digits into A0, A2 and the low nibble of A4
; BF:BE → packed decimal in A4 low, A2 and A0. ЛИСТ converts $0B60 to $2912 and $0B5C to $2908.
binary_to_packed_decimal:
    ST A0                     ; 1A50 ↑А
    ST A0                     ; 1A51 ↑А
    ST A2                     ; 1A52 ↑А
    ST.L A4                   ; 1A53 ↑МА
    ADD BE                    ; 1A54 +В
    ST [saved_decimal_be]     ; 1A55 ↑Я

.test_low_byte:
    SUB BE                    ; 1A57 −В
    BW2 .test_high_byte       ; 1A58 УП2

.count_digit:
    ADD BE                    ; 1A5A +В
    SUBK.ST 1                 ; 1A5B −К↑
    ADD.L A0                  ; 1A5C +МА
    ADDK 1                    ; 1A5D +К
    ST.L A0                   ; 1A5E ↑МА
    ADD.L A0                  ; 1A5F +МА
    XORI $0A                  ; 1A60 ДС
    BNW1 .test_low_byte       ; 1A62 УП0
    ST.L A0                   ; 1A64 ↑МА
    ADD.H A0                  ; 1A65 +СА
    ADDK 1                    ; 1A66 +К
    ST.H A0                   ; 1A67 ↑СА
    ADD.H A0                  ; 1A68 +СА
    XORI $0A                  ; 1A69 ДС
    BNW1 .test_low_byte       ; 1A6B УП0
    ST.H A0                   ; 1A6D ↑СА
    ADD.L A2                  ; 1A6E +МА
    ADDK 1                    ; 1A6F +К
    ST.L A2                   ; 1A70 ↑МА
    ADD.L A2                  ; 1A71 +МА
    XORI $0A                  ; 1A72 ДС
    BNW1 .test_low_byte       ; 1A74 УП0
    ST.L A2                   ; 1A76 ↑МА
    ADD.H A2                  ; 1A77 +СА
    ADDK 1                    ; 1A78 +К
    ST.H A2                   ; 1A79 ↑СА
    ADD.H A2                  ; 1A7A +СА
    XORI $0A                  ; 1A7B ДС
    BNW1 .test_low_byte       ; 1A7D УП0
    ST.H A2                   ; 1A7F ↑СА
    ADD.L A4                  ; 1A80 +МА
    ADDK 1                    ; 1A81 +К
    ST.L A4                   ; 1A82 ↑МА
    JMP .test_low_byte        ; 1A83 БП

.test_high_byte:
    SUB BF                    ; 1A85 −В
    BW2 .done                 ; 1A86 УП2
    ADD BF                    ; 1A88 +В
    SUBK.ST 1                 ; 1A89 −К↑
    JMP .count_digit          ; 1A8A БП

.done:
    RET                       ; 1A8C ВВ

; observed · Load BF:BE from the binary line counter before decimal conversion
; Recorded calls · read before write A1, B2
convert_line_number:
    ADD [line_low]            ; 1A8D +Я
    ST BE                     ; 1A8F ↑В
    ADD [line_high]           ; 1A90 +Я
    ST BF                     ; 1A92 ↑В
    ADDK 1                    ; 1A93 +К
    ST A7                     ; 1A94 ↑А
    CALL binary_to_packed_decimal ; 1A95 ПВ
    CALL begin_leading_digit_test ; 1A97 ПВ
    CALL decrement_a1         ; 1A99 ПВ
    RET                       ; 1A9B ВВ

; catalog-factory-01 · from $3AC8 to RET $1AB5 · ACC $00 → $00
prompts_math_set_bits_08:
    ORI $08                   ; 1A9C ∨
    SUB B1                    ; 1A9E −В

; Recorded calls · read before write B1, B7, BB · changed on return A1, A6
subtract_b1_from_10:
    ADDI $10                  ; 1A9F +С
    SUB B1                    ; 1AA1 −В
    SUB B1                    ; 1AA2 −В
    ADD B7                    ; 1AA3 +В
    ST A1                     ; 1AA4 ↑А
    BW2 .addk_1               ; 1AA5 УП2
    JMP .add_bb               ; 1AA7 БП

.addk_1:
    ADDK 1                    ; 1AA9 +К ?

.add_bb:
    ADD BB                    ; 1AAA +В
    ST [math_page]            ; 1AAB ↑Я
    ADD [position_page]       ; 1AAD +Я
    ST A6                     ; 1AAF ↑А
    ADD [math_page]           ; 1AB0 +Я
    SUB A6                    ; 1AB2 −А
    BW2 .sub_b8               ; 1AB3 УП2
    RET                       ; 1AB5 ВВ

.sub_b8:
    SUB B8                    ; 1AB6 −В
    ADD A1                    ; 1AB7 +А
    BW2 .addi_7f              ; 1AB8 УП2
    RET                       ; 1ABA ВВ

.addi_7f:
    ADDI $7F                  ; 1ABB +С ?
    SUB B5                    ; 1ABD −В ?
    SUBK 1                    ; 1ABE −К ?
    BW2 .add_b1               ; 1ABF УП2 ?
    ADD [math_page]           ; 1AC1 +Я ?
    PAGE                      ; 1AC3 УСМ ?
    ADD [A1]                  ; 1AC4 +(А) ?
    ST A7                     ; 1AC5 ↑А ?

.add_b1:
    ADD B1                    ; 1AC6 +В ?
    ADDK.ST 1                 ; 1AC7 +К↑ ?
    CALL report_function_failure ; 1AC8 ПВ ?

; catalog-library-01 · from $0CF3 to RET $1AD3 · ACC $00 → $00
load_saved_start_into_b0:
    ADD [saved_math_b0]       ; 1ACA +Я
    ST B0                     ; 1ACC ↑В
    ADD [saved_math_b1]       ; 1ACD +Я
    ST B1                     ; 1ACF ↑В
    ADD [editor_flags]        ; 1AD0 +Я
    SUBK.ST 4                 ; 1AD2 −К↑
    RET                       ; 1AD3 ВВ

; Recorded calls · read before write B0, B1
load_b0_into_saved_start:
    ADD B0                    ; 1AD4 +В
    ST [saved_math_b0]        ; 1AD5 ↑Я
    ADD B1                    ; 1AD7 +В
    ST [saved_math_b1]        ; 1AD8 ↑Я
    ADD [editor_flags]        ; 1ADA +Я
    ADDK.ST 4                 ; 1ADC +К↑
    RET                       ; 1ADD ВВ

; catalog-factory-01 · from $1C99 to RET $1AFD · ACC $00 → $00
previous_program_byte_then_sub_h_a0:
    CALL previous_program_byte ; 1ADE ПВ
    SUB.H A0                  ; 1AE0 −СА
    BW1 .add_a5               ; 1AE1 УП1
    ADD B3                    ; 1AE3 +В
    ST [saved_prompt_b3]      ; 1AE4 ↑Я
    CALL editor_add_high_a5   ; 1AE6 ПВ
    BW2 .call                 ; 1AE8 УП2
    JMP .restore_b3  ; 1AEA БП

.call:
    CALL load_88_into_bf      ; 1AEC ПВ
    CALL begin_copy_b3_and_reset_index ; 1AEE ПВ

.restore_b3:
    ADD [saved_prompt_b3]     ; 1AF0 +Я
    ST B3                     ; 1AF2 ↑В
    JMP .sub_a6               ; 1AF3 БП

.add_a5:
    ADD A5                    ; 1AF5 +А
    ST A1                     ; 1AF6 ↑А

.sub_a6:
    SUB A6                    ; 1AF7 −А
    BW2 .done                 ; 1AF8 УП2
    SUB A1                    ; 1AFA −А
    BW2 reject_string_length_mismatch ; 1AFB УП2

.done:
    RET                       ; 1AFD ВВ

reject_string_length_mismatch:
    CALL report_string_length_mismatch ; 1AFE ПВ ?

.org $1B00

; observed · Exchange B2 and B3
exchange_decimal_bytes:
    ADD B2                    ; 1B00 +В
    ST A2                     ; 1B01 ↑А
    ADD B3                    ; 1B02 +В
    ST B2                     ; 1B03 ↑В
    ADD A2                    ; 1B04 +А
    ST B3                     ; 1B05 ↑В

; catalog-library-02 · from $168B to RET $1B16 · ACC $00 → $00
set_bits_08_in_a1:
    ORI $08                   ; 1B06 ∨
    ST A1                     ; 1B08 ↑А
    ST A0                     ; 1B09 ↑А

.add_via_a1:
    ADD [A1]                  ; 1B0A +(А)
    ST A2                     ; 1B0B ↑А
    ADD [A0]                  ; 1B0C +(А)
    ST [A1]                   ; 1B0D ↑(А)
    ADD A2                    ; 1B0E +А
    ST [A0]                   ; 1B0F ↑(А)
    ADD A0                    ; 1B10 +А
    ADDK.ST 1                 ; 1B11 +К↑
    ADD A1                    ; 1B12 +А
    ADDK.ST 1                 ; 1B13 +К↑
    BNW1 .add_via_a1          ; 1B14 УП0
    RET                       ; 1B16 ВВ

; catalog-bega · first entry from $1EF9 with ACC $00
test_a4_w2:
    SUB A4                    ; 1B17 −А
    BW2 begin_interpreter_store_b4 ; 1B18 УП2
    ADD A4                    ; 1B1A +А
    ADDK.ST 1                 ; 1B1B +К↑
    BW1 reject_parenthesis_limit ; 1B1C УП1
    CALL test_expression_cell ; 1B1E ПВ

; catalog-life · first entry from $152A with ACC $00
test_a5_low:
    SUB.L A5                  ; 1B20 −МА
    BNW1 .add_l_a5            ; 1B21 УП0
    ADDI $05                  ; 1B23 +С
    JMP .st_l_a5              ; 1B25 БП

.add_l_a5:
    ADD.L A5                  ; 1B27 +МА
    XORI $05                  ; 1B28 ДС
    BNW1 .add_l               ; 1B2A УП0

.st_l_a5:
    ST.L A5                   ; 1B2C ↑МА

.add_l:
    ADD.L A5                  ; 1B2D +МА
    SUBK 4                    ; 1B2E −К
    ADDI $06                  ; 1B2F +С
    ST A1                     ; 1B31 ↑А
    BW1 .add_l_a1             ; 1B32 УП1
    SUB A4                    ; 1B34 −А
    BW2 .ori_0a               ; 1B35 УП2
    CALL load_b7_into_a1      ; 1B37 ПВ
    CALL copy_b3_and_reset_index ; 1B39 ПВ
    ST A4                     ; 1B3B ↑А

.ori_0a:
    ORI $0A                   ; 1B3C ∨
    ADD.L A5                  ; 1B3E +МА
    BW1 invoke_scientific_add_low_a5 ; 1B3F УП1
    ADD.L A5                  ; 1B41 +МА
    ST.L A3                   ; 1B42 ↑МА
    ADD.L A5                  ; 1B43 +МА
    SUBK 4                    ; 1B44 −К
    DISPATCH $15              ; 1B45 ПК
    .byte lo(initialize_long_result) ; 1B47 dispatch offset
    .byte lo(adjust_b2_before_math) ; 1B48 dispatch offset

.add_l_a1:
    ADD.L A1                  ; 1B49 +МА
    DISPATCH $1B              ; 1B4A ПК
    .byte lo(clear_sign_if_a4_nonzero) ; 1B4C dispatch offset
    .byte lo(test_a4_high)    ; 1B4D dispatch offset
    .byte lo(test_expression_with_eight) ; 1B4E dispatch offset
    .byte lo(test_expression_cell_with_05) ; 1B4F dispatch offset
    .byte lo(fetch_operand_and_copy_index) ; 1B50 dispatch offset
    .byte lo(save_index_before_range_error) ; 1B51 dispatch offset

; catalog-manual-array · first entry from $15FD with ACC $00
prompts_math_set_bits_c8_in_bf:
    CALL set_bits_c8_in_bf    ; 1B52 ПВ
    CALL test_expression_cell ; 1B54 ПВ

; catalog-library-01 · first entry from $152A with ACC $00
prompts_math_add_high_a5:
    ADD.H A5                  ; 1B56 +СА
    SUBK 4                    ; 1B57 −К
    SUBK 4                    ; 1B58 −К
    ST.H A2                   ; 1B59 ↑СА
    ADD.H A2                  ; 1B5A +СА
    CALL interpreter_subtract_3 ; 1B5B ПВ

; catalog-library-06 · first entry from $1B4A with ACC $00
test_a4_high:
    SUB.H A4                  ; 1B5D −СА
    BW1 .use_digit_mode       ; 1B5E УП1
    ADD [format_symbol]       ; 1B60 +Я ?
    ANDI $FF                  ; 1B62 ∧ ?
    BW1 resume_ori_c8         ; 1B64 УП1 ?
    ADD B3                    ; 1B66 +В ?
    XORI $80                  ; 1B67 ДС ?
    ST B3                     ; 1B69 ↑В ?
    JMP resume_ori_c8         ; 1B6A БП ?

.use_digit_mode:
    ADD [digit_mode]          ; 1B6C +Я
    ANDI $FF                  ; 1B6E ∧
    BW1 repeat_ori_c0         ; 1B70 УП1
    ADD B2                    ; 1B72 +В
    XORI $80                  ; 1B73 ДС
    JMP resume_st_b2          ; 1B75 БП

repeat_ori_c0:
    ORI $C0                   ; 1B77 ∨
    CALL store_statement_flags ; 1B79 ПВ

; catalog-library-15 · first entry from $1B4A with ACC $00
; Dispatch $1B4A index $00
clear_sign_if_a4_nonzero:
    SUB A4                    ; 1B7B −А
    BW2 resume_add_b2         ; 1B7C УП2
    ADD B3                    ; 1B7E +В ?
    ANDI magnitude_mask       ; 1B7F ∧ ?
    ST B3                     ; 1B81 ↑В ?

resume_ori_c8:
    ORI $C8                   ; 1B82 ∨ ?
    CALL store_statement_flags ; 1B84 ПВ ?

resume_add_b2:
    ADD B2                    ; 1B86 +В
    ANDI magnitude_mask       ; 1B87 ∧

resume_st_b2:
    ST B2                     ; 1B89 ↑В
    JMP repeat_ori_c0         ; 1B8A БП

; catalog-bega · first entry from $152A with ACC $00
editor_add_high_a5_then_add_b4:
    CALL editor_add_high_a5   ; 1B8C ПВ

; catalog-library-01 · first entry from $1EC4 with ACC $00
load_b4_into_a5:
    ADD B4                    ; 1B8E +В
    ST A5                     ; 1B8F ↑А
    ADD BF                    ; 1B90 +В
    ANDI $40                  ; 1B91 ∧
    BNW1 begin_load_1_into_b5 ; 1B93 УП0
    CALL arithmetic_store_b5  ; 1B95 ПВ

begin_test_a4_w1:
    CALL test_a4_w1           ; 1B97 ПВ
    ORI $98                   ; 1B99 ∨
    CALL store_statement_flags ; 1B9B ПВ

begin_load_1_into_b5:
    CALL load_1_into_b5       ; 1B9D ПВ

begin_interpreter_store_b4:
    CALL interpreter_store_b4 ; 1B9F ПВ

; catalog-factory-01 · first entry from $1B4A with ACC $00
; Dispatch $1B4A index $02
test_expression_with_eight:
    ADDK 3                    ; 1BA1 +К

; catalog-factory-01 · first entry from $1BA1 with ACC $03
test_expression_cell_with_05:
    ADDI $05                  ; 1BA2 +С
    CALL test_expression_cell ; 1BA4 ПВ

; catalog-manual-array · first entry from $1D5D with ACC $00
; Dispatch $1D5D index $04
bias_expression_token:
    ADD A5                    ; 1BA6 +А
    ADDI $0B                  ; 1BA7 +С
    ST A5                     ; 1BA9 ↑А
    ADD.L A5                  ; 1BAA +МА
    ADDK 2                    ; 1BAB +К
    BANK                      ; 1BAC УСП
    CALL add_35_into_a1       ; 1BAD ПВ

; catalog-life · first entry from $152A with ACC $00
; Dispatch $152A index $06
clear_long_and_test_bf_flag:
    CALL begin_long_clear     ; 1BAF ПВ
    ADD BF                    ; 1BB1 +В
    ANDI $40                  ; 1BB2 ∧
    BNW1 .st_expression_cell  ; 1BB4 УП0
    CALL read_reverse_digit_index ; 1BB6 ПВ
    CALL program_store_decimal_carry ; 1BB8 ПВ
    JMP begin_test_a4_w1      ; 1BBA БП

.st_expression_cell:
    ST [expression_cell]      ; 1BBC ↑Я
    SUB.H A4                  ; 1BBE −СА
    BNW1 .add_b3              ; 1BBF УП0
    CALL begin_digit_clear    ; 1BC1 ПВ
    ADD B2                    ; 1BC3 +В
    SUB B3                    ; 1BC4 −В

.add_b3:
    ADD B3                    ; 1BC5 +В
    ANDI magnitude_mask       ; 1BC6 ∧
    ST A2                     ; 1BC8 ↑А
    SUBK 1                    ; 1BC9 −К
    SUB.L A5                  ; 1BCA −МА
    ST A5                     ; 1BCB ↑А
    ADD [A0]                  ; 1BCC +(А)
    ST A1                     ; 1BCD ↑А
    ADD A0                    ; 1BCE +А
    SUBK.ST 1                 ; 1BCF −К↑
    ADD.H [A0]                ; 1BD0 +С(А)
    ST A0                     ; 1BD1 ↑А
    ST [A5]                   ; 1BD2 ↑(А)
    ADD A2                    ; 1BD3 +А
    ANDI $40                  ; 1BD4 ∧
    BNW1 begin_interpreter_store_b4 ; 1BD6 УП0
    ADD A2                    ; 1BD8 +А
    SUBK 3                    ; 1BD9 −К
    BW2 reject_index_value_range ; 1BDA УП2
    ADD A2                    ; 1BDC +А
    DISPATCH $1D              ; 1BDD ПК
    .byte lo(store_high_digit_indirectly) ; 1BDF dispatch offset
    .byte lo(add_index_and_check_overflow) ; 1BE0 dispatch offset
    .byte lo(decrement_high_digit) ; 1BE1 dispatch offset

; catalog-life · first entry from $152A with ACC $00
; Dispatch $152A index $00
decode_statement_operand:
    CALL interpreter_add_low_a5 ; 1BE2 ПВ

; catalog-life · first entry from $152A with ACC $00
begin_derive_operand_index:
    CALL derive_operand_index ; 1BE4 ПВ

; catalog-life · first entry from $152A with ACC $00
; Dispatch $152A index $02
prepare_device_dispatch:
    CALL interpreter_add_06   ; 1BE6 ПВ

; catalog-adc · first entry from $152A with ACC $00
begin_dispatch_device_operation:
    CALL dispatch_device_operation ; 1BE8 ПВ

; catalog-bottles-adapted · first entry from $152A with ACC $00
begin_add_three_to_input_mode:
    CALL add_three_to_input_mode ; 1BEA ПВ

; catalog-life · first entry from $152A with ACC $00
begin_test_a3_high_against_01:
    CALL test_a3_high_against_01 ; 1BEC ПВ

reject_parenthesis_limit:
    CALL report_parenthesis_limit ; 1BEE ПВ ?

invoke_scientific_add_low_a5:
    BANK                      ; 1BF0 УСП
    CALL scientific_add_low_a5 ; 1BF1 ПВ

; observed · Read the program operand then copy the A0 index
fetch_operand_and_copy_index:
    CALL prompts_math_previous_program_byte ; 1BF3 ПВ

; catalog-life · first entry from $1B4A with ACC $00
; Dispatch $1B4A index $05
save_index_before_range_error:
    CALL prepare_target_save  ; 1BF5 ПВ

reject_index_value_range:
    CALL report_index_value_range ; 1BF7 ПВ ?
    CALL fetch_statement_byte ; 1BF9 ПВ ?

; catalog-survey1 · first entry from $1D5D with ACC $00
begin_fetch_pair_and_dispatch:
    CALL fetch_pair_and_dispatch ; 1BFB ПВ

; observed · Reset the editor cursor and isolate the sign of B3 in A0
reset_cursor_and_save_sign:
    CALL begin_reset_cursor_for_edit ; 1BFD ПВ
    .byte $00                 ; 1BFF unclassified

.org $1C00

; observed · Mask B3 with $80 as at trainer $00D5
; Recorded calls · read before write B2, B3 · changed on return A0, B2, B3, B4
extract_sign:
    ADD B3                    ; 1C00 +В
    ANDI sign_bit             ; 1C01 ∧
    ST A0                     ; 1C03 ↑А
    SUB B3                    ; 1C04 −В

; Recorded calls · read before write B2, B3 · changed on return B2, B3, B4
prompts_math_add_b3:
    ADD B3                    ; 1C05 +В
    ANDI sign_bit             ; 1C06 ∧

; Recorded calls · read before write B2, B3 · changed on return B4
mask_b2_with_80:
    ADD B2                    ; 1C08 +В
    ANDI sign_bit             ; 1C09 ∧
    ST B4                     ; 1C0B ↑В
    ADD B2                    ; 1C0C +В
    ANDI $40                  ; 1C0D ∧
    ADD B2                    ; 1C0F +В
    ANDI $C0                  ; 1C10 ∧
    ADD B2                    ; 1C12 +В
    ST B2                     ; 1C13 ↑В
    ADD B3                    ; 1C14 +В
    ANDI $40                  ; 1C15 ∧
    ADD B3                    ; 1C17 +В
    ANDI $C0                  ; 1C18 ∧
    ADD B3                    ; 1C1A +В
    ST B3                     ; 1C1B ↑В
    RET                       ; 1C1C ВВ

; observed · Set A0 to $0F through the constant ladder
; Recorded calls · changed on return A0
begin_long_clear:
    ORI $07                   ; 1C1D ∨

; observed · Set A0 to $08
; Recorded calls · changed on return A0
begin_short_clear:
    ADDK 1                    ; 1C1F +К

; observed · Set A0 to $07
; Recorded calls · changed on return A0
begin_digit_clear:
    ADDI $07                  ; 1C20 +С
    ST A0                     ; 1C22 ↑А
    RET                       ; 1C23 ВВ

; observed · Copy BA:BC to the line position before calling copy_tail
; Recorded calls · read before write B0, B6, BA, BC
restore_line_and_copy_tail:
    CALL output_with_bias_three ; 1C24 ПВ
    ADD BC                    ; 1C26 +В
    ST [line_position_low]    ; 1C27 ↑Я
    ADD BA                    ; 1C29 +В
    ST [line_position_page]   ; 1C2A ↑Я
    BANK                      ; 1C2C УСП
    CALL copy_tail            ; 1C2D ПВ
    ADD [display_columns]     ; 1C2F +Я
    XORI $20                  ; 1C31 ДС
    BW1 .addi_07              ; 1C33 УП1
    ADDI $08                  ; 1C35 +С

.addi_07:
    ADDI $07                  ; 1C37 +С
    ST B7                     ; 1C39 ↑В

.repeat:
    CALL load_pending_lines_into_a7 ; 1C3A ПВ
    ADD [program_difference]  ; 1C3C +Я
    SUBK 1                    ; 1C3E −К
    BNW1 .call                ; 1C3F УП0
    CALL list_capacity        ; 1C41 ПВ
    RET                       ; 1C43 ВВ

.call:
    CALL save_program_position ; 1C44 ПВ
    CALL blank_editor_and_set_bound ; 1C46 ПВ
    SUBK 1                    ; 1C48 −К
    SUB B2                    ; 1C49 −В
    ST A0                     ; 1C4A ↑А

.add_b7:
    ADD B7                    ; 1C4B +В
    SUBK.ST 1                 ; 1C4C −К↑
    ADD [display_columns]     ; 1C4D +Я
    ST B4                     ; 1C4F ↑В
    ADD A0                    ; 1C50 +А
    SUB B4                    ; 1C51 −В
    ST A0                     ; 1C52 ↑А
    BW2 .sub_a0               ; 1C53 УП2

.again:
    CALL prepare_column_limit ; 1C55 ПВ
    CALL last_display_column  ; 1C57 ПВ
    CALL increment_line_number ; 1C59 ПВ
    SUB B7                    ; 1C5B −В
    BW2 resume_compare_line_position ; 1C5C УП2
    JMP .repeat               ; 1C5E БП

.sub_a0:
    SUB A0                    ; 1C60 −А ?
    BW2 .again                ; 1C61 УП2 ?
    SUB B7                    ; 1C63 −В ?
    BW2 .add_position_low     ; 1C64 УП2 ?
    JMP .add_b7               ; 1C66 БП ?

.add_position_low:
    ADD [position_low]        ; 1C68 +Я ?
    ST [line_position_low]    ; 1C6A ↑Я ?
    ADD [position_page]       ; 1C6C +Я ?
    ST [line_position_page]   ; 1C6E ↑Я ?

resume_compare_line_position:
    CALL compare_line_position ; 1C70 ПВ ?
    RET                       ; 1C72 ВВ ?

; Recorded calls · read before write A1, A2, B2 · changed on return A0, A1, A5, B4
begin_mask_a2_with_f8:
    CALL mask_a2_with_f8      ; 1C73 ПВ
    CALL decimal_add_high_a2  ; 1C75 ПВ
    ADD.L A2                  ; 1C77 +МА
    CALL process_table_character_with_20 ; 1C78 ПВ
    RET                       ; 1C7A ВВ

; catalog-factory-01 · from $1D72 to RET $1CD9 · ACC $00 → $00
save_target_a0:
    ADD A0                    ; 1C7B +А
    ST [saved_target_a0]      ; 1C7C ↑Я
    ADD BE                    ; 1C7E +В
    ST [work_low]             ; 1C7F ↑Я
    ADD A6                    ; 1C81 +А
    ST [saved_target_a6]      ; 1C82 ↑Я
    ADD A4                    ; 1C84 +А
    ST [saved_target_a4]      ; 1C85 ↑Я
    ADD B2                    ; 1C87 +В
    ST [saved_target_b2]      ; 1C88 ↑Я
    ADD [editor_setting]      ; 1C8A +Я
    ST A6                     ; 1C8C ↑А
    CALL previous_program_byte ; 1C8D ПВ
    ADD A5                    ; 1C8F +А
    ST A0                     ; 1C90 ↑А
    ADD A0                    ; 1C91 +А
    ST [saved_inner_a0]       ; 1C92 ↑Я
    CALL program_previous_program_byte ; 1C94 ПВ
    ADD A2                    ; 1C96 +А
    ST [saved_target_a2]      ; 1C97 ↑Я
    CALL previous_program_byte_then_sub_h_a0 ; 1C99 ПВ
    ADD A1                    ; 1C9B +А
    ST A4                     ; 1C9C ↑А
    ADD [saved_inner_a0]      ; 1C9D +Я
    ST A0                     ; 1C9F ↑А
    ADD.L A0                  ; 1CA0 +МА
    ST.H A0                   ; 1CA1 ↑СА
    CALL previous_program_byte_then_sub_h_a0 ; 1CA2 ПВ
    SUB A4                    ; 1CA4 −А
    BW2 .add_a1               ; 1CA5 УП2
    SUB A1                    ; 1CA7 −А
    BW2 .add_a4               ; 1CA8 УП2
    ADD A1                    ; 1CAA +А
    ADD A4                    ; 1CAB +А
    ST BE                     ; 1CAC ↑В
    CALL adjust_be_on_no_carry ; 1CAD ПВ
    JMP .load_a1_into_b5      ; 1CAF БП
    .byte $3F, $3F, $3F       ; 1CB1 unclassified

.bad_length:
    CALL report_string_length_mismatch ; 1CB4 ПВ ?

.add_a4:
    ADD A4                    ; 1CB6 +А ?
    JMP .xori_01              ; 1CB7 БП ?

.add_a1:
    ADD A1                    ; 1CB9 +А ?

.xori_01:
    XORI $01                  ; 1CBA ДС ?
    BNW1 .bad_length          ; 1CBC УП0 ?

.load_a1_into_b5:
    ADD A1                    ; 1CBE +А
    ST B5                     ; 1CBF ↑В
    ADD A4                    ; 1CC0 +А
    SUBK.ST 1                 ; 1CC1 −К↑
    ADD [saved_target_a2]     ; 1CC2 +Я
    SUB A4                    ; 1CC4 −А
    ST A2                     ; 1CC5 ↑А
    BW2 .use_saved_target_a4  ; 1CC6 УП2
    ADD B3                    ; 1CC8 +В
    SUBK.ST 1                 ; 1CC9 −К↑

.use_saved_target_a4:
    ADD [saved_target_a4]     ; 1CCA +Я
    ST A4                     ; 1CCC ↑А
    ADD [saved_target_a0]     ; 1CCD +Я
    ST A0                     ; 1CCF ↑А
    ADD [work_low]            ; 1CD0 +Я
    ST BE                     ; 1CD2 ↑В
    ADD [saved_target_a6]     ; 1CD3 +Я
    ST A6                     ; 1CD5 ↑А
    ADD [saved_target_b2]     ; 1CD6 +Я
    ST B2                     ; 1CD8 ↑В
    RET                       ; 1CD9 ВВ

; observed · Computed transfer through the reconstructed dispatcher
process_computed_transfer:
    ST A4                     ; 1CDA ↑А
    ADD.L A5                  ; 1CDB +МА
    ADDI $05                  ; 1CDC +С
    BNW1 .call                ; 1CDE УП0
    ADD A4                    ; 1CE0 +А
    ADDK.ST 1                 ; 1CE1 +К↑

.call:
    CALL previous_program_byte_then_add_h_a5 ; 1CE2 ПВ
    BW2 .arithmetic_store_b5  ; 1CE4 УП2
    CALL program_store_decimal_carry ; 1CE6 ПВ
    JMP resume_begin_copy_b3_and_reset_index ; 1CE8 БП

.arithmetic_store_b5:
    CALL arithmetic_store_b5  ; 1CEA ПВ

resume_begin_copy_b3_and_reset_index:
    CALL begin_copy_b3_and_reset_index ; 1CEC ПВ
    ADD A1                    ; 1CEE +А
    ST A5                     ; 1CEF ↑А
    SUB A4                    ; 1CF0 −А
    BW2 .sub_h_a5             ; 1CF1 УП2
    CALL prompts_math_add_high_a3 ; 1CF3 ПВ

.sub_h_a5:
    SUB.H A5                  ; 1CF5 −СА
    BNW1 reject_label_range   ; 1CF6 УП0
    ST [statement_flag]       ; 1CF8 ↑Я
    ADDK.ST 1                 ; 1CFA +К↑
    ST B4                     ; 1CFB ↑В
    CALL test_a3_high_against_01 ; 1CFC ПВ

reject_label_range:
    CALL report_label_range   ; 1CFE ПВ ?

.org $1D00

repeat_ori_64:
    ORI $64                   ; 1D00 ∨
    ADD [A5]                  ; 1D02 +(А)
    ST [A5]                   ; 1D03 ↑(А)
    BW2 fail_index_value_range ; 1D04 УП2

; catalog-factory-01 · first entry from $1BDD with ACC $00
; Dispatch $1BDD index $02
decrement_high_digit:
    ADD.H A1                  ; 1D06 +СА
    SUBK 1                    ; 1D07 −К
    ST.H A1                   ; 1D08 ↑СА
    BW1 repeat_ori_64         ; 1D09 УП1
    ADD.L A1                  ; 1D0B +МА
    ST.H A1                   ; 1D0C ↑СА
    ADD A0                    ; 1D0D +А
    ST.L A1                   ; 1D0E ↑МА

; catalog-life · first entry from $1BDD with ACC $00
; Dispatch $1BDD index $01
add_index_and_check_overflow:
    CALL arithmetic_subtract_high_a1 ; 1D0F ПВ
    ADD A1                    ; 1D11 +А
    ADD [A5]                  ; 1D12 +(А)

repeat_st_via_a5:
    ST [A5]                   ; 1D13 ↑(А)
    BW2 fail_index_value_range ; 1D14 УП2
    CALL interpreter_store_b4 ; 1D16 ПВ

; catalog-life · first entry from $1BDD with ACC $00
; Dispatch $1BDD index $00
store_high_digit_indirectly:
    ADD.H A1                  ; 1D18 +СА
    JMP repeat_st_via_a5      ; 1D19 БП

; observed · Read the preceding program byte for a direct subroutine
fetch_subroutine_operand:
    CALL previous_program_byte ; 1D1B ПВ

; catalog-life · first entry from $091F with ACC $00
prompts_math_add_high_a3:
    ADD.H A3                  ; 1D1D +СА
    XORI $01                  ; 1D1E ДС
    BW1 reject_direct_mode_forbidden ; 1D20 УП1

; observed · Decrement the return stack cursor and save A7 and BD
push_return_cursor:
    ADD [return_stack_cursor] ; 1D22 +Я
    SUBK 1                    ; 1D24 −К
    ST A0                     ; 1D25 ↑А
    ADD A0                    ; 1D26 +А
    XORI $8E                  ; 1D27 ДС
    BW1 reject_call_depth_limit ; 1D29 УП1
    PAGE                      ; 1D2B УСМ
    ADD A7                    ; 1D2C +А
    ST [A0]                   ; 1D2D ↑(А)
    ADD A0                    ; 1D2E +А
    SUBK.ST 1                 ; 1D2F −К↑
    ADD BD                    ; 1D30 +В
    ST [A0]                   ; 1D31 ↑(А)
    ADD A0                    ; 1D32 +А
    SUBK.ST 1                 ; 1D33 −К↑
    ADD A5                    ; 1D34 +А
    ST [A0]                   ; 1D35 ↑(А)
    ADD A0                    ; 1D36 +А
    ST [return_stack_cursor]  ; 1D37 ↑Я
    CALL test_a5_w2           ; 1D39 ПВ
    SUBK 1                    ; 1D3B −К
    ADD [target_flag]         ; 1D3C +Я
    BNW1 fail_missing_target  ; 1D3E УП0
    CALL previous_program_byte ; 1D40 ПВ
    ADD A5                    ; 1D42 +А
    ST A0                     ; 1D43 ↑А
    CALL previous_program_byte ; 1D44 ПВ
    ADD A5                    ; 1D46 +А
    ST A1                     ; 1D47 ↑А
    ADD A7                    ; 1D48 +А
    ST [saved_position_low]   ; 1D49 ↑Я
    ADD BD                    ; 1D4B +В
    ST [saved_position_page]  ; 1D4C ↑Я
    ADD A0                    ; 1D4E +А
    ST BD                     ; 1D4F ↑В
    ADD A1                    ; 1D50 +А
    ST A7                     ; 1D51 ↑А
    CALL add_one_to_input_mode ; 1D52 ПВ

; observed · Set the low nibble of A5 and preserve BE
prepare_power_selector:
    ADDK 1                    ; 1D54 +К
    ST.L A5                   ; 1D55 ↑МА
    ADD BE                    ; 1D56 +В
    ST [saved_statement_be]   ; 1D57 ↑Я
    BANK                      ; 1D59 УСП
    CALL scientific_add_low_a5 ; 1D5A ПВ

; observed · Dispatch to the arithmetic page using the low nibble of A1
dispatch_by_operand:
    ADD.L A1                  ; 1D5C +МА
    DISPATCH $1B              ; 1D5D ПК
    .byte lo(test_a4_w2)      ; 1D5F dispatch offset
    .byte $F9                 ; 1D60 unclassified
    .byte lo(fetch_operand_and_copy_index) ; 1D61 dispatch offset
    .byte lo(begin_fetch_pair_and_dispatch) ; 1D62 dispatch offset
    .byte lo(bias_expression_token) ; 1D63 dispatch offset
    .byte lo(reset_cursor_and_save_sign) ; 1D64 dispatch offset

; catalog-life · first entry from $1BEC with ACC $00
test_a3_high_against_01:
    ADD.H A3                  ; 1D65 +СА
    XORI $01                  ; 1D66 ДС
    BW1 reject_direct_mode_forbidden ; 1D68 УП1
    SUBK 1                    ; 1D6A −К
    ADD [statement_flag]      ; 1D6B +Я
    BW1 begin_compare_statement_flag ; 1D6D УП1
    ADDK 1                    ; 1D6F +К
    CALL store_be_and_clear_b4 ; 1D70 ПВ

; catalog-life · first entry from $1BF5 with ACC $00
prepare_target_save:
    CALL save_target_a0       ; 1D72 ПВ
    JMP repeat_st_statement_flag ; 1D74 БП

; catalog-factory-01 · first entry from $14F2 with ACC $00
; Dispatch $14F2 index $05
save_previous_byte_and_advance:
    CALL program_previous_program_byte ; 1D76 ПВ

repeat_st_statement_flag:
    ST [statement_flag]       ; 1D78 ↑Я
    ADDK.ST 1                 ; 1D7A +К↑
    ST B4                     ; 1D7B ↑В
    SUB.H A4                  ; 1D7C −СА
    BW1 load_a2_into_a0       ; 1D7D УП1
    ADD.H A4                  ; 1D7F +СА
    XORI $03                  ; 1D80 ДС
    BW1 select_page_and_save_operand ; 1D82 УП1
    CALL editor_add_b2        ; 1D84 ПВ
    ADD.H A4                  ; 1D86 +СА
    ADDI $F7                  ; 1D87 +С
    DISPATCH $1D              ; 1D89 ПК
    .byte lo(test_a1_high)    ; 1D8B dispatch offset
    .byte $93, $99            ; 1D8C unclassified

; catalog-life · first entry from $1D89 with ACC $00
test_a1_high:
    SUB.H A1                  ; 1D8E −СА
    BNW1 .st_b4               ; 1D8F УП0
    JMP .st                   ; 1D91 БП
    .byte $51, $2D, $9C       ; 1D93 unclassified

.st_b4:
    ST B4                     ; 1D96 ↑В
    CALL fetch_statement_byte ; 1D97 ПВ
    SUB A1                    ; 1D99 −А ?
    BW2 .st_b4                ; 1D9A УП2 ?

.st:
    ST B4                     ; 1D9C ↑В
    ADDK.ST 1                 ; 1D9D +К↑
    CALL fetch_statement_byte ; 1D9E ПВ

; catalog-factory-06 · first entry from $14F2 with ACC $00
; Dispatch $14F2 index $00
prepare_subroutine_operand:
    CALL editor_previous_program_byte ; 1DA0 ПВ
    ST B3                     ; 1DA2 ↑В
    ADDK 1                    ; 1DA3 +К
    ST B5                     ; 1DA4 ↑В
    JMP repeat_st_statement_flag ; 1DA5 БП

st_statement_flag:
    ST [statement_flag]       ; 1DA7 ↑Я
    CALL add_two_to_input_mode ; 1DA9 ПВ

load_a2_into_a0:
    ADD A2                    ; 1DAB +А
    ST A0                     ; 1DAC ↑А
    ADD B3                    ; 1DAD +В
    ST B2                     ; 1DAE ↑В
    ADD B5                    ; 1DAF +В
    ST BE                     ; 1DB0 ↑В
    CALL fetch_statement_byte ; 1DB1 ПВ

select_page_and_save_operand:
    CALL select_page_from_b2  ; 1DB3 ПВ
    JMP st_statement_flag     ; 1DB5 БП

; catalog-life · first entry from $1BF3 with ACC $00
prompts_math_previous_program_byte:
    CALL previous_program_byte ; 1DB7 ПВ
    PAGE                      ; 1DB9 УСМ
    PAGE                      ; 1DBA УСМ
    PAGE                      ; 1DBB УСМ
    ADD A5                    ; 1DBC +А
    ST B5                     ; 1DBD ↑В
    SUBK 1                    ; 1DBE −К
    ADD A7                    ; 1DBF +А
    ST A2                     ; 1DC0 ↑А
    BW2 .add_bd               ; 1DC1 УП2
    SUBK 1                    ; 1DC3 −К

.add_bd:
    ADD BD                    ; 1DC4 +В
    ST B3                     ; 1DC5 ↑В
    CALL subtract_a5_from_a7  ; 1DC6 ПВ
    JMP repeat_st_statement_flag ; 1DC8 БП

; catalog-survey1 · first entry from $14F2 with ACC $00
use_statement_default:
    ADD [statement_default]   ; 1DCA +Я
    ST [expression_cell]      ; 1DCC ↑Я
    ADD [expression_cell]     ; 1DCE +Я
    XORI $01                  ; 1DD0 ДС
    BNW1 .add_a7              ; 1DD2 УП0
    CALL question_prompt      ; 1DD4 ПВ

.add_a7:
    ADD A7                    ; 1DD6 +А
    CALL save_acc_and_page    ; 1DD7 ПВ
    CALL add_1_into_editor_origin ; 1DD9 ПВ
    CALL restore_page_and_acc ; 1DDB ПВ
    ST A7                     ; 1DDD ↑А
    SUB B2                    ; 1DDE −В
    SUBK 1                    ; 1DDF −К
    ST B5                     ; 1DE0 ↑В
    SUBK 1                    ; 1DE1 −К
    ST A2                     ; 1DE2 ↑А
    ADDK 1                    ; 1DE3 +К
    ST B3                     ; 1DE4 ↑В
    ADDK 3                    ; 1DE5 +К
    ST.H A4                   ; 1DE6 ↑СА
    JMP load_a2_into_a0       ; 1DE7 БП
    .byte $15, $42            ; 1DE9 unclassified

; catalog-bottles-adapted · first entry from $14F2 with ACC $00
; Dispatch $14F2 index $02
read_return_stack_operand:
    CALL decimal_add_return_stack_cursor ; 1DEB ПВ

; catalog-survey1 · first entry from $14F2 with ACC $00
; Dispatch $14F2 index $03
fetch_before_range_check:
    CALL begin_previous_program_byte ; 1DED ПВ

fail_index_value_range:
    CALL report_index_value_range ; 1DEF ПВ

reject_direct_mode_forbidden:
    CALL report_direct_mode_forbidden ; 1DF1 ПВ ?

reject_call_depth_limit:
    CALL report_call_depth_limit ; 1DF3 ПВ

fail_missing_target:
    CALL report_missing_target ; 1DF5 ПВ ?

begin_compare_statement_flag:
    CALL compare_statement_flag ; 1DF7 ПВ
    PAGE                      ; 1DF9 УСМ ?
    PAGE                      ; 1DFA УСМ ?
    ADD [editor_origin]       ; 1DFB +Я ?
    XORI $EF                  ; 1DFD ДС ?
    RET                       ; 1DFF ВВ ?
