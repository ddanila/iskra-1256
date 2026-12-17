; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0D00

; Traced | reads $26,$27,$28,$38 | writes $26,$27,$28
call_0A00_0D00:
    CALL lookup_0A00          ; 0D00 ПВ
    ST B6                     ; 0D02 ↑В
    ADD [$38]                 ; 0D03 +Я
    XORI $00                  ; 0D05 ДС
    BW1 branch_0D10           ; 0D07 УП1
    ADD B6                    ; 0D09 +В
    XORI $27                  ; 0D0A ДС
    BNW1 branch_0D10          ; 0D0C УП0
    ADDI $F9                  ; 0D0E +С

branch_0D10:
    ADD B6                    ; 0D10 +В
    CALL store_b5_0C59        ; 0D11 ПВ
    ADD B8                    ; 0D13 +В
    ADDK.ST 1                 ; 0D14 +К↑
    ADD B7                    ; 0D15 +В
    SUBK.ST 1                 ; 0D16 −К↑
    SUB B7                    ; 0D17 −В
    BNW1 call_0A00_0D00       ; 0D18 УП0
    DISPATCH $0C              ; 0D1A ПК
    .byte lo(case_0CC0)       ; 0D1C dispatch offsets
    .byte $24, $60, $20, $02, $2C, $00, $25, $60 ; 0D1D unclassified
    .byte $2F, $00            ; 0D25 unclassified

; Static candidate
sub_0D27:
    ADDK 1                    ; 0D27 +К ?
    CALL select_crt           ; 0D28 ПВ ?
    ADD [$55]                 ; 0D2A +Я ?
    ST B5                     ; 0D2C ↑В ?

loop_0D2D:
    SUB B5                    ; 0D2D −В ?
    BW2 branch_0D38           ; 0D2E УП2 ?
    ADDI $0A                  ; 0D30 +С ?
    CALL select_crt           ; 0D32 ПВ ?
    ADD B5                    ; 0D34 +В ?
    SUBK.ST 1                 ; 0D35 −К↑ ?
    JMP loop_0D2D             ; 0D36 БП ?

branch_0D38:
    ADD [$53]                 ; 0D38 +Я ?
    ST B5                     ; 0D3A ↑В ?

loop_0D3B:
    SUB B5                    ; 0D3B −В ?
    BW2 branch_0D46           ; 0D3C УП2 ?
    ADDI $09                  ; 0D3E +С ?
    CALL select_crt           ; 0D40 ПВ ?
    ADD B5                    ; 0D42 +В ?
    SUBK.ST 1                 ; 0D43 −К↑ ?
    JMP loop_0D3B             ; 0D44 БП ?

branch_0D46:
    RET                       ; 0D46 ВВ ?
    .byte $11, $0C, $12, $3B  ; 0D47 unclassified

; Traced | reads $1C,$2A,$41 | writes $1C
sub_0D4B:
    ADD BA                    ; 0D4B +В
    ST A4                     ; 0D4C ↑А
    ADD.H A4                  ; 0D4D +СА
    ST A4                     ; 0D4E ↑А
    ADD [$41]                 ; 0D4F +Я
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
    ADDI $30                  ; 0D5C +С
    CALL store_b5_0C59        ; 0D5E ПВ
    ADD BA                    ; 0D60 +В
    ANDI $38                  ; 0D61 ∧
    ST A4                     ; 0D63 ↑А
    ADD A4                    ; 0D64 +А
    ADD A4                    ; 0D65 +А
    ST A4                     ; 0D66 ↑А
    ADD.H A4                  ; 0D67 +СА
    ADDI $30                  ; 0D68 +С
    CALL store_b5_0C59        ; 0D6A ПВ
    ADD BA                    ; 0D6C +В
    ANDI $07                  ; 0D6D ∧
    ADDI $30                  ; 0D6F +С
    CALL store_b5_0C59        ; 0D71 ПВ
    RET                       ; 0D73 ВВ
    .byte $38, $38            ; 0D74 unclassified

; Traced | writes $1A,$2A,$41
store_ba_0D76:
    ST BA                     ; 0D76 ↑В
    ST A2                     ; 0D77 ↑А
    ST [$41]                  ; 0D78 ↑Я
    RET                       ; 0D7A ВВ

; Static candidate | reads 8 addresses | writes $1C,$1D,$5A
sub_0D7B:
    ADD [pointer_1_low]       ; 0D7B +Я ?
    ST BA                     ; 0D7D ↑В ?
    CALL sub_1115             ; 0D7E ПВ ?
    JMP branch_0D84           ; 0D80 БП ?

; Static candidate | reads 8 addresses | writes $1C,$1D,$5A
call_0D76_0D82:
    CALL store_ba_0D76        ; 0D82 ПВ ?

