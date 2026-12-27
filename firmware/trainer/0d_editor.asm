; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Editor state, two contact maps and the keyboard poll loop
; =========================================================

; Focus · Character fetch · Track a console byte into the editor.
.org $0D00

; Contract · With the token offset and remaining length set, fetch one byte into B6. For nonzero expression mode turn apostrophe into space. Emit it, advance B8 and decrement B7. A zero low nibble dispatches to check_console_mode at $0CC0. The whole byte need not be zero.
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
; ACC is zero after SUBK.ST. W1 sees no borrow from the low
; nibble for B7 = $70, so a width of $7C emits just 12 bytes.
; This also means a starting width with low digit zero emits 16.
    SUB token_remaining       ; 0D17 −В
    BNW1 fetch_console_character ; 0D18 УП0
    DISPATCH $0C              ; 0D1A ПК
    .byte lo(check_console_mode) ; 0D1C dispatch offset

; Observed from $0CF9. See a-gcd.
; Entry · After the wrap path from $0CF9, stop LINE by clearing mode two before emitting the token. Other modes keep their setting. Both enter $0D00 with ACC zero.
stop_line_after_wrap:
    ADD [console_mode]        ; 0D1D +Я
    XORI $02                  ; 0D1F ДС
    BNW1 fetch_console_character ; 0D21 УП0
    ST [console_mode]         ; 0D23 ↑Я · delete-empty
    JMP fetch_console_character ; 0D25 БП

; Contract · ACC zero. Write SOH to the CRT, then output_row line feeds and output_column tabs. SUB B5 tests zero with W2 since only 0 − 0 has no borrow. Preserve both coordinates. B5 ends at zero, ACC zero and W2 set.
restore_crt_position:
    ADDK 1                    ; 0D27 +К
    CALL select_crt           ; 0D28 ПВ
    ADD [output_row]          ; 0D2A +Я
    ST B5                     ; 0D2C ↑В

.advance_to_row:
    SUB B5                    ; 0D2D −В
    BW2 .prepare_column_tabs  ; 0D2E УП2
    ADDI $0A                  ; 0D30 +С
    CALL select_crt           ; 0D32 ПВ
    ADD B5                    ; 0D34 +В
    SUBK.ST 1                 ; 0D35 −К↑
    JMP .advance_to_row       ; 0D36 БП

.prepare_column_tabs:
    ADD [output_column]       ; 0D38 +Я
    ST B5                     ; 0D3A ↑В

.advance_to_column:
    SUB B5                    ; 0D3B −В
    BW2 .done                 ; 0D3C УП2
    ADDI $09                  ; 0D3E +С
    CALL select_crt           ; 0D40 ПВ
    ADD B5                    ; 0D42 +В
    SUBK.ST 1                 ; 0D43 −К↑
    JMP .advance_to_column    ; 0D44 БП

.done:
    RET                       ; 0D46 ВВ
    .byte $11, $0C, $12, $3B  ; 0D47 unclassified

; Contract · With ACC zero, emit bits 8…6, 5…3 and 2…0 of $41 and BA as
;   three octal digits. The high field uses only bit zero of $41. A4 is
;   scratch. After $0DA8 the CRT already has one digit. From $2535 these
;   are the entire number. For the RUN contact, $00 and $4D give 115.
emit_octal_code_digits:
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

; Contract · From $2140 with ACC zero use pointer one low as the diagnostic byte BA. Save the high byte in editor_control, set A2 to one, then print ERROR through $0D84 and return across banks.
report_pointer_position:
    ADD [pointer_1_low]       ; 0D7B +Я
    ST BA                     ; 0D7D ↑В
    CALL mark_diagnostic_position ; 0D7E ПВ
    JMP select_error_token    ; 0D80 БП

; observed · Save the code in BA and select token $DE for ERROR. Reached via $214D for power diagnostics.
; Contract · Save ACC in BA and select ERROR at $DE. With editor_control zero, $4D prints as 0115. Continue at $0D8F. The entry at $0D89 instead chooses text from the code.
report_diagnostic:
    CALL initialize_diagnostic ; 0D82 ПВ

; observed · Set B6 to the ERROR token and fall through to the line formatter.
select_error_token:
    ADDI error_token          ; 0D84 +С
    ST B6                     ; 0D86 ↑В
    JMP format_diagnostic_line ; 0D87 БП

