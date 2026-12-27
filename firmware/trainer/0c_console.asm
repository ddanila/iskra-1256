; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Keyboard input, CRT output, printer echo and token expansion
; ============================================================

; Focus · Console devices · Follow keyboard input and CRT selection separately.
.org $0C00

; The reset path calls here too. A wait at $0C06 does not retire until a reply.
; Contract · ACC zero. Select device 1, read command 4 into B1, acknowledge with 2 and rearm with $0D. Return the key byte in ACC with B0 holding the last reply. The ADD B1 sets the final carries. No page change.
read_keyboard:
    ADDK keyboard_device      ; 0C00 +К
    XCHG                      ; 0C01 Обмен
    ST B0                     ; 0C02 ↑В
    IO                        ; 0C03 Вызов
    ST B0                     ; 0C04 ↑В
    ADDK query_ready          ; 0C05 +К
    IO                        ; 0C06 Вызов
    XCHG                      ; 0C07 Обмен
    ST B1                     ; 0C08 ↑В
    ADDK acknowledge_key      ; 0C09 +К
    IO                        ; 0C0A Вызов
    ST B0                     ; 0C0B ↑В
    ADDI $0D                  ; 0C0C +С
    IO                        ; 0C0E Вызов
    ST B0                     ; 0C0F ↑В
    ADD B1                    ; 0C10 +В
    RET                       ; 0C11 ВВ

; inferred · Device 5 selection at 0C14 and 0C1F
; Contract · Stage ACC in B0, clear B4 and select the CRT through the shared device routine.
select_crt:
    ST B0                     ; 0C12 ↑В
    ST B4                     ; 0C13 ↑В
    ADDI crt_device           ; 0C14 +С
    JMP select_device         ; 0C16 БП

; The carriage return and line feed at $09F9 make separate selections.
; Contract · Stage the character in B0 and one in B4. Select device 12 through the shared CRT code. $1FC6 can clear the command bias. A missing reply or status zero reports 0142 without sending the byte. Return zero to the original caller.
select_printer:
    ST B0                     ; 0C18 ↑В
    ADDK 1                    ; 0C19 +К
    ST B4                     ; 0C1A ↑В
    ADDI printer_device       ; 0C1B +С

; observed · Exchange output and issue device selection
; Contract · ACC selects the device. XCHG moves it to OUT and saves the previous IN in B1. IO command zero sets W1 for a reply. A reply continues through $1FC6 to the status poll. Silence clears the printer settings. Both paths use the original caller’s return slot.
select_device:
    XCHG                      ; 0C1D Обмен
    ST B1                     ; 0C1E ↑В
    IO                        ; 0C1F Вызов
    BNW1 disable_printer_echo ; 0C20 УП0
    CALL prepare_printer_command ; 0C22 ПВ
; Entry · The command preparer returns with ACC zero. A busy reply loops here. Do not select the device again.
poll_device_status:
    ADDK query_ready          ; 0C24 +К

; observed · Poll command 4
; Contract · With command four in ACC, read the selected device. Status zero enters the fault handler. One repeats the poll. Two sends B0. Neither busy nor ready consumes another return slot.
read_output_status:
    IO                        ; 0C25 Вызов
    DISPATCH $0C              ; 0C26 ПК
    .byte lo(disable_printer_echo) ; 0C28 fault
    .byte lo(poll_device_status) ; 0C29 busy
    .byte lo(send_output_character) ; 0C2A dispatch offset

; observed · Exchange the character and issue command nine plus B4
; Contract · ACC zero, B0 the seven-bit code. Full carry on $5F minus B0 passes codes through $5F unchanged. Otherwise add $80 for the upper alphabet. Move the result to OUT, issue command nine plus B4 and return zero with the reply in B0.
send_output_character:
    ADDI $5F                  ; 0C2B +С
    SUB B0                    ; 0C2D −В
    BW2 .send_device_byte     ; 0C2E УП2
    ADDI $80                  ; 0C30 +С

.send_device_byte:
    ADD B0                    ; 0C32 +В
    XCHG                      ; 0C33 Обмен
    ST B0                     ; 0C34 ↑В
    ADD B4                    ; 0C35 +В
    ADDI write_character      ; 0C36 +С

; The acknowledgement is saved in B0. Unlike П7 $314D no reply dispatch follows.
; Contract · Send OUT to the selected device. Command nine for the CRT, nine or ten in the recorded printer runs. Save the reply in B0 and return zero with the I/O flags.
write_selected_character:
    IO                        ; 0C38 Вызов
    ST B0                     ; 0C39 ↑В
    RET                       ; 0C3A ВВ

