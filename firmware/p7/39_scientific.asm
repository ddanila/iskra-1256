; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Packed arithmetic selectors, function evaluation and saved registers
; ====================================================================

.org $3900
; Two selectors per byte. Bytes $3923–$39EF match trainer $0126–$01F2.
math_selectors:
    .nibbles "697F0BE0E7937B17" ; 3900 packed selectors
    .nibbles "090A187467A28DEA" ; 3908 packed selectors
    .nibbles "6B3C6B186B1849CC" ; 3910 packed selectors
    .nibbles "1A687A57CAC6B206" ; 3918 packed selectors
    .nibbles "95A707CB609FA269" ; 3920 packed selectors
    .nibbles "E97E12E709E99FE7" ; 3928 packed selectors
    .nibbles "349E179D9FA2E73C" ; 3930 packed selectors
    .nibbles "9F179DDE7D371859" ; 3938 packed selectors
    .nibbles "01BD588626119807" ; 3940 packed selectors
    .nibbles "8A01647C01746C01" ; 3948 packed selectors
    .nibbles "647972701870746C" ; 3950 packed selectors
    .nibbles "BB62691178C63972" ; 3958 packed selectors
    .nibbles "7811696F07B74B00" ; 3960 packed selectors
    .nibbles "B01E66ED14686D48" ; 3968 packed selectors
    .nibbles "7260196180479BDF" ; 3970 packed selectors
    .nibbles "0888AE9F1E6CB76F" ; 3978 packed selectors
    .nibbles "0EC7F0C06E08F761" ; 3980 packed selectors
    .nibbles "E0937BAE08F0B86B" ; 3988 packed selectors
    .nibbles "97E094FE7B427487" ; 3990 packed selectors
    .nibbles "9107871146901BDF" ; 3998 packed selectors
    .nibbles "89DB508877C69D86" ; 39A0 packed selectors
    .nibbles "E1AE9D7871197B26" ; 39A8 packed selectors
    .nibbles "D16185A29BD58116" ; 39B0 packed selectors
    .nibbles "91747386B38A0C01" ; 39B8 packed selectors
    .nibbles "1CBC79BC647C0114" ; 39C0 packed selectors
    .nibbles "67A2CA29BD597278" ; 39C8 packed selectors
    .nibbles "AE0160C54E727864" ; 39D0 packed selectors
    .nibbles "4035602560157C72" ; 39D8 packed selectors
    .nibbles "786A445045635035" ; 39E0 packed selectors
    .nibbles "6A30CDBE7E0BEC93" ; 39E8 packed selectors

; B5 selects a packed byte. Toggle A4.H between 0 and 1. Return the high
; nibble for 0 → 1. Return the low nibble and advance B5 for 1 → 0. A2 holds the byte.
read_math_nibble:
    ADD B5                    ; 39F0 +В
    TABLE                     ; 39F1 ТАБ
    ST A2                     ; 39F2 ↑А
    ADD.H A4                  ; 39F3 +СА
    XORI $01                  ; 39F4 ДС
    ST.H A4                   ; 39F6 ↑СА
    BNW1 .add_h_a2            ; 39F7 УП0
    ADD B5                    ; 39F9 +В
    ADDK.ST 1                 ; 39FA +К↑
    ADD.L A2                  ; 39FB +МА
    RET                       ; 39FC ВВ

.add_h_a2:
    ADD.H A2                  ; 39FD +СА
    RET                       ; 39FE ВВ
    .byte $00                 ; 39FF unclassified

.org $3A00
    .byte $58, $5E, $68, $A5, $A5, $A5, $00, $A5 ; 3A00 lookup
    .byte $26, $23, $27, $90, $12, $1C, $7E ; 3A08 lookup
    .byte $00                 ; 3A0F unclassified

; Recorded calls · changed on return A1, A4, B2, B4, BE
load_output_setting:
    ADD [output_setting]      ; 3A10 +Я
    ST B4                     ; 3A12 ↑В
    SUBK 1                    ; 3A13 −К
    SUB B4                    ; 3A14 −В
    ST [editor_limit]         ; 3A15 ↑Я
    ADDK 1                    ; 3A17 +К
    ST [editor_minimum]       ; 3A18 ↑Я
    BANK                      ; 3A1A УСП
    CALL fill_editor_with_spaces ; 3A1B ПВ
    PAGE                      ; 3A1D УСМ
    ADD A1                    ; 3A1E +А
    ST [workspace_offset]     ; 3A1F ↑Я
    ADDK 1                    ; 3A21 +К
    ST BE                     ; 3A22 ↑В
    ST [$56]                  ; 3A23 ↑Я
    RET                       ; 3A25 ВВ

; Recorded calls · read before write B1, B4
invoke_load_88_into_bf:
    BANK                      ; 3A26 УСП
    CALL load_88_into_bf      ; 3A27 ПВ
    BANK                      ; 3A29 УСП
    CALL copy_b3_and_reset_index ; 3A2A ПВ
    RET                       ; 3A2C ВВ

; Static call candidate. Bank selection and return path need a trace.
save_b4_then_add_b4:
    ST B4                     ; 3A2D ↑В ?
    ADD B4                    ; 3A2E +В ?
    ADDI $F6                  ; 3A2F +С ?
    BW2 .addi_07              ; 3A31 УП2 ?

.add_b4:
    ADD B4                    ; 3A33 +В ?
    ADDI $30                  ; 3A34 +С ?
    CALL store_workspace_byte ; 3A36 ПВ ?
    RET                       ; 3A38 ВВ ?

.addi_07:
    ADDI $07                  ; 3A39 +С ?
    JMP .add_b4               ; 3A3B БП ?

; observed · Add mask $0A before writing the workspace byte
; Recorded calls · changed on return A1, A3, A5, B4
store_workspace_control:
    CALL translation_add_workspace_offset ; 3A3D ПВ
    ORI $0A                   ; 3A3F ∨
    CALL store_workspace_byte ; 3A41 ПВ
    ORI $0D                   ; 3A43 ∨
    CALL store_workspace_byte ; 3A45 ПВ
    CALL translation_add_workspace_offset ; 3A47 ПВ
    RET                       ; 3A49 ВВ

; Recorded calls · read before write A6, B1, B3, B4, BD
begin_load_08_into_bf:
    CALL load_08_into_bf      ; 3A4A ПВ
    BANK                      ; 3A4C УСП
    CALL load_1_into_b5       ; 3A4D ПВ
    ADD BD                    ; 3A4F +В
    ADDK.ST 1                 ; 3A50 +К↑
    ADD A6                    ; 3A51 +А
    SUBK.ST 1                 ; 3A52 −К↑
    BW2 finish_retreat_workspace_pointer ; 3A53 УП2
    CALL copy_translation_argument ; 3A55 ПВ

; observed · Read through BE and the offset at $78
; Recorded calls · read before write BE · changed on return A1, A5
read_workspace_byte:
    ADD [workspace_offset]    ; 3A57 +Я
    ST A1                     ; 3A59 ↑А
    CALL check_editor_bounds  ; 3A5A ПВ
    ADD BE                    ; 3A5C +В
    PAGE                      ; 3A5D УСМ
    ADD [A1]                  ; 3A5E +(А)

; observed · Save A5 and decrement BE:A1 with borrow
; Recorded calls · read before write A1 · changed on return A1, A5
retreat_workspace_pointer:
    ST A5                     ; 3A5F ↑А
    PAGE                      ; 3A60 УСМ
    ADD A1                    ; 3A61 +А
    SUBK.ST 1                 ; 3A62 −К↑
    BW2 .add_a1               ; 3A63 УП2
    ADD BE                    ; 3A65 +В
    SUBK.ST 1                 ; 3A66 −К↑

