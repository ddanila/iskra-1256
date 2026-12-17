; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; FORTRAN expression dispatch
; ===========================

.org $3C00

; catalog-calibration2 · first entry from $39B7 with ACC $00
; Dispatch $39B7 index $00
bias_expression_and_dispatch:
    CALL expressions_add_7e   ; 3C00 ПВ

fortran_dispatch_page_39:
    DISPATCH $39              ; 3C02 ПК
    .byte lo(fetch_pair_66_into_a5) ; 3C04 dispatch offset

; catalog-dryer · first entry from $39B7 with ACC $00
; Dispatch $39B7 index $01
check_workspace_before_decode:
    ADD [expression_mode]     ; 3C05 +Я
    SUBK 1                    ; 3C07 −К
    BW2 fortran_dispatch_page_39 ; 3C08 УП2
    CALL read_previous_byte_into_b2 ; 3C0A ПВ ?
    CALL execution_add_2      ; 3C0C ПВ ?
    CALL add_saved_execution_b2_into_b3 ; 3C0E ПВ ?
    CALL arithmetic_common    ; 3C10 ПВ ?
    JMP fortran_dispatch_page_39 ; 3C12 БП ?

; catalog-dryer · first entry from $39B7 with ACC $00
compare_bf_with_94:
    ADD BF                    ; 3C14 +В
    XORI $94                  ; 3C15 ДС
    BW1 fortran_repeat_dispatch_page_39 ; 3C17 УП1
    CALL copy_to_decimal_workspace ; 3C19 ПВ
    ADD [expression_bit_four] ; 3C1B +Я
    ST [saved_expression_bit] ; 3C1D ↑Я
    BANK                      ; 3C1F УСП
    CALL save_b2_and_reset_page ; 3C20 ПВ
    ST [expression_bit_four]  ; 3C22 ↑Я
    JMP .begin_save_operand_sign ; 3C24 БП
    .byte $01, $95, $25, $32, $1E, $EC ; 3C26 unclassified

.begin_save_operand_sign:
    CALL save_operand_sign    ; 3C2C ПВ
    BANK                      ; 3C2E УСП
    CALL begin_load_b2_into_a2 ; 3C2F ПВ
    CALL restore_execution_b2 ; 3C31 ПВ
    ADD [saved_expression_bit] ; 3C33 +Я
    ST [expression_bit_four]  ; 3C35 ↑Я
    CALL begin_expressions_add_10 ; 3C37 ПВ
    ADD [expression_state]    ; 3C39 +Я
    XORI $00                  ; 3C3B ДС
    BW1 fortran_dispatch_page_39 ; 3C3D УП1
    ADD [expression_flags]    ; 3C3F +Я
    SUBK 1                    ; 3C41 −К
    BW2 resume_dispatch_page_36 ; 3C42 УП2
    CALL begin_advance_stack_pointer ; 3C44 ПВ
    CALL fetch_stack_pointer  ; 3C46 ПВ
    ST A5                     ; 3C48 ↑А
    ADD A5                    ; 3C49 +А
    XORI $1F                  ; 3C4A ДС
    BNW1 fortran_addk_1       ; 3C4C УП0
    CALL pop_pointer_four     ; 3C4E ПВ
    CALL pop_pointer_four     ; 3C50 ПВ
    ADDI $05                  ; 3C52 +С
    CALL subtract_low_digit   ; 3C54 ПВ
    ADDI $46                  ; 3C56 +С
    CALL compare_pointer_equality ; 3C58 ПВ
    BNW1 fortran_repeat_dispatch_page_39 ; 3C5A УП0

; catalog-dryer · first entry from $3A6C with ACC $00
begin_retreat_pointer_three_by_two:
    CALL retreat_pointer_three_by_two ; 3C5C ПВ
    CALL read_pair_backwards_with_6b ; 3C5E ПВ
    CALL set_exclamation_after_mode_check ; 3C60 ПВ

fortran_dispatch_page_29:
    DISPATCH $29              ; 3C62 ПК
    .byte lo(compare_numeric_mode_two) ; 3C64 dispatch offset
    .byte $23, $6B, $02, $15  ; 3C65 unclassified

; catalog-dryer · first entry from $39B7 with ACC $00
begin_push_pointer_two:
    CALL push_pointer_two     ; 3C69 ПВ
    ADDI $22                  ; 3C6B +С
    CALL push_byte            ; 3C6D ПВ
    JMP fortran_repeat_dispatch_page_39 ; 3C6F БП
    .byte $38, $38, $13, $C9, $24, $48, $58, $24 ; 3C71 unclassified
    .byte $48, $68, $2E, $81, $00, $25, $2F, $02 ; 3C79 unclassified
    .byte $1F, $C0, $2F, $73  ; 3C81 unclassified

