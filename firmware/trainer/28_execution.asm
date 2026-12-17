; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $2800

; Traced | reads $18,$19,$1A | writes 10 addresses
call_206E_2800:
    CALL split_pair_offsets   ; 2800 ПВ
    ADD A0                    ; 2802 +А
    ST A2                     ; 2803 ↑А
    ADD A2                    ; 2804 +А
    CALL read_pointed_byte    ; 2805 ПВ
    ST [A1]                   ; 2807 ↑(А)
    ADD A1                    ; 2808 +А
    ADDK.ST 1                 ; 2809 +К↑
    ADD A2                    ; 280A +А
    ADDK 1                    ; 280B +К
    CALL increment_pointer    ; 280C ПВ
    ADD A2                    ; 280E +А
    CALL read_pointed_byte    ; 280F ПВ
    ST [A1]                   ; 2811 ↑(А)
    ADD A2                    ; 2812 +А
    ADDK 1                    ; 2813 +К
    RET                       ; 2814 ВВ
    .byte $38, $38            ; 2815 unclassified

; Traced | reads 11 addresses | writes $19,$1A,$20
call_206E_2817:
    CALL split_pair_offsets   ; 2817 ПВ
    ADD A0                    ; 2819 +А
    ST A2                     ; 281A ↑А
    ADD [A1]                  ; 281B +(А)
    ST B0                     ; 281C ↑В
    ADD A2                    ; 281D +А
    CALL write_pointed_byte   ; 281E ПВ
    ADD A1                    ; 2820 +А
    ADDK.ST 1                 ; 2821 +К↑
    ADD A2                    ; 2822 +А
    ADDK 1                    ; 2823 +К
    CALL increment_pointer    ; 2824 ПВ
    ADD [A1]                  ; 2826 +(А)
    ST B0                     ; 2827 ↑В
    ADD A2                    ; 2828 +А
    CALL write_pointed_byte   ; 2829 ПВ
    ADD A2                    ; 282B +А
    ADDK 1                    ; 282C +К
    CALL decrement_pointer    ; 282D ПВ
    RET                       ; 282F ВВ
    .byte $23, $34, $26, $3B, $02, $02, $04, $04 ; 2830 unclassified
    .byte $04, $04, $04, $04, $04, $04, $03, $03 ; 2838 unclassified
    .byte $01, $01, $03, $04, $02, $01, $02, $01 ; 2840 unclassified
    .byte $02, $03, $03, $02, $02, $03, $01, $05 ; 2848 unclassified
    .byte $05, $01, $01, $01  ; 2850 unclassified

; Static candidate
call_3E00_2854:
    CALL sub_3E00             ; 2854 ПВ ?
    ADD [$76]                 ; 2856 +Я ?
    ST A1                     ; 2858 ↑А ?
    ADD [$77]                 ; 2859 +Я ?
    ST A2                     ; 285B ↑А ?
    CALL sub_25EF             ; 285C ПВ ?
    ADD A3                    ; 285E +А ?
    ST [$76]                  ; 285F ↑Я ?
    ADD A4                    ; 2861 +А ?
    ST [$77]                  ; 2862 ↑Я ?
    RET                       ; 2864 ВВ ?
    .byte $23, $0E, $25, $7A, $25, $7B, $23, $A3 ; 2865 unclassified
    .byte $00, $96, $2D, $81, $23, $8A, $09, $69 ; 286D unclassified
    .byte $23, $78, $00, $96, $2D, $89, $23, $A2 ; 2875 unclassified
    .byte $00, $38, $2F, $6B, $07, $0D, $00, $2A ; 287D unclassified
    .byte $C0, $30, $27, $98, $23, $4A, $09, $69 ; 2885 unclassified
    .byte $C4, $C5, $02, $36, $C0, $8F, $00, $D5 ; 288D unclassified
    .byte $2E, $99, $2F, $83, $8F, $00, $CA, $2E ; 2895 unclassified
    .byte $B2, $85, $68, $2D, $83, $6C, $C4, $8F ; 289D unclassified
    .byte $C0, $23, $78, $02, $3B, $23, $79, $00 ; 28A5 unclassified
    .byte $14, $00, $20, $2F, $8F, $84, $68, $2D ; 28AD unclassified
    .byte $A2, $6C, $C5, $2F, $A2, $B0, $20, $8F ; 28B5 unclassified
    .byte $2D, $CB, $23, $89, $70, $2E, $C6, $2F ; 28BD unclassified
    .byte $CD, $B0, $20, $80, $2D, $CD, $07, $0D ; 28C5 unclassified
    .byte $C0, $8F, $21, $0F, $08, $30, $23, $20 ; 28CD unclassified
    .byte $00, $38, $2F, $86  ; 28D5 unclassified

; Traced | writes 8 addresses
sub_28D9:
    ADDK 3                    ; 28D9 +К
    BANK                      ; 28DA УСП
    CALL call_0D76_0D89       ; 28DB ПВ
    ADDI $06                  ; 28DD +С
    ST [$5B]                  ; 28DF ↑Я
    JMP branch_28E7           ; 28E1 БП
    .byte $23, $0C, $25, $5B  ; 28E3 unclassified

branch_28E7:
    CALL sub_228A             ; 28E7 ПВ
    ST [$5E]                  ; 28E9 ↑Я
    ADDK 2                    ; 28EB +К
    ST [$31]                  ; 28EC ↑Я
    ST [$58]                  ; 28EE ↑Я
    ST [$5C]                  ; 28F0 ↑Я
    CALL sub_2900             ; 28F2 ПВ
    ST [$60]                  ; 28F4 ↑Я
    ST [$38]                  ; 28F6 ↑Я
    ST [$33]                  ; 28F8 ↑Я
    CALL sub_3FC5             ; 28FA ПВ
    DISPATCH $29              ; 28FC ПК
    .byte lo(call_2293_2908)  ; 28FE dispatch offsets
    .byte $38                 ; 28FF unclassified

.org $2900

; Traced | writes $66,$67
sub_2900:
    ADDI $0F                  ; 2900 +С
    ST [pointer_0_high]       ; 2902 ↑Я
    SUBK 4                    ; 2904 −К
    ST [pointer_0_low]        ; 2905 ↑Я
    RET                       ; 2907 ВВ

; Traced
call_2293_2908:
    CALL sub_2293             ; 2908 ПВ

; Traced | reads $18 | writes $1C,$20,$40,$52
call_222C_290A:
    CALL sub_222C             ; 290A ПВ
    CALL store_a0_295F        ; 290C ПВ
    ST [$40]                  ; 290E ↑Я
    ADD.L A0                  ; 2910 +МА
    ST A4                     ; 2911 ↑А
    ST B0                     ; 2912 ↑В
    ADD.H A0                  ; 2913 +СА
    ST [$52]                  ; 2914 ↑Я
    CALL increment_pair_6a    ; 2916 ПВ
    ADD.H A0                  ; 2918 +СА
    DISPATCH $29              ; 2919 ПК
    .byte lo(case_29BE)       ; 291B dispatch offsets
    .byte $BE                 ; 291C unclassified
    .byte lo(case_29BF), lo(dispatch_29C0), lo(case_292B), lo(case_29BD) ; 291D dispatch offsets
    .byte $2B, $2B            ; 2921 unclassified
    .byte lo(dispatch_29C6), lo(case_29C9), lo(case_29CA), lo(dispatch_29CB), lo(case_29D0), lo(case_29D1), lo(dispatch_29D2), lo(case_292B) ; 2923 dispatch offsets

; Traced | reads $58
case_292B:
    ADD [$58]                 ; 292B +Я
    XORI $02                  ; 292D ДС
    BNW1 call_2293_2908       ; 292F УП0
    ADD [$33]                 ; 2931 +Я ?
    SUBK 1                    ; 2933 −К ?
    BNW1 branch_293A          ; 2934 УП0 ?
    ST [$33]                  ; 2936 ↑Я ?
    JMP call_2293_2908        ; 2938 БП ?

branch_293A:
    ADD [$40]                 ; 293A +Я ?
    ST A0                     ; 293C ↑А ?
    ADD [$52]                 ; 293D +Я ?
    DISPATCH $29              ; 293F ПК ?
    .byte $08, $08, $51, $51, $51, $51, $51, $51 ; 2941 unclassified
    .byte $08, $56, $93, $93, $5A, $51, $51, $51 ; 2949 unclassified
    .byte $B0, $01, $87, $2F, $08, $23, $2C, $2F ; 2951 unclassified
    .byte $52, $90, $09, $7D, $2F, $52 ; 2959 unclassified

; Traced | reads $18 | writes $18,$2F
store_a0_295F:
    ST A0                     ; 295F ↑А
    ADD A0                    ; 2960 +А
    ST BF                     ; 2961 ↑В
    ADD A0                    ; 2962 +А
    RET                       ; 2963 ВВ

; Traced
call_2800_2964:
    CALL call_206E_2800       ; 2964 ПВ
    CALL decrement_pointer    ; 2966 ПВ
    RET                       ; 2968 ВВ

; Traced
call_2800_2969:
    CALL call_206E_2800       ; 2969 ПВ
    CALL increment_pointer    ; 296B ПВ
    RET                       ; 296D ВВ

; Traced | reads 27 addresses | writes 27 addresses
sub_296E:
    ADDI $08                  ; 296E +С
    ST B0                     ; 2970 ↑В
    PAGE                      ; 2971 УСМ

