; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1A00

; observed · Load ':' into A5 and call $125C
; Traced | writes $1D
colon_prompt:
    CALL sub_053B             ; 1A00 ПВ
    ADDI $3A                  ; 1A02 +С
    ST A5                     ; 1A04 ↑А
    CALL emit_character       ; 1A05 ПВ
    RET                       ; 1A07 ВВ

; observed · Input prompt '?'
; Traced | writes $1D
question_prompt:
    CALL sub_053B             ; 1A08 ПВ
    ADDI $3F                  ; 1A0A +С
    ST A5                     ; 1A0C ↑А
    CALL emit_character       ; 1A0D ПВ
    RET                       ; 1A0F ВВ

; Traced
call_0540_1A10:
    CALL call_076E_0540       ; 1A10 ПВ
    CALL sub_052E             ; 1A12 ПВ
    CALL sub_0532             ; 1A14 ПВ
    CALL sub_054B             ; 1A16 ПВ
    CALL call_17E3_0762       ; 1A18 ПВ
    RET                       ; 1A1A ВВ

; observed · ЛИСТ shows 2912 free initially and 2908 with a line stored
; Traced | reads 6 addresses | writes $2E,$2F
list_capacity:
    CALL call_076E_0540       ; 1A1B ПВ
    CALL sub_052A             ; 1A1D ПВ
    CALL sub_0534             ; 1A1F ПВ
    CALL sub_054B             ; 1A21 ПВ
    ADD [$5C]                 ; 1A23 +Я
    ST BF                     ; 1A25 ↑В
    ADD BA                    ; 1A26 +В
    SUB BF                    ; 1A27 −В
    ST BF                     ; 1A28 ↑В
    ADD [$5B]                 ; 1A29 +Я
    ST BE                     ; 1A2B ↑В
    ADD BC                    ; 1A2C +В
    SUB BE                    ; 1A2D −В
    ST BE                     ; 1A2E ↑В
    BW2 branch_1A33           ; 1A2F УП2
    ADD BF                    ; 1A31 +В
    SUBK.ST 1                 ; 1A32 −К↑

branch_1A33:
    CALL store_a0_1A50        ; 1A33 ПВ
    CALL sub_1E00             ; 1A35 ПВ
    CALL call_17E3_0762       ; 1A37 ПВ
    RET                       ; 1A39 ВВ
    .byte $05, $40, $05, $2D, $05, $36, $05, $4B ; 1A3A unclassified
    .byte $07, $62, $3B, $05, $40, $05, $2C, $05 ; 1A42 unclassified
    .byte $37, $05, $4B, $07, $62, $3B ; 1A4A unclassified

; Traced | reads 5 addresses | writes 6 addresses
store_a0_1A50:
    ST A0                     ; 1A50 ↑А
    ST A0                     ; 1A51 ↑А
    ST A2                     ; 1A52 ↑А
    ST.L A4                   ; 1A53 ↑МА
    ADD BE                    ; 1A54 +В
    ST [$32]                  ; 1A55 ↑Я

loop_1A57:
    SUB BE                    ; 1A57 −В
    BW2 branch_1A85           ; 1A58 УП2

loop_1A5A:
    ADD BE                    ; 1A5A +В
    SUBK.ST 1                 ; 1A5B −К↑
    ADD.L A0                  ; 1A5C +МА
    ADDK 1                    ; 1A5D +К
    ST.L A0                   ; 1A5E ↑МА
    ADD.L A0                  ; 1A5F +МА
    XORI $0A                  ; 1A60 ДС
    BNW1 loop_1A57            ; 1A62 УП0
    ST.L A0                   ; 1A64 ↑МА
    ADD.H A0                  ; 1A65 +СА
    ADDK 1                    ; 1A66 +К
    ST.H A0                   ; 1A67 ↑СА
    ADD.H A0                  ; 1A68 +СА
    XORI $0A                  ; 1A69 ДС
    BNW1 loop_1A57            ; 1A6B УП0
    ST.H A0                   ; 1A6D ↑СА
    ADD.L A2                  ; 1A6E +МА
    ADDK 1                    ; 1A6F +К
    ST.L A2                   ; 1A70 ↑МА
    ADD.L A2                  ; 1A71 +МА
    XORI $0A                  ; 1A72 ДС
    BNW1 loop_1A57            ; 1A74 УП0
    ST.L A2                   ; 1A76 ↑МА
    ADD.H A2                  ; 1A77 +СА
    ADDK 1                    ; 1A78 +К
    ST.H A2                   ; 1A79 ↑СА
    ADD.H A2                  ; 1A7A +СА
    XORI $0A                  ; 1A7B ДС
    BNW1 loop_1A57            ; 1A7D УП0
    ST.H A2                   ; 1A7F ↑СА
    ADD.L A4                  ; 1A80 +МА
    ADDK 1                    ; 1A81 +К
    ST.L A4                   ; 1A82 ↑МА
    JMP loop_1A57             ; 1A83 БП

branch_1A85:
    SUB BF                    ; 1A85 −В
    BW2 branch_1A8C           ; 1A86 УП2
    ADD BF                    ; 1A88 +В
    SUBK.ST 1                 ; 1A89 −К↑
    JMP loop_1A5A             ; 1A8A БП

branch_1A8C:
    RET                       ; 1A8C ВВ

