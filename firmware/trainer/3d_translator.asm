; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3D00
    .byte $30, $35, $A2       ; 3D00 unclassified

; Traced
case_3D03:
    ADDI $6C                  ; 3D03 +С
    CALL store_a1_2175        ; 3D05 ПВ

; Traced
dispatch_3D07:
    DISPATCH $39              ; 3D07 ПК
    .byte lo(case_395D)       ; 3D09 dispatch offsets

; Traced | writes $42
case_3D0A:
    ADDI $33                  ; 3D0A +С
    CALL add_low_digit        ; 3D0C ПВ
    ADDK 1                    ; 3D0E +К
    ST [$42]                  ; 3D0F ↑Я
    ADDI $6A                  ; 3D11 +С
    CALL store_a1_2244        ; 3D13 ПВ
    ADDI $1F                  ; 3D15 +С
    CALL store_b0_20BC        ; 3D17 ПВ
    JMP dispatch_3D07         ; 3D19 БП
    .byte $19, $FB, $1F, $DE  ; 3D1B unclassified

loop_3D1F:
    BW1 loop_3D22             ; 3D1F УП1

loop_3D21:
    ADDK 1                    ; 3D21 +К

loop_3D22:
    ST [$42]                  ; 3D22 ↑Я
    ADDI $20                  ; 3D24 +С
    ST [$3C]                  ; 3D26 ↑Я

loop_3D28:
    DISPATCH $39              ; 3D28 ПК
    .byte lo(call_2152_3950)  ; 3D2A dispatch offsets

; Traced | reads $3E,$40,$60 | writes $31,$3E,$5C,$60
call_3385_3D2B:
    CALL sub_3385             ; 3D2B ПВ
    CALL sub_3FF1             ; 3D2D ПВ
    ADDK 3                    ; 3D2F +К
    ST [$31]                  ; 3D30 ↑Я
    ADD [$60]                 ; 3D32 +Я
    ST [$3E]                  ; 3D34 ↑Я

loop_3D36:
    BANK                      ; 3D36 УСП
    CALL sub_1131             ; 3D37 ПВ
    CALL call_22B8_3F7C       ; 3D39 ПВ
    ADDI $7E                  ; 3D3B +С
    CALL store_a0_21A4        ; 3D3D ПВ
    BW1 branch_3D45           ; 3D3F УП1
    CALL call_32E7_3FC0       ; 3D41 ПВ
    JMP loop_3D36             ; 3D43 БП

branch_3D45:
    ADD [$3E]                 ; 3D45 +Я
    ST [$60]                  ; 3D47 ↑Я

loop_3D49:
    ST [$5C]                  ; 3D49 ↑Я
    ADDK 2                    ; 3D4B +К
    ST [$31]                  ; 3D4C ↑Я
    ADD [$40]                 ; 3D4E +Я
    XORI $96                  ; 3D50 ДС
    BW1 dispatch_3D07         ; 3D52 УП1
    JMP loop_3D28             ; 3D54 БП

; Traced | reads $3B,$40 | writes $31,$3B,$5C
call_3FE9_3D56:
    CALL sub_3FE9             ; 3D56 ПВ
    ADD [$3B]                 ; 3D58 +Я
    SUBK 1                    ; 3D5A −К
    BW2 branch_3D7B           ; 3D5B УП2

loop_3D5D:
    CALL sub_3FF1             ; 3D5D ПВ

loop_3D5F:
    CALL call_22B8_32BD       ; 3D5F ПВ

loop_3D61:
    CALL sub_3400             ; 3D61 ПВ
    BANK                      ; 3D63 УСП
    CALL sub_1322             ; 3D64 ПВ
    ADDI $7E                  ; 3D66 +С
    CALL store_a0_21A4        ; 3D68 ПВ
    BW1 branch_3D72           ; 3D6A УП1
    CALL sub_31F6             ; 3D6C ПВ ?
    CALL call_32E7_3FC0       ; 3D6E ПВ ?
    JMP loop_3D5F             ; 3D70 БП ?