.add_a1:
    ADD A1                    ; 3A67 +А
    ST [workspace_offset]     ; 3A68 ↑Я

finish_retreat_workspace_pointer:
    RET                       ; 3A6A ВВ

; catalog-manual-49 · first entry from $1D5A with ACC $00
scientific_add_low_a5:
    ADD.L A5                  ; 3A6B +МА
    SUB.L A3                  ; 3A6C −МА
    ST.L A5                   ; 3A6D ↑МА
    ST.L A3                   ; 3A6E ↑МА
    ADD.L A5                  ; 3A6F +МА
    TABLE                     ; 3A70 ТАБ
    ST B5                     ; 3A71 ↑В
    CALL lookup_digit_control ; 3A72 ПВ

; catalog-manual-49 · first entry from $3DFE with ACC $00
mask_pending_lines_with_01:
    ADD [pending_lines]       ; 3A74 +Я
    ANDI $01                  ; 3A76 ∧
    BNW1 begin_decrement_pending_lines ; 3A78 УП0
    BANK                      ; 3A7A УСП
    CALL subtract_b1_from_10  ; 3A7B ПВ
    ADD [math_page]           ; 3A7D +Я
    PAGE                      ; 3A7F УСМ
    ADD [A1]                  ; 3A80 +(А)
    ST A7                     ; 3A81 ↑А
    ADD B1                    ; 3A82 +В
    ADDK.ST 1                 ; 3A83 +К↑
    ADD [position_low]        ; 3A84 +Я
    ANDI low_nibble_mask      ; 3A86 ∧
    XORI $0E                  ; 3A88 ДС
    BNW1 .addi_06             ; 3A8A УП0
    ADDK 1                    ; 3A8C +К

.addi_06:
    ADDI $06                  ; 3A8D +С
    ST.L A3                   ; 3A8F ↑МА
    BANK                      ; 3A90 УСП
    CALL begin_long_clear     ; 3A91 ПВ
    ST.L A5                   ; 3A93 ↑МА
    ST A4                     ; 3A94 ↑А
    ADD [position_low]        ; 3A95 +Я
    SUBK 3                    ; 3A97 −К
    BW1 begin_select_page_and_st_via_a0 ; 3A98 УП1
    ADD [position_low]        ; 3A9A +Я
    ANDI sign_bit             ; 3A9C ∧
    ADD B2                    ; 3A9E +В
    ST B2                     ; 3A9F ↑В
    ADD [position_low]        ; 3AA0 +Я
    ANDI low_nibble_mask      ; 3AA2 ∧
    XORI $01                  ; 3AA4 ДС
    BNW1 begin_select_page_and_st_via_a0 ; 3AA6 УП0
    ADD B2                    ; 3AA8 +В
    ANDI sign_bit             ; 3AA9 ∧
    BW1 begin_select_page_and_st_via_a0 ; 3AAB УП1
    ADDI $0E                  ; 3AAD +С ?
    CALL add_35_into_a1       ; 3AAF ПВ ?

; catalog-bega · first entry from $3BE0 with ACC $00
scientific_set_bits_c0:
    ORI $C0                   ; 3AB1 ∨
    BANK                      ; 3AB3 УСП
    CALL store_statement_flags ; 3AB4 ПВ

; observed · Save bit seven of B2 during 9^3
save_power_sign:
    ADD B2                    ; 3AB6 +В
    ANDI sign_bit             ; 3AB7 ∧
    ST [pending_lines]        ; 3AB9 ↑Я
    ADD BB                    ; 3ABB +В
    ST A2                     ; 3ABC ↑А
    ORI $08                   ; 3ABD ∨
    SUB B1                    ; 3ABF −В
    ADD B7                    ; 3AC0 +В
    BANK                      ; 3AC1 УСП
    CALL decimal_store_a1     ; 3AC2 ПВ
    BANK                      ; 3AC4 УСП
    CALL copy_b3_and_reset_index ; 3AC5 ПВ
    BANK                      ; 3AC7 УСП
    CALL prompts_math_set_bits_08 ; 3AC8 ПВ
    BANK                      ; 3ACA УСП
    CALL subtract_b1_from_10  ; 3ACB ПВ
    ADD BB                    ; 3ACD +В
    ST A2                     ; 3ACE ↑А
    ADD A1                    ; 3ACF +А
    ADDK 1                    ; 3AD0 +К
    BANK                      ; 3AD1 УСП
    CALL decimal_store_a1     ; 3AD2 ПВ
    ST A6                     ; 3AD4 ↑А
    JMP add_b2_then_andi_7f   ; 3AD5 БП

; Static call candidate. Bank selection and return path need a trace.
scientific_store_pending_lines:
    ST [pending_lines]        ; 3AD7 ↑Я ?
    CALL select_math_digit    ; 3AD9 ПВ ?

; observed · Clear bit seven of B2 after incrementing the saved byte
clear_power_sign:
    ADD [pending_lines]       ; 3ADB +Я
    ADDK.ST 1                 ; 3ADD +К↑

add_b2_then_andi_7f:
    ADD B2                    ; 3ADE +В
    ANDI magnitude_mask       ; 3ADF ∧
    ST B2                     ; 3AE1 ↑В
    CALL load_bb_into_a2      ; 3AE2 ПВ

; Static call candidate. Bank selection and return path need a trace.
increase_a5_by_2:
    ADD A5                    ; 3AE4 +А ?
    ADDK.ST 2                 ; 3AE5 +К↑ ?
    BANK                      ; 3AE6 УСП ?
    CALL begin_long_clear     ; 3AE7 ПВ ?
    ADDK 1                    ; 3AE9 +К ?
    CALL store_high_digit_and_step ; 3AEA ПВ ?

; catalog-manual-errors · first entry from $3BFB with ACC $00
invoke_subtract_b1_from_10:
    BANK                      ; 3AEC УСП
    CALL subtract_b1_from_10  ; 3AED ПВ
    ADD [math_page]           ; 3AEF +Я
    PAGE                      ; 3AF1 УСМ
    ADD [A1]                  ; 3AF2 +(А)
    ST A7                     ; 3AF3 ↑А
    ADD B1                    ; 3AF4 +В
    ADDK.ST 1                 ; 3AF5 +К↑
    BANK                      ; 3AF6 УСП
    CALL report_function_failure ; 3AF7 ПВ

begin_decrement_pending_lines:
    CALL decrement_pending_lines ; 3AF9 ПВ

begin_select_page_and_st_via_a0:
    CALL select_page_and_st_via_a0 ; 3AFB ПВ
    CALL set_statement_marker ; 3AFD ПВ ?
    .byte $00                 ; 3AFF unclassified

.org $3B00
    .byte $07, $17, $07, $10, $11, $13, $13, $12 ; 3B00 lookup
    .byte $0C, $1C, $08, $00, $00, $10, $00 ; 3B08 lookup
    .byte $13                 ; 3B0F unclassified

; Static call candidate. Bank selection and return path need a trace.
begin_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 3B10 ПВ ?
    ADD A5                    ; 3B12 +А ?
    CALL save_media_b4        ; 3B13 ПВ ?
    CALL translation_save_work_position ; 3B15 ПВ ?
    ADD [saved_b4]            ; 3B17 +Я ?
    ST A5                     ; 3B19 ↑А ?
    BANK                      ; 3B1A УСП ?
    CALL test_a5_w2           ; 3B1B ПВ ?
    RET                       ; 3B1D ВВ ?