branch_0D84:
    ADDI $DE                  ; 0D84 +С ?
    ST B6                     ; 0D86 ↑В ?
    JMP branch_0D8F           ; 0D87 БП ?

; Traced | reads 8 addresses | writes $1C,$1D,$26,$5A
call_0D76_0D89:
    CALL store_ba_0D76        ; 0D89 ПВ
    ADD BA                    ; 0D8B +В
    ADDI $BD                  ; 0D8C +С
    ST B6                     ; 0D8E ↑В

branch_0D8F:
    ADD [$53]                 ; 0D8F +Я
    ST A5                     ; 0D91 ↑А
    CALL sub_0CA5             ; 0D92 ПВ
    ADDI $21                  ; 0D94 +С
    CALL store_b5_0C59        ; 0D96 ПВ
    ADD [$41]                 ; 0D98 +Я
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
    ADDI $30                  ; 0DA6 +С
    CALL store_b5_0C59        ; 0DA8 ПВ
    CALL sub_0D4B             ; 0DAA ПВ
    CALL sub_12BB             ; 0DAC ПВ
    ADD B6                    ; 0DAE +В
    CALL call_0B6F_0CE7       ; 0DAF ПВ
    ADD [$5A]                 ; 0DB1 +Я
    SUBK 1                    ; 0DB3 −К
    BNW1 branch_0DBB          ; 0DB4 УП0
    BANK                      ; 0DB6 УСП ?
    CALL sub_2100             ; 0DB7 ПВ ?
    JMP branch_0DC8           ; 0DB9 БП ?

branch_0DBB:
    SUB A2                    ; 0DBB −А
    BW1 branch_0DC8           ; 0DBC УП1
    ST B0                     ; 0DBE ↑В ?
    ADD BF                    ; 0DBF +В ?
    XORI $21                  ; 0DC0 ДС ?
    BW1 branch_0DC8           ; 0DC2 УП1 ?
    ST B0                     ; 0DC4 ↑В ?
    ADD BF                    ; 0DC5 +В ?
    CALL store_b6_0CAE        ; 0DC6 ПВ ?

branch_0DC8:
    ST [$5A]                  ; 0DC8 ↑Я
    CALL sub_0CA5             ; 0DCA ПВ
    SUB A2                    ; 0DCC −А
    BNW1 branch_0DDE          ; 0DCD УП0
    ADD [$31]                 ; 0DCF +Я
    ADDI $FE                  ; 0DD1 +С
    BW2 branch_0DE9           ; 0DD3 УП2
    ADDK 3                    ; 0DD5 +К
    SUB BA                    ; 0DD6 −В
    BW2 branch_0DE9           ; 0DD7 УП2
    ADD BA                    ; 0DD9 +В ?
    XORI $0C                  ; 0DDA ДС ?
    BW1 branch_0DE9           ; 0DDC УП1 ?

branch_0DDE:
    ADD A5                    ; 0DDE +А ?
    ST [$53]                  ; 0DDF ↑Я ?
    ADD [$55]                 ; 0DE1 +Я ?
    SUBK.ST 2                 ; 0DE3 −К↑ ?
    CALL sub_0D27             ; 0DE4 ПВ ?
    ADDK 1                    ; 0DE6 +К ?
    ST [$61]                  ; 0DE7 ↑Я ?

branch_0DE9:
    RET                       ; 0DE9 ВВ
    .byte $38, $26, $3B       ; 0DEA unclassified

; Traced
sub_0DED:
    ADDI $0D                  ; 0DED +С
    CALL store_b0_09F1        ; 0DEF ПВ
    ADDI $0A                  ; 0DF1 +С
    CALL store_b0_09F1        ; 0DF3 ПВ
    RET                       ; 0DF5 ВВ

; Static candidate
sub_0DF6:
    ADD [$5C]                 ; 0DF6 +Я ?
    SUBK 1                    ; 0DF8 −К ?
    BW2 branch_0DFF           ; 0DF9 УП2 ?
    ADDI $20                  ; 0DFB +С ?
    CALL store_b0_09F1        ; 0DFD ПВ ?

branch_0DFF:
    RET                       ; 0DFF ВВ ?

