; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Editor state, two contact maps and the keyboard poll loop
; =========================================================

; Focus · Character fetch · Track a console byte into the editor.
.org $0D00

fetch_console_character:
    CALL read_token_character ; 0D00 ПВ
    ST B6                     ; 0D02 ↑В
    ADD [expression_mode]     ; 0D03 +Я
    XORI $00                  ; 0D05 ДС
    BW1 .emit_token_byte      ; 0D07 УП1
    ADD B6                    ; 0D09 +В
    XORI $27                  ; 0D0A ДС
    BNW1 .emit_token_byte     ; 0D0C УП0
    ADDI $F9                  ; 0D0E +С

.emit_token_byte:
    ADD B6                    ; 0D10 +В
    CALL output_control_or_character ; 0D11 ПВ
    ADD token_offset          ; 0D13 +В
    ADDK.ST 1                 ; 0D14 +К↑
    ADD token_remaining       ; 0D15 +В
    SUBK.ST 1                 ; 0D16 −К↑
    SUB token_remaining       ; 0D17 −В
    BNW1 fetch_console_character ; 0D18 УП0
    DISPATCH $0C              ; 0D1A ПК
    .byte lo(check_console_mode) ; 0D1C dispatch offset
    .byte $24, $60, $20, $02, $2C, $00, $25, $60 ; 0D1D unclassified
    .byte $2F, $00            ; 0D25 unclassified

; inferred · Send control 1, then advance by output_row line feeds and output_column tabs.
restore_crt_position:
    ADDK 1                    ; 0D27 +К ?
    CALL select_crt           ; 0D28 ПВ ?
    ADD [output_row]          ; 0D2A +Я ?
    ST B5                     ; 0D2C ↑В ?

.advance_to_row:
    SUB B5                    ; 0D2D −В ?
    BW2 .prepare_column_tabs  ; 0D2E УП2 ?
    ADDI $0A                  ; 0D30 +С ?
    CALL select_crt           ; 0D32 ПВ ?
    ADD B5                    ; 0D34 +В ?
    SUBK.ST 1                 ; 0D35 −К↑ ?
    JMP .advance_to_row       ; 0D36 БП ?

.prepare_column_tabs:
    ADD [output_column]       ; 0D38 +Я ?
    ST B5                     ; 0D3A ↑В ?

.advance_to_column:
    SUB B5                    ; 0D3B −В ?
    BW2 .done                 ; 0D3C УП2 ?
    ADDI $09                  ; 0D3E +С ?
    CALL select_crt           ; 0D40 ПВ ?
    ADD B5                    ; 0D42 +В ?
    SUBK.ST 1                 ; 0D43 −К↑ ?
    JMP .advance_to_column    ; 0D44 БП ?

.done:
    RET                       ; 0D46 ВВ ?
    .byte $11, $0C, $12, $3B  ; 0D47 unclassified

; observed · Output bits 8–6, 5–3 and 2–0 of editor_control:BA. With editor_control zero, $4D prints 115.
emit_octal_code_digits:
    ; The first octal digit was printed by $0DA8. BA holds the low byte.
    ADD BA                    ; 0D4B +В
    ST A4                     ; 0D4C ↑А
    ADD.H A4                  ; 0D4D +СА
    ST A4                     ; 0D4E ↑А
    ADD [editor_control]      ; 0D4F +Я
    ST.H A4                   ; 0D51 ↑СА
    ADD A4                    ; 0D52 +А
    ANDI $1C                  ; 0D53 ∧
    ST A4                     ; 0D55 ↑А
    ADD A4                    ; 0D56 +А
    ADD A4                    ; 0D57 +А
    ADD A4                    ; 0D58 +А
    ADD A4                    ; 0D59 +А
    ST A4                     ; 0D5A ↑А
    ADD.H A4                  ; 0D5B +СА
    ADDI digit_zero           ; 0D5C +С
    CALL output_control_or_character ; 0D5E ПВ
    ; Shift BA bits 5–3 into the high nibble for ADD.H.
    ADD BA                    ; 0D60 +В
    ANDI $38                  ; 0D61 ∧
    ST A4                     ; 0D63 ↑А
    ADD A4                    ; 0D64 +А
    ADD A4                    ; 0D65 +А
    ST A4                     ; 0D66 ↑А
    ADD.H A4                  ; 0D67 +СА
    ADDI digit_zero           ; 0D68 +С
    CALL output_control_or_character ; 0D6A ПВ
    ; The final octal digit is already right aligned.
    ADD BA                    ; 0D6C +В
    ANDI $07                  ; 0D6D ∧
    ADDI digit_zero           ; 0D6F +С
    CALL output_control_or_character ; 0D71 ПВ
    RET                       ; 0D73 ВВ
    .byte $38, $38            ; 0D74 unclassified