; observed · Index the page table with the low nibble of A5 and store A4
lookup_digit_control:
    ADD.L A5                  ; 3B1E +МА
    TABLE                     ; 3B1F ТАБ
    ST A4                     ; 3B20 ↑А
    ADD B1                    ; 3B21 +В
    SUBK.ST 1                 ; 3B22 −К↑
    ADD B2                    ; 3B23 +В
    ANDI magnitude_mask       ; 3B24 ∧
    ADDI $C0                  ; 3B26 +С
    ADDI $C1                  ; 3B28 +С
    BW2 .add_a6               ; 3B2A УП2
    ADD.L A5                  ; 3B2C +МА
    XORI $03                  ; 3B2D ДС
    BW1 .addi_19              ; 3B2F УП1
    ADD.L A5                  ; 3B31 +МА
    XORI $05                  ; 3B32 ДС
    BNW1 .add_a6              ; 3B34 УП0
    ADDK 1                    ; 3B36 +К ?

.addi_19:
    ADDI $19                  ; 3B37 +С ?
    ST A4                     ; 3B39 ↑А ?
    ORI $CA                   ; 3B3A ∨ ?
    ST B5                     ; 3B3C ↑В ?

.add_a6:
    ADD A6                    ; 3B3D +А
    ST [position_page]        ; 3B3E ↑Я
    BANK                      ; 3B40 УСП
    CALL subtract_b1_from_10  ; 3B41 ПВ
    ADD [math_page]           ; 3B43 +Я
    PAGE                      ; 3B45 УСМ
    ADD A7                    ; 3B46 +А
    ST [A1]                   ; 3B47 ↑(А)
    ST A6                     ; 3B48 ↑А
    ST A7                     ; 3B49 ↑А
    ADD B2                    ; 3B4A +В
    ANDI sign_bit             ; 3B4B ∧
    ADD.L A5                  ; 3B4D +МА
    ST [position_low]         ; 3B4E ↑Я
    ST [pending_lines]        ; 3B50 ↑Я

; catalog-manual-49 · first entry from $3B50 with ACC $00
scientific_lookup_by_b5:
    CALL read_math_nibble     ; 3B52 ПВ
    ST.L A5                   ; 3B54 ↑МА
    PAGE                      ; 3B55 УСМ
    ORI $09                   ; 3B56 ∨
    ADD.L A5                  ; 3B58 +МА
    ST.L A2                   ; 3B59 ↑МА
    BNW1 test_a3_low          ; 3B5A УП0
    ADD.L A2                  ; 3B5C +МА
    ST.L A5                   ; 3B5D ↑МА
    ADD.L A2                  ; 3B5E +МА
    DISPATCH $3B              ; 3B5F ПК
    .byte lo(subtract_b1_from_08) ; 3B61 dispatch offset
    .byte lo(adjust_and_lookup_result) ; 3B62 dispatch offset
    .byte lo(begin_load_bb_into_a2) ; 3B63 dispatch offset
    .byte lo(begin_lookup_by_b5_into_a1) ; 3B64 dispatch offset
    .byte lo(begin_lookup_by_b5_and_dispatch) ; 3B65 dispatch offset
    .byte lo(test_a7_before_translation) ; 3B66 dispatch offset
    .byte lo(translate_result_twice) ; 3B67 dispatch offset
    .byte lo(scientific_add_1) ; 3B68 dispatch offset
    .byte lo(scientific_add_1) ; 3B69 dispatch offset

; catalog-manual-49 · first entry from $3B5F with ACC $00
scientific_add_1:
    ADDK 1                    ; 3B6A +К

; catalog-manual-49 · first entry from $3E5F with ACC $00
test_a3_low:
    ST.L A3                   ; 3B6B ↑МА

; catalog-manual-49 · first entry from $3B6B with ACC $00
invoke_begin_long_clear:
    BANK                      ; 3B6C УСП
    CALL begin_long_clear     ; 3B6D ПВ
    CALL read_math_nibble     ; 3B6F ПВ
    DISPATCH $3B              ; 3B71 ПК
    .byte lo(select_page_and_st_via_a0) ; 3B73 dispatch offset
    .byte lo(store_high_digit_and_step) ; 3B74 dispatch offset
    .byte lo(add_3_via_ladder) ; 3B75 dispatch offset
    .byte lo(add_5_via_ladder) ; 3B76 dispatch offset
    .byte lo(add_7_via_ladder) ; 3B77 dispatch offset
    .byte lo(add_9_via_ladder) ; 3B78 dispatch offset
    .byte lo(subtract_b1_from_08) ; 3B79 dispatch offset
    .byte lo(check_b5_threshold) ; 3B7A dispatch offset
    .byte lo(translate_b5_twice_then_lookup_by_a4) ; 3B7B dispatch offset
    .byte lo(begin_lookup_by_b5_into_a1) ; 3B7C dispatch offset
    .byte lo(begin_lookup_by_a4) ; 3B7D dispatch offset
    .byte lo(prepare_result_table_index) ; 3B7E dispatch offset
    .byte lo(begin_lookup_by_b5_then_increment_a4) ; 3B7F dispatch offset
    .byte lo(begin_increment_a4) ; 3B80 dispatch offset
    .byte lo(invoke_begin_long_clear) ; 3B81 dispatch offset
    .byte lo(begin_invoke_subtract_b1_from_10) ; 3B82 dispatch offset

; catalog-manual-49 · first entry from $3B71 with ACC $00
select_page_and_st_via_a0:
    PAGE                      ; 3B83 УСМ
    ST [A0]                   ; 3B84 ↑(А)
    ADDI $40                  ; 3B85 +С
    JMP scientific_store_b3   ; 3B87 БП

; catalog-manual-49 · first entry from $3B71 with ACC $00
add_9_via_ladder:
    ADDK 2                    ; 3B89 +К

; catalog-manual-49 · first entry from $3B89 with ACC $02
add_7_via_ladder:
    ADDK 2                    ; 3B8A +К

; catalog-manual-49 · first entry from $3B8A with ACC $04
add_5_via_ladder:
    ADDK 2                    ; 3B8B +К

; catalog-manual-49 · first entry from $3B8B with ACC $06
add_3_via_ladder:
    ADDK 2                    ; 3B8C +К

; observed · Write through A0 and resume the digit loop
store_high_digit_and_step:
    ADDK 1                    ; 3B8D +К
    ST.H [A0]                 ; 3B8E ↑С(А)
    SUB.L A3                  ; 3B8F −МА

; catalog-manual-49 · first entry from $3B87 with ACC $40
scientific_store_b3:
    ST B3                     ; 3B90 ↑В
    ST.L [A0]                 ; 3B91 ↑М(А)
    BANK                      ; 3B92 УСП
    CALL step_digit_group     ; 3B93 ПВ

