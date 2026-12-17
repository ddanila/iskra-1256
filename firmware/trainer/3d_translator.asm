; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Translation helpers and numeric result transfer
; ===============================================

.org $3D00
    .byte $30, $35, $A2       ; 3D00 unclassified

; catalog-sum · first entry from $39D1 with ACC $00
pop_pair_with_6c:
    ADDI $6C                  ; 3D03 +С
    CALL pop_pair             ; 3D05 ПВ

; catalog-boiler · first entry from $3D52 with ACC $00
dispatch_to_page_39:
    DISPATCH $39              ; 3D07 ПК
    .byte lo(dispatch_expression_selector) ; 3D09 dispatch offset

; catalog-dryer · first entry from $39D1 with ACC $00
add_low_digit_with_33:
    ADDI $33                  ; 3D0A +С
    CALL add_low_digit        ; 3D0C ПВ
    ADDK 1                    ; 3D0E +К
    ST [expression_flags]     ; 3D0F ↑Я
    ADDI $6A                  ; 3D11 +С
    CALL append_pair          ; 3D13 ПВ
    ADDI $1F                  ; 3D15 +С
    CALL push_byte            ; 3D17 ПВ
    JMP dispatch_to_page_39   ; 3D19 БП
    .byte $19, $FB, $1F, $DE  ; 3D1B unclassified

repeat_bw1:
    BW1 repeat_st_expression_flags ; 3D1F УП1

set_expression_flags:
    ADDK 1                    ; 3D21 +К

repeat_st_expression_flags:
    ST [expression_flags]     ; 3D22 ↑Я
    ADDI $20                  ; 3D24 +С
    ST [expression_bit_five]  ; 3D26 ↑Я

translator_dispatch_page_39:
    DISPATCH $39              ; 3D28 ПК
    .byte lo(fetch_pair_66_into_a5) ; 3D2A dispatch offset

; catalog-dryer · first entry from $39D1 with ACC $00
begin_load_a5_into_be:
    CALL load_a5_into_be      ; 3D2B ПВ
    CALL test_pair_zero_with_7e ; 3D2D ПВ
    ADDK 3                    ; 3D2F +К
    ST [interpreter_state]    ; 3D30 ↑Я
    ADD [console_mode]        ; 3D32 +Я
    ST [saved_console_mode]   ; 3D34 ↑Я

.load_interpreter_state:
    BANK                      ; 3D36 УСП
    CALL load_interpreter_state ; 3D37 ПВ
    CALL test_control_bit_five_and_test_w1 ; 3D39 ПВ
    ADDI $7E                  ; 3D3B +С
    CALL test_pair_zero       ; 3D3D ПВ
    BW1 .check_mode           ; 3D3F УП1
    CALL begin_precision_test ; 3D41 ПВ
    JMP .load_interpreter_state ; 3D43 БП

.check_mode:
    ADD [saved_console_mode]  ; 3D45 +Я
    ST [console_mode]         ; 3D47 ↑Я

repeat_st_runtime_mode:
    ST [runtime_mode]         ; 3D49 ↑Я
    ADDK 2                    ; 3D4B +К
    ST [interpreter_state]    ; 3D4C ↑Я
    ADD [execution_code]      ; 3D4E +Я
    XORI $96                  ; 3D50 ДС
    BW1 dispatch_to_page_39   ; 3D52 УП1
    JMP translator_dispatch_page_39 ; 3D54 БП

; catalog-dryer · first entry from $39D1 with ACC $00
begin_runtime_mode_high:
    CALL set_runtime_mode_high ; 3D56 ПВ
    ADD [expression_flag_b]   ; 3D58 +Я
    SUBK 1                    ; 3D5A −К
    BW2 resume_call           ; 3D5B УП2

begin_test_pair_zero_with_7e:
    CALL test_pair_zero_with_7e ; 3D5D ПВ

; observed · Revisit the control flag test before comparing $5C
repeat_control_flag_test:
    CALL expressions_test_control_bit_five ; 3D5F ПВ

begin_compare_runtime_mode_with_2:
    CALL compare_runtime_mode_with_2 ; 3D61 ПВ
    BANK                      ; 3D63 УСП
    CALL read_translator_left ; 3D64 ПВ
    ADDI $7E                  ; 3D66 +С
    CALL test_pair_zero       ; 3D68 ПВ
    BW1 .use_code   ; 3D6A УП1
    CALL invoke_compare_runtime_mode_with_1 ; 3D6C ПВ ?
    CALL begin_precision_test ; 3D6E ПВ ?
    JMP repeat_control_flag_test ; 3D70 БП ?