branch_3D72:
    ADD [$40]                 ; 3D72 +Я
    XORI $A1                  ; 3D74 ДС
    BNW1 loop_3D49            ; 3D76 УП0
    ADDK 1                    ; 3D78 +К
    ST [$3B]                  ; 3D79 ↑Я

branch_3D7B:
    CALL sub_3400             ; 3D7B ПВ
    JMP loop_3D49             ; 3D7D БП

; Traced | reads $3A,$40 | writes $31,$3B,$5C
call_3FEB_3D7F:
    CALL store_5c_3FEB        ; 3D7F ПВ
    ADD [$3A]                 ; 3D81 +Я
    SUBK 1                    ; 3D83 −К
    BW2 branch_3D8C           ; 3D84 УП2
    ADDI $20                  ; 3D86 +С ?
    CALL call_2138_2DB1       ; 3D88 ПВ ?
    JMP loop_3D61             ; 3D8A БП ?

branch_3D8C:
    CALL sub_3385             ; 3D8C ПВ
    JMP loop_3D5D             ; 3D8E БП

; Traced
dispatch_3D90:
    DISPATCH $37              ; 3D90 ПК
    .byte lo(call_38ED_375A)  ; 3D92 dispatch offsets

; Traced
call_32F4_3D93:
    CALL multiply_path        ; 3D93 ПВ
    JMP loop_3D28             ; 3D95 БП

; Traced
call_32F8_3D97:
    CALL arithmetic_common    ; 3D97 ПВ
    JMP loop_3D28             ; 3D99 БП

; Traced | writes $3C,$42
call_3FE0_3D9B:
    CALL sub_3FE0             ; 3D9B ПВ
    JMP loop_3D1F             ; 3D9D БП

; Traced | reads $22 | writes $22
case_3D9F:
    ADD B2                    ; 3D9F +В
    XORI $80                  ; 3DA0 ДС
    ST B2                     ; 3DA2 ↑В
    JMP call_32F8_3D97        ; 3DA3 БП
    .byte $1F, $E2, $2F, $1F, $1F, $DE ; 3DA5 unclassified

loop_3DAB:
    BW1 loop_3D21             ; 3DAB УП1
    JMP loop_3D22             ; 3DAD БП

; Traced
call_3269_3DAF:
    CALL call_3258_3269       ; 3DAF ПВ
    JMP loop_3D28             ; 3DB1 БП

; Traced
call_3258_3DB3:
    CALL call_21BE_3258       ; 3DB3 ПВ
    CALL call_32F6_328F       ; 3DB5 ПВ
    JMP loop_3D28             ; 3DB7 БП

; Traced | reads $38
case_3DB9:
    ADD [$38]                 ; 3DB9 +Я
    SUBK 1                    ; 3DBB −К
    BW2 branch_3DC1           ; 3DBC УП2
    DISPATCH $3C              ; 3DBE ПК
    .byte lo(call_2054_3C5C)  ; 3DC0 dispatch offsets

branch_3DC1:
    ADDI $73                  ; 3DC1 +С
    CALL store_a2_215B        ; 3DC3 ПВ
    DISPATCH $3C              ; 3DC5 ПК
    .byte lo(call_21E6_3C69)  ; 3DC7 dispatch offsets
    .byte $38, $01, $95, $24, $42, $21, $01, $2F ; 3DC8 unclassified
    .byte $AB, $01, $95, $68, $2C, $21, $2F, $E0 ; 3DD0 unclassified
    .byte $38, $38, $38, $01, $95, $68, $2D, $21 ; 3DD8 unclassified
    .byte $24, $42, $68, $2F, $AB, $01, $95, $68 ; 3DE0 unclassified
    .byte $2D, $E0, $2F, $22, $6C, $30, $3F, $24 ; 3DE8 unclassified
    .byte $2C                 ; 3DF0 unclassified

; Traced | writes $3C,$42
call_39FB_3DF1:
    CALL call_21C3_39FB       ; 3DF1 ПВ
    CALL sub_3FE2             ; 3DF3 ПВ
    JMP loop_3DAB             ; 3DF5 БП

; Traced
dispatch_3DF7:
    DISPATCH $3B              ; 3DF7 ПК
    .byte lo(case_3BEE)       ; 3DF9 dispatch offsets

