; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1E00

; Traced | reads $18,$1A,$1C,$6C | writes $6C
sub_1E00:
    ADDK 1                    ; 1E00 +К
    ST [$6C]                  ; 1E01 ↑Я
    SUB.L A4                  ; 1E03 −МА
    BW2 branch_1E0B           ; 1E04 УП2
    ADD.L A4                  ; 1E06 +МА ?
    CALL sub_0E00             ; 1E07 ПВ ?
    JMP branch_1E0D           ; 1E09 БП ?

branch_1E0B:
    ST [$6C]                  ; 1E0B ↑Я

branch_1E0D:
    SUB.H A2                  ; 1E0D −СА
    BW2 branch_1E18           ; 1E0E УП2
    ADDK 1                    ; 1E10 +К
    ST [$6C]                  ; 1E11 ↑Я

loop_1E13:
    ADD.H A2                  ; 1E13 +СА
    CALL sub_0E00             ; 1E14 ПВ
    JMP branch_1E1D           ; 1E16 БП

branch_1E18:
    ADD [$6C]                 ; 1E18 +Я
    SUBK 1                    ; 1E1A −К
    BW2 loop_1E13             ; 1E1B УП2

branch_1E1D:
    SUB.L A2                  ; 1E1D −МА
    BW2 branch_1E28           ; 1E1E УП2
    ADDK 1                    ; 1E20 +К
    ST [$6C]                  ; 1E21 ↑Я

loop_1E23:
    ADD.L A2                  ; 1E23 +МА
    CALL sub_0E00             ; 1E24 ПВ
    JMP branch_1E2D           ; 1E26 БП

branch_1E28:
    ADD [$6C]                 ; 1E28 +Я
    SUBK 1                    ; 1E2A −К
    BW2 loop_1E23             ; 1E2B УП2

branch_1E2D:
    SUB.H A0                  ; 1E2D −СА
    BW2 branch_1E35           ; 1E2E УП2

loop_1E30:
    ADD.H A0                  ; 1E30 +СА
    CALL sub_0E00             ; 1E31 ПВ
    JMP branch_1E3A           ; 1E33 БП

branch_1E35:
    ADD [$6C]                 ; 1E35 +Я
    SUBK 1                    ; 1E37 −К
    BW2 loop_1E30             ; 1E38 УП2

branch_1E3A:
    ADD.L A0                  ; 1E3A +МА
    CALL sub_0E00             ; 1E3B ПВ
    RET                       ; 1E3D ВВ

; Traced
sub_1E3E:
    ADDK 1                    ; 1E3E +К

; Traced
sub_1E3F:
    ADDK 1                    ; 1E3F +К

; Traced
sub_1E40:
    ADDK 1                    ; 1E40 +К

; Traced
sub_1E41:
    ADDK 2                    ; 1E41 +К

; Traced
sub_1E42:
    ADDK 1                    ; 1E42 +К

; Traced
sub_1E43:
    ADDK 1                    ; 1E43 +К

; Traced
sub_1E44:
    ADDK 1                    ; 1E44 +К
    ADDK 4                    ; 1E45 +К

; Traced | writes $1D
sub_1E46:
    ADDK 2                    ; 1E46 +К
    ADDK 1                    ; 1E47 +К
    ST A5                     ; 1E48 ↑А

; observed · Read output selector $7F and call $11AA
; Traced | reads $1A,$1D,$7F | writes $1A | devices $05
choose_output:
    ST A2                     ; 1E49 ↑А
    ADD [output_device]       ; 1E4A +Я
    CALL device_io_11AA       ; 1E4C ПВ
    JMP wait_output_ready     ; 1E4E БП

; Traced | reads $1D | writes $1A
call_0914_1E50:
    CALL previous_program_byte ; 1E50 ПВ
    ADD A5                    ; 1E52 +А
    SUBK 1                    ; 1E53 −К
    ST A2                     ; 1E54 ↑А
    RET                       ; 1E55 ВВ
    .byte $3F                 ; 1E56 unclassified

