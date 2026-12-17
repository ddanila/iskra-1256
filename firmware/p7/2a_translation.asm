; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $2A00

; Traced | reads $1A,$1F,$2B,$2D
sub_2A00:
    ADD BD                    ; 2A00 +В
    SUB BB                    ; 2A01 −В
    BW2 branch_2A06           ; 2A02 УП2
    CALL compiler_cleanup     ; 2A04 ПВ ?

branch_2A06:
    ADD BD                    ; 2A06 +В
    SUB BB                    ; 2A07 −В
    SUBK 1                    ; 2A08 −К
    BW2 branch_2A11           ; 2A09 УП2
    ADD A7                    ; 2A0B +А
    SUB A2                    ; 2A0C −А
    BW2 branch_2A11           ; 2A0D УП2
    CALL compiler_cleanup     ; 2A0F ПВ ?

branch_2A11:
    RET                       ; 2A11 ВВ

loop_2A12:
    ADD A1                    ; 2A12 +А
    ST [$6C]                  ; 2A13 ↑Я
    ADD [$0A]                 ; 2A15 +Я
    ST A1                     ; 2A17 ↑А

; Traced | reads $19,$37,$6C | writes $0A,$19,$1C
call_2BEB_2A18:
    CALL sub_2BEB             ; 2A18 ПВ
    ADD A1                    ; 2A1A +А
    ST [$0A]                  ; 2A1B ↑Я
    ADD [$6C]                 ; 2A1D +Я
    ST A1                     ; 2A1F ↑А

loop_2A20:
    ST.H A4                   ; 2A20 ↑СА
    ADD [$37]                 ; 2A21 +Я
    ADDI $F2                  ; 2A23 +С
    DISPATCH $2A              ; 2A25 ПК
    .byte lo(call_24F2_2A2E), lo(call_25FC_2A32), lo(call_26EA_2A36), lo(call_27EC_2A3A), lo(call_28DD_2A42), lo(call_29E1_2A46), lo(call_2E38_2A3E) ; 2A27 dispatch offsets

; Traced | reads 15 addresses | writes 16 addresses
call_24F2_2A2E:
    CALL lookup_24F2          ; 2A2E ПВ
    JMP branch_2A48           ; 2A30 БП

; Traced | reads 15 addresses | writes 16 addresses
call_25FC_2A32:
    CALL lookup_25FC          ; 2A32 ПВ
    JMP branch_2A48           ; 2A34 БП

; Traced | reads 15 addresses | writes 16 addresses
call_26EA_2A36:
    CALL lookup_26EA          ; 2A36 ПВ
    JMP branch_2A48           ; 2A38 БП

; Traced | reads 15 addresses | writes 16 addresses
call_27EC_2A3A:
    CALL lookup_27EC          ; 2A3A ПВ
    JMP branch_2A48           ; 2A3C БП

; Traced | reads 15 addresses | writes 16 addresses
call_2E38_2A3E:
    CALL lookup_2E38          ; 2A3E ПВ
    JMP branch_2A48           ; 2A40 БП

; Traced | reads 15 addresses | writes 16 addresses
call_28DD_2A42:
    CALL lookup_28DD          ; 2A42 ПВ
    JMP branch_2A48           ; 2A44 БП

; Traced | reads 15 addresses | writes 16 addresses
call_29E1_2A46:
    CALL lookup_29E1          ; 2A46 ПВ

branch_2A48:
    ST BE                     ; 2A48 ↑В
    ADD A0                    ; 2A49 +А
    ADDK.ST 1                 ; 2A4A +К↑
    ADD [$04]                 ; 2A4B +Я
    SUBK 1                    ; 2A4D −К
    BW2 branch_2A6F           ; 2A4E УП2
    ST B2                     ; 2A50 ↑В
    ADD BE                    ; 2A51 +В
    ANDI $3F                  ; 2A52 ∧
    ST B9                     ; 2A54 ↑В
    ADD BE                    ; 2A55 +В
    ANDI $C0                  ; 2A56 ∧
    ST B3                     ; 2A58 ↑В
    ADD B9                    ; 2A59 +В
    SUBK.ST 1                 ; 2A5A −К↑
    SUB B9                    ; 2A5B −В
    BW2 loop_2A6B             ; 2A5C УП2
    ADD A0                    ; 2A5E +А
    ADD B9                    ; 2A5F +В
    ST B4                     ; 2A60 ↑В
    ADDK 1                    ; 2A61 +К
    ST [$04]                  ; 2A62 ↑Я
    SUBK 1                    ; 2A64 −К
    ADD B3                    ; 2A65 +В
    BW2 loop_2A20             ; 2A66 УП2
    ADDK 2                    ; 2A68 +К
    JMP loop_2A20             ; 2A69 БП

loop_2A6B:
    CALL sub_2F00             ; 2A6B ПВ
    JMP loop_2A20             ; 2A6D БП

branch_2A6F:
    ADD B9                    ; 2A6F +В
    SUBK.ST 1                 ; 2A70 −К↑
    SUB.H A4                  ; 2A71 −СА
    BW2 branch_2A86           ; 2A72 УП2
    ADD.H A4                  ; 2A74 +СА
    SUBK 2                    ; 2A75 −К
    BNW1 branch_2A7E          ; 2A76 УП0
    ADD BE                    ; 2A78 +В
    ST [position_page]        ; 2A79 ↑Я
    ADDK 1                    ; 2A7B +К
    JMP loop_2A20             ; 2A7C БП

branch_2A7E:
    ADD BE                    ; 2A7E +В
    ST [$34]                  ; 2A7F ↑Я
    SUB B9                    ; 2A81 −В
    BW2 loop_2A6B             ; 2A82 УП2
    JMP loop_2A20             ; 2A84 БП

branch_2A86:
    SUB.L A4                  ; 2A86 −МА
    BW1 branch_2AA6           ; 2A87 УП1
    ADD.L A4                  ; 2A89 +МА
    ADDK 1                    ; 2A8A +К
    BW1 branch_2AA1           ; 2A8B УП1
    ST.L A4                   ; 2A8D ↑МА
    ADD [$56]                 ; 2A8E +Я
    SUBK 1                    ; 2A90 −К
    BW2 branch_2A9A           ; 2A91 УП2
    CALL sub_2C24             ; 2A93 ПВ
    SUB B9                    ; 2A95 −В
    BW2 branch_2ADF           ; 2A96 УП2
    JMP loop_2A20             ; 2A98 БП

branch_2A9A:
    CALL sub_2C30             ; 2A9A ПВ
    SUB B9                    ; 2A9C −В
    BW2 branch_2ADF           ; 2A9D УП2
    JMP loop_2A20             ; 2A9F БП

branch_2AA1:
    ST.L A4                   ; 2AA1 ↑МА
    CALL sub_2F50             ; 2AA2 ПВ
    JMP loop_2A20             ; 2AA4 БП

branch_2AA6:
    ADD BE                    ; 2AA6 +В
    ANDI sign_bit             ; 2AA7 ∧
    ST B7                     ; 2AA9 ↑В
    SUB B7                    ; 2AAA −В
    BW2 branch_2AC5           ; 2AAB УП2
    CALL sub_2B00             ; 2AAD ПВ
    ADD [$71]                 ; 2AAF +Я
    XORI $01                  ; 2AB1 ДС
    BNW1 branch_2AC0          ; 2AB3 УП0
    ADD A5                    ; 2AB5 +А
    XORI $1F                  ; 2AB6 ДС
    BNW1 branch_2AFD          ; 2AB8 УП0
    BANK                      ; 2ABA УСП
    CALL next_program_position ; 2ABB ПВ
    CALL sub_3400             ; 2ABD ПВ
    RET                       ; 2ABF ВВ

branch_2AC0:
    SUB B9                    ; 2AC0 −В
    BW2 branch_2ADF           ; 2AC1 УП2
    JMP loop_2A20             ; 2AC3 БП