; observed · Save the code in BA and clear A2 and editor_control.
initialize_diagnostic:
    ST BA                     ; 0D76 ↑В
    ST A2                     ; 0D77 ↑А
    ST [editor_control]       ; 0D78 ↑Я
    RET                       ; 0D7A ВВ

; Static call candidate. Bank selection and return path need a trace.
report_pointer_position:
    ADD [pointer_1_low]       ; 0D7B +Я ?
    ST BA                     ; 0D7D ↑В ?
    CALL mark_diagnostic_position ; 0D7E ПВ ?
    JMP select_error_token    ; 0D80 БП ?

; observed · Save the code in BA and select token $DE for ERROR. Reached via $214D for power diagnostics.
report_diagnostic:
    CALL initialize_diagnostic ; 0D82 ПВ

; observed · Set B6 to the ERROR token and fall through to the line formatter.
select_error_token:
    ADDI error_token          ; 0D84 +С
    ST B6                     ; 0D86 ↑В
    JMP format_diagnostic_line ; 0D87 БП

select_diagnostic_token:
    CALL initialize_diagnostic ; 0D89 ПВ
    ADD BA                    ; 0D8B +В
    ADDI $BD                  ; 0D8C +С
    ST B6                     ; 0D8E ↑В

; observed · Save the output column in A5, start a line with ! and emit the numeric code and selected text.
format_diagnostic_line:
    ADD [output_column]       ; 0D8F +Я
    ST A5                     ; 0D91 ↑А
    CALL emit_newline         ; 0D92 ПВ
    ADDI $21                  ; 0D94 +С
    CALL output_control_or_character ; 0D96 ПВ
    ADD [editor_control]      ; 0D98 +Я
    ANDI $0E                  ; 0D9A ∧
    ST A4                     ; 0D9C ↑А
    ADD A4                    ; 0D9D +А
    ADD A4                    ; 0D9E +А
    ST A4                     ; 0D9F ↑А
    ADD A4                    ; 0DA0 +А
    ADD A4                    ; 0DA1 +А
    ADD A4                    ; 0DA2 +А
    ADD A4                    ; 0DA3 +А
    ST A4                     ; 0DA4 ↑А
    ADD.H A4                  ; 0DA5 +СА
    ADDI digit_zero           ; 0DA6 +С
    CALL output_control_or_character ; 0DA8 ПВ
    CALL emit_octal_code_digits ; 0DAA ПВ
    CALL emit_space           ; 0DAC ПВ
    ADD B6                    ; 0DAE +В
    CALL prepare_token_output ; 0DAF ПВ
    ADD [editor_switch]       ; 0DB1 +Я
    SUBK 1                    ; 0DB3 −К
    BNW1 .check_suffix        ; 0DB4 УП0
    BANK                      ; 0DB6 УСП ?
    CALL load_pointer_15_high_into_a3 ; 0DB7 ПВ ?
    JMP .finish_line          ; 0DB9 БП ?

.check_suffix:
    SUB A2                    ; 0DBB −А
    BW1 .finish_line          ; 0DBC УП1
    ST B0                     ; 0DBE ↑В ?
    ADD BF                    ; 0DBF +В ?
    XORI $21                  ; 0DC0 ДС ?
    BW1 .finish_line          ; 0DC2 УП1 ?
    ST B0                     ; 0DC4 ↑В ?
    ADD BF                    ; 0DC5 +В ?
    CALL emit_encoded_character ; 0DC6 ПВ ?