repeat_add_l_a5:
    ADD.L A5                  ; 3B95 +МА
    DISPATCH $15              ; 3B96 ПК
    .byte lo(interpreter_add_path) ; 3B98 dispatch offset
    .byte lo(interpreter_negate_then_add) ; 3B99 dispatch offset
    .byte lo(interpreter_multiply_path) ; 3B9A dispatch offset
    .byte lo(run_digit_selector) ; 3B9B dispatch offset
    .byte lo(execute_division) ; 3B9C dispatch offset
    .byte lo(swap_decimal_result) ; 3B9D dispatch offset
    .byte lo(evaluate_decimal_sequence) ; 3B9E dispatch offset
    .byte lo(run_sign_helper) ; 3B9F dispatch offset
    .byte lo(interpreter_decimal_store_a0) ; 3BA0 dispatch offset
    .byte lo(reset_index_and_select_digit) ; 3BA1 dispatch offset
    .byte lo(invoke_select_math_digit) ; 3BA2 dispatch offset
    .byte lo(set_decimal_control_flags) ; 3BA3 possible offset for $3B96
    .byte lo(set_decimal_control_flags) ; 3BA4 dispatch offset

; catalog-manual-49 · first entry from $15F8 with ACC $00
invoke_copy_b3_and_reset_index:
    BANK                      ; 3BA5 УСП
    CALL copy_b3_and_reset_index ; 3BA6 ПВ
    JMP scientific_lookup_by_b5 ; 3BA8 БП

; catalog-manual-49 · first entry from $3B71 with ACC $00
; Dispatch $3B71 index $07
check_b5_threshold:
    SUB B5                    ; 3BAA −В
    ADDI $E8                  ; 3BAB +С
    BW2 subtract_b1_from_07   ; 3BAD УП2
    JMP resume_ori_09         ; 3BAF БП ?

; catalog-manual-49 · first entry from $3AF9 with ACC $00
decrement_pending_lines:
    ADD [pending_lines]       ; 3BB1 +Я
    SUBK.ST 1                 ; 3BB3 −К↑
    ORI $12                   ; 3BB4 ∨
    ST A4                     ; 3BB6 ↑А
    ST A6                     ; 3BB7 ↑А
    ADDK 2                    ; 3BB8 +К
    ST.L A5                   ; 3BB9 ↑МА

resume_ori_09:
    ORI $09                   ; 3BBA ∨
    SUB B1                    ; 3BBC −В

; catalog-manual-49 · first entry from $3B71 with ACC $00
subtract_b1_from_08:
    ADDI $08                  ; 3BBD +С
    SUB B1                    ; 3BBF −В

subtract_b1_from_07:
    ADDI $07                  ; 3BC0 +С
    SUB B1                    ; 3BC2 −В
    ADD B7                    ; 3BC3 +В
    ST A1                     ; 3BC4 ↑А
    BW2 .addk_1               ; 3BC5 УП2
    JMP .add_bb               ; 3BC7 БП

.addk_1:
    ADDK 1                    ; 3BC9 +К ?

.add_bb:
    ADD BB                    ; 3BCA +В
    ST [math_page]            ; 3BCB ↑Я
    BANK                      ; 3BCD УСП
    CALL begin_long_clear     ; 3BCE ПВ
    BANK                      ; 3BD0 УСП
    CALL select_digit_page    ; 3BD1 ПВ
    PAGE                      ; 3BD3 УСМ
    JMP repeat_add_l_a5       ; 3BD4 БП

; catalog-manual-49 · first entry from $1512 with ACC $00
; Dispatch $1512 index $01
subtract_b4_from_result:
    CALL scientific_subtract_b4 ; 3BD6 ПВ

; catalog-manual-49 · first entry from $1512 with ACC $00
; Dispatch $1512 index $02
test_result_b4:
    CALL scientific_test_b4   ; 3BD8 ПВ

; observed · All four 9 op 3 runs reach this via $1512 with selector three. Division by zero exits earlier.
process_binary_result:
    BANK                      ; 3BDA УСП
    CALL subtract_b7_from_b6  ; 3BDB ПВ

; catalog-workbook-fit · first entry from $1512 with ACC $00
invoke_load_a4_into_b3:
    BANK                      ; 3BDD УСП
    CALL load_a4_into_b3      ; 3BDE ПВ

; catalog-bega · first entry from $1512 with ACC $00
; Dispatch $1512 index $06
set_result_control_bits:
    CALL scientific_set_bits_c0 ; 3BE0 ПВ

; catalog-manual-49 · first entry from $1512 with ACC $00
invoke_reload_power_operand:
    BANK                      ; 3BE2 УСП
    CALL reload_power_operand ; 3BE3 ПВ

; catalog-manual-49 · first entry from $3B5F with ACC $00
; Dispatch $3B5F index $01
adjust_and_lookup_result:
    CALL scientific_add_bb    ; 3BE5 ПВ

; catalog-manual-49 · first entry from $3B5F with ACC $00
begin_load_bb_into_a2:
    CALL load_bb_into_a2      ; 3BE7 ПВ

; catalog-manual-49 · first entry from $3B5F with ACC $00
begin_lookup_by_b5_into_a1:
    CALL lookup_by_b5_into_a1 ; 3BE9 ПВ

; catalog-manual-49 · first entry from $3B5F with ACC $00
begin_lookup_by_b5_and_dispatch:
    CALL lookup_by_b5_and_dispatch ; 3BEB ПВ

; catalog-manual-49 · first entry from $3B5F with ACC $00
; Dispatch $3B5F index $05
test_a7_before_translation:
    CALL scientific_test_a7   ; 3BED ПВ

; catalog-manual-49 · first entry from $3B5F with ACC $00
; Dispatch $3B5F index $06
translate_result_twice:
    CALL scientific_set_bits_7e ; 3BEF ПВ

; catalog-manual-49 · first entry from $3B71 with ACC $00
translate_b5_twice_then_lookup_by_a4:
    CALL translate_b5_twice   ; 3BF1 ПВ

; catalog-manual-49 · first entry from $3B71 with ACC $00
begin_lookup_by_a4:
    CALL lookup_by_a4         ; 3BF3 ПВ

; catalog-manual-49 · first entry from $3B71 with ACC $00
; Dispatch $3B71 index $0B
prepare_result_table_index:
    CALL store_adjusted_b5_in_a7 ; 3BF5 ПВ

; catalog-manual-49 · first entry from $3B71 with ACC $00
begin_lookup_by_b5_then_increment_a4:
    CALL begin_lookup_by_b5   ; 3BF7 ПВ

; catalog-manual-numbers · first entry from $3B71 with ACC $00
begin_increment_a4:
    CALL increment_a4         ; 3BF9 ПВ

; catalog-manual-errors · first entry from $3B71 with ACC $00
begin_invoke_subtract_b1_from_10:
    CALL invoke_subtract_b1_from_10 ; 3BFB ПВ
    CALL set_statement_marker ; 3BFD ПВ ?
    .byte $00                 ; 3BFF unclassified

.org $3C00
    .byte $00, $08, $16, $0C, $1A, $32, $D5, $F9 ; 3C00 lookup
    .byte $2B                 ; 3C08 lookup

; observed · Read successive bytes backwards through BB:A2
; Recorded calls · read before write A2, BB
read_destination_descriptor:
    CALL retreat_destination_pointer ; 3C09 ПВ
    ADD [A2]                  ; 3C0B +(А)
    ST.H A4                   ; 3C0C ↑СА
    CALL retreat_destination_pointer ; 3C0D ПВ
    ADD [A2]                  ; 3C0F +(А)
    ST B2                     ; 3C10 ↑В
    CALL retreat_destination_pointer ; 3C11 ПВ
    ADD [A2]                  ; 3C13 +(А)
    ST [position_page]        ; 3C14 ↑Я
    CALL retreat_destination_pointer ; 3C16 ПВ
    ADD [A2]                  ; 3C18 +(А)
    ST [grammar_offset]       ; 3C19 ↑Я
    CALL retreat_destination_pointer ; 3C1B ПВ
    ADD [A2]                  ; 3C1D +(А)
    ST B3                     ; 3C1E ↑В
    CALL retreat_destination_pointer ; 3C1F ПВ
    ADD [A2]                  ; 3C21 +(А)
    ST B9                     ; 3C22 ↑В
    CALL retreat_destination_pointer ; 3C23 ПВ
    ADD [A2]                  ; 3C25 +(А)
    ST [pending_lines]        ; 3C26 ↑Я
    CALL retreat_destination_pointer ; 3C28 ПВ
    ADD [A2]                  ; 3C2A +(А)
    ST A0                     ; 3C2B ↑А
    CALL retreat_destination_pointer ; 3C2C ПВ
    ADD [A2]                  ; 3C2E +(А)
    ST B4                     ; 3C2F ↑В
    RET                       ; 3C30 ВВ

