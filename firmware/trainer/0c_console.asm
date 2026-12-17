; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Keyboard input, CRT output, printer echo and token expansion
; ============================================================

.org $0C00

; inferred · Called from 0F25, device 1 input through B1
; Recorded calls · changed on return B0, B1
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
; Recorded calls · changed on return B0, B1
select_crt:
    ST B0                     ; 0C12 ↑В
    ST B4                     ; 0C13 ↑В
    ADDI crt_device           ; 0C14 +С
    JMP select_device         ; 0C16 БП

; inferred · Load device twelve and select the printer command offset
select_printer:
    ST B0                     ; 0C18 ↑В ?
    ADDK 1                    ; 0C19 +К ?
    ST B4                     ; 0C1A ↑В ?
    ADDI printer_device       ; 0C1B +С ?

; observed · Exchange output and issue device selection
select_device:
    XCHG                      ; 0C1D Обмен
    ST B1                     ; 0C1E ↑В
    IO                        ; 0C1F Вызов
    BNW1 disable_printer_echo ; 0C20 УП0
    CALL dispatch_output_status ; 0C22 ПВ
    ADDK query_ready          ; 0C24 +К

; observed · Poll command 4
crt_status:
    IO                        ; 0C25 Вызов
    DISPATCH $0C              ; 0C26 ПК
    .byte $3B, $24            ; 0C28 unclassified
    .byte lo(send_output_character) ; 0C2A dispatch offset

; observed · Exchange the character and issue command nine plus B4
send_output_character:
    ADDI $5F                  ; 0C2B +С
    SUB B0                    ; 0C2D −В
    BW2 .add_b0               ; 0C2E УП2
    ADDI $80                  ; 0C30 +С

.add_b0:
    ADD B0                    ; 0C32 +В
    XCHG                      ; 0C33 Обмен
    ST B0                     ; 0C34 ↑В
    ADD B4                    ; 0C35 +В
    ADDI write_character      ; 0C36 +С

; observed · Device 5 command 9
crt_write:
    IO                        ; 0C38 Вызов
    ST B0                     ; 0C39 ↑В
    RET                       ; 0C3A ВВ

disable_printer_echo:
    ST [console_state]        ; 0C3B ↑Я ?
    ST [printer_echo]         ; 0C3D ↑Я ?
    ADDI $62                  ; 0C3F +С ?
    CALL editor_store_ba_and_clear_a2 ; 0C41 ПВ ?
    ST [console_mode]         ; 0C43 ↑Я ?
    RET                       ; 0C45 ВВ ?

; observed · Check $62 before selecting the printer
; ACC supplies the character. Only printer_echo = 1 reaches select_printer. B1 is scratch.
print_if_enabled:
    ST B1                     ; 0C46 ↑В
    ADD [printer_echo]        ; 0C47 +Я
    SUBK 1                    ; 0C49 −К
    BNW1 .done                ; 0C4A УП0
    ADD B1                    ; 0C4C +В ?
    CALL select_printer       ; 0C4D ПВ ?

.done:
    RET                       ; 0C4F ВВ

; observed · Send carriage return and line feed through the printer gate
; Recorded calls · changed on return B1
print_newline:
    ADDI carriage_return      ; 0C50 +С
    CALL print_if_enabled     ; 0C52 ПВ
    ADDI line_feed            ; 0C54 +С
    CALL print_if_enabled     ; 0C56 ПВ
    RET                       ; 0C58 ВВ

; observed · Test B5 for control characters before CRT output
; B5 holds the incoming character. The printable path advances the column
; modulo 64. Wrapping to zero emits a line ending.
output_control_or_character:
    ST B5                     ; 0C59 ↑В
    ADD B5                    ; 0C5A +В
    XORI $03                  ; 0C5B ДС
    BNW1 .compare_b5_with_0a  ; 0C5D УП0
    CALL print_newline        ; 0C5F ПВ
    ST [output_column]        ; 0C61 ↑Я
    ST [output_row]           ; 0C63 ↑Я

.add_b5:
    ADD B5                    ; 0C65 +В
    CALL select_crt           ; 0C66 ПВ

.done:
    RET                       ; 0C68 ВВ

.compare_b5_with_0a:
    ADD B5                    ; 0C69 +В
    XORI $0A                  ; 0C6A ДС
    BNW1 .compare_b5_with_0d  ; 0C6C УП0