.org $0E00
    .byte $30, $31, $32, $33, $34, $35, $36, $37 ; 0E00 lookup
    .byte $38, $39, $2E, $2D, $2B, $2F, $2A, $20 ; 0E08 lookup
    .byte $3B                 ; 0E10 lookup
    .byte $31, $32, $33, $34, $35, $36, $37, $38 ; 0E11 unclassified
    .byte $39, $30, $2D, $3A, $2E ; 0E19 unclassified
    .byte $2C                 ; 0E1E lookup
    .byte $2F, $5F, $EC, $04, $02, $01, $0A, $08 ; 0E1F unclassified
    .byte $10, $09, $11       ; 0E27 unclassified
    .byte $28, $29            ; 0E2A lookup
    .byte $6A, $63, $75, $4B, $45, $48, $67, $7B ; 0E2C unclassified
    .byte $7D, $7A, $58, $66, $79, $42, $41, $70 ; 0E34 unclassified
    .byte $50, $4F, $6C, $64, $76, $7C, $7E, $43 ; 0E3C unclassified
    .byte $4D, $69, $54, $78, $62, $60, $71, $05 ; 0E44 unclassified
    .byte $06, $03, $07, $0E, $0C ; 0E4C unclassified
    .byte $21                 ; 0E51 lookup
    .byte $0D                 ; 0E52 unclassified
    .byte $0F                 ; 0E53 lookup
    .byte $0B                 ; 0E54 unclassified
    .byte $D1, $D3            ; 0E55 lookup
    .byte $FC                 ; 0E57 unclassified
    .byte $E6, $E4, $E9       ; 0E58 lookup
    .byte $F8, $F9, $EB       ; 0E5B unclassified
    .byte $DC, $FA            ; 0E5E lookup
    .byte $EE, $EF            ; 0E60 unclassified
    .byte $ED, $E0, $D4, $E3  ; 0E62 lookup
    .byte $DB                 ; 0E66 unclassified
    .byte $FB, $E2, $DD, $D0  ; 0E67 lookup
    .byte $12                 ; 0E6B unclassified

; Traced
lookup_0E6C:
    TABLE                     ; 0E6C ТАБ
    RET                       ; 0E6D ВВ

; Traced | writes 13 addresses
store_35_0E6E:
    ST [$35]                  ; 0E6E ↑Я
    ST [$36]                  ; 0E70 ↑Я
    ST [$37]                  ; 0E72 ↑Я
    ST [$5E]                  ; 0E74 ↑Я
    ST [$64]                  ; 0E76 ↑Я
    ST [$38]                  ; 0E78 ↑Я
    ST [$60]                  ; 0E7A ↑Я
    ADDI $0F                  ; 0E7C +С
    JMP branch_0EEC           ; 0E7E БП
    .byte $30, $31, $32, $33, $34, $35, $36, $37 ; 0E80 unclassified
    .byte $38, $39, $2E, $2D, $2B, $2F, $2A, $20 ; 0E88 unclassified
    .byte $2B, $E8, $D9, $23  ; 0E90 unclassified
    .byte $24                 ; 0E94 lookup
    .byte $D7, $D8            ; 0E95 unclassified
    .byte $27                 ; 0E97 lookup
    .byte $28, $29, $EA       ; 0E98 unclassified
    .byte $3D                 ; 0E9B lookup
    .byte $2A                 ; 0E9C unclassified
    .byte $3E, $3C            ; 0E9D lookup
    .byte $3F, $5F, $EC, $04, $02, $01, $0A, $08 ; 0E9F unclassified
    .byte $10, $09, $11, $28, $29, $4A ; 0EA7 unclassified
    .byte $43, $55, $4B, $45, $4E, $47 ; 0EAD lookup
    .byte $5B, $5D            ; 0EB3 unclassified
    .byte $5A, $48, $46, $59, $57, $41, $50, $52 ; 0EB5 lookup
    .byte $4F, $4C, $44, $56  ; 0EBD lookup
    .byte $D5, $D6            ; 0EC1 unclassified
    .byte $53, $4D, $49, $54, $58, $42 ; 0EC3 lookup
    .byte $40                 ; 0EC9 unclassified
    .byte $51                 ; 0ECA lookup
    .byte $05, $06, $03, $07, $0E, $0C, $21, $0D ; 0ECB unclassified
    .byte $0F, $0B, $D1, $D3, $D2 ; 0ED3 unclassified
    .byte $E7, $E5            ; 0ED8 lookup
    .byte $E9, $F7, $F0, $F2, $F1, $F3 ; 0EDA unclassified
    .byte $F4, $F5            ; 0EE0 lookup
    .byte $F6                 ; 0EE2 unclassified
    .byte $E1                 ; 0EE3 lookup
    .byte $D4, $E3, $DB, $DA, $E2, $DD, $D0, $12 ; 0EE4 unclassified

branch_0EEC:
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

.org $0F00
    .byte $16, $00, $2F, $0E, $00, $00, $6D, $6D ; 0F00 unclassified
    .byte $6C, $6D            ; 0F08 unclassified

loop_0F0A:
    ADDI $15                  ; 0F0A +С ?
    CALL call_0D76_0D82       ; 0F0C ПВ ?