; Traced | reads $4E,$4F | writes $1F,$2E,$2F
sub_1A8D:
    ADD [line_low]            ; 1A8D +Я
    ST BE                     ; 1A8F ↑В
    ADD [line_high]           ; 1A90 +Я
    ST BF                     ; 1A92 ↑В
    ADDK 1                    ; 1A93 +К
    ST A7                     ; 1A94 ↑А
    CALL store_a0_1A50        ; 1A95 ПВ
    CALL sub_1E00             ; 1A97 ПВ
    CALL sub_0E0F             ; 1A99 ПВ
    RET                       ; 1A9B ВВ

; Traced | reads $21
sub_1A9C:
    ORI $08                   ; 1A9C ∨
    SUB B1                    ; 1A9E −В

; Traced | reads 8 addresses | writes $19,$1E,$3A
sub_1A9F:
    ADDI $10                  ; 1A9F +С
    SUB B1                    ; 1AA1 −В
    SUB B1                    ; 1AA2 −В
    ADD B7                    ; 1AA3 +В
    ST A1                     ; 1AA4 ↑А
    BW2 branch_1AA9           ; 1AA5 УП2
    JMP branch_1AAA           ; 1AA7 БП

branch_1AA9:
    ADDK 1                    ; 1AA9 +К ?

branch_1AAA:
    ADD BB                    ; 1AAA +В
    ST [$3A]                  ; 1AAB ↑Я
    ADD [position_page]       ; 1AAD +Я
    ST A6                     ; 1AAF ↑А
    ADD [$3A]                 ; 1AB0 +Я
    SUB A6                    ; 1AB2 −А
    BW2 branch_1AB6           ; 1AB3 УП2
    RET                       ; 1AB5 ВВ

branch_1AB6:
    SUB B8                    ; 1AB6 −В
    ADD A1                    ; 1AB7 +А
    BW2 branch_1ABB           ; 1AB8 УП2
    RET                       ; 1ABA ВВ

branch_1ABB:
    ADDI $7F                  ; 1ABB +С ?
    SUB B5                    ; 1ABD −В ?
    SUBK 1                    ; 1ABE −К ?
    BW2 branch_1AC6           ; 1ABF УП2 ?
    ADD [$3A]                 ; 1AC1 +Я ?
    PAGE                      ; 1AC3 УСМ ?
    ADD [A1]                  ; 1AC4 +(А) ?
    ST A7                     ; 1AC5 ↑А ?

branch_1AC6:
    ADD B1                    ; 1AC6 +В ?
    ADDK.ST 1                 ; 1AC7 +К↑ ?
    CALL sub_13D5             ; 1AC8 ПВ ?

; Traced | reads $58,$59,$8A | writes $20,$21,$8A
sub_1ACA:
    ADD [$58]                 ; 1ACA +Я
    ST B0                     ; 1ACC ↑В
    ADD [$59]                 ; 1ACD +Я
    ST B1                     ; 1ACF ↑В
    ADD [$8A]                 ; 1AD0 +Я
    SUBK.ST 4                 ; 1AD2 −К↑
    RET                       ; 1AD3 ВВ

; Traced | reads $20,$21,$8A | writes $58,$59,$8A
sub_1AD4:
    ADD B0                    ; 1AD4 +В
    ST [$58]                  ; 1AD5 ↑Я
    ADD B1                    ; 1AD7 +В
    ST [$59]                  ; 1AD8 ↑Я
    ADD [$8A]                 ; 1ADA +Я
    ADDK.ST 4                 ; 1ADC +К↑
    RET                       ; 1ADD ВВ

; Traced | reads 6 addresses | writes $19,$23,$85
call_0914_1ADE:
    CALL previous_program_byte ; 1ADE ПВ
    SUB.H A0                  ; 1AE0 −СА
    BW1 branch_1AF5           ; 1AE1 УП1
    ADD B3                    ; 1AE3 +В
    ST [$85]                  ; 1AE4 ↑Я
    CALL sub_0421             ; 1AE6 ПВ
    BW2 branch_1AEC           ; 1AE8 УП2
    JMP branch_1AF0           ; 1AEA БП

branch_1AEC:
    CALL sub_0B07             ; 1AEC ПВ
    CALL call_123C_0BCC       ; 1AEE ПВ

branch_1AF0:
    ADD [$85]                 ; 1AF0 +Я
    ST B3                     ; 1AF2 ↑В
    JMP branch_1AF7           ; 1AF3 БП

branch_1AF5:
    ADD A5                    ; 1AF5 +А
    ST A1                     ; 1AF6 ↑А

branch_1AF7:
    SUB A6                    ; 1AF7 −А
    BW2 branch_1AFD           ; 1AF8 УП2
    SUB A1                    ; 1AFA −А
    BW2 branch_1AFE           ; 1AFB УП2

branch_1AFD:
    RET                       ; 1AFD ВВ

branch_1AFE:
    CALL sub_13CF             ; 1AFE ПВ ?

.org $1B00

; observed · Exchange B2 and B3
; Traced | reads $1A,$22,$23 | writes $1A,$22,$23
exchange_decimal_bytes:
    ADD B2                    ; 1B00 +В
    ST A2                     ; 1B01 ↑А
    ADD B3                    ; 1B02 +В
    ST B2                     ; 1B03 ↑В
    ADD A2                    ; 1B04 +А
    ST B3                     ; 1B05 ↑В