; Traced | writes $3C,$42
call_39FB_3DFA:
    CALL call_21C3_39FB       ; 3DFA ПВ
    CALL sub_3FE0             ; 3DFC ПВ
    JMP loop_3DAB             ; 3DFE БП

.org $3E00

; Static candidate
sub_3E00:
    ADD [$7E]                 ; 3E00 +Я ?
    ST A1                     ; 3E02 ↑А ?
    ADD [$7F]                 ; 3E03 +Я ?
    ST A2                     ; 3E05 ↑А ?
    ADD A1                    ; 3E06 +А ?
    ST A3                     ; 3E07 ↑А ?
    ADD A2                    ; 3E08 +А ?
    ST A4                     ; 3E09 ↑А ?
    CALL sub_25EF             ; 3E0A ПВ ?
    CALL sub_25EF             ; 3E0C ПВ ?
    ADD A3                    ; 3E0E +А ?
    ST A1                     ; 3E0F ↑А ?
    ADD A4                    ; 3E10 +А ?
    ST A2                     ; 3E11 ↑А ?
    CALL sub_25EF             ; 3E12 ПВ ?
    ADD [$7E]                 ; 3E14 +Я ?
    ST A1                     ; 3E16 ↑А ?
    ADD [$7F]                 ; 3E17 +Я ?
    ST A2                     ; 3E19 ↑А ?
    CALL sub_25EF             ; 3E1A ПВ ?
    RET                       ; 3E1C ВВ ?

; Static candidate
call_3E00_3E1D:
    CALL sub_3E00             ; 3E1D ПВ ?
    ADD [$74]                 ; 3E1F +Я ?
    ST A1                     ; 3E21 ↑А ?
    ADD [$75]                 ; 3E22 +Я ?
    ST A2                     ; 3E24 ↑А ?
    CALL sub_25EF             ; 3E25 ПВ ?
    ADD A3                    ; 3E27 +А ?
    ST [$74]                  ; 3E28 ↑Я ?
    ADD A4                    ; 3E2A +А ?
    ST [$75]                  ; 3E2B ↑Я ?
    RET                       ; 3E2D ВВ ?

; Traced | reads 8 addresses | writes 6 addresses
sub_3E2E:
    ADD [$7E]                 ; 3E2E +Я
    ST A1                     ; 3E30 ↑А
    ADD [$7F]                 ; 3E31 +Я
    ST A2                     ; 3E33 ↑А
    ADD A1                    ; 3E34 +А
    ST A3                     ; 3E35 ↑А
    ADD A2                    ; 3E36 +А
    ST A4                     ; 3E37 ↑А
    CALL sub_25EF             ; 3E38 ПВ
    ADD A3                    ; 3E3A +А
    ST A1                     ; 3E3B ↑А
    ADD A4                    ; 3E3C +А
    ST A2                     ; 3E3D ↑А
    CALL sub_25EF             ; 3E3E ПВ
    ADD [$74]                 ; 3E40 +Я
    ST A1                     ; 3E42 ↑А
    ADD [$75]                 ; 3E43 +Я
    ST A2                     ; 3E45 ↑А
    CALL sub_25EF             ; 3E46 ПВ
    ADD A3                    ; 3E48 +А
    ST [$74]                  ; 3E49 ↑Я
    ADD A4                    ; 3E4B +А
    ST [$75]                  ; 3E4C ↑Я
    RET                       ; 3E4E ВВ

; Traced | reads 11 addresses | writes 973 addresses
sub_3E4F:
    PAGE                      ; 3E4F УСМ
    ADD [A0]                  ; 3E50 +(А)
    ST B0                     ; 3E51 ↑В
    ADD A1                    ; 3E52 +А
    PAGE                      ; 3E53 УСМ
    ADD B0                    ; 3E54 +В
    ST [A2]                   ; 3E55 ↑(А)
    ADD A2                    ; 3E56 +А
    ADDK.ST 1                 ; 3E57 +К↑
    BW2 branch_3E63           ; 3E58 УП2