loop_2972:
    ADD [A6]                  ; 2972 +(А)
    ST [A7]                   ; 2973 ↑(А)
    ADD A6                    ; 2974 +А
    ADDK.ST 1                 ; 2975 +К↑
    ADD A7                    ; 2976 +А
    ADDK.ST 1                 ; 2977 +К↑
    ADD B0                    ; 2978 +В
    ADDK.ST 1                 ; 2979 +К↑
    BNW1 loop_2972            ; 297A УП0
    RET                       ; 297C ВВ
    .byte $21, $0F, $23, $83, $26, $3B, $28, $29 ; 297D unclassified
    .byte $2A, $2F, $2E, $45, $46, $58, $48, $49 ; 2985 unclassified
    .byte $5B, $5B, $28, $28, $28, $28, $B0, $21 ; 298D unclassified
    .byte $7F, $F0, $B0, $20, $22, $2D, $08, $2F ; 2995 unclassified
    .byte $51                 ; 299D unclassified

; Traced | reads $22 | writes $1E,$1F,$5F
store_a6_299E:
    ST A6                     ; 299E ↑А
    ADDI $90                  ; 299F +С
    ST A7                     ; 29A1 ↑А
    CALL sub_296E             ; 29A2 ПВ
    ADD B2                    ; 29A4 +В
    ST [$5F]                  ; 29A5 ↑Я
    RET                       ; 29A7 ВВ

; Static candidate | writes $1E,$1F
sub_29A8:
    ADD [$5F]                 ; 29A8 +Я ?
    ST B3                     ; 29AA ↑В ?
    ST [$90]                  ; 29AB ↑Я ?
    ADDI $08                  ; 29AD +С ?
    JMP branch_29B6           ; 29AF БП ?

; Traced | reads $5F | writes $1E,$1F,$22,$90
sub_29B1:
    ADD [$5F]                 ; 29B1 +Я
    ST B2                     ; 29B3 ↑В
    ST [$90]                  ; 29B4 ↑Я

branch_29B6:
    ST A7                     ; 29B6 ↑А
    ADDI $90                  ; 29B7 +С
    ST A6                     ; 29B9 ↑А
    CALL sub_296E             ; 29BA ПВ
    RET                       ; 29BC ВВ

; Traced
case_29BD:
    ADDK 1                    ; 29BD +К

; Traced
case_29BE:
    ADDK 1                    ; 29BE +К

; Traced
case_29BF:
    ADDK 1                    ; 29BF +К

; Traced
dispatch_29C0:
    DISPATCH $35              ; 29C0 ПК
    .byte lo(case_35B0), lo(case_3571), lo(call_323F_3500), lo(case_35C2) ; 29C2 dispatch offsets

; Traced
dispatch_29C6:
    DISPATCH $36              ; 29C6 ПК
    .byte lo(case_3600)       ; 29C8 dispatch offsets

; Traced
case_29C9:
    ADDK 1                    ; 29C9 +К

; Traced
case_29CA:
    ADDK 1                    ; 29CA +К

; Traced
dispatch_29CB:
    DISPATCH $37              ; 29CB ПК
    .byte lo(case_37C2), lo(case_3784), lo(case_3700) ; 29CD dispatch offsets

; Traced
case_29D0:
    ADDK 1                    ; 29D0 +К

; Traced
case_29D1:
    ADDK 1                    ; 29D1 +К

; Traced
dispatch_29D2:
    DISPATCH $38              ; 29D2 ПК
    .byte lo(case_3891), lo(case_384C), lo(case_3800) ; 29D4 dispatch offsets

; Traced | writes $35,$36
sub_29D7:
    ADDI $68                  ; 29D7 +С
    CALL store_a1_2175        ; 29D9 ПВ
    ADDK 1                    ; 29DB +К
    ST [$35]                  ; 29DC ↑Я
    ADDK 1                    ; 29DE +К
    ST [$36]                  ; 29DF ↑Я
    RET                       ; 29E1 ВВ

; Traced
sub_29E2:
    ADDI $52                  ; 29E2 +С
    CALL add_low_digit        ; 29E4 ПВ
    ADDI $85                  ; 29E6 +С
    CALL call_206E_2817       ; 29E8 ПВ
    RET                       ; 29EA ВВ

; Traced | reads $43 | writes $2E
sub_29EB:
    ADD [$43]                 ; 29EB +Я
    ST BE                     ; 29ED ↑В

; Traced | reads $2E
call_20B2_29EE:
    CALL sub_20B2             ; 29EE ПВ
    ADD BE                    ; 29F0 +В
    CALL store_b0_2251        ; 29F1 ПВ
    ADDI $72                  ; 29F3 +С
    CALL store_a1_2244        ; 29F5 ПВ
    RET                       ; 29F7 ВВ

; Traced | reads $1E,$44,$4E | writes $1E
sub_29F8:
    ADD [$44]                 ; 29F8 +Я
    ST A6                     ; 29FA ↑А
    ADD [$4E]                 ; 29FB +Я
    SUB.L A6                  ; 29FD −МА
    SUBK 1                    ; 29FE −К
    RET                       ; 29FF ВВ

.org $2A00

; Traced | reads $38,$4A | writes $26
case_2A00:
    ADD [$38]                 ; 2A00 +Я
    ST B6                     ; 2A02 ↑В
    ADD [$4A]                 ; 2A03 +Я
    ADDI $60                  ; 2A05 +С
    DISPATCH $2C              ; 2A07 ПК
    .byte lo(case_2C02), lo(case_2C19), lo(case_2C1F), lo(call_3FBB_2C24) ; 2A09 dispatch offsets
    .byte $23                 ; 2A0D unclassified
    .byte lo(case_2C2C), lo(case_2C3E) ; 2A0E dispatch offsets
    .byte $41                 ; 2A10 unclassified
    .byte lo(call_2152_2C4B), lo(case_2C51), lo(case_2C5D), lo(store_4e_2C66), lo(case_2C74), lo(case_2C82), lo(case_2C99), lo(call_2152_2C9F) ; 2A11 dispatch offsets
    .byte lo(case_2CDF), lo(case_2CE4), lo(case_2CE5), lo(case_2CA5), lo(dispatch_2CE0), lo(case_2CD1), lo(case_2CD9), lo(case_2CE6) ; 2A19 dispatch offsets
    .byte lo(case_2CE7)       ; 2A21 dispatch offsets

; Traced | reads $2C
sub_2A22:
    SUB BC                    ; 2A22 −В
    BW2 branch_2A2D           ; 2A23 УП2
    CALL sub_22C2             ; 2A25 ПВ ?
    BNW1 branch_2A2D          ; 2A27 УП0 ?
    ADDI $39                  ; 2A29 +С ?
    CALL store_b0_2148        ; 2A2B ПВ ?

branch_2A2D:
    CALL sub_30B9             ; 2A2D ПВ
    RET                       ; 2A2F ВВ

; Traced | reads $2F
call_2044_2A30:
    CALL sub_2044             ; 2A30 ПВ

loop_2A32:
    CALL call_2236_2BFA       ; 2A32 ПВ
    ADDI $7F                  ; 2A34 +С
    SUB BF                    ; 2A36 −В
    BW2 loop_2A32             ; 2A37 УП2
    ADD BF                    ; 2A39 +В
    XORI $83                  ; 2A3A ДС
    BNW1 branch_2A44          ; 2A3C УП0

; Static candidate | reads $2F
sub_2A3E:
    ADDI $43                  ; 2A3E +С ?
    CALL add_low_digit        ; 2A40 ПВ ?
    JMP loop_2A32             ; 2A42 БП ?

branch_2A44:
    ADDI $C4                  ; 2A44 +С
    CALL call_2800_2969       ; 2A46 ПВ
    RET                       ; 2A48 ВВ

; Traced | writes $44
call_2152_2A49:
    CALL fetch_pair_66        ; 2A49 ПВ
    ST [$44]                  ; 2A4B ↑Я
    RET                       ; 2A4D ВВ

; Traced | reads $2E | writes $20
sub_2A4E:
    ADD BE                    ; 2A4E +В
    ORI $20                   ; 2A4F ∨

loop_2A51:
    ST B0                     ; 2A51 ↑В

; Traced
sub_2A52:
    ADDI $76                  ; 2A52 +С
    CALL write_pointed_byte   ; 2A54 ПВ
    RET                       ; 2A56 ВВ

; Static candidate | writes $20
sub_2A57:
    ADD BE                    ; 2A57 +В ?
    ORI $40                   ; 2A58 ∨ ?
    JMP loop_2A51             ; 2A5A БП ?

; Traced | reads $27 | writes $51
call_2CEF_2A5C:
    CALL sub_2CEF             ; 2A5C ПВ
    ADD B7                    ; 2A5E +В
    ST [$51]                  ; 2A5F ↑Я
    RET                       ; 2A61 ВВ

; Traced
sub_2A62:
    ADDI $46                  ; 2A62 +С

; Traced | reads $46 | writes $27,$44,$46
call_20A2_2A64:
    CALL copy_pointer         ; 2A64 ПВ
    CALL sub_2227             ; 2A66 ПВ
    ST [$46]                  ; 2A68 ↑Я
    CALL sub_2020             ; 2A6A ПВ
    CALL sub_2227             ; 2A6C ПВ
    ST [$44]                  ; 2A6E ↑Я
    ADD [$46]                 ; 2A70 +Я
    ANDI $0F                  ; 2A72 ∧
    ST B7                     ; 2A74 ↑В
    RET                       ; 2A75 ВВ

; Static candidate
sub_2A76:
    ADD [$51]                 ; 2A76 +Я ?
    SUB B7                    ; 2A78 −В ?
    SUBK 1                    ; 2A79 −К ?
    BW1 loop_2A7F             ; 2A7A УП1 ?
    CALL sub_2A86             ; 2A7C ПВ ?
    RET                       ; 2A7E ВВ ?

loop_2A7F:
    ADDI $30                  ; 2A7F +С ?

loop_2A81:
    CALL store_b0_2148        ; 2A81 ПВ ?
    CALL store_6e_2297        ; 2A83 ПВ ?
    RET                       ; 2A85 ВВ ?