; Traced | reads 19 addresses | writes 19 addresses
sub_1B06:
    ORI $08                   ; 1B06 ∨
    ST A1                     ; 1B08 ↑А
    ST A0                     ; 1B09 ↑А

loop_1B0A:
    ADD [A1]                  ; 1B0A +(А)
    ST A2                     ; 1B0B ↑А
    ADD [A0]                  ; 1B0C +(А)
    ST [A1]                   ; 1B0D ↑(А)
    ADD A2                    ; 1B0E +А
    ST [A0]                   ; 1B0F ↑(А)
    ADD A0                    ; 1B10 +А
    ADDK.ST 1                 ; 1B11 +К↑
    ADD A1                    ; 1B12 +А
    ADDK.ST 1                 ; 1B13 +К↑
    BNW1 loop_1B0A            ; 1B14 УП0
    RET                       ; 1B16 ВВ

; Traced | reads $1C | writes $1C
sub_1B17:
    SUB A4                    ; 1B17 −А
    BW2 loop_1B9F             ; 1B18 УП2
    ADD A4                    ; 1B1A +А
    ADDK.ST 1                 ; 1B1B +К↑
    BW1 branch_1BEE           ; 1B1C УП1
    CALL sub_1520             ; 1B1E ПВ

; Traced | reads $19,$1C,$1D | writes $19,$1B,$1C,$1D
case_1B20:
    SUB.L A5                  ; 1B20 −МА
    BNW1 branch_1B27          ; 1B21 УП0
    ADDI $05                  ; 1B23 +С
    JMP branch_1B2C           ; 1B25 БП

branch_1B27:
    ADD.L A5                  ; 1B27 +МА
    XORI $05                  ; 1B28 ДС
    BNW1 branch_1B2D          ; 1B2A УП0

branch_1B2C:
    ST.L A5                   ; 1B2C ↑МА

branch_1B2D:
    ADD.L A5                  ; 1B2D +МА
    SUBK 4                    ; 1B2E −К
    ADDI $06                  ; 1B2F +С
    ST A1                     ; 1B31 ↑А
    BW1 branch_1B49           ; 1B32 УП1
    SUB A4                    ; 1B34 −А
    BW2 branch_1B3C           ; 1B35 УП2
    CALL sub_1200             ; 1B37 ПВ
    CALL sub_123C             ; 1B39 ПВ
    ST A4                     ; 1B3B ↑А

branch_1B3C:
    ORI $0A                   ; 1B3C ∨
    ADD.L A5                  ; 1B3E +МА
    BW1 branch_1BF0           ; 1B3F УП1
    ADD.L A5                  ; 1B41 +МА
    ST.L A3                   ; 1B42 ↑МА
    ADD.L A5                  ; 1B43 +МА
    SUBK 4                    ; 1B44 −К
    DISPATCH $15              ; 1B45 ПК
    .byte lo(call_1055_15C2), lo(call_04FA_15F5) ; 1B47 dispatch offsets

branch_1B49:
    ADD.L A1                  ; 1B49 +МА
    DISPATCH $1B              ; 1B4A ПК
    .byte lo(case_1B7B), lo(case_1B5D), lo(case_1BA1), lo(case_1BA2), lo(call_1DB7_1BF3), lo(call_1D72_1BF5) ; 1B4C dispatch offsets

; Traced
call_1236_1B52:
    CALL sub_1236             ; 1B52 ПВ
    CALL sub_1520             ; 1B54 ПВ

; Traced | reads $1A,$1D | writes $1A
case_1B56:
    ADD.H A5                  ; 1B56 +СА
    SUBK 4                    ; 1B57 −К
    SUBK 4                    ; 1B58 −К
    ST.H A2                   ; 1B59 ↑СА
    ADD.H A2                  ; 1B5A +СА
    CALL lookup_1571          ; 1B5B ПВ

; Traced | reads $07,$1C,$22 | writes $22
case_1B5D:
    SUB.H A4                  ; 1B5D −СА
    BW1 branch_1B6C           ; 1B5E УП1
    ADD [$0F]                 ; 1B60 +Я ?
    ANDI $FF                  ; 1B62 ∧ ?
    BW1 branch_1B82           ; 1B64 УП1 ?
    ADD B3                    ; 1B66 +В ?
    XORI $80                  ; 1B67 ДС ?
    ST B3                     ; 1B69 ↑В ?
    JMP branch_1B82           ; 1B6A БП ?

branch_1B6C:
    ADD [$07]                 ; 1B6C +Я
    ANDI $FF                  ; 1B6E ∧
    BW1 loop_1B77             ; 1B70 УП1
    ADD B2                    ; 1B72 +В
    XORI $80                  ; 1B73 ДС
    JMP branch_1B89           ; 1B75 БП

loop_1B77:
    ORI $C0                   ; 1B77 ∨
    CALL store_bf_151F        ; 1B79 ПВ

; Traced | reads $1C,$22 | writes $22
case_1B7B:
    SUB A4                    ; 1B7B −А
    BW2 branch_1B86           ; 1B7C УП2
    ADD B3                    ; 1B7E +В ?
    ANDI $7F                  ; 1B7F ∧ ?
    ST B3                     ; 1B81 ↑В ?