branch_2AC5:
    ADD A5                    ; 2AC5 +А
    ST [$3A]                  ; 2AC6 ↑Я
    ADD A5                    ; 2AC8 +А
    ANDI $7F                  ; 2AC9 ∧
    ST A5                     ; 2ACB ↑А
    ADD BE                    ; 2ACC +В
    SUB A5                    ; 2ACD −А
    SUBK 1                    ; 2ACE −К
    BW2 branch_2AE3           ; 2ACF УП2
    ADDK 1                    ; 2AD1 +К
    ST B2                     ; 2AD2 ↑В
    CALL sub_2000             ; 2AD3 ПВ
    ST.L A3                   ; 2AD5 ↑МА
    SUB B9                    ; 2AD6 −В
    BW2 branch_2ADB           ; 2AD7 УП2
    JMP loop_2A12             ; 2AD9 БП

branch_2ADB:
    CALL sub_2F00             ; 2ADB ПВ
    JMP loop_2A12             ; 2ADD БП

branch_2ADF:
    CALL sub_2F00             ; 2ADF ПВ
    JMP loop_2A20             ; 2AE1 БП

branch_2AE3:
    SUB B2                    ; 2AE3 −В
    BW2 branch_2AEE           ; 2AE4 УП2
    SUB.L A3                  ; 2AE6 −МА ?
    BW1 branch_2AFD           ; 2AE7 УП1 ?
    ST.L A3                   ; 2AE9 ↑МА ?
    CALL sub_24F5             ; 2AEA ПВ ?
    JMP loop_2A20             ; 2AEC БП ?

branch_2AEE:
    ADD B4                    ; 2AEE +В
    ST A0                     ; 2AEF ↑А
    ST [$04]                  ; 2AF0 ↑Я
    JMP loop_2A20             ; 2AF2 БП

; Traced | writes $19
call_28E0_2AF4:
    CALL store_a2_28E0        ; 2AF4 ПВ
    CALL loc_204a             ; 2AF6 ПВ
    SUBK 1                    ; 2AF8 −К
    ST A1                     ; 2AF9 ↑А
    CALL sub_27EF             ; 2AFA ПВ
    RET                       ; 2AFC ВВ

branch_2AFD:
    BANK                      ; 2AFD УСП ?
    CALL sub_1800             ; 2AFE ПВ ?

.org $2B00

; Traced | reads $27,$2E | writes $1C,$27,$2E,$56
sub_2B00:
    ADD BE                    ; 2B00 +В
    ANDI $40                  ; 2B01 ∧
    ST B7                     ; 2B03 ↑В
    SUB B7                    ; 2B04 −В
    BW2 branch_2B0F           ; 2B05 УП2
    ADD BE                    ; 2B07 +В
    ANDI $3F                  ; 2B08 ∧
    ST [$56]                  ; 2B0A ↑Я
    SUBK 1                    ; 2B0C −К
    ST.L A4                   ; 2B0D ↑МА
    RET                       ; 2B0E ВВ

branch_2B0F:
    ADD BE                    ; 2B0F +В
    ANDI $3F                  ; 2B10 ∧
    ST BE                     ; 2B12 ↑В
    ADD BE                    ; 2B13 +В
    SUBK 2                    ; 2B14 −К
    BW2 branch_2B1D           ; 2B15 УП2
    ADDK 1                    ; 2B17 +К
    ST.L A4                   ; 2B18 ↑МА
    ADD BE                    ; 2B19 +В
    ST [$56]                  ; 2B1A ↑Я
    RET                       ; 2B1C ВВ

branch_2B1D:
    ADD BE                    ; 2B1D +В
    SUBK 2                    ; 2B1E −К
    DISPATCH $2B              ; 2B1F ПК
    .byte lo(call_2C00_2B50), lo(call_2C26_2B53), lo(call_2C3B_2B56), lo(call_2C48_2B59), lo(call_2C6B_2B5C) ; 2B21 dispatch offsets
    .byte $5F                 ; 2B26 unclassified
    .byte lo(call_2C7C_2B62), lo(call_2C7B_2B65), lo(call_2C7A_2B68), lo(call_385B_2B6B), lo(call_2C79_2B6E), lo(call_2C78_2B71) ; 2B27 dispatch offsets
    .byte $74                 ; 2B2D unclassified
    .byte lo(call_2C76_2B77), lo(call_2C75_2B7A), lo(call_2C74_2B7D), lo(call_2C73_2B80), lo(call_2D25_2B83), lo(call_2CBA_2B86), lo(call_2D74_2B89), lo(call_2C81_2B8C) ; 2B2E dispatch offsets
    .byte lo(call_2C40_2B8F), lo(call_2D35_2B92), lo(call_2D3C_2B95), lo(call_2D46_2B98), lo(call_2D40_2B9B), lo(call_2DA5_2B9E), lo(call_2D56_2BA1), lo(call_2D66_2BA4) ; 2B36 dispatch offsets
    .byte lo(call_2D4A_2BA7), lo(call_3869_2BAA), lo(call_213C_2BAD), lo(call_2D7C_2BB0), lo(call_2C0A_2BB3), lo(call_3804_2BB6), lo(call_380B_2BB9), lo(call_2C95_2BBC) ; 2B3E dispatch offsets
    .byte lo(call_3800_2BBF), lo(call_2CAD_2BC2), lo(parse_slash), lo(parse_asterisk), lo(parse_minus), lo(parse_plus), lo(call_3864_2BDA), lo(call_215E_2BD1) ; 2B46 dispatch offsets
    .byte lo(call_2D1A_2BD4), lo(call_3807_2BD7) ; 2B4E dispatch offsets

; Traced
call_2C00_2B50:
    CALL sub_2C00             ; 2B50 ПВ
    RET                       ; 2B52 ВВ

; Traced
call_2C26_2B53:
    CALL call_2A00_2C26       ; 2B53 ПВ
    RET                       ; 2B55 ВВ

; Traced
call_2C3B_2B56:
    CALL sub_2C3B             ; 2B56 ПВ
    RET                       ; 2B58 ВВ

; Traced
call_2C48_2B59:
    CALL sub_2C48             ; 2B59 ПВ
    RET                       ; 2B5B ВВ

; Traced
call_2C6B_2B5C:
    CALL sub_2C6B             ; 2B5C ПВ
    RET                       ; 2B5E ВВ
    .byte $0C, $7D, $3B       ; 2B5F unclassified

; Traced
call_2C7C_2B62:
    CALL sub_2C7C             ; 2B62 ПВ
    RET                       ; 2B64 ВВ

; Traced
call_2C7B_2B65:
    CALL sub_2C7B             ; 2B65 ПВ
    RET                       ; 2B67 ВВ

; Traced
call_2C7A_2B68:
    CALL sub_2C7A             ; 2B68 ПВ
    RET                       ; 2B6A ВВ

; Traced
call_385B_2B6B:
    CALL sub_385B             ; 2B6B ПВ
    RET                       ; 2B6D ВВ

; Traced
call_2C79_2B6E:
    CALL sub_2C79             ; 2B6E ПВ
    RET                       ; 2B70 ВВ

; Traced
call_2C78_2B71:
    CALL sub_2C78             ; 2B71 ПВ
    RET                       ; 2B73 ВВ
    .byte $0C, $77, $3B       ; 2B74 unclassified

; Traced
call_2C76_2B77:
    CALL sub_2C76             ; 2B77 ПВ
    RET                       ; 2B79 ВВ

; Traced
call_2C75_2B7A:
    CALL sub_2C75             ; 2B7A ПВ
    RET                       ; 2B7C ВВ

; Traced
call_2C74_2B7D:
    CALL sub_2C74             ; 2B7D ПВ
    RET                       ; 2B7F ВВ

; Traced
call_2C73_2B80:
    CALL sub_2C73             ; 2B80 ПВ
    RET                       ; 2B82 ВВ

; Traced
call_2D25_2B83:
    CALL sub_2D25             ; 2B83 ПВ
    RET                       ; 2B85 ВВ

; Traced
call_2CBA_2B86:
    CALL sub_2CBA             ; 2B86 ПВ
    RET                       ; 2B88 ВВ

; Traced
call_2D74_2B89:
    CALL sub_2D74             ; 2B89 ПВ
    RET                       ; 2B8B ВВ