; catalog-boiler · first entry from $39B7 with ACC $00
copy_pointer_with_4b:
    ADDI $4B                  ; 3C85 +С
    CALL copy_pointer         ; 3C87 ПВ
    ADDI $B2                  ; 3C89 +С
    CALL add_low_digit        ; 3C8B ПВ
    ADDK 1                    ; 3C8D +К
    ST [expression_count]     ; 3C8E ↑Я
    ADDK 1                    ; 3C90 +К
    ST [$49]                  ; 3C91 ↑Я
    DISPATCH $38              ; 3C93 ПК
    .byte lo(prepare_line_output) ; 3C95 dispatch offset
    .byte $23, $74, $01, $75, $23, $70, $01, $75 ; 3C96 unclassified
    .byte $23, $52, $00, $38, $23, $75, $08, $17 ; 3C9E unclassified
    .byte $2F, $02            ; 3CA6 unclassified

; catalog-dryer · first entry from $3F4A with ACC $00
fetch_pair_66_into_control_flags:
    CALL fetch_stack_pointer  ; 3CA8 ПВ
    ST [control_flags]        ; 3CAA ↑Я
    ADDI $37                  ; 3CAC +С
    CALL copy_pointer         ; 3CAE ПВ
    ADDI $83                  ; 3CB0 +С
    CALL copy_pointer         ; 3CB2 ПВ
    CALL mask_control_flags_with_0f ; 3CB4 ПВ
    CALL decode_dimension     ; 3CB6 ПВ
    CALL pop_pointer_four     ; 3CB8 ПВ
    ADDI $C4                  ; 3CBA +С
    CALL store_pair_indirect  ; 3CBC ПВ
    ADDI $73                  ; 3CBE +С
    CALL copy_pointer         ; 3CC0 ПВ
    JMP fortran_repeat_dispatch_page_39 ; 3CC2 БП

; catalog-dryer · first entry from $39B7 with ACC $00
fortran_add_1:
    ADDK 1                    ; 3CC4 +К

; catalog-dryer · first entry from $3CC4 with ACC $01
dispatch_to_page_3f:
    DISPATCH $3F              ; 3CC5 ПК
    .byte lo(pop_stack_pointer) ; 3CC7 dispatch offset
    .byte lo(begin_copy_pointer_three_to_eight) ; 3CC8 dispatch offset

; catalog-boiler · first entry from $39B7 with ACC $00
; Dispatch $39B7 index $0E
adjust_expression_workspace:
    CALL read_numeric_mode    ; 3CC9 ПВ
    ADD [expression_bit_five] ; 3CCB +Я
    SUBK 1                    ; 3CCD −К
    BW2 add_expression_flags  ; 3CCE УП2

fortran_addk_1:
    ADDK 1                    ; 3CD0 +К

fortran_repeat_dispatch_page_39:
    DISPATCH $39              ; 3CD1 ПК
    .byte lo(dispatch_expression_selector) ; 3CD3 dispatch offset
    .byte lo(begin_decrement_pair_66) ; 3CD4 dispatch offset

add_expression_flags:
    ADD [expression_flags]    ; 3CD5 +Я
    XORI $00                  ; 3CD7 ДС
    BW1 fortran_dispatch_page_29 ; 3CD9 УП1

resume_dispatch_page_36:
    DISPATCH $36              ; 3CDB ПК
    .byte lo(add_low_digit_with_23) ; 3CDD dispatch offset

; catalog-dryer · first entry from $39B7 with ACC $00
test_expression_flags:
    ADD [expression_flags]    ; 3CDE +Я
    SUBK 1                    ; 3CE0 −К
    BW2 .begin_pop_pointer_four ; 3CE1 УП2
    CALL begin_advance_stack_pointer ; 3CE3 ПВ
    JMP fortran_repeat_dispatch_page_39 ; 3CE5 БП

.begin_pop_pointer_four:
    CALL pop_pointer_four     ; 3CE7 ПВ
    ADDI $6A                  ; 3CE9 +С
    CALL pop_pair             ; 3CEB ПВ
    CALL fetch_stack_pointer  ; 3CED ПВ
    ST A5                     ; 3CEF ↑А
    ADDI $23                  ; 3CF0 +С
    CALL add_low_digit        ; 3CF2 ПВ
    ADDI $06                  ; 3CF4 +С
    CALL subtract_low_digit   ; 3CF6 ПВ
    ADD A5                    ; 3CF8 +А
    CALL push_byte            ; 3CF9 ПВ
    DISPATCH $38              ; 3CFB ПК
    .byte lo(store_expression_flag_a) ; 3CFD dispatch offset
    .byte $38, $38            ; 3CFE unclassified