branch_1B82:
    ORI $C8                   ; 1B82 ∨ ?
    CALL store_bf_151F        ; 1B84 ПВ ?

branch_1B86:
    ADD B2                    ; 1B86 +В
    ANDI $7F                  ; 1B87 ∧

branch_1B89:
    ST B2                     ; 1B89 ↑В
    JMP loop_1B77             ; 1B8A БП

; Traced
call_0421_1B8C:
    CALL sub_0421             ; 1B8C ПВ

; Traced | reads $24,$2F | writes $1D
sub_1B8E:
    ADD B4                    ; 1B8E +В
    ST A5                     ; 1B8F ↑А
    ADD BF                    ; 1B90 +В
    ANDI $40                  ; 1B91 ∧
    BNW1 branch_1B9D          ; 1B93 УП0
    CALL store_b5_1749        ; 1B95 ПВ

loop_1B97:
    CALL sub_1239             ; 1B97 ПВ
    ORI $98                   ; 1B99 ∨
    CALL store_bf_151F        ; 1B9B ПВ

branch_1B9D:
    CALL sub_1748             ; 1B9D ПВ

loop_1B9F:
    CALL store_b4_151C        ; 1B9F ПВ

; Traced
case_1BA1:
    ADDK 3                    ; 1BA1 +К

; Traced
case_1BA2:
    ADDI $05                  ; 1BA2 +С
    CALL sub_1520             ; 1BA4 ПВ

; Traced | reads $1D | writes $1D
case_1BA6:
    ADD A5                    ; 1BA6 +А
    ADDI $0B                  ; 1BA7 +С
    ST A5                     ; 1BA9 ↑А
    ADD.L A5                  ; 1BAA +МА
    ADDK 2                    ; 1BAB +К
    BANK                      ; 1BAC УСП
    CALL sub_3C88             ; 1BAD ПВ

; Traced | reads 9 addresses | writes 21 addresses
call_1C1D_1BAF:
    CALL begin_long_clear     ; 1BAF ПВ
    ADD BF                    ; 1BB1 +В
    ANDI $40                  ; 1BB2 ∧
    BNW1 branch_1BBC          ; 1BB4 УП0
    CALL sub_0767             ; 1BB6 ПВ
    CALL call_1318_0920       ; 1BB8 ПВ
    JMP loop_1B97             ; 1BBA БП

branch_1BBC:
    ST [$60]                  ; 1BBC ↑Я
    SUB.H A4                  ; 1BBE −СА
    BNW1 branch_1BC5          ; 1BBF УП0
    CALL begin_digit_clear    ; 1BC1 ПВ
    ADD B2                    ; 1BC3 +В
    SUB B3                    ; 1BC4 −В

branch_1BC5:
    ADD B3                    ; 1BC5 +В
    ANDI $7F                  ; 1BC6 ∧
    ST A2                     ; 1BC8 ↑А
    SUBK 1                    ; 1BC9 −К
    SUB.L A5                  ; 1BCA −МА
    ST A5                     ; 1BCB ↑А
    ADD [A0]                  ; 1BCC +(А)
    ST A1                     ; 1BCD ↑А
    ADD A0                    ; 1BCE +А
    SUBK.ST 1                 ; 1BCF −К↑
    ADD.H [A0]                ; 1BD0 +С(А)
    ST A0                     ; 1BD1 ↑А
    ST [A5]                   ; 1BD2 ↑(А)
    ADD A2                    ; 1BD3 +А
    ANDI $40                  ; 1BD4 ∧
    BNW1 loop_1B9F            ; 1BD6 УП0
    ADD A2                    ; 1BD8 +А
    SUBK 3                    ; 1BD9 −К
    BW2 branch_1BF7           ; 1BDA УП2
    ADD A2                    ; 1BDC +А
    DISPATCH $1D              ; 1BDD ПК
    .byte lo(case_1D18), lo(call_1709_1D0F), lo(case_1D06) ; 1BDF dispatch offsets

; Traced
call_154B_1BE2:
    CALL sub_154B             ; 1BE2 ПВ

; Traced
call_1562_1BE4:
    CALL sub_1562             ; 1BE4 ПВ

; Traced
call_153C_1BE6:
    CALL sub_153C             ; 1BE6 ПВ

; Traced
call_1F18_1BE8:
    CALL sub_1F18             ; 1BE8 ПВ

; Traced
call_180D_1BEA:
    CALL sub_180D             ; 1BEA ПВ

; Traced
call_1D65_1BEC:
    CALL sub_1D65             ; 1BEC ПВ

branch_1BEE:
    CALL sub_13D6             ; 1BEE ПВ ?

branch_1BF0:
    BANK                      ; 1BF0 УСП
    CALL lookup_3A6B          ; 1BF1 ПВ

; Traced
call_1DB7_1BF3:
    CALL call_0914_1DB7       ; 1BF3 ПВ

; Traced
call_1D72_1BF5:
    CALL call_1C7B_1D72       ; 1BF5 ПВ

branch_1BF7:
    CALL sub_13D2             ; 1BF7 ПВ ?
    CALL call_0914_1527       ; 1BF9 ПВ ?

; Traced
call_190A_1BFB:
    CALL call_0914_190A       ; 1BFB ПВ

; Traced
call_13F9_1BFD:
    CALL call_057D_13F9       ; 1BFD ПВ
    .byte $00                 ; 1BFF unclassified