.finish_line:
    ST [editor_switch]        ; 0DC8 ↑Я
    CALL emit_newline         ; 0DCA ПВ
    SUB A2                    ; 0DCC −А
    BNW1 .restore_cursor      ; 0DCD УП0
    ADD [interpreter_state]   ; 0DCF +Я
    ADDI $FE                  ; 0DD1 +С
    BW2 .done                 ; 0DD3 УП2
    ADDK 3                    ; 0DD5 +К
    SUB BA                    ; 0DD6 −В
    BW2 .done                 ; 0DD7 УП2
    ADD BA                    ; 0DD9 +В ?
    XORI $0C                  ; 0DDA ДС ?
    BW1 .done                 ; 0DDC УП1 ?

.restore_cursor:
    ADD A5                    ; 0DDE +А ?
    ST [output_column]        ; 0DDF ↑Я ?
    ADD [output_row]          ; 0DE1 +Я ?
    SUBK.ST 2                 ; 0DE3 −К↑ ?
    CALL restore_crt_position ; 0DE4 ПВ ?
    ADDK 1                    ; 0DE6 +К ?
    ST [key_state]            ; 0DE7 ↑Я ?

.done:
    RET                       ; 0DE9 ВВ
    .byte $38, $26, $3B       ; 0DEA unclassified

; observed · Send carriage return and line feed through the same helper
send_line_ending:
    ADDI $0D                  ; 0DED +С
    CALL route_character_to_device ; 0DEF ПВ
    ADDI $0A                  ; 0DF1 +С
    CALL route_character_to_device ; 0DF3 ПВ
    RET                       ; 0DF5 ВВ

; Static call candidate. Bank selection and return path need a trace.
compare_runtime_mode_with_1:
    ADD [runtime_mode]        ; 0DF6 +Я ?
    SUBK 1                    ; 0DF8 −К ?
    BW2 .done                 ; 0DF9 УП2 ?
    ADDI $20                  ; 0DFB +С ?
    CALL route_character_to_device ; 0DFD ПВ ?

.done:
    RET                       ; 0DFF ВВ ?

; Focus · Key map · Use the keyboard reader to interpret the primary table.
.org $0E00
; Contact offsets $00–$6B. Control codes and tagged tokens retain their raw values.
primary_key_map:
    .iskra7 "0123456789.-+/* " ; 0E00 contact characters
    .iskra7 ";1234567890-:.,/" ; 0E10 contact characters
    .byte $5F, $EC, $04, $02, $01, $0A, $08, $10 ; 0E20 contact codes
    .byte $09, $11, $28, $29  ; 0E28 contact codes
    .iskra7 "ЙЦУКЕНГШЩЗХФЫВАПРОЛДЖЭЧСМИТЬБЮЯ" ; 0E2C contact characters
    .byte $05, $06, $03, $07, $0E, $0C, $21, $0D ; 0E4B contact codes
    .byte $0F, $0B, $D1, $D3, $FC, $E6, $E4, $E9 ; 0E53 contact codes
    .byte $F8, $F9, $EB, $DC, $FA, $EE, $EF, $ED ; 0E5B contact codes
    .byte $E0, $D4, $E3, $DB, $FB, $E2, $DD, $D0 ; 0E63 contact codes
    .byte $12                 ; 0E6B contact codes

; ACC indexes the two contact maps. Return the selected character or control byte.
read_keyboard_map:
    TABLE                     ; 0E6C ТАБ
    RET                       ; 0E6D ВВ

initialize_editor_state:
    ST [workspace_mode]       ; 0E6E ↑Я
    ST [workspace_flag]       ; 0E70 ↑Я
    ST [workspace_depth]      ; 0E72 ↑Я
    ST [pointer_flag]         ; 0E74 ↑Я
    ST [workspace_switch]     ; 0E76 ↑Я
    ST [expression_mode]      ; 0E78 ↑Я
    ST [console_mode]         ; 0E7A ↑Я
    ADDI $0F                  ; 0E7C +С
    JMP initialize_stack_page ; 0E7E БП