; Contract · Save the diagnostic in BA and add $BD to form the token in B6. The output column affects placement.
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
; This reads B6 again after the newline and digits. If the printer
; failed on that newline, BA is now $62 and the last character in
; ERROR is a space. The interrupted LIST thus emits DEBUGSUPPRES.
    ADD B6                    ; 0DAE +В
    CALL prepare_token_output ; 0DAF ПВ
    ADD [editor_switch]       ; 0DB1 +Я
    SUBK 1                    ; 0DB3 −К
    BNW1 .check_suffix        ; 0DB4 УП0
    BANK                      ; 0DB6 УСП
    CALL print_reference_name ; 0DB7 ПВ
    JMP .finish_line          ; 0DB9 БП

.check_suffix:
    SUB A2                    ; 0DBB −А
    BW1 .finish_line          ; 0DBC УП1
    ST B0                     ; 0DBE ↑В
    ADD BF                    ; 0DBF +В
    XORI $21                  ; 0DC0 ДС
    BW1 .finish_line          ; 0DC2 УП1
    ST B0                     ; 0DC4 ↑В
    ADD BF                    ; 0DC5 +В
    CALL emit_encoded_character ; 0DC6 ПВ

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
    ADD BA                    ; 0DD9 +В
    XORI $0C                  ; 0DDA ДС
    BW1 .done                 ; 0DDC УП1

.restore_cursor:
    ADD A5                    ; 0DDE +А
    ST [output_column]        ; 0DDF ↑Я
    ADD [output_row]          ; 0DE1 +Я
    SUBK.ST 2                 ; 0DE3 −К↑
    CALL restore_crt_position ; 0DE4 ПВ
    ADDK 1                    ; 0DE6 +К
    ST [key_state]            ; 0DE7 ↑Я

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

; Contract · Enter from $31F7 with ACC zero. For mode zero send one space via $09F1. A nonzero mode returns without output. Both paths rejoin $31F9.
space_if_unformatted:
    ADD [runtime_mode]        ; 0DF6 +Я
    SUBK 1                    ; 0DF8 −К
    BW2 .done                 ; 0DF9 УП2
    ADDI $20                  ; 0DFB +С
    CALL route_character_to_device ; 0DFD ПВ

.done:
    RET                       ; 0DFF ВВ

; Focus · Key map · Use the keyboard reader to interpret the primary table.
.org $0E00
; S1–S107 supply offsets $00–$6A. SHIFT or the latch adds $80.
; Both rows use the keypad in positions 0–15. The number row puts
; zero after nine, so pad-primary and pad-top read $0E00 and $0E1A.
; The letter rows start at S45. A letter can also be a Latin code
; in the first register. The row at $0EAC is not a case conversion.
primary_key_map:
    .iskra7 "0123456789.-+/* " ; 0E00 contact characters
    .iskra7 ";1234567890-:.,/" ; 0E10 contact characters
; The first byte is the Ъ glyph on the CRT. The ASCII transcript
; uses underscore for $5F. Compare keys-hard and keys-row.
    .byte $5F, $EC, $04, $02, $01, $0A, $08, $10 ; 0E20 Ъ COMMENT D-RUN TRAN EDIT ERASE LIST TAPE
    .byte $09, $11, $28, $29  ; 0E28 SUPPRES RECORD ( )
    .iskra7 "ЙЦУКЕНГШЩЗХФЫВАПРОЛДЖЭЧСМИТЬБЮЯ" ; 0E2C contact characters
    .byte $05, $06, $03, $07, $0E, $0C, $21, $0D ; 0E4B EXEC TRACE RUN DEBUG LINE DELETE ENTER CHAR
    .byte $0F, $0B, $D1, $D3, $FC, $E6, $E4, $E9 ; 0E53 DISPLAY RECALL UNTIL DO then language tokens
    .byte $F8, $F9, $EB, $DC, $FA, $EE, $EF, $ED ; 0E5B contact codes
    .byte $E0, $D4, $E3, $DB, $FB, $E2, $DD, $D0 ; 0E63 PROGRAM END IF THEN CONTINUE FOR assignment STEP
; 3.040.259 ТО appendix 1 prints the RESET code here. Drawing
; 3.040.261 Э3 routes reset separately. No ordinary code in the model.
    .byte $12                 ; 0E6B beyond the matrix