.addi_0a:
    ADDI $0A                  ; 0C6E +С
    CALL print_if_enabled     ; 0C70 ПВ
    ADD [output_row]          ; 0C72 +Я
    XORI $0F                  ; 0C74 ДС
    BW1 .st_output_column     ; 0C76 УП1
    ADD [output_row]          ; 0C78 +Я
    ADDK.ST 1                 ; 0C7A +К↑
    JMP .add_b5               ; 0C7B БП

.compare_b5_with_0d:
    ADD B5                    ; 0C7D +В
    XORI $0D                  ; 0C7E ДС
    BNW1 .add                 ; 0C80 УП0
    ADDI carriage_return      ; 0C82 +С
    CALL print_if_enabled     ; 0C84 ПВ

.st_output_column:
    ST [output_column]        ; 0C86 ↑Я
    JMP .add_b5               ; 0C88 БП

.add:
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
    JMP .addi_0a              ; 0CA3 БП

; observed · Output carriage return and line feed
; Recorded calls · changed on return B0, B1, B5
emit_newline:
    ADDI carriage_return      ; 0CA5 +С
    CALL output_control_or_character ; 0CA7 ПВ
    ADDI line_feed            ; 0CA9 +С
    CALL output_control_or_character ; 0CAB ПВ
    RET                       ; 0CAD ВВ

; observed · Decode the character in B6 before output
emit_encoded_character:
    ST B6                     ; 0CAE ↑В
    ADD B6                    ; 0CAF +В
    ADDI $30                  ; 0CB0 +С
    BW2 expand_console_token  ; 0CB2 УП2
    ADD B6                    ; 0CB4 +В
    ANDI magnitude_mask       ; 0CB5 ∧
    ST B6                     ; 0CB7 ↑В
    ADD B6                    ; 0CB8 +В
    XORI $21                  ; 0CB9 ДС
    BW1 resume_emit_newline   ; 0CBB УП1
    ADD B6                    ; 0CBD +В
    CALL output_control_or_character ; 0CBE ПВ

; catalog-dryer · first entry from $0D1A with ACC $00
check_console_mode:
    ADD [console_mode]        ; 0CC0 +Я
    XORI $01                  ; 0CC2 ДС
    BW1 .st_console_mode      ; 0CC4 УП1
    ADD [console_mode]        ; 0CC6 +Я
    XORI $02                  ; 0CC8 ДС
    BNW1 .add_console_mode    ; 0CCA УП0
    ADD [output_column]       ; 0CCC +Я ?
    XORI $00                  ; 0CCE ДС ?
    BW1 .st_console_mode      ; 0CD0 УП1 ?

.add_console_mode:
    ADD [console_mode]        ; 0CD2 +Я
    XORI $03                  ; 0CD4 ДС
    BNW1 .done                ; 0CD6 УП0
    ADD [output_row]          ; 0CD8 +Я
    XORI $0F                  ; 0CDA ДС
    BNW1 .done                ; 0CDC УП0
    ADD [printer_echo]        ; 0CDE +Я ?
    SUBK 1                    ; 0CE0 −К ?
    BW2 .done                 ; 0CE1 УП2 ?

.st_console_mode:
    ST [console_mode]         ; 0CE3 ↑Я ?

.done:
    RET                       ; 0CE5 ВВ

; observed · Use the code in B6 to initialize the console spelling loop.
expand_console_token:
    ADD B6                    ; 0CE6 +В

; observed · Fetch length into B7 and offset into B8. Check the output width before emitting.
; Recorded calls · read before write B6 · changed on return B5, B6, B7, B8
prepare_token_output:
    CALL read_token_length    ; 0CE7 ПВ
    ST B7                     ; 0CE9 ↑В
    CALL locate_token_text    ; 0CEA ПВ
    ST B8                     ; 0CEC ↑В
    ADD [output_column]       ; 0CED +Я
    ADD B7                    ; 0CEF +В
    ADDI $BF                  ; 0CF0 +С
    BW2 .resume_emit_newline  ; 0CF2 УП2
    DISPATCH $0D              ; 0CF4 ПК
    .byte lo(fetch_console_character) ; 0CF6 dispatch offset

.resume_emit_newline:
    CALL emit_newline         ; 0CF7 ПВ ?
    DISPATCH $0D              ; 0CF9 ПК ?
    .byte $1D                 ; 0CFB unclassified

resume_emit_newline:
    CALL emit_newline         ; 0CFC ПВ
    JMP check_console_mode    ; 0CFE БП