; catalog-manual-49 · first entry from $3EF6 with ACC $00
invoke_mask_b2_with_80:
    BANK                      ; 3C31 УСП
    CALL mask_b2_with_80      ; 3C32 ПВ
    ADD B2                    ; 3C34 +В
    ST BE                     ; 3C35 ↑В
    ST B2                     ; 3C36 ↑В
    ADD B7                    ; 3C37 +В
    ST A0                     ; 3C38 ↑А
    ADD [math_page]           ; 3C39 +Я
    PAGE                      ; 3C3B УСМ
    ST [A0]                   ; 3C3C ↑(А)
    BANK                      ; 3C3D УСП
    CALL begin_digit_clear    ; 3C3E ПВ
    PAGE                      ; 3C40 УСМ
    ORI $13                   ; 3C41 ∨
    SUB [A0]                  ; 3C43 −(А)
    BW2 resume_ori_80         ; 3C44 УП2

; catalog-manual-49 · first entry from $3C44 with ACC $00
scientific_set_bits_7e:
    ORI $7E                   ; 3C46 ∨
    SUB B2                    ; 3C48 −В
    SUB B2                    ; 3C49 −В
    BW2 addi_07               ; 3C4A УП2

resume_ori_80:
    ORI sign_bit              ; 3C4C ∨
    ST A6                     ; 3C4E ↑А
    ADDK 3                    ; 3C4F +К

addi_07:
    ADDI $07                  ; 3C50 +С
    ST.L A5                   ; 3C52 ↑МА
    ADDK 2                    ; 3C53 +К
    ST.L A3                   ; 3C54 ↑МА

; observed · Use the B5 lookup result as a second index
translate_b5_twice:
    CALL read_math_nibble     ; 3C55 ПВ
    TABLE                     ; 3C57 ТАБ
    JMP add_a6_into_a6        ; 3C58 БП

; catalog-manual-49 · first entry from $3BD8 with ACC $00
scientific_test_b4:
    SUB B4                    ; 3C5A −В
    BNW1 begin_select_math_digit ; 3C5B УП0
    ADD B2                    ; 3C5D +В
    ANDI magnitude_mask       ; 3C5E ∧
    ST B2                     ; 3C60 ↑В
    ADDK 1                    ; 3C61 +К

add_a6_into_a6:
    ADD A6                    ; 3C62 +А
    ST A6                     ; 3C63 ↑А
    ADD A6                    ; 3C64 +А
    ST A1                     ; 3C65 ↑А
    ADD A1                    ; 3C66 +А
    XORI $8F                  ; 3C67 ДС
    BW1 begin_store_high_digit_and_step ; 3C69 УП1
    ADD A1                    ; 3C6B +А
    ADD A1                    ; 3C6C +А
    BW2 resume_select_page_and_st_via_a0 ; 3C6D УП2
    ADDI $E0                  ; 3C6F +С
    ADD A1                    ; 3C71 +А
    BW2 resume_ori_0b         ; 3C72 УП2

repeat_ori_1d:
    ORI $1D                   ; 3C74 ∨
    ST A2                     ; 3C76 ↑А

scientific_addk_1:
    ADDK 1                    ; 3C77 +К
    ST B4                     ; 3C78 ↑В
    BANK                      ; 3C79 УСП
    CALL begin_long_clear     ; 3C7A ПВ
    CALL copy_math_table_byte ; 3C7C ПВ
    ADDK 3                    ; 3C7E +К ?
    ST.L A5                   ; 3C7F ↑МА ?

; catalog-manual-49 · first entry from $3BE9 with ACC $00
lookup_by_b5_into_a1:
    CALL read_math_nibble     ; 3C80 ПВ
    ST A1                     ; 3C82 ↑А
    ADD A1                    ; 3C83 +А
    ADDK 4                    ; 3C84 +К
    BNW1 repeat_ori_1d        ; 3C85 УП0
    ADD A1                    ; 3C87 +А

; catalog-manual-49 · first entry from $3C87 with ACC $0D
add_35_into_a1:
    ADDI $35                  ; 3C88 +С
    ST A1                     ; 3C8A ↑А

resume_ori_0b:
    ORI $0B                   ; 3C8B ∨
    ST A2                     ; 3C8D ↑А
    ORI $06                   ; 3C8E ∨
    JMP scientific_addk_1     ; 3C90 БП

; catalog-manual-shift · first entry from $1FF6 with ACC $00
reset_expression_default:
    ADD [expression_default]  ; 3C92 +Я
    ST [expression_cell]      ; 3C94 ↑Я
    CALL previous_byte_across_banks ; 3C96 ПВ
    ADD.L A5                  ; 3C98 +МА
    ST [operand_selector]     ; 3C99 ↑Я
    SUBK 3                    ; 3C9B −К
    ADD A5                    ; 3C9C +А
    BNW1 .st_transfer_flag    ; 3C9D УП0
    ADDK 2                    ; 3C9F +К ?

.st_transfer_flag:
    ST [transfer_flag]        ; 3CA0 ↑Я
    CALL previous_byte_across_banks ; 3CA2 ПВ
    SUB A5                    ; 3CA4 −А
    BW2 scientific_previous_byte_across_banks ; 3CA5 УП2
    BANK                      ; 3CA7 УСП ?
    CALL previous_program_byte_then_add_h_a5 ; 3CA8 ПВ ?
    BW2 invoke_arithmetic_store_b5 ; 3CAA УП2 ?

add_a1_into_b2:
    ADD A1                    ; 3CAC +А ?

repeat_st_b2:
    ST B2                     ; 3CAD ↑В
    BANK                      ; 3CAE УСП
    CALL test_operand_selector ; 3CAF ПВ

load_static_operand:
    ADD [static_operand]      ; 3CB1 +Я ?
    ST A2                     ; 3CB3 ↑А ?
    CALL grammar_subtract_1   ; 3CB4 ПВ ?
    ADD [operand_selector]    ; 3CB6 +Я ?
    DISPATCH $36              ; 3CB8 ПК ?
    .byte $D8, $D8, $DA, $DC, $DA ; 3CBA unclassified

; Static call candidate. Bank selection and return path need a trace.
begin_read_last_editor_byte:
    CALL read_last_editor_byte ; 3CBF ПВ ?
    ADD A5                    ; 3CC1 +А ?
    XORI $1C                  ; 3CC2 ДС ?
    BNW1 load_static_operand  ; 3CC4 УП0 ?
    JMP decrement_b2          ; 3CC6 БП ?