; Traced | reads $3C,$44
sub_2A86:
    ADD [$3C]                 ; 2A86 +Я
    ADD [$44]                 ; 2A88 +Я
    ANDI $20                  ; 2A8A ∧
    BW1 branch_2A91           ; 2A8C УП1
    ADDK 1                    ; 2A8E +К ?
    JMP loop_2A7F             ; 2A8F БП ?

branch_2A91:
    RET                       ; 2A91 ВВ

; Traced | reads $27,$2F | writes $27
call_2236_2A92:
    CALL call_2227_2236       ; 2A92 ПВ
    ADDI $7F                  ; 2A94 +С
    SUB BF                    ; 2A96 −В
    BW2 branch_2AAD           ; 2A97 УП2
    ADD BF                    ; 2A99 +В
    ADDI $70                  ; 2A9A +С
    BW2 branch_2AAD           ; 2A9C УП2
    ADD BF                    ; 2A9E +В
    ANDI $0F                  ; 2A9F ∧
    ST B7                     ; 2AA1 ↑В
    ADD B7                    ; 2AA2 +В
    XORI $0E                  ; 2AA3 ДС
    BNW1 branch_2AB1          ; 2AA5 УП0
    ADDI $43                  ; 2AA7 +С ?
    CALL add_low_digit        ; 2AA9 ПВ ?
    JMP call_2236_2A92        ; 2AAB БП ?

branch_2AAD:
    CALL sub_2020             ; 2AAD ПВ ?
    JMP call_2236_2A92        ; 2AAF БП ?

branch_2AB1:
    RET                       ; 2AB1 ВВ

; Traced | reads $3A
call_21D2_2AB2:
    CALL sub_21D2             ; 2AB2 ПВ
    ADDI $6E                  ; 2AB4 +С
    CALL store_a0_21A4        ; 2AB6 ПВ
    BW1 branch_2ADC           ; 2AB8 УП1
    CALL sub_2A62             ; 2ABA ПВ
    CALL sub_22B3             ; 2ABC ПВ
    BW1 branch_2ADD           ; 2ABE УП1
    ADD [$3A]                 ; 2AC0 +Я ?
    SUBK 1                    ; 2AC2 −К ?
    BW2 branch_2AD1           ; 2AC3 УП2 ?
    SUB B6                    ; 2AC5 −В ?
    BW2 branch_2ACD           ; 2AC6 УП2 ?
    ADD B7                    ; 2AC8 +В ?
    XORI $02                  ; 2AC9 ДС ?
    BW1 branch_2AEE           ; 2ACB УП1 ?

branch_2ACD:
    ADDI $3B                  ; 2ACD +С ?
    JMP loop_2A81             ; 2ACF БП ?

branch_2AD1:
    ADD [$51]                 ; 2AD1 +Я ?
    XORI $01                  ; 2AD3 ДС ?
    BNW1 loop_2ADA            ; 2AD5 УП0 ?
    ADDK 4                    ; 2AD7 +К ?
    ST [$51]                  ; 2AD8 ↑Я ?

loop_2ADA:
    CALL sub_2A76             ; 2ADA ПВ ?

branch_2ADC:
    RET                       ; 2ADC ВВ ?

branch_2ADD:
    ADD [$3A]                 ; 2ADD +Я
    XORI $00                  ; 2ADF ДС
    BW1 branch_2AEE           ; 2AE1 УП1
    ADD [$51]                 ; 2AE3 +Я ?
    XORI $04                  ; 2AE5 ДС ?
    BNW1 loop_2ADA            ; 2AE7 УП0 ?
    ADD [$4E]                 ; 2AE9 +Я ?
    SUBK 1                    ; 2AEB −К ?
    BW1 loop_2ADA             ; 2AEC УП1 ?

branch_2AEE:
    CALL sub_2A86             ; 2AEE ПВ
    RET                       ; 2AF0 ВВ

; Traced | reads $44,$4E | writes $44
sub_2AF1:
    ADD [$44]                 ; 2AF1 +Я
    ADD [$4E]                 ; 2AF3 +Я
    ST [$44]                  ; 2AF5 ↑Я
    ADD [$44]                 ; 2AF7 +Я
    CALL store_b0_229C        ; 2AF9 ПВ
    CALL sub_2A4E             ; 2AFB ПВ
    RET                       ; 2AFD ВВ
    .byte $38, $38            ; 2AFE unclassified

.org $2B00
    .byte $41, $52            ; 2B00 lookup
    .byte $43, $53, $49, $4E  ; 2B02 unclassified
    .byte $41, $52            ; 2B06 lookup
    .byte $43, $43, $4F, $53  ; 2B08 unclassified
    .byte $41, $52            ; 2B0C lookup
    .byte $43, $54, $41, $4E  ; 2B0E unclassified
    .byte $53, $48, $43, $48, $54, $48, $53, $51 ; 2B12 lookup
    .byte $52, $54, $45, $58  ; 2B1A lookup
    .byte $50                 ; 2B1E unclassified
    .byte $53, $49            ; 2B1F lookup
    .byte $4E                 ; 2B21 unclassified
    .byte $43                 ; 2B22 lookup
    .byte $4F, $53            ; 2B23 unclassified
    .byte $54, $41            ; 2B25 lookup
    .byte $4E                 ; 2B27 unclassified
    .byte $4C                 ; 2B28 lookup
    .byte $4E                 ; 2B29 unclassified
    .byte $41, $42, $53, $53, $49 ; 2B2A lookup
    .byte $47, $4E            ; 2B2F unclassified
    .byte $45                 ; 2B31 lookup
    .byte $4E, $54, $49, $45, $52 ; 2B32 unclassified
    .byte $16, $16, $16, $12, $12, $12, $14, $13 ; 2B37 lookup
    .byte $13, $13, $13, $12, $13, $04, $06 ; 2B3F lookup

; Traced | reads 5 addresses | writes 5 addresses
store_bb_2B46:
    ST BB                     ; 2B46 ↑В
    ST BD                     ; 2B47 ↑В

loop_2B48:
    CALL sub_2BCC             ; 2B48 ПВ
    SUB A3                    ; 2B4A −А
    BNW1 branch_2B5B          ; 2B4B УП0
    ADD BE                    ; 2B4D +В
    ANDI $20                  ; 2B4E ∧
    ST BD                     ; 2B50 ↑В
    ADD BE                    ; 2B51 +В
    ANDI $40                  ; 2B52 ∧
    BNW1 branch_2B57          ; 2B54 УП0
    RET                       ; 2B56 ВВ

branch_2B57:
    ADD BC                    ; 2B57 +В
    ADDK.ST 1                 ; 2B58 +К↑
    JMP loop_2B48             ; 2B59 БП

branch_2B5B:
    ADD [$43]                 ; 2B5B +Я
    SUB A3                    ; 2B5D −А
    SUBK 1                    ; 2B5E −К
    BW1 loop_2B48             ; 2B5F УП1
    ADDI $AC                  ; 2B61 +С
    CALL copy_pointer         ; 2B63 ПВ
    ADD [$43]                 ; 2B65 +Я
    ORI $40                   ; 2B67 ∨
    CALL subtract_low_digit   ; 2B69 ПВ

loop_2B6B:
    CALL sub_2227             ; 2B6B ПВ
    ST A4                     ; 2B6D ↑А
    ADDI $7E                  ; 2B6E +С
    CALL read_pointed_byte    ; 2B70 ПВ
    SUB A4                    ; 2B72 −А
    SUBK 1                    ; 2B73 −К
    BW2 loop_2B48             ; 2B74 УП2
    CALL sub_2020             ; 2B76 ПВ
    ADDI $7F                  ; 2B78 +С
    CALL increment_pointer    ; 2B7A ПВ
    ADD A3                    ; 2B7C +А
    SUBK.ST 1                 ; 2B7D −К↑
    SUB A3                    ; 2B7E −А
    BNW1 loop_2B6B            ; 2B7F УП0
    CALL sub_2BE6             ; 2B81 ПВ
    ADDI $80                  ; 2B83 +С
    ST BB                     ; 2B85 ↑В
    RET                       ; 2B86 ВВ

; Traced | reads 7 addresses | writes 9 addresses
store_b3_2B87:
    ST B3                     ; 2B87 ↑В
    ST B5                     ; 2B88 ↑В

loop_2B89:
    ADD B3                    ; 2B89 +В
    ADDK 1                    ; 2B8A +К
    BW1 branch_2BC4           ; 2B8B УП1
    ADDI $37                  ; 2B8D +С
    ADD B3                    ; 2B8F +В
    TABLE                     ; 2B90 ТАБ
    ST BE                     ; 2B91 ↑В
    ST A3                     ; 2B92 ↑А
    ADD BE                    ; 2B93 +В
    ST.L A3                   ; 2B94 ↑МА
    ADD [$43]                 ; 2B95 +Я
    SUB A3                    ; 2B97 −А
    SUBK 1                    ; 2B98 −К
    BW1 branch_2BC5           ; 2B99 УП1
    ADDI $AC                  ; 2B9B +С
    CALL copy_pointer         ; 2B9D ПВ

loop_2B9F:
    ADD B5                    ; 2B9F +В
    TABLE                     ; 2BA0 ТАБ
    ST A4                     ; 2BA1 ↑А
    ADDI $7E                  ; 2BA2 +С
    CALL read_pointed_byte    ; 2BA4 ПВ
    SUB A4                    ; 2BA6 −А
    SUBK 1                    ; 2BA7 −К
    BW2 branch_2BC5           ; 2BA8 УП2
    ADDI $7F                  ; 2BAA +С
    CALL increment_pointer    ; 2BAC ПВ
    ADD B5                    ; 2BAE +В
    ADDK.ST 1                 ; 2BAF +К↑
    ADD A3                    ; 2BB0 +А
    SUBK.ST 1                 ; 2BB1 −К↑
    SUB A3                    ; 2BB2 −А
    BNW1 loop_2B9F            ; 2BB3 УП0
    ST [$3C]                  ; 2BB5 ↑Я
    ADD BE                    ; 2BB7 +В
    ANDI $10                  ; 2BB8 ∧
    ST [$3D]                  ; 2BBA ↑Я
    ADD [$3D]                 ; 2BBC +Я
    ADD B3                    ; 2BBE +В
    ST [$44]                  ; 2BBF ↑Я
    ADDK 1                    ; 2BC1 +К
    ST [$51]                  ; 2BC2 ↑Я