.org $1C00

; observed · Mask B3 with $80 as at trainer $00D5
; Traced | reads $23 | writes $18
extract_sign:
    ADD B3                    ; 1C00 +В
    ANDI sign_bit             ; 1C01 ∧
    ST A0                     ; 1C03 ↑А
    SUB B3                    ; 1C04 −В

; Traced | reads $23
sub_1C05:
    ADD B3                    ; 1C05 +В
    ANDI sign_bit             ; 1C06 ∧

; Traced | reads $22,$23 | writes $22,$23,$24
sub_1C08:
    ADD B2                    ; 1C08 +В
    ANDI sign_bit             ; 1C09 ∧
    ST B4                     ; 1C0B ↑В
    ADD B2                    ; 1C0C +В
    ANDI $40                  ; 1C0D ∧
    ADD B2                    ; 1C0F +В
    ANDI $C0                  ; 1C10 ∧
    ADD B2                    ; 1C12 +В
    ST B2                     ; 1C13 ↑В
    ADD B3                    ; 1C14 +В
    ANDI $40                  ; 1C15 ∧
    ADD B3                    ; 1C17 +В
    ANDI $C0                  ; 1C18 ∧
    ADD B3                    ; 1C1A +В
    ST B3                     ; 1C1B ↑В
    RET                       ; 1C1C ВВ

; observed · Set A0 to $0F through the constant ladder
; Traced
begin_long_clear:
    ORI $07                   ; 1C1D ∨

; observed · Set A0 to $08
; Traced
begin_short_clear:
    ADDK 1                    ; 1C1F +К

; observed · Set A0 to $07
; Traced | writes $18
begin_digit_clear:
    ADDI $07                  ; 1C20 +С
    ST A0                     ; 1C22 ↑А
    RET                       ; 1C23 ВВ

; Traced | reads 8 addresses | writes 5 addresses
call_1E46_1C24:
    CALL sub_1E46             ; 1C24 ПВ
    ADD BC                    ; 1C26 +В
    ST [$37]                  ; 1C27 ↑Я
    ADD BA                    ; 1C29 +В
    ST [$38]                  ; 1C2A ↑Я
    BANK                      ; 1C2C УСП
    CALL copy_tail            ; 1C2D ПВ
    ADD [$45]                 ; 1C2F +Я
    XORI $20                  ; 1C31 ДС
    BW1 branch_1C37           ; 1C33 УП1
    ADDI $08                  ; 1C35 +С

branch_1C37:
    ADDI $07                  ; 1C37 +С
    ST B7                     ; 1C39 ↑В

loop_1C3A:
    CALL sub_1395             ; 1C3A ПВ
    ADD [$3A]                 ; 1C3C +Я
    SUBK 1                    ; 1C3E −К
    BNW1 branch_1C44          ; 1C3F УП0
    CALL list_capacity        ; 1C41 ПВ
    RET                       ; 1C43 ВВ

branch_1C44:
    CALL save_program_position ; 1C44 ПВ
    CALL call_076E_17D5       ; 1C46 ПВ
    SUBK 1                    ; 1C48 −К
    SUB B2                    ; 1C49 −В
    ST A0                     ; 1C4A ↑А

loop_1C4B:
    ADD B7                    ; 1C4B +В
    SUBK.ST 1                 ; 1C4C −К↑
    ADD [$45]                 ; 1C4D +Я
    ST B4                     ; 1C4F ↑В
    ADD A0                    ; 1C50 +А
    SUB B4                    ; 1C51 −В
    ST A0                     ; 1C52 ↑А
    BW2 branch_1C60           ; 1C53 УП2

loop_1C55:
    CALL call_053B_17E3       ; 1C55 ПВ
    CALL sub_1278             ; 1C57 ПВ
    CALL increment_line_number ; 1C59 ПВ
    SUB B7                    ; 1C5B −В
    BW2 branch_1C70           ; 1C5C УП2
    JMP loop_1C3A             ; 1C5E БП

branch_1C60:
    SUB A0                    ; 1C60 −А ?
    BW2 loop_1C55             ; 1C61 УП2 ?
    SUB B7                    ; 1C63 −В ?
    BW2 branch_1C68           ; 1C64 УП2 ?
    JMP loop_1C4B             ; 1C66 БП ?

branch_1C68:
    ADD [position_low]        ; 1C68 +Я ?
    ST [$37]                  ; 1C6A ↑Я ?
    ADD [position_page]       ; 1C6C +Я ?
    ST [$38]                  ; 1C6E ↑Я ?

branch_1C70:
    CALL sub_07CC             ; 1C70 ПВ ?
    RET                       ; 1C72 ВВ ?

; Traced | reads $1A
call_1321_1C73:
    CALL sub_1321             ; 1C73 ПВ
    CALL sub_1369             ; 1C75 ПВ
    ADD.L A2                  ; 1C77 +МА
    CALL sub_136A             ; 1C78 ПВ
    RET                       ; 1C7A ВВ