; inferred · Advance the cursor twice, fetch backwards and test for one
advance_and_check_marker:
    BANK                      ; 3CC8 УСП ?
    CALL advance_cursor_twice ; 3CC9 ПВ ?
    CALL previous_byte_across_banks ; 3CCB ПВ ?
    ADD A5                    ; 3CCD +А ?
    XORI $01                  ; 3CCE ДС ?
    BNW1 load_static_operand  ; 3CD0 УП0 ?

; Static candidate | reads $1D | writes $22
; Static call candidate. Bank selection and return path need a trace.
decrement_b2:
    ADD B2                    ; 3CD2 +В ?
    SUBK.ST 1                 ; 3CD3 −К↑ ?
    SUB B2                    ; 3CD4 −В ?
    BW2 .invoke_restore_work_position ; 3CD5 УП2 ?
    JMP load_static_operand   ; 3CD7 БП ?

.invoke_restore_work_position:
    BANK                      ; 3CD9 УСП ?
    CALL restore_work_position ; 3CDA ПВ ?
    CALL loop_body            ; 3CDC ПВ ?

scientific_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 3CDE ПВ
    ADD A5                    ; 3CE0 +А
    JMP repeat_st_b2          ; 3CE1 БП

invoke_arithmetic_store_b5:
    BANK                      ; 3CE3 УСП ?
    CALL arithmetic_store_b5  ; 3CE4 ПВ ?
    BANK                      ; 3CE6 УСП ?
    CALL begin_copy_b3_and_reset_index ; 3CE7 ПВ ?
    JMP add_a1_into_b2        ; 3CE9 БП ?

begin_select_math_digit:
    CALL select_math_digit    ; 3CEB ПВ

begin_store_high_digit_and_step:
    CALL store_high_digit_and_step ; 3CED ПВ

resume_select_page_and_st_via_a0:
    CALL select_page_and_st_via_a0 ; 3CEF ПВ

; observed · Set the high nibble of A3 and clear $66 before reading input
; Recorded calls · changed on return A0, A3, A5, A7, BD
select_prompt_input:
    ADDK 1                    ; 3CF1 +К
    ST.H A3                   ; 3CF2 ↑СА
    ST [statement_flag]       ; 3CF3 ↑Я
    BANK                      ; 3CF5 УСП
    CALL acknowledge_and_count_keys ; 3CF6 ПВ
    RET                       ; 3CF8 ВВ

; Recorded calls · read before write A0
initialize_editor_setting:
    ADD A0                    ; 3CF9 +А
    ST [editor_setting]       ; 3CFA ↑Я
    SUBK 1                    ; 3CFC −К
    ST [input_counter]        ; 3CFD ↑Я
    RET                       ; 3CFF ВВ

.org $3D00
; The same 146 arithmetic bytes occur at П7 $3D00 and trainer $0500.
; A1 selects a byte for copying through A0. The coefficient boundaries are open.
math_copy_table:
    .byte $10, $12, $50, $40, $16, $60, $10, $10 ; 3D00 lookup
    .byte $58, $11, $17, $23, $26, $52, $78, $13 ; 3D08 lookup
    .byte $23, $42, $75, $13, $41, $76, $17, $31 ; 3D10 lookup
    .byte $56, $10, $26, $57  ; 3D18 lookup
    .byte $10                 ; 3D1C unclassified
    .byte $09, $07, $07, $08, $09, $09, $0A, $06 ; 3D1D lookup
    .byte $07, $68, $38, $18, $27, $37, $67, $48 ; 3D25 lookup
    .byte $98, $58, $48, $27, $47, $77, $98, $88 ; 3D2D lookup
    .byte $38, $09, $87, $77  ; 3D35 lookup
    .byte $08                 ; 3D39 unclassified
    .byte $29, $87, $14, $20, $13, $39, $65, $20 ; 3D3A lookup
    .byte $23, $31, $15, $26, $12, $46, $20, $12 ; 3D42 lookup
    .byte $25, $42, $62, $02, $41, $70, $69, $93 ; 3D4A lookup
    .byte $91, $22, $41, $16, $92, $64, $58, $59 ; 3D52 lookup
    .byte $79, $61, $36, $89, $21, $26, $78, $62 ; 3D5A lookup
    .byte $80, $50, $26, $63, $39, $59, $82, $82 ; 3D62 lookup
    .byte $05, $10, $76, $62, $92, $53, $26, $62 ; 3D6A lookup
    .byte $43, $93, $01, $09, $48, $45, $47, $99 ; 3D72 lookup
    .byte $58, $79, $82, $41, $63, $98, $81, $34 ; 3D7A lookup
    .byte $88, $09, $40, $97, $49, $07, $97, $38 ; 3D82 lookup
    .byte $78, $77, $77, $67, $6D, $58, $98, $08 ; 3D8A lookup

; Recorded calls · read before write BA, BC · changed on return A7, BD
load_bc_into_a7:
    ADD BC                    ; 3D92 +В
    ST A7                     ; 3D93 ↑А
    ADD BA                    ; 3D94 +В
    ST BD                     ; 3D95 ↑В
    BANK                      ; 3D96 УСП
    CALL bias_cursor_by_minus_one ; 3D97 ПВ
    RET                       ; 3D99 ВВ

; observed · Save A7 and BD before falling through to save A2 and B3
; Recorded calls · read before write A2, A7, B3, BD
save_cursor_and_registers:
    ADD A7                    ; 3D9A +А
    ST [workspace_offset]     ; 3D9B ↑Я
    ADD BD                    ; 3D9D +В
    ST [saved_cursor_page]    ; 3D9E ↑Я

; observed · Save A2 and B3 for the duration of a nested operation
; ACC zero → $72 ← A2, $73 ← B3. Also reached by fallthrough after saving the cursor.
save_a2_b3:
    ADD A2                    ; 3DA0 +А
    ST [saved_a2]             ; 3DA1 ↑Я
    ADD B3                    ; 3DA3 +В
    ST [saved_b3]             ; 3DA4 ↑Я
    RET                       ; 3DA6 ВВ

; observed · Restore A7 and BD before falling through to restore A2 and B3
; Recorded calls · changed on return A2, A7, B3, BD
restore_cursor_and_registers:
    ADD [workspace_offset]    ; 3DA7 +Я
    ST A7                     ; 3DA9 ↑А
    ADD [saved_cursor_page]   ; 3DAA +Я
    ST BD                     ; 3DAC ↑В

; observed · Recover A2 and B3 from the same scratch pair
; ACC zero → A2 ← $72, B3 ← $73. The cursor restore at $3DA7 shares this tail.
restore_a2_b3:
    ADD [saved_a2]            ; 3DAD +Я
    ST A2                     ; 3DAF ↑А
    ADD [saved_b3]            ; 3DB0 +Я
    ST B3                     ; 3DB2 ↑В
    RET                       ; 3DB3 ВВ

; Step down through RAM. Advance the table index by A2 before the next copy.
retreat_math_destination:
    ADD A0                    ; 3DB4 +А
    SUBK.ST 1                 ; 3DB5 −К↑
    ADD A2                    ; 3DB6 +А
    ADD A1                    ; 3DB7 +А
    ST A1                     ; 3DB8 ↑А

; A1 indexes the shared arithmetic bytes on page $3D. Store through A0.
; Repeat when the sum sets W1. See trainer $05E5 for the matching transfer.
copy_math_table_byte:
    PAGE                      ; 3DB9 УСМ
    ADD A1                    ; 3DBA +А
    TABLE                     ; 3DBB ТАБ
    ST [A0]                   ; 3DBC ↑(А)
    ADD A0                    ; 3DBD +А
    ADD B4                    ; 3DBE +В
    BW1 retreat_math_destination ; 3DBF УП1
    ORI $F8                   ; 3DC1 ∨
    ADD.L [A0]                ; 3DC3 +М(А)
    ANDI magnitude_mask       ; 3DC4 ∧
    CALL scientific_store_b3  ; 3DC6 ПВ