.use_code:
    ADD [execution_code]      ; 3D72 +Я
    XORI $A1                  ; 3D74 ДС
    BNW1 repeat_st_runtime_mode ; 3D76 УП0
    ADDK 1                    ; 3D78 +К
    ST [expression_flag_b]    ; 3D79 ↑Я

resume_call:
    CALL compare_runtime_mode_with_2 ; 3D7B ПВ
    JMP repeat_st_runtime_mode ; 3D7D БП

; catalog-sum · first entry from $39D1 with ACC $00
; Dispatch $39D1 index $07
save_and_check_expression:
    CALL save_runtime_mode_then_addk_4 ; 3D7F ПВ
    ADD [expression_flag_a]   ; 3D81 +Я
    SUBK 1                    ; 3D83 −К
    BW2 .load_a5_into_be      ; 3D84 УП2
    ADDI $20                  ; 3D86 +С ?
    CALL store_workspace_pair ; 3D88 ПВ ?
    JMP begin_compare_runtime_mode_with_2 ; 3D8A БП ?

.load_a5_into_be:
    CALL load_a5_into_be      ; 3D8C ПВ
    JMP begin_test_pair_zero_with_7e ; 3D8E БП

; catalog-boiler · first entry from $39D1 with ACC $00
dispatch_to_page_37:
    DISPATCH $37              ; 3D90 ПК
    .byte lo(load_pair_and_rewind_with_37_into_a6) ; 3D92 dispatch offset

; catalog-dryer · first entry from $39D1 with ACC $00
translator_multiply_path:
    CALL multiply_path        ; 3D93 ПВ
    JMP translator_dispatch_page_39 ; 3D95 БП

; catalog-dryer · first entry from $39D1 with ACC $00
translator_arithmetic_common:
    CALL arithmetic_common    ; 3D97 ПВ
    JMP translator_dispatch_page_39 ; 3D99 БП

; catalog-boiler · first entry from $39D1 with ACC $00
translator_translator_add_10:
    CALL translator_add_10    ; 3D9B ПВ
    JMP repeat_bw1            ; 3D9D БП

; catalog-boiler · first entry from $39D1 with ACC $00
compare_b2_with_80:
    ADD B2                    ; 3D9F +В
    XORI $80                  ; 3DA0 ДС
    ST B2                     ; 3DA2 ↑В
    JMP translator_arithmetic_common ; 3DA3 БП
    .byte $1F, $E2, $2F, $1F, $1F, $DE ; 3DA5 unclassified

repeat_bw1_load_1_into_expression_flags:
    BW1 set_expression_flags  ; 3DAB УП1
    JMP repeat_st_expression_flags ; 3DAD БП

; observed · Save the operand sign and resume at $3D28
save_sign_and_resume_translation:
    CALL save_operand_sign    ; 3DAF ПВ
    JMP translator_dispatch_page_39 ; 3DB1 БП

; observed · Read the preceding field and adjust it before resuming translation
read_field_and_adjust:
    CALL begin_read_previous_into_field ; 3DB3 ПВ
    CALL begin_expressions_add_10 ; 3DB5 ПВ
    JMP translator_dispatch_page_39 ; 3DB7 БП

; catalog-dryer · first entry from $39E4 with ACC $00
test_expression_mode_one:
    ADD [expression_mode]     ; 3DB9 +Я
    SUBK 1                    ; 3DBB −К
    BW2 .addi_73              ; 3DBC УП2
    DISPATCH $3C              ; 3DBE ПК
    .byte lo(begin_retreat_pointer_three_by_two) ; 3DC0 dispatch offset

.addi_73:
    ADDI $73                  ; 3DC1 +С
    CALL push_pair            ; 3DC3 ПВ
    DISPATCH $3C              ; 3DC5 ПК
    .byte lo(begin_push_pointer_two) ; 3DC7 dispatch offset
    .byte $38, $01, $95, $24, $42, $21, $01, $2F ; 3DC8 unclassified
    .byte $AB, $01, $95, $68, $2C, $21, $2F, $E0 ; 3DD0 unclassified
    .byte $38, $38, $38, $01, $95, $68, $2D, $21 ; 3DD8 unclassified
    .byte $24, $42, $68, $2F, $AB, $01, $95, $68 ; 3DE0 unclassified
    .byte $2D, $E0, $2F, $22, $6C, $30, $3F, $24 ; 3DE8 unclassified
    .byte $2C                 ; 3DF0 unclassified

