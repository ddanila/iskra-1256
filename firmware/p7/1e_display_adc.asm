; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Digit display, program cursor setup and device access
; =====================================================

; Focus · Display conversion · Check the leading digit before applying output bias.
.org $1E00

; Convert the five packed decimal places to editor characters.
; Input A4.L, A2 and A0 hold the digits from most to least significant.
; The flag suppresses leading zeros. Internal zeroes and units are always emitted.
; ЛИСТ prints 2912 with an empty program and 2908 after storing 9+3=>А00.
emit_packed_decimal:
    ADDK 1                    ; 1E00 +К
    ST [leading_digit_flag]   ; 1E01 ↑Я
    SUB.L ten_thousands       ; 1E03 −МА
    BW2 .suppress_leading_zero ; 1E04 УП2
    ADD.L ten_thousands       ; 1E06 +МА ?
    CALL encode_decimal_digit ; 1E07 ПВ ?
    JMP .check_thousands      ; 1E09 БП ?

.suppress_leading_zero:
    ST [leading_digit_flag]   ; 1E0B ↑Я

.check_thousands:
    SUB.H thousands_hundreds  ; 1E0D −СА
    BW2 .check_zero_thousands ; 1E0E УП2
    ADDK 1                    ; 1E10 +К
    ST [leading_digit_flag]   ; 1E11 ↑Я

.emit_thousands:
    ADD.H thousands_hundreds  ; 1E13 +СА
    CALL encode_decimal_digit ; 1E14 ПВ
    JMP .check_hundreds       ; 1E16 БП

.check_zero_thousands:
    ADD [leading_digit_flag]  ; 1E18 +Я
    SUBK 1                    ; 1E1A −К
    BW2 .emit_thousands       ; 1E1B УП2

.check_hundreds:
    SUB.L thousands_hundreds  ; 1E1D −МА
    BW2 .check_zero_hundreds  ; 1E1E УП2
    ADDK 1                    ; 1E20 +К
    ST [leading_digit_flag]   ; 1E21 ↑Я

.emit_hundreds:
    ADD.L thousands_hundreds  ; 1E23 +МА
    CALL encode_decimal_digit ; 1E24 ПВ
    JMP .check_tens           ; 1E26 БП

.check_zero_hundreds:
    ADD [leading_digit_flag]  ; 1E28 +Я
    SUBK 1                    ; 1E2A −К
    BW2 .emit_hundreds        ; 1E2B УП2

.check_tens:
    SUB.H tens_units          ; 1E2D −СА
    BW2 .check_zero_tens      ; 1E2E УП2

.emit_tens:
    ADD.H tens_units          ; 1E30 +СА
    CALL encode_decimal_digit ; 1E31 ПВ
    JMP .emit_units           ; 1E33 БП

.check_zero_tens:
    ADD [leading_digit_flag]  ; 1E35 +Я
    SUBK 1                    ; 1E37 −К
    BW2 .emit_tens            ; 1E38 УП2

.emit_units:
    ADD.L tens_units          ; 1E3A +МА
    CALL encode_decimal_digit ; 1E3B ПВ
    RET                       ; 1E3D ВВ

; observed · Add fifteen before selecting output
output_with_bias_fifteen:
    ADDK 1                    ; 1E3E +К

; observed · Add fourteen before selecting output
output_with_bias_fourteen:
    ADDK 1                    ; 1E3F +К

; observed · Add thirteen to ACC and send the code via A5
output_carriage_return:
    ADDK 1                    ; 1E40 +К

; observed · Add twelve before selecting output
output_with_bias_twelve:
    ADDK 2                    ; 1E41 +К

; observed · Add ten to ACC and send the code via A5
output_line_feed:
    ADDK 1                    ; 1E42 +К

; observed · Add nine before selecting output
output_with_bias_nine:
    ADDK 1                    ; 1E43 +К

; observed · Add eight before selecting output
output_with_bias_eight:
    ADDK 1                    ; 1E44 +К
    ADDK 4                    ; 1E45 +К

; observed · Add three before selecting output
output_with_bias_three:
    ADDK 2                    ; 1E46 +К
    ADDK 1                    ; 1E47 +К
    ST A5                     ; 1E48 ↑А