; Entry · Enter with zero from silence at $0C20 or status zero at $0C26. Clear printer_state and printer_echo, report octal 0142 on the CRT and clear console_mode. Direct WRITE resumes at $09FB. LIST returns to $0C4F with B6 changed by the diagnostic.
disable_printer_echo:
    ST [printer_state]        ; 0C3B ↑Я · printer-offline
    ST [printer_echo]         ; 0C3D ↑Я · printer-offline
    ADDI printer_missing      ; 0C3F +С · printer-offline
    CALL report_diagnostic    ; 0C41 ПВ · printer-offline
    ST [console_mode]         ; 0C43 ↑Я · printer-offline
    RET                       ; 0C45 ВВ · printer-offline

; observed · Check $62 before selecting the printer
; ACC supplies the character. Only printer_echo = 1 reaches select_printer. B1 is scratch.
; Contract · Save the character in B1. Test the low nibble of printer_echo with W1 after subtracting one. Zero bypasses the printer. One selects device 12. B0, B1 and B4 are scratch on that path. Both exits return ACC zero.
print_if_enabled:
.scope
.reg printer_byte, B1
    ST printer_byte           ; 0C46 ↑В
    ADD [printer_echo]        ; 0C47 +Я
    SUBK 1                    ; 0C49 −К
    BNW1 .done                ; 0C4A УП0
    ADD printer_byte          ; 0C4C +В
    CALL select_printer       ; 0C4D ПВ

.done:
    RET                       ; 0C4F ВВ

; observed · Send carriage return and line feed through the printer gate
; Contract · Send CR then LF through the echo gate. If CR fails, $0C3D clears the gate before LF. Return zero, with the same scratch registers as print_if_enabled.
print_newline:
    ADDI carriage_return      ; 0C50 +С
.endscope
    CALL print_if_enabled     ; 0C52 ПВ
    ADDI line_feed            ; 0C54 +С
    CALL print_if_enabled     ; 0C56 ПВ
    RET                       ; 0C58 ВВ

; observed · Test B5 for control characters before CRT output
; B5 holds the incoming character. The printable path advances the column
; modulo 64. Wrapping to zero emits a line ending.
; Contract · Save ACC in B5. Newline controls reset the column. Printable characters advance it modulo 64.
output_control_or_character:
.scope
.reg output_byte, B5
    ST output_byte            ; 0C59 ↑В
    ADD output_byte           ; 0C5A +В
    XORI $03                  ; 0C5B ДС
    BNW1 .check_line_feed     ; 0C5D УП0
    CALL print_newline        ; 0C5F ПВ
    ST [output_column]        ; 0C61 ↑Я
    ST [output_row]           ; 0C63 ↑Я

.send_control_to_crt:
    ADD output_byte           ; 0C65 +В
    CALL select_crt           ; 0C66 ПВ
.endscope

.done:
    RET                       ; 0C68 ВВ

.check_line_feed:
    ADD B5                    ; 0C69 +В
    XORI line_feed            ; 0C6A ДС
    BNW1 .check_cr            ; 0C6C УП0

.advance_output_row:
    ADDI $0A                  ; 0C6E +С
    CALL print_if_enabled     ; 0C70 ПВ
    ADD [output_row]          ; 0C72 +Я
    XORI $0F                  ; 0C74 ДС
; Line feeds still reach the CRT at row fifteen. Only the RAM
; row counter saturates. See index-shift and echo-before-busy.
    BW1 .reset_output_column  ; 0C76 УП1
    ADD [output_row]          ; 0C78 +Я
    ADDK.ST 1                 ; 0C7A +К↑
    JMP .send_control_to_crt  ; 0C7B БП

.check_cr:
    ADD B5                    ; 0C7D +В
    XORI carriage_return      ; 0C7E ДС
    BNW1 .print_character     ; 0C80 УП0
    ADDI carriage_return      ; 0C82 +С
    CALL print_if_enabled     ; 0C84 ПВ

.reset_output_column:
    ST [output_column]        ; 0C86 ↑Я
    JMP .send_control_to_crt  ; 0C88 БП

.print_character:
    ADD B5                    ; 0C8A +В
    CALL print_if_enabled     ; 0C8B ПВ
    ADD [output_column]       ; 0C8D +Я
    ADDK 1                    ; 0C8F +К
    ANDI column_mask          ; 0C90 ∧
    ST [output_column]        ; 0C92 ↑Я
    ADD B5                    ; 0C94 +В
    CALL select_crt           ; 0C95 ПВ
    ADD [output_column]       ; 0C97 +Я
    SUBK 1                    ; 0C99 −К
    BW2 .done                 ; 0C9A УП2
    ADDI line_feed            ; 0C9C +С
    ST B5                     ; 0C9E ↑В
    ADDI carriage_return      ; 0C9F +С
    CALL print_if_enabled     ; 0CA1 ПВ
    JMP .advance_output_row   ; 0CA3 БП