; observed · Read the control flags before the $40 path
read_flags_and_add_forty:
    CALL begin_read_previous_into_flags ; 3DF1 ПВ
    CALL check_digit_bound_with_40 ; 3DF3 ПВ
    JMP repeat_bw1_load_1_into_expression_flags ; 3DF5 БП

; catalog-dryer · first entry from $39E4 with ACC $00
dispatch_to_page_3b:
    DISPATCH $3B              ; 3DF7 ПК
    .byte lo(test_expression_state_two) ; 3DF9 dispatch offset

; observed · Read the control flags before the $10 path
read_flags_and_add_sixteen:
    CALL begin_read_previous_into_flags ; 3DFA ПВ
    CALL translator_add_10    ; 3DFC ПВ
    JMP repeat_bw1_load_1_into_expression_flags ; 3DFE БП

.org $3E00

; Static call candidate. Bank selection and return path need a trace.
add_size_high:
    ADD [size_high]           ; 3E00 +Я ?
    ST A1                     ; 3E02 ↑А ?
    ADD [size_low]            ; 3E03 +Я ?
    ST A2                     ; 3E05 ↑А ?
    ADD A1                    ; 3E06 +А ?
    ST A3                     ; 3E07 ↑А ?
    ADD A2                    ; 3E08 +А ?
    ST A4                     ; 3E09 ↑А ?
    CALL add_register_pairs   ; 3E0A ПВ ?
    CALL add_register_pairs   ; 3E0C ПВ ?
    ADD A3                    ; 3E0E +А ?
    ST A1                     ; 3E0F ↑А ?
    ADD A4                    ; 3E10 +А ?
    ST A2                     ; 3E11 ↑А ?
    CALL add_register_pairs   ; 3E12 ПВ ?
    ADD [size_high]           ; 3E14 +Я ?
    ST A1                     ; 3E16 ↑А ?
    ADD [size_low]            ; 3E17 +Я ?
    ST A2                     ; 3E19 ↑А ?
    CALL add_register_pairs   ; 3E1A ПВ ?
    RET                       ; 3E1C ВВ ?

; Static call candidate. Bank selection and return path need a trace.
include_size_high:
    CALL add_size_high        ; 3E1D ПВ ?
    ADD [pointer_7_high]      ; 3E1F +Я ?
    ST A1                     ; 3E21 ↑А ?
    ADD [pointer_7_low]       ; 3E22 +Я ?
    ST A2                     ; 3E24 ↑А ?
    CALL add_register_pairs   ; 3E25 ПВ ?
    ADD A3                    ; 3E27 +А ?
    ST [pointer_7_high]       ; 3E28 ↑Я ?
    ADD A4                    ; 3E2A +А ?
    ST [pointer_7_low]        ; 3E2B ↑Я ?
    RET                       ; 3E2D ВВ ?

; catalog-dryer · from $3F6F to RET $3E4E · ACC $00 → $00
read_size_high:
    ADD [size_high]           ; 3E2E +Я
    ST A1                     ; 3E30 ↑А
    ADD [size_low]            ; 3E31 +Я
    ST A2                     ; 3E33 ↑А
    ADD A1                    ; 3E34 +А
    ST A3                     ; 3E35 ↑А
    ADD A2                    ; 3E36 +А
    ST A4                     ; 3E37 ↑А
    CALL add_register_pairs   ; 3E38 ПВ
    ADD A3                    ; 3E3A +А
    ST A1                     ; 3E3B ↑А
    ADD A4                    ; 3E3C +А
    ST A2                     ; 3E3D ↑А
    CALL add_register_pairs   ; 3E3E ПВ
    ADD [pointer_7_high]      ; 3E40 +Я
    ST A1                     ; 3E42 ↑А
    ADD [pointer_7_low]       ; 3E43 +Я
    ST A2                     ; 3E45 ↑А
    CALL add_register_pairs   ; 3E46 ПВ
    ADD A3                    ; 3E48 +А
    ST [pointer_7_high]       ; 3E49 ↑Я
    ADD A4                    ; 3E4B +А
    ST [pointer_7_low]        ; 3E4C ↑Я
    RET                       ; 3E4E ВВ