; observed · Poll command 4 before character transfer
wait_output_ready:
    ADDK 4                    ; 1E57 +К
    IO                        ; 1E58 Вызов
    ST A2                     ; 1E59 ↑А
    BNW1 branch_1EF5          ; 1E5A УП0
    ADD.L A2                  ; 1E5C +МА
    XORI $01                  ; 1E5D ДС
    BW1 wait_output_ready     ; 1E5F УП1
    ADD.L A2                  ; 1E61 +МА
    XORI $02                  ; 1E62 ДС
    BNW1 branch_1EF5          ; 1E64 УП0
    ADD A5                    ; 1E66 +А
    XCHG                      ; 1E67 Обмен
    ST A2                     ; 1E68 ↑А
    ADDI write_character      ; 1E69 +С

; observed · Device 5 command 9
crt_write:
    IO                        ; 1E6B Вызов
    ST A2                     ; 1E6C ↑А
    BNW1 branch_1EF5          ; 1E6D УП0
    ADD.L A2                  ; 1E6F +МА
    XORI $01                  ; 1E70 ДС
    BW1 branch_1E79           ; 1E72 УП1
    ADD.L A2                  ; 1E74 +МА
    XORI $02                  ; 1E75 ДС
    BNW1 branch_1EF5          ; 1E77 УП0

branch_1E79:
    RET                       ; 1E79 ВВ

loop_1E7A:
    ADD A0                    ; 1E7A +А
    ADDK.ST 1                 ; 1E7B +К↑

; Traced | reads 9 addresses | writes 9 addresses
sub_1E7C:
    SUB [A0]                  ; 1E7C −(А)
    BNW1 branch_1E83          ; 1E7D УП0
    BW2 loop_1E7A             ; 1E7F УП2
    ADDI $06                  ; 1E81 +С

branch_1E83:
    ADDK 1                    ; 1E83 +К

loop_1E84:
    ADDI $99                  ; 1E84 +С
    SUB [A0]                  ; 1E86 −(А)
    ST [A0]                   ; 1E87 ↑(А)
    ADD A0                    ; 1E88 +А
    ADDK.ST 1                 ; 1E89 +К↑
    ADD A0                    ; 1E8A +А
    ANDI $07                  ; 1E8B ∧
    BNW1 loop_1E84            ; 1E8D УП0
    RET                       ; 1E8F ВВ

; Traced
sub_1E90:
    BANK                      ; 1E90 УСП
    CALL restore_program_start ; 1E91 ПВ

; Traced | reads $50 | writes $1F,$2D
store_a7_1E93:
    ST A7                     ; 1E93 ↑А
    ADD [ram_limit]           ; 1E94 +Я
    ST BD                     ; 1E96 ↑В
    CALL store_4e_02F6        ; 1E97 ПВ
    RET                       ; 1E99 ВВ

; Traced | reads $1D,$24,$2E | writes $1C,$2E,$2F
sub_1E9A:
    SUB B4                    ; 1E9A −В
    BNW1 loop_1EA1            ; 1E9B УП0
    CALL sub_1200             ; 1E9D ПВ
    CALL sub_123C             ; 1E9F ПВ

loop_1EA1:
    ADD BE                    ; 1EA1 +В
    XORI $31                  ; 1EA2 ДС
    BW1 loop_1EAB             ; 1EA4 УП1
    ADD BE                    ; 1EA6 +В
    XORI $C2                  ; 1EA7 ДС
    BNW1 branch_1EB0          ; 1EA9 УП0

loop_1EAB:
    ST A4                     ; 1EAB ↑А

loop_1EAC:
    ADDI $C0                  ; 1EAC +С
    JMP branch_1EB6           ; 1EAE БП

branch_1EB0:
    ADD BE                    ; 1EB0 +В
    ANDI $F0                  ; 1EB1 ∧
    ST A4                     ; 1EB3 ↑А
    ADDI $08                  ; 1EB4 +С