; Contact offsets $00–$6B. Control codes and tagged tokens retain their raw values.
alternate_key_map:
    .iskra7 "0123456789.-+/* " ; 0E80 contact characters
    .byte $2B, $E8, $D9, $23, $24, $D7, $D8, $27 ; 0E90 contact codes
    .byte $28, $29, $EA, $3D, $2A, $3E, $3C, $3F ; 0E98 contact codes
    .byte $5F, $EC, $04, $02, $01, $0A, $08, $10 ; 0EA0 contact codes
    .byte $09, $11, $28, $29  ; 0EA8 contact codes
    .iskra7 "JCUKENG[]ZHFYWAPROLDV" ; 0EAC contact characters
    .byte $D5, $D6            ; 0EC1 contact codes
    .iskra7 "SMITXB@Q"        ; 0EC3 contact characters
    .byte $05, $06, $03, $07, $0E, $0C, $21, $0D ; 0ECB contact codes
    .byte $0F, $0B, $D1, $D3, $D2, $E7, $E5, $E9 ; 0ED3 contact codes
    .byte $F7, $F0, $F2, $F1, $F3, $F4, $F5, $F6 ; 0EDB contact codes
    .byte $E1, $D4, $E3, $DB, $DA, $E2, $DD, $D0 ; 0EE3 contact codes
    .byte $12                 ; 0EEB contact codes

initialize_stack_page:
    ST [pointer_0_high]       ; 0EEC ↑Я
    SUBK 1                    ; 0EEE −К
    ST [pointer_0_low]        ; 0EEF ↑Я
    ST [pointer_1_high]       ; 0EF1 ↑Я
    ADDI $80                  ; 0EF3 +С
    ST [pointer_1_low]        ; 0EF5 ↑Я
    ADDI $0E                  ; 0EF7 +С
    ST [pointer_3_high]       ; 0EF9 ↑Я
    ADDK 1                    ; 0EFB +К
    ST [pointer_3_low]        ; 0EFC ↑Я
    RET                       ; 0EFE ВВ
    .byte $38                 ; 0EFF unclassified

; Focus · Console poll · Follow the retry path back to the device.
.org $0F00
    .byte $16, $00, $2F, $0E, $00, $00, $6D, $6D ; 0F00 unclassified
    .byte $6C, $6D            ; 0F08 unclassified

; inferred · A static path adds $15 before entering the diagnostic formatter.
report_poll_error:
    ADDI $15                  ; 0F0A +С ?
    CALL report_diagnostic    ; 0F0C ПВ ?

resume_console_poll:
    ST [console_mode]         ; 0F0E ↑Я ?

; observed · Trainer five-instruction polling loop
keyboard_poll:
    POLL                      ; 0F10 Опрос
    BW2 key_ready             ; 0F11 УП2
    ADD [console_mode]        ; 0F13 +Я
    SUBK 1                    ; 0F15 −К
    BNW1 keyboard_poll        ; 0F16 УП0

route_keyboard_state:
    DISPATCH $15              ; 0F18 ПК
    .byte lo(dispatch_interpreter_state) ; 0F1A dispatch offset
    .byte $6C                 ; 0F1B unclassified

report_poll_status:
    ADDK 1                    ; 0F1C +К ?
    ADDK 2                    ; 0F1D +К ?
    ADDK 2                    ; 0F1E +К ?
    ADDI $08                  ; 0F1F +С ?
    CALL select_diagnostic_token ; 0F21 ПВ ?
    JMP resume_console_poll   ; 0F23 БП ?

; observed · Taken branch at 0F11 calls 0C00
key_ready:
    CALL read_keyboard        ; 0F25 ПВ
    ST BF                     ; 0F27 ↑В
    ADD [key_state]           ; 0F28 +Я
    SUBK 1                    ; 0F2A −К
    BNW1 .check_console_mode  ; 0F2B УП0
    ST [key_state]            ; 0F2D ↑Я ?
    ADDI $0D                  ; 0F2F +С ?
    CALL select_crt           ; 0F31 ПВ ?
    ADDI $0A                  ; 0F33 +С ?
    CALL select_crt           ; 0F35 ПВ ?
    ADDI $1B                  ; 0F37 +С ?
    ST A0                     ; 0F39 ↑А ?

.clear_with_spaces:
    ADDI $20                  ; 0F3A +С ?
    CALL select_crt           ; 0F3C ПВ ?
    ADD A0                    ; 0F3E +А ?
    SUBK.ST 1                 ; 0F3F −К↑ ?
    BW2 .clear_with_spaces    ; 0F40 УП2 ?
    CALL restore_crt_position ; 0F42 ПВ ?