; observed · Read output selector $7F and call $11AA
; Contract · Save ACC in A2, select the console at $7F with command zero and continue with A5 unchanged. Device five normally carries the prompt. СЕЛЕКТ(16,12,100) moves the prompt to twelve while program output can still go to five.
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

.scope
.reg console_reply, A2
.reg console_character, A5
; observed · Poll command 4 before character transfer
; Contract · With ACC zero, poll the selected console. Save the reply in A2 and loop on low digit one. Only two lets A5 pass to OUT. Silence or any other digit calls the error 42 ladder at $1EF5.
wait_output_ready:
    ADDK query_ready          ; 1E57 +К
    IO                        ; 1E58 Вызов
    ST console_reply          ; 1E59 ↑А
    BNW1 reject_display_failure ; 1E5A УП0
    ADD.L console_reply       ; 1E5C +МА
    XORI $01                  ; 1E5D ДС
    BW1 wait_output_ready     ; 1E5F УП1
    ADD.L console_reply       ; 1E61 +МА
    XORI $02                  ; 1E62 ДС
    BNW1 reject_display_failure ; 1E64 УП0
    ADD console_character     ; 1E66 +А
    XCHG                      ; 1E67 Обмен
    ST console_reply          ; 1E68 ↑А
    ADDI write_character      ; 1E69 +С

; Command nine is common to the CRT and redirected console.
; Contract · Command nine sends OUT on the selected console. Save status in A2 and require W1. Either low digit one or two returns zero at $1E79, with W1 set by XORI. Other replies use $1EF5. A5 and the RAM page survive a successful write.
write_console_character:
    IO                        ; 1E6B Вызов
    ST console_reply          ; 1E6C ↑А
    BNW1 reject_display_failure ; 1E6D УП0
    ADD.L console_reply       ; 1E6F +МА
    XORI $01                  ; 1E70 ДС
    BW1 .done                 ; 1E72 УП1
    ADD.L console_reply       ; 1E74 +МА
    XORI $02                  ; 1E75 ДС
    BNW1 reject_display_failure ; 1E77 УП0

.done:
    RET                       ; 1E79 ВВ
.endscope

increment_a0:
    ADD A0                    ; 1E7A +А
    ADDK.ST 1                 ; 1E7B +К↑

test_via_a0_w1:
    SUB [A0]                  ; 1E7C −(А)
    BNW1 .include_carry       ; 1E7D УП0
    BW2 increment_a0          ; 1E7F УП2
    ADDI $06                  ; 1E81 +С

.include_carry:
    ADDK 1                    ; 1E83 +К

.complement_pair:
    ADDI $99                  ; 1E84 +С
    SUB [A0]                  ; 1E86 −(А)
    ST [A0]                   ; 1E87 ↑(А)
    ADD A0                    ; 1E88 +А
    ADDK.ST 1                 ; 1E89 +К↑
    ADD A0                    ; 1E8A +А
    ANDI $07                  ; 1E8B ∧
    BNW1 .complement_pair     ; 1E8D УП0
    RET                       ; 1E8F ВВ

; observed · Restore the reconstructed program start before setting BD:A7 and the line counter
; Contract · Calls reconstructed code at $23E3. Continues at $1E93 with ACC zero in these runs.
initialize_program_cursor:
    BANK                      ; 1E90 УСП
    CALL restore_program_start ; 1E91 ПВ

; observed · Set A7 from ACC and BD from ram_limit, then zero the line number
; Contract · A7 ← ACC, BD ← RAM[$50]. ST clears ACC before set_line_number.
set_cursor_at_ram_limit:
    ST cursor_offset          ; 1E93 ↑А
    ADD [ram_limit]           ; 1E94 +Я
    ST cursor_page            ; 1E96 ↑В
    CALL set_line_number      ; 1E97 ПВ
    RET                       ; 1E99 ВВ

test_b4_w1:
    SUB B4                    ; 1E9A −В
    BNW1 classify_display_code ; 1E9B УП0
    CALL load_b7_into_a1      ; 1E9D ПВ
    CALL prepare_second_group_copy ; 1E9F ПВ

classify_display_code:
    ADD BE                    ; 1EA1 +В
    XORI $31                  ; 1EA2 ДС
    BW1 select_display_class  ; 1EA4 УП1
    ADD BE                    ; 1EA6 +В
    XORI $C2                  ; 1EA7 ДС
    BNW1 extract_operand_high_nibble ; 1EA9 УП0