branch_1EB6:
    ST BF                     ; 1EB6 ↑В
    ST BE                     ; 1EB7 ↑В
    CALL sub_091A             ; 1EB8 ПВ
    ADD.H A5                  ; 1EBA +СА
    XORI $01                  ; 1EBB ДС
    BW1 branch_1EF7           ; 1EBD УП1
    SUB.H A5                  ; 1EBF −СА
    BW1 branch_1EF9           ; 1EC0 УП1
    CALL sub_0431             ; 1EC2 ПВ
    CALL sub_1B8E             ; 1EC4 ПВ

; Traced | reads $1D,$2E | writes $1C,$2E,$2F
sub_1EC6:
    ADD.H A5                  ; 1EC6 +СА
    XORI $0A                  ; 1EC7 ДС
    BNW1 loop_1EA1            ; 1EC9 УП0

; Traced | reads $24,$39 | writes $66
store_66_1ECB:
    ST [$66]                  ; 1ECB ↑Я
    SUB B4                    ; 1ECD −В
    BNW1 branch_1ED7          ; 1ECE УП0
    CALL sub_055B             ; 1ED0 ПВ
    SUBK 1                    ; 1ED2 −К
    ADD [$39]                 ; 1ED3 +Я
    BW2 branch_1EFB           ; 1ED5 УП2

branch_1ED7:
    CALL sub_180F             ; 1ED7 ПВ

; Traced | reads $1D | writes $1C
sub_1ED9:
    ADD.L A5                  ; 1ED9 +МА
    ST.H A4                   ; 1EDA ↑СА
    CALL call_0914_1527       ; 1EDB ПВ

; Traced | reads 6 addresses | writes 21 addresses
sub_1EDD:
    ADD BE                    ; 1EDD +В
    ADDI $70                  ; 1EDE +С
    ADDI $50                  ; 1EE0 +С
    BW2 sub_1E9A              ; 1EE2 УП2
    ADD A4                    ; 1EE4 +А
    SUBK.ST 1                 ; 1EE5 −К↑
    ADD BE                    ; 1EE6 +В
    XORI $C2                  ; 1EE7 ДС
    BNW1 branch_1EFD          ; 1EE9 УП0
    SUB B4                    ; 1EEB −В
    BW2 loop_1EAC             ; 1EEC УП2
    ADD [$5A]                 ; 1EEE +Я
    PAGE                      ; 1EF0 УСМ
    ADD A4                    ; 1EF1 +А
    ST [A0]                   ; 1EF2 ↑(А)
    JMP loop_1EAB             ; 1EF3 БП

branch_1EF5:
    CALL sub_13C7             ; 1EF5 ПВ ?

branch_1EF7:
    CALL sub_1520             ; 1EF7 ПВ

branch_1EF9:
    CALL sub_1B17             ; 1EF9 ПВ

branch_1EFB:
    CALL sub_13E4             ; 1EFB ПВ

branch_1EFD:
    CALL lookup_157A          ; 1EFD ПВ ?
    .byte $00                 ; 1EFF unclassified

.org $1F00

; Traced | reads $07,$19 | writes $25
sub_1F00:
    ADD [$07]                 ; 1F00 +Я
    SUBK 3                    ; 1F02 −К
    BW2 branch_1FEB           ; 1F03 УП2
    ADD [$07]                 ; 1F05 +Я
    SUBK 1                    ; 1F07 −К
    BNW1 branch_1F13          ; 1F08 УП0
    ADD [$07]                 ; 1F0A +Я
    SUBK 2                    ; 1F0C −К
    BNW1 branch_1F11          ; 1F0D УП0
    ADDI $64                  ; 1F0F +С

branch_1F11:
    ADDI $64                  ; 1F11 +С

branch_1F13:
    ADD A1                    ; 1F13 +А
    ST B5                     ; 1F14 ↑В
    BW2 branch_1FEB           ; 1F15 УП2
    RET                       ; 1F17 ВВ

