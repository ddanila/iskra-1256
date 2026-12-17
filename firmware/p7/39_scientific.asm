; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3900
    .byte $69, $7F, $0B, $E0, $E7, $93, $7B, $17 ; 3900 lookup
    .byte $09, $0A, $18, $74, $67, $A2, $8D, $EA ; 3908 lookup
    .byte $6B, $3C, $6B, $18, $6B, $18, $49, $CC ; 3910 lookup
    .byte $1A, $68, $7A, $57, $CA, $C6, $B2, $06 ; 3918 lookup
    .byte $95, $A7, $07, $CB, $60, $9F, $A2, $69 ; 3920 lookup
    .byte $E9, $7E, $12, $E7, $09, $E9, $9F, $E7 ; 3928 lookup
    .byte $34, $9E, $17, $9D, $9F, $A2, $E7, $3C ; 3930 lookup
    .byte $9F, $17, $9D, $DE, $7D, $37, $18, $59 ; 3938 lookup
    .byte $01, $BD, $58, $86, $26, $11, $98, $07 ; 3940 lookup
    .byte $8A, $01, $64, $7C  ; 3948 lookup
    .byte $01, $74, $6C       ; 394C unclassified
    .byte $01, $64, $79, $72, $70, $18, $70, $74 ; 394F lookup
    .byte $6C, $BB, $62, $69, $11, $78, $C6, $39 ; 3957 lookup
    .byte $72, $78, $11, $69, $6F, $07, $B7, $4B ; 395F lookup
    .byte $00, $B0, $1E, $66, $ED, $14, $68, $6D ; 3967 lookup
    .byte $48, $72, $60, $19, $61, $80, $47, $9B ; 396F lookup
    .byte $DF, $08, $88, $AE, $9F, $1E, $6C, $B7 ; 3977 lookup
    .byte $6F, $0E, $C7, $F0, $C0, $6E, $08, $F7 ; 397F lookup
    .byte $61, $E0, $93, $7B, $AE, $08, $F0, $B8 ; 3987 unclassified
    .byte $6B, $97, $E0, $94, $FE, $7B, $42, $74 ; 398F lookup
    .byte $87, $91, $07, $87, $11, $46, $90, $1B ; 3997 lookup
    .byte $DF, $89, $DB, $50, $88, $77, $C6, $9D ; 399F lookup
    .byte $86, $E1, $AE, $9D, $78, $71, $19, $7B ; 39A7 lookup
    .byte $26, $D1, $61, $85, $A2, $9B, $D5, $81 ; 39AF lookup
    .byte $16, $91, $74, $73, $86, $B3, $8A ; 39B7 lookup
    .byte $0C, $01            ; 39BE unclassified
    .byte $1C, $BC, $79, $BC, $64, $7C, $01, $14 ; 39C0 lookup
    .byte $67, $A2, $CA       ; 39C8 lookup
    .byte $29, $BD, $59, $72, $78, $AE, $01, $60 ; 39CB unclassified
    .byte $C5, $4E            ; 39D3 unclassified
    .byte $72, $78, $64, $40, $35, $60, $25, $60 ; 39D5 lookup
    .byte $15, $7C, $72, $78, $6A, $44, $50, $45 ; 39DD lookup
    .byte $63, $50, $35, $6A, $30, $CD, $BE ; 39E5 lookup
    .byte $7E, $0B, $EC, $93  ; 39EC unclassified

; Traced | reads $1A,$1C,$25 | writes $1A,$1C,$25
lookup_39F0:
    ADD B5                    ; 39F0 +В
    TABLE                     ; 39F1 ТАБ
    ST A2                     ; 39F2 ↑А
    ADD.H A4                  ; 39F3 +СА
    XORI $01                  ; 39F4 ДС
    ST.H A4                   ; 39F6 ↑СА
    BNW1 branch_39FD          ; 39F7 УП0
    ADD B5                    ; 39F9 +В
    ADDK.ST 1                 ; 39FA +К↑
    ADD.L A2                  ; 39FB +МА
    RET                       ; 39FC ВВ

branch_39FD:
    ADD.H A2                  ; 39FD +СА
    RET                       ; 39FE ВВ
    .byte $00                 ; 39FF unclassified

.org $3A00
    .byte $58, $5E, $68, $A5, $A5, $A5, $00, $A5 ; 3A00 lookup
    .byte $26, $23, $27, $90, $12, $1C, $7E ; 3A08 lookup
    .byte $00                 ; 3A0F unclassified

; Traced | reads $19,$24,$44 | writes 6 addresses
sub_3A10:
    ADD [$44]                 ; 3A10 +Я
    ST B4                     ; 3A12 ↑В
    SUBK 1                    ; 3A13 −К
    SUB B4                    ; 3A14 −В
    ST [$72]                  ; 3A15 ↑Я
    ADDK 1                    ; 3A17 +К
    ST [$73]                  ; 3A18 ↑Я
    BANK                      ; 3A1A УСП
    CALL sub_076E             ; 3A1B ПВ
    PAGE                      ; 3A1D УСМ
    ADD A1                    ; 3A1E +А
    ST [$78]                  ; 3A1F ↑Я
    ADDK 1                    ; 3A21 +К
    ST BE                     ; 3A22 ↑В
    ST [$56]                  ; 3A23 ↑Я
    RET                       ; 3A25 ВВ

; Traced
sub_3A26:
    BANK                      ; 3A26 УСП
    CALL sub_0B07             ; 3A27 ПВ
    BANK                      ; 3A29 УСП
    CALL sub_123C             ; 3A2A ПВ
    RET                       ; 3A2C ВВ

; Static candidate
store_b4_3A2D:
    ST B4                     ; 3A2D ↑В ?
    ADD B4                    ; 3A2E +В ?
    ADDI $F6                  ; 3A2F +С ?
    BW2 branch_3A39           ; 3A31 УП2 ?

loop_3A33:
    ADD B4                    ; 3A33 +В ?
    ADDI $30                  ; 3A34 +С ?
    CALL store_a5_2FA2        ; 3A36 ПВ ?
    RET                       ; 3A38 ВВ ?

branch_3A39:
    ADDI $07                  ; 3A39 +С ?
    JMP loop_3A33             ; 3A3B БП ?

; Traced
call_2DA9_3A3D:
    CALL sub_2DA9             ; 3A3D ПВ
    ORI $0A                   ; 3A3F ∨
    CALL store_a5_2FA2        ; 3A41 ПВ
    ORI $0D                   ; 3A43 ∨
    CALL store_a5_2FA2        ; 3A45 ПВ
    CALL sub_2DA9             ; 3A47 ПВ
    RET                       ; 3A49 ВВ