; observed · Read through A0 and write through A1:A2. Advance the destination page on wrap.
; Recorded calls · read before write A0, A1, A2, B4 · changed on return A0, A1, A2, B0, B4
copy_paged_digit_bytes:
    PAGE                      ; 3E4F УСМ
    ADD [A0]                  ; 3E50 +(А)
    ST B0                     ; 3E51 ↑В
    ADD A1                    ; 3E52 +А
    PAGE                      ; 3E53 УСМ
    ADD B0                    ; 3E54 +В
    ST [A2]                   ; 3E55 ↑(А)
    ADD A2                    ; 3E56 +А
    ADDK.ST 1                 ; 3E57 +К↑
    BW2 .add_a1               ; 3E58 УП2

.add_a0:
    ADD A0                    ; 3E5A +А
    SUBK.ST 1                 ; 3E5B −К↑
    ADD B4                    ; 3E5C +В
    SUBK.ST 2                 ; 3E5D −К↑
    ADD B4                    ; 3E5E +В
    SUBK 1                    ; 3E5F −К
    BW2 copy_paged_digit_bytes ; 3E60 УП2
    RET                       ; 3E62 ВВ

.add_a1:
    ADD A1                    ; 3E63 +А
    ADDK.ST 1                 ; 3E64 +К↑
    JMP .add_a0               ; 3E65 БП

; observed · Copy the packed digits and append B1 at $3E83. Compare FORTRAN A at $DC and ALGOL A at $D0 in the 9+3 runs.
; Store packed digits through a destination pair and append B1. The 9+3 runs write 12 00 00 01 in hex.
store_numeric_result:
    ST A2                     ; 3E67 ↑А
    ADD B2                    ; 3E68 +В
    ST B1                     ; 3E69 ↑В
    ADDI $07                  ; 3E6A +С
    JMP .st_a0                ; 3E6C БП
    .byte $F2, $83, $C1, $23, $0F ; 3E6E unclassified

.st_a0:
    ST A0                     ; 3E73 ↑А
    ADD [precision_digits]    ; 3E74 +Я
    ST B4                     ; 3E76 ↑В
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
    ADD B1                    ; 3E82 +В
    ST [A2]                   ; 3E83 ↑(А)
    RET                       ; 3E84 ВВ

; catalog-dryer · from $3264 to RET $3EBD · ACC $74 → $00
save_a2_then_addi_0f:
    ST A2                     ; 3E85 ↑А
    ADDI $0F                  ; 3E86 +С
    JMP save_a0_and_read_precision ; 3E88 БП

; Recorded calls · changed on return A0, A1, A2, B0, B2
save_a2_then_addi_07:
    ST A2                     ; 3E8A ↑А
    ADDI $07                  ; 3E8B +С

save_a0_and_read_precision:
    ST A0                     ; 3E8D ↑А
    ADD [precision_digits]    ; 3E8E +Я
    ST B4                     ; 3E90 ↑В
    PAGE                      ; 3E91 УСМ
    ADD [A2]                  ; 3E92 +(А)
    ST A1                     ; 3E93 ↑А
    ADD A2                    ; 3E94 +А
    ADDK.ST 1                 ; 3E95 +К↑
    ADD [A2]                  ; 3E96 +(А)
    ST A2                     ; 3E97 ↑А

.add_a1:
    ADD A1                    ; 3E98 +А
    PAGE                      ; 3E99 УСМ
    ADD [A2]                  ; 3E9A +(А)
    ST B0                     ; 3E9B ↑В
    PAGE                      ; 3E9C УСМ
    ADD B0                    ; 3E9D +В
    ST [A0]                   ; 3E9E ↑(А)
    ADD A2                    ; 3E9F +А
    ADDK.ST 1                 ; 3EA0 +К↑
    BW2 .increment_a1         ; 3EA1 УП2

.add_a0:
    ADD A0                    ; 3EA3 +А
    SUBK.ST 1                 ; 3EA4 −К↑
    ADD B4                    ; 3EA5 +В
    SUBK.ST 2                 ; 3EA6 −К↑
    ADD B4                    ; 3EA7 +В
    SUBK 1                    ; 3EA8 −К
    BW2 .add_a1               ; 3EA9 УП2
    CALL invoke_fill_digit_group ; 3EAB ПВ
    ADD [A2]                  ; 3EAD +(А)
    ST B0                     ; 3EAE ↑В
    ADD A0                    ; 3EAF +А
    ADDI $08                  ; 3EB0 +С
    BNW1 .add_b0              ; 3EB2 УП0
    ADD B0                    ; 3EB4 +В
    ST B2                     ; 3EB5 ↑В
    RET                       ; 3EB6 ВВ