; Traced | reads $1D
sub_1F18:
    ADD.L A5                  ; 1F18 +МА
    DISPATCH $1F              ; 1F19 ПК
    .byte lo(call_188C_1FED), lo(call_0914_1F8D), lo(case_1FF2), lo(case_1FEF) ; 1F1B dispatch offsets
    .byte $5A                 ; 1F1F unclassified
    .byte lo(case_1FF5)       ; 1F20 dispatch offsets
    .byte $43                 ; 1F21 unclassified
    .byte lo(device_io_1F26), lo(device_io_1F35) ; 1F22 dispatch offsets
    .byte $18, $18            ; 1F24 unclassified

; Traced | reads $F1,$F2,$F3 | writes $18,$F0 | devices $01,$20
device_io_1F26:
    ADD [$F3]                 ; 1F26 +Я
    CALL device_io_11AA       ; 1F28 ПВ
    ADD [$F2]                 ; 1F2A +Я
    XCHG                      ; 1F2C Обмен
    ST A0                     ; 1F2D ↑А
    ADD [$F1]                 ; 1F2E +Я
    IO                        ; 1F30 Вызов
    ST [$F0]                  ; 1F31 ↑Я
    CALL sub_180D             ; 1F33 ПВ

; Traced | reads $F1,$F3 | writes $F0,$F2 | devices $01
device_io_1F35:
    ADD [$F3]                 ; 1F35 +Я
    CALL device_io_11AA       ; 1F37 ПВ
    ADD [$F1]                 ; 1F39 +Я
    IO                        ; 1F3B Вызов
    ST [$F0]                  ; 1F3C ↑Я
    XCHG                      ; 1F3E Обмен
    ST [$F2]                  ; 1F3F ↑Я
    CALL sub_180D             ; 1F41 ПВ
    CALL previous_program_byte ; 1F43 ПВ ?
    ADD A5                    ; 1F45 +А ?
    CALL device_io_11AA       ; 1F46 ПВ ?
    CALL previous_program_byte ; 1F48 ПВ ?
    ADDI $0A                  ; 1F4A +С ?
    ST.H A5                   ; 1F4C ↑СА ?
    ADDK 4                    ; 1F4D +К ?
    ST B4                     ; 1F4E ↑В ?
    ADD B4                    ; 1F4F +В ?
    IO                        ; 1F50 Вызов ?
    XORI $02                  ; 1F51 ДС ?
    BNW1 branch_1FF8          ; 1F53 УП0 ?
    XCHG                      ; 1F55 Обмен ?
    ST [$F2]                  ; 1F56 ↑Я ?
    CALL sub_180F             ; 1F58 ПВ ?
    ADD [$43]                 ; 1F5A +Я ?
    CALL device_io_11AA       ; 1F5C ПВ ?

loop_1F5E:
    ADDK 4                    ; 1F5E +К ?
    IO                        ; 1F5F Вызов ?
    ST A2                     ; 1F60 ↑А ?
    ADD.L A2                  ; 1F61 +МА ?
    XORI $02                  ; 1F62 ДС ?
    BW1 branch_1F6D           ; 1F64 УП1 ?
    ADD.L A2                  ; 1F66 +МА ?
    XORI $01                  ; 1F67 ДС ?
    BW1 loop_1F5E             ; 1F69 УП1 ?
    CALL sub_13C5             ; 1F6B ПВ ?

branch_1F6D:
    CALL previous_program_byte ; 1F6D ПВ ?
    ADD.L A5                  ; 1F6F +МА ?
    DISPATCH $1F              ; 1F70 ПК ?
    .byte $76, $76, $75, $6C, $23, $0E, $27, $F0 ; 1F72 unclassified
    .byte $23, $0B, $29, $F0, $2C, $FA, $90, $20 ; 1F7A unclassified
    .byte $01, $2D, $8A, $90, $20, $02, $2C, $6B ; 1F82 unclassified
    .byte $C4, $18, $0F       ; 1F8A unclassified