loop_3E5A:
    ADD A0                    ; 3E5A +А
    SUBK.ST 1                 ; 3E5B −К↑
    ADD B4                    ; 3E5C +В
    SUBK.ST 2                 ; 3E5D −К↑
    ADD B4                    ; 3E5E +В
    SUBK 1                    ; 3E5F −К
    BW2 sub_3E4F              ; 3E60 УП2
    RET                       ; 3E62 ВВ

branch_3E63:
    ADD A1                    ; 3E63 +А
    ADDK.ST 1                 ; 3E64 +К↑
    JMP loop_3E5A             ; 3E65 БП

; Traced | reads 7 addresses | writes 276 addresses
store_a2_3E67:
    ST A2                     ; 3E67 ↑А
    ADD B2                    ; 3E68 +В
    ST B1                     ; 3E69 ↑В
    ADDI $07                  ; 3E6A +С
    JMP branch_3E73           ; 3E6C БП
    .byte $F2, $83, $C1, $23, $0F ; 3E6E unclassified

branch_3E73:
    ST A0                     ; 3E73 ↑А
    ADD [$5B]                 ; 3E74 +Я
    ST B4                     ; 3E76 ↑В
    PAGE                      ; 3E77 УСМ
    ADD [A2]                  ; 3E78 +(А)
    ST A1                     ; 3E79 ↑А
    ADD A2                    ; 3E7A +А
    ADDK.ST 1                 ; 3E7B +К↑
    ADD [A2]                  ; 3E7C +(А)
    ST A2                     ; 3E7D ↑А
    CALL sub_3E4F             ; 3E7E ПВ
    ADD A1                    ; 3E80 +А
    PAGE                      ; 3E81 УСМ
    ADD B1                    ; 3E82 +В
    ST [A2]                   ; 3E83 ↑(А)
    RET                       ; 3E84 ВВ

; Traced | reads 891 addresses | writes 13 addresses
store_a2_3E85:
    ST A2                     ; 3E85 ↑А
    ADDI $0F                  ; 3E86 +С
    JMP branch_3E8D           ; 3E88 БП

; Traced | reads 891 addresses | writes 13 addresses
store_a2_3E8A:
    ST A2                     ; 3E8A ↑А
    ADDI $07                  ; 3E8B +С

branch_3E8D:
    ST A0                     ; 3E8D ↑А
    ADD [$5B]                 ; 3E8E +Я
    ST B4                     ; 3E90 ↑В
    PAGE                      ; 3E91 УСМ
    ADD [A2]                  ; 3E92 +(А)
    ST A1                     ; 3E93 ↑А
    ADD A2                    ; 3E94 +А
    ADDK.ST 1                 ; 3E95 +К↑
    ADD [A2]                  ; 3E96 +(А)
    ST A2                     ; 3E97 ↑А

loop_3E98:
    ADD A1                    ; 3E98 +А
    PAGE                      ; 3E99 УСМ
    ADD [A2]                  ; 3E9A +(А)
    ST B0                     ; 3E9B ↑В
    PAGE                      ; 3E9C УСМ
    ADD B0                    ; 3E9D +В
    ST [A0]                   ; 3E9E ↑(А)
    ADD A2                    ; 3E9F +А
    ADDK.ST 1                 ; 3EA0 +К↑
    BW2 branch_3EB7           ; 3EA1 УП2

loop_3EA3:
    ADD A0                    ; 3EA3 +А
    SUBK.ST 1                 ; 3EA4 −К↑
    ADD B4                    ; 3EA5 +В
    SUBK.ST 2                 ; 3EA6 −К↑
    ADD B4                    ; 3EA7 +В
    SUBK 1                    ; 3EA8 −К
    BW2 loop_3E98             ; 3EA9 УП2
    CALL sub_2646             ; 3EAB ПВ
    ADD [A2]                  ; 3EAD +(А)
    ST B0                     ; 3EAE ↑В
    ADD A0                    ; 3EAF +А
    ADDI $08                  ; 3EB0 +С
    BNW1 branch_3EBB          ; 3EB2 УП0
    ADD B0                    ; 3EB4 +В
    ST B2                     ; 3EB5 ↑В
    RET                       ; 3EB6 ВВ

