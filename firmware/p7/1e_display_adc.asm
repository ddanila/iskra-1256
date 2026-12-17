; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Digit display, program cursor setup and device access
; =====================================================

.org $1E00

; Recorded calls · changed on return A1, A2, A5, B2
begin_leading_digit_test:
    ADDK 1                    ; 1E00 +К
    ST [leading_digit_flag]   ; 1E01 ↑Я
    SUB.L A4                  ; 1E03 −МА
    BW2 .st_saved_editor_a1   ; 1E04 УП2
    ADD.L A4                  ; 1E06 +МА ?
    CALL add_30_into_a5       ; 1E07 ПВ ?
    JMP .sub_h_a2             ; 1E09 БП ?

.st_saved_editor_a1:
    ST [leading_digit_flag]   ; 1E0B ↑Я

.sub_h_a2:
    SUB.H A2                  ; 1E0D −СА
    BW2 .add_saved_editor_a1  ; 1E0E УП2
    ADDK 1                    ; 1E10 +К
    ST [leading_digit_flag]   ; 1E11 ↑Я

.add_h_a2:
    ADD.H A2                  ; 1E13 +СА
    CALL add_30_into_a5       ; 1E14 ПВ
    JMP .sub_l_a2             ; 1E16 БП

.add_saved_editor_a1:
    ADD [leading_digit_flag]  ; 1E18 +Я
    SUBK 1                    ; 1E1A −К
    BW2 .add_h_a2             ; 1E1B УП2

.sub_l_a2:
    SUB.L A2                  ; 1E1D −МА
    BW2 .test_leading_digit   ; 1E1E УП2
    ADDK 1                    ; 1E20 +К
    ST [leading_digit_flag]   ; 1E21 ↑Я

.add_l_a2:
    ADD.L A2                  ; 1E23 +МА
    CALL add_30_into_a5       ; 1E24 ПВ
    JMP .sub_h_a0             ; 1E26 БП

.test_leading_digit:
    ADD [leading_digit_flag]  ; 1E28 +Я
    SUBK 1                    ; 1E2A −К
    BW2 .add_l_a2             ; 1E2B УП2

.sub_h_a0:
    SUB.H A0                  ; 1E2D −СА
    BW2 .add                  ; 1E2E УП2

.add_h_a0:
    ADD.H A0                  ; 1E30 +СА
    CALL add_30_into_a5       ; 1E31 ПВ
    JMP .add_l_a0             ; 1E33 БП

.add:
    ADD [leading_digit_flag]  ; 1E35 +Я
    SUBK 1                    ; 1E37 −К
    BW2 .add_h_a0             ; 1E38 УП2

.add_l_a0:
    ADD.L A0                  ; 1E3A +МА
    CALL add_30_into_a5       ; 1E3B ПВ
    RET                       ; 1E3D ВВ

; observed · Add fifteen before selecting output
output_with_bias_fifteen:
    ADDK 1                    ; 1E3E +К

; observed · Add fourteen before selecting output
output_with_bias_fourteen:
    ADDK 1                    ; 1E3F +К

; observed · Add thirteen to ACC and send the code via A5
; Recorded calls · changed on return A5
output_carriage_return:
    ADDK 1                    ; 1E40 +К

; observed · Add twelve before selecting output
output_with_bias_twelve:
    ADDK 2                    ; 1E41 +К

; observed · Add ten to ACC and send the code via A5
; Recorded calls · changed on return A5
output_line_feed:
    ADDK 1                    ; 1E42 +К

; observed · Add nine before selecting output
; Recorded calls · changed on return A2, A3, A5
output_with_bias_nine:
    ADDK 1                    ; 1E43 +К

; observed · Add eight before selecting output
output_with_bias_eight:
    ADDK 1                    ; 1E44 +К
    ADDK 4                    ; 1E45 +К

; observed · Add three before selecting output
; Recorded calls · changed on return A5
output_with_bias_three:
    ADDK 2                    ; 1E46 +К
    ADDK 1                    ; 1E47 +К
    ST A5                     ; 1E48 ↑А

; observed · Read output selector $7F and call $11AA
; Recorded calls · read before write A5 · changed on return A2, A3
choose_output:
    ST A2                     ; 1E49 ↑А
    ADD [output_device]       ; 1E4A +Я
    CALL select_io_device     ; 1E4C ПВ
    JMP wait_output_ready     ; 1E4E БП

