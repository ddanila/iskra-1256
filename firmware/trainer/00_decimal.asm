; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0000

; observed · Trainer cold start in circuit boot
; Traced | writes $20,$86
power_on:
    ST B0                     ; 0000 ↑В
    ST [$86]                  ; 0001 ↑Я

; observed · Inline table byte at 0005 selects 1640
boot_dispatch:
    DISPATCH $16              ; 0003 ПК
    .byte lo(boot_entry)      ; 0005 dispatch offsets
    .byte $00                 ; 0006 unclassified

loop_0007:
    ADD [A0]                  ; 0007 +(А)
    ST [A1]                   ; 0008 ↑(А)
    ADD A1                    ; 0009 +А
    ADDK.ST 1                 ; 000A +К↑
    ADD.L [A0]                ; 000B +М(А)
    ST.H [A2]                 ; 000C ↑С(А)
    ADD A2                    ; 000D +А
    ADDK.ST 1                 ; 000E +К↑

; Traced | reads 11 addresses | writes 19 addresses
sub_000F:
    ADD.H [A0]                ; 000F +С(А)
    ST.L [A2]                 ; 0010 ↑М(А)
    ADD A0                    ; 0011 +А
    ADDK.ST 1                 ; 0012 +К↑
    BNW1 loop_0007            ; 0013 УП0
    ST [A1]                   ; 0015 ↑(А)
    ST.H [A2]                 ; 0016 ↑С(А)
    RET                       ; 0017 ВВ
    .byte $58, $5E, $68, $A5, $A5, $A5 ; 0018 unclassified
    .byte $00                 ; 001E lookup
    .byte $A5, $26, $23, $27, $90, $12, $1C ; 001F unclassified
    .byte $7E                 ; 0026 lookup
    .byte $00, $07, $17, $07, $10, $11, $13 ; 0027 unclassified
    .byte $13                 ; 002E lookup
    .byte $12, $0C, $1C, $08, $00, $00, $10 ; 002F unclassified
    .byte $00                 ; 0036 lookup
    .byte $13, $55, $56, $38, $54, $54, $54, $50 ; 0037 unclassified
    .byte $52, $38, $38, $53, $51, $38, $38, $4E ; 003F unclassified
    .byte $4D, $4C, $4C, $4F, $53, $2E, $53, $A3 ; 0047 unclassified
    .byte $23, $47, $2F, $59, $24, $35, $21, $0F ; 004F unclassified
    .byte $23, $38, $26, $31, $01, $4D, $3B, $38 ; 0057 unclassified

; Traced | reads $1D,$21,$22 | writes 10 addresses
lookup_005F:
    ST.L A5                   ; 005F ↑МА
    ST.L A3                   ; 0060 ↑МА
    ADD.L A5                  ; 0061 +МА
    ADDI $18                  ; 0062 +С
    TABLE                     ; 0064 ТАБ
    ST B5                     ; 0065 ↑В
    ADD.L A5                  ; 0066 +МА
    ADDI $28                  ; 0067 +С
    TABLE                     ; 0069 ТАБ
    ST A4                     ; 006A ↑А
    ADD B1                    ; 006B +В
    SUBK.ST 1                 ; 006C −К↑
    ADD B2                    ; 006D +В
    ANDI $7F                  ; 006E ∧
    ADDI $C0                  ; 0070 +С
    ADDI $C1                  ; 0072 +С
    BW2 branch_0087           ; 0074 УП2
    ADD.L A5                  ; 0076 +МА
    XORI $03                  ; 0077 ДС
    BW1 branch_0081           ; 0079 УП1
    ADD.L A5                  ; 007B +МА
    XORI $05                  ; 007C ДС
    BNW1 branch_0087          ; 007E УП0
    ADDK 1                    ; 0080 +К ?

branch_0081:
    ADDI $19                  ; 0081 +С ?
    ST A4                     ; 0083 ↑А ?
    ORI $CA                   ; 0084 ∨ ?
    ST B5                     ; 0086 ↑В ?

branch_0087:
    ST A6                     ; 0087 ↑А
    ST A7                     ; 0088 ↑А
    ADD B2                    ; 0089 +В
    ANDI sign_bit             ; 008A ∧
    ADD.L A5                  ; 008C +МА
    ST [$35]                  ; 008D ↑Я
    ST [$37]                  ; 008F ↑Я
    ADDI $98                  ; 0091 +С
    ST B7                     ; 0093 ↑В