branch_3EB7:
    ADD A1                    ; 3EB7 +А
    ADDK.ST 1                 ; 3EB8 +К↑
    JMP loop_3EA3             ; 3EB9 БП

branch_3EBB:
    ADD B0                    ; 3EBB +В
    ST B3                     ; 3EBC ↑В
    RET                       ; 3EBD ВВ

; Traced | reads 7 addresses | writes 7 addresses
sub_3EBE:
    ADD B2                    ; 3EBE +В
    ST B1                     ; 3EBF ↑В
    ADDI $07                  ; 3EC0 +С
    JMP branch_3EC8           ; 3EC2 БП

; Traced | reads 7 addresses | writes 7 addresses
sub_3EC4:
    ADD B3                    ; 3EC4 +В
    ST B1                     ; 3EC5 ↑В
    ADDI $0F                  ; 3EC6 +С

branch_3EC8:
    ST A0                     ; 3EC8 ↑А
    ADD [$5B]                 ; 3EC9 +Я
    ST B4                     ; 3ECB ↑В
    ADD [pointer_3_high]      ; 3ECC +Я
    ST A1                     ; 3ECE ↑А
    ADD [pointer_3_low]       ; 3ECF +Я
    ST A2                     ; 3ED1 ↑А
    CALL sub_3E4F             ; 3ED2 ПВ
    ADD A1                    ; 3ED4 +А
    ST [pointer_3_high]       ; 3ED5 ↑Я
    ADD A2                    ; 3ED7 +А
    ST [pointer_3_low]        ; 3ED8 ↑Я
    ADD B1                    ; 3EDA +В
    CALL store_b0_2251        ; 3EDB ПВ
    RET                       ; 3EDD ВВ

; Static candidate | reads $5B,$6C,$6D | writes $18,$19,$1A,$24
call_2195_3EDE:
    CALL call_2190_2195       ; 3EDE ПВ ?
    ST B2                     ; 3EE0 ↑В ?
    ADDI $05                  ; 3EE1 +С ?
    JMP branch_3EF2           ; 3EE3 БП ?

; Traced | reads $5B,$6C,$6D | writes 5 addresses
call_2195_3EE5:
    CALL call_2190_2195       ; 3EE5 ПВ
    ST B3                     ; 3EE7 ↑В
    ADDI $0D                  ; 3EE8 +С
    JMP branch_3EF2           ; 3EEA БП
    .byte $01, $95, $25, $5F, $23, $95 ; 3EEC unclassified

branch_3EF2:
    ST A0                     ; 3EF2 ↑А
    ADD [$5B]                 ; 3EF3 +Я
    ST B4                     ; 3EF5 ↑В
    ADD [pointer_3_high]      ; 3EF6 +Я
    ST A1                     ; 3EF8 ↑А
    ADD [pointer_3_low]       ; 3EF9 +Я
    ST A2                     ; 3EFB ↑А
    DISPATCH $05              ; 3EFC ПК
    .byte lo(case_05A2)       ; 3EFE dispatch offsets
    .byte $38                 ; 3EFF unclassified

.org $3F00

; Traced | reads 115 addresses | writes 9 addresses
case_3F00:
    ADD B4                    ; 3F00 +В
    XORI $06                  ; 3F01 ДС
    BW1 branch_3F06           ; 3F03 УП1
    SUBK 3                    ; 3F05 −К ?

branch_3F06:
    ADD B0                    ; 3F06 +В
    ST A0                     ; 3F07 ↑А

loop_3F08:
    ADD A2                    ; 3F08 +А
    SUBK.ST 1                 ; 3F09 −К↑
    BW2 branch_3F0E           ; 3F0A УП2
    ADD A1                    ; 3F0C +А ?
    SUBK.ST 1                 ; 3F0D −К↑ ?