; Traced | reads $1E,$2D | writes $1E,$2D
call_2FF9_3A4A:
    CALL sub_2FF9             ; 3A4A ПВ
    BANK                      ; 3A4C УСП
    CALL sub_1748             ; 3A4D ПВ
    ADD BD                    ; 3A4F +В
    ADDK.ST 1                 ; 3A50 +К↑
    ADD A6                    ; 3A51 +А
    SUBK.ST 1                 ; 3A52 −К↑
    BW2 branch_3A6A           ; 3A53 УП2
    CALL sub_2FD3             ; 3A55 ПВ

; Traced | reads 425 addresses | writes $19
sub_3A57:
    ADD [$78]                 ; 3A57 +Я
    ST A1                     ; 3A59 ↑А
    CALL sub_2FAC             ; 3A5A ПВ
    ADD BE                    ; 3A5C +В
    PAGE                      ; 3A5D УСМ
    ADD [A1]                  ; 3A5E +(А)

; Traced | reads $19,$2E | writes $19,$1D,$2E,$78
store_a5_3A5F:
    ST A5                     ; 3A5F ↑А
    PAGE                      ; 3A60 УСМ
    ADD A1                    ; 3A61 +А
    SUBK.ST 1                 ; 3A62 −К↑
    BW2 branch_3A67           ; 3A63 УП2
    ADD BE                    ; 3A65 +В
    SUBK.ST 1                 ; 3A66 −К↑

branch_3A67:
    ADD A1                    ; 3A67 +А
    ST [$78]                  ; 3A68 ↑Я

branch_3A6A:
    RET                       ; 3A6A ВВ

; Traced | reads $1B,$1D | writes $1B,$1D,$25
lookup_3A6B:
    ADD.L A5                  ; 3A6B +МА
    SUB.L A3                  ; 3A6C −МА
    ST.L A5                   ; 3A6D ↑МА
    ST.L A3                   ; 3A6E ↑МА
    ADD.L A5                  ; 3A6F +МА
    TABLE                     ; 3A70 ТАБ
    ST B5                     ; 3A71 ↑В
    CALL lookup_3B1E          ; 3A72 ПВ

; Traced | reads 18 addresses | writes 6 addresses
sub_3A74:
    ADD [$37]                 ; 3A74 +Я
    ANDI $01                  ; 3A76 ∧
    BNW1 branch_3AF9          ; 3A78 УП0
    BANK                      ; 3A7A УСП
    CALL sub_1A9F             ; 3A7B ПВ
    ADD [$3A]                 ; 3A7D +Я
    PAGE                      ; 3A7F УСМ
    ADD [A1]                  ; 3A80 +(А)
    ST A7                     ; 3A81 ↑А
    ADD B1                    ; 3A82 +В
    ADDK.ST 1                 ; 3A83 +К↑
    ADD [position_low]        ; 3A84 +Я
    ANDI $0F                  ; 3A86 ∧
    XORI $0E                  ; 3A88 ДС
    BNW1 branch_3A8D          ; 3A8A УП0
    ADDK 1                    ; 3A8C +К

branch_3A8D:
    ADDI $06                  ; 3A8D +С
    ST.L A3                   ; 3A8F ↑МА
    BANK                      ; 3A90 УСП
    CALL begin_long_clear     ; 3A91 ПВ
    ST.L A5                   ; 3A93 ↑МА
    ST A4                     ; 3A94 ↑А
    ADD [position_low]        ; 3A95 +Я
    SUBK 3                    ; 3A97 −К
    BW1 branch_3AFB           ; 3A98 УП1
    ADD [position_low]        ; 3A9A +Я
    ANDI sign_bit             ; 3A9C ∧
    ADD B2                    ; 3A9E +В
    ST B2                     ; 3A9F ↑В
    ADD [position_low]        ; 3AA0 +Я
    ANDI $0F                  ; 3AA2 ∧
    XORI $01                  ; 3AA4 ДС
    BNW1 branch_3AFB          ; 3AA6 УП0
    ADD B2                    ; 3AA8 +В
    ANDI sign_bit             ; 3AA9 ∧
    BW1 branch_3AFB           ; 3AAB УП1
    ADDI $0E                  ; 3AAD +С ?
    CALL sub_3C88             ; 3AAF ПВ ?

; Traced
sub_3AB1:
    ORI $C0                   ; 3AB1 ∨
    BANK                      ; 3AB3 УСП
    CALL store_bf_151F        ; 3AB4 ПВ

; Traced | reads 5 addresses | writes $1A,$1E,$22,$37
sub_3AB6:
    ADD B2                    ; 3AB6 +В
    ANDI sign_bit             ; 3AB7 ∧
    ST [$37]                  ; 3AB9 ↑Я
    ADD BB                    ; 3ABB +В
    ST A2                     ; 3ABC ↑А
    ORI $08                   ; 3ABD ∨
    SUB B1                    ; 3ABF −В
    ADD B7                    ; 3AC0 +В
    BANK                      ; 3AC1 УСП
    CALL store_a1_1221        ; 3AC2 ПВ
    BANK                      ; 3AC4 УСП
    CALL sub_123C             ; 3AC5 ПВ
    BANK                      ; 3AC7 УСП
    CALL sub_1A9C             ; 3AC8 ПВ
    BANK                      ; 3ACA УСП
    CALL sub_1A9F             ; 3ACB ПВ
    ADD BB                    ; 3ACD +В
    ST A2                     ; 3ACE ↑А
    ADD A1                    ; 3ACF +А
    ADDK 1                    ; 3AD0 +К
    BANK                      ; 3AD1 УСП
    CALL store_a1_1221        ; 3AD2 ПВ
    ST A6                     ; 3AD4 ↑А
    JMP branch_3ADE           ; 3AD5 БП

; Static candidate
store_37_3AD7:
    ST [$37]                  ; 3AD7 ↑Я ?
    CALL sub_3E5B             ; 3AD9 ПВ ?

; Traced | reads $22,$37 | writes $22,$37
sub_3ADB:
    ADD [$37]                 ; 3ADB +Я
    ADDK.ST 1                 ; 3ADD +К↑

branch_3ADE:
    ADD B2                    ; 3ADE +В
    ANDI $7F                  ; 3ADF ∧
    ST B2                     ; 3AE1 ↑В
    CALL sub_3E55             ; 3AE2 ПВ

; Static candidate
sub_3AE4:
    ADD A5                    ; 3AE4 +А ?
    ADDK.ST 2                 ; 3AE5 +К↑ ?
    BANK                      ; 3AE6 УСП ?
    CALL begin_long_clear     ; 3AE7 ПВ ?
    ADDK 1                    ; 3AE9 +К ?
    CALL sub_3B8D             ; 3AEA ПВ ?