branch_2BC4:
    RET                       ; 2BC4 ВВ

branch_2BC5:
    ADD B3                    ; 2BC5 +В
    ADDK.ST 1                 ; 2BC6 +К↑
    ADD B5                    ; 2BC7 +В
    ADD A3                    ; 2BC8 +А
    ST B5                     ; 2BC9 ↑В
    JMP loop_2B89             ; 2BCA БП

; Traced | reads $2E | writes $1B,$2E
sub_2BCC:
    ADDI $82                  ; 2BCC +С
    CALL subtract_low_digit   ; 2BCE ПВ
    ADDI $48                  ; 2BD0 +С
    CALL call_2800_2964       ; 2BD2 ПВ
    ADDI $77                  ; 2BD4 +С
    CALL decrement_pointer    ; 2BD6 ПВ
    ADDI $76                  ; 2BD8 +С
    CALL read_pointed_byte    ; 2BDA ПВ
    ST BE                     ; 2BDC ↑В
    ADD BE                    ; 2BDD +В
    XORI $80                  ; 2BDE ДС
    BW1 sub_2BCC              ; 2BE0 УП1
    ST A3                     ; 2BE2 ↑А
    ADD BE                    ; 2BE3 +В
    ST.L A3                   ; 2BE4 ↑МА
    RET                       ; 2BE5 ВВ

; Traced | reads $2E | writes $28,$29,$2A,$3E
sub_2BE6:
    ADD BE                    ; 2BE6 +В
    ANDI sign_bit             ; 2BE7 ∧
    ST B8                     ; 2BE9 ↑В
    ADD BE                    ; 2BEA +В
    ANDI $40                  ; 2BEB ∧
    ST B9                     ; 2BED ↑В
    ADD BE                    ; 2BEE +В
    ANDI $20                  ; 2BEF ∧
    ST BA                     ; 2BF1 ↑В
    ADD BE                    ; 2BF2 +В
    ANDI $10                  ; 2BF3 ∧
    ST [$3E]                  ; 2BF5 ↑Я
    CALL sub_2A62             ; 2BF7 ПВ
    RET                       ; 2BF9 ВВ

; Traced
call_2236_2BFA:
    CALL call_2227_2236       ; 2BFA ПВ
    CALL sub_2020             ; 2BFC ПВ
    RET                       ; 2BFE ВВ
    .byte $38                 ; 2BFF unclassified

.org $2C00
    .byte $26, $3B            ; 2C00 unclassified

; Traced | reads $45 | writes $45
case_2C02:
    ADD [$45]                 ; 2C02 +Я
    CALL store_b0_20BC        ; 2C04 ПВ
    ST [$45]                  ; 2C06 ↑Я
    ADDI $8B                  ; 2C08 +С
    CALL store_b0_21EB        ; 2C0A ПВ
    ADDI $9D                  ; 2C0C +С
    CALL copy_pointer         ; 2C0E ПВ
    CALL sub_2275             ; 2C10 ПВ
    JMP branch_2C62           ; 2C12 БП

; Traced
call_2275_2C14:
    CALL sub_2275             ; 2C14 ПВ

loop_2C16:
    DISPATCH $23              ; 2C16 ПК
    .byte lo(call_200A_237F)  ; 2C18 dispatch offsets

; Traced
case_2C19:
    ADDI $8D                  ; 2C19 +С

loop_2C1B:
    CALL store_b0_21EB        ; 2C1B ПВ
    JMP loop_2C16             ; 2C1D БП

; Traced | reads $43
case_2C1F:
    ADD [$43]                 ; 2C1F +Я
    JMP loop_2C1B             ; 2C21 БП
    .byte $6F                 ; 2C23 unclassified

; Traced | writes $20
call_3FBB_2C24:
    CALL sub_3FBB             ; 2C24 ПВ
    ST B0                     ; 2C26 ↑В
    BANK                      ; 2C27 УСП
    CALL sub_1FA7             ; 2C28 ПВ
    JMP call_2275_2C14        ; 2C2A БП

; Traced
case_2C2C:
    ADDI $9A                  ; 2C2C +С
    CALL copy_pointer         ; 2C2E ПВ

; Traced | reads $7A,$7B
call_21D2_2C30:
    CALL sub_21D2             ; 2C30 ПВ
    ADD [$7B]                 ; 2C32 +Я
    CALL store_b0_229C        ; 2C34 ПВ
    CALL sub_2020             ; 2C36 ПВ
    ADD [$7A]                 ; 2C38 +Я
    CALL store_b0_229C        ; 2C3A ПВ
    JMP loop_2C16             ; 2C3C БП

; Traced
case_2C3E:
    SUBK 1                    ; 2C3E −К
    JMP case_2C19             ; 2C3F БП
    .byte $0A, $4E, $8E, $22, $10, $CE, $09, $EE ; 2C41 unclassified
    .byte $2F, $16            ; 2C49 unclassified

; Traced | writes $45
call_2152_2C4B:
    CALL fetch_pair_66        ; 2C4B ПВ
    ST [$45]                  ; 2C4D ↑Я
    JMP loop_2C16             ; 2C4F БП

; Traced
case_2C51:
    ADDI $79                  ; 2C51 +С
    CALL decrement_pointer    ; 2C53 ПВ
    ADDI $78                  ; 2C55 +С
    CALL read_pointed_byte    ; 2C57 ПВ
    ORI $80                   ; 2C59 ∨
    JMP loop_2C1B             ; 2C5B БП

; Traced | reads $5D
case_2C5D:
    ADD [$5D]                 ; 2C5D +Я
    SUBK 1                    ; 2C5F −К
    BW2 case_2C51             ; 2C60 УП2

branch_2C62:
    ADDI $A2                  ; 2C62 +С
    JMP loop_2C1B             ; 2C64 БП

; Traced | writes $35,$4E
store_4e_2C66:
    ST [$4E]                  ; 2C66 ↑Я
    ST [$35]                  ; 2C68 ↑Я
    ADDI $83                  ; 2C6A +С
    CALL add_low_digit        ; 2C6C ПВ
    ADDI $77                  ; 2C6E +С
    CALL store_a2_215B        ; 2C70 ПВ
    JMP loop_2C16             ; 2C72 БП

; Traced | reads $4E | writes $4E
case_2C74:
    ADD [$4E]                 ; 2C74 +Я
    ADDK 1                    ; 2C76 +К
    BW1 branch_2C7E           ; 2C77 УП1
    ADD [$4E]                 ; 2C79 +Я
    ADDK.ST 1                 ; 2C7B +К↑
    JMP loop_2C16             ; 2C7C БП

branch_2C7E:
    CALL sub_213F             ; 2C7E ПВ ?
    JMP loop_2C16             ; 2C80 БП ?

; Traced | reads $2A
case_2C82:
    ADDI $76                  ; 2C82 +С
    CALL store_a1_2175        ; 2C84 ПВ
    CALL sub_2BCC             ; 2C86 ПВ
    CALL sub_2BE6             ; 2C88 ПВ
    SUB BA                    ; 2C8A −В
    BW2 branch_2C95           ; 2C8B УП2
    CALL sub_29F8             ; 2C8D ПВ
    BW1 branch_2CE8           ; 2C8F УП1

loop_2C91:
    CALL call_2CEF_2A5C       ; 2C91 ПВ
    JMP loop_2C16             ; 2C93 БП

branch_2C95:
    CALL sub_2AF1             ; 2C95 ПВ
    JMP loop_2C91             ; 2C97 БП

; Traced | reads $4E
case_2C99:
    ADD [$4E]                 ; 2C99 +Я
    CALL store_b0_20BC        ; 2C9B ПВ
    JMP loop_2C16             ; 2C9D БП

; Traced | writes $4E
call_2152_2C9F:
    CALL fetch_pair_66        ; 2C9F ПВ
    ST [$4E]                  ; 2CA1 ↑Я
    JMP loop_2C16             ; 2CA3 БП

; Traced | reads $47
case_2CA5:
    ADD [$47]                 ; 2CA5 +Я
    DISPATCH $2C              ; 2CA7 ПК
    .byte lo(case_2CAE)       ; 2CA9 dispatch offsets
    .byte $B6, $BA, $BE, $C6  ; 2CAA unclassified

; Traced
case_2CAE:
    ADDI $95                  ; 2CAE +С
    CALL copy_pointer         ; 2CB0 ПВ
    CALL sub_2275             ; 2CB2 ПВ
    JMP call_2275_2C14        ; 2CB4 БП
    .byte $18, $FC, $2F, $16, $12, $F4, $2F, $16 ; 2CB6 unclassified
    .byte $03, $12, $23, $C5, $08, $17, $2F, $16 ; 2CBE unclassified
    .byte $23, $A2, $00, $A2, $23, $06, $31, $11 ; 2CC6 unclassified
    .byte $F8, $2F, $74       ; 2CCE unclassified

; Traced | reads $47
case_2CD1:
    ADDI $79                  ; 2CD1 +С
    CALL decrement_pointer    ; 2CD3 ПВ
    ADD [$47]                 ; 2CD5 +Я
    JMP loop_2C1B             ; 2CD7 БП

; Traced | reads $47 | writes $51
case_2CD9:
    ADD [$47]                 ; 2CD9 +Я
    ST [$51]                  ; 2CDB ↑Я
    JMP loop_2C16             ; 2CDD БП

; Traced
case_2CDF:
    ADDK 1                    ; 2CDF +К