; Traced | reads $1A,$1D | writes $1A,$1D
call_01F3_0094:
    CALL lookup_01F3          ; 0094 ПВ
    ST.L A5                   ; 0096 ↑МА
    ORI $09                   ; 0097 ∨
    ADD.L A5                  ; 0099 +МА
    ST.L A2                   ; 009A ↑МА
    BNW1 branch_00F2          ; 009B УП0
    ADD.L A2                  ; 009D +МА
    ST.L A5                   ; 009E ↑МА
    ADD.L A2                  ; 009F +МА
    DISPATCH $02              ; 00A0 ПК
    .byte lo(case_0254), lo(case_02D7), lo(case_02DA), lo(call_01F3_02BA), lo(call_01F3_02E2), lo(case_02CC), lo(case_0280), lo(case_0209) ; 00A2 dispatch offsets
    .byte lo(case_0209)       ; 00AA dispatch offsets

; Traced
sub_00AB:
    PAGE                      ; 00AB УСМ
    CALL sub_099F             ; 00AC ПВ
    RET                       ; 00AE ВВ

; Traced | reads $1A | writes $1A
sub_00AF:
    ADD A2                    ; 00AF +А
    ANDI $F8                  ; 00B0 ∧
    ADD A2                    ; 00B2 +А
    ST A2                     ; 00B3 ↑А
    SUB.H A2                  ; 00B4 −СА
    BW1 branch_00CD           ; 00B5 УП1
    ADD.H A2                  ; 00B7 +СА
    ADD.H A2                  ; 00B8 +СА
    BNW1 branch_00C3          ; 00B9 УП0
    ADD.H A2                  ; 00BB +СА ?
    ADDK 4                    ; 00BC +К ?
    BNW1 branch_00C1          ; 00BD УП0 ?
    ADDI $FA                  ; 00BF +С ?

branch_00C1:
    ADDI $FA                  ; 00C1 +С ?

branch_00C3:
    SUB.H A2                  ; 00C3 −СА
    SUB.H A2                  ; 00C4 −СА
    ADDI $06                  ; 00C5 +С

loop_00C7:
    ADDI $FA                  ; 00C7 +С
    ADD A2                    ; 00C9 +А
    ST A2                     ; 00CA ↑А
    BNW1 loop_00C7            ; 00CB УП0

branch_00CD:
    RET                       ; 00CD ВВ

; observed · Set A0 to $0F as at П7 $1C1D
; Traced
begin_long_clear:
    ORI $07                   ; 00CE ∨

; observed · Set A0 to $08
; Traced
begin_short_clear:
    ADDK 1                    ; 00D0 +К

; observed · Set A0 to $07
; Traced | writes $18
begin_digit_clear:
    ADDI $07                  ; 00D1 +С
    ST A0                     ; 00D3 ↑А
    RET                       ; 00D4 ВВ

; observed · Isolate sign of B3 as at П7 $1C00
; Traced | reads $23 | writes $18
extract_sign:
    ADD B3                    ; 00D5 +В
    ANDI sign_bit             ; 00D6 ∧
    ST A0                     ; 00D8 ↑А
    SUB B3                    ; 00D9 −В

; Traced | reads $23
sub_00DA:
    ADD B3                    ; 00DA +В
    ANDI sign_bit             ; 00DB ∧

; Traced | reads $22,$23 | writes $22,$23,$24
sub_00DD:
    ADD B2                    ; 00DD +В
    ANDI sign_bit             ; 00DE ∧
    ST B4                     ; 00E0 ↑В
    ADD B2                    ; 00E1 +В
    ANDI $40                  ; 00E2 ∧
    ADD B2                    ; 00E4 +В
    ANDI $C0                  ; 00E5 ∧
    ADD B2                    ; 00E7 +В
    ST B2                     ; 00E8 ↑В
    ADD B3                    ; 00E9 +В
    ANDI $40                  ; 00EA ∧
    ADD B3                    ; 00EC +В
    ANDI $C0                  ; 00ED ∧
    ADD B3                    ; 00EF +В
    ST B3                     ; 00F0 ↑В
    RET                       ; 00F1 ВВ

branch_00F2:
    DISPATCH $02              ; 00F2 ПК
    .byte lo(case_020A)       ; 00F4 dispatch offsets

; Traced | reads $24,$25 | writes $25
case_00F5:
    SUB B4                    ; 00F5 −В
    BW2 branch_00FD           ; 00F6 УП2
    ADD B5                    ; 00F8 +В
    ADDK.ST 1                 ; 00F9 +К↑
    DISPATCH $02              ; 00FA ПК
    .byte lo(case_02DD)       ; 00FC dispatch offsets

branch_00FD:
    DISPATCH $02              ; 00FD ПК
    .byte lo(call_01F3_0267)  ; 00FF dispatch offsets