; Traced | reads $19,$21,$3A,$4AC | writes $1F,$21
sub_3AEC:
    BANK                      ; 3AEC УСП
    CALL sub_1A9F             ; 3AED ПВ
    ADD [$3A]                 ; 3AEF +Я
    PAGE                      ; 3AF1 УСМ
    ADD [A1]                  ; 3AF2 +(А)
    ST A7                     ; 3AF3 ↑А
    ADD B1                    ; 3AF4 +В
    ADDK.ST 1                 ; 3AF5 +К↑
    BANK                      ; 3AF6 УСП
    CALL sub_13D5             ; 3AF7 ПВ

branch_3AF9:
    CALL sub_3BB1             ; 3AF9 ПВ

branch_3AFB:
    CALL sub_3B83             ; 3AFB ПВ
    CALL sub_2000             ; 3AFD ПВ ?
    .byte $00                 ; 3AFF unclassified

.org $3B00
    .byte $07, $17, $07, $10, $11, $13, $13, $12 ; 3B00 lookup
    .byte $0C, $1C, $08, $00, $00, $10, $00 ; 3B08 lookup
    .byte $13                 ; 3B0F unclassified

; Static candidate
call_31F9_3B10:
    CALL sub_31F9             ; 3B10 ПВ ?
    ADD A5                    ; 3B12 +А ?
    CALL store_57_37F1        ; 3B13 ПВ ?
    CALL sub_2BDD             ; 3B15 ПВ ?
    ADD [$57]                 ; 3B17 +Я ?
    ST A5                     ; 3B19 ↑А ?
    BANK                      ; 3B1A УСП ?
    CALL sub_1132             ; 3B1B ПВ ?
    RET                       ; 3B1D ВВ ?

; Traced | reads 7 addresses | writes 19 addresses
lookup_3B1E:
    ADD.L A5                  ; 3B1E +МА
    TABLE                     ; 3B1F ТАБ
    ST A4                     ; 3B20 ↑А
    ADD B1                    ; 3B21 +В
    SUBK.ST 1                 ; 3B22 −К↑
    ADD B2                    ; 3B23 +В
    ANDI $7F                  ; 3B24 ∧
    ADDI $C0                  ; 3B26 +С
    ADDI $C1                  ; 3B28 +С
    BW2 branch_3B3D           ; 3B2A УП2
    ADD.L A5                  ; 3B2C +МА
    XORI $03                  ; 3B2D ДС
    BW1 branch_3B37           ; 3B2F УП1
    ADD.L A5                  ; 3B31 +МА
    XORI $05                  ; 3B32 ДС
    BNW1 branch_3B3D          ; 3B34 УП0
    ADDK 1                    ; 3B36 +К ?

branch_3B37:
    ADDI $19                  ; 3B37 +С ?
    ST A4                     ; 3B39 ↑А ?
    ORI $CA                   ; 3B3A ∨ ?
    ST B5                     ; 3B3C ↑В ?

branch_3B3D:
    ADD A6                    ; 3B3D +А
    ST [position_page]        ; 3B3E ↑Я
    BANK                      ; 3B40 УСП
    CALL sub_1A9F             ; 3B41 ПВ
    ADD [$3A]                 ; 3B43 +Я
    PAGE                      ; 3B45 УСМ
    ADD A7                    ; 3B46 +А
    ST [A1]                   ; 3B47 ↑(А)
    ST A6                     ; 3B48 ↑А
    ST A7                     ; 3B49 ↑А
    ADD B2                    ; 3B4A +В
    ANDI sign_bit             ; 3B4B ∧
    ADD.L A5                  ; 3B4D +МА
    ST [position_low]         ; 3B4E ↑Я
    ST [$37]                  ; 3B50 ↑Я

; Traced | reads $1A,$1D | writes $1A,$1D
call_39F0_3B52:
    CALL lookup_39F0          ; 3B52 ПВ
    ST.L A5                   ; 3B54 ↑МА
    PAGE                      ; 3B55 УСМ
    ORI $09                   ; 3B56 ∨
    ADD.L A5                  ; 3B58 +МА
    ST.L A2                   ; 3B59 ↑МА
    BNW1 sub_3B6B             ; 3B5A УП0
    ADD.L A2                  ; 3B5C +МА
    ST.L A5                   ; 3B5D ↑МА
    ADD.L A2                  ; 3B5E +МА
    DISPATCH $3B              ; 3B5F ПК
    .byte lo(case_3BBD), lo(call_3E4A_3BE5), lo(call_3E55_3BE7), lo(call_3C80_3BE9), lo(call_3E68_3BEB), lo(call_3DDF_3BED), lo(call_3C46_3BEF), lo(case_3B6A) ; 3B61 dispatch offsets
    .byte lo(case_3B6A)       ; 3B69 dispatch offsets

; Traced
case_3B6A:
    ADDK 1                    ; 3B6A +К

; Traced | writes $1B
sub_3B6B:
    ST.L A3                   ; 3B6B ↑МА

; Traced
sub_3B6C:
    BANK                      ; 3B6C УСП
    CALL begin_long_clear     ; 3B6D ПВ
    CALL lookup_39F0          ; 3B6F ПВ
    DISPATCH $3B              ; 3B71 ПК
    .byte lo(sub_3B83), lo(sub_3B8D), lo(case_3B8C), lo(case_3B8B), lo(case_3B8A), lo(case_3B89), lo(case_3BBD), lo(case_3BAA) ; 3B73 dispatch offsets
    .byte lo(call_3C55_3BF1), lo(call_3C80_3BE9), lo(call_3EB7_3BF3), lo(call_3DC8_3BF5), lo(call_3DCD_3BF7), lo(call_3DDB_3BF9), lo(sub_3B6C), lo(call_3AEC_3BFB) ; 3B7B dispatch offsets

; Traced | reads $18 | writes $07,$0F,$10
sub_3B83:
    PAGE                      ; 3B83 УСМ
    ST [A0]                   ; 3B84 ↑(А)
    ADDI $40                  ; 3B85 +С
    JMP store_b3_3B90         ; 3B87 БП

; Traced
case_3B89:
    ADDK 2                    ; 3B89 +К

; Traced
case_3B8A:
    ADDK 2                    ; 3B8A +К

; Traced
case_3B8B:
    ADDK 2                    ; 3B8B +К

; Traced
case_3B8C:
    ADDK 2                    ; 3B8C +К

; Traced | reads $18,$1B | writes $0F
sub_3B8D:
    ADDK 1                    ; 3B8D +К
    ST.H [A0]                 ; 3B8E ↑С(А)
    SUB.L A3                  ; 3B8F −МА