select_display_class:
    ST A4                     ; 1EAB ↑А

initialize_display_flags:
    ADDI $C0                  ; 1EAC +С
    JMP classify_display_operand ; 1EAE БП

extract_operand_high_nibble:
    ADD BE                    ; 1EB0 +В
    ANDI high_nibble_mask     ; 1EB1 ∧
    ST A4                     ; 1EB3 ↑А
    ADDI $08                  ; 1EB4 +С

classify_display_operand:
    ST BF                     ; 1EB6 ↑В
    ST BE                     ; 1EB7 ↑В
    CALL read_program_byte_at_cursor ; 1EB8 ПВ
    ADD.H A5                  ; 1EBA +СА
    XORI $01                  ; 1EBB ДС
    BW1 check_expression_and_field ; 1EBD УП1
    SUB.H A5                  ; 1EBF −СА
    BW1 check_a4_for_missing_target ; 1EC0 УП1
    CALL use_low_index_digit  ; 1EC2 ПВ
    CALL load_b4_into_a5      ; 1EC4 ПВ

; Contract · With ACC zero test A5.high for $A, the label class. Other operands
;   continue at classify_display_code. A match falls through with ACC zero to test
;   the comparison result. See the first and final transfers in library-03.
recognize_label_transfer:
    ADD.H A5                  ; 1EC6 +СА
    XORI $0A                  ; 1EC7 ДС
    BNW1 classify_display_code ; 1EC9 УП0

; Contract · Store ACC as statement_flag and subtract B4 from zero. When B4.low is
;   nonzero skip the label lookup. A zero result from $1510 requests the transfer.
;   Locate the field and check target_flag before continuing. $0723 and $1DF7 can
;   enter here without the class test.
compare_statement_flag:
    ST [statement_flag]       ; 1ECB ↑Я
.scope
.reg comparison_result, B4
    SUB comparison_result     ; 1ECD −В
    BNW1 .add_one_to_input_mode ; 1ECE УП0
.endscope
    CALL locate_saved_field   ; 1ED0 ПВ
    SUBK 1                    ; 1ED2 −К
    ADD [target_flag]         ; 1ED3 +Я
    BW2 stop_on_missing_target ; 1ED5 УП2

.add_one_to_input_mode:
    CALL add_one_to_input_mode ; 1ED7 ПВ

copy_a5_low_to_a4_high:
    ADD.L A5                  ; 1ED9 +МА
    ST.H A4                   ; 1EDA ↑СА
    CALL dispatch_statement_byte ; 1EDB ПВ

bias_display_operand:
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
    BW2 initialize_display_flags ; 1EEC УП2
    ADD [operand_page]        ; 1EEE +Я
    PAGE                      ; 1EF0 УСМ
    ADD A4                    ; 1EF1 +А
    ST [A0]                   ; 1EF2 ↑(А)
    JMP select_display_class  ; 1EF3 БП

; Entry · Call error 42 with ACC zero. If the console itself keeps reporting a fault the error formatter retries that same device. The bounded console fault reaches $1EF5 again after 103 instructions.
reject_display_failure:
    CALL report_display_failure ; 1EF5 ПВ · bounded console fault

check_expression_and_field:
    CALL test_expression_cell ; 1EF7 ПВ

check_a4_for_missing_target:
    CALL test_a4_w2           ; 1EF9 ПВ

stop_on_missing_target:
    CALL report_missing_target ; 1EFB ПВ

resume_test_a4_low:
    CALL test_a4_low          ; 1EFD ПВ ?
    .byte $00                 ; 1EFF unclassified

; Focus · Device selection · Distinguish numeric display mode and device dispatch.
.org $1F00

test_digit_mode_three:
    ADD [digit_mode]          ; 1F00 +Я
    SUBK 3                    ; 1F02 −К
    BW2 fail_byte_operand_range ; 1F03 УП2
    ADD [digit_mode]          ; 1F05 +Я
    SUBK 1                    ; 1F07 −К
    BNW1 .commit_byte         ; 1F08 УП0
    ADD [digit_mode]          ; 1F0A +Я
    SUBK 2                    ; 1F0C −К
    BNW1 .include_hundred     ; 1F0D УП0
    ADDI $64                  ; 1F0F +С

.include_hundred:
    ADDI $64                  ; 1F11 +С