.increment_a1:
    ADD A1                    ; 3EB7 +А
    ADDK.ST 1                 ; 3EB8 +К↑
    JMP .add_a0               ; 3EB9 БП

.add_b0:
    ADD B0                    ; 3EBB +В
    ST B3                     ; 3EBC ↑В
    RET                       ; 3EBD ВВ

; Recorded calls · read before write B2
load_b2_into_b1:
    ADD B2                    ; 3EBE +В
    ST B1                     ; 3EBF ↑В
    ADDI $07                  ; 3EC0 +С
    JMP resume_st_a0          ; 3EC2 БП

; catalog-dryer · from $3F41 to RET $3EDD · ACC $00 → $00
load_b3_into_b1:
    ADD B3                    ; 3EC4 +В
    ST B1                     ; 3EC5 ↑В
    ADDI $0F                  ; 3EC6 +С

resume_st_a0:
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

; Static candidate | reads $5B,$6C,$6D | writes $18,$19,$1A,$24
; Static call candidate. Bank selection and return path need a trace.
read_previous_byte_into_b2:
    CALL read_previous_byte   ; 3EDE ПВ ?
    ST B2                     ; 3EE0 ↑В ?
    ADDI $05                  ; 3EE1 +С ?
    JMP translator_st_a0      ; 3EE3 БП ?

; catalog-product · from $39FD to RET $3F23 · ACC $00 → $00
read_previous_byte_into_b3:
    CALL read_previous_byte   ; 3EE5 ПВ
    ST B3                     ; 3EE7 ↑В
    ADDI $0D                  ; 3EE8 +С
    JMP translator_st_a0      ; 3EEA БП
    .byte $01, $95, $25, $5F, $23, $95 ; 3EEC unclassified

translator_st_a0:
    ST A0                     ; 3EF2 ↑А
    ADD [precision_digits]    ; 3EF3 +Я
    ST B4                     ; 3EF5 ↑В
    ADD [pointer_3_high]      ; 3EF6 +Я
    ST A1                     ; 3EF8 ↑А
    ADD [pointer_3_low]       ; 3EF9 +Я
    ST A2                     ; 3EFB ↑А
    DISPATCH $05              ; 3EFC ПК
    .byte lo(load_a0_into_b0) ; 3EFE dispatch offset
    .byte $38                 ; 3EFF unclassified

.org $3F00

; catalog-dryer · first entry from $05A6 with ACC $00
compare_b4_with_06:
    ADD B4                    ; 3F00 +В
    XORI $06                  ; 3F01 ДС
    BW1 .add_b0               ; 3F03 УП1
    SUBK 3                    ; 3F05 −К ?

.add_b0:
    ADD B0                    ; 3F06 +В
    ST A0                     ; 3F07 ↑А

.add_a2:
    ADD A2                    ; 3F08 +А
    SUBK.ST 1                 ; 3F09 −К↑
    BW2 .add_a1               ; 3F0A УП2
    ADD A1                    ; 3F0C +А ?
    SUBK.ST 1                 ; 3F0D −К↑ ?

.add_a1:
    ADD A1                    ; 3F0E +А
    PAGE                      ; 3F0F УСМ
    ADD [A2]                  ; 3F10 +(А)
    ST B0                     ; 3F11 ↑В
    PAGE                      ; 3F12 УСМ
    ADD B0                    ; 3F13 +В
    ST [A0]                   ; 3F14 ↑(А)
    ADD A0                    ; 3F15 +А
    ADDK.ST 1                 ; 3F16 +К↑
    ADD B4                    ; 3F17 +В
    SUBK.ST 2                 ; 3F18 −К↑
    ADD B4                    ; 3F19 +В
    SUBK 1                    ; 3F1A −К
    BW2 .add_a2               ; 3F1B УП2
    ADD A1                    ; 3F1D +А
    ST [pointer_3_high]       ; 3F1E ↑Я
    ADD A2                    ; 3F20 +А
    ST [pointer_3_low]        ; 3F21 ↑Я
    RET                       ; 3F23 ВВ
    .byte $8F, $20, $DA, $2C, $39, $30, $36, $DA ; 3F24 unclassified
    .byte $19, $FB, $14, $C0, $00, $B2, $19, $F5 ; 3F2C unclassified
    .byte $31, $09, $7F, $1E, $BE, $30, $39, $50 ; 3F34 unclassified

