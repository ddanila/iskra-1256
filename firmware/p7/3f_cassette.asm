; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3F00

; inferred · Media study, call from 20E0
; Traced | reads $1D,$5D | writes $60
tape_entry_3f00:
    ADD [$5D]                 ; 3F00 +Я
    ST [$60]                  ; 3F02 ↑Я
    CALL sub_3FF2             ; 3F04 ПВ
    CALL store_30_3706        ; 3F06 ПВ
    BANK                      ; 3F08 УСП
    CALL save_work_position   ; 3F09 ПВ
    ADD A5                    ; 3F0B +А
    XORI $1C                  ; 3F0C ДС
    BNW1 branch_3F5A          ; 3F0E УП0
    CALL sub_374E             ; 3F10 ПВ
    CALL sub_3E1B             ; 3F12 ПВ
    ADDK 1                    ; 3F14 +К
    BNW1 sub_3F1F             ; 3F15 УП0
    CALL call_386D_36F7       ; 3F17 ПВ ?

; Static candidate
sub_3F19:
    ADD [position_page]       ; 3F19 +Я ?
    ST BA                     ; 3F1B ↑В ?
    ADD [position_low]        ; 3F1C +Я ?
    ST BC                     ; 3F1E ↑В ?

; Traced | reads 6 addresses | writes $19,$2A,$2C
sub_3F1F:
    ADD [$78]                 ; 3F1F +Я
    ST A1                     ; 3F21 ↑А

loop_3F22:
    BANK                      ; 3F22 УСП
    CALL sub_0A05             ; 3F23 ПВ
    ADD A5                    ; 3F25 +А
    XORI $17                  ; 3F26 ДС
    BW1 branch_3F34           ; 3F28 УП1
    CALL store_a0_2100        ; 3F2A ПВ
    ADD A1                    ; 3F2C +А
    SUBK.ST 1                 ; 3F2D −К↑
    ADD A7                    ; 3F2E +А
    ST BC                     ; 3F2F ↑В
    ADD BD                    ; 3F30 +В
    ST BA                     ; 3F31 ↑В
    JMP loop_3F22             ; 3F32 БП

branch_3F34:
    CALL sub_2F8E             ; 3F34 ПВ
    ADD A5                    ; 3F36 +А
    XORI $1C                  ; 3F37 ДС
    BNW1 branch_3F4F          ; 3F39 УП0
    SUB.H A3                  ; 3F3B −СА
    BNW1 branch_3F57          ; 3F3C УП0
    CALL copy_tail            ; 3F3E ПВ ?
    BANK                      ; 3F40 УСП ?
    CALL sub_1400             ; 3F41 ПВ ?
    ADD [$85]                 ; 3F43 +Я ?
    ADDK 1                    ; 3F45 +К ?
    BW2 branch_3F4A           ; 3F46 УП2 ?
    JMP sub_3FC8              ; 3F48 БП ?

branch_3F4A:
    BANK                      ; 3F4A УСП ?
    CALL store_a7_1E93        ; 3F4B ПВ ?
    CALL loop_body            ; 3F4D ПВ ?

branch_3F4F:
    CALL sub_2F8A             ; 3F4F ПВ
    CALL sub_3000             ; 3F51 ПВ
    SUBK 2                    ; 3F53 −К
    SUB A1                    ; 3F54 −А
    JMP loop_3F22             ; 3F55 БП

branch_3F57:
    BANK                      ; 3F57 УСП
    CALL call_1E90_01C1       ; 3F58 ПВ

branch_3F5A:
    CALL call_31F9_3B10       ; 3F5A ПВ ?
    ADD [$39]                 ; 3F5C +Я ?
    XORI $01                  ; 3F5E ДС ?
    BW1 branch_3F77           ; 3F60 УП1 ?
    CALL sub_3D92             ; 3F62 ПВ ?
    ADDI $2C                  ; 3F64 +С ?
    ST B5                     ; 3F66 ↑В ?
    CALL call_2A00_2C26       ; 3F67 ПВ ?
    ADD [$57]                 ; 3F69 +Я ?
    ST B5                     ; 3F6B ↑В ?
    CALL call_2A00_2C26       ; 3F6C ПВ ?
    BANK                      ; 3F6E УСП ?
    CALL next_program_position ; 3F6F ПВ ?
    ADD A7                    ; 3F71 +А ?
    ST BC                     ; 3F72 ↑В ?
    ADD BD                    ; 3F73 +В ?
    ST BA                     ; 3F74 ↑В ?
    JMP sub_3F1F              ; 3F75 БП ?

branch_3F77:
    CALL call_31F9_26ED       ; 3F77 ПВ ?
    ADDK 1                    ; 3F79 +К ?
    BW2 branch_3FFE           ; 3F7A УП2 ?
    JMP sub_3F19              ; 3F7C БП ?