; Traced | reads $18,$1D | writes 6 addresses
store_b3_3B90:
    ST B3                     ; 3B90 ↑В
    ST.L [A0]                 ; 3B91 ↑М(А)
    BANK                      ; 3B92 УСП
    CALL sub_17CC             ; 3B93 ПВ

loop_3B95:
    ADD.L A5                  ; 3B95 +МА
    DISPATCH $15              ; 3B96 ПК
    .byte lo(call_1636_159A), lo(call_1632_159E), lo(call_1602_15A2), lo(call_1600_15B6), lo(execute_division), lo(call_100C_15BA), lo(call_105C_15BE), lo(call_1165_15B2) ; 3B98 dispatch offsets
    .byte lo(call_1196_15AA), lo(case_15F7), lo(case_15FA) ; 3BA0 dispatch offsets
    .byte $FD                 ; 3BA3 unclassified
    .byte lo(call_1B52_15FD)  ; 3BA4 dispatch offsets

; Traced
sub_3BA5:
    BANK                      ; 3BA5 УСП
    CALL sub_123C             ; 3BA6 ПВ
    JMP call_39F0_3B52        ; 3BA8 БП

; Traced | reads 5 addresses | writes $19,$3A
case_3BAA:
    SUB B5                    ; 3BAA −В
    ADDI $E8                  ; 3BAB +С
    BW2 branch_3BC0           ; 3BAD УП2
    JMP branch_3BBA           ; 3BAF БП ?

; Traced | reads $21,$37 | writes $1C,$1D,$1E,$37
sub_3BB1:
    ADD [$37]                 ; 3BB1 +Я
    SUBK.ST 1                 ; 3BB3 −К↑
    ORI $12                   ; 3BB4 ∨
    ST A4                     ; 3BB6 ↑А
    ST A6                     ; 3BB7 ↑А
    ADDK 2                    ; 3BB8 +К
    ST.L A5                   ; 3BB9 ↑МА

branch_3BBA:
    ORI $09                   ; 3BBA ∨
    SUB B1                    ; 3BBC −В

; Traced | reads $1D,$21,$27,$2B | writes $19,$3A
case_3BBD:
    ADDI $08                  ; 3BBD +С
    SUB B1                    ; 3BBF −В

branch_3BC0:
    ADDI $07                  ; 3BC0 +С
    SUB B1                    ; 3BC2 −В
    ADD B7                    ; 3BC3 +В
    ST A1                     ; 3BC4 ↑А
    BW2 branch_3BC9           ; 3BC5 УП2
    JMP branch_3BCA           ; 3BC7 БП

branch_3BC9:
    ADDK 1                    ; 3BC9 +К ?

branch_3BCA:
    ADD BB                    ; 3BCA +В
    ST [$3A]                  ; 3BCB ↑Я
    BANK                      ; 3BCD УСП
    CALL begin_long_clear     ; 3BCE ПВ
    BANK                      ; 3BD0 УСП
    CALL sub_1720             ; 3BD1 ПВ
    PAGE                      ; 3BD3 УСМ
    JMP loop_3B95             ; 3BD4 БП

; Traced
call_3E61_3BD6:
    CALL sub_3E61             ; 3BD6 ПВ

; Traced
call_3C5A_3BD8:
    CALL sub_3C5A             ; 3BD8 ПВ

; Traced
case_3BDA:
    BANK                      ; 3BDA УСП
    CALL sub_15CC             ; 3BDB ПВ

; Traced
case_3BDD:
    BANK                      ; 3BDD УСП
    CALL sub_12F9             ; 3BDE ПВ

; Traced
call_3AB1_3BE0:
    CALL sub_3AB1             ; 3BE0 ПВ

; Traced
case_3BE2:
    BANK                      ; 3BE2 УСП
    CALL store_be_15C6        ; 3BE3 ПВ

; Traced
call_3E4A_3BE5:
    CALL sub_3E4A             ; 3BE5 ПВ

; Traced
call_3E55_3BE7:
    CALL sub_3E55             ; 3BE7 ПВ

; Traced
call_3C80_3BE9:
    CALL call_39F0_3C80       ; 3BE9 ПВ

; Traced
call_3E68_3BEB:
    CALL call_39F0_3E68       ; 3BEB ПВ

; Traced
call_3DDF_3BED:
    CALL sub_3DDF             ; 3BED ПВ

; Traced
call_3C46_3BEF:
    CALL sub_3C46             ; 3BEF ПВ

; Traced
call_3C55_3BF1:
    CALL call_39F0_3C55       ; 3BF1 ПВ

; Traced
call_3EB7_3BF3:
    CALL lookup_3EB7          ; 3BF3 ПВ

; Traced
call_3DC8_3BF5:
    CALL sub_3DC8             ; 3BF5 ПВ

; Traced
call_3DCD_3BF7:
    CALL call_39F0_3DCD       ; 3BF7 ПВ

; Traced
call_3DDB_3BF9:
    CALL sub_3DDB             ; 3BF9 ПВ

; Traced
call_3AEC_3BFB:
    CALL sub_3AEC             ; 3BFB ПВ
    CALL sub_2000             ; 3BFD ПВ ?
    .byte $00                 ; 3BFF unclassified

.org $3C00
    .byte $00, $08, $16, $0C, $1A, $32, $D5, $F9 ; 3C00 lookup
    .byte $2B                 ; 3C08 lookup

; Traced | reads 443 addresses | writes 9 addresses
call_2133_3C09:
    CALL sub_2133             ; 3C09 ПВ
    ADD [A2]                  ; 3C0B +(А)
    ST.H A4                   ; 3C0C ↑СА
    CALL sub_2133             ; 3C0D ПВ
    ADD [A2]                  ; 3C0F +(А)
    ST B2                     ; 3C10 ↑В
    CALL sub_2133             ; 3C11 ПВ
    ADD [A2]                  ; 3C13 +(А)
    ST [position_page]        ; 3C14 ↑Я
    CALL sub_2133             ; 3C16 ПВ
    ADD [A2]                  ; 3C18 +(А)
    ST [$34]                  ; 3C19 ↑Я
    CALL sub_2133             ; 3C1B ПВ
    ADD [A2]                  ; 3C1D +(А)
    ST B3                     ; 3C1E ↑В
    CALL sub_2133             ; 3C1F ПВ
    ADD [A2]                  ; 3C21 +(А)
    ST B9                     ; 3C22 ↑В
    CALL sub_2133             ; 3C23 ПВ
    ADD [A2]                  ; 3C25 +(А)
    ST [$37]                  ; 3C26 ↑Я
    CALL sub_2133             ; 3C28 ПВ
    ADD [A2]                  ; 3C2A +(А)
    ST A0                     ; 3C2B ↑А
    CALL sub_2133             ; 3C2C ПВ
    ADD [A2]                  ; 3C2E +(А)
    ST B4                     ; 3C2F ↑В
    RET                       ; 3C30 ВВ