; catalog-dryer · first entry from $3CC5 with ACC $00
begin_copy_pointer_three_to_eight:
    CALL copy_pointer_three_to_eight ; 3F3C ПВ
    BANK                      ; 3F3E УСП
    CALL initialize_long_digits ; 3F3F ПВ
    CALL load_b3_into_b1      ; 3F41 ПВ
    CALL load_b2_into_b1      ; 3F43 ПВ
    ADD [expression_state]    ; 3F45 +Я
    SUBK 1                    ; 3F47 −К
    BW2 resume_dispatch_page_39 ; 3F48 УП2
    DISPATCH $3C              ; 3F4A ПК
    .byte lo(fetch_pair_66_into_control_flags) ; 3F4C dispatch offset

; catalog-dryer · first entry from $3CC5 with ACC $00
; Dispatch $3CC5 index $00
pop_stack_pointer:
    CALL execution_fetch_pair_66 ; 3F4D ПВ
    ADDI $74                  ; 3F4F +С
    CALL pop_pair             ; 3F51 ПВ
    CALL pop_pair_with_72     ; 3F53 ПВ
    ST [expression_flag_b]    ; 3F55 ↑Я
    ADD [expression_mode]     ; 3F57 +Я
    XORI $00                  ; 3F59 ДС
    BW1 .invoke_compare_b2_with_40 ; 3F5B УП1
    CALL mask_control_flags_with_0f ; 3F5D ПВ

.invoke_compare_b2_with_40:
    CALL invoke_compare_b2_with_40 ; 3F5F ПВ
    BW1 .st_size_high         ; 3F61 УП1
    CALL decode_dimension     ; 3F63 ПВ
    CALL test_control_bit_six ; 3F65 ПВ
    BNW1 .call                ; 3F67 УП0
    ADD [precision_digits]    ; 3F69 +Я
    XORI $06                  ; 3F6B ДС
    BNW1 .call                ; 3F6D УП0
    CALL read_size_high       ; 3F6F ПВ
    JMP .st_size_high         ; 3F71 БП

.call:
    CALL include_size_high    ; 3F73 ПВ ?

.st_size_high:
    ST [size_high]            ; 3F75 ↑Я
    ST [size_low]             ; 3F77 ↑Я

resume_dispatch_page_39:
    DISPATCH $39              ; 3F79 ПК
    .byte lo(dispatch_expression_selector) ; 3F7B dispatch offset

; Recorded calls · read before write B2 · changed on return A0, A1, A2, B0, B1
test_control_bit_five_and_test_w1:
    CALL test_control_bit_five ; 3F7C ПВ
    BW1 .call                 ; 3F7E УП1
    ADD [expression_flags]    ; 3F80 +Я ?
    ST B0                     ; 3F82 ↑В ?
    ADDI $74                  ; 3F83 +С ?
    CALL write_pointed_byte   ; 3F85 ПВ ?
    RET                       ; 3F87 ВВ ?

.call:
    CALL test_control_bit_four_and_test_w1 ; 3F88 ПВ
    ST [expression_flags]     ; 3F8A ↑Я
    ADDI $74                  ; 3F8C +С
    CALL store_numeric_result ; 3F8E ПВ
    RET                       ; 3F90 ВВ

; catalog-product · from $3F88 to RET $3FA9 · ACC $00 → $00
test_control_bit_four_and_test_w1:
    CALL test_control_bit_four ; 3F91 ПВ
    BNW1 .done                ; 3F93 УП0
    ADD [expression_bit_four] ; 3F95 +Я
    XORI $00                  ; 3F97 ДС
    BW1 .done                 ; 3F99 УП1
    ST [expression_bit_four]  ; 3F9B ↑Я
    ADD [expression_mode]     ; 3F9D +Я
    SUBK 1                    ; 3F9F −К
    BW2 .call                 ; 3FA0 УП2
    BANK                      ; 3FA2 УСП ?
    CALL arithmetic_add_1     ; 3FA3 ПВ ?
    RET                       ; 3FA5 ВВ ?