; Traced
dispatch_2CE0:
    DISPATCH $2D              ; 2CE0 ПК
    .byte lo(case_2D00), lo(case_2DF6) ; 2CE2 dispatch offsets

; Traced
case_2CE4:
    ADDK 1                    ; 2CE4 +К

; Traced
case_2CE5:
    ADDK 1                    ; 2CE5 +К

; Traced
case_2CE6:
    ADDK 1                    ; 2CE6 +К

; Traced
case_2CE7:
    ADDK 1                    ; 2CE7 +К

branch_2CE8:
    DISPATCH $2E              ; 2CE8 ПК
    .byte $F5                 ; 2CEA unclassified
    .byte lo(case_2EE0), lo(case_2EC5), lo(call_20B2_2E80), lo(store_be_2E08) ; 2CEB dispatch offsets

; Traced | reads $1E,$44 | writes $1E,$3C,$3D,$4E
sub_2CEF:
    ADD [$44]                 ; 2CEF +Я
    ST A6                     ; 2CF1 ↑А
    ADD A6                    ; 2CF2 +А
    ANDI $20                  ; 2CF3 ∧
    ST [$3C]                  ; 2CF5 ↑Я
    ADD A6                    ; 2CF7 +А
    ANDI $10                  ; 2CF8 ∧
    ST [$3D]                  ; 2CFA ↑Я
    ADD.L A6                  ; 2CFC +МА
    ST [$4E]                  ; 2CFD ↑Я
    RET                       ; 2CFF ВВ

.org $2D00

; Traced | reads $47
case_2D00:
    ADD [$47]                 ; 2D00 +Я
    DISPATCH $2D              ; 2D02 ПК
    .byte $14, $1F, $3D, $4E, $53 ; 2D04 unclassified
    .byte lo(case_2D58)       ; 2D09 dispatch offsets
    .byte $6A                 ; 2D0A unclassified
    .byte lo(case_2D75), lo(call_21D2_2D7C), lo(case_2D84) ; 2D0B dispatch offsets
    .byte $94, $B8, $CE       ; 2D0E unclassified
    .byte lo(case_2DE2)       ; 2D11 dispatch offsets
    .byte $EE, $F2, $23, $80, $01, $EB, $24, $38 ; 2D12 unclassified
    .byte $01, $EB            ; 2D1A unclassified

loop_2D1C:
    DISPATCH $23              ; 2D1C ПК
    .byte lo(call_200A_237F)  ; 2D1E dispatch offsets
    .byte $23, $6E, $01, $A4, $2D, $2B, $C0, $30 ; 2D1F unclassified
    .byte $1F, $82, $0A, $92, $23, $6F, $01, $5B ; 2D27 unclassified
    .byte $23, $71, $01, $5B, $23, $46, $00, $A2 ; 2D2F unclassified
    .byte $23, $65, $00, $A2, $2F, $1C, $23, $70 ; 2D37 unclassified
    .byte $01, $75, $23, $56, $00, $96, $2C, $4A ; 2D3F unclassified
    .byte $30, $2E, $F5, $0A, $B2, $2F, $1C, $24 ; 2D47 unclassified
    .byte $45, $5C, $2F, $1C, $24, $45, $58, $2F ; 2D4F unclassified
    .byte $1C                 ; 2D57 unclassified

; Traced | reads $4E | writes $4E
case_2D58:
    ADD [$4E]                 ; 2D58 +Я
    SUBK 1                    ; 2D5A −К
    BNW1 loop_2D1C            ; 2D5B УП0
    ADDI $08                  ; 2D5D +С
    CALL add_low_digit        ; 2D5F ПВ
    ADD [$4E]                 ; 2D61 +Я
    SUBK.ST 1                 ; 2D63 −К↑
    ADDI $68                  ; 2D64 +С
    CALL store_a1_2175        ; 2D66 ПВ
    JMP loop_2D1C             ; 2D68 БП
    .byte $23, $9A, $00, $A2, $23, $A4, $00, $38 ; 2D6A unclassified

loop_2D72:
    DISPATCH $2C              ; 2D72 ПК
    .byte lo(call_21D2_2C30)  ; 2D74 dispatch offsets

; Traced
case_2D75:
    ADDI $79                  ; 2D75 +С
    CALL store_a2_215B        ; 2D77 ПВ
    DISPATCH $2C              ; 2D79 ПК
    .byte lo(case_2C1F)       ; 2D7B dispatch offsets

; Traced | reads $43
call_21D2_2D7C:
    CALL sub_21D2             ; 2D7C ПВ
    ADD [$43]                 ; 2D7E +Я
    CALL store_b0_229C        ; 2D80 ПВ
    JMP loop_2D1C             ; 2D82 БП

; Traced | reads $5D
case_2D84:
    ADDI $9A                  ; 2D84 +С
    CALL copy_pointer         ; 2D86 ПВ
    ADD [$5D]                 ; 2D88 +Я
    XORI $00                  ; 2D8A ДС
    BW1 loop_2D72             ; 2D8C УП1
    ADDI $7B                  ; 2D8E +С
    CALL decrement_pointer    ; 2D90 ПВ
    JMP loop_2D72             ; 2D92 БП
    .byte $1F, $BB, $23, $D6, $00, $A2, $00, $B2 ; 2D94 unclassified
    .byte $0B, $CC, $73, $2C, $9C, $8E, $21, $40 ; 2D9C unclassified
    .byte $2C, $AA, $02, $70, $2F, $1C, $23, $46 ; 2DA4 unclassified
    .byte $00, $A2, $2F, $A0, $38 ; 2DAC unclassified

; Static candidate
call_2138_2DB1:
    CALL sub_2138             ; 2DB1 ПВ ?
    ST [$7E]                  ; 2DB3 ↑Я ?
    ST [$7F]                  ; 2DB5 ↑Я ?
    RET                       ; 2DB7 ВВ ?
    .byte $86, $68, $2E, $CA, $24, $44, $21, $C0 ; 2DB8 unclassified
    .byte $20, $80, $2D, $CA, $23, $43, $00, $38 ; 2DC0 unclassified
    .byte $2F, $37, $02, $97, $2F, $37, $23, $9D ; 2DC8 unclassified
    .byte $00, $A2, $24, $51, $20, $04, $2C, $F8 ; 2DD0 unclassified
    .byte $23, $10, $2F, $F8  ; 2DD8 unclassified

; Traced | reads $2F
call_36FB_2DDC:
    CALL call_2231_36FB       ; 2DDC ПВ
    CALL sub_36F8             ; 2DDE ПВ
    ADD BF                    ; 2DE0 +В
    RET                       ; 2DE1 ВВ

; Traced | reads $3C
case_2DE2:
    ADD [$3C]                 ; 2DE2 +Я
    XORI $00                  ; 2DE4 ДС
    BW1 loop_2D1C             ; 2DE6 УП1
    ADDI $80                  ; 2DE8 +С ?
    ST [$3B]                  ; 2DEA ↑Я ?
    JMP loop_2D1C             ; 2DEC БП ?
    .byte $0A, $57, $2F, $1C, $23, $24, $2F, $1A ; 2DEE unclassified

; Traced | reads $47
case_2DF6:
    ADD [$47]                 ; 2DF6 +Я
    CALL store_b0_2251        ; 2DF8 ПВ
    ADDI $80                  ; 2DFA +С
    CALL store_a1_2244        ; 2DFC ПВ
    JMP loop_2D1C             ; 2DFE БП

.org $2E00

loop_2E00:
    ADD [$5E]                 ; 2E00 +Я
    SUBK 1                    ; 2E02 −К
    BW1 loop_2E7C             ; 2E03 УП1
    DISPATCH $28              ; 2E05 ПК
    .byte lo(sub_28D9)        ; 2E07 dispatch offsets

; Traced | reads $1B,$47 | writes $2E
store_be_2E08:
    ST BE                     ; 2E08 ↑В
    CALL call_20B2_29EE       ; 2E09 ПВ

loop_2E0B:
    CALL sub_2BCC             ; 2E0B ПВ
    SUB A3                    ; 2E0D −А
    BNW1 loop_2E0B            ; 2E0E УП0
    ADDI $83                  ; 2E10 +С
    CALL copy_pointer         ; 2E12 ПВ
    ADDI $4D                  ; 2E14 +С
    CALL copy_pointer         ; 2E16 ПВ
    ADDI $37                  ; 2E18 +С
    CALL copy_pointer         ; 2E1A ПВ
    ADDI $73                  ; 2E1C +С
    CALL add_low_digit        ; 2E1E ПВ
    ADD [$47]                 ; 2E20 +Я
    SUBK 1                    ; 2E22 −К
    BW2 case_2E2D             ; 2E23 УП2
    ADDI $98                  ; 2E25 +С
    CALL copy_pointer         ; 2E27 ПВ
    ADDI $9E                  ; 2E29 +С
    CALL copy_pointer         ; 2E2B ПВ

; Traced | reads 5 addresses | writes $22,$2E
case_2E2D:
    ADDI $74                  ; 2E2D +С
    CALL read_pointed_byte    ; 2E2F ПВ
    ST BE                     ; 2E31 ↑В
    ADDI $75                  ; 2E32 +С
    CALL increment_pointer    ; 2E34 ПВ
    SUB BE                    ; 2E36 −В
    BW2 branch_2E50           ; 2E37 УП2
    ADDI $47                  ; 2E39 +С
    CALL call_2800_2969       ; 2E3B ПВ
    CALL sub_2BE6             ; 2E3D ПВ
    ADD BE                    ; 2E3F +В
    ST B2                     ; 2E40 ↑В
    ADDI $65                  ; 2E41 +С
    CALL copy_pointer         ; 2E43 ПВ
    ADD [$47]                 ; 2E45 +Я
    DISPATCH $2F              ; 2E47 ПК
    .byte lo(case_2F00)       ; 2E49 dispatch offsets
    .byte $11, $44            ; 2E4A unclassified
    .byte lo(case_2F53)       ; 2E4C dispatch offsets
    .byte $44                 ; 2E4D unclassified
    .byte lo(case_2F9D), lo(case_2FEC) ; 2E4E dispatch offsets