; Contract · At $0F4A ACC is the contact including the shift bit. Return ROM[$0E00 + ACC] in ACC. Neither RAM nor the cursor changes. $36 and $C7 give the same X, while $2C and $AC distinguish Й from J.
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
; The same S numbers with the high bit set. S17 now gives plus.
; The trainer fixes the command offsets in both registers, including
; ENTER as text ($21). Compare the compact П7 table at $0200.
alternate_key_map:
    .iskra7 "0123456789.-+/* " ; 0E80 contact characters
    .byte $2B, $E8, $D9, $23, $24, $D7, $D8, $27 ; 0E90 contact codes
    .byte $28, $29, $EA, $3D, $2A, $3E, $3C, $3F ; 0E98 contact codes
    .byte $5F, $EC, $04, $02, $01, $0A, $08, $10 ; 0EA0 Ъ COMMENT D-RUN TRAN EDIT ERASE LIST TAPE
    .byte $09, $11, $28, $29  ; 0EA8 SUPPRES RECORD ( )
    .iskra7 "JCUKENG[]ZHFYWAPROLDV" ; 0EAC contact characters
    .byte $D5, $D6            ; 0EC1 contact codes
    .iskra7 "SMITXB@Q"        ; 0EC3 contact characters
    .byte $05, $06, $03, $07, $0E, $0C, $21, $0D ; 0ECB EXEC TRACE RUN DEBUG LINE DELETE ENTER CHAR
    .byte $0F, $0B, $D1, $D3, $D2, $E7, $E5, $E9 ; 0ED3 DISPLAY RECALL UNTIL DO then language tokens
    .byte $F7, $F0, $F2, $F1, $F3, $F4, $F5, $F6 ; 0EDB contact codes
    .byte $E1, $D4, $E3, $DB, $DA, $E2, $DD, $D0 ; 0EE3 BEGIN END IF THEN ELSE FOR assignment STEP
    .byte $12                 ; 0EEB beyond the shifted matrix

; Entry · ACC supplies the page of pointer zero. The first store clears ACC, so subtracting one supplies $FF. Initialize pointer one to $0080 and three to $0E01. Return with ACC zero. On entry from $0E7E the stack begins at $0FFF.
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
; Entry · S108 reaches this path through $0100. Clear the display and consume one key into B0. With ACC zero, bypass cold initialization and clear console_mode. See reset-read and reset-rerun.
resume_after_reset:
    CALL boot_keyboard_exchange ; 0F00 ПВ · reset-rerun
    JMP resume_console_poll   ; 0F02 БП · reset-rerun
    .byte $00, $00, $6D       ; 0F04 unclassified

; Entry · A character above $1F in state two or four. The $0F54
;   dispatch clears ACC. All three increments add five before
;   $0F0A, printing 0032. In p12-offset-state, TAPE supplied four
;   to $31. The key never reaches the store at $0F61.
report_console_code_32:
    ADDK 2                    ; 0F07 +К

; Entry · W2 at $0FC6 says the whole state byte is at least two.
;   From zero add three before the common base to report 0030.
report_console_code_30:
    ADDK 1                    ; 0F08 +К

; Entry · After RECALL excluded state one, W1 at $0FEE tests
;   its low digit for nonzero. Add two to report 0027.
report_console_code_27:
    ADDK 2                    ; 0F09 +К

; Contract · ACC holds the bias. Add $15, e.g. five gives $1A,
;   printed as octal 0032 by $0D82. $0F5E instead supplies zero.
;   Reporting writes the console and uses its character registers.
;   Clear $60 after the return and poll again via $0F10. This
;   path neither accepts a character nor calls the field reader.
report_poll_error:
    ADDI poll_diagnostic_base ; 0F0A +С
    CALL report_diagnostic    ; 0F0C ПВ

; Entry · Store ACC at $60 and enter the poll with ACC zero. Reset and the error return both supply zero. The RUN path can later change this mode.
resume_console_poll:
    ST [console_mode]         ; 0F0E ↑Я

; observed · Trainer five-instruction polling loop
; Contract · ACC zero. POLL sets W2 from the keyboard request. A request enters $0F25. Otherwise subtract one from console_mode. Only a low digit of zero borrows and repeats. Nonzero enters $0F18 with ACC cleared by the branch. A stable idle round costs five retirements.
keyboard_poll:
    POLL                      ; 0F10 Опрос
    BW2 key_ready             ; 0F11 УП2
    ADD [console_mode]        ; 0F13 +Я
    SUBK 1                    ; 0F15 −К
    BNW1 keyboard_poll        ; 0F16 УП0