; Traced | reads 5 addresses | writes 15 addresses
sub_3C31:
    BANK                      ; 3C31 УСП
    CALL sub_1C08             ; 3C32 ПВ
    ADD B2                    ; 3C34 +В
    ST BE                     ; 3C35 ↑В
    ST B2                     ; 3C36 ↑В
    ADD B7                    ; 3C37 +В
    ST A0                     ; 3C38 ↑А
    ADD [$3A]                 ; 3C39 +Я
    PAGE                      ; 3C3B УСМ
    ST [A0]                   ; 3C3C ↑(А)
    BANK                      ; 3C3D УСП
    CALL begin_digit_clear    ; 3C3E ПВ
    PAGE                      ; 3C40 УСМ
    ORI $13                   ; 3C41 ∨
    SUB [A0]                  ; 3C43 −(А)
    BW2 branch_3C4C           ; 3C44 УП2

; Traced | reads $22 | writes $1B,$1D,$1E
sub_3C46:
    ORI $7E                   ; 3C46 ∨
    SUB B2                    ; 3C48 −В
    SUB B2                    ; 3C49 −В
    BW2 branch_3C50           ; 3C4A УП2

branch_3C4C:
    ORI $80                   ; 3C4C ∨
    ST A6                     ; 3C4E ↑А
    ADDK 3                    ; 3C4F +К

branch_3C50:
    ADDI $07                  ; 3C50 +С
    ST.L A5                   ; 3C52 ↑МА
    ADDK 2                    ; 3C53 +К
    ST.L A3                   ; 3C54 ↑МА

; Traced | reads $19,$1E | writes $19,$1A,$1E,$24
call_39F0_3C55:
    CALL lookup_39F0          ; 3C55 ПВ
    TABLE                     ; 3C57 ТАБ
    JMP branch_3C62           ; 3C58 БП

; Traced | reads $19,$1E,$22,$24 | writes 5 addresses
sub_3C5A:
    SUB B4                    ; 3C5A −В
    BNW1 branch_3CEB          ; 3C5B УП0
    ADD B2                    ; 3C5D +В
    ANDI $7F                  ; 3C5E ∧
    ST B2                     ; 3C60 ↑В
    ADDK 1                    ; 3C61 +К

branch_3C62:
    ADD A6                    ; 3C62 +А
    ST A6                     ; 3C63 ↑А
    ADD A6                    ; 3C64 +А
    ST A1                     ; 3C65 ↑А
    ADD A1                    ; 3C66 +А
    XORI $8F                  ; 3C67 ДС
    BW1 branch_3CED           ; 3C69 УП1
    ADD A1                    ; 3C6B +А
    ADD A1                    ; 3C6C +А
    BW2 branch_3CEF           ; 3C6D УП2
    ADDI $E0                  ; 3C6F +С
    ADD A1                    ; 3C71 +А
    BW2 branch_3C8B           ; 3C72 УП2

loop_3C74:
    ORI $1D                   ; 3C74 ∨
    ST A2                     ; 3C76 ↑А

loop_3C77:
    ADDK 1                    ; 3C77 +К
    ST B4                     ; 3C78 ↑В
    BANK                      ; 3C79 УСП
    CALL begin_long_clear     ; 3C7A ПВ
    CALL lookup_3DB9          ; 3C7C ПВ
    ADDK 3                    ; 3C7E +К ?
    ST.L A5                   ; 3C7F ↑МА ?

; Traced | reads $19 | writes $19,$1A,$24
call_39F0_3C80:
    CALL lookup_39F0          ; 3C80 ПВ
    ST A1                     ; 3C82 ↑А
    ADD A1                    ; 3C83 +А
    ADDK 4                    ; 3C84 +К
    BNW1 loop_3C74            ; 3C85 УП0
    ADD A1                    ; 3C87 +А

; Traced | writes $19,$1A,$24
sub_3C88:
    ADDI $35                  ; 3C88 +С
    ST A1                     ; 3C8A ↑А

branch_3C8B:
    ORI $0B                   ; 3C8B ∨
    ST A2                     ; 3C8D ↑А
    ORI $06                   ; 3C8E ∨
    JMP loop_3C77             ; 3C90 БП

; Traced | reads $1D,$61 | writes $22,$60,$6B,$72
sub_3C92:
    ADD [$61]                 ; 3C92 +Я
    ST [$60]                  ; 3C94 ↑Я
    CALL sub_31F9             ; 3C96 ПВ
    ADD.L A5                  ; 3C98 +МА
    ST [$72]                  ; 3C99 ↑Я
    SUBK 3                    ; 3C9B −К
    ADD A5                    ; 3C9C +А
    BNW1 branch_3CA0          ; 3C9D УП0
    ADDK 2                    ; 3C9F +К ?

branch_3CA0:
    ST [$6B]                  ; 3CA0 ↑Я
    CALL sub_31F9             ; 3CA2 ПВ
    SUB A5                    ; 3CA4 −А
    BW2 branch_3CDE           ; 3CA5 УП2
    BANK                      ; 3CA7 УСП ?
    CALL call_0914_041F       ; 3CA8 ПВ ?
    BW2 branch_3CE3           ; 3CAA УП2 ?

loop_3CAC:
    ADD A1                    ; 3CAC +А ?

loop_3CAD:
    ST B2                     ; 3CAD ↑В
    BANK                      ; 3CAE УСП
    CALL sub_010F             ; 3CAF ПВ

loop_3CB1:
    ADD [$83]                 ; 3CB1 +Я ?
    ST A2                     ; 3CB3 ↑А ?
    CALL sub_28E7             ; 3CB4 ПВ ?
    ADD [$72]                 ; 3CB6 +Я ?
    DISPATCH $36              ; 3CB8 ПК ?
    .byte $D8, $D8, $DA, $DC, $DA ; 3CBA unclassified

; Static candidate
call_2F8E_3CBF:
    CALL sub_2F8E             ; 3CBF ПВ ?
    ADD A5                    ; 3CC1 +А ?
    XORI $1C                  ; 3CC2 ДС ?
    BNW1 loop_3CB1            ; 3CC4 УП0 ?
    JMP sub_3CD2              ; 3CC6 БП ?

; Static candidate
sub_3CC8:
    BANK                      ; 3CC8 УСП ?
    CALL sub_17F4             ; 3CC9 ПВ ?
    CALL sub_31F9             ; 3CCB ПВ ?
    ADD A5                    ; 3CCD +А ?
    XORI $01                  ; 3CCE ДС ?
    BNW1 loop_3CB1            ; 3CD0 УП0 ?