; Traced | reads $19,$1D | writes $82,$84
call_0914_1F8D:
    CALL previous_program_byte ; 1F8D ПВ
    CALL sub_0767             ; 1F8F ПВ
    ADD A1                    ; 1F91 +А
    ST [$82]                  ; 1F92 ↑Я
    CALL previous_program_byte ; 1F94 ПВ
    ADD A5                    ; 1F96 +А
    ST [$84]                  ; 1F97 ↑Я
    CALL sub_180D             ; 1F99 ПВ
    CALL sub_0174             ; 1F9B ПВ ?

; Traced | reads 9 addresses | writes 12 addresses
call_0914_1F9D:
    CALL previous_program_byte ; 1F9D ПВ
    ADD A5                    ; 1F9F +А
    ST [$7C]                  ; 1FA0 ↑Я
    CALL call_16F0_012F       ; 1FA2 ПВ
    ADD [$62]                 ; 1FA4 +Я
    ST [$60]                  ; 1FA6 ↑Я
    ADD [$60]                 ; 1FA8 +Я
    XORI $01                  ; 1FAA ДС
    BNW1 branch_1FB0          ; 1FAC УП0
    CALL question_prompt      ; 1FAE ПВ

branch_1FB0:
    ADDI $EE                  ; 1FB0 +С
    CALL sub_0C00             ; 1FB2 ПВ

loop_1FB4:
    ADD B2                    ; 1FB4 +В
    ST A1                     ; 1FB5 ↑А
    ADD B2                    ; 1FB6 +В
    ST [$79]                  ; 1FB7 ↑Я
    ST B2                     ; 1FB9 ↑В
    CALL sub_0889             ; 1FBA ПВ
    ADD [$7C]                 ; 1FBC +Я
    ST A2                     ; 1FBE ↑А
    CALL sub_0381             ; 1FBF ПВ
    CALL sub_09E8             ; 1FC1 ПВ
    ADD BC                    ; 1FC3 +В
    ST [$7A]                  ; 1FC4 ↑Я
    ADD BA                    ; 1FC6 +В
    ST [$7B]                  ; 1FC7 ↑Я
    ADD B6                    ; 1FC9 +В
    ST [$77]                  ; 1FCA ↑Я
    ADD B0                    ; 1FCC +В
    ST [$78]                  ; 1FCD ↑Я
    ADDI $E4                  ; 1FCF +С
    ST BC                     ; 1FD1 ↑В
    ADDK 1                    ; 1FD2 +К
    CALL store_ba_06A4        ; 1FD3 ПВ
    BANK                      ; 1FD5 УСП
    CALL sub_2EF8             ; 1FD6 ПВ
    ST.L A3                   ; 1FD8 ↑МА
    BANK                      ; 1FD9 УСП
    CALL edit_continue        ; 1FDA ПВ
    CALL sub_06AA             ; 1FDC ПВ ?
    ADD [$62]                 ; 1FDE +Я ?
    XORI $01                  ; 1FE0 ДС ?
    BNW1 branch_1FFC          ; 1FE2 УП0 ?
    ADD [$79]                 ; 1FE4 +Я ?
    ST B2                     ; 1FE6 ↑В ?
    CALL call_1AD4_0CD9       ; 1FE7 ПВ ?
    JMP loop_1FB4             ; 1FE9 БП ?

branch_1FEB:
    CALL sub_13DB             ; 1FEB ПВ ?

; Traced
call_188C_1FED:
    CALL call_0914_188C       ; 1FED ПВ

; Traced
case_1FEF:
    BANK                      ; 1FEF УСП
    CALL call_205F_2200       ; 1FF0 ПВ

; Traced
case_1FF2:
    BANK                      ; 1FF2 УСП
    CALL call_32F4_2310       ; 1FF3 ПВ

; Traced
case_1FF5:
    BANK                      ; 1FF5 УСП
    CALL sub_3C92             ; 1FF6 ПВ

branch_1FF8:
    CALL sub_1D65             ; 1FF8 ПВ ?
    CALL sub_13C6             ; 1FFA ПВ ?

branch_1FFC:
    CALL sub_13EE             ; 1FFC ПВ ?
    CALL power_on             ; 1FFE ПВ ?