.check_console_mode:
    ADD [console_mode]        ; 0F44 +Я
    SUBK 1                    ; 0F46 −К
    BW1 report_poll_status    ; 0F47 УП1
    ADD BF                    ; 0F49 +В
    CALL read_keyboard_map    ; 0F4A ПВ
    ST BF                     ; 0F4C ↑В
    ADDI $1F                  ; 0F4D +С
    SUB BF                    ; 0F4F −В
    BW2 compare_0b_with_bf    ; 0F50 УП2
    ADD [interpreter_state]   ; 0F52 +Я
    DISPATCH $0F              ; 0F54 ПК
    .byte lo(test_pointer_flag) ; 0F56 dispatch offset
    .byte lo(test_pointer_flag) ; 0F57 possible offset for $0F54
    .byte $07                 ; 0F58 unclassified
    .byte lo(save_key_code)   ; 0F59 dispatch offset
    .byte $07                 ; 0F5A unclassified

test_pointer_flag:
    ADD [pointer_flag]        ; 0F5B +Я
    SUBK 1                    ; 0F5D −К
    BW1 report_poll_error     ; 0F5E УП1

save_key_code:
    ADD BF                    ; 0F60 +В
    ST [key_code]             ; 0F61 ↑Я
    JMP route_keyboard_state  ; 0F63 БП

compare_0b_with_bf:
    ADDI $0B                  ; 0F65 +С
    SUB BF                    ; 0F67 −В
    BW2 .dispatch_key         ; 0F68 УП2
    DISPATCH $10              ; 0F6A ПК
    .byte lo(dispatch_key_offset) ; 0F6C dispatch offset

.dispatch_key:
    ADD BF                    ; 0F6D +В ?
    DISPATCH $0F              ; 0F6E ПК ?
    .byte $38, $7C, $8B, $99, $99, $99, $99, $99 ; 0F70 unclassified
    .byte $B7, $BC, $C3, $DC, $6C, $0D, $89, $30 ; 0F78 unclassified
    .byte $22, $F2, $6C, $25, $38, $31, $02, $8A ; 0F80 unclassified
    .byte $30, $25, $FC, $6D, $0D, $89 ; 0F88 unclassified

compare_state_and_copy_pointer:
    BANK                      ; 0F8E УСП
    CALL compare_state_one    ; 0F8F ПВ
    ADDI $2F                  ; 0F91 +С
    BANK                      ; 0F93 УСП
    CALL copy_pointer         ; 0F94 ПВ
    DISPATCH $23              ; 0F96 ПК
    .byte lo(dispatch_workspace_operation) ; 0F98 dispatch offset
    .byte $24, $31, $69, $2C, $1B, $8F, $0D, $89 ; 0F99 unclassified
    .byte $8F, $6A, $30, $0F, $AA, $AD, $B0, $B0 ; 0FA1 unclassified
    .byte $B0, $30, $28, $DD, $30, $28, $E3, $8F ; 0FA9 unclassified
    .byte $6B, $68, $25, $58, $2F, $10, $6C, $25 ; 0FB1 unclassified
    .byte $62, $2F, $1F, $8F, $0D, $89, $25, $62 ; 0FB9 unclassified
    .byte $2F, $10, $24, $31, $69, $2E, $08, $23 ; 0FC1 unclassified
    .byte $2E, $31, $00, $A2, $2F, $1E, $00, $00 ; 0FC9 unclassified
    .byte $00, $00, $00, $00, $00, $00, $00, $00 ; 0FD1 unclassified
    .byte $00, $00, $00, $24, $31, $20, $01, $2C ; 0FD9 unclassified
    .byte $EB, $10, $00, $23, $F2, $31, $00, $A2 ; 0FE1 unclassified
    .byte $2F, $FB, $24, $31, $68, $2D, $09, $23 ; 0FE9 unclassified
    .byte $0C, $0D, $89, $31, $06, $D9, $10, $00 ; 0FF1 unclassified
    .byte $2F, $96, $25, $5E, $2F, $1D, $38 ; 0FF9 unclassified