branch_2E50:
    ADD [$47]                 ; 2E50 +Я
    SUBK 1                    ; 2E52 −К
    BW2 loop_2E7C             ; 2E53 УП2
    ADDI $98                  ; 2E55 +С
    CALL copy_pointer         ; 2E57 ПВ

loop_2E59:
    ADD [pointer_3_low]       ; 2E59 +Я
    XORI $01                  ; 2E5B ДС
    BNW1 branch_2E70          ; 2E5D УП0
    ADD [pointer_3_high]      ; 2E5F +Я
    XORI $0E                  ; 2E61 ДС
    BNW1 branch_2E70          ; 2E63 УП0
    ADDI $89                  ; 2E65 +С
    CALL copy_pointer         ; 2E67 ПВ
    JMP loop_2E00             ; 2E69 БП
    .byte $38                 ; 2E6B unclassified

; Traced
sub_2E6C:
    BANK                      ; 2E6C УСП
    CALL sub_0995             ; 2E6D ПВ
    RET                       ; 2E6F ВВ

branch_2E70:
    ADDI $71                  ; 2E70 +С
    CALL store_a1_2215        ; 2E72 ПВ
    CALL sub_29E2             ; 2E74 ПВ
    ADDI $87                  ; 2E76 +С
    CALL add_low_digit        ; 2E78 ПВ
    JMP loop_2E59             ; 2E7A БП

loop_2E7C:
    DISPATCH $23              ; 2E7C ПК
    .byte lo(call_200A_237F)  ; 2E7E dispatch offsets
    .byte $38                 ; 2E7F unclassified

; Traced | reads $2B,$3C,$3D,$47 | writes 7 addresses
call_20B2_2E80:
    CALL sub_20B2             ; 2E80 ПВ
    ST [$3F]                  ; 2E82 ↑Я
    ST BC                     ; 2E84 ↑В
    CALL store_bb_2B46        ; 2E85 ПВ
    SUB BB                    ; 2E87 −В
    BW2 branch_2EA0           ; 2E88 УП2
    ADD [$47]                 ; 2E8A +Я
    DISPATCH $31              ; 2E8C ПК
    .byte lo(case_3100)       ; 2E8E dispatch offsets
    .byte $1C, $34, $3B, $3C, $40, $46 ; 2E8F unclassified
    .byte lo(call_22C2_3161)  ; 2E95 dispatch offsets
    .byte $69                 ; 2E96 unclassified
    .byte lo(case_317B)       ; 2E97 dispatch offsets
    .byte $34                 ; 2E98 unclassified
    .byte lo(call_22C2_31FA)  ; 2E99 dispatch offsets
    .byte $B0, $C4, $CE, $00, $EA ; 2E9A unclassified
    .byte lo(case_31F1)       ; 2E9F dispatch offsets

branch_2EA0:
    ADD [$3C]                 ; 2EA0 +Я
    ADD [$3D]                 ; 2EA2 +Я
    ST [$44]                  ; 2EA4 ↑Я
    ST B8                     ; 2EA6 ↑В
    ST B9                     ; 2EA7 ↑В
    ST BA                     ; 2EA8 ↑В
    ST [$3E]                  ; 2EA9 ↑Я

; Traced | reads $47
case_2EAB:
    ADDI $96                  ; 2EAB +С
    CALL copy_pointer         ; 2EAD ПВ
    ADD [$47]                 ; 2EAF +Я
    DISPATCH $30              ; 2EB1 ПК
    .byte lo(store_b2_3026)   ; 2EB3 dispatch offsets
    .byte $04                 ; 2EB4 unclassified
    .byte lo(call_30A0_300C), lo(call_30A0_300C) ; 2EB5 dispatch offsets
    .byte $0C, $06, $0C       ; 2EB7 unclassified
    .byte lo(call_30A0_300C)  ; 2EBA dispatch offsets
    .byte $11                 ; 2EBB unclassified
    .byte lo(call_30A0_300C)  ; 2EBC dispatch offsets
    .byte $02                 ; 2EBD unclassified
    .byte lo(case_3041)       ; 2EBE dispatch offsets
    .byte $41, $49, $49, $15  ; 2EBF unclassified
    .byte lo(case_3041), lo(call_30A0_300C) ; 2EC3 dispatch offsets

; Traced | reads $1E,$35,$47,$51 | writes $1E,$36,$51
case_2EC5:
    ADD [$51]                 ; 2EC5 +Я
    ST A6                     ; 2EC7 ↑А
    ADD [$47]                 ; 2EC8 +Я
    SUB A6                    ; 2ECA −А
    SUBK 1                    ; 2ECB −К
    BNW1 loop_2E7C            ; 2ECC УП0
    ADD [$35]                 ; 2ECE +Я
    SUBK 1                    ; 2ED0 −К
    BW2 branch_2EF9           ; 2ED1 УП2
    ADD [$51]                 ; 2ED3 +Я
    ADDK 1                    ; 2ED5 +К
    BNW1 branch_2EF5          ; 2ED6 УП0
    ADD [$47]                 ; 2ED8 +Я
    ST [$51]                  ; 2EDA ↑Я
    CALL sub_30F1             ; 2EDC ПВ
    JMP loop_2E7C             ; 2EDE БП

; Traced | reads 5 addresses | writes $1D,$1E,$36
case_2EE0:
    ADD [$47]                 ; 2EE0 +Я
    ST A6                     ; 2EE2 ↑А
    ADD A6                    ; 2EE3 +А
    ANDI $0F                  ; 2EE4 ∧
    ADDI $38                  ; 2EE6 +С
    ST A5                     ; 2EE8 ↑А
    PAGE                      ; 2EE9 УСМ
    ADD.H [A5]                ; 2EEA +С(А)
    SUB.H A6                  ; 2EEB −СА
    XORI $00                  ; 2EEC ДС
    BW1 loop_2E7C             ; 2EEE УП1
    ADD [$35]                 ; 2EF0 +Я ?
    SUBK 1                    ; 2EF2 −К ?
    BW2 branch_2EF9           ; 2EF3 УП2 ?

branch_2EF5:
    CALL sub_213C             ; 2EF5 ПВ ?
    JMP loop_2E7C             ; 2EF7 БП ?

branch_2EF9:
    ADDK 1                    ; 2EF9 +К
    ST [$36]                  ; 2EFA ↑Я
    JMP loop_2E7C             ; 2EFC БП
    .byte $38, $38            ; 2EFE unclassified

.org $2F00

; Traced | reads $2E
case_2F00:
    ADD BE                    ; 2F00 +В
    XORI $80                  ; 2F01 ДС
    BW1 branch_2F2D           ; 2F03 УП1
    ADD B8                    ; 2F05 +В ?
    SUBK 1                    ; 2F06 −К ?
    BW2 loop_2F0D             ; 2F07 УП2 ?
    CALL sub_22B3             ; 2F09 ПВ ?
    BW1 branch_2F14           ; 2F0B УП1 ?

loop_2F0D:
    ADDI $3C                  ; 2F0D +С ?
    CALL store_b0_2148        ; 2F0F ПВ ?

loop_2F11:
    DISPATCH $2E              ; 2F11 ПК
    .byte lo(case_2E2D)       ; 2F13 dispatch offsets

branch_2F14:
    ADDI $98                  ; 2F14 +С ?
    CALL call_207B_2082       ; 2F16 ПВ ?
    BNW1 branch_2F1E          ; 2F18 УП0 ?
    ADDI $89                  ; 2F1A +С ?
    CALL copy_pointer         ; 2F1C ПВ ?

branch_2F1E:
    ADDI $E8                  ; 2F1E +С ?
    CALL copy_pointer         ; 2F20 ПВ ?
    ADD B7                    ; 2F22 +В ?
    XORI $04                  ; 2F23 ДС ?
    BNW1 loop_2F11            ; 2F25 УП0 ?
    CALL sub_22B8             ; 2F27 ПВ ?
    BNW1 loop_2F11            ; 2F29 УП0 ?
    JMP branch_2F69           ; 2F2B БП ?

branch_2F2D:
    CALL sub_22BD             ; 2F2D ПВ
    BW1 branch_2F69           ; 2F2F УП1
    CALL sub_29E2             ; 2F31 ПВ ?
    ADD B7                    ; 2F33 +В ?
    XORI $03                  ; 2F34 ДС ?
    BW1 branch_2F3E           ; 2F36 УП1 ?
    ADDI $87                  ; 2F38 +С ?
    CALL add_low_digit        ; 2F3A ПВ ?
    JMP loop_2F11             ; 2F3C БП ?

branch_2F3E:
    CALL sub_2A3E             ; 2F3E ПВ ?
    CALL call_3E00_2854       ; 2F40 ПВ ?
    JMP loop_2F11             ; 2F42 БП ?
    .byte $24, $47, $5C, $87, $20, $05, $2D, $11 ; 2F44 unclassified
    .byte $89, $68, $2E, $11, $6C, $2F, $0D ; 2F4C unclassified

; Traced | reads $28
case_2F53:
    SUB B8                    ; 2F53 −В
    BW2 loop_2F11             ; 2F54 УП2
    SUB B9                    ; 2F56 −В ?
    BW2 branch_2F76           ; 2F57 УП2 ?
    CALL sub_20B2             ; 2F59 ПВ ?

loop_2F5B:
    CALL sub_2BCC             ; 2F5B ПВ ?
    ADDI $45                  ; 2F5D +С ?
    CALL call_207B_2096       ; 2F5F ПВ ?
    BW1 branch_2F6F           ; 2F61 УП1 ?
    SUB A3                    ; 2F63 −А ?
    BNW1 loop_2F5B            ; 2F64 УП0 ?