; Traced
call_2C81_2B8C:
    CALL sub_2C81             ; 2B8C ПВ
    RET                       ; 2B8E ВВ

; Traced
call_2C40_2B8F:
    CALL sub_2C40             ; 2B8F ПВ
    RET                       ; 2B91 ВВ

; Traced
call_2D35_2B92:
    CALL sub_2D35             ; 2B92 ПВ
    RET                       ; 2B94 ВВ

; Traced
call_2D3C_2B95:
    CALL sub_2D3C             ; 2B95 ПВ
    RET                       ; 2B97 ВВ

; Traced
call_2D46_2B98:
    CALL sub_2D46             ; 2B98 ПВ
    RET                       ; 2B9A ВВ

; Traced
call_2D40_2B9B:
    CALL sub_2D40             ; 2B9B ПВ
    RET                       ; 2B9D ВВ

; Traced
call_2DA5_2B9E:
    CALL sub_2DA5             ; 2B9E ПВ
    RET                       ; 2BA0 ВВ

; Traced
call_2D56_2BA1:
    CALL sub_2D56             ; 2BA1 ПВ
    RET                       ; 2BA3 ВВ

; Traced
call_2D66_2BA4:
    CALL sub_2D66             ; 2BA4 ПВ
    RET                       ; 2BA6 ВВ

; Traced
call_2D4A_2BA7:
    CALL sub_2D4A             ; 2BA7 ПВ
    RET                       ; 2BA9 ВВ

; Traced
call_3869_2BAA:
    CALL store_selector       ; 2BAA ПВ
    RET                       ; 2BAC ВВ

; Traced
call_213C_2BAD:
    CALL sub_213C             ; 2BAD ПВ
    RET                       ; 2BAF ВВ

; Traced
call_2D7C_2BB0:
    CALL sub_2D7C             ; 2BB0 ПВ
    RET                       ; 2BB2 ВВ

; Traced
call_2C0A_2BB3:
    CALL sub_2C0A             ; 2BB3 ПВ
    RET                       ; 2BB5 ВВ

; Traced
call_3804_2BB6:
    CALL sub_3804             ; 2BB6 ПВ
    RET                       ; 2BB8 ВВ

; Traced
call_380B_2BB9:
    CALL sub_380B             ; 2BB9 ПВ
    RET                       ; 2BBB ВВ

; Traced
call_2C95_2BBC:
    CALL sub_2C95             ; 2BBC ПВ
    RET                       ; 2BBE ВВ

; Traced
call_3800_2BBF:
    CALL sub_3800             ; 2BBF ПВ
    RET                       ; 2BC1 ВВ

; Traced
call_2CAD_2BC2:
    CALL sub_2CAD             ; 2BC2 ПВ
    RET                       ; 2BC4 ВВ

; observed · Dispatch from $2B1F selects the quotient
; Traced
parse_slash:
    CALL quotient_selector    ; 2BC5 ПВ
    RET                       ; 2BC7 ВВ

; observed · Dispatch from $2B1F selects the product
; Traced
parse_asterisk:
    CALL product_selector     ; 2BC8 ПВ
    RET                       ; 2BCA ВВ

; observed · Dispatch from $2B1F selects subtraction
; Traced
parse_minus:
    CALL minus_selector       ; 2BCB ПВ
    RET                       ; 2BCD ВВ

; observed · Dispatch from $2B1F selects addition
; Traced
parse_plus:
    CALL plus_selector        ; 2BCE ПВ
    RET                       ; 2BD0 ВВ

; Traced
call_215E_2BD1:
    CALL encode_delimiters    ; 2BD1 ПВ
    RET                       ; 2BD3 ВВ

; Traced
call_2D1A_2BD4:
    CALL sub_2D1A             ; 2BD4 ПВ
    RET                       ; 2BD6 ВВ

; Traced
call_3807_2BD7:
    CALL sub_3807             ; 2BD7 ПВ
    RET                       ; 2BD9 ВВ

; Traced
call_3864_2BDA:
    CALL sub_3864             ; 2BDA ПВ
    RET                       ; 2BDC ВВ

; Traced | reads $19 | writes $78
sub_2BDD:
    BANK                      ; 2BDD УСП
    CALL save_work_position   ; 2BDE ПВ
    ADD A1                    ; 2BE0 +А
    ST [$78]                  ; 2BE1 ↑Я
    CALL sub_374E             ; 2BE3 ПВ
    RET                       ; 2BE5 ВВ

; Traced | reads $19 | writes $19
sub_2BE6:
    BANK                      ; 2BE6 УСП
    CALL sub_0A00             ; 2BE7 ПВ
    JMP branch_2BEE           ; 2BE9 БП

; Traced | reads $19 | writes $19
sub_2BEB:
    BANK                      ; 2BEB УСП
    CALL sub_0A05             ; 2BEC ПВ

branch_2BEE:
    ADD A1                    ; 2BEE +А
    SUBK.ST 1                 ; 2BEF −К↑
    RET                       ; 2BF0 ВВ

; Traced | reads $23
sub_2BF1:
    ADD B3                    ; 2BF1 +В
    ANDI sign_bit             ; 2BF2 ∧
    BW1 sub_2BF8              ; 2BF4 УП1

; Traced
sub_2BF6:
    ADDI $0D                  ; 2BF6 +С

; Traced
sub_2BF8:
    ADDI $20                  ; 2BF8 +С
    CALL store_a5_2FA2        ; 2BFA ПВ

; Traced | reads $23
sub_2BFC:
    ADD B3                    ; 2BFC +В
    ANDI $40                  ; 2BFD ∧
    RET                       ; 2BFF ВВ

.org $2C00

; Traced | reads $1E,$1F,$2D | writes $16,$17,$1E
sub_2C00:
    PAGE                      ; 2C00 УСМ
    ADD BD                    ; 2C01 +В
    ST [A6]                   ; 2C02 ↑(А)
    ADD A6                    ; 2C03 +А
    SUBK.ST 1                 ; 2C04 −К↑
    ADD A7                    ; 2C05 +А
    ST [A6]                   ; 2C06 ↑(А)
    ADD A6                    ; 2C07 +А
    SUBK.ST 1                 ; 2C08 −К↑
    RET                       ; 2C09 ВВ

; Traced | reads $06
sub_2C0A:
    ADD [$06]                 ; 2C0A +Я
    DISPATCH $2C              ; 2C0C ПК
    .byte lo(case_2C20), lo(case_2C13), lo(case_2C14), lo(case_2C15), lo(case_2C16) ; 2C0E dispatch offsets

; Traced
case_2C13:
    ADDK 1                    ; 2C13 +К

; Traced
case_2C14:
    ADDK 1                    ; 2C14 +К

; Traced
case_2C15:
    ADDK 1                    ; 2C15 +К

; Traced | writes $06,$25
case_2C16:
    ADDI $0C                  ; 2C16 +С
    ST B5                     ; 2C18 ↑В
    BANK                      ; 2C19 УСП
    CALL next_program_position ; 2C1A ПВ
    ST [$06]                  ; 2C1C ↑Я
    JMP call_2A00_2C26        ; 2C1E БП

; Traced | writes $25
case_2C20:
    ADDI $1D                  ; 2C20 +С
    JMP branch_2C25           ; 2C22 БП

; Traced | reads $2E | writes $25
sub_2C24:
    ADD BE                    ; 2C24 +В

branch_2C25:
    ST B5                     ; 2C25 ↑В

; Traced | reads $1F,$25,$2D | writes 3264 addresses
call_2A00_2C26:
    CALL sub_2A00             ; 2C26 ПВ
    ADD BD                    ; 2C28 +В
    PAGE                      ; 2C29 УСМ
    ADD B5                    ; 2C2A +В
    ST [A7]                   ; 2C2B ↑(А)
    BANK                      ; 2C2C УСП
    CALL sub_0BC2             ; 2C2D ПВ
    RET                       ; 2C2F ВВ

; Traced | reads $1F,$27,$2D,$2E | writes $1F,$27,$2D
sub_2C30:
    ADD BE                    ; 2C30 +В
    ST B7                     ; 2C31 ↑В
    ADD A7                    ; 2C32 +А
    SUB B7                    ; 2C33 −В
    ST A7                     ; 2C34 ↑А
    BW2 branch_2C38           ; 2C35 УП2
    SUBK 1                    ; 2C37 −К