; Static candidate | reads $1D | writes $22
sub_3CD2:
    ADD B2                    ; 3CD2 +В ?
    SUBK.ST 1                 ; 3CD3 −К↑ ?
    SUB B2                    ; 3CD4 −В ?
    BW2 branch_3CD9           ; 3CD5 УП2 ?
    JMP loop_3CB1             ; 3CD7 БП ?

branch_3CD9:
    BANK                      ; 3CD9 УСП ?
    CALL sub_16F7             ; 3CDA ПВ ?
    CALL loop_body            ; 3CDC ПВ ?

branch_3CDE:
    CALL sub_31F9             ; 3CDE ПВ
    ADD A5                    ; 3CE0 +А
    JMP loop_3CAD             ; 3CE1 БП

branch_3CE3:
    BANK                      ; 3CE3 УСП ?
    CALL store_b5_1749        ; 3CE4 ПВ ?
    BANK                      ; 3CE6 УСП ?
    CALL call_123C_0BCC       ; 3CE7 ПВ ?
    JMP loop_3CAC             ; 3CE9 БП ?

branch_3CEB:
    CALL sub_3E5B             ; 3CEB ПВ

branch_3CED:
    CALL sub_3B8D             ; 3CED ПВ

branch_3CEF:
    CALL sub_3B83             ; 3CEF ПВ

; Traced | writes $1B,$66
sub_3CF1:
    ADDK 1                    ; 3CF1 +К
    ST.H A3                   ; 3CF2 ↑СА
    ST [$66]                  ; 3CF3 ↑Я
    BANK                      ; 3CF5 УСП
    CALL call_068C_1832       ; 3CF6 ПВ
    RET                       ; 3CF8 ВВ

; Traced | reads $18 | writes $49,$80
sub_3CF9:
    ADD A0                    ; 3CF9 +А
    ST [$49]                  ; 3CFA ↑Я
    SUBK 1                    ; 3CFC −К
    ST [$80]                  ; 3CFD ↑Я
    RET                       ; 3CFF ВВ

.org $3D00
    .byte $10, $12, $50, $40, $16, $60, $10, $10 ; 3D00 lookup
    .byte $58, $11, $17, $23, $26, $52, $78, $13 ; 3D08 lookup
    .byte $23, $42, $75, $13, $41, $76, $17, $31 ; 3D10 lookup
    .byte $56, $10, $26, $57  ; 3D18 lookup
    .byte $10                 ; 3D1C unclassified
    .byte $09, $07, $07, $08, $09, $09, $0A, $06 ; 3D1D lookup
    .byte $07, $68, $38, $18, $27, $37, $67, $48 ; 3D25 lookup
    .byte $98, $58, $48, $27, $47, $77, $98, $88 ; 3D2D lookup
    .byte $38, $09, $87, $77  ; 3D35 lookup
    .byte $08                 ; 3D39 unclassified
    .byte $29, $87, $14, $20, $13, $39, $65, $20 ; 3D3A lookup
    .byte $23, $31, $15, $26, $12, $46, $20, $12 ; 3D42 lookup
    .byte $25, $42, $62, $02, $41, $70, $69, $93 ; 3D4A lookup
    .byte $91, $22, $41, $16, $92, $64, $58, $59 ; 3D52 lookup
    .byte $79, $61, $36, $89, $21, $26, $78, $62 ; 3D5A lookup
    .byte $80, $50, $26, $63, $39, $59, $82, $82 ; 3D62 lookup
    .byte $05, $10, $76, $62, $92, $53, $26, $62 ; 3D6A lookup
    .byte $43, $93, $01, $09, $48, $45, $47, $99 ; 3D72 lookup
    .byte $58, $79, $82, $41, $63, $98, $81, $34 ; 3D7A lookup
    .byte $88, $09, $40, $97, $49, $07, $97, $38 ; 3D82 lookup
    .byte $78, $77, $77, $67, $6D, $58, $98, $08 ; 3D8A lookup

; Traced | reads $2A,$2C | writes $1F,$2D
sub_3D92:
    ADD BC                    ; 3D92 +В
    ST A7                     ; 3D93 ↑А
    ADD BA                    ; 3D94 +В
    ST BD                     ; 3D95 ↑В
    BANK                      ; 3D96 УСП
    CALL sub_0BC2             ; 3D97 ПВ
    RET                       ; 3D99 ВВ

; Traced | reads $1F,$2D | writes $39,$78
sub_3D9A:
    ADD A7                    ; 3D9A +А
    ST [$78]                  ; 3D9B ↑Я
    ADD BD                    ; 3D9D +В
    ST [$39]                  ; 3D9E ↑Я

; Traced | reads $1A,$23 | writes $72,$73
sub_3DA0:
    ADD A2                    ; 3DA0 +А
    ST [$72]                  ; 3DA1 ↑Я
    ADD B3                    ; 3DA3 +В
    ST [$73]                  ; 3DA4 ↑Я
    RET                       ; 3DA6 ВВ

; Traced | reads $39,$78 | writes $1F,$2D
sub_3DA7:
    ADD [$78]                 ; 3DA7 +Я
    ST A7                     ; 3DA9 ↑А
    ADD [$39]                 ; 3DAA +Я
    ST BD                     ; 3DAC ↑В

; Traced | reads $72,$73 | writes $1A,$23
sub_3DAD:
    ADD [$72]                 ; 3DAD +Я
    ST A2                     ; 3DAF ↑А
    ADD [$73]                 ; 3DB0 +Я
    ST B3                     ; 3DB2 ↑В
    RET                       ; 3DB3 ВВ

loop_3DB4:
    ADD A0                    ; 3DB4 +А
    SUBK.ST 1                 ; 3DB5 −К↑
    ADD A2                    ; 3DB6 +А
    ADD A1                    ; 3DB7 +А
    ST A1                     ; 3DB8 ↑А

; Traced | reads 6 addresses | writes 10 addresses
lookup_3DB9:
    PAGE                      ; 3DB9 УСМ
    ADD A1                    ; 3DBA +А
    TABLE                     ; 3DBB ТАБ
    ST [A0]                   ; 3DBC ↑(А)
    ADD A0                    ; 3DBD +А
    ADD B4                    ; 3DBE +В
    BW1 loop_3DB4             ; 3DBF УП1
    ORI $F8                   ; 3DC1 ∨
    ADD.L [A0]                ; 3DC3 +М(А)
    ANDI $7F                  ; 3DC4 ∧
    CALL store_b3_3B90        ; 3DC6 ПВ