; Traced | reads 17 addresses | writes 15 addresses
sub_1C7B:
    ADD A0                    ; 1C7B +А
    ST [$88]                  ; 1C7C ↑Я
    ADD BE                    ; 1C7E +В
    ST [work_low]             ; 1C7F ↑Я
    ADD A6                    ; 1C81 +А
    ST [$5F]                  ; 1C82 ↑Я
    ADD A4                    ; 1C84 +А
    ST [$89]                  ; 1C85 ↑Я
    ADD B2                    ; 1C87 +В
    ST [$87]                  ; 1C88 ↑Я
    ADD [$49]                 ; 1C8A +Я
    ST A6                     ; 1C8C ↑А
    CALL previous_program_byte ; 1C8D ПВ
    ADD A5                    ; 1C8F +А
    ST A0                     ; 1C90 ↑А
    ADD A0                    ; 1C91 +А
    ST [$86]                  ; 1C92 ↑Я
    CALL call_0914_0DCD       ; 1C94 ПВ
    ADD A2                    ; 1C96 +А
    ST [$6D]                  ; 1C97 ↑Я
    CALL call_0914_1ADE       ; 1C99 ПВ
    ADD A1                    ; 1C9B +А
    ST A4                     ; 1C9C ↑А
    ADD [$86]                 ; 1C9D +Я
    ST A0                     ; 1C9F ↑А
    ADD.L A0                  ; 1CA0 +МА
    ST.H A0                   ; 1CA1 ↑СА
    CALL call_0914_1ADE       ; 1CA2 ПВ
    SUB A4                    ; 1CA4 −А
    BW2 branch_1CB9           ; 1CA5 УП2
    SUB A1                    ; 1CA7 −А
    BW2 branch_1CB6           ; 1CA8 УП2
    ADD A1                    ; 1CAA +А
    ADD A4                    ; 1CAB +А
    ST BE                     ; 1CAC ↑В
    CALL sub_0674             ; 1CAD ПВ
    JMP branch_1CBE           ; 1CAF БП
    .byte $3F, $3F, $3F       ; 1CB1 unclassified

loop_1CB4:
    CALL sub_13CF             ; 1CB4 ПВ ?

branch_1CB6:
    ADD A4                    ; 1CB6 +А ?
    JMP branch_1CBA           ; 1CB7 БП ?

branch_1CB9:
    ADD A1                    ; 1CB9 +А ?

branch_1CBA:
    XORI $01                  ; 1CBA ДС ?
    BNW1 loop_1CB4            ; 1CBC УП0 ?

branch_1CBE:
    ADD A1                    ; 1CBE +А
    ST B5                     ; 1CBF ↑В
    ADD A4                    ; 1CC0 +А
    SUBK.ST 1                 ; 1CC1 −К↑
    ADD [$6D]                 ; 1CC2 +Я
    SUB A4                    ; 1CC4 −А
    ST A2                     ; 1CC5 ↑А
    BW2 branch_1CCA           ; 1CC6 УП2
    ADD B3                    ; 1CC8 +В
    SUBK.ST 1                 ; 1CC9 −К↑

branch_1CCA:
    ADD [$89]                 ; 1CCA +Я
    ST A4                     ; 1CCC ↑А
    ADD [$88]                 ; 1CCD +Я
    ST A0                     ; 1CCF ↑А
    ADD [work_low]            ; 1CD0 +Я
    ST BE                     ; 1CD2 ↑В
    ADD [$5F]                 ; 1CD3 +Я
    ST A6                     ; 1CD5 ↑А
    ADD [$87]                 ; 1CD6 +Я
    ST B2                     ; 1CD8 ↑В
    RET                       ; 1CD9 ВВ

; Traced | reads $19,$1C,$1D | writes $1C,$1D,$24,$66
store_a4_1CDA:
    ST A4                     ; 1CDA ↑А
    ADD.L A5                  ; 1CDB +МА
    ADDI $05                  ; 1CDC +С
    BNW1 branch_1CE2          ; 1CDE УП0
    ADD A4                    ; 1CE0 +А
    ADDK.ST 1                 ; 1CE1 +К↑

branch_1CE2:
    CALL call_0914_041F       ; 1CE2 ПВ
    BW2 branch_1CEA           ; 1CE4 УП2
    CALL call_1318_0920       ; 1CE6 ПВ
    JMP branch_1CEC           ; 1CE8 БП

branch_1CEA:
    CALL store_b5_1749        ; 1CEA ПВ

branch_1CEC:
    CALL call_123C_0BCC       ; 1CEC ПВ
    ADD A1                    ; 1CEE +А
    ST A5                     ; 1CEF ↑А
    SUB A4                    ; 1CF0 −А
    BW2 branch_1CF5           ; 1CF1 УП2
    CALL sub_1D1D             ; 1CF3 ПВ

branch_1CF5:
    SUB.H A5                  ; 1CF5 −СА
    BNW1 branch_1CFE          ; 1CF6 УП0
    ST [$66]                  ; 1CF8 ↑Я
    ADDK.ST 1                 ; 1CFA +К↑
    ST B4                     ; 1CFB ↑В
    CALL sub_1D65             ; 1CFC ПВ

branch_1CFE:
    CALL sub_13CD             ; 1CFE ПВ ?

.org $1D00

loop_1D00:
    ORI $64                   ; 1D00 ∨
    ADD [A5]                  ; 1D02 +(А)
    ST [A5]                   ; 1D03 ↑(А)
    BW2 branch_1DEF           ; 1D04 УП2