branch_3F0E:
    ADD A1                    ; 3F0E +А
    PAGE                      ; 3F0F УСМ
    ADD [A2]                  ; 3F10 +(А)
    ST B0                     ; 3F11 ↑В
    PAGE                      ; 3F12 УСМ
    ADD B0                    ; 3F13 +В
    ST [A0]                   ; 3F14 ↑(А)
    ADD A0                    ; 3F15 +А
    ADDK.ST 1                 ; 3F16 +К↑
    ADD B4                    ; 3F17 +В
    SUBK.ST 2                 ; 3F18 −К↑
    ADD B4                    ; 3F19 +В
    SUBK 1                    ; 3F1A −К
    BW2 loop_3F08             ; 3F1B УП2
    ADD A1                    ; 3F1D +А
    ST [pointer_3_high]       ; 3F1E ↑Я
    ADD A2                    ; 3F20 +А
    ST [pointer_3_low]        ; 3F21 ↑Я
    RET                       ; 3F23 ВВ
    .byte $8F, $20, $DA, $2C, $39, $30, $36, $DA ; 3F24 unclassified
    .byte $19, $FB, $14, $C0, $00, $B2, $19, $F5 ; 3F2C unclassified
    .byte $31, $09, $7F, $1E, $BE, $30, $39, $50 ; 3F34 unclassified

; Traced | reads $43
call_20B2_3F3C:
    CALL sub_20B2             ; 3F3C ПВ
    BANK                      ; 3F3E УСП
    CALL sub_09C7             ; 3F3F ПВ
    CALL sub_3EC4             ; 3F41 ПВ
    CALL sub_3EBE             ; 3F43 ПВ
    ADD [$43]                 ; 3F45 +Я
    SUBK 1                    ; 3F47 −К
    BW2 branch_3F79           ; 3F48 УП2
    DISPATCH $3C              ; 3F4A ПК
    .byte lo(call_2152_3CA8)  ; 3F4C dispatch offsets

; Traced | reads $38,$5B | writes $3B,$7E,$7F
call_2A49_3F4D:
    CALL call_2152_2A49       ; 3F4D ПВ
    ADDI $74                  ; 3F4F +С
    CALL store_a1_2175        ; 3F51 ПВ
    CALL sub_32A6             ; 3F53 ПВ
    ST [$3B]                  ; 3F55 ↑Я
    ADD [$38]                 ; 3F57 +Я
    XORI $00                  ; 3F59 ДС
    BW1 branch_3F5F           ; 3F5B УП1
    CALL sub_333D             ; 3F5D ПВ

branch_3F5F:
    CALL sub_2E6C             ; 3F5F ПВ
    BW1 branch_3F75           ; 3F61 УП1
    CALL sub_2312             ; 3F63 ПВ
    CALL sub_22BD             ; 3F65 ПВ
    BNW1 branch_3F73          ; 3F67 УП0
    ADD [$5B]                 ; 3F69 +Я
    XORI $06                  ; 3F6B ДС
    BNW1 branch_3F73          ; 3F6D УП0
    CALL sub_3E2E             ; 3F6F ПВ
    JMP branch_3F75           ; 3F71 БП

branch_3F73:
    CALL call_3E00_3E1D       ; 3F73 ПВ ?

branch_3F75:
    ST [$7E]                  ; 3F75 ↑Я
    ST [$7F]                  ; 3F77 ↑Я

branch_3F79:
    DISPATCH $39              ; 3F79 ПК
    .byte lo(case_395D)       ; 3F7B dispatch offsets

; Traced | writes $42
call_22B8_3F7C:
    CALL sub_22B8             ; 3F7C ПВ
    BW1 branch_3F88           ; 3F7E УП1
    ADD [$42]                 ; 3F80 +Я ?
    ST B0                     ; 3F82 ↑В ?
    ADDI $74                  ; 3F83 +С ?
    CALL write_pointed_byte   ; 3F85 ПВ ?
    RET                       ; 3F87 ВВ ?

branch_3F88:
    CALL call_22C2_3F91       ; 3F88 ПВ
    ST [$42]                  ; 3F8A ↑Я
    ADDI $74                  ; 3F8C +С
    CALL store_a2_3E67        ; 3F8E ПВ
    RET                       ; 3F90 ВВ