.call:
    BANK                      ; 3FA6 УСП
    CALL set_division_selector ; 3FA7 ПВ

.done:
    RET                       ; 3FA9 ВВ

; Static call candidate. Bank selection and return path need a trace.
compare_ba_with_1:
    ADD BA                    ; 3FAA +В ?
    SUBK 1                    ; 3FAB −К ?
    BNW1 .done                ; 3FAC УП0 ?
    CALL execution_add_control_flags ; 3FAE ПВ ?

.done:
    RET                       ; 3FB0 ВВ ?

; inferred · Check the output mode then copy pointer three into pointer eight
check_mode_and_copy_pointer:
    CALL emit_percent_in_mode_two ; 3FB1 ПВ ?
    CALL copy_pointer_three_to_eight ; 3FB3 ПВ ?
    ADD [expression_flags]    ; 3FB5 +Я ?
    ST A4                     ; 3FB7 ↑А ?
    CALL select_by_control_bit_five ; 3FB8 ПВ ?
    RET                       ; 3FBA ВВ ?

; Recorded calls · changed on return A0, A7, B0
translator_add_8a:
    ADDI $8A                  ; 3FBB +С
    CALL append_byte_at_pointer_nine ; 3FBD ПВ
    RET                       ; 3FBF ВВ

; catalog-dryer · from $3D41 to RET $3FC4 · ACC $00 → $00
begin_precision_test:
    CALL test_six_digit_precision ; 3FC0 ПВ
    CALL decrement_pointer_with_7f ; 3FC2 ПВ
    RET                       ; 3FC4 ВВ

; Recorded calls · read before write B2
copy_pointer_with_e3:
    ADDI $E3                  ; 3FC5 +С
    CALL copy_pointer         ; 3FC7 ПВ

.addi_39:
    ADDI $39                  ; 3FC9 +С
    CALL compare_pointer_order ; 3FCB ПВ
    BW1 .expressions_subtract_1 ; 3FCD УП1
    RET                       ; 3FCF ВВ

.expressions_subtract_1:
    CALL expressions_subtract_1 ; 3FD0 ПВ
    ADD [precision_digits]    ; 3FD2 +Я
    XORI $06                  ; 3FD4 ДС
    BNW1 .addi_39             ; 3FD6 УП0
    ADDI $33                  ; 3FD8 +С
    CALL add_low_digit        ; 3FDA ПВ
    JMP .addi_39              ; 3FDC БП
    .byte $23, $10            ; 3FDE unclassified

; catalog-boiler · from $3D9B to RET $3FE8 · ACC $00 → $00
translator_add_10:
    ADDI $10                  ; 3FE0 +С

; catalog-dryer · from $3DF3 to RET $3FE8 · ACC $00 → $FF
check_digit_bound_with_40:
    ADDI $40                  ; 3FE2 +С
    BANK                      ; 3FE4 УСП
    CALL check_digit_bound    ; 3FE5 ПВ
    SUB B4                    ; 3FE7 −В
    RET                       ; 3FE8 ВВ

; catalog-product · from $3D56 to RET $3FF0 · ACC $00 → $00
set_runtime_mode_high:
    ADDI $82                  ; 3FE9 +С

; catalog-sum · from $3D7F to RET $3FF0 · ACC $00 → $00
save_runtime_mode_then_addk_4:
    ST [runtime_mode]         ; 3FEB ↑Я
    ADDK 4                    ; 3FED +К
    ST [interpreter_state]    ; 3FEE ↑Я
    RET                       ; 3FF0 ВВ

; Recorded calls · changed on return A0
test_pair_zero_with_7e:
    ADDI $7E                  ; 3FF1 +С
    CALL test_pair_zero       ; 3FF3 ПВ
    BW1 finish_decrement_pointer_with_7f ; 3FF5 УП1

; catalog-dryer · from $3B2D to RET $3FFB · ACC $00 → $00
decrement_pointer_with_7f:
    ADDI $7F                  ; 3FF7 +С
    CALL decrement_pointer    ; 3FF9 ПВ

finish_decrement_pointer_with_7f:
    RET                       ; 3FFB ВВ

; catalog-product · from $36BD to RET $3FFF · ACC $00 → $00
fetch_interpreter_state:
    BANK                      ; 3FFC УСП
    CALL load_interpreter_state ; 3FFD ПВ
    RET                       ; 3FFF ВВ