; Traced | reads $1C,$25 | writes $1D,$1F
sub_3DC8:
    ADD B5                    ; 3DC8 +В
    ADDK 1                    ; 3DC9 +К
    ST A7                     ; 3DCA ↑А
    ADD.H A4                  ; 3DCB +СА
    ST.H A5                   ; 3DCC ↑СА

; Traced | reads $19,$1B | writes $19,$1C,$25
call_39F0_3DCD:
    CALL lookup_39F0          ; 3DCD ПВ
    ST.H A1                   ; 3DCF ↑СА
    CALL lookup_39F0          ; 3DD0 ПВ
    ST.L A1                   ; 3DD2 ↑МА
    ADD A1                    ; 3DD3 +А
    ST B5                     ; 3DD4 ↑В
    ST.H A4                   ; 3DD5 ↑СА
    SUB.L A3                  ; 3DD6 −МА
    BW1 branch_3DDD           ; 3DD7 УП1
    CALL sub_3E5B             ; 3DD9 ПВ

; Traced | reads $1C | writes $1C
sub_3DDB:
    ADD A4                    ; 3DDB +А
    ADDK.ST 1                 ; 3DDC +К↑

branch_3DDD:
    CALL sub_3B6C             ; 3DDD ПВ

; Traced | reads $1D,$1F | writes $1C,$1F,$25
sub_3DDF:
    SUB A7                    ; 3DDF −А
    BW2 branch_3DFE           ; 3DE0 УП2
    ADD A7                    ; 3DE2 +А
    ST B5                     ; 3DE3 ↑В
    ST A7                     ; 3DE4 ↑А
    ADD.H A5                  ; 3DE5 +СА
    ST.H A4                   ; 3DE6 ↑СА
    CALL call_39F0_3B52       ; 3DE7 ПВ

loop_3DE9:
    ADD B4                    ; 3DE9 +В ?
    SUBK.ST 1                 ; 3DEA −К↑ ?
    BW2 branch_3DEF           ; 3DEB УП2 ?
    CALL sub_37EA             ; 3DED ПВ ?

branch_3DEF:
    BANK                      ; 3DEF УСП ?
    CALL sub_0BC2             ; 3DF0 ПВ ?
    ADD A7                    ; 3DF2 +А ?
    SUB A2                    ; 3DF3 −А ?
    SUBK 1                    ; 3DF4 −К ?
    BW2 loop_3DE9             ; 3DF5 УП2 ?
    ADD BD                    ; 3DF7 +В ?
    SUB B3                    ; 3DF8 −В ?
    SUBK 1                    ; 3DF9 −К ?
    BW2 loop_3DE9             ; 3DFA УП2 ?
    CALL sub_37E0             ; 3DFC ПВ ?

branch_3DFE:
    CALL sub_3A74             ; 3DFE ПВ

.org $3E00
    .byte $C6, $C7, $7D, $C1, $0B, $0B, $0B, $10 ; 3E00 lookup
    .byte $49                 ; 3E08 lookup
    .byte $4A, $4C, $4D       ; 3E09 unclassified
    .byte $4F, $50, $4F       ; 3E0C lookup
    .byte $50, $93, $93       ; 3E0F unclassified
    .byte $93                 ; 3E12 lookup
    .byte $C0, $BE, $93, $BF  ; 3E13 unclassified
    .byte $7D, $7B            ; 3E17 lookup
    .byte $D1, $D2            ; 3E19 unclassified

; Traced | reads $2A,$2C | writes $1F,$2D
sub_3E1B:
    ADD BC                    ; 3E1B +В
    ADDI $DE                  ; 3E1C +С
    ST A7                     ; 3E1E ↑А
    BW2 branch_3E22           ; 3E1F УП2
    SUBK 1                    ; 3E21 −К

branch_3E22:
    ADD BA                    ; 3E22 +В
    ST BD                     ; 3E23 ↑В

; Traced | reads $1F,$2D,$46,$47
sub_3E24:
    ADD [$47]                 ; 3E24 +Я
    SUB BD                    ; 3E26 −В
    BW2 branch_3E2B           ; 3E27 УП2
    JMP branch_3E30           ; 3E29 БП ?

branch_3E2B:
    ADD [$46]                 ; 3E2B +Я
    SUB A7                    ; 3E2D −А
    BW2 branch_3E31           ; 3E2E УП2

branch_3E30:
    SUBK 1                    ; 3E30 −К ?

branch_3E31:
    RET                       ; 3E31 ВВ

; Traced | reads $22
case_3E32:
    ADD B2                    ; 3E32 +В
    ANDI $40                  ; 3E33 ∧
    BNW1 case_3E3C            ; 3E35 УП0
    ADD B2                    ; 3E37 +В ?
    ANDI $7F                  ; 3E38 ∧ ?
    BNW1 branch_3EF0          ; 3E3A УП0 ?

; Traced | reads $21,$22 | writes $22
case_3E3C:
    ADD B2                    ; 3E3C +В
    ANDI $7F                  ; 3E3D ∧
    ST B2                     ; 3E3F ↑В
    ADD B2                    ; 3E40 +В
    SUB B1                    ; 3E41 −В
    ANDI $7F                  ; 3E42 ∧
    ADDI $87                  ; 3E44 +С
    ADDI $39                  ; 3E46 +С
    BW2 branch_3EF2           ; 3E48 УП2

; Traced | reads $21,$27,$2B | writes $1A
sub_3E4A:
    ADD BB                    ; 3E4A +В
    ST A2                     ; 3E4B ↑А
    ORI $08                   ; 3E4C ∨
    SUB B1                    ; 3E4E −В
    ADD B7                    ; 3E4F +В
    BANK                      ; 3E50 УСП
    CALL store_a1_1221        ; 3E51 ПВ
    JMP sub_3E5B              ; 3E53 БП

; Traced | reads $27,$2B | writes $1A
sub_3E55:
    ADD BB                    ; 3E55 +В
    ST A2                     ; 3E56 ↑А
    ADD B7                    ; 3E57 +В
    BANK                      ; 3E58 УСП
    CALL store_a1_1221        ; 3E59 ПВ

; Traced | writes $1D
sub_3E5B:
    PAGE                      ; 3E5B УСМ
    ORI $09                   ; 3E5C ∨
    ST.L A5                   ; 3E5E ↑МА
    CALL sub_3B6B             ; 3E5F ПВ

; Traced | reads $24,$25 | writes $25
sub_3E61:
    SUB B4                    ; 3E61 −В
    BW2 branch_3EF4           ; 3E62 УП2
    ADD B5                    ; 3E64 +В
    ADDK.ST 1                 ; 3E65 +К↑
    JMP sub_3E5B              ; 3E66 БП