loop_2F66:
    ADD B2                    ; 2F66 +В ?

loop_2F67:
    CALL store_b0_2251        ; 2F67 ПВ

branch_2F69:
    ADDI $70                  ; 2F69 +С
    CALL store_a1_2244        ; 2F6B ПВ
    JMP loop_2F11             ; 2F6D БП

branch_2F6F:
    SUB BA                    ; 2F6F −В ?
    BW2 loop_2F11             ; 2F70 УП2 ?
    CALL sub_2A4E             ; 2F72 ПВ ?
    JMP loop_2F11             ; 2F74 БП ?

branch_2F76:
    CALL call_2A5C_30DB       ; 2F76 ПВ ?
    SUB BB                    ; 2F78 −В ?
    BW2 loop_2F66             ; 2F79 УП2 ?
    ADD [$51]                 ; 2F7B +Я ?
    SUB B7                    ; 2F7D −В ?
    SUBK 1                    ; 2F7E −К ?
    BNW1 branch_2F85          ; 2F7F УП0 ?

loop_2F81:
    ADDK 1                    ; 2F81 +К ?
    ADDK 1                    ; 2F82 +К ?
    JMP loop_2F0D             ; 2F83 БП ?

branch_2F85:
    ADD B8                    ; 2F85 +В ?
    SUBK 1                    ; 2F86 −К ?
    BW2 loop_2F66             ; 2F87 УП2 ?
    BANK                      ; 2F89 УСП ?
    CALL sub_1F6E             ; 2F8A ПВ ?

loop_2F8C:
    ADDI $A2                  ; 2F8C +С ?
    CALL store_b0_229C        ; 2F8E ПВ ?
    CALL sub_2020             ; 2F90 ПВ ?
    ADD A3                    ; 2F92 +А ?
    SUBK.ST 1                 ; 2F93 −К↑ ?
    SUB A3                    ; 2F94 −А ?
    BNW1 loop_2F8C            ; 2F95 УП0 ?

loop_2F97:
    ADDI $65                  ; 2F97 +С ?
    CALL call_206E_2817       ; 2F99 ПВ ?
    JMP loop_2F11             ; 2F9B БП ?

; Traced | reads $26,$27,$28
case_2F9D:
    SUB B8                    ; 2F9D −В
    BW2 branch_2FC3           ; 2F9E УП2
    ADD B7                    ; 2FA0 +В ?
    XORI $04                  ; 2FA1 ДС ?
    BW1 branch_2FAA           ; 2FA3 УП1 ?
    ADD B7                    ; 2FA5 +В ?
    XORI $05                  ; 2FA6 ДС ?
    BNW1 loop_2F81            ; 2FA8 УП0 ?

branch_2FAA:
    CALL call_2A5C_30DB       ; 2FAA ПВ ?
    SUB BB                    ; 2FAC −В ?
    BW2 loop_2F66             ; 2FAD УП2 ?

loop_2FAF:
    ADD B7                    ; 2FAF +В ?
    XORI $09                  ; 2FB0 ДС ?
    BW1 branch_2FBD           ; 2FB2 УП1 ?
    CALL sub_2A76             ; 2FB4 ПВ ?
    CALL sub_29F8             ; 2FB6 ПВ ?
    BNW1 loop_2F97            ; 2FB8 УП0 ?
    ADDK 3                    ; 2FBA +К ?
    JMP loop_2F0D             ; 2FBB БП ?

branch_2FBD:
    CALL sub_30F1             ; 2FBD ПВ ?
    CALL sub_2AF1             ; 2FBF ПВ ?
    JMP loop_2F97             ; 2FC1 БП ?

branch_2FC3:
    CALL sub_22BD             ; 2FC3 ПВ
    BNW1 branch_2FD7          ; 2FC5 УП0
    SUB B6                    ; 2FC7 −В
    BW2 loop_2F11             ; 2FC8 УП2
    ADD B7                    ; 2FCA +В
    XORI $02                  ; 2FCB ДС
    BNW1 loop_2F11            ; 2FCD УП0
    CALL sub_22B3             ; 2FCF ПВ
    BNW1 loop_2F11            ; 2FD1 УП0

loop_2FD3:
    ADDI $80                  ; 2FD3 +С
    JMP loop_2F67             ; 2FD5 БП

branch_2FD7:
    CALL sub_22B3             ; 2FD7 ПВ ?
    BW1 loop_2FD3             ; 2FD9 УП1 ?
    CALL call_2A5C_30DB       ; 2FDB ПВ ?
    SUB BB                    ; 2FDD −В ?
    BW2 loop_2F66             ; 2FDE УП2 ?
    ADDI $52                  ; 2FE0 +С ?
    CALL add_low_digit        ; 2FE2 ПВ ?
    ADD [$51]                 ; 2FE4 +Я ?
    XORI $09                  ; 2FE6 ДС ?
    BW1 loop_2F66             ; 2FE8 УП1 ?
    JMP loop_2FAF             ; 2FEA БП ?

; Traced | reads $22,$27,$28
case_2FEC:
    ADD B8                    ; 2FEC +В
    SUBK 1                    ; 2FED −К
    BW2 loop_2F66             ; 2FEE УП2
    ADD B7                    ; 2FF0 +В
    XORI $07                  ; 2FF1 ДС
    BNW1 loop_2F66            ; 2FF3 УП0
    ADD B2                    ; 2FF5 +В
    ORI $10                   ; 2FF6 ∨
    JMP loop_2F67             ; 2FF8 БП

; Static candidate
sub_2FFA:
    ADDK 2                    ; 2FFA +К ?
    CALL sub_3262             ; 2FFB ПВ ?
    CALL multiply_path        ; 2FFD ПВ ?
    RET                       ; 2FFF ВВ ?

.org $3000
    .byte $26, $3B, $23, $40, $23, $40, $23, $40 ; 3000 unclassified
    .byte $24, $44, $25, $44  ; 3008 unclassified

; Traced
call_30A0_300C:
    CALL sub_30A0             ; 300C ПВ
    DISPATCH $2C              ; 300E ПК
    .byte lo(call_2275_2C14)  ; 3010 dispatch offsets
    .byte $24, $45, $2F, $08, $23, $70, $01, $A4 ; 3011 unclassified
    .byte $2D, $26, $87, $20, $07, $2C, $26, $23 ; 3019 unclassified
    .byte $07, $25, $51, $2F, $41 ; 3021 unclassified

; Traced | reads 5 addresses | writes $22
store_b2_3026:
    ST B2                     ; 3026 ↑В
    ADD [$6E]                 ; 3027 +Я
    XORI $00                  ; 3029 ДС
    BNW1 branch_3051          ; 302B УП0
    ADD [$6F]                 ; 302D +Я
    XORI $00                  ; 302F ДС
    BNW1 branch_3051          ; 3031 УП0
    CALL store_b3_2B87        ; 3033 ПВ
    ADD B3                    ; 3035 +В
    ADDK 1                    ; 3036 +К
    BNW1 branch_3044          ; 3037 УП0
    SUB B6                    ; 3039 −В
    BW2 branch_304A           ; 303A УП2
    ADD [$3A]                 ; 303C +Я
    SUBK 1                    ; 303E −К
    BW2 call_30A0_300C        ; 303F УП2

; Traced | writes $28
case_3041:
    ADDI $80                  ; 3041 +С
    ST B8                     ; 3043 ↑В

branch_3044:
    CALL sub_30A0             ; 3044 ПВ
    JMP loop_304E             ; 3046 БП
    .byte $6C, $6C            ; 3048 unclassified

branch_304A:
    ADDI $28                  ; 304A +С ?
    CALL store_b0_2148        ; 304C ПВ ?

loop_304E:
    DISPATCH $23              ; 304E ПК
    .byte lo(call_200A_237F)  ; 3050 dispatch offsets

branch_3051:
    ADD BE                    ; 3051 +В ?
    ANDI $10                  ; 3052 ∧ ?
    BW1 branch_305C           ; 3054 УП1 ?
    ADDI $10                  ; 3056 +С ?
    ST B2                     ; 3058 ↑В ?
    ADD B2                    ; 3059 +В ?
    ST [$3F]                  ; 305A ↑Я ?

branch_305C:
    CALL store_bb_2B46        ; 305C ПВ ?
    SUB BB                    ; 305E −В ?
    BW2 store_b2_3026         ; 305F УП2 ?
    SUB B2                    ; 3061 −В ?
    BW2 branch_306A           ; 3062 УП2 ?
    CALL sub_22B3             ; 3064 ПВ ?
    BNW1 branch_306A          ; 3066 УП0 ?
    ST [$3F]                  ; 3068 ↑Я ?

branch_306A:
    CALL sub_2A57             ; 306A ПВ ?
    ADD BE                    ; 306C +В ?
    ORI $C0                   ; 306D ∨ ?
    ST BE                     ; 306F ↑В ?
    CALL call_20B2_29EE       ; 3070 ПВ ?

; Traced
call_2A5C_3072:
    CALL call_2CEF_2A5C       ; 3072 ПВ

; Traced
case_3074:
    ADDI $B9                  ; 3074 +С
    CALL copy_pointer         ; 3076 ПВ
    ADDI $72                  ; 3078 +С
    CALL store_a2_2260        ; 307A ПВ
    JMP loop_304E             ; 307C БП
    .byte $87, $6C, $2C, $48, $10, $F1, $23, $65 ; 307E unclassified
    .byte $00, $A2, $00, $44, $10, $B9, $10, $A0 ; 3086 unclassified
    .byte $23, $70, $02, $60, $2F, $4E, $09, $D7 ; 308E unclassified
    .byte $23, $A2, $00, $A2, $23, $B9, $00, $A2 ; 3096 unclassified
    .byte $2F, $4E            ; 309E unclassified