; observed · Read the preceding byte and put its value minus one in A2
fetch_previous_minus_one:
    CALL previous_program_byte ; 1E50 ПВ
    ADD A5                    ; 1E52 +А
    SUBK 1                    ; 1E53 −К
    ST A2                     ; 1E54 ↑А
    RET                       ; 1E55 ВВ
    .byte $3F                 ; 1E56 unclassified

; observed · Poll command 4 before character transfer
wait_output_ready:
    ADDK 4                    ; 1E57 +К
    IO                        ; 1E58 Вызов
    ST A2                     ; 1E59 ↑А
    BNW1 reject_display_failure ; 1E5A УП0
    ADD.L A2                  ; 1E5C +МА
    XORI $01                  ; 1E5D ДС
    BW1 wait_output_ready     ; 1E5F УП1
    ADD.L A2                  ; 1E61 +МА
    XORI $02                  ; 1E62 ДС
    BNW1 reject_display_failure ; 1E64 УП0
    ADD A5                    ; 1E66 +А
    XCHG                      ; 1E67 Обмен
    ST A2                     ; 1E68 ↑А
    ADDI write_character      ; 1E69 +С

; observed · Device 5 command 9
crt_write:
    IO                        ; 1E6B Вызов
    ST A2                     ; 1E6C ↑А
    BNW1 reject_display_failure ; 1E6D УП0
    ADD.L A2                  ; 1E6F +МА
    XORI $01                  ; 1E70 ДС
    BW1 .done                 ; 1E72 УП1
    ADD.L A2                  ; 1E74 +МА
    XORI $02                  ; 1E75 ДС
    BNW1 reject_display_failure ; 1E77 УП0

.done:
    RET                       ; 1E79 ВВ

increment_a0:
    ADD A0                    ; 1E7A +А
    ADDK.ST 1                 ; 1E7B +К↑

; Recorded calls · read before write A0 · changed on return A0
test_via_a0_w1:
    SUB [A0]                  ; 1E7C −(А)
    BNW1 .addk_1              ; 1E7D УП0
    BW2 increment_a0          ; 1E7F УП2
    ADDI $06                  ; 1E81 +С

.addk_1:
    ADDK 1                    ; 1E83 +К

.addi_99:
    ADDI $99                  ; 1E84 +С
    SUB [A0]                  ; 1E86 −(А)
    ST [A0]                   ; 1E87 ↑(А)
    ADD A0                    ; 1E88 +А
    ADDK.ST 1                 ; 1E89 +К↑
    ADD A0                    ; 1E8A +А
    ANDI $07                  ; 1E8B ∧
    BNW1 .addi_99             ; 1E8D УП0
    RET                       ; 1E8F ВВ

; observed · Restore the reconstructed program start before setting BD:A7 and the line counter
; Calls reconstructed code at $23E3. Continues at $1E93 with ACC zero in these runs.
initialize_program_cursor:
    BANK                      ; 1E90 УСП
    CALL restore_program_start ; 1E91 ПВ

; observed · Set A7 from ACC and BD from ram_limit, then zero the line number
; A7 ← ACC, BD ← RAM[$50]. ST clears ACC before set_line_number.
set_cursor_at_ram_limit:
    ST cursor_offset          ; 1E93 ↑А
    ADD [ram_limit]           ; 1E94 +Я
    ST cursor_page            ; 1E96 ↑В
    CALL set_line_number      ; 1E97 ПВ
    RET                       ; 1E99 ВВ

; catalog-bega · first entry from $1EE2 with ACC $00
test_b4_w1:
    SUB B4                    ; 1E9A −В
    BNW1 compare_be_with_31   ; 1E9B УП0
    CALL load_b7_into_a1      ; 1E9D ПВ
    CALL copy_b3_and_reset_index ; 1E9F ПВ

compare_be_with_31:
    ADD BE                    ; 1EA1 +В
    XORI $31                  ; 1EA2 ДС
    BW1 repeat_st_a4          ; 1EA4 УП1
    ADD BE                    ; 1EA6 +В
    XORI $C2                  ; 1EA7 ДС
    BNW1 add_be               ; 1EA9 УП0

repeat_st_a4:
    ST A4                     ; 1EAB ↑А

repeat_addi_c0:
    ADDI $C0                  ; 1EAC +С
    JMP st_bf                 ; 1EAE БП