.commit_byte:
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
    .byte lo(fetch_byte_across_banks) ; 1F1D dispatch offset
    .byte lo(read_count_across_banks) ; 1F1E dispatch offset
    .byte lo(select_function_device) ; 1F1F dispatch offset via $1F19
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

; F04(2) enters through selector four. The power-on default is device
; eight. Request status with command four before reading the operand.
select_function_device:
    ADD [function_device]     ; 1F5A +Я
    CALL select_io_device     ; 1F5C ПВ

.read_device_status:
    ADDK 4                    ; 1F5E +К
    IO                        ; 1F5F Вызов
    ST A2                     ; 1F60 ↑А
    ADD.L A2                  ; 1F61 +МА
    XORI $02                  ; 1F62 ДС
    BW1 fetch_device_operand ; 1F64 УП1
    ADD.L A2                  ; 1F66 +МА ?
    XORI $01                  ; 1F67 ДС ?
    BW1 .read_device_status   ; 1F69 УП1 ?

fail_device_status:
    CALL report_device_failure ; 1F6B ПВ ?

fetch_device_operand:
    CALL previous_program_byte ; 1F6D ПВ
    ADD.L A5                  ; 1F6F +МА
    DISPATCH $1F              ; 1F70 ПК
    .byte $76, $76            ; 1F72 unclassified
    .byte lo(rewind_cassette) ; 1F74 dispatch offset for F04(2)

; F04(2) enters with zero. Exchange puts $0F on OUT. Command $0B
; returns status 2 in the rewind example. ST leaves the IO flags intact.
rewind_cassette:
    ADDK 1                    ; 1F75 +К
    ADDI $0E                  ; 1F76 +С
    XCHG                      ; 1F78 Обмен
    ST A0                     ; 1F79 ↑А
    ADDI $0B                  ; 1F7A +С
    IO                        ; 1F7C Вызов
    ST A0                     ; 1F7D ↑А
    BNW1 fail_missing_device  ; 1F7E УП0
    ADD.L A0                  ; 1F80 +МА
    XORI $01                  ; 1F81 ДС
    BW1 .finish_rewind        ; 1F83 УП1
    ADD.L A0                  ; 1F85 +МА
    XORI $02                  ; 1F86 ДС
    BNW1 fail_device_status   ; 1F88 УП0

.finish_rewind:
    ST B4                     ; 1F8A ↑В
    CALL add_one_to_input_mode ; 1F8B ПВ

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

save_input_context:
    CALL previous_program_byte ; 1F9D ПВ
    ADD A5                    ; 1F9F +А
    ST [saved_input_a5]       ; 1FA0 ↑Я
    CALL save_editor_position ; 1FA2 ПВ
    ADD [input_default]       ; 1FA4 +Я
    ST [expression_cell]      ; 1FA6 ↑Я
    ADD [expression_cell]     ; 1FA8 +Я
    XORI $01                  ; 1FAA ДС
    BNW1 .prepare_input_buffer ; 1FAC УП0
    CALL question_prompt      ; 1FAE ПВ

.prepare_input_buffer:
    ADDI $EE                  ; 1FB0 +С
    CALL initialize_input_buffer ; 1FB2 ПВ

.save_input_position:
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
    CALL save_scan_digit      ; 1FD3 ПВ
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
    JMP .save_input_position  ; 1FE9 БП ?

fail_byte_operand_range:
    CALL report_byte_operand_range ; 1FEB ПВ · p7-291

; Dispatch $1F19 index $00
read_input_count:
    CALL scan_input_operand   ; 1FED ПВ

read_count_across_banks:
    BANK                      ; 1FEF УСП
    CALL begin_read_count     ; 1FF0 ПВ

fetch_byte_across_banks:
    BANK                      ; 1FF2 УСП
    CALL fetch_and_switch_bank ; 1FF3 ПВ

; Dispatch $1F19 index $05
prepare_expression_operand:
    BANK                      ; 1FF5 УСП
    CALL reset_expression_default ; 1FF6 ПВ

resume_test_a3_high_against_01:
    CALL test_a3_high_against_01 ; 1FF8 ПВ ?

fail_missing_device:
    CALL report_device_missing ; 1FFA ПВ ?

test_a3_w1_then_power_on:
    CALL test_a3_w1           ; 1FFC ПВ ?
    CALL power_on             ; 1FFE ПВ ?