; catalog-manual-49 · first entry from $3BF5 with ACC $00
store_adjusted_b5_in_a7:
    ADD B5                    ; 3DC8 +В
    ADDK 1                    ; 3DC9 +К
    ST A7                     ; 3DCA ↑А
    ADD.H A4                  ; 3DCB +СА
    ST.H A5                   ; 3DCC ↑СА

; catalog-manual-49 · first entry from $3EF4 with ACC $00
begin_lookup_by_b5:
    CALL read_math_nibble     ; 3DCD ПВ
    ST.H A1                   ; 3DCF ↑СА
    CALL read_math_nibble     ; 3DD0 ПВ
    ST.L A1                   ; 3DD2 ↑МА
    ADD A1                    ; 3DD3 +А
    ST B5                     ; 3DD4 ↑В
    ST.H A4                   ; 3DD5 ↑СА
    SUB.L A3                  ; 3DD6 −МА
    BW1 begin_invoke_begin_long_clear ; 3DD7 УП1
    CALL select_math_digit    ; 3DD9 ПВ

; catalog-manual-numbers · first entry from $3BF9 with ACC $00
increment_a4:
    ADD A4                    ; 3DDB +А
    ADDK.ST 1                 ; 3DDC +К↑

begin_invoke_begin_long_clear:
    CALL invoke_begin_long_clear ; 3DDD ПВ

; catalog-manual-49 · first entry from $3BED with ACC $00
scientific_test_a7:
    SUB A7                    ; 3DDF −А
    BW2 .mask_pending_lines_with_01 ; 3DE0 УП2
    ADD A7                    ; 3DE2 +А
    ST B5                     ; 3DE3 ↑В
    ST A7                     ; 3DE4 ↑А
    ADD.H A5                  ; 3DE5 +СА
    ST.H A4                   ; 3DE6 ↑СА
    CALL scientific_lookup_by_b5 ; 3DE7 ПВ

.add_b4:
    ADD B4                    ; 3DE9 +В ?
    SUBK.ST 1                 ; 3DEA −К↑ ?
    BW2 .bias_cursor_by_minus_one ; 3DEB УП2 ?
    CALL mask_a1_with_10      ; 3DED ПВ ?

.bias_cursor_by_minus_one:
    BANK                      ; 3DEF УСП ?
    CALL bias_cursor_by_minus_one ; 3DF0 ПВ ?
    ADD A7                    ; 3DF2 +А ?
    SUB A2                    ; 3DF3 −А ?
    SUBK 1                    ; 3DF4 −К ?
    BW2 .add_b4               ; 3DF5 УП2 ?
    ADD BD                    ; 3DF7 +В ?
    SUB B3                    ; 3DF8 −В ?
    SUBK 1                    ; 3DF9 −К ?
    BW2 .add_b4               ; 3DFA УП2 ?
    CALL store_adjusted_a2_in_a7 ; 3DFC ПВ ?

.mask_pending_lines_with_01:
    CALL mask_pending_lines_with_01 ; 3DFE ПВ

.org $3E00
    .byte $C6, $C7, $7D, $C1, $0B, $0B, $0B, $10 ; 3E00 lookup
    .byte $49                 ; 3E08 lookup
    .byte $4A, $4C, $4D       ; 3E09 unclassified
    .byte $4F, $50, $4F       ; 3E0C lookup
    .byte $50, $93, $93       ; 3E0F unclassified
    .byte $93                 ; 3E12 lookup
    .byte $C0, $BE, $93, $BF  ; 3E13 unclassified
    .byte $7D, $7B            ; 3E17 lookup
    .byte $D1, $D2            ; 3E19 unclassified

; Recorded calls · read before write BA, BC · changed on return A7, BD
store_adjusted_bc_in_a7:
    ADD BC                    ; 3E1B +В
    ADDI $DE                  ; 3E1C +С
    ST A7                     ; 3E1E ↑А
    BW2 .add_ba               ; 3E1F УП2
    SUBK 1                    ; 3E21 −К

.add_ba:
    ADD BA                    ; 3E22 +В
    ST BD                     ; 3E23 ↑В

; probe-tape-load · first entry from $3E23 with ACC $00
compare_window_page_to_cursor:
    ADD [window_page]         ; 3E24 +Я
    SUB BD                    ; 3E26 −В
    BW2 .add_window_low       ; 3E27 УП2
    JMP .subk_1               ; 3E29 БП ?

.add_window_low:
    ADD [window_low]          ; 3E2B +Я
    SUB A7                    ; 3E2D −А
    BW2 .done                 ; 3E2E УП2

.subk_1:
    SUBK 1                    ; 3E30 −К ?

.done:
    RET                       ; 3E31 ВВ

; catalog-factory-01 · first entry from $3E6A with ACC $00
mask_b2_with_40:
    ADD B2                    ; 3E32 +В
    ANDI $40                  ; 3E33 ∧
    BNW1 mask_b2_with_7f      ; 3E35 УП0
    ADD B2                    ; 3E37 +В ?
    ANDI magnitude_mask       ; 3E38 ∧ ?
    BNW1 resume_invoke_subtract_b1_from_10 ; 3E3A УП0 ?

; catalog-factory-01 · first entry from $3E35 with ACC $00
mask_b2_with_7f:
    ADD B2                    ; 3E3C +В
    ANDI magnitude_mask       ; 3E3D ∧
    ST B2                     ; 3E3F ↑В
    ADD B2                    ; 3E40 +В
    SUB B1                    ; 3E41 −В
    ANDI magnitude_mask       ; 3E42 ∧
    ADDI $87                  ; 3E44 +С
    ADDI $39                  ; 3E46 +С
    BW2 begin_mask_pending_lines_with_01 ; 3E48 УП2

; catalog-manual-49 · first entry from $3BE5 with ACC $00
scientific_add_bb:
    ADD BB                    ; 3E4A +В
    ST A2                     ; 3E4B ↑А
    ORI $08                   ; 3E4C ∨
    SUB B1                    ; 3E4E −В
    ADD B7                    ; 3E4F +В
    BANK                      ; 3E50 УСП
    CALL decimal_store_a1     ; 3E51 ПВ
    JMP select_math_digit     ; 3E53 БП

; catalog-manual-49 · first entry from $3AE2 with ACC $00
load_bb_into_a2:
    ADD BB                    ; 3E55 +В
    ST A2                     ; 3E56 ↑А
    ADD B7                    ; 3E57 +В
    BANK                      ; 3E58 УСП
    CALL decimal_store_a1     ; 3E59 ПВ

; observed · Select a page and put nine in the low nibble of A5
select_math_digit:
    PAGE                      ; 3E5B УСМ
    ORI $09                   ; 3E5C ∨
    ST.L A5                   ; 3E5E ↑МА
    CALL test_a3_low          ; 3E5F ПВ

; catalog-manual-49 · first entry from $3BD6 with ACC $00
scientific_subtract_b4:
    SUB B4                    ; 3E61 −В
    BW2 resume_begin_lookup_by_b5 ; 3E62 УП2
    ADD B5                    ; 3E64 +В
    ADDK.ST 1                 ; 3E65 +К↑
    JMP select_math_digit     ; 3E66 БП