branch_2C38:
    ADD BD                    ; 2C38 +В
    ST BD                     ; 2C39 ↑В
    RET                       ; 2C3A ВВ

; Traced | reads $3A | writes $19
sub_2C3B:
    ADD [$3A]                 ; 2C3B +Я
    ST A1                     ; 2C3D ↑А
    ADDK 2                    ; 2C3E +К
    ST.H A1                   ; 2C3F ↑СА

; Traced | reads $19 | writes $25
sub_2C40:
    ADD A1                    ; 2C40 +А
    ST B5                     ; 2C41 ↑В
    RET                       ; 2C42 ВВ

loop_2C43:
    CALL loc_23c7             ; 2C43 ПВ
    ADD A1                    ; 2C45 +А
    ST [$0A]                  ; 2C46 ↑Я

; Traced | reads 9 addresses | writes 969 addresses
sub_2C48:
    ST.L A3                   ; 2C48 ↑МА
    ADD A6                    ; 2C49 +А
    ADDK.ST 1                 ; 2C4A +К↑
    ADD A2                    ; 2C4B +А
    ST B7                     ; 2C4C ↑В
    PAGE                      ; 2C4D УСМ
    ADD [A6]                  ; 2C4E +(А)
    ST A2                     ; 2C4F ↑А
    ST [A6]                   ; 2C50 ↑(А)
    ADD A6                    ; 2C51 +А
    ADDK.ST 1                 ; 2C52 +К↑
    PAGE                      ; 2C53 УСМ
    ADD [A6]                  ; 2C54 +(А)
    ST [$01]                  ; 2C55 ↑Я
    ST [A6]                   ; 2C57 ↑(А)
    ADD.L A3                  ; 2C58 +МА
    SUBK 1                    ; 2C59 −К
    BW2 branch_2C61           ; 2C5A УП2
    ADD A2                    ; 2C5C +А
    SUB A7                    ; 2C5D −А
    SUBK 1                    ; 2C5E −К
    ST [$56]                  ; 2C5F ↑Я

branch_2C61:
    ADD [$01]                 ; 2C61 +Я
    PAGE                      ; 2C63 УСМ
    ADD [$56]                 ; 2C64 +Я
    ST [A2]                   ; 2C66 ↑(А)
    ST.L A3                   ; 2C67 ↑МА
    ADD B7                    ; 2C68 +В
    ST A2                     ; 2C69 ↑А
    RET                       ; 2C6A ВВ

; Traced | reads $25 | writes $06,$56
sub_2C6B:
    ADD B5                    ; 2C6B +В
    ST [$56]                  ; 2C6C ↑Я
    ST [$06]                  ; 2C6E ↑Я
    ADDK 1                    ; 2C70 +К
    JMP sub_2C48              ; 2C71 БП

; Traced
sub_2C73:
    ADDK 1                    ; 2C73 +К

; Traced
sub_2C74:
    ADDK 1                    ; 2C74 +К

; Traced
sub_2C75:
    ADDK 1                    ; 2C75 +К

; Traced
sub_2C76:
    ADDK 1                    ; 2C76 +К

; Traced
case_2C77:
    ADDK 1                    ; 2C77 +К

; Traced
sub_2C78:
    ADDK 1                    ; 2C78 +К

; Traced
sub_2C79:
    ADDK 2                    ; 2C79 +К

; Traced
sub_2C7A:
    ADDK 1                    ; 2C7A +К

; Traced
sub_2C7B:
    ADDK 1                    ; 2C7B +К

; Traced | writes $58
sub_2C7C:
    ADDK 1                    ; 2C7C +К
    ADDK 4                    ; 2C7D +К
    ST [$58]                  ; 2C7E ↑Я
    RET                       ; 2C80 ВВ

; Traced | reads $06
sub_2C81:
    ADD [$06]                 ; 2C81 +Я
    SUBK 1                    ; 2C83 −К
    BNW1 branch_2C94          ; 2C84 УП0
    BANK                      ; 2C86 УСП
    CALL next_program_position ; 2C87 ПВ
    ADD [$06]                 ; 2C89 +Я
    DISPATCH $2C              ; 2C8B ПК
    .byte $94                 ; 2C8D unclassified
    .byte lo(sub_2C73), lo(sub_2C74), lo(sub_2C75), lo(sub_2C76), lo(case_2C77) ; 2C8E dispatch offsets
    .byte $94                 ; 2C93 unclassified

branch_2C94:
    RET                       ; 2C94 ВВ

; Traced | reads 5 addresses | writes 2635 addresses
sub_2C95:
    ADD A5                    ; 2C95 +А
    XORI $22                  ; 2C96 ДС
    BW1 loop_2C43             ; 2C98 УП1
    CALL sub_2A00             ; 2C9A ПВ
    ADD BD                    ; 2C9C +В
    PAGE                      ; 2C9D УСМ
    ADD A5                    ; 2C9E +А
    ST [A7]                   ; 2C9F ↑(А)
    BANK                      ; 2CA0 УСП
    CALL sub_0BC2             ; 2CA1 ПВ
    ADD [$0A]                 ; 2CA3 +Я
    ST A1                     ; 2CA5 ↑А
    CALL sub_2BEB             ; 2CA6 ПВ
    ADD A1                    ; 2CA8 +А
    ST [$0A]                  ; 2CA9 ↑Я
    JMP sub_2C95              ; 2CAB БП

; Traced | reads $19,$2F | writes $25,$2F
sub_2CAD:
    ADD BF                    ; 2CAD +В
    XORI $03                  ; 2CAE ДС
    BW1 branch_2CB7           ; 2CB0 УП1
    BANK                      ; 2CB2 УСП
    CALL sub_1709             ; 2CB3 ПВ
    ADD A1                    ; 2CB5 +А
    ST B5                     ; 2CB6 ↑В

branch_2CB7:
    ST BF                     ; 2CB7 ↑В
    JMP call_2A00_2C26        ; 2CB8 БП

; Traced | reads $2F,$3A | writes $19,$2F
sub_2CBA:
    ADD BF                    ; 2CBA +В
    SUBK 1                    ; 2CBB −К
    BW2 branch_2CC2           ; 2CBC УП2
    ADD [$3A]                 ; 2CBE +Я
    ST.H A1                   ; 2CC0 ↑СА
    RET                       ; 2CC1 ВВ

branch_2CC2:
    ADD [$3A]                 ; 2CC2 +Я
    ST.L A1                   ; 2CC4 ↑МА
    BANK                      ; 2CC5 УСП
    CALL sub_1709             ; 2CC6 ПВ
    ST BF                     ; 2CC8 ↑В
    RET                       ; 2CC9 ВВ

; Traced | reads $22 | writes 6 addresses
sub_2CCA:
    ADD B2                    ; 2CCA +В
    ST B3                     ; 2CCB ↑В
    ADD B2                    ; 2CCC +В
    ANDI $3F                  ; 2CCD ∧
    ST B2                     ; 2CCF ↑В
    ST BF                     ; 2CD0 ↑В
    ST A2                     ; 2CD1 ↑А
    ADDK 1                    ; 2CD2 +К
    ST B4                     ; 2CD3 ↑В
    ADDK 1                    ; 2CD4 +К
    ST.L A4                   ; 2CD5 ↑МА
    BANK                      ; 2CD6 УСП
    CALL begin_digit_clear    ; 2CD7 ПВ

; Traced | reads $21 | writes $25
sub_2CD9:
    ADD B1                    ; 2CD9 +В
    ADD B1                    ; 2CDA +В
    XORI $0E                  ; 2CDB ДС
    SUBK 1                    ; 2CDD −К
    ST B5                     ; 2CDE ↑В
    RET                       ; 2CDF ВВ