; inferred · Media study, call from 20E6
; Traced | reads 9 addresses | writes 5 addresses
tape_entry_3f7e:
    ADD [$5E]                 ; 3F7E +Я
    ST [$60]                  ; 3F80 ↑Я
    CALL sub_2CE0             ; 3F82 ПВ
    CALL sub_31F9             ; 3F84 ПВ
    ADD A5                    ; 3F86 +А
    XORI $1C                  ; 3F87 ДС
    BNW1 branch_3FD6          ; 3F89 УП0
    CALL sub_2BDD             ; 3F8B ПВ
    ST A7                     ; 3F8D ↑А
    BANK                      ; 3F8E УСП
    CALL sub_00B1             ; 3F8F ПВ

loop_3F91:
    ST B2                     ; 3F91 ↑В
    ADD [$78]                 ; 3F92 +Я
    ST A1                     ; 3F94 ↑А

loop_3F95:
    BANK                      ; 3F95 УСП
    CALL save_program_position ; 3F96 ПВ

loop_3F98:
    ADD A1                    ; 3F98 +А
    ST [$78]                  ; 3F99 ↑Я
    BANK                      ; 3F9B УСП
    CALL sub_0948             ; 3F9C ПВ
    ADD [$31]                 ; 3F9E +Я
    XORI $01                  ; 3FA0 ДС
    BW1 branch_3FCD           ; 3FA2 УП1
    ADD [$38]                 ; 3FA4 +Я
    SUB BA                    ; 3FA6 −В
    SUBK 1                    ; 3FA7 −К
    BW2 loop_3F95             ; 3FA8 УП2
    ADD [$37]                 ; 3FAA +Я
    SUB BC                    ; 3FAC −В
    SUBK 1                    ; 3FAD −К
    BW2 loop_3F95             ; 3FAE УП2

; Traced | reads $1D | writes $19
call_2F93_3FB0:
    CALL call_27F2_2F93       ; 3FB0 ПВ
    SUBK 1                    ; 3FB2 −К
    ST A1                     ; 3FB3 ↑А
    BANK                      ; 3FB4 УСП
    CALL sub_0A05             ; 3FB5 ПВ
    ADD A5                    ; 3FB7 +А
    XORI $01                  ; 3FB8 ДС
    BNW1 branch_3FC0          ; 3FBA УП0
    CALL call_28E0_2AF4       ; 3FBC ПВ
    JMP call_2F93_3FB0        ; 3FBE БП

branch_3FC0:
    SUBK 1                    ; 3FC0 −К
    ST A1                     ; 3FC1 ↑А
    CALL sub_27F0             ; 3FC2 ПВ
    CALL call_28E0_288C       ; 3FC4 ПВ

; Traced
call_204A_3FC6:
    CALL loc_204a             ; 3FC6 ПВ

; Traced | reads 6 addresses | writes $78
sub_3FC8:
    BANK                      ; 3FC8 УСП
    CALL sub_16F7             ; 3FC9 ПВ
    CALL loop_body            ; 3FCB ПВ

branch_3FCD:
    ADD [$78]                 ; 3FCD +Я ?
    ST A1                     ; 3FCF ↑А ?
    CALL call_27F2_2F93       ; 3FD0 ПВ ?
    CALL call_28E0_2AF4       ; 3FD2 ПВ ?
    JMP loop_3F98             ; 3FD4 БП ?

branch_3FD6:
    CALL call_31F9_3B10       ; 3FD6 ПВ ?
    ADD [$39]                 ; 3FD8 +Я ?
    XORI $01                  ; 3FDA ДС ?
    BNW1 branch_3FEF          ; 3FDC УП0 ?
    CALL call_31F9_26ED       ; 3FDE ПВ ?
    ADDK 1                    ; 3FE0 +К ?
    BW2 branch_3FEB           ; 3FE1 УП2 ?

loop_3FE3:
    ADD [position_low]        ; 3FE3 +Я ?
    ST A7                     ; 3FE5 ↑А ?
    ADD [position_page]       ; 3FE6 +Я ?
    ST BD                     ; 3FE8 ↑В ?
    JMP loop_3F91             ; 3FE9 БП ?

branch_3FEB:
    CALL call_29E4_386D       ; 3FEB ПВ ?
    JMP loop_3FE3             ; 3FED БП ?

branch_3FEF:
    BANK                      ; 3FEF УСП ?
    CALL sub_13E4             ; 3FF0 ПВ ?

; Traced | reads $67 | writes $66
sub_3FF2:
    ADD [$67]                 ; 3FF2 +Я
    ADDK 1                    ; 3FF4 +К
    ST [$66]                  ; 3FF5 ↑Я
    RET                       ; 3FF7 ВВ

; Static candidate
sub_3FF8:
    ADD B2                    ; 3FF8 +В ?
    ST BD                     ; 3FF9 ↑В ?
    ADD [$78]                 ; 3FFA +Я ?
    ST A1                     ; 3FFC ↑А ?
    RET                       ; 3FFD ВВ ?

branch_3FFE:
    CALL call_386D_333C       ; 3FFE ПВ ?