; Traced
call_39F0_3E68:
    CALL lookup_39F0          ; 3E68 ПВ
    DISPATCH $3E              ; 3E6A ПК
    .byte lo(case_3E3C), lo(case_3E7D), lo(case_3E97), lo(case_3EC6), lo(call_3C31_3EF6), lo(case_3ECF), lo(case_3E78), lo(call_3AB6_3EF8) ; 3E6C dispatch offsets
    .byte $FA                 ; 3E74 unclassified
    .byte lo(call_3ADB_3EFC)  ; 3E75 dispatch offsets
    .byte $FE                 ; 3E76 unclassified
    .byte lo(case_3E32)       ; 3E77 dispatch offsets

; Traced | reads $22 | writes $22
case_3E78:
    ADD B2                    ; 3E78 +В
    ORI $80                   ; 3E79 ∨
    JMP branch_3ECC           ; 3E7B БП

; Traced | reads $18,$19,$1A,$22 | writes 5 addresses
case_3E7D:
    BANK                      ; 3E7D УСП
    CALL sub_1C08             ; 3E7E ПВ
    ADD B2                    ; 3E80 +В
    ST A0                     ; 3E81 ↑А
    ADDK 3                    ; 3E82 +К
    ST.L A4                   ; 3E83 ↑МА
    ADD.H A0                  ; 3E84 +СА
    BANK                      ; 3E85 УСП
    CALL store_a2_1900        ; 3E86 ПВ
    ADD A2                    ; 3E88 +А
    ST A1                     ; 3E89 ↑А
    ADD.L A0                  ; 3E8A +МА
    BANK                      ; 3E8B УСП
    CALL store_a2_1900        ; 3E8C ПВ
    ADD.H A2                  ; 3E8E +СА
    ADD A1                    ; 3E8F +А
    ST BE                     ; 3E90 ↑В
    ADD B2                    ; 3E91 +В
    ANDI $01                  ; 3E92 ∧
    ST B2                     ; 3E94 ↑В
    JMP sub_3E55              ; 3E95 БП

; Traced | reads 6 addresses | writes $19,$2E
case_3E97:
    BANK                      ; 3E97 УСП
    CALL begin_digit_clear    ; 3E98 ПВ
    BANK                      ; 3E9A УСП
    CALL sub_1C08             ; 3E9B ПВ
    ADD B2                    ; 3E9D +В
    ANDI $3E                  ; 3E9E ∧
    BNW1 branch_3EB3          ; 3EA0 УП0
    SUB B2                    ; 3EA2 −В
    BW1 branch_3EBD           ; 3EA3 УП1
    PAGE                      ; 3EA5 УСМ
    ADDI $9D                  ; 3EA6 +С
    ADD [A0]                  ; 3EA8 +(А)
    BW2 branch_3EB3           ; 3EA9 УП2
    ADD [A0]                  ; 3EAB +(А)
    ST A1                     ; 3EAC ↑А
    BANK                      ; 3EAD УСП
    CALL sub_1709             ; 3EAE ПВ
    ADD A1                    ; 3EB0 +А
    JMP branch_3EBE           ; 3EB1 БП

branch_3EB3:
    SUB B4                    ; 3EB3 −В
    BW2 lookup_3EB7           ; 3EB4 УП2
    ADD.L A4                  ; 3EB6 +МА ?

; Traced | reads $1C | writes $1C,$25
lookup_3EB7:
    ADD A4                    ; 3EB7 +А
    TABLE                     ; 3EB8 ТАБ
    ST B5                     ; 3EB9 ↑В
    ST.H A4                   ; 3EBA ↑СА
    JMP sub_3E5B              ; 3EBB БП

branch_3EBD:
    ADD.H [A0]                ; 3EBD +С(А)

branch_3EBE:
    ST BE                     ; 3EBE ↑В
    SUB B4                    ; 3EBF −В
    BW2 sub_3E5B              ; 3EC0 УП2
    SUB BE                    ; 3EC2 −В
    ST BE                     ; 3EC3 ↑В
    JMP sub_3E5B              ; 3EC4 БП

; Traced | reads $22,$2E,$37 | writes $22
case_3EC6:
    ADD B2                    ; 3EC6 +В
    ADD BE                    ; 3EC7 +В
    ANDI $7F                  ; 3EC8 ∧
    ADD [$37]                 ; 3ECA +Я

branch_3ECC:
    ST B2                     ; 3ECC ↑В
    CALL call_39F0_3B52       ; 3ECD ПВ

; Traced | reads $1A,$2E | writes $1A,$23,$2E
case_3ECF:
    ADD BE                    ; 3ECF +В
    ANDI sign_bit             ; 3ED0 ∧
    ST B3                     ; 3ED2 ↑В
    BW1 branch_3ED7           ; 3ED3 УП1
    SUB BE                    ; 3ED5 −В
    ST BE                     ; 3ED6 ↑В

branch_3ED7:
    ADD BE                    ; 3ED7 +В
    ST A2                     ; 3ED8 ↑А
    BANK                      ; 3ED9 УСП
    CALL sub_1321             ; 3EDA ПВ
    BANK                      ; 3EDC УСП
    CALL begin_long_clear     ; 3EDD ПВ
    SUB.H A2                  ; 3EDF −СА
    BW2 branch_3EE6           ; 3EE0 УП2
    ADD B3                    ; 3EE2 +В ?
    ADDK.ST 1                 ; 3EE3 +К↑ ?
    JMP branch_3EE9           ; 3EE4 БП ?

branch_3EE6:
    ADD.L A2                  ; 3EE6 +МА
    ST.H A2                   ; 3EE7 ↑СА
    ST.L A2                   ; 3EE8 ↑МА

branch_3EE9:
    ADD A2                    ; 3EE9 +А
    BANK                      ; 3EEA УСП
    CALL store_a0_17CB        ; 3EEB ПВ
    BANK                      ; 3EED УСП
    CALL call_1600_15B6       ; 3EEE ПВ

branch_3EF0:
    CALL sub_3AEC             ; 3EF0 ПВ ?

branch_3EF2:
    CALL sub_3A74             ; 3EF2 ПВ ?

branch_3EF4:
    CALL call_39F0_3DCD       ; 3EF4 ПВ

; Traced
call_3C31_3EF6:
    CALL sub_3C31             ; 3EF6 ПВ

; Traced
call_3AB6_3EF8:
    CALL sub_3AB6             ; 3EF8 ПВ
    CALL store_37_3AD7        ; 3EFA ПВ ?

; Traced
call_3ADB_3EFC:
    CALL sub_3ADB             ; 3EFC ПВ
    CALL sub_3AE4             ; 3EFE ПВ ?