; Traced | reads $1D | writes $19
sub_2CE0:
    SUBK 1                    ; 2CE0 −К
    ST A1                     ; 2CE1 ↑А
    CALL sub_27F4             ; 2CE2 ПВ
    CALL sub_31F9             ; 2CE4 ПВ
    ADD A5                    ; 2CE6 +А
    XORI $1F                  ; 2CE7 ДС
    BNW1 branch_2CFA          ; 2CE9 УП0
    CALL sub_31F9             ; 2CEB ПВ ?
    ADD A5                    ; 2CED +А ?
    ST B4                     ; 2CEE ↑В ?

loop_2CEF:
    SUB B4                    ; 2CEF −В ?
    BW2 branch_2CFD           ; 2CF0 УП2 ?
    CALL sub_31F9             ; 2CF2 ПВ ?
    CALL sub_2BE6             ; 2CF4 ПВ ?
    ADD B4                    ; 2CF6 +В ?
    SUBK.ST 1                 ; 2CF7 −К↑ ?
    JMP loop_2CEF             ; 2CF8 БП ?

branch_2CFA:
    BANK                      ; 2CFA УСП
    CALL next_program_position ; 2CFB ПВ

branch_2CFD:
    CALL sub_27EF             ; 2CFD ПВ
    RET                       ; 2CFF ВВ

.org $2D00
    .byte $10, $E8, $64       ; 2D00 unclassified
    .byte $0A                 ; 2D03 lookup

; Traced | reads $24,$25,$58 | writes $24,$58
store_b4_2D04:
    ST B4                     ; 2D04 ↑В

loop_2D05:
    SUB B4                    ; 2D05 −В
    BW2 branch_2D19           ; 2D06 УП2
    ADD B5                    ; 2D08 +В
    TABLE                     ; 2D09 ТАБ
    ADD [$58]                 ; 2D0A +Я
    ST [$58]                  ; 2D0C ↑Я
    BW2 branch_2D12           ; 2D0E УП2
    JMP branch_2D15           ; 2D10 БП

branch_2D12:
    ADD [$59]                 ; 2D12 +Я ?
    ADDK.ST 1                 ; 2D14 +К↑ ?

branch_2D15:
    ADD B4                    ; 2D15 +В
    SUBK.ST 1                 ; 2D16 −К↑
    JMP loop_2D05             ; 2D17 БП

branch_2D19:
    RET                       ; 2D19 ВВ

; Traced | reads $06,$18,$29 | writes $18,$29
sub_2D1A:
    ADD [$06]                 ; 2D1A +Я
    XORI $02                  ; 2D1C ДС
    BNW1 branch_2D24          ; 2D1E УП0

loop_2D20:
    ADD A0                    ; 2D20 +А
    ADDK.ST 2                 ; 2D21 +К↑
    ADD B9                    ; 2D22 +В
    SUBK.ST 2                 ; 2D23 −К↑

branch_2D24:
    RET                       ; 2D24 ВВ

; Traced | reads $0B,$19,$1D,$58 | writes $06,$0B,$1D,$25
sub_2D25:
    ADD A5                    ; 2D25 +А
    ST [$0B]                  ; 2D26 ↑Я
    ST A5                     ; 2D28 ↑А
    ADD [$58]                 ; 2D29 +Я
    ST.H A5                   ; 2D2B ↑СА
    ADD A5                    ; 2D2C +А
    ADD A1                    ; 2D2D +А
    ST B5                     ; 2D2E ↑В
    ADD [$0B]                 ; 2D2F +Я
    ST A5                     ; 2D31 ↑А
    ST [$06]                  ; 2D32 ↑Я
    RET                       ; 2D34 ВВ

; Traced | reads $19,$3A | writes $19,$59
sub_2D35:
    ADD [$3A]                 ; 2D35 +Я
    ST.L A1                   ; 2D37 ↑МА
    ADD.L A1                  ; 2D38 +МА

loop_2D39:
    ST [$59]                  ; 2D39 ↑Я
    RET                       ; 2D3B ВВ

; Traced | reads $59 | writes $19
sub_2D3C:
    ADD [$59]                 ; 2D3C +Я
    ST.H A1                   ; 2D3E ↑СА
    RET                       ; 2D3F ВВ

; Traced | reads $19,$59 | writes $19,$25
sub_2D40:
    ADD [$59]                 ; 2D40 +Я
    ST.L A1                   ; 2D42 ↑МА
    ADD A1                    ; 2D43 +А
    ST B5                     ; 2D44 ↑В
    RET                       ; 2D45 ВВ

; Traced | reads $58 | writes $59
sub_2D46:
    ADD [$58]                 ; 2D46 +Я
    JMP loop_2D39             ; 2D48 БП

; Traced | reads $18,$29,$2F | writes $18,$29,$2F
sub_2D4A:
    ADD BF                    ; 2D4A +В
    XORI $01                  ; 2D4B ДС
    BW1 branch_2D51           ; 2D4D УП1
    JMP loop_2D20             ; 2D4F БП

branch_2D51:
    BANK                      ; 2D51 УСП
    CALL next_program_position ; 2D52 ПВ
    ST BF                     ; 2D54 ↑В
    RET                       ; 2D55 ВВ

; Traced | reads $10,$59 | writes $19,$59
sub_2D56:
    ADD [$10]                 ; 2D56 +Я
    SUBK 1                    ; 2D58 −К
    BW2 branch_2D5E           ; 2D59 УП2
    ADDK 1                    ; 2D5B +К
    JMP loop_2D39             ; 2D5C БП

branch_2D5E:
    ADDK 1                    ; 2D5E +К
    ST.L A1                   ; 2D5F ↑МА
    ADD [$59]                 ; 2D60 +Я
    ST.H A1                   ; 2D62 ↑СА
    CALL sub_2EEE             ; 2D63 ПВ
    RET                       ; 2D65 ВВ

; Traced | reads $10,$59 | writes $19,$59
sub_2D66:
    ADD [$10]                 ; 2D66 +Я
    SUBK 1                    ; 2D68 −К
    BW2 branch_2D6D           ; 2D69 УП2
    JMP loop_2D39             ; 2D6B БП

branch_2D6D:
    ST.L A1                   ; 2D6D ↑МА
    ADD [$59]                 ; 2D6E +Я
    ST.H A1                   ; 2D70 ↑СА
    CALL sub_2EEE             ; 2D71 ПВ
    RET                       ; 2D73 ВВ

; Traced | writes $2F
sub_2D74:
    ADDK 1                    ; 2D74 +К
    ST BF                     ; 2D75 ↑В
    RET                       ; 2D76 ВВ
    .byte $CF, $25, $07, $2F, $39 ; 2D77 unclassified

; Traced | reads $2F
sub_2D7C:
    ADD BF                    ; 2D7C +В
    DISPATCH $2D              ; 2D7D ПК
    .byte lo(store_a1_2D83), lo(case_2D8C), lo(case_2D94) ; 2D7F dispatch offsets
    .byte $FD                 ; 2D82 unclassified

; Traced | reads $3A | writes $19,$21,$2F
store_a1_2D83:
    ST A1                     ; 2D83 ↑А
    ADD [$3A]                 ; 2D84 +Я
    ST.L A1                   ; 2D86 ↑МА
    ADDK 1                    ; 2D87 +К
    ST BF                     ; 2D88 ↑В
    ADDK 1                    ; 2D89 +К
    ST B1                     ; 2D8A ↑В
    RET                       ; 2D8B ВВ

; Traced | reads $19,$3A | writes $19,$2F
case_2D8C:
    ADD.L A1                  ; 2D8C +МА
    ST.H A1                   ; 2D8D ↑СА
    ADD [$3A]                 ; 2D8E +Я
    ST.L A1                   ; 2D90 ↑МА
    ADDK 2                    ; 2D91 +К
    ST BF                     ; 2D92 ↑В
    RET                       ; 2D93 ВВ

; Traced | reads $19,$3A | writes $07,$19,$2F
case_2D94:
    ADD.H A1                  ; 2D94 +СА
    ST [$07]                  ; 2D95 ↑Я
    ADD.L A1                  ; 2D97 +МА
    ST.H A1                   ; 2D98 ↑СА
    ADD [$3A]                 ; 2D99 +Я
    ST.L A1                   ; 2D9B ↑МА
    ADDK 3                    ; 2D9C +К
    ST BF                     ; 2D9D ↑В
    BANK                      ; 2D9E УСП
    CALL sub_1709             ; 2D9F ПВ
    BANK                      ; 2DA1 УСП
    CALL sub_1F00             ; 2DA2 ПВ
    RET                       ; 2DA4 ВВ