; Traced | reads $38,$3D | writes $3D
call_22C2_3F91:
    CALL sub_22C2             ; 3F91 ПВ
    BNW1 branch_3FA9          ; 3F93 УП0
    ADD [$3D]                 ; 3F95 +Я
    XORI $00                  ; 3F97 ДС
    BW1 branch_3FA9           ; 3F99 УП1
    ST [$3D]                  ; 3F9B ↑Я
    ADD [$38]                 ; 3F9D +Я
    SUBK 1                    ; 3F9F −К
    BW2 branch_3FA6           ; 3FA0 УП2
    BANK                      ; 3FA2 УСП ?
    CALL sub_0878             ; 3FA3 ПВ ?
    RET                       ; 3FA5 ВВ ?

branch_3FA6:
    BANK                      ; 3FA6 УСП
    CALL sub_0879             ; 3FA7 ПВ

branch_3FA9:
    RET                       ; 3FA9 ВВ

; Static candidate
sub_3FAA:
    ADD BA                    ; 3FAA +В ?
    SUBK 1                    ; 3FAB −К ?
    BNW1 branch_3FB0          ; 3FAC УП0 ?
    CALL sub_29F8             ; 3FAE ПВ ?

branch_3FB0:
    RET                       ; 3FB0 ВВ ?

; Static candidate
call_335B_3FB1:
    CALL sub_335B             ; 3FB1 ПВ ?
    CALL sub_20B2             ; 3FB3 ПВ ?
    ADD [$42]                 ; 3FB5 +Я ?
    ST A4                     ; 3FB7 ↑А ?
    CALL call_22B8_3305       ; 3FB8 ПВ ?
    RET                       ; 3FBA ВВ ?

; Traced
sub_3FBB:
    ADDI $8A                  ; 3FBB +С
    CALL store_b0_21EB        ; 3FBD ПВ
    RET                       ; 3FBF ВВ

; Traced
call_32E7_3FC0:
    CALL sub_32E7             ; 3FC0 ПВ
    CALL sub_3FF7             ; 3FC2 ПВ
    RET                       ; 3FC4 ВВ

; Traced | reads $5B
sub_3FC5:
    ADDI $E3                  ; 3FC5 +С
    CALL copy_pointer         ; 3FC7 ПВ

loop_3FC9:
    ADDI $39                  ; 3FC9 +С
    CALL call_207B_2082       ; 3FCB ПВ
    BW1 branch_3FD0           ; 3FCD УП1
    RET                       ; 3FCF ВВ

branch_3FD0:
    CALL sub_3300             ; 3FD0 ПВ
    ADD [$5B]                 ; 3FD2 +Я
    XORI $06                  ; 3FD4 ДС
    BNW1 loop_3FC9            ; 3FD6 УП0
    ADDI $33                  ; 3FD8 +С
    CALL add_low_digit        ; 3FDA ПВ
    JMP loop_3FC9             ; 3FDC БП
    .byte $23, $10            ; 3FDE unclassified

; Traced
sub_3FE0:
    ADDI $10                  ; 3FE0 +С

; Traced | reads $24
sub_3FE2:
    ADDI $40                  ; 3FE2 +С
    BANK                      ; 3FE4 УСП
    CALL store_a0_0847        ; 3FE5 ПВ
    SUB B4                    ; 3FE7 −В
    RET                       ; 3FE8 ВВ

; Traced
sub_3FE9:
    ADDI $82                  ; 3FE9 +С

; Traced | writes $31,$5C
store_5c_3FEB:
    ST [$5C]                  ; 3FEB ↑Я
    ADDK 4                    ; 3FED +К
    ST [$31]                  ; 3FEE ↑Я
    RET                       ; 3FF0 ВВ

; Traced
sub_3FF1:
    ADDI $7E                  ; 3FF1 +С
    CALL store_a0_21A4        ; 3FF3 ПВ
    BW1 branch_3FFB           ; 3FF5 УП1

; Traced
sub_3FF7:
    ADDI $7F                  ; 3FF7 +С
    CALL decrement_pointer    ; 3FF9 ПВ

branch_3FFB:
    RET                       ; 3FFB ВВ

; Traced
sub_3FFC:
    BANK                      ; 3FFC УСП
    CALL sub_1131             ; 3FFD ПВ
    RET                       ; 3FFF ВВ