; catalog-manual-49 · first entry from $3BEB with ACC $00
lookup_by_b5_and_dispatch:
    CALL read_math_nibble     ; 3E68 ПВ
    DISPATCH $3E              ; 3E6A ПК
    .byte lo(mask_b2_with_7f) ; 3E6C dispatch offset
    .byte lo(square_root_path) ; 3E6D dispatch offset
    .byte lo(invoke_begin_digit_clear) ; 3E6E dispatch offset
    .byte lo(sum_b2_and_be)   ; 3E6F dispatch offset
    .byte lo(begin_invoke_mask_b2_with_80) ; 3E70 dispatch offset
    .byte lo(mask_be_with_80) ; 3E71 dispatch offset
    .byte lo(cosine_path)     ; 3E72 dispatch offset
    .byte lo(power_path)      ; 3E73 dispatch offset
    .byte $FA                 ; 3E74 unclassified
    .byte lo(begin_clear_power_sign) ; 3E75 dispatch offset
    .byte $FE                 ; 3E76 unclassified
    .byte lo(mask_b2_with_40) ; 3E77 dispatch offset

; observed · COS sets bit seven before branching
cosine_path:
    ADD B2                    ; 3E78 +В
    ORI sign_bit              ; 3E79 ∨
    JMP save_b2_then_scientific_lookup_by_b5 ; 3E7B БП

; observed · SQR enters the lower bank and splits B2
square_root_path:
    BANK                      ; 3E7D УСП
    CALL mask_b2_with_80      ; 3E7E ПВ
    ADD B2                    ; 3E80 +В
    ST A0                     ; 3E81 ↑А
    ADDK 3                    ; 3E82 +К
    ST.L A4                   ; 3E83 ↑МА
    ADD.H A0                  ; 3E84 +СА
    BANK                      ; 3E85 УСП
    CALL save_a2_then_add_a2  ; 3E86 ПВ
    ADD A2                    ; 3E88 +А
    ST A1                     ; 3E89 ↑А
    ADD.L A0                  ; 3E8A +МА
    BANK                      ; 3E8B УСП
    CALL save_a2_then_add_a2  ; 3E8C ПВ
    ADD.H A2                  ; 3E8E +СА
    ADD A1                    ; 3E8F +А
    ST BE                     ; 3E90 ↑В
    ADD B2                    ; 3E91 +В
    ANDI $01                  ; 3E92 ∧
    ST B2                     ; 3E94 ↑В
    JMP load_bb_into_a2       ; 3E95 БП

; catalog-manual-49 · first entry from $3E6A with ACC $00
invoke_begin_digit_clear:
    BANK                      ; 3E97 УСП
    CALL begin_digit_clear    ; 3E98 ПВ
    BANK                      ; 3E9A УСП
    CALL mask_b2_with_80      ; 3E9B ПВ
    ADD B2                    ; 3E9D +В
    ANDI $3E                  ; 3E9E ∧
    BNW1 .sub_b4              ; 3EA0 УП0
    SUB B2                    ; 3EA2 −В
    BW1 copy_via_a0_high_to_be ; 3EA3 УП1
    PAGE                      ; 3EA5 УСМ
    ADDI $9D                  ; 3EA6 +С
    ADD [A0]                  ; 3EA8 +(А)
    BW2 .sub_b4               ; 3EA9 УП2
    ADD [A0]                  ; 3EAB +(А)
    ST A1                     ; 3EAC ↑А
    BANK                      ; 3EAD УСП
    CALL arithmetic_subtract_high_a1 ; 3EAE ПВ
    ADD A1                    ; 3EB0 +А
    JMP resume_st_be          ; 3EB1 БП

.sub_b4:
    SUB B4                    ; 3EB3 −В
    BW2 lookup_by_a4          ; 3EB4 УП2
    ADD.L A4                  ; 3EB6 +МА ?

; catalog-manual-49 · first entry from $3BF3 with ACC $00
lookup_by_a4:
    ADD A4                    ; 3EB7 +А
    TABLE                     ; 3EB8 ТАБ
    ST B5                     ; 3EB9 ↑В
    ST.H A4                   ; 3EBA ↑СА
    JMP select_math_digit     ; 3EBB БП

copy_via_a0_high_to_be:
    ADD.H [A0]                ; 3EBD +С(А)

resume_st_be:
    ST BE                     ; 3EBE ↑В
    SUB B4                    ; 3EBF −В
    BW2 select_math_digit     ; 3EC0 УП2
    SUB BE                    ; 3EC2 −В
    ST BE                     ; 3EC3 ↑В
    JMP select_math_digit     ; 3EC4 БП

; catalog-manual-49 · first entry from $3E6A with ACC $00
sum_b2_and_be:
    ADD B2                    ; 3EC6 +В
    ADD BE                    ; 3EC7 +В
    ANDI magnitude_mask       ; 3EC8 ∧
    ADD [pending_lines]       ; 3ECA +Я

save_b2_then_scientific_lookup_by_b5:
    ST B2                     ; 3ECC ↑В
    CALL scientific_lookup_by_b5 ; 3ECD ПВ

; catalog-manual-49 · first entry from $3E6A with ACC $00
mask_be_with_80:
    ADD BE                    ; 3ECF +В
    ANDI sign_bit             ; 3ED0 ∧
    ST B3                     ; 3ED2 ↑В
    BW1 .add_be               ; 3ED3 УП1
    SUB BE                    ; 3ED5 −В
    ST BE                     ; 3ED6 ↑В

.add_be:
    ADD BE                    ; 3ED7 +В
    ST A2                     ; 3ED8 ↑А
    BANK                      ; 3ED9 УСП
    CALL mask_a2_with_f8      ; 3EDA ПВ
    BANK                      ; 3EDC УСП
    CALL begin_long_clear     ; 3EDD ПВ
    SUB.H A2                  ; 3EDF −СА
    BW2 .add_l_a2             ; 3EE0 УП2
    ADD B3                    ; 3EE2 +В ?
    ADDK.ST 1                 ; 3EE3 +К↑ ?
    JMP .add_a2               ; 3EE4 БП ?

.add_l_a2:
    ADD.L A2                  ; 3EE6 +МА
    ST.H A2                   ; 3EE7 ↑СА
    ST.L A2                   ; 3EE8 ↑МА

.add_a2:
    ADD A2                    ; 3EE9 +А
    BANK                      ; 3EEA УСП
    CALL fill_digit_group     ; 3EEB ПВ
    BANK                      ; 3EED УСП
    CALL run_digit_selector   ; 3EEE ПВ

resume_invoke_subtract_b1_from_10:
    CALL invoke_subtract_b1_from_10 ; 3EF0 ПВ ?

begin_mask_pending_lines_with_01:
    CALL mask_pending_lines_with_01 ; 3EF2 ПВ ?

resume_begin_lookup_by_b5:
    CALL begin_lookup_by_b5   ; 3EF4 ПВ

; catalog-manual-49 · first entry from $3E6A with ACC $00
begin_invoke_mask_b2_with_80:
    CALL invoke_mask_b2_with_80 ; 3EF6 ПВ

; observed · 9^3 enters sign handling
power_path:
    CALL save_power_sign      ; 3EF8 ПВ
    CALL scientific_store_pending_lines ; 3EFA ПВ ?

; catalog-manual-49 · first entry from $3E6A with ACC $00
begin_clear_power_sign:
    CALL clear_power_sign     ; 3EFC ПВ
    CALL increase_a5_by_2     ; 3EFE ПВ ?