; observed · Output carriage return and line feed
emit_newline:
    ADDI carriage_return      ; 0CA5 +С
    CALL output_control_or_character ; 0CA7 ПВ
    ADDI line_feed            ; 0CA9 +С
    CALL output_control_or_character ; 0CAB ПВ
    RET                       ; 0CAD ВВ

; observed · Decode the character in B6 before output
; Contract · Save ACC in B6. Carry from adding $30 selects token expansion. The character path masks bit seven.
emit_encoded_character:
    ST B6                     ; 0CAE ↑В
    ADD B6                    ; 0CAF +В
; Adding $30 recognizes $D0 and above. Even $FD–FF get through
; when $211E sends memory contents past the end of a name.
    ADDI $30                  ; 0CB0 +С
    BW2 expand_console_token  ; 0CB2 УП2
    ADD B6                    ; 0CB4 +В
    ANDI magnitude_mask       ; 0CB5 ∧
    ST B6                     ; 0CB7 ↑В
    ADD B6                    ; 0CB8 +В
    XORI $21                  ; 0CB9 ДС
    BW1 newline_and_check_mode ; 0CBB УП1
    ADD B6                    ; 0CBD +В
    CALL output_control_or_character ; 0CBE ПВ

; Contract · After a character or token, mode one ends immediately. LINE ends at column zero. DISPLAY ends at row fifteen unless printer_echo is positive. Other modes return unchanged. All exits leave ACC zero.
check_console_mode:
    ADD [console_mode]        ; 0CC0 +Я
    XORI $01                  ; 0CC2 ДС
    BW1 .clear_console_mode   ; 0CC4 УП1
    ADD [console_mode]        ; 0CC6 +Я
    XORI $02                  ; 0CC8 ДС
    BNW1 .check_last_row_mode ; 0CCA УП0
    ADD [output_column]       ; 0CCC +Я
    XORI $00                  ; 0CCE ДС
    BW1 .clear_console_mode   ; 0CD0 УП1

.check_last_row_mode:
    ADD [console_mode]        ; 0CD2 +Я
    XORI $03                  ; 0CD4 ДС
    BNW1 .done                ; 0CD6 УП0
    ADD [output_row]          ; 0CD8 +Я
    XORI $0F                  ; 0CDA ДС
    BNW1 .done                ; 0CDC УП0
    ADD [printer_echo]        ; 0CDE +Я
    SUBK 1                    ; 0CE0 −К
; W2 reads the full subtraction. With LIST enabled keep DISPLAY
; active on the last row. Otherwise the next key must resume it.
    BW2 .done                 ; 0CE1 УП2

.clear_console_mode:
    ST [console_mode]         ; 0CE3 ↑Я

.done:
    RET                       ; 0CE5 ВВ

; observed · Use the code in B6 to initialize the console spelling loop.
expand_console_token:
    ADD B6                    ; 0CE6 +В

; observed · Fetch length into B7 and offset into B8. Check the output width before emitting.
; Contract · The token in ACC selects its width in B7 and offset in B8. Add width to column, then $BF. Full carry on that second add means at least 65 columns. Wrap before emitting the token and check LINE in П10 $0D1D.
prepare_token_output:
; After a fault during LIST, the nested diagnostic leaves B6 at
; $20. The length and offset come from $0BD5 and $0B1F.
    CALL read_token_length    ; 0CE7 ПВ
    ST token_remaining        ; 0CE9 ↑В
    CALL locate_token_text    ; 0CEA ПВ
    ST token_offset           ; 0CEC ↑В
    ADD [output_column]       ; 0CED +Я
    ADD token_remaining       ; 0CEF +В
    ADDI $BF                  ; 0CF0 +С
    BW2 .wrap_before_token    ; 0CF2 УП2
    DISPATCH $0D              ; 0CF4 ПК
    .byte lo(fetch_console_character) ; 0CF6 dispatch offset

.wrap_before_token:
    CALL emit_newline         ; 0CF7 ПВ
    DISPATCH $0D              ; 0CF9 ПК
    .byte lo(stop_line_after_wrap) ; 0CFB dispatch offset from $0CF9

newline_and_check_mode:
    CALL emit_newline         ; 0CFC ПВ
    JMP check_console_mode    ; 0CFE БП
