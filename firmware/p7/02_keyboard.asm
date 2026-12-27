; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Keyboard contacts, tagged function keys and initial line state
; ==============================================================

; Focus · Keyboard exchange · Separate the status transaction from the received key.
.org $0200
; The table is dense. S1–S91 use their zero-based positions.
; S107 follows them at index $5B. Only S17–S75 need a second row.
; Their shifted forms use $5C–$96. No ordinary key indexes $0297.
; S92–S106 bypass this table in both registers. See $04B7.
; The keyboard matrix check exercises every position on both models.
; Compare the two full rows at trainer $0E00 and $0E80.
    .iskra "0123456789.-+/*"  ; 0200 numeric keys
    .iskra " ;1234567890-:.,/ " ; 020F punctuation and number row
    .byte expand_assign, expand_sign, expand_sin, expand_cos, expand_tan, expand_arc, expand_hip ; 0221
    .byte expand_ln, expand_exp, '(', ')' ; 0228
    .iskra "ЙЦУКЕНГШЩЗХ"      ; 022C Cyrillic letters
    .iskra "ФЫВАПРОЛДЖЭ"      ; 0237
    .iskra "ЧСМИТЬБЮЯ"        ; 0242
    .byte expand_program, expand_run, expand_reset, $14, expand_controls, $11, $1F ; 024B
    .byte $1A, $12, expand_edit, $0B, expand_back, $08, $0A ; 0252
    .byte expand_forward, $09, $00 ; 0259
    .byte '+', '!', '"', '#', $24, '%', '&' ; 025C
    .byte $27, '(', ')', expand_pi, '=', '*', '>' ; 0263
    .byte '<', '?', '-', expand_assign, expand_sign, expand_sin, expand_cos ; 026A
    .byte expand_tan, expand_gr, expand_rg, expand_abs, expand_int, '^' ; 0271
    .byte expand_sqrt, 'J', expand_loop, 'U', 'K', expand_select, 'N' ; 0277
    .byte 'G', '[', ']', 'Z', expand_hex, 'F', expand_output ; 027E
    .byte expand_input, 'Y', expand_jump, 'R', 'O', 'L', 'D' ; 0285
    .byte 'V', ' ', expand_print, 'S', expand_string, 'I', expand_stop ; 028C
    .byte ' ', ' ', 'W', 'Q'  ; 0293

; observed · Send the selector at $60 and read the keyboard response
exchange_keyboard_status:
    ST A2                     ; 0297 ↑А
    ADD [expression_cell]     ; 0298 +Я
    XCHG                      ; 029A Обмен
    ST A2                     ; 029B ↑А
    CALL keyboard_transfer    ; 029C ПВ
    XORI $02                  ; 029E ДС
    BW1 .verify_keyboard_reply ; 02A0 УП1
    ADD.L A2                  ; 02A2 +МА
    XORI $06                  ; 02A3 ДС
    BNW1 reject_keyboard_missing ; 02A5 УП0

.verify_keyboard_reply:
    ADDI $0D                  ; 02A7 +С
    CALL keyboard_transfer    ; 02A9 ПВ
    XORI $01                  ; 02AB ДС
    BNW1 reject_keyboard_missing ; 02AD УП0
    ADDK 4                    ; 02AF +К
    CALL keyboard_transfer    ; 02B0 ПВ
    DISPATCH $02              ; 02B2 ПК
    .byte $FB, $AF            ; 02B4 unclassified
    .byte lo(receive_into_a5) ; 02B6 dispatch offset

; observed · Exchange the input latch into A5
receive_into_a5:
    XCHG                      ; 02B7 Обмен
    ST A5                     ; 02B8 ↑А
    RET                       ; 02B9 ВВ

; observed · Keyboard input via IO
keyboard_transfer:
    IO                        ; 02BA Вызов
    ST A2                     ; 02BB ↑А
    BNW1 reject_keyboard_missing ; 02BC УП0
    ADD.L A2                  ; 02BE +МА
    RET                       ; 02BF ВВ
    .byte $3F, $3F, $3F, $3F, $3F, $3F, $3F ; 02C0 unclassified

; observed · Test bits zero and one of the editor status byte
check_editor_flags:
    ADD [editor_flags]        ; 02C7 +Я
    ANDI $01                  ; 02C9 ∧
    BNW1 resume_input_translation ; 02CB УП0
    ADD [editor_flags]        ; 02CD +Я
    ANDI $02                  ; 02CF ∧
    BW1 .check_saved_editor_state ; 02D1 УП1
    CALL restore_statement_context ; 02D3 ПВ

.check_saved_editor_state:
    ADD [editor_flags]        ; 02D5 +Я
    ANDI $04                  ; 02D7 ∧
    BW1 .done                 ; 02D9 УП1
    CALL restore_math_registers ; 02DB ПВ ?

.done:
    RET                       ; 02DD ВВ

; Contract · Called from $0473 with ACC zero, B4 in $00–$96 and the raw contact in A5. Add the compact index, then share the return at $02E1. B4 is intact. The caller tests bit seven of the translated result.
translate_b4_key:
    ADD key_index             ; 02DE +В

; Contract · Use ACC as a page-two offset, store the byte in A5 and return ACC zero. A set high bit selects an expansion through the $0400 directory. Compare trainer $0E6C, which returns the byte in ACC.
key_lookup:
    TABLE                     ; 02DF ТАБ
    ST key_character          ; 02E0 ↑А
    RET                       ; 02E1 ВВ

; observed · Store ACC at $EF before initializing BA and the tail pointers
save_status_and_load_tail:
    ST [line_state]           ; 02E2 ↑Я

; observed · Copy the tail bounds from $5B and $5C and enter the line setter with one
load_tail_pointers:
    ST BC                     ; 02E4 ↑В
    ST B8                     ; 02E5 ↑В
    ADD [ram_limit]           ; 02E6 +Я
    ST BA                     ; 02E8 ↑В
    ADD BA                    ; 02E9 +В
    ST A6                     ; 02EA ↑А
    ADD [tail_low]            ; 02EB +Я
    ST B6                     ; 02ED ↑В
    ADD [tail_high]           ; 02EE +Я
    ST B0                     ; 02F0 ↑В
    ADD B6                    ; 02F1 +В
    ST B7                     ; 02F2 ↑В
    ADD B0                    ; 02F3 +В
    ST BB                     ; 02F4 ↑В
    ADDK 1                    ; 02F5 +К

; observed · Store ACC as line_low, then store zero as line_high
; Contract · RAM[$4E] ← ACC, RAM[$4F] ← 0. Direct calls and fallthrough supply different initial values.
set_line_number:
    ST [line_low]             ; 02F6 ↑Я
    ST [line_high]            ; 02F8 ↑Я
    RET                       ; 02FA ВВ

reject_keyboard_missing:
    CALL report_keyboard_missing ; 02FB ПВ ?

resume_input_translation:
    CALL finish_input_translation ; 02FD ПВ · p7-291
    .byte $00                 ; 02FF unclassified
