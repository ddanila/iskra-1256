; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0200
    .byte $30, $31, $32, $33, $34, $35, $36, $37 ; 0200 lookup
    .byte $38, $39, $2E, $2D, $2B, $2F, $2A ; 0208 lookup
    .byte $20, $3B, $31, $32, $33, $34, $35, $36 ; 020F unclassified
    .byte $37, $38, $39, $30, $2D ; 0217 unclassified
    .byte $3A                 ; 021C lookup
    .byte $2E                 ; 021D unclassified
    .byte $2C, $2F, $20, $81, $82, $86, $87, $88 ; 021E lookup
    .byte $89, $8A, $85, $8C, $28, $29, $EA, $E3 ; 0226 lookup
    .byte $F5, $4B, $45, $48, $E7, $FB, $FD, $FA ; 022E lookup
    .byte $58, $E6, $F9, $42, $41, $F0, $50, $4F ; 0236 lookup
    .byte $EC, $E4, $F6, $FC, $FE, $43, $4D, $E9 ; 023E lookup
    .byte $54, $F8, $E2, $E0, $F1, $A3, $94, $A1 ; 0246 lookup
    .byte $14                 ; 024E unclassified
    .byte $B0, $11, $1F, $1A, $12, $93, $0B, $96 ; 024F lookup
    .byte $08, $0A, $97, $09, $00 ; 0257 lookup
    .byte $2B                 ; 025C unclassified
    .byte $21, $22            ; 025D lookup
    .byte $23, $24, $25, $26  ; 025F unclassified
    .byte $27                 ; 0263 lookup
    .byte $28, $29            ; 0264 unclassified
    .byte $80, $3D            ; 0266 lookup
    .byte $2A                 ; 0268 unclassified
    .byte $3E, $3C, $3F       ; 0269 lookup
    .byte $2D                 ; 026C unclassified
    .byte $81                 ; 026D lookup
    .byte $82, $86, $87, $88  ; 026E unclassified
    .byte $83, $84, $8B, $8D, $5E, $8E ; 0272 lookup
    .byte $4A                 ; 0278 unclassified
    .byte $90, $55            ; 0279 lookup
    .byte $4B                 ; 027B unclassified
    .byte $A5, $4E, $47, $5B  ; 027C lookup
    .byte $5D                 ; 0280 unclassified
    .byte $5A, $8F, $46, $A0, $95, $59, $A2, $52 ; 0281 lookup
    .byte $4F                 ; 0289 unclassified
    .byte $4C, $44, $56       ; 028A lookup
    .byte $20                 ; 028D unclassified
    .byte $A4, $53, $91, $49, $92 ; 028E lookup
    .byte $20, $20            ; 0293 unclassified
    .byte $57, $51            ; 0295 lookup

; observed · Send the selector at $60 and read the keyboard response
exchange_keyboard_status:
    ST A2                     ; 0297 ↑А
    ADD [$60]                 ; 0298 +Я
    XCHG                      ; 029A Обмен
    ST A2                     ; 029B ↑А
    CALL keyboard_transfer    ; 029C ПВ
    XORI $02                  ; 029E ДС
    BW1 .addi_0d              ; 02A0 УП1
    ADD.L A2                  ; 02A2 +МА
    XORI $06                  ; 02A3 ДС
    BNW1 raise_error_41       ; 02A5 УП0

.addi_0d:
    ADDI $0D                  ; 02A7 +С
    CALL keyboard_transfer    ; 02A9 ПВ
    XORI $01                  ; 02AB ДС
    BNW1 raise_error_41       ; 02AD УП0
    ADDK 4                    ; 02AF +К
    CALL keyboard_transfer    ; 02B0 ПВ
    DISPATCH $02              ; 02B2 ПК
    .byte $FB, $AF            ; 02B4 unclassified
    .byte lo(receive_into_a5)      ; 02B6 dispatch offset

; observed · Exchange the input latch into A5
receive_into_a5:
    XCHG                      ; 02B7 Обмен
    ST A5                     ; 02B8 ↑А
    RET                       ; 02B9 ВВ

; observed · Keyboard input via IO
; Traced | reads $1A | writes $1A | devices $01
keyboard_transfer:
    IO                        ; 02BA Вызов
    ST A2                     ; 02BB ↑А
    BNW1 raise_error_41       ; 02BC УП0
    ADD.L A2                  ; 02BE +МА
    RET                       ; 02BF ВВ
    .byte $3F, $3F, $3F, $3F, $3F, $3F, $3F ; 02C0 unclassified

; observed · Test bits zero and one of the editor status byte
check_editor_flags:
    ADD [editor_flags]        ; 02C7 +Я
    ANDI $01                  ; 02C9 ∧
    BNW1 resume_invoke_load_cell_6e_into_b2 ; 02CB УП0
    ADD [editor_flags]        ; 02CD +Я
    ANDI $02                  ; 02CF ∧
    BW1 .add_editor_flags     ; 02D1 УП1
    CALL begin_restore_work_position ; 02D3 ПВ

.add_editor_flags:
    ADD [editor_flags]        ; 02D5 +Я
    ANDI $04                  ; 02D7 ∧
    BW1 .done                 ; 02D9 УП1
    CALL load_saved_start_into_b0 ; 02DB ПВ ?

.done:
    RET                       ; 02DD ВВ

; observed · Translate the byte in B4 through the keyboard page
translate_b4_key:
    ADD B4                    ; 02DE +В

; observed · Translate input through a page table
key_lookup:
    TABLE                     ; 02DF ТАБ
    ST A5                     ; 02E0 ↑А
    RET                       ; 02E1 ВВ

; observed · Store ACC at $EF before initializing BA and the tail pointers
save_status_and_load_tail:
    ST [$EF]                  ; 02E2 ↑Я

; observed · Copy the tail bounds from $5B and $5C and enter the line setter with one
load_tail_pointers:
    ST BC                     ; 02E4 ↑В
    ST B8                     ; 02E5 ↑В
    ADD [ram_limit]           ; 02E6 +Я
    ST BA                     ; 02E8 ↑В
    ADD BA                    ; 02E9 +В
    ST A6                     ; 02EA ↑А
    ADD [$5B]                 ; 02EB +Я
    ST B6                     ; 02ED ↑В
    ADD [$5C]                 ; 02EE +Я
    ST B0                     ; 02F0 ↑В
    ADD B6                    ; 02F1 +В
    ST B7                     ; 02F2 ↑В
    ADD B0                    ; 02F3 +В
    ST BB                     ; 02F4 ↑В
    ADDK 1                    ; 02F5 +К

; observed · Store ACC as line_low, then store zero as line_high
set_line_number:
    ST [line_low]             ; 02F6 ↑Я
    ST [line_high]            ; 02F8 ↑Я
    RET                       ; 02FA ВВ

raise_error_41:
    CALL add_error_offset_41  ; 02FB ПВ ?

resume_invoke_load_cell_6e_into_b2:
    CALL invoke_load_cell_6e_into_b2 ; 02FD ПВ ?
    .byte $00                 ; 02FF unclassified