add_be:
    ADD BE                    ; 1EB0 +В
    ANDI high_nibble_mask     ; 1EB1 ∧
    ST A4                     ; 1EB3 ↑А
    ADDI $08                  ; 1EB4 +С

st_bf:
    ST BF                     ; 1EB6 ↑В
    ST BE                     ; 1EB7 ↑В
    CALL read_program_byte_at_cursor ; 1EB8 ПВ
    ADD.H A5                  ; 1EBA +СА
    XORI $01                  ; 1EBB ДС
    BW1 test_expression_cell_then_test_a4_w2 ; 1EBD УП1
    SUB.H A5                  ; 1EBF −СА
    BW1 check_a4_for_missing_target ; 1EC0 УП1
    CALL editor_add_low_a5    ; 1EC2 ПВ
    CALL load_b4_into_a5      ; 1EC4 ПВ

; catalog-life · first entry from $15D1 with ACC $00
test_a5_high_against_0a:
    ADD.H A5                  ; 1EC6 +СА
    XORI $0A                  ; 1EC7 ДС
    BNW1 compare_be_with_31   ; 1EC9 УП0

; catalog-life · first entry from $1EC9 with ACC $00
compare_statement_flag:
    ST [statement_flag]       ; 1ECB ↑Я
    SUB B4                    ; 1ECD −В
    BNW1 .add_one_to_input_mode ; 1ECE УП0
    CALL editor_subtract_1    ; 1ED0 ПВ
    SUBK 1                    ; 1ED2 −К
    ADD [target_flag]         ; 1ED3 +Я
    BW2 stop_on_missing_target ; 1ED5 УП2

.add_one_to_input_mode:
    CALL add_one_to_input_mode ; 1ED7 ПВ

; catalog-life · first entry from $15ED with ACC $00
copy_a5_low_to_a4_high:
    ADD.L A5                  ; 1ED9 +МА
    ST.H A4                   ; 1EDA ↑СА
    CALL fetch_statement_byte ; 1EDB ПВ

; catalog-bega · first entry from $15EF with ACC $00
display_adc_add_be:
    ADD BE                    ; 1EDD +В
    ADDI $70                  ; 1EDE +С
    ADDI $50                  ; 1EE0 +С
    BW2 test_b4_w1            ; 1EE2 УП2
    ADD A4                    ; 1EE4 +А
    SUBK.ST 1                 ; 1EE5 −К↑
    ADD BE                    ; 1EE6 +В
    XORI $C2                  ; 1EE7 ДС
    BNW1 resume_test_a4_low   ; 1EE9 УП0
    SUB B4                    ; 1EEB −В
    BW2 repeat_addi_c0        ; 1EEC УП2
    ADD [operand_page]        ; 1EEE +Я
    PAGE                      ; 1EF0 УСМ
    ADD A4                    ; 1EF1 +А
    ST [A0]                   ; 1EF2 ↑(А)
    JMP repeat_st_a4          ; 1EF3 БП

reject_display_failure:
    CALL report_display_failure ; 1EF5 ПВ ?

test_expression_cell_then_test_a4_w2:
    CALL test_expression_cell ; 1EF7 ПВ

check_a4_for_missing_target:
    CALL test_a4_w2           ; 1EF9 ПВ

stop_on_missing_target:
    CALL report_missing_target ; 1EFB ПВ

resume_test_a4_low:
    CALL test_a4_low          ; 1EFD ПВ ?
    .byte $00                 ; 1EFF unclassified

.org $1F00

; Recorded calls · read before write A1 · changed on return B5
test_digit_mode_three:
    ADD [digit_mode]          ; 1F00 +Я
    SUBK 3                    ; 1F02 −К
    BW2 fail_byte_operand_range ; 1F03 УП2
    ADD [digit_mode]          ; 1F05 +Я
    SUBK 1                    ; 1F07 −К
    BNW1 .add_a1              ; 1F08 УП0
    ADD [digit_mode]          ; 1F0A +Я
    SUBK 2                    ; 1F0C −К
    BNW1 .addi_64             ; 1F0D УП0
    ADDI $64                  ; 1F0F +С

.addi_64:
    ADDI $64                  ; 1F11 +С

.add_a1:
    ADD A1                    ; 1F13 +А
    ST B5                     ; 1F14 ↑В
    BW2 fail_byte_operand_range ; 1F15 УП2
    RET                       ; 1F17 ВВ