; Traced
sub_2DA5:
    BANK                      ; 2DA5 УСП
    CALL next_program_position ; 2DA6 ПВ
    RET                       ; 2DA8 ВВ

; Traced | reads 11 addresses | writes 15 addresses
sub_2DA9:
    ADD [$78]                 ; 2DA9 +Я
    ST A1                     ; 2DAB ↑А
    CALL sub_3D9A             ; 2DAC ПВ
    SUBK 1                    ; 2DAE −К
    ST A7                     ; 2DAF ↑А
    ADD B2                    ; 2DB0 +В
    ST [$33]                  ; 2DB1 ↑Я
    ADD A1                    ; 2DB3 +А
    ST A2                     ; 2DB4 ↑А
    ADDK 1                    ; 2DB5 +К
    ST B3                     ; 2DB6 ↑В
    ADDK 1                    ; 2DB7 +К
    ST BD                     ; 2DB8 ↑В
    ADD [$40]                 ; 2DB9 +Я
    ST [$60]                  ; 2DBB ↑Я
    ADDK 1                    ; 2DBD +К
    ST [$6B]                  ; 2DBE ↑Я
    ADD A0                    ; 2DC0 +А
    ST [$6C]                  ; 2DC1 ↑Я
    ADD B5                    ; 2DC3 +В
    ST [$6D]                  ; 2DC4 ↑Я
    ADD A4                    ; 2DC6 +А
    ST [$58]                  ; 2DC7 ↑Я
    CALL store_a0_300B        ; 2DC9 ПВ
    CALL restore_cursor       ; 2DCB ПВ
    CALL sub_3A10             ; 2DCD ПВ
    ADD [$33]                 ; 2DCF +Я
    ST B2                     ; 2DD1 ↑В
    ADD [$6C]                 ; 2DD2 +Я
    ST A0                     ; 2DD4 ↑А
    ADD [$6D]                 ; 2DD5 +Я
    ST B5                     ; 2DD7 ↑В
    ADD [$58]                 ; 2DD8 +Я
    ST A4                     ; 2DDA ↑А
    CALL loc_204a             ; 2DDB ПВ
    RET                       ; 2DDD ВВ

; Traced | reads $19,$22,$25 | writes $19
call_2BFC_2DDE:
    CALL sub_2BFC             ; 2DDE ПВ
    BW1 branch_2DF3           ; 2DE0 УП1
    SUB B2                    ; 2DE2 −В
    ANDI $3F                  ; 2DE3 ∧
    ST A1                     ; 2DE5 ↑А
    ADD B5                    ; 2DE6 +В
    SUB A1                    ; 2DE7 −А
    BW2 sub_2DEF              ; 2DE8 УП2

; Traced | writes $1C
sub_2DEA:
    ADDK 2                    ; 2DEA +К
    ST.H A4                   ; 2DEB ↑СА
    CALL sub_2E3C             ; 2DEC ПВ
    RET                       ; 2DEE ВВ

; Traced | writes $1C
sub_2DEF:
    ST.H A4                   ; 2DEF ↑СА
    CALL sub_2E43             ; 2DF0 ПВ
    RET                       ; 2DF2 ВВ

branch_2DF3:
    ADD B5                    ; 2DF3 +В
    SUB B2                    ; 2DF4 −В
    BW2 sub_2DF9              ; 2DF5 УП2
    JMP sub_2DEA              ; 2DF7 БП

; Traced | writes $1C
sub_2DF9:
    ST.H A4                   ; 2DF9 ↑СА
    CALL sub_2E3B             ; 2DFA ПВ
    RET                       ; 2DFC ВВ
    .byte $31, $18, $00       ; 2DFD unclassified

.org $2E00
    .byte $83, $CE, $46, $83, $CF, $00 ; 2E00 lookup
    .byte $41                 ; 2E06 unclassified
    .byte $8D, $32, $84, $83, $CF, $0F, $8B, $9C ; 2E07 lookup
    .byte $9C, $80, $30, $CF, $2B, $83, $CE, $69 ; 2E0F lookup
    .byte $41                 ; 2E17 unclassified
    .byte $83, $D0, $00, $83, $D0, $4E, $04, $10 ; 2E18 lookup
    .byte $BB, $43            ; 2E20 lookup
    .byte $81                 ; 2E22 unclassified
    .byte $84, $D1, $B7, $A8  ; 2E23 lookup
    .byte $41                 ; 2E27 unclassified
    .byte $85, $58, $50, $80, $37, $0A, $0F, $24 ; 2E28 lookup
    .byte $80, $2B, $CF, $5B, $CF, $64, $B0 ; 2E30 lookup
    .byte $41                 ; 2E37 unclassified

; Traced | reads $18
lookup_2E38:
    ADD A0                    ; 2E38 +А
    TABLE                     ; 2E39 ТАБ
    RET                       ; 2E3A ВВ

; Traced | reads $22
sub_2E3B:
    ADD B2                    ; 2E3B +В

; Traced | reads 13 addresses | writes 5 addresses
sub_2E3C:
    ADDK 1                    ; 2E3C +К
    ST B2                     ; 2E3D ↑В
    CALL sub_2BF1             ; 2E3E ПВ
    ST.L A5                   ; 2E40 ↑МА
    JMP branch_2E68           ; 2E41 БП

; Traced | reads 13 addresses | writes 6 addresses
sub_2E43:
    ADDK 1                    ; 2E43 +К
    ST.H A2                   ; 2E44 ↑СА
    ADDI $3F                  ; 2E45 +С
    SUB B2                    ; 2E47 −В
    ST B2                     ; 2E48 ↑В
    CALL sub_2BF1             ; 2E49 ПВ
    ST A1                     ; 2E4B ↑А
    SUB B4                    ; 2E4C −В
    BW2 loop_2E51             ; 2E4D УП2
    CALL sub_2F9F             ; 2E4F ПВ

loop_2E51:
    ADDK 1                    ; 2E51 +К
    ST B4                     ; 2E52 ↑В
    SUB.L A4                  ; 2E53 −МА
    BW2 branch_2EA4           ; 2E54 УП2
    ADDI $2E                  ; 2E56 +С
    CALL store_a5_2FA2        ; 2E58 ПВ
    SUB.H A2                  ; 2E5A −СА
    BNW1 branch_2E7E          ; 2E5B УП0

loop_2E5D:
    SUB B2                    ; 2E5D −В
    BW2 branch_2E68           ; 2E5E УП2
    ADD B2                    ; 2E60 +В
    SUBK.ST 1                 ; 2E61 −К↑
    SUB.H A2                  ; 2E62 −СА
    BNW1 branch_2E79          ; 2E63 УП0
    SUB B2                    ; 2E65 −В
    BW2 loop_2E51             ; 2E66 УП2

branch_2E68:
    ADD A0                    ; 2E68 +А
    ADDK 1                    ; 2E69 +К
    BW2 branch_2E79           ; 2E6A УП2
    ADD.L A2                  ; 2E6C +МА
    SUBK 1                    ; 2E6D −К
    ST.L A2                   ; 2E6E ↑МА
    BW2 branch_2E77           ; 2E6F УП2
    ADDK 1                    ; 2E71 +К
    ST.L A2                   ; 2E72 ↑МА
    ADD.H [A0]                ; 2E73 +С(А)
    ST A5                     ; 2E74 ↑А
    JMP branch_2E79           ; 2E75 БП

branch_2E77:
    CALL sub_2FDA             ; 2E77 ПВ

branch_2E79:
    SUB B4                    ; 2E79 −В
    BW2 branch_2E7E           ; 2E7A УП2
    CALL sub_2F9F             ; 2E7C ПВ