; Traced | reads 5 addresses | writes $46
sub_30A0:
    ADD BB                    ; 30A0 +В
    SUBK 1                    ; 30A1 −К
    BW2 branch_30A7           ; 30A2 УП2
    ADD B8                    ; 30A4 +В
    CALL sub_29EB             ; 30A5 ПВ

branch_30A7:
    ADD B8                    ; 30A7 +В
    XORI $80                  ; 30A8 ДС
    ADD [$51]                 ; 30AA +Я
    ST [$46]                  ; 30AC ↑Я
    ADD [$46]                 ; 30AE +Я
    CALL store_b0_21EB        ; 30B0 ПВ
    ADD [$44]                 ; 30B2 +Я
    CALL store_b0_21EB        ; 30B4 ПВ
    RET                       ; 30B6 ВВ
    .byte $38, $38            ; 30B7 unclassified

; Traced | reads $2E | writes $20,$28,$2E
sub_30B9:
    ADD BE                    ; 30B9 +В
    ANDI $7F                  ; 30BA ∧
    ST BE                     ; 30BC ↑В
    ADD BE                    ; 30BD +В
    ST B0                     ; 30BE ↑В
    CALL sub_2A52             ; 30BF ПВ
    ADDI $96                  ; 30C1 +С
    CALL copy_pointer         ; 30C3 ПВ
    ST B8                     ; 30C5 ↑В
    ADDI $6F                  ; 30C6 +С
    CALL decrement_pointer    ; 30C8 ПВ
    ADDI $64                  ; 30CA +С
    CALL call_206E_2817       ; 30CC ПВ
    ADDI $87                  ; 30CE +С
    CALL copy_pointer         ; 30D0 ПВ
    ADDI $75                  ; 30D2 +С
    CALL increment_pointer    ; 30D4 ПВ
    ADDI $67                  ; 30D6 +С
    CALL call_206E_2817       ; 30D8 ПВ
    RET                       ; 30DA ВВ

; Static candidate
call_2A5C_30DB:
    CALL call_2CEF_2A5C       ; 30DB ПВ ?
    ADD BE                    ; 30DD +В ?
    ANDI $0F                  ; 30DE ∧ ?
    ST [$43]                  ; 30E0 ↑Я ?
    CALL sub_20B2             ; 30E2 ПВ ?
    ADDI $6A                  ; 30E4 +С ?
    CALL copy_pointer         ; 30E6 ПВ ?
    ADD [$43]                 ; 30E8 +Я ?
    ORI $A0                   ; 30EA ∨ ?
    CALL subtract_low_digit   ; 30EC ПВ ?
    CALL store_bb_2B46        ; 30EE ПВ ?
    RET                       ; 30F0 ВВ ?

; Traced | reads $46,$51 | writes $20
sub_30F1:
    ADD [$46]                 ; 30F1 +Я
    ANDI $F0                  ; 30F3 ∧
    ADD [$51]                 ; 30F5 +Я
    ST B0                     ; 30F7 ↑В
    ADDI $72                  ; 30F8 +С
    CALL write_pointed_byte   ; 30FA ПВ
    RET                       ; 30FC ВВ
    .byte $38, $38, $38       ; 30FD unclassified

.org $3100

; Traced | reads $26,$28,$2D,$3A
case_3100:
    SUB B8                    ; 3100 −В
    BW2 branch_3111           ; 3101 УП2
    SUB B6                    ; 3103 −В
    BW2 branch_3119           ; 3104 УП2
    ADD [$3A]                 ; 3106 +Я
    XORI $00                  ; 3108 ДС
    BW1 branch_3119           ; 310A УП1
    CALL sub_30B9             ; 310C ПВ
    DISPATCH $30              ; 310E ПК
    .byte lo(call_30A0_300C)  ; 3110 dispatch offsets

branch_3111:
    SUB BD                    ; 3111 −В
    BW2 branch_3119           ; 3112 УП2
    ADD B7                    ; 3114 +В ?
    XORI $01                  ; 3115 ДС ?
    BNW1 branch_312F          ; 3117 УП0 ?

branch_3119:
    DISPATCH $30              ; 3119 ПК
    .byte lo(call_2A5C_3072)  ; 311B dispatch offsets
    .byte $24, $3E, $20, $00, $2D, $33 ; 311C unclassified

loop_3122:
    ST [$44]                  ; 3122 ↑Я ?

loop_3124:
    ST BB                     ; 3124 ↑В

loop_3125:
    DISPATCH $2E              ; 3125 ПК
    .byte lo(case_2EAB)       ; 3127 dispatch offsets

loop_3128:
    ADDK 1                    ; 3128 +К ?

loop_3129:
    ADDK 2                    ; 3129 +К ?

loop_312A:
    ADDK 1                    ; 312A +К ?

loop_312B:
    ADDK 1                    ; 312B +К ?

loop_312C:
    ADDK 1                    ; 312C +К ?

loop_312D:
    ADDK 4                    ; 312D +К ?
    ADDK 1                    ; 312E +К ?

branch_312F:
    ADDK 1                    ; 312F +К ?
    ADDK 1                    ; 3130 +К ?
    ADDK 1                    ; 3131 +К ?
    ADDK 1                    ; 3132 +К ?
    ADDK 1                    ; 3133 +К ?
    ADDI $2A                  ; 3134 +С ?
    CALL store_b0_2148        ; 3136 ПВ ?

loop_3138:
    DISPATCH $23              ; 3138 ПК
    .byte lo(call_200A_237F)  ; 313A dispatch offsets
    .byte $6C, $30, $30, $94, $7E, $87, $6C, $2D ; 313B unclassified
    .byte $31, $2F, $34, $88, $68, $2E, $50, $02 ; 3143 unclassified
    .byte $BD, $2D, $34, $00, $44, $10, $B9, $87 ; 314B unclassified
    .byte $20, $09, $2D, $59, $0A, $76, $24, $44 ; 3153 unclassified
    .byte $21, $3F, $25, $44, $2F, $25 ; 315B unclassified

; Traced
call_22C2_3161:
    CALL sub_22C2             ; 3161 ПВ
    BW1 loop_312C             ; 3163 УП1

loop_3165:
    CALL sub_30B9             ; 3165 ПВ
    JMP loop_3125             ; 3167 БП
    .byte $87, $20, $07, $2C, $2E, $48, $2E, $2D ; 3169 unclassified
    .byte $0A, $22, $0B, $46, $8B, $68, $2E, $71 ; 3171 unclassified
    .byte $2F, $8E            ; 3179 unclassified

; Traced | reads $28,$2B,$2C | writes $2B,$4E
case_317B:
    SUB B8                    ; 317B −В
    BW2 loop_312D             ; 317C УП2
    CALL sub_22C2             ; 317E ПВ
    BNW1 loop_312B            ; 3180 УП0

loop_3182:
    CALL sub_22B8             ; 3182 ПВ
    BNW1 branch_3192          ; 3184 УП0
    CALL sub_2A22             ; 3186 ПВ
    CALL store_bb_2B46        ; 3188 ПВ
    ADD BB                    ; 318A +В
    SUBK 1                    ; 318B −К
    BW2 loop_3182             ; 318C УП2
    ADDI $80                  ; 318E +С
    JMP loop_3124             ; 3190 БП

branch_3192:
    CALL sub_29D7             ; 3192 ПВ
    ADD BC                    ; 3194 +В
    ST [$4E]                  ; 3195 ↑Я
    JMP loop_3165             ; 3197 БП

loop_3199:
    ADD [$3C]                 ; 3199 +Я
    SUBK 1                    ; 319B −К
    BW2 branch_31A7           ; 319C УП2
    SUB B8                    ; 319E −В
    BW2 branch_31BD           ; 319F УП2
    CALL sub_22B8             ; 31A1 ПВ ?
    BW1 branch_31EE           ; 31A3 УП1 ?
    JMP loop_3122             ; 31A5 БП ?

branch_31A7:
    SUB B8                    ; 31A7 −В
    BW2 loop_312A             ; 31A8 УП2
    CALL sub_22B8             ; 31AA ПВ
    BW1 loop_3129             ; 31AC УП1
    JMP branch_31EE           ; 31AE БП
    .byte $87, $20, $07, $2C, $2E, $48, $2E, $BD ; 31B0 unclassified
    .byte $C0, $24, $3D, $2F, $22 ; 31B8 unclassified

branch_31BD:
    ADD [$3E]                 ; 31BD +Я
    SUBK 1                    ; 31BF −К
    BW2 loop_3128             ; 31C0 УП2
    JMP branch_31EE           ; 31C2 БП
    .byte $02, $B3, $2D, $32, $24, $44, $21, $7F ; 31C4 unclassified
    .byte $2F, $E6, $24, $4E, $5C, $87, $6C, $2C ; 31CC unclassified
    .byte $32, $02, $B3, $2C, $DE, $24, $51, $6A ; 31D4 unclassified
    .byte $2D, $30, $10, $F1, $24, $44, $24, $3C ; 31DC unclassified

loop_31E4:
    ADD [$3D]                 ; 31E4 +Я
    CALL store_b0_229C        ; 31E6 ПВ
    JMP loop_3138             ; 31E8 БП
    .byte $02, $C2, $2D, $2C  ; 31EA unclassified

branch_31EE:
    DISPATCH $30              ; 31EE ПК
    .byte lo(case_3074)       ; 31F0 dispatch offsets

; Traced | reads $3D
case_31F1:
    BANK                      ; 31F1 УСП
    CALL sub_1FA2             ; 31F2 ПВ
    JMP loop_31E4             ; 31F4 БП

; Static candidate
sub_31F6:
    BANK                      ; 31F6 УСП ?
    CALL sub_0DF6             ; 31F7 ПВ ?
    RET                       ; 31F9 ВВ ?

; Traced | reads $28,$3C,$3E | writes $2B
call_22C2_31FA:
    CALL sub_22C2             ; 31FA ПВ
    BNW1 loop_312B            ; 31FC УП0
    JMP loop_3199             ; 31FE БП