; observed · Select an IO path with the low nibble of A5
dispatch_device_operation:
    ADD.L A5                  ; 1F18 +МА
    DISPATCH $1F              ; 1F19 ПК
    .byte lo(read_input_count) ; 1F1B dispatch offset
    .byte lo(fetch_reverse_digit_index) ; 1F1C dispatch offset
    .byte lo(invoke_fetch_and_switch_bank) ; 1F1D dispatch offset
    .byte lo(invoke_begin_read_count) ; 1F1E dispatch offset
    .byte $5A                 ; 1F1F unclassified
    .byte lo(prepare_expression_operand) ; 1F20 dispatch offset
    .byte $43                 ; 1F21 unclassified
    .byte lo(send_device_byte) ; 1F22 dispatch offset
    .byte lo(receive_device_byte) ; 1F23 dispatch offset
    .byte $18, $18            ; 1F24 unclassified

; observed · Select $F3 and send the byte from $F2 with command $F1
send_device_byte:
    ADD [io_device]           ; 1F26 +Я
    CALL select_io_device     ; 1F28 ПВ
    ADD [io_data]             ; 1F2A +Я
    XCHG                      ; 1F2C Обмен
    ST A0                     ; 1F2D ↑А
    ADD [io_command]          ; 1F2E +Я
    IO                        ; 1F30 Вызов
    ST [io_status]            ; 1F31 ↑Я
    CALL add_three_to_input_mode ; 1F33 ПВ

; observed · Select $F3 and receive a byte into $F2
receive_device_byte:
    ADD [io_device]           ; 1F35 +Я
    CALL select_io_device     ; 1F37 ПВ
    ADD [io_command]          ; 1F39 +Я
    IO                        ; 1F3B Вызов
    ST [io_status]            ; 1F3C ↑Я
    XCHG                      ; 1F3E Обмен
    ST [io_data]              ; 1F3F ↑Я
    CALL add_three_to_input_mode ; 1F41 ПВ
    CALL previous_program_byte ; 1F43 ПВ ?
    ADD A5                    ; 1F45 +А ?
    CALL select_io_device     ; 1F46 ПВ ?
    CALL previous_program_byte ; 1F48 ПВ ?
    ADDI $0A                  ; 1F4A +С ?
    ST.H A5                   ; 1F4C ↑СА ?
    ADDK 4                    ; 1F4D +К ?
    ST B4                     ; 1F4E ↑В ?
    ADD B4                    ; 1F4F +В ?
    IO                        ; 1F50 Вызов ?
    XORI $02                  ; 1F51 ДС ?
    BNW1 resume_test_a3_high_against_01 ; 1F53 УП0 ?
    XCHG                      ; 1F55 Обмен ?
    ST [io_data]              ; 1F56 ↑Я ?
    CALL add_one_to_input_mode ; 1F58 ПВ ?
    ADD [$43]                 ; 1F5A +Я ?
    CALL select_io_device     ; 1F5C ПВ ?

.addk_4:
    ADDK 4                    ; 1F5E +К ?
    IO                        ; 1F5F Вызов ?
    ST A2                     ; 1F60 ↑А ?
    ADD.L A2                  ; 1F61 +МА ?
    XORI $02                  ; 1F62 ДС ?
    BW1 .begin_previous_program_byte ; 1F64 УП1 ?
    ADD.L A2                  ; 1F66 +МА ?
    XORI $01                  ; 1F67 ДС ?
    BW1 .addk_4               ; 1F69 УП1 ?
    CALL report_device_failure ; 1F6B ПВ ?

.begin_previous_program_byte:
    CALL previous_program_byte ; 1F6D ПВ ?
    ADD.L A5                  ; 1F6F +МА ?
    DISPATCH $1F              ; 1F70 ПК ?
    .byte $76, $76, $75, $6C, $23, $0E, $27, $F0 ; 1F72 unclassified
    .byte $23, $0B, $29, $F0, $2C, $FA, $90, $20 ; 1F7A unclassified
    .byte $01, $2D, $8A, $90, $20, $02, $2C, $6B ; 1F82 unclassified
    .byte $C4, $18, $0F       ; 1F8A unclassified

; catalog-factory-07 · first entry from $1F19 with ACC $00
; Dispatch $1F19 index $01
fetch_reverse_digit_index:
    CALL previous_program_byte ; 1F8D ПВ
    CALL read_reverse_digit_index ; 1F8F ПВ
    ADD A1                    ; 1F91 +А
    ST [saved_input_offset]   ; 1F92 ↑Я
    CALL previous_program_byte ; 1F94 ПВ
    ADD A5                    ; 1F96 +А
    ST [saved_input_byte]     ; 1F97 ↑Я
    CALL add_three_to_input_mode ; 1F99 ПВ
    CALL load_cursor_from_ba_bc ; 1F9B ПВ ?