; Contract · ACC zero after an accepted character, a display request or the nonzero mode test. Follow $15F0 with no extra return on the stack. The original caller is relevant only to the RET in state three.
route_keyboard_state:
    DISPATCH $15              ; 0F18 ПК
    .byte lo(dispatch_interpreter_state) ; 0F1A dispatch offset

; Token biases below are octal, relative to ACC on entry.
select_console_token_16:
    ADDK 1                    ; 0F1B +К

; word-pause · $0F47 enters with ACC zero during CHAR. The sum is
; $0D (octal 15), selecting PAUSE through $0D89. BUST enters one byte earlier.
report_poll_status:
    ADDK 1                    ; 0F1C +К

; Entry · From $0FFD, ACC zero gains 2 + 2 + 8. The sum $0C selects octal 0014 RECALL on the CRT. Fallthrough from $0F1C adds one more for PAUSE.
announce_recall:
    ADDK 2                    ; 0F1D +К

select_console_token_12:
    ADDK 2                    ; 0F1E +К

select_console_token_10:
    ADDI $08                  ; 0F1F +С
    CALL select_diagnostic_token ; 0F21 ПВ
    JMP resume_console_poll   ; 0F23 БП

; Contract · Poll success at $0F11 gives a raw contact. Hold it in BF while handling display state. In normal entry $0F49 reads it back and $0F4C replaces it with the translated byte. Output may overwrite the other raw copy in B1. Text reaches $50 or the state error. A command bypasses $50 and dispatches through $0F65.
key_ready:
    CALL read_keyboard        ; 0F25 ПВ
    ST raw_contact            ; 0F27 ↑В
    ADD [key_state]           ; 0F28 +Я
    SUBK 1                    ; 0F2A −К
    BNW1 .check_console_mode  ; 0F2B УП0
    ST [key_state]            ; 0F2D ↑Я
    ADDI $0D                  ; 0F2F +С
    CALL select_crt           ; 0F31 ПВ
    ADDI $0A                  ; 0F33 +С
    CALL select_crt           ; 0F35 ПВ
    ADDI $1B                  ; 0F37 +С
    ST A0                     ; 0F39 ↑А

.clear_with_spaces:
    ADDI $20                  ; 0F3A +С
    CALL select_crt           ; 0F3C ПВ
    ADD A0                    ; 0F3E +А
    SUBK.ST 1                 ; 0F3F −К↑
    BW2 .clear_with_spaces    ; 0F40 УП2
    CALL restore_crt_position ; 0F42 ПВ

.check_console_mode:
    ADD [console_mode]        ; 0F44 +Я
    SUBK 1                    ; 0F46 −К
    BW1 report_poll_status    ; 0F47 УП1
    ADD raw_contact           ; 0F49 +В
    CALL read_keyboard_map    ; 0F4A ПВ
    ST translated_key         ; 0F4C ↑В
    ADDI last_console_control ; 0F4D +С
    SUB translated_key        ; 0F4F −В
; No full borrow means code <= $1F. ENTER ($21) goes to text.
    BW2 route_console_command ; 0F50 УП2
; The five offsets use the whole state byte. Two and four reject.
; State three bypasses the edit lock so the field can read a digit
; or space. A four here was restored from a damaged recording.
; During WRITE $3FEE also writes four but it does not call this
; poll. See trainer-offsets.md before extending the $15F2 table.
    ADD [interpreter_state]   ; 0F52 +Я
    DISPATCH $0F              ; 0F54 ПК
    .byte lo(test_pointer_flag) ; 0F56 dispatch offset
    .byte lo(test_pointer_flag) ; 0F57 dispatch offset from $0F54
    .byte lo(report_console_code_32) ; 0F58 dispatch offset from $0F54
    .byte lo(save_key_code)   ; 0F59 dispatch offset
    .byte lo(report_console_code_32) ; 0F5A dispatch offset · p12-offset-state

; Contract · From $0F54 with ACC zero, BF holding the character
;   and state zero or one. A nonzero low digit of $5E rejects it
;   via $0F0A. Otherwise $0F61 writes it to $50. In both paths
;   the branch clears ACC. Only acceptance reaches $15F2.
test_pointer_flag:
    ADD [pointer_flag]        ; 0F5B +Я
    SUBK 1                    ; 0F5D −К
    BW1 report_poll_error     ; 0F5E УП1