loop_0F0E:
    ST [$60]                  ; 0F0E ↑Я ?

; observed · Trainer five-instruction polling loop
; Traced | reads $2F,$31,$60,$61 | writes $2F
keyboard_poll:
    POLL                      ; 0F10 Опрос
    BW2 key_ready             ; 0F11 УП2
    ADD [$60]                 ; 0F13 +Я
    SUBK 1                    ; 0F15 −К
    BNW1 keyboard_poll        ; 0F16 УП0

; Traced
dispatch_0F18:
    DISPATCH $15              ; 0F18 ПК
    .byte lo(case_15F0)       ; 0F1A dispatch offsets
    .byte $6C                 ; 0F1B unclassified

loop_0F1C:
    ADDK 1                    ; 0F1C +К ?
    ADDK 2                    ; 0F1D +К ?
    ADDK 2                    ; 0F1E +К ?
    ADDI $08                  ; 0F1F +С ?
    CALL call_0D76_0D89       ; 0F21 ПВ ?
    JMP loop_0F0E             ; 0F23 БП ?

; observed · Taken branch at 0F11 calls 0C00
key_ready:
    CALL read_keyboard        ; 0F25 ПВ
    ST BF                     ; 0F27 ↑В
    ADD [$61]                 ; 0F28 +Я
    SUBK 1                    ; 0F2A −К
    BNW1 branch_0F44          ; 0F2B УП0
    ST [$61]                  ; 0F2D ↑Я ?
    ADDI $0D                  ; 0F2F +С ?
    CALL select_crt           ; 0F31 ПВ ?
    ADDI $0A                  ; 0F33 +С ?
    CALL select_crt           ; 0F35 ПВ ?
    ADDI $1B                  ; 0F37 +С ?
    ST A0                     ; 0F39 ↑А ?

loop_0F3A:
    ADDI $20                  ; 0F3A +С ?
    CALL select_crt           ; 0F3C ПВ ?
    ADD A0                    ; 0F3E +А ?
    SUBK.ST 1                 ; 0F3F −К↑ ?
    BW2 loop_0F3A             ; 0F40 УП2 ?
    CALL sub_0D27             ; 0F42 ПВ ?

branch_0F44:
    ADD [$60]                 ; 0F44 +Я
    SUBK 1                    ; 0F46 −К
    BW1 loop_0F1C             ; 0F47 УП1
    ADD BF                    ; 0F49 +В
    CALL lookup_0E6C          ; 0F4A ПВ
    ST BF                     ; 0F4C ↑В
    ADDI $1F                  ; 0F4D +С
    SUB BF                    ; 0F4F −В
    BW2 branch_0F65           ; 0F50 УП2
    ADD [$31]                 ; 0F52 +Я
    DISPATCH $0F              ; 0F54 ПК
    .byte lo(case_0F5B)       ; 0F56 dispatch offsets
    .byte $5B, $07            ; 0F57 unclassified
    .byte lo(case_0F60)       ; 0F59 dispatch offsets
    .byte $07                 ; 0F5A unclassified

; Traced | reads $5E
case_0F5B:
    ADD [$5E]                 ; 0F5B +Я
    SUBK 1                    ; 0F5D −К
    BW1 loop_0F0A             ; 0F5E УП1

; Traced | reads $2F | writes $50
case_0F60:
    ADD BF                    ; 0F60 +В
    ST [$50]                  ; 0F61 ↑Я
    JMP dispatch_0F18         ; 0F63 БП

branch_0F65:
    ADDI $0B                  ; 0F65 +С
    SUB BF                    ; 0F67 −В
    BW2 branch_0F6D           ; 0F68 УП2
    DISPATCH $10              ; 0F6A ПК
    .byte lo(case_1009)       ; 0F6C dispatch offsets

branch_0F6D:
    ADD BF                    ; 0F6D +В ?
    DISPATCH $0F              ; 0F6E ПК ?
    .byte $38, $7C, $8B, $99, $99, $99, $99, $99 ; 0F70 unclassified
    .byte $B7, $BC, $C3, $DC, $6C, $0D, $89, $30 ; 0F78 unclassified
    .byte $22, $F2, $6C, $25, $38, $31, $02, $8A ; 0F80 unclassified
    .byte $30, $25, $FC, $6D, $0D, $89 ; 0F88 unclassified

; Traced
case_0F8E:
    BANK                      ; 0F8E УСП
    CALL sub_26D9             ; 0F8F ПВ
    ADDI $2F                  ; 0F91 +С
    BANK                      ; 0F93 УСП
    CALL copy_pointer         ; 0F94 ПВ
    DISPATCH $23              ; 0F96 ПК
    .byte lo(case_2381)       ; 0F98 dispatch offsets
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