; catalog-survey1 · first entry from $1DED with ACC $00
begin_previous_program_byte:
    CALL previous_program_byte ; 1F9D ПВ
    ADD A5                    ; 1F9F +А
    ST [saved_input_a5]       ; 1FA0 ↑Я
    CALL save_editor_position ; 1FA2 ПВ
    ADD [input_default]       ; 1FA4 +Я
    ST [expression_cell]      ; 1FA6 ↑Я
    ADD [expression_cell]     ; 1FA8 +Я
    XORI $01                  ; 1FAA ДС
    BNW1 .addi_ee             ; 1FAC УП0
    CALL question_prompt      ; 1FAE ПВ

.addi_ee:
    ADDI $EE                  ; 1FB0 +С
    CALL add_1_into_editor_origin ; 1FB2 ПВ

.add_b2:
    ADD B2                    ; 1FB4 +В
    ST A1                     ; 1FB5 ↑А
    ADD B2                    ; 1FB6 +В
    ST [$79]                  ; 1FB7 ↑Я
    ST B2                     ; 1FB9 ↑В
    CALL process_editor_byte_with_a1 ; 1FBA ПВ
    ADD [saved_input_a5]      ; 1FBC +Я
    ST A2                     ; 1FBE ↑А
    CALL emit_indexed_token   ; 1FBF ПВ
    CALL load_1f_into_a5      ; 1FC1 ПВ
    ADD BC                    ; 1FC3 +В
    ST [saved_bc]             ; 1FC4 ↑Я
    ADD BA                    ; 1FC6 +В
    ST [saved_ba]             ; 1FC7 ↑Я
    ADD B6                    ; 1FC9 +В
    ST [saved_statement_b6]   ; 1FCA ↑Я
    ADD B0                    ; 1FCC +В
    ST [workspace_offset]     ; 1FCD ↑Я
    ADDI $E4                  ; 1FCF +С
    ST BC                     ; 1FD1 ↑В
    ADDK 1                    ; 1FD2 +К
    CALL store_ba_and_clear_b6 ; 1FD3 ПВ
    BANK                      ; 1FD5 УСП
    CALL load_1_into_b0       ; 1FD6 ПВ
    ST.L A3                   ; 1FD8 ↑МА
    BANK                      ; 1FD9 УСП
    CALL edit_continue        ; 1FDA ПВ
    CALL restore_a3_digit     ; 1FDC ПВ ?
    ADD [input_default]       ; 1FDE +Я ?
    XORI $01                  ; 1FE0 ДС ?
    BNW1 test_a3_w1_then_power_on ; 1FE2 УП0 ?
    ADD [$79]                 ; 1FE4 +Я ?
    ST B2                     ; 1FE6 ↑В ?
    CALL begin_load_b0_into_saved_start ; 1FE7 ПВ ?
    JMP .add_b2               ; 1FE9 БП ?

fail_byte_operand_range:
    CALL report_byte_operand_range ; 1FEB ПВ ?

; catalog-manual-find · first entry from $1F19 with ACC $00
; Dispatch $1F19 index $00
read_input_count:
    CALL input_previous_program_byte ; 1FED ПВ

; catalog-manual-pack · first entry from $1F19 with ACC $00
invoke_begin_read_count:
    BANK                      ; 1FEF УСП
    CALL begin_read_count     ; 1FF0 ПВ

; catalog-adc · first entry from $1F19 with ACC $00
invoke_fetch_and_switch_bank:
    BANK                      ; 1FF2 УСП
    CALL fetch_and_switch_bank ; 1FF3 ПВ

; catalog-manual-shift · first entry from $1F19 with ACC $00
; Dispatch $1F19 index $05
prepare_expression_operand:
    BANK                      ; 1FF5 УСП
    CALL reset_expression_default ; 1FF6 ПВ

resume_test_a3_high_against_01:
    CALL test_a3_high_against_01 ; 1FF8 ПВ ?
    CALL report_device_missing ; 1FFA ПВ ?

test_a3_w1_then_power_on:
    CALL test_a3_w1           ; 1FFC ПВ ?
    CALL power_on             ; 1FFE ПВ ?