; Contract · Save the translated byte in $50. State three accepts typed input without testing $5E. States zero and one first require a clear pointer flag. Resume the state dispatcher with ACC zero.
save_key_code:
    ADD translated_key        ; 0F60 +В
    ST [key_code]             ; 0F61 ↑Я
    JMP route_keyboard_state  ; 0F63 БП

; Entry · Compare the command with RECALL. W2 set selects the first table with BF unchanged. DELETE through RECORD go to $1009, which subtracts twelve. The matrix contains neither command zero nor any command above $11. The two bytes $12 outside the matrix have no ordinary witness.
route_console_command:
    ADDI recall_command       ; 0F65 +С
    SUB translated_key        ; 0F67 −В
    BW2 .dispatch_key         ; 0F68 УП2
    DISPATCH $10              ; 0F6A ПК
    .byte lo(dispatch_key_offset) ; 0F6C dispatch offset

.dispatch_key:
    ADD translated_key        ; 0F6D +В
    DISPATCH $0F              ; 0F6E ПК
    .byte $38                 ; 0F70 slot zero · no contact maps to zero
    .byte lo(announce_edit)   ; 0F71 dispatch offset from $0F6E
    .byte lo(announce_translation) ; 0F72 dispatch offset from $0F6E
    .byte lo(check_run_or_mode_command) ; 0F73 dispatch offset from $0F6E
    .byte lo(check_run_or_mode_command) ; 0F74 dispatch offset from $0F6E
    .byte lo(check_run_or_mode_command) ; 0F75 dispatch offset from $0F6E
    .byte lo(check_run_or_mode_command) ; 0F76 dispatch offset from $0F6E
    .byte lo(check_run_or_mode_command) ; 0F77 dispatch offset from $0F6E
    .byte lo(enable_printer_echo) ; 0F78 dispatch offset from $0F6E
    .byte lo(set_echo_after_token) ; 0F79 dispatch offset from $0F6E
    .byte lo(check_state_for_command) ; 0F7A dispatch offset from $0F6E
    .byte lo(recall_editor_position) ; 0F7B dispatch offset from $0F6E

; Observed from $0F6E. See cold-editor-3.
announce_edit:
    ADDK 1                    ; 0F7C +К
    CALL select_diagnostic_token ; 0F7D ПВ
    DISPATCH $22              ; 0F7F ПК
    .byte lo(enter_source_editor) ; 0F81 dispatch offset from $0F7F

; Observed from $22FD. See cold-editor-3.
set_mode_and_reset_pointers:
    ADDK 1                    ; 0F82 +К
    ST [expression_mode]      ; 0F83 ↑Я
    BANK                      ; 0F85 УСП
    CALL initialize_workspace_pointers ; 0F86 ПВ
    DISPATCH $25              ; 0F88 ПК
    .byte lo(save_pointer_flag) ; 0F8A dispatch offset from $0F88

; Observed from $0F6E. See key-tran.
announce_translation:
    ADDK 2                    ; 0F8B +К
    CALL select_diagnostic_token ; 0F8C ПВ

prepare_workspace_scan:
    BANK                      ; 0F8E УСП
    CALL relocate_edit_buffer ; 0F8F ПВ
    ADDI $2F                  ; 0F91 +С
    BANK                      ; 0F93 УСП
    CALL copy_pointer         ; 0F94 ПВ

route_workspace_command:
    DISPATCH $23              ; 0F96 ПК
    .byte lo(poll_before_grammar_fetch) ; 0F98 dispatch offset

; Entry · BF codes three through seven arrive with ACC zero. SUBK tests the low digit of the state. Zero and one report 0016. Both execution and a pending field accept these commands. Announce BF and select the next action by BF minus three. RUN and D-RUN abandon the old control path, while a mode change keeps the field open.
check_run_or_mode_command:
    ADD [interpreter_state]   ; 0F99 +Я
    SUBK 2                    ; 0F9B −К
    BNW1 select_console_token_16 ; 0F9C УП0
    ADD BF                    ; 0F9E +В
    CALL select_diagnostic_token ; 0F9F ПВ
    ADD BF                    ; 0FA1 +В
    SUBK 3                    ; 0FA2 −К
    DISPATCH $0F              ; 0FA3 ПК
    .byte lo(dispatch_run)    ; 0FA5 dispatch offset from $0FA3
    .byte lo(dispatch_double_run) ; 0FA6 dispatch offset from $0FA3
    .byte lo(decode_numeric_mode) ; 0FA7 dispatch offset from $0FA3
    .byte lo(decode_numeric_mode) ; 0FA8 dispatch offset from $0FA3
    .byte lo(decode_numeric_mode) ; 0FA9 dispatch offset from $0FA3