; Traced | reads 8 addresses | writes 6 addresses
case_1D06:
    ADD.H A1                  ; 1D06 +СА
    SUBK 1                    ; 1D07 −К
    ST.H A1                   ; 1D08 ↑СА
    BW1 loop_1D00             ; 1D09 УП1
    ADD.L A1                  ; 1D0B +МА
    ST.H A1                   ; 1D0C ↑СА
    ADD A0                    ; 1D0D +А
    ST.L A1                   ; 1D0E ↑МА

; Traced | reads 17 addresses | writes 16 addresses
call_1709_1D0F:
    CALL sub_1709             ; 1D0F ПВ
    ADD A1                    ; 1D11 +А
    ADD [A5]                  ; 1D12 +(А)

loop_1D13:
    ST [A5]                   ; 1D13 ↑(А)
    BW2 branch_1DEF           ; 1D14 УП2
    CALL store_b4_151C        ; 1D16 ПВ

; Traced | reads $19,$1D | writes 16 addresses
case_1D18:
    ADD.H A1                  ; 1D18 +СА
    JMP loop_1D13             ; 1D19 БП

; Traced
call_0914_1D1B:
    CALL previous_program_byte ; 1D1B ПВ

; Traced | reads $1B
sub_1D1D:
    ADD.H A3                  ; 1D1D +СА
    XORI $01                  ; 1D1E ДС
    BW1 branch_1DF1           ; 1D20 УП1

; Traced | reads 7 addresses | writes 103 addresses
sub_1D22:
    ADD [$4A]                 ; 1D22 +Я
    SUBK 1                    ; 1D24 −К
    ST A0                     ; 1D25 ↑А
    ADD A0                    ; 1D26 +А
    XORI $8E                  ; 1D27 ДС
    BW1 branch_1DF3           ; 1D29 УП1
    PAGE                      ; 1D2B УСМ
    ADD A7                    ; 1D2C +А
    ST [A0]                   ; 1D2D ↑(А)
    ADD A0                    ; 1D2E +А
    SUBK.ST 1                 ; 1D2F −К↑
    ADD BD                    ; 1D30 +В
    ST [A0]                   ; 1D31 ↑(А)
    ADD A0                    ; 1D32 +А
    SUBK.ST 1                 ; 1D33 −К↑
    ADD A5                    ; 1D34 +А
    ST [A0]                   ; 1D35 ↑(А)
    ADD A0                    ; 1D36 +А
    ST [$4A]                  ; 1D37 ↑Я
    CALL sub_1132             ; 1D39 ПВ
    SUBK 1                    ; 1D3B −К
    ADD [$39]                 ; 1D3C +Я
    BNW1 branch_1DF5          ; 1D3E УП0
    CALL previous_program_byte ; 1D40 ПВ
    ADD A5                    ; 1D42 +А
    ST A0                     ; 1D43 ↑А
    CALL previous_program_byte ; 1D44 ПВ
    ADD A5                    ; 1D46 +А
    ST A1                     ; 1D47 ↑А
    ADD A7                    ; 1D48 +А
    ST [$4B]                  ; 1D49 ↑Я
    ADD BD                    ; 1D4B +В
    ST [$4C]                  ; 1D4C ↑Я
    ADD A0                    ; 1D4E +А
    ST BD                     ; 1D4F ↑В
    ADD A1                    ; 1D50 +А
    ST A7                     ; 1D51 ↑А
    CALL sub_180F             ; 1D52 ПВ

; Traced | reads $2E | writes $1D,$33
sub_1D54:
    ADDK 1                    ; 1D54 +К
    ST.L A5                   ; 1D55 ↑МА
    ADD BE                    ; 1D56 +В
    ST [$33]                  ; 1D57 ↑Я
    BANK                      ; 1D59 УСП
    CALL lookup_3A6B          ; 1D5A ПВ

; Traced | reads $19
sub_1D5C:
    ADD.L A1                  ; 1D5C +МА
    DISPATCH $1B              ; 1D5D ПК
    .byte lo(sub_1B17)        ; 1D5F dispatch offsets
    .byte $F9                 ; 1D60 unclassified
    .byte lo(call_1DB7_1BF3), lo(call_190A_1BFB), lo(case_1BA6), lo(call_13F9_1BFD) ; 1D61 dispatch offsets

; Traced | reads $1B,$66
sub_1D65:
    ADD.H A3                  ; 1D65 +СА
    XORI $01                  ; 1D66 ДС
    BW1 branch_1DF1           ; 1D68 УП1
    SUBK 1                    ; 1D6A −К
    ADD [$66]                 ; 1D6B +Я
    BW1 branch_1DF7           ; 1D6D УП1
    ADDK 1                    ; 1D6F +К
    CALL store_be_1575        ; 1D70 ПВ

; Traced | reads $1A,$1C,$23,$25 | writes 5 addresses
call_1C7B_1D72:
    CALL sub_1C7B             ; 1D72 ПВ
    JMP loop_1D78             ; 1D74 БП

; Traced | reads $1A,$1C,$23,$25 | writes 5 addresses
call_0DCD_1D76:
    CALL call_0914_0DCD       ; 1D76 ПВ