branch_2E7E:
    ADD B5                    ; 2E7E +В
    SUBK.ST 1                 ; 2E7F −К↑
    BW2 loop_2E5D             ; 2E80 УП2
    ADDK 1                    ; 2E82 +К
    SUB.H A4                  ; 2E83 −СА
    BW2 branch_2EA4           ; 2E84 УП2
    ADDI $45                  ; 2E86 +С
    CALL store_a5_2FA2        ; 2E88 ПВ
    ADD B3                    ; 2E8A +В
    ANDI $3F                  ; 2E8B ∧
    ST A2                     ; 2E8D ↑А
    CALL sub_2BFC             ; 2E8E ПВ
    BNW1 branch_2E93          ; 2E90 УП0
    SUBK 2                    ; 2E92 −К

branch_2E93:
    CALL sub_2BF6             ; 2E93 ПВ
    BW1 branch_2E9B           ; 2E95 УП1
    SUB A2                    ; 2E97 −А
    ANDI $3F                  ; 2E98 ∧
    ST A2                     ; 2E9A ↑А

branch_2E9B:
    BANK                      ; 2E9B УСП
    CALL sub_1321             ; 2E9C ПВ

; Traced | reads $1A
sub_2E9E:
    ADD.H A2                  ; 2E9E +СА
    CALL store_a5_2F9E        ; 2E9F ПВ

; Traced | reads $1A
sub_2EA1:
    ADD.L A2                  ; 2EA1 +МА
    CALL store_a5_2F9E        ; 2EA2 ПВ

branch_2EA4:
    RET                       ; 2EA4 ВВ

; Static candidate
store_60_2EA5:
    ST [$60]                  ; 2EA5 ↑Я ?
    ST [$68]                  ; 2EA7 ↑Я ?
    SUBK 1                    ; 2EA9 −К ?
    ST [$56]                  ; 2EAA ↑Я ?
    RET                       ; 2EAC ВВ ?

; Static candidate
sub_2EAD:
    BANK                      ; 2EAD УСП ?
    CALL next_program_position ; 2EAE ПВ ?
    CALL read_count           ; 2EB0 ПВ ?
    ADDK 1                    ; 2EB2 +К ?
    ST A6                     ; 2EB3 ↑А ?
    BANK                      ; 2EB4 УСП ?
    CALL save_work_position   ; 2EB5 ПВ ?
    CALL sub_2CD9             ; 2EB7 ПВ ?
    ADD B5                    ; 2EB9 +В ?
    ST [$37]                  ; 2EBA ↑Я ?
    ADDK 1                    ; 2EBC +К ?
    ST [$73]                  ; 2EBD ↑Я ?
    ADD BE                    ; 2EBF +В ?
    ST BD                     ; 2EC0 ↑В ?
    RET                       ; 2EC1 ВВ ?

; Static candidate
sub_2EC2:
    ADD [$72]                 ; 2EC2 +Я ?
    ST B3                     ; 2EC4 ↑В ?
    ADDK 1                    ; 2EC5 +К ?
    ST BE                     ; 2EC6 ↑В ?
    ADD [$78]                 ; 2EC7 +Я ?
    SUB B3                    ; 2EC9 −В ?
    RET                       ; 2ECA ВВ ?

; Static candidate
call_32F4_2ECB:
    CALL sub_32F4             ; 2ECB ПВ ?
    ADD A6                    ; 2ECD +А ?
    ST [$3A]                  ; 2ECE ↑Я ?
    PAGE                      ; 2ED0 УСМ ?
    ADD A1                    ; 2ED1 +А ?
    ST A6                     ; 2ED2 ↑А ?
    ADD B4                    ; 2ED3 +В ?
    ST [$31]                  ; 2ED4 ↑Я ?
    BANK                      ; 2ED6 УСП ?
    CALL save_work_position   ; 2ED7 ПВ ?
    ADD [$78]                 ; 2ED9 +Я ?
    ST A1                     ; 2EDB ↑А ?
    RET                       ; 2EDC ВВ ?

; Static candidate
store_b5_2EDD:
    ST B5                     ; 2EDD ↑В ?
    ST BE                     ; 2EDE ↑В ?
    ADD A1                    ; 2EDF +А ?
    ST A0                     ; 2EE0 ↑А ?
    CALL call_2BEB_3728       ; 2EE1 ПВ ?
    RET                       ; 2EE3 ВВ ?

; Static candidate
sub_2EE4:
    ADD [$31]                 ; 2EE4 +Я ?
    BANK                      ; 2EE6 УСП ?
    CALL store_b4_0DDA        ; 2EE7 ПВ ?
    ADD B4                    ; 2EE9 +В ?
    ADDK 1                    ; 2EEA +К ?
    ST [$31]                  ; 2EEB ↑Я ?
    RET                       ; 2EED ВВ ?

; Traced | reads $19 | writes $10,$25
sub_2EEE:
    ADD A1                    ; 2EEE +А
    ST B5                     ; 2EEF ↑В
    ST [$10]                  ; 2EF0 ↑Я
    RET                       ; 2EF2 ВВ
    .byte $25, $66, $31, $15, $1C ; 2EF3 unclassified

; Traced | reads $8A | writes $20,$8A
sub_2EF8:
    ADDK 1                    ; 2EF8 +К
    ST B0                     ; 2EF9 ↑В
    ADD [$8A]                 ; 2EFA +Я
    ADDK.ST 2                 ; 2EFC +К↑
    ADDK 3                    ; 2EFD +К
    RET                       ; 2EFE ВВ
    .byte $00                 ; 2EFF unclassified

.org $2F00

; Traced | reads 9 addresses | writes 7 addresses
sub_2F00:
    SUB B3                    ; 2F00 −В
    BW2 branch_2F46           ; 2F01 УП2
    ADD B3                    ; 2F03 +В
    XORI $40                  ; 2F04 ДС
    BW1 branch_2F3F           ; 2F06 УП1
    ADD B3                    ; 2F08 +В
    XORI $80                  ; 2F09 ДС
    BW1 loop_2F0F             ; 2F0B УП1
    ADDK 1                    ; 2F0D +К
    ST.L A3                   ; 2F0E ↑МА

loop_2F0F:
    CALL call_2133_3C09       ; 2F0F ПВ
    SUB.H A4                  ; 2F11 −СА
    BNW1 branch_2F25          ; 2F12 УП0
    SUB B2                    ; 2F14 −В
    BW2 branch_2F30           ; 2F15 УП2
    SUB.L A3                  ; 2F17 −МА
    BW1 branch_2FFD           ; 2F18 УП1

loop_2F1A:
    ADD.L A3                  ; 2F1A +МА
    ADDK 1                    ; 2F1B +К
    BW1 branch_2F42           ; 2F1C УП1
    ADD B4                    ; 2F1E +В
    ST [$03]                  ; 2F1F ↑Я
    ADD [$37]                 ; 2F21 +Я
    ST [$02]                  ; 2F23 ↑Я

branch_2F25:
    CALL sub_2000             ; 2F25 ПВ
    SUB B9                    ; 2F27 −В
    BW2 branch_2F37           ; 2F28 УП2
    ADDK 1                    ; 2F2A +К
    ST B2                     ; 2F2B ↑В
    ADDK 1                    ; 2F2C +К

loop_2F2D:
    ST [$04]                  ; 2F2D ↑Я
    RET                       ; 2F2F ВВ

branch_2F30:
    SUB.L A3                  ; 2F30 −МА
    BNW1 loop_2F1A            ; 2F31 УП0
    ADD B4                    ; 2F33 +В
    ST A0                     ; 2F34 ↑А
    JMP loop_2F2D             ; 2F35 БП

branch_2F37:
    ADD B3                    ; 2F37 +В
    XORI $80                  ; 2F38 ДС
    BNW1 sub_2F00             ; 2F3A УП0
    ST.L A3                   ; 2F3C ↑МА
    JMP loop_2F0F             ; 2F3D БП

branch_2F3F:
    SUB.L A3                  ; 2F3F −МА
    BW1 branch_2FFD           ; 2F40 УП1

branch_2F42:
    ST.L A3                   ; 2F42 ↑МА
    CALL sub_24F5             ; 2F43 ПВ
    RET                       ; 2F45 ВВ