; Observed from $0FA3. See key-again.
dispatch_run:
    DISPATCH $28              ; 0FAA ПК
    .byte lo(select_six_digit_precision) ; 0FAC dispatch offset from $0FAA

; Observed from $0FA3. See key-d-run.
dispatch_double_run:
    DISPATCH $28              ; 0FAD ПК
    .byte lo(select_twelve_digit_precision) ; 0FAF dispatch offset from $0FAD

; Entry · EXEC, TRACE and DEBUG enter with BF five through seven. Store BF minus five in numeric_mode and jump to POLL with ACC zero. No change to $31, the stack or the pending digits here.
decode_numeric_mode:
    ADD BF                    ; 0FB0 +В
    SUBK 4                    ; 0FB1 −К
    SUBK 1                    ; 0FB2 −К
    ST [numeric_mode]         ; 0FB3 ↑Я
    JMP keyboard_poll         ; 0FB5 БП

; Observed from $0F6E. See key-list.
enable_printer_echo:
    ADDK 1                    ; 0FB7 +К
    ST [printer_echo]         ; 0FB8 ↑Я
    JMP select_console_token_10 ; 0FBA БП

; Observed from $0F6E. See key-suppres.
set_echo_after_token:
    ADD BF                    ; 0FBC +В
    CALL select_diagnostic_token ; 0FBD ПВ
    ST [printer_echo]         ; 0FBF ↑Я
    JMP keyboard_poll         ; 0FC1 БП

; Observed from $0F6E. See cold-editor-0.
check_state_for_command:
    ADD [interpreter_state]   ; 0FC3 +Я
    SUBK 2                    ; 0FC5 −К
    BW2 report_console_code_30 ; 0FC6 УП2
    ADDI $2E                  ; 0FC8 +С
    BANK                      ; 0FCA УСП
    CALL copy_pointer         ; 0FCB ПВ
    JMP select_console_token_12 ; 0FCD БП
    .byte $00, $00            ; 0FCF unclassified
    .byte $00, $00, $00, $00, $00, $00, $00, $00 ; 0FD1 unclassified
    .byte $00, $00, $00       ; 0FD9 unclassified

; Observed from $0F6E. See cold-recall.
; Entry · RECALL in state one restores pointer seventeen into fifteen, then copies fifteen to two in П9. Clear pointer_flag and report 0014. Other states use $0FEB, where SUBK 1 tests the low nibble before the alternate recall path.
recall_editor_position:
    ADD [interpreter_state]   ; 0FDC +Я
    XORI $01                  ; 0FDE ДС
    BNW1 recall_outside_editor ; 0FE0 УП0
    CALL restore_line_start   ; 0FE2 ПВ · edit-recall
    ADDI (15 << 4) | 2        ; 0FE4 +С
    BANK                      ; 0FE6 УСП
    CALL copy_pointer         ; 0FE7 ПВ
    JMP reset_recall_flag     ; 0FE9 БП

recall_outside_editor:
    ADD [interpreter_state]   ; 0FEB +Я
    SUBK 1                    ; 0FED −К
    BW1 report_console_code_27 ; 0FEE УП1
    ADDI $0C                  ; 0FF0 +С
    CALL select_diagnostic_token ; 0FF2 ПВ
    BANK                      ; 0FF4 УСП
    CALL relocate_edit_buffer ; 0FF5 ПВ
    CALL restore_line_start   ; 0FF7 ПВ
    JMP route_workspace_command ; 0FF9 БП

; Entry · The copy in П9 returns zero. Allow the next display request to compare pointers two and fourteen at $10DB.
reset_recall_flag:
    ST [pointer_flag]         ; 0FFB ↑Я
    JMP announce_recall       ; 0FFD БП
    .byte $38                 ; 0FFF unclassified