loop_1D78:
    ST [$66]                  ; 1D78 ↑Я
    ADDK.ST 1                 ; 1D7A +К↑
    ST B4                     ; 1D7B ↑В
    SUB.H A4                  ; 1D7C −СА
    BW1 loop_1DAB             ; 1D7D УП1
    ADD.H A4                  ; 1D7F +СА
    XORI $03                  ; 1D80 ДС
    BW1 branch_1DB3           ; 1D82 УП1
    CALL sub_03A0             ; 1D84 ПВ
    ADD.H A4                  ; 1D86 +СА
    ADDI $F7                  ; 1D87 +С
    DISPATCH $1D              ; 1D89 ПК
    .byte lo(case_1D8E)       ; 1D8B dispatch offsets
    .byte $93, $99            ; 1D8C unclassified

; Traced | reads $19 | writes $24
case_1D8E:
    SUB.H A1                  ; 1D8E −СА
    BNW1 loop_1D96            ; 1D8F УП0
    JMP branch_1D9C           ; 1D91 БП
    .byte $51, $2D, $9C       ; 1D93 unclassified

loop_1D96:
    ST B4                     ; 1D96 ↑В
    CALL call_0914_1527       ; 1D97 ПВ
    SUB A1                    ; 1D99 −А ?
    BW2 loop_1D96             ; 1D9A УП2 ?

branch_1D9C:
    ST B4                     ; 1D9C ↑В
    ADDK.ST 1                 ; 1D9D +К↑
    CALL call_0914_1527       ; 1D9E ПВ

; Traced | reads $1A,$1C,$23,$25 | writes 7 addresses
call_043E_1DA0:
    CALL call_0914_043E       ; 1DA0 ПВ
    ST B3                     ; 1DA2 ↑В
    ADDK 1                    ; 1DA3 +К
    ST B5                     ; 1DA4 ↑В
    JMP loop_1D78             ; 1DA5 БП

loop_1DA7:
    ST [$66]                  ; 1DA7 ↑Я
    CALL sub_180E             ; 1DA9 ПВ

loop_1DAB:
    ADD A2                    ; 1DAB +А
    ST A0                     ; 1DAC ↑А
    ADD B3                    ; 1DAD +В
    ST B2                     ; 1DAE ↑В
    ADD B5                    ; 1DAF +В
    ST BE                     ; 1DB0 ↑В
    CALL call_0914_1527       ; 1DB1 ПВ

branch_1DB3:
    CALL sub_03E1             ; 1DB3 ПВ
    JMP loop_1DA7             ; 1DB5 БП

; Traced | reads 7 addresses | writes 8 addresses
call_0914_1DB7:
    CALL previous_program_byte ; 1DB7 ПВ
    PAGE                      ; 1DB9 УСМ
    PAGE                      ; 1DBA УСМ
    PAGE                      ; 1DBB УСМ
    ADD A5                    ; 1DBC +А
    ST B5                     ; 1DBD ↑В
    SUBK 1                    ; 1DBE −К
    ADD A7                    ; 1DBF +А
    ST A2                     ; 1DC0 ↑А
    BW2 branch_1DC4           ; 1DC1 УП2
    SUBK 1                    ; 1DC3 −К

branch_1DC4:
    ADD BD                    ; 1DC4 +В
    ST B3                     ; 1DC5 ↑В
    CALL sub_0DC5             ; 1DC6 ПВ
    JMP loop_1D78             ; 1DC8 БП

; Traced | reads 7 addresses | writes 10 addresses
case_1DCA:
    ADD [$63]                 ; 1DCA +Я
    ST [$60]                  ; 1DCC ↑Я
    ADD [$60]                 ; 1DCE +Я
    XORI $01                  ; 1DD0 ДС
    BNW1 branch_1DD6          ; 1DD2 УП0
    CALL question_prompt      ; 1DD4 ПВ

branch_1DD6:
    ADD A7                    ; 1DD6 +А
    CALL store_73_00A5        ; 1DD7 ПВ
    CALL sub_0C00             ; 1DD9 ПВ
    CALL sub_00AB             ; 1DDB ПВ
    ST A7                     ; 1DDD ↑А
    SUB B2                    ; 1DDE −В
    SUBK 1                    ; 1DDF −К
    ST B5                     ; 1DE0 ↑В
    SUBK 1                    ; 1DE1 −К
    ST A2                     ; 1DE2 ↑А
    ADDK 1                    ; 1DE3 +К
    ST B3                     ; 1DE4 ↑В
    ADDK 3                    ; 1DE5 +К
    ST.H A4                   ; 1DE6 ↑СА
    JMP loop_1DAB             ; 1DE7 БП
    .byte $15, $42            ; 1DE9 unclassified

; Traced
call_11B6_1DEB:
    CALL sub_11B6             ; 1DEB ПВ

; Traced
call_1F9D_1DED:
    CALL call_0914_1F9D       ; 1DED ПВ

branch_1DEF:
    CALL sub_13D2             ; 1DEF ПВ

branch_1DF1:
    CALL sub_13E3             ; 1DF1 ПВ ?

branch_1DF3:
    CALL sub_13D0             ; 1DF3 ПВ

branch_1DF5:
    CALL sub_13E4             ; 1DF5 ПВ ?

branch_1DF7:
    CALL store_66_1ECB        ; 1DF7 ПВ
    PAGE                      ; 1DF9 УСМ ?
    PAGE                      ; 1DFA УСМ ?
    ADD [$53]                 ; 1DFB +Я ?
    XORI $EF                  ; 1DFD ДС ?
    RET                       ; 1DFF ВВ ?