branch_2F46:
    ADD [$34]                 ; 2F46 +Я
    ST A0                     ; 2F48 ↑А
    ADD [position_page]       ; 2F49 +Я
    ST [$37]                  ; 2F4B ↑Я
    ST [$04]                  ; 2F4D ↑Я
    RET                       ; 2F4F ВВ

; Traced | reads 15 addresses | writes 119 addresses
sub_2F50:
    ADD A2                    ; 2F50 +А
    SUB B6                    ; 2F51 −В
    SUBK 1                    ; 2F52 −К
    BW2 branch_2F5A           ; 2F53 УП2
    ADD B0                    ; 2F55 +В
    SUB BB                    ; 2F56 −В
    SUBK 1                    ; 2F57 −К
    BNW1 branch_2F5C          ; 2F58 УП0

branch_2F5A:
    CALL store_7d_2001        ; 2F5A ПВ

branch_2F5C:
    SUB.L A3                  ; 2F5C −МА
    ST.L A3                   ; 2F5D ↑МА
    CALL sub_2A00             ; 2F5E ПВ
    ADD BB                    ; 2F60 +В
    PAGE                      ; 2F61 УСМ
    ADD B4                    ; 2F62 +В
    CALL store_a2_3700        ; 2F63 ПВ
    ADD A0                    ; 2F65 +А
    CALL store_a2_3700        ; 2F66 ПВ
    ADD [$37]                 ; 2F68 +Я
    CALL store_a2_3700        ; 2F6A ПВ
    ADD B9                    ; 2F6C +В
    CALL store_a2_3700        ; 2F6D ПВ
    ADD B3                    ; 2F6F +В
    CALL store_a2_3700        ; 2F70 ПВ
    ADD [$34]                 ; 2F72 +Я
    CALL store_a2_3700        ; 2F74 ПВ
    ADD [position_page]       ; 2F76 +Я
    CALL store_a2_3700        ; 2F78 ПВ
    ADD B2                    ; 2F7A +В
    CALL store_a2_3700        ; 2F7B ПВ
    ST [A2]                   ; 2F7D ↑(А)
    CALL sub_350A             ; 2F7E ПВ
    ADD BE                    ; 2F80 +В
    ST A0                     ; 2F81 ↑А
    ADD [$56]                 ; 2F82 +Я
    ST [$37]                  ; 2F84 ↑Я
    ST [$04]                  ; 2F86 ↑Я
    ST B4                     ; 2F88 ↑В
    RET                       ; 2F89 ВВ

; Traced | reads $30
sub_2F8A:
    ADD [$30]                 ; 2F8A +Я
    CALL store_a2_28E4        ; 2F8C ПВ

; Traced | writes $19
sub_2F8E:
    SUBK 1                    ; 2F8E −К
    ST A1                     ; 2F8F ↑А
    CALL sub_2BEB             ; 2F90 ПВ
    RET                       ; 2F92 ВВ

; Traced | reads $19
call_27F2_2F93:
    CALL sub_27F2             ; 2F93 ПВ

loop_2F95:
    ADD A1                    ; 2F95 +А
    ADDK 1                    ; 2F96 +К
    BW2 branch_2F9D           ; 2F97 УП2
    CALL store_a5_27F5        ; 2F99 ПВ
    JMP loop_2F95             ; 2F9B БП

branch_2F9D:
    RET                       ; 2F9D ВВ

; Traced | writes $1D
store_a5_2F9E:
    ST A5                     ; 2F9E ↑А

; Traced | writes $1D
sub_2F9F:
    ADDK 3                    ; 2F9F +К
    ST.H A5                   ; 2FA0 ↑СА

; Traced | reads $1D
sub_2FA1:
    ADD A5                    ; 2FA1 +А

; Traced | reads $19,$1D,$2E,$78 | writes 518 addresses
store_a5_2FA2:
    ST A5                     ; 2FA2 ↑А
    ADD [$78]                 ; 2FA3 +Я
    ST A1                     ; 2FA5 ↑А
    ADD BE                    ; 2FA6 +В
    PAGE                      ; 2FA7 УСМ
    ADD A5                    ; 2FA8 +А
    ST [A1]                   ; 2FA9 ↑(А)
    CALL store_a5_3A5F        ; 2FAA ПВ

; Traced | reads 5 addresses
sub_2FAC:
    ADD [$72]                 ; 2FAC +Я
    SUB A1                    ; 2FAE −А
    SUBK 1                    ; 2FAF −К
    BW2 branch_2FD8           ; 2FB0 УП2
    ADD [$73]                 ; 2FB2 +Я
    SUB BE                    ; 2FB4 −В
    SUBK 1                    ; 2FB5 −К
    BW2 branch_2FD8           ; 2FB6 УП2
    ADD [$56]                 ; 2FB8 +Я
    SUBK 1                    ; 2FBA −К
    BW2 branch_2FC0           ; 2FBB УП2
    CALL call_2DA9_3A3D       ; 2FBD ПВ
    RET                       ; 2FBF ВВ

branch_2FC0:
    ADD [$56]                 ; 2FC0 +Я ?
    ADDK 1                    ; 2FC2 +К ?
    BW2 branch_2FD8           ; 2FC3 УП2 ?
    ADD.H A4                  ; 2FC5 +СА ?
    ANDI $08                  ; 2FC6 ∧ ?
    BW1 sub_2FD3              ; 2FC8 УП1 ?

; Static candidate
sub_2FCA:
    BANK                      ; 2FCA УСП ?
    CALL call_1C1D_17BE       ; 2FCB ПВ ?

loop_2FCD:
    CALL call_2FF9_3A4A       ; 2FCD ПВ ?
    ADD BD                    ; 2FCF +В ?
    ST B4                     ; 2FD0 ↑В ?
    JMP loop_2FCD             ; 2FD1 БП ?

; Traced | reads $3A | writes $1E
sub_2FD3:
    ADD [$3A]                 ; 2FD3 +Я
    ST A6                     ; 2FD5 ↑А
    CALL sub_3FC8             ; 2FD6 ПВ

branch_2FD8:
    RET                       ; 2FD8 ВВ

; Traced | reads $18 | writes $0C,$0D,$0E,$0F
sub_2FD9:
    ST.L [A0]                 ; 2FD9 ↑М(А)

; Traced | reads 12 addresses | writes $1D
sub_2FDA:
    ADD [A0]                  ; 2FDA +(А)
    ST A5                     ; 2FDB ↑А
    ADD A5                    ; 2FDC +А

; Traced | reads $18 | writes 11 addresses
store_a0_2FDD:
    ST [A0]                   ; 2FDD ↑(А)
    ADD A0                    ; 2FDE +А
    SUBK.ST 1                 ; 2FDF −К↑
    RET                       ; 2FE0 ВВ

; Traced | reads $1D,$23 | writes $23,$2F
store_bf_2FE1:
    ST BF                     ; 2FE1 ↑В
    CALL sub_3A57             ; 2FE2 ПВ
    ADD A5                    ; 2FE4 +А
    ANDI sign_bit             ; 2FE5 ∧
    ST B3                     ; 2FE7 ↑В
    ADD A5                    ; 2FE8 +А
    SUB B3                    ; 2FE9 −В
    RET                       ; 2FEA ВВ

; Traced | reads $18,$1D,$1F,$2E | writes $19,$1F,$2E
sub_2FEB:
    ADD BE                    ; 2FEB +В
    ST A7                     ; 2FEC ↑А
    ADD A5                    ; 2FED +А
    ST BE                     ; 2FEE ↑В
    BANK                      ; 2FEF УСП
    CALL store_a0_1A50        ; 2FF0 ПВ
    ADD A0                    ; 2FF2 +А
    ST A1                     ; 2FF3 ↑А
    ADD A7                    ; 2FF4 +А
    ST BE                     ; 2FF5 ↑В
    BANK                      ; 2FF6 УСП
    CALL begin_long_clear     ; 2FF7 ПВ

; Traced | writes $2F
sub_2FF9:
    ADDI $08                  ; 2FF9 +С
    ST BF                     ; 2FFB ↑В
    RET                       ; 2FFC ВВ

branch_2FFD:
    BANK                      ; 2FFD УСП
    CALL sub_1800             ; 2FFE ПВ
