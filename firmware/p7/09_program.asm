; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0900

; Traced | reads $18 | writes $18,$19
store_a0_0900:
    ST A0                     ; 0900 ↑А
    ADD A0                    ; 0901 +А
    ST A1                     ; 0902 ↑А
    JMP sub_0909              ; 0903 БП

loop_0905:
    ADD.L [A0]                ; 0905 +М(А)
    ST.H [A1]                 ; 0906 ↑С(А)
    ADD A1                    ; 0907 +А
    ADDK.ST 1                 ; 0908 +К↑

; Traced | reads 18 addresses | writes 18 addresses
sub_0909:
    ADD.H [A0]                ; 0909 +С(А)
    ST.L [A1]                 ; 090A ↑М(А)
    ADD A0                    ; 090B +А
    ADDK.ST 1                 ; 090C +К↑
    ADD A0                    ; 090D +А
    ANDI $07                  ; 090E ∧
    BNW1 loop_0905            ; 0910 УП0
    ST.H [A1]                 ; 0912 ↑С(А)
    RET                       ; 0913 ВВ

; observed · Decrement BD:A7 with borrow, fetch [A7] into A5 and restore page zero
; Traced | reads $1F,$2D | writes $1F,$2D
previous_program_byte:
    ADD cursor_offset         ; 0914 +А
    SUBK.ST 1                 ; 0915 −К↑
    BW2 sub_091A              ; 0916 УП2
    ADD cursor_page           ; 0918 +В
    SUBK.ST 1                 ; 0919 −К↑

; Traced | reads 3881 addresses | writes $1D
sub_091A:
    ADD cursor_page           ; 091A +В
    PAGE                      ; 091B УСМ
    ADD [cursor_offset]       ; 091C +(А)
    ST A5                     ; 091D ↑А
    PAGE                      ; 091E УСМ
    RET                       ; 091F ВВ

; Traced
call_1318_0920:
    CALL store_11_1318        ; 0920 ПВ

; Traced | reads $11,$18,$1A | writes $0E,$0F,$18,$23
call_1C1D_0922:
    CALL begin_long_clear     ; 0922 ПВ
    SUBK 1                    ; 0924 −К
    ADD [$11]                 ; 0925 +Я
    BNW1 branch_0933          ; 0927 УП0
    ADD [$11]                 ; 0929 +Я
    ST.H [A0]                 ; 092B ↑С(А)
    ADD.H A2                  ; 092C +СА
    ST.L [A0]                 ; 092D ↑М(А)
    ADD A0                    ; 092E +А
    SUBK.ST 1                 ; 092F −К↑
    ADDK 2                    ; 0930 +К
    JMP branch_0942           ; 0931 БП

branch_0933:
    SUB A2                    ; 0933 −А
    BW2 branch_0940           ; 0934 УП2
    SUB.H A2                  ; 0936 −СА
    BW1 branch_0942           ; 0937 УП1
    ADDK 1                    ; 0939 +К
    ST B3                     ; 093A ↑В
    ADD A2                    ; 093B +А
    ST [A0]                   ; 093C ↑(А)

loop_093D:
    CALL sub_17CC             ; 093D ПВ
    RET                       ; 093F ВВ

branch_0940:
    ORI $40                   ; 0940 ∨

branch_0942:
    ST B3                     ; 0942 ↑В
    ADD.L A2                  ; 0943 +МА
    ST.H [A0]                 ; 0944 ↑С(А)
    ST.L [A0]                 ; 0945 ↑М(А)
    JMP loop_093D             ; 0946 БП

; Traced | reads $1B,$1D,$35,$36 | writes $1A,$1F,$2D,$5A
sub_0948:
    ADD [position_low]        ; 0948 +Я
    ST A7                     ; 094A ↑А
    ADD A3                    ; 094B +А
    ST [$5A]                  ; 094C ↑Я
    ADD [position_page]       ; 094E +Я
    ST BD                     ; 0950 ↑В
    CALL previous_program_byte ; 0951 ПВ
    ADD A5                    ; 0953 +А
    ST A2                     ; 0954 ↑А
    ADD.H A5                  ; 0955 +СА
    ADDI $0B                  ; 0956 +С
    BW1 call_0824_09EF        ; 0958 УП1
    ADD.H A5                  ; 095A +СА
    DISPATCH $09              ; 095B ПК
    .byte lo(call_0A60_0962), lo(case_0966), lo(call_0824_09EF) ; 095D dispatch offsets
    .byte $EF, $78            ; 0960 unclassified

; Traced | reads $5A | writes $1B
call_0A60_0962:
    CALL sub_0A60             ; 0962 ПВ
    JMP loop_09E5             ; 0964 БП

; Traced | reads $1D,$5A | writes $1B
case_0966:
    SUB.L A5                  ; 0966 −МА
    BNW1 call_0824_09EF       ; 0967 УП0
    ADD A5                    ; 0969 +А ?
    CALL lookup_0662          ; 096A ПВ ?
    ADDK 2                    ; 096C +К ?
    ST.L A3                   ; 096D ↑МА ?

loop_096E:
    CALL call_0914_0D6A       ; 096E ПВ ?
    ADD.L A3                  ; 0970 +МА ?
    SUBK.ST 1                 ; 0971 −К↑ ?
    BNW1 branch_09E1          ; 0972 УП0 ?
    CALL sub_037C             ; 0974 ПВ ?
    JMP loop_096E             ; 0976 БП ?
    .byte $95, $F2, $95, $D3, $13, $5C, $93, $30 ; 0978 unclassified
    .byte $09, $90, $96, $9C, $AB, $C6, $CA, $DB ; 0980 unclassified
    .byte $8C, $8C, $8C, $EF, $B1, $5C, $2F, $E5 ; 0988 unclassified
    .byte $00, $F9, $23, $43, $04, $CE, $00, $F9 ; 0990 unclassified
    .byte $13, $57, $2F, $E1, $23, $2F, $F5, $08 ; 0998 unclassified
    .byte $24, $03, $7C, $0D, $6A, $03, $7C, $13 ; 09A0 unclassified
    .byte $57, $2F, $B8, $13, $57, $03, $7C, $0D ; 09A8 unclassified
    .byte $6A, $03, $7C, $23, $2F, $F5, $08, $24 ; 09B0 unclassified
    .byte $03, $7C, $0D, $6A, $03, $7C, $3F, $3F ; 09B8 unclassified
    .byte $3F, $3F, $0D, $6A, $2F, $E1, $01, $FC ; 09C0 unclassified
    .byte $2F, $E1, $01, $FC, $03, $7C, $09, $14 ; 09C8 unclassified
    .byte $75, $2C, $D7, $0D, $6A, $2F, $E1, $13 ; 09D0 unclassified
    .byte $57, $2F, $E1, $0D, $6A, $03, $7C, $13 ; 09D8 unclassified
    .byte $57                 ; 09E0 unclassified

branch_09E1:
    ADDI $2B                  ; 09E1 +С ?
    CALL store_a5_04CE        ; 09E3 ПВ ?

loop_09E5:
    ADD [$5A]                 ; 09E5 +Я
    ST A3                     ; 09E7 ↑А

; Traced | writes $1D
sub_09E8:
    ADDI $1F                  ; 09E8 +С
    ST A5                     ; 09EA ↑А
    PAGE                      ; 09EB УСМ
    CALL sub_04D1             ; 09EC ПВ
    RET                       ; 09EE ВВ

; Traced | reads 5 addresses | writes $1B
call_0824_09EF:
    CALL sub_0824             ; 09EF ПВ
    ADD [$38]                 ; 09F1 +Я
    SUB BD                    ; 09F3 −В
    SUBK 1                    ; 09F4 −К
    BW2 branch_09FC           ; 09F5 УП2
    ADD [$37]                 ; 09F7 +Я
    SUB A7                    ; 09F9 −А
    BW2 loop_09E5             ; 09FA УП2

branch_09FC:
    CALL previous_program_byte ; 09FC ПВ
    JMP call_0824_09EF        ; 09FE БП

.org $0A00

; Traced | reads $19,$1D | writes 256 addresses
sub_0A00:
    ADDK 1                    ; 0A00 +К
    PAGE                      ; 0A01 УСМ
    ADD A5                    ; 0A02 +А
    ST [A1]                   ; 0A03 ↑(А)
    RET                       ; 0A04 ВВ

; Traced | reads 169 addresses | writes $1D
sub_0A05:
    ADDK 1                    ; 0A05 +К
    PAGE                      ; 0A06 УСМ
    ADD [A1]                  ; 0A07 +(А)
    ST A5                     ; 0A08 ↑А
    RET                       ; 0A09 ВВ

; Traced | reads $24,$57 | writes $24,$30
sub_0A0A:
    ADD B4                    ; 0A0A +В
    ST [$30]                  ; 0A0B ↑Я
    ADD [$57]                 ; 0A0D +Я
    ST B4                     ; 0A0F ↑В
    RET                       ; 0A10 ВВ

; Traced | reads $24,$30 | writes $24,$57
sub_0A11:
    ADD B4                    ; 0A11 +В
    ST [$57]                  ; 0A12 ↑Я
    ADD [$30]                 ; 0A14 +Я
    ST B4                     ; 0A16 ↑В
    RET                       ; 0A17 ВВ

; Traced | reads $19,$25,$31,$53 | writes $19,$25,$31
sub_0A18:
    ADD [$53]                 ; 0A18 +Я
    SUB A1                    ; 0A1A −А
    SUBK 1                    ; 0A1B −К
    BW2 branch_0A1F           ; 0A1C УП2
    RET                       ; 0A1E ВВ ?

branch_0A1F:
    ADD B5                    ; 0A1F +В
    ST [$31]                  ; 0A20 ↑Я
    ADD A1                    ; 0A22 +А
    SUBK.ST 1                 ; 0A23 −К↑
    ADDK 1                    ; 0A24 +К
    ST B5                     ; 0A25 ↑В
    CALL sub_0818             ; 0A26 ПВ
    ADD [$31]                 ; 0A28 +Я
    ST B5                     ; 0A2A ↑В
    RET                       ; 0A2B ВВ

; Traced | reads $19,$25,$31,$52 | writes $19,$25,$31
sub_0A2C:
    ADD [$52]                 ; 0A2C +Я
    SUB A1                    ; 0A2E −А
    SUBK 1                    ; 0A2F −К
    BW2 branch_0A33           ; 0A30 УП2
    RET                       ; 0A32 ВВ

branch_0A33:
    ADD B5                    ; 0A33 +В
    ST [$31]                  ; 0A34 ↑Я
    ADD A1                    ; 0A36 +А
    ADDK.ST 1                 ; 0A37 +К↑
    ADDK 1                    ; 0A38 +К
    ST B5                     ; 0A39 ↑В
    CALL sub_1264             ; 0A3A ПВ
    ADD [$31]                 ; 0A3C +Я
    ST B5                     ; 0A3E ↑В
    RET                       ; 0A3F ВВ

; Traced | reads $20 | writes $20
sub_0A40:
    SUB B0                    ; 0A40 −В
    BW2 branch_0A49           ; 0A41 УП2
    CALL sub_0A18             ; 0A43 ПВ
    ADD B0                    ; 0A45 +В
    SUBK.ST 1                 ; 0A46 −К↑
    JMP sub_0A40              ; 0A47 БП

branch_0A49:
    RET                       ; 0A49 ВВ

; Traced | reads $20 | writes $20
sub_0A4A:
    SUB B0                    ; 0A4A −В
    BW2 branch_0A53           ; 0A4B УП2
    CALL sub_0A2C             ; 0A4D ПВ
    ADD B0                    ; 0A4F +В
    SUBK.ST 1                 ; 0A50 −К↑
    JMP sub_0A4A              ; 0A51 БП

branch_0A53:
    RET                       ; 0A53 ВВ

; Traced | reads $19,$22 | writes $25
sub_0A54:
    ADD A1                    ; 0A54 +А
    SUB B2                    ; 0A55 −В
    ST B5                     ; 0A56 ↑В
    BW2 branch_0A5C           ; 0A57 УП2

loop_0A59:
    CALL sub_1278             ; 0A59 ПВ
    RET                       ; 0A5B ВВ

branch_0A5C:
    CALL sub_0818             ; 0A5C ПВ
    JMP loop_0A59             ; 0A5E БП

; Traced | reads $1A,$1D
sub_0A60:
    ADD A5                    ; 0A60 +А
    CALL lookup_0662          ; 0A61 ПВ
    ADD A2                    ; 0A63 +А
    ADDI $4C                  ; 0A64 +С
    CALL lookup_0662          ; 0A66 ПВ
    ADD.L A2                  ; 0A68 +МА
    ADDI $0A                  ; 0A69 +С
    BW1 branch_0AD6           ; 0A6B УП1
    ADDI $2A                  ; 0A6D +С
    CALL store_a5_04CE        ; 0A6F ПВ
    ADD.L A2                  ; 0A71 +МА
    DISPATCH $0A              ; 0A72 ПК
    .byte $7A, $7A            ; 0A74 unclassified
    .byte lo(call_0914_0AAC)  ; 0A76 dispatch offsets
    .byte $7A, $7A, $AC, $09, $14, $B5, $25, $33 ; 0A77 unclassified
    .byte $A5, $69, $2D, $8F, $B5, $20, $1C, $2C ; 0A7F unclassified
    .byte $8C, $03, $7C, $2F, $E4, $31, $03, $D0 ; 0A87 unclassified
    .byte $03, $7C, $31, $03, $DE, $2D, $A4, $92 ; 0A8F unclassified
    .byte $20, $03, $2D, $A4, $A5, $69, $2C, $E4 ; 0A97 unclassified
    .byte $08, $24, $13, $57, $3B, $08, $24, $03 ; 0A9F unclassified
    .byte $7C, $0D, $6A, $2F, $E4 ; 0AA7 unclassified

; Traced | reads $1B,$1D | writes $1B,$1D
call_0914_0AAC:
    CALL previous_program_byte ; 0AAC ПВ
    ADD.L A5                  ; 0AAE +МА
    ST.L A3                   ; 0AAF ↑МА
    ADD.L A3                  ; 0AB0 +МА
    ANDI $01                  ; 0AB1 ∧
    BW1 branch_0AB7           ; 0AB3 УП1
    CALL call_0914_0D6A       ; 0AB5 ПВ

branch_0AB7:
    CALL sub_037C             ; 0AB7 ПВ
    ADD.L A3                  ; 0AB9 +МА
    ANDI $02                  ; 0ABA ∧
    BW1 branch_0AC0           ; 0ABC УП1
    CALL call_0914_0787       ; 0ABE ПВ ?

branch_0AC0:
    CALL sub_037C             ; 0AC0 ПВ
    ADD.L A3                  ; 0AC2 +МА
    ANDI $04                  ; 0AC3 ∧
    BW1 branch_0AC9           ; 0AC5 УП1
    CALL call_0914_0787       ; 0AC7 ПВ

branch_0AC9:
    CALL sub_037C             ; 0AC9 ПВ
    ADDI $2F                  ; 0ACB +С
    ST A5                     ; 0ACD ↑А
    CALL sub_0824             ; 0ACE ПВ
    CALL sub_037C             ; 0AD0 ПВ
    CALL call_0914_0D6A       ; 0AD2 ПВ
    JMP branch_0AE4           ; 0AD4 БП

branch_0AD6:
    ADD.L A2                  ; 0AD6 +МА
    ADDI $06                  ; 0AD7 +С
    BW1 branch_0ADE           ; 0AD9 УП1
    CALL sub_0B0D             ; 0ADB ПВ
    RET                       ; 0ADD ВВ

branch_0ADE:
    ADDI $2A                  ; 0ADE +С ?
    CALL store_a5_04CE        ; 0AE0 ПВ ?
    CALL call_0914_1357       ; 0AE2 ПВ ?

branch_0AE4:
    ADDI $2B                  ; 0AE4 +С
    CALL store_a5_04CE        ; 0AE6 ПВ
    RET                       ; 0AE8 ВВ

; Traced | reads 5 addresses | writes 6463 addresses
sub_0AE9:
    ADD A0                    ; 0AE9 +А
    SUB A1                    ; 0AEA −А
    BW2 branch_0AEF           ; 0AEB УП2
    JMP branch_0AF3           ; 0AED БП

branch_0AEF:
    ADD BF                    ; 0AEF +В
    SUB A2                    ; 0AF0 −А
    BW2 branch_0AFF           ; 0AF1 УП2

branch_0AF3:
    ADD A1                    ; 0AF3 +А
    SUBK.ST 1                 ; 0AF4 −К↑
    BW2 branch_0AF9           ; 0AF5 УП2
    ADD A2                    ; 0AF7 +А
    SUBK.ST 1                 ; 0AF8 −К↑

branch_0AF9:
    ADD A2                    ; 0AF9 +А
    PAGE                      ; 0AFA УСМ
    ADD A5                    ; 0AFB +А
    ST [A1]                   ; 0AFC ↑(А)
    JMP sub_0AE9              ; 0AFD БП

branch_0AFF:
    RET                       ; 0AFF ВВ

.org $0B00

; Traced
call_0421_0B00:
    CALL sub_0421             ; 0B00 ПВ
    BW2 sub_0B07              ; 0B02 УП2
    CALL call_1318_0920       ; 0B04 ПВ
    RET                       ; 0B06 ВВ

; Traced | writes $2F
sub_0B07:
    ADDI $88                  ; 0B07 +С
    ST BF                     ; 0B09 ↑В
    CALL store_b5_1749        ; 0B0A ПВ
    RET                       ; 0B0C ВВ

; Traced | reads $1A
sub_0B0D:
    ADD.L A2                  ; 0B0D +МА
    ADDI $FA                  ; 0B0E +С
    DISPATCH $0B              ; 0B10 ПК
    .byte lo(call_0D6A_0B16), lo(call_0BC1_0BA0), lo(call_1357_0B19), lo(call_0914_0B3F) ; 0B12 dispatch offsets

; Traced
call_0D6A_0B16:
    CALL call_0914_0D6A       ; 0B16 ПВ
    RET                       ; 0B18 ВВ

; Traced | reads $1D,$33,$34 | writes $33,$34
call_1357_0B19:
    CALL call_0914_1357       ; 0B19 ПВ

loop_0B1B:
    ST [$34]                  ; 0B1B ↑Я
    CALL sub_037C             ; 0B1D ПВ
    CALL previous_program_byte ; 0B1F ПВ
    ADD A5                    ; 0B21 +А
    ST [$33]                  ; 0B22 ↑Я

loop_0B24:
    CALL call_0914_1357       ; 0B24 ПВ
    ADD [$33]                 ; 0B26 +Я
    SUBK.ST 1                 ; 0B28 −К↑
    ADD [$33]                 ; 0B29 +Я
    SUBK 1                    ; 0B2B −К
    BW2 loop_0B24             ; 0B2C УП2
    ADD [$34]                 ; 0B2E +Я
    SUBK 1                    ; 0B30 −К
    BW2 branch_0B36           ; 0B31 УП2
    ADDK 1                    ; 0B33 +К
    JMP loop_0B1B             ; 0B34 БП

branch_0B36:
    CALL sub_0BC1             ; 0B36 ПВ
    PAGE                      ; 0B38 УСМ
    PAGE                      ; 0B39 УСМ

loop_0B3A:
    ADDI $2B                  ; 0B3A +С
    CALL store_a5_04CE        ; 0B3C ПВ
    RET                       ; 0B3E ВВ

; Traced | reads $1A,$1D | writes $1A,$1D
call_0914_0B3F:
    CALL previous_program_byte ; 0B3F ПВ
    SUB.H A5                  ; 0B41 −СА
    ADDK 1                    ; 0B42 +К
    BW1 branch_0B92           ; 0B43 УП1

loop_0B45:
    CALL sub_0824             ; 0B45 ПВ
    CALL previous_program_byte ; 0B47 ПВ
    ADD A5                    ; 0B49 +А
    XORI $1D                  ; 0B4A ДС
    BNW1 branch_0B8C          ; 0B4C УП0
    CALL sub_0824             ; 0B4E ПВ ?
    ST.L A3                   ; 0B50 ↑МА ?

loop_0B51:
    CALL previous_program_byte ; 0B51 ПВ ?
    ADD A5                    ; 0B53 +А ?
    XORI $1C                  ; 0B54 ДС ?
    BW1 branch_0B5C           ; 0B56 УП1 ?
    ADD.L A3                  ; 0B58 +МА ?
    ADDK.ST 1                 ; 0B59 +К↑ ?
    JMP loop_0B51             ; 0B5A БП ?

branch_0B5C:
    CALL sub_17F3             ; 0B5C ПВ ?
    ADD.L A3                  ; 0B5E +МА ?
    SUBK 3                    ; 0B5F −К ?
    BW1 branch_0B80           ; 0B60 УП1 ?
    ADD.L A3                  ; 0B62 +МА ?
    SUBK 2                    ; 0B63 −К ?
    BW1 loop_0B74             ; 0B64 УП1 ?
    CALL sub_0BC2             ; 0B66 ПВ ?
    CALL previous_program_byte ; 0B68 ПВ ?
    ADD A5                    ; 0B6A +А ?
    XORI $32                  ; 0B6B ДС ?
    BNW1 branch_0B7A          ; 0B6D УП0 ?
    ADD A5                    ; 0B6F +А ?
    CALL lookup_0662          ; 0B70 ПВ ?
    JMP branch_0B86           ; 0B72 БП ?

loop_0B74:
    CALL call_0914_1357       ; 0B74 ПВ ?
    CALL call_0914_0D6A       ; 0B76 ПВ ?
    JMP branch_0B86           ; 0B78 БП ?

branch_0B7A:
    CALL next_program_position ; 0B7A ПВ ?
    CALL call_0914_0D6A       ; 0B7C ПВ ?
    JMP branch_0B86           ; 0B7E БП ?

branch_0B80:
    CALL next_program_position ; 0B80 ПВ ?
    CALL call_0914_0D6A       ; 0B82 ПВ ?
    JMP loop_0B74             ; 0B84 БП ?

branch_0B86:
    CALL previous_program_byte ; 0B86 ПВ ?
    CALL sub_0824             ; 0B88 ПВ ?
    CALL previous_program_byte ; 0B8A ПВ ?

branch_0B8C:
    ADD A5                    ; 0B8C +А
    ST A2                     ; 0B8D ↑А
    CALL sub_037C             ; 0B8E ПВ
    ADD A2                    ; 0B90 +А
    ST A5                     ; 0B91 ↑А

branch_0B92:
    ADD A5                    ; 0B92 +А
    XORI $1C                  ; 0B93 ДС
    BW1 branch_0B9E           ; 0B95 УП1
    ADD A5                    ; 0B97 +А
    XORI $16                  ; 0B98 ДС
    BNW1 loop_0B45            ; 0B9A УП0
    CALL sub_037C             ; 0B9C ПВ

branch_0B9E:
    JMP loop_0B3A             ; 0B9E БП

; Traced
call_0BC1_0BA0:
    CALL sub_0BC1             ; 0BA0 ПВ
    RET                       ; 0BA2 ВВ

; Traced | reads 6 addresses | writes $18,$19,$1A
sub_0BA3:
    ADD A1                    ; 0BA3 +А
    ADD B5                    ; 0BA4 +В
    ST A1                     ; 0BA5 ↑А
    BW2 branch_0BAA           ; 0BA6 УП2
    JMP branch_0BAC           ; 0BA8 БП

branch_0BAA:
    ADD A2                    ; 0BAA +А
    ADDK.ST 1                 ; 0BAB +К↑

branch_0BAC:
    ADD [$47]                 ; 0BAC +Я
    SUB A2                    ; 0BAE −А
    SUBK 1                    ; 0BAF −К
    BW2 branch_0BB9           ; 0BB0 УП2
    ADD [$46]                 ; 0BB2 +Я
    SUB A1                    ; 0BB4 −А
    BW2 branch_0BB9           ; 0BB5 УП2
    CALL sub_13DD             ; 0BB7 ПВ

branch_0BB9:
    ADD A0                    ; 0BB9 +А
    SUBK.ST 1                 ; 0BBA −К↑
    BW2 sub_0BA3              ; 0BBB УП2
    RET                       ; 0BBD ВВ

; Traced
sub_0BBE:
    SUBK 1                    ; 0BBE −К

; Traced
sub_0BBF:
    SUBK 1                    ; 0BBF −К

; Traced
sub_0BC0:
    SUBK 1                    ; 0BC0 −К

; Traced
sub_0BC1:
    SUBK 1                    ; 0BC1 −К

; Traced
sub_0BC2:
    SUBK 1                    ; 0BC2 −К

; Traced | reads $1F,$2D | writes $1F,$2D
sub_0BC3:
    ADD A7                    ; 0BC3 +А
    ST A7                     ; 0BC4 ↑А
    BW2 branch_0BC9           ; 0BC5 УП2
    ADD BD                    ; 0BC7 +В
    SUBK.ST 1                 ; 0BC8 −К↑

branch_0BC9:
    RET                       ; 0BC9 ВВ
    .byte $16, $DC            ; 0BCA unclassified

; Traced
call_123C_0BCC:
    CALL sub_123C             ; 0BCC ПВ
    CALL call_1C1D_1055       ; 0BCE ПВ
    CALL sub_122F             ; 0BD0 ПВ

; Traced | reads $19,$23 | writes $19,$23
sub_0BD2:
    ADD B3                    ; 0BD2 +В
    ANDI $3F                  ; 0BD3 ∧
    ST B3                     ; 0BD5 ↑В
    ADD B3                    ; 0BD6 +В
    SUBK 3                    ; 0BD7 −К
    BW2 branch_0BFE           ; 0BD8 УП2
    ADD A1                    ; 0BDA +А
    SUBK.ST 1                 ; 0BDB −К↑
    ADD B3                    ; 0BDC +В
    DISPATCH $0B              ; 0BDD ПК
    .byte lo(case_0BE2), lo(case_0BE5), lo(case_0BEA) ; 0BDF dispatch offsets

; Traced | reads $0F,$19 | writes $19
case_0BE2:
    ADD.H [A1]                ; 0BE2 +С(А)
    ST A1                     ; 0BE3 ↑А
    RET                       ; 0BE4 ВВ

; Traced | reads $0F,$19 | writes $19
case_0BE5:
    ADD [A1]                  ; 0BE5 +(А)
    ST A1                     ; 0BE6 ↑А
    CALL sub_1709             ; 0BE7 ПВ
    RET                       ; 0BE9 ВВ

; Traced | reads 5 addresses | writes $06,$07,$19
case_0BEA:
    ADD.H [A1]                ; 0BEA +С(А)
    ST [$07]                  ; 0BEB ↑Я
    ADD.L [A1]                ; 0BED +М(А)
    ST [$06]                  ; 0BEE ↑Я
    ADD A1                    ; 0BF0 +А
    SUBK.ST 1                 ; 0BF1 −К↑
    ADD.H [A1]                ; 0BF2 +С(А)
    ST.L A1                   ; 0BF3 ↑МА
    ADD [$06]                 ; 0BF4 +Я
    ST.H A1                   ; 0BF6 ↑СА
    CALL sub_1709             ; 0BF7 ПВ
    CALL sub_1F00             ; 0BF9 ПВ
    ADD B5                    ; 0BFB +В
    ST A1                     ; 0BFC ↑А
    RET                       ; 0BFD ВВ

branch_0BFE:
    CALL sub_13DB             ; 0BFE ПВ ?

.org $0C00

; Traced | writes $1F,$52,$53
sub_0C00:
    ADDK 1                    ; 0C00 +К
    ST [$53]                  ; 0C01 ↑Я
    ADDK 1                    ; 0C03 +К
    ST A7                     ; 0C04 ↑А
    SUBK 1                    ; 0C05 −К
    ST [$52]                  ; 0C06 ↑Я
    CALL sub_076E             ; 0C08 ПВ
    CALL sub_1AD4             ; 0C0A ПВ

; Traced | reads 6 addresses | writes $1D
sub_0C0C:
    ADD [$60]                 ; 0C0C +Я
    ST A5                     ; 0C0E ↑А
    ADD [$7E]                 ; 0C0F +Я
    SUB A5                    ; 0C11 −А
    SUBK 1                    ; 0C12 −К
    BW2 branch_0C39           ; 0C13 УП2
    CALL store_a2_0297        ; 0C15 ПВ
    CALL sub_0A0A             ; 0C17 ПВ
    CALL sub_044B             ; 0C19 ПВ
    CALL sub_0A11             ; 0C1B ПВ

loop_0C1D:
    ADD.H A5                  ; 0C1D +СА
    ANDI $0E                  ; 0C1E ∧
    BW1 branch_0C56           ; 0C20 УП1
    ADD [$53]                 ; 0C22 +Я
    SUB A1                    ; 0C24 −А
    SUBK 1                    ; 0C25 −К
    BW2 branch_0C2A           ; 0C26 УП2
    JMP sub_0C0C              ; 0C28 БП ?

branch_0C2A:
    CALL sub_0E03             ; 0C2A ПВ
    CALL emit_character       ; 0C2C ПВ

loop_0C2E:
    SUB B5                    ; 0C2E −В
    BW2 sub_0C0C              ; 0C2F УП2
    CALL sub_0A0A             ; 0C31 ПВ
    CALL sub_0447             ; 0C33 ПВ
    CALL sub_0A11             ; 0C35 ПВ
    JMP loop_0C1D             ; 0C37 БП

branch_0C39:
    ST [$6B]                  ; 0C39 ↑Я ?
    SUBK 1                    ; 0C3B −К ?
    ST A7                     ; 0C3C ↑А ?
    ADDK 1                    ; 0C3D +К ?
    ST BD                     ; 0C3E ↑В ?
    ADDK 1                    ; 0C3F +К ?
    ST B3                     ; 0C40 ↑В ?
    ADD [$53]                 ; 0C41 +Я ?
    ST A2                     ; 0C43 ↑А ?
    BANK                      ; 0C44 УСП ?
    CALL store_a0_300B        ; 0C45 ПВ ?
    CALL sub_06C6             ; 0C47 ПВ ?
    SUBK 1                    ; 0C49 −К ?
    ST A1                     ; 0C4A ↑А ?
    CALL sub_0A05             ; 0C4B ПВ ?
    ADD A5                    ; 0C4D +А ?
    XORI $3F                  ; 0C4E ДС ?
    BW1 branch_0C53           ; 0C50 УП1 ?
    RET                       ; 0C52 ВВ ?

branch_0C53:
    CALL call_17E3_0762       ; 0C53 ПВ ?
    RET                       ; 0C55 ВВ ?

branch_0C56:
    SUB A5                    ; 0C56 −А
    BW2 branch_0CD5           ; 0C57 УП2
    ADD.H A5                  ; 0C59 +СА
    ANDI $01                  ; 0C5A ∧
    BW1 branch_0C71           ; 0C5C УП1
    ADD.L A5                  ; 0C5E +МА
    SUBK 1                    ; 0C5F −К
    DISPATCH $0C              ; 0C60 ПК
    .byte lo(call_00F4_0CE6), lo(case_0CA4) ; 0C62 dispatch offsets
    .byte $0C, $2E, $0C, $0C, $0C ; 0C64 unclassified
    .byte lo(call_0A54_0C9E)  ; 0C69 dispatch offsets
    .byte $0C                 ; 0C6A unclassified
    .byte lo(case_0CB6)       ; 0C6B dispatch offsets
    .byte $0C, $0C, $0C, $0C  ; 0C6C unclassified
    .byte lo(call_0A54_0CEA)  ; 0C70 dispatch offsets

branch_0C71:
    ADD A5                    ; 0C71 +А
    ADDI $F8                  ; 0C72 +С
    DISPATCH $0C              ; 0C74 ПК
    .byte lo(call_0A2C_0C7C), lo(call_0A18_0C80), lo(case_0C84), lo(case_0C8B), lo(case_0C92) ; 0C76 dispatch offsets
    .byte $97                 ; 0C7B unclassified

; Traced | reads $19,$1D,$25,$53
call_0A2C_0C7C:
    CALL sub_0A2C             ; 0C7C ПВ
    JMP loop_0C2E             ; 0C7E БП

; Traced | reads $19,$1D,$25,$53
call_0A18_0C80:
    CALL sub_0A18             ; 0C80 ПВ
    JMP loop_0C2E             ; 0C82 БП

; Traced | reads 5 addresses | writes $20
case_0C84:
    ADD [$45]                 ; 0C84 +Я
    ST B0                     ; 0C86 ↑В
    CALL sub_0A40             ; 0C87 ПВ
    JMP loop_0C2E             ; 0C89 БП

; Traced | reads 5 addresses | writes $20
case_0C8B:
    ADD [$45]                 ; 0C8B +Я
    ST B0                     ; 0C8D ↑В

loop_0C8E:
    CALL sub_0A4A             ; 0C8E ПВ
    JMP loop_0C2E             ; 0C90 БП

; Traced | reads $19,$1D,$25,$53 | writes $20
case_0C92:
    SUBK 1                    ; 0C92 −К
    SUB A1                    ; 0C93 −А
    ST B0                     ; 0C94 ↑В
    JMP loop_0C8E             ; 0C95 БП
    .byte $24, $45, $68, $44, $C0, $2F, $8E ; 0C97 unclassified

; Traced
call_0A54_0C9E:
    CALL sub_0A54             ; 0C9E ПВ
    CALL sub_1ACA             ; 0CA0 ПВ
    CALL sub_01CC             ; 0CA2 ПВ

; Traced | reads 6 addresses | writes $19,$24,$52
case_0CA4:
    ADD B2                    ; 0CA4 +В
    ADDK 1                    ; 0CA5 +К
    SUBK 1                    ; 0CA6 −К
    BW2 loop_0C2E             ; 0CA7 УП2
    CALL sub_1A8D             ; 0CA9 ПВ
    CALL call_053B_17E3       ; 0CAB ПВ
    ADD B4                    ; 0CAD +В
    SUBK.ST 1                 ; 0CAE −К↑
    ADD B2                    ; 0CAF +В
    ST [$52]                  ; 0CB0 ↑Я
    ADD B2                    ; 0CB2 +В
    ST A1                     ; 0CB3 ↑А
    JMP loop_0C2E             ; 0CB4 БП

; Traced | reads 6 addresses | writes $19,$21,$22
case_0CB6:
    ADD B2                    ; 0CB6 +В
    SUB A1                    ; 0CB7 −А
    BW2 loop_0C2E             ; 0CB8 УП2
    CALL sub_18FB             ; 0CBA ПВ

loop_0CBC:
    SUB B1                    ; 0CBC −В
    BW2 branch_0CCF           ; 0CBD УП2
    ADD A1                    ; 0CBF +А
    SUBK.ST 1                 ; 0CC0 −К↑
    CALL sub_0A05             ; 0CC1 ПВ
    ADD A1                    ; 0CC3 +А
    ADDK.ST 1                 ; 0CC4 +К↑
    CALL sub_0A00             ; 0CC5 ПВ
    CALL emit_character       ; 0CC7 ПВ
    ADD A1                    ; 0CC9 +А
    SUBK.ST 1                 ; 0CCA −К↑
    ADD B1                    ; 0CCB +В
    SUBK.ST 1                 ; 0CCC −К↑
    JMP loop_0CBC             ; 0CCD БП

branch_0CCF:
    CALL sub_0A4A             ; 0CCF ПВ
    ADD B2                    ; 0CD1 +В
    ADDK.ST 1                 ; 0CD2 +К↑
    JMP loop_0C2E             ; 0CD3 БП

branch_0CD5:
    CALL sub_0D00             ; 0CD5 ПВ
    JMP loop_0C2E             ; 0CD7 БП

; Static candidate
call_1AD4_0CD9:
    CALL sub_1AD4             ; 0CD9 ПВ ?
    ADD A1                    ; 0CDB +А ?
    SUB B2                    ; 0CDC −В ?
    ST B0                     ; 0CDD ↑В ?
    ADDK 1                    ; 0CDE +К ?
    ST A7                     ; 0CDF ↑А ?
    CALL call_053B_17E3       ; 0CE0 ПВ ?
    CALL sub_0A4A             ; 0CE2 ПВ ?
    JMP sub_0C0C              ; 0CE4 БП ?

; Traced
call_00F4_0CE6:
    CALL call_1ACA_00F4       ; 0CE6 ПВ
    CALL sub_01CC             ; 0CE8 ПВ

; Traced | reads $22 | writes $19,$1D
call_0A54_0CEA:
    CALL sub_0A54             ; 0CEA ПВ
    ADDI $1F                  ; 0CEC +С
    ST A5                     ; 0CEE ↑А
    ADD B2                    ; 0CEF +В
    ST A1                     ; 0CF0 ↑А
    CALL sub_0A00             ; 0CF1 ПВ
    CALL sub_1ACA             ; 0CF3 ПВ
    RET                       ; 0CF5 ВВ

; Traced | reads $1F,$22 | writes $2F
sub_0CF6:
    ADD A7                    ; 0CF6 +А
    SUB B2                    ; 0CF7 −В
    SUBK 1                    ; 0CF8 −К
    BW2 branch_0CFC           ; 0CF9 УП2
    SUBK 1                    ; 0CFB −К

branch_0CFC:
    ST BF                     ; 0CFC ↑В
    RET                       ; 0CFD ВВ
    .byte $00, $00            ; 0CFE unclassified

.org $0D00

; Traced | reads $19,$21,$22 | writes 5 addresses
sub_0D00:
    ADD B2                    ; 0D00 +В
    SUB A1                    ; 0D01 −А
    BW2 branch_0D2E           ; 0D02 УП2
    CALL sub_0781             ; 0D04 ПВ
    CALL sub_0A40             ; 0D06 ПВ
    ADD A1                    ; 0D08 +А
    ADDK.ST 1                 ; 0D09 +К↑

loop_0D0A:
    SUB B1                    ; 0D0A −В
    BW2 branch_0D1F           ; 0D0B УП2
    CALL sub_0A05             ; 0D0D ПВ
    ADD A1                    ; 0D0F +А
    SUBK.ST 1                 ; 0D10 −К↑
    CALL sub_0A00             ; 0D11 ПВ
    CALL emit_character       ; 0D13 ПВ
    ADD A1                    ; 0D15 +А
    ADDK.ST 2                 ; 0D16 +К↑
    ADDK 2                    ; 0D17 +К
    ST B5                     ; 0D18 ↑В
    CALL sub_1264             ; 0D19 ПВ
    ADD B1                    ; 0D1B +В
    SUBK.ST 1                 ; 0D1C −К↑
    JMP loop_0D0A             ; 0D1D БП

branch_0D1F:
    ADD A1                    ; 0D1F +А
    SUBK.ST 1                 ; 0D20 −К↑
    ADDI $20                  ; 0D21 +С
    ST A5                     ; 0D23 ↑А
    CALL sub_0A00             ; 0D24 ПВ
    CALL emit_character       ; 0D26 ПВ
    ADDK 1                    ; 0D28 +К
    ST B5                     ; 0D29 ↑В
    CALL sub_1264             ; 0D2A ПВ
    ADD B2                    ; 0D2C +В
    SUBK.ST 1                 ; 0D2D −К↑

branch_0D2E:
    RET                       ; 0D2E ВВ

; Traced | reads $3C,$3D,$58,$59 | writes $2E,$2F,$58,$59
sub_0D2F:
    ADD [$3C]                 ; 0D2F +Я
    ST [$58]                  ; 0D31 ↑Я
    ADD [$3D]                 ; 0D33 +Я
    ST [$59]                  ; 0D35 ↑Я

loop_0D37:
    ADD [$58]                 ; 0D37 +Я
    SUBK.ST 1                 ; 0D39 −К↑
    BW2 branch_0D42           ; 0D3A УП2
    ADD [$59]                 ; 0D3C +Я
    SUBK.ST 1                 ; 0D3E −К↑
    BW2 branch_0D4A           ; 0D3F УП2
    RET                       ; 0D41 ВВ

branch_0D42:
    ADDI $16                  ; 0D42 +С
    ST BF                     ; 0D44 ↑В
    ST BE                     ; 0D45 ↑В
    CALL store_a0_1A50        ; 0D46 ПВ
    JMP loop_0D37             ; 0D48 БП

branch_0D4A:
    ADDI $0A                  ; 0D4A +С
    ST [$58]                  ; 0D4C ↑Я
    JMP loop_0D37             ; 0D4E БП

; Traced | reads $1A,$1D | writes $1A
sub_0D50:
    ADD A2                    ; 0D50 +А
    ADDI $2A                  ; 0D51 +С
    CALL lookup_0662          ; 0D53 ПВ
    CALL previous_program_byte ; 0D55 ПВ
    ADD A5                    ; 0D57 +А
    ST A2                     ; 0D58 ↑А
    ADD.H A5                  ; 0D59 +СА
    XORI $06                  ; 0D5A ДС
    BW1 branch_0D61           ; 0D5C УП1
    CALL call_1321_1C73       ; 0D5E ПВ
    RET                       ; 0D60 ВВ

branch_0D61:
    CALL sub_0381             ; 0D61 ПВ
    RET                       ; 0D63 ВВ

loop_0D64:
    ADD [$11]                 ; 0D64 +Я ?
    CALL sub_136A             ; 0D66 ПВ ?
    JMP branch_0D7E           ; 0D68 БП ?

; Traced | reads 5 addresses | writes $19,$33
call_0914_0D6A:
    CALL previous_program_byte ; 0D6A ПВ
    ADD A1                    ; 0D6C +А
    ST [$33]                  ; 0D6D ↑Я
    ADD A5                    ; 0D6F +А
    ST A1                     ; 0D70 ↑А
    CALL store_11_1318        ; 0D71 ПВ
    ADD [$33]                 ; 0D73 +Я
    ST A1                     ; 0D75 ↑А
    ADD [$11]                 ; 0D76 +Я
    SUBK 1                    ; 0D78 −К
    BW2 loop_0D64             ; 0D79 УП2
    SUB.H A2                  ; 0D7B −СА
    BW1 branch_0D80           ; 0D7C УП1

branch_0D7E:
    CALL sub_1369             ; 0D7E ПВ

branch_0D80:
    ADD.L A2                  ; 0D80 +МА
    CALL sub_136A             ; 0D81 ПВ
    RET                       ; 0D83 ВВ

; Traced | reads $29,$3B,$5B,$5C | writes $18,$19,$1A,$2F
sub_0D84:
    ADD B9                    ; 0D84 +В
    ST A0                     ; 0D85 ↑А
    ADD [$3B]                 ; 0D86 +Я
    ST BF                     ; 0D88 ↑В
    ADD [$5C]                 ; 0D89 +Я
    ST A2                     ; 0D8B ↑А
    ADD [$5B]                 ; 0D8C +Я
    ST A1                     ; 0D8E ↑А
    CALL store_a5_0670        ; 0D8F ПВ
    ADDI $F0                  ; 0D91 +С
    ST A0                     ; 0D93 ↑А
    ST BF                     ; 0D94 ↑В
    ST A1                     ; 0D95 ↑А
    ADDK 1                    ; 0D96 +К
    ST A2                     ; 0D97 ↑А
    CALL store_a5_0670        ; 0D98 ПВ
    RET                       ; 0D9A ВВ

; Traced | reads 6 addresses | writes $1B,$1C,$1D
sub_0D9B:
    ADD [$58]                 ; 0D9B +Я
    ST A4                     ; 0D9D ↑А
    ADD [$59]                 ; 0D9E +Я
    ST A5                     ; 0DA0 ↑А
    ADD [line_low]            ; 0DA1 +Я
    SUB A4                    ; 0DA3 −А
    SUBK 1                    ; 0DA4 −К
    BW2 branch_0DAE           ; 0DA5 УП2
    ADD [line_high]           ; 0DA7 +Я
    SUB A5                    ; 0DA9 −А
    SUBK 1                    ; 0DAA −К
    BW2 branch_0DAE           ; 0DAB УП2
    ADDK 1                    ; 0DAD +К

branch_0DAE:
    ST.L A3                   ; 0DAE ↑МА
    RET                       ; 0DAF ВВ

; Traced | reads $1B
call_0E1B_0DB0:
    CALL save_program_position ; 0DB0 ПВ
    CALL increment_line_number ; 0DB2 ПВ
    CALL sub_0D9B             ; 0DB4 ПВ
    SUB.L A3                  ; 0DB6 −МА
    BW2 call_1395_0DBA        ; 0DB7 УП2
    RET                       ; 0DB9 ВВ

; Traced | reads $3A
call_1395_0DBA:
    CALL sub_1395             ; 0DBA ПВ
    ADD [$3A]                 ; 0DBC +Я
    SUBK 1                    ; 0DBE −К
    BW2 branch_0DFD           ; 0DBF УП2
    JMP call_0E1B_0DB0        ; 0DC1 БП

; Traced
call_0914_0DC3:
    CALL previous_program_byte ; 0DC3 ПВ

; Traced | reads $1D,$1F,$2D | writes $1F,$2D
sub_0DC5:
    ADD A7                    ; 0DC5 +А
    SUB A5                    ; 0DC6 −А
    ST A7                     ; 0DC7 ↑А
    BW2 branch_0DCC           ; 0DC8 УП2
    ADD BD                    ; 0DCA +В
    SUBK.ST 1                 ; 0DCB −К↑

branch_0DCC:
    RET                       ; 0DCC ВВ

; Traced | reads $19,$1D
call_0914_0DCD:
    CALL previous_program_byte ; 0DCD ПВ
    ADD.H A5                  ; 0DCF +СА
    XORI $06                  ; 0DD0 ДС
    BNW1 branch_0DD9          ; 0DD2 УП0
    CALL sub_0767             ; 0DD4 ПВ
    ADD A1                    ; 0DD6 +А
    JMP store_b4_0DDA         ; 0DD7 БП

branch_0DD9:
    ADD A5                    ; 0DD9 +А

; Traced | reads 8 addresses | writes $1A,$23,$24,$25
store_b4_0DDA:
    ST B4                     ; 0DDA ↑В
    SUBK 1                    ; 0DDB −К
    ADD [$3F]                 ; 0DDC +Я
    SUB B4                    ; 0DDE −В
    BW2 branch_0DE3           ; 0DDF УП2
    CALL sub_13DF             ; 0DE1 ПВ ?

branch_0DE3:
    ADD B9                    ; 0DE3 +В
    ST A2                     ; 0DE4 ↑А
    ADD [$3B]                 ; 0DE5 +Я
    ST B3                     ; 0DE7 ↑В
    ADD [$49]                 ; 0DE8 +Я
    SUBK 1                    ; 0DEA −К
    ST B5                     ; 0DEB ↑В

loop_0DEC:
    ADD A2                    ; 0DEC +А
    SUB B4                    ; 0DED −В
    ST A2                     ; 0DEE ↑А
    BW2 branch_0DF3           ; 0DEF УП2
    ADD B3                    ; 0DF1 +В
    SUBK.ST 1                 ; 0DF2 −К↑

branch_0DF3:
    ADD B5                    ; 0DF3 +В
    SUBK.ST 1                 ; 0DF4 −К↑
    BW2 loop_0DEC             ; 0DF5 УП2
    CALL sub_04F3             ; 0DF7 ПВ
    ADD [$49]                 ; 0DF9 +Я
    ST B5                     ; 0DFB ↑В
    RET                       ; 0DFC ВВ

branch_0DFD:
    CALL call_0FE0_06CB       ; 0DFD ПВ ?
    .byte $00                 ; 0DFF unclassified

.org $0E00

; Traced | writes $1D
sub_0E00:
    ADDI $30                  ; 0E00 +С
    ST A5                     ; 0E02 ↑А

; Traced | reads $19,$1F,$22 | writes $19
sub_0E03:
    SUB A7                    ; 0E03 −А
    BW2 branch_0E14           ; 0E04 УП2
    CALL sub_0A00             ; 0E06 ПВ
    ADD B2                    ; 0E08 +В
    SUB A1                    ; 0E09 −А
    BW2 sub_0E0F              ; 0E0A УП2
    ADD A1                    ; 0E0C +А
    SUBK.ST 1                 ; 0E0D −К↑
    RET                       ; 0E0E ВВ

; Traced | reads $19 | writes $19,$22
sub_0E0F:
    ADD A1                    ; 0E0F +А
    SUBK.ST 1                 ; 0E10 −К↑
    ADD A1                    ; 0E11 +А
    ST B2                     ; 0E12 ↑В
    RET                       ; 0E13 ВВ

branch_0E14:
    CALL sub_0A11             ; 0E14 ПВ
    CALL emit_character       ; 0E16 ПВ
    CALL sub_0A0A             ; 0E18 ПВ
    RET                       ; 0E1A ВВ

; observed · Save A7 and BD at $35 and $36
; Traced | reads $1F,$2D | writes $35,$36
save_program_position:
    ADD cursor_offset         ; 0E1B +А
    ST [position_low]         ; 0E1C ↑Я
    ADD cursor_page           ; 0E1E +В
    ST [position_page]        ; 0E1F ↑Я

; Traced | reads $1D
call_0914_0E21:
    CALL previous_program_byte ; 0E21 ПВ
    ADD.H A5                  ; 0E23 +СА
    DISPATCH $0E              ; 0E24 ПК
    .byte lo(case_0E36), lo(case_0E85), lo(case_0EA8), lo(call_12E3_0EB3), lo(case_0ECC), lo(case_0EF2), lo(call_0914_0E21), lo(call_0914_0E21) ; 0E26 dispatch offsets
    .byte lo(call_0914_0E21), lo(call_0914_0E21), lo(save_line_position), lo(save_line_position), lo(call_0914_0E21), lo(call_0914_0E21), lo(call_0914_0E21), lo(call_0914_0E21) ; 0E2E dispatch offsets

; Traced | reads $1D
case_0E36:
    ADD.L A5                  ; 0E36 +МА
    ADDK 4                    ; 0E37 +К
    BW1 call_0914_0E21        ; 0E38 УП1
    ADD.L A5                  ; 0E3A +МА
    DISPATCH $0E              ; 0E3B ПК
    .byte $51, $4D            ; 0E3D unclassified
    .byte lo(call_0914_0E62)  ; 0E3F dispatch offsets
    .byte $51, $4D, $62       ; 0E40 unclassified
    .byte lo(call_0BC2_0EEA), lo(call_0BC1_0EC7), lo(call_12D8_0EC2), lo(call_1287_0E49), lo(call_0BC2_0EEA), lo(call_0BC2_0EEA) ; 0E43 dispatch offsets

; Traced
call_1287_0E49:
    CALL call_0914_1287       ; 0E49 ПВ
    JMP save_line_position    ; 0E4B БП
    .byte $12, $BF, $2F, $F7, $09, $14, $B5, $20 ; 0E4D unclassified
    .byte $1F, $2C, $5C, $0D, $C3, $09, $14, $12 ; 0E55 unclassified
    .byte $EB, $2C, $EA, $2F, $E6 ; 0E5D unclassified

; Traced | reads $1D
call_0914_0E62:
    CALL previous_program_byte ; 0E62 ПВ
    ADD A5                    ; 0E64 +А
    ANDI $04                  ; 0E65 ∧
    BW1 branch_0E6B           ; 0E67 УП1
    CALL sub_0BC2             ; 0E69 ПВ

branch_0E6B:
    ADD A5                    ; 0E6B +А
    ANDI $02                  ; 0E6C ∧
    BW1 branch_0E72           ; 0E6E УП1
    CALL sub_0BC2             ; 0E70 ПВ ?

branch_0E72:
    ADD A5                    ; 0E72 +А
    ANDI $01                  ; 0E73 ∧
    BW1 call_0BC1_0EE6        ; 0E75 УП1
    JMP call_0BC0_0EE2        ; 0E77 БП

loop_0E79:
    CALL sub_0BBF             ; 0E79 ПВ
    JMP call_0914_0E21        ; 0E7B БП

loop_0E7D:
    CALL call_0914_0DC3       ; 0E7D ПВ
    JMP call_0914_0E21        ; 0E7F БП

; Traced
call_0BC2_0E81:
    CALL sub_0BC2             ; 0E81 ПВ
    JMP call_0914_0E21        ; 0E83 БП

; Traced | reads $1D
case_0E85:
    ADD.L A5                  ; 0E85 +МА
    ADDK 1                    ; 0E86 +К
    BW1 loop_0E7D             ; 0E87 УП1
    ADD.L A5                  ; 0E89 +МА
    ADDI $0C                  ; 0E8A +С
    BW1 call_0914_0E21        ; 0E8C УП1
    ADD.L A5                  ; 0E8E +МА
    DISPATCH $0E              ; 0E8F ПК
    .byte lo(call_0BC0_0EE2), lo(call_0914_0E21), lo(save_line_position), lo(call_0914_0E95) ; 0E91 dispatch offsets

; Traced | reads $1D
call_0914_0E95:
    CALL previous_program_byte ; 0E95 ПВ
    CALL sub_12EB             ; 0E97 ПВ
    BW1 call_0BC2_0EEA        ; 0E99 УП1
    ADD A5                    ; 0E9B +А
    XORI $2A                  ; 0E9C ДС
    BW1 call_0BC2_0EEA        ; 0E9E УП1
    CALL sub_12E7             ; 0EA0 ПВ
    BNW1 save_line_position   ; 0EA2 УП0
    CALL sub_0BBF             ; 0EA4 ПВ
    JMP save_line_position    ; 0EA6 БП

; Traced | reads $1D | writes $1D
case_0EA8:
    ADD.L A5                  ; 0EA8 +МА
    ADDK.ST 4                 ; 0EA9 +К↑
    BNW1 call_0914_0E21       ; 0EAA УП0
    ADD.L A5                  ; 0EAC +МА
    DISPATCH $0E              ; 0EAD ПК
    .byte lo(call_0BC2_0EBD), lo(call_0BC2_0EEA), lo(call_0914_0E95), lo(call_0BC2_0E81) ; 0EAF dispatch offsets

; Traced
call_12E3_0EB3:
    CALL sub_12E3             ; 0EB3 ПВ
    BW1 loop_0E7D             ; 0EB5 УП1
    CALL sub_12E7             ; 0EB7 ПВ
    BW1 loop_0E79             ; 0EB9 УП1
    JMP call_0914_0E21        ; 0EBB БП

; Traced
call_0BC2_0EBD:
    CALL sub_0BC2             ; 0EBD ПВ
    ADDK 3                    ; 0EBF +К
    JMP save_line_position    ; 0EC0 БП

; Traced
call_12D8_0EC2:
    CALL call_0BC2_12D8       ; 0EC2 ПВ
    ADDK 1                    ; 0EC4 +К
    JMP save_line_position    ; 0EC5 БП

; Traced
call_0BC1_0EC7:
    CALL sub_0BC1             ; 0EC7 ПВ
    ADDK 2                    ; 0EC9 +К
    JMP save_line_position    ; 0ECA БП

; Traced | reads $1D
case_0ECC:
    ADD.L A5                  ; 0ECC +МА
    DISPATCH $0E              ; 0ECD ПК
    .byte lo(call_0914_0EDA), lo(call_0BC1_0EE6), lo(call_0BBE_0EEE), lo(call_0BBE_0EEE) ; 0ECF dispatch offsets
    .byte $EA                 ; 0ED3 unclassified
    .byte lo(call_0BC0_0EE2)  ; 0ED4 dispatch offsets
    .byte $E6                 ; 0ED5 unclassified
    .byte lo(save_line_position), lo(save_line_position) ; 0ED6 dispatch offsets
    .byte $E6, $DA            ; 0ED8 unclassified

; Traced
call_0914_0EDA:
    CALL previous_program_byte ; 0EDA ПВ
    CALL sub_12E7             ; 0EDC ПВ
    BNW1 call_0BC0_0EE2       ; 0EDE УП0
    CALL sub_0BC0             ; 0EE0 ПВ ?

; Traced
call_0BC0_0EE2:
    CALL sub_0BC0             ; 0EE2 ПВ
    JMP save_line_position    ; 0EE4 БП

; Traced
call_0BC1_0EE6:
    CALL sub_0BC1             ; 0EE6 ПВ
    JMP save_line_position    ; 0EE8 БП

; Traced
call_0BC2_0EEA:
    CALL sub_0BC2             ; 0EEA ПВ
    JMP save_line_position    ; 0EEC БП

; Traced
call_0BBE_0EEE:
    CALL sub_0BBE             ; 0EEE ПВ
    JMP save_line_position    ; 0EF0 БП

; Traced
case_0EF2:
    ADDK 4                    ; 0EF2 +К
    JMP save_line_position    ; 0EF3 БП
    .byte $8D, $58            ; 0EF5 unclassified

; observed · Save A7 and BD at $37 and $38
; Traced | reads $1F,$2D | writes $37,$38,$3A
save_line_position:
    ST [$3A]                  ; 0EF7 ↑Я
    ADD A7                    ; 0EF9 +А
    ST [$37]                  ; 0EFA ↑Я
    ADD BD                    ; 0EFC +В
    ST [$38]                  ; 0EFD ↑Я
    RET                       ; 0EFF ВВ

.org $0F00

loop_0F00:
    SUB.L A3                  ; 0F00 −МА
    BNW1 branch_0F0E          ; 0F01 УП0

; Traced | reads $1B,$1C,$1D | writes 5 addresses
sub_0F03:
    ADDI $10                  ; 0F03 +С
    ST A0                     ; 0F05 ↑А
    ADDK 1                    ; 0F06 +К
    ST [position_low]         ; 0F07 ↑Я
    ST.L A3                   ; 0F09 ↑МА
    ADD A4                    ; 0F0A +А
    ST [$34]                  ; 0F0B ↑Я
    ST A4                     ; 0F0D ↑А

branch_0F0E:
    ORI $06                   ; 0F0E ∨
    ADD.L A5                  ; 0F10 +МА
    BW1 branch_0F91           ; 0F11 УП1
    ADD.L A3                  ; 0F13 +МА
    DISPATCH $0F              ; 0F14 ПК
    .byte lo(store_b3_0F1D), lo(case_0F2E), lo(case_0F39), lo(case_0F3C), lo(case_0F82), lo(case_0F87) ; 0F16 dispatch offsets
    .byte $FC                 ; 0F1C unclassified

; Traced | reads 9 addresses | writes 7 addresses
store_b3_0F1D:
    ST B3                     ; 0F1D ↑В
    SUB.L A5                  ; 0F1E −МА
    BNW1 branch_0F28          ; 0F1F УП0
    SUBK 1                    ; 0F21 −К
    ST [$33]                  ; 0F22 ↑Я

loop_0F24:
    ADDK 1                    ; 0F24 +К

loop_0F25:
    ST.L A3                   ; 0F25 ↑МА
    JMP loop_0F51             ; 0F26 БП

branch_0F28:
    ST [$33]                  ; 0F28 ↑Я
    ADDK 2                    ; 0F2A +К

loop_0F2B:
    ST.L A3                   ; 0F2B ↑МА
    JMP case_0F3C             ; 0F2C БП

; Traced | reads 9 addresses | writes 7 addresses
case_0F2E:
    SUB.L A5                  ; 0F2E −МА
    BW1 branch_0F34           ; 0F2F УП1
    ADDK 3                    ; 0F31 +К
    JMP loop_0F2B             ; 0F32 БП

branch_0F34:
    ADD [$33]                 ; 0F34 +Я
    SUBK.ST 1                 ; 0F36 −К↑
    JMP loop_0F51             ; 0F37 БП

; Traced | reads $33 | writes $33
case_0F39:
    ADD [$33]                 ; 0F39 +Я
    ADDK.ST 1                 ; 0F3B +К↑

; Traced | reads 9 addresses | writes 12 addresses
case_0F3C:
    PAGE                      ; 0F3C УСМ
    ADD [position_low]        ; 0F3D +Я
    XORI $01                  ; 0F3F ДС
    ST [position_low]         ; 0F41 ↑Я
    BNW1 branch_0F4F          ; 0F43 УП0
    ADD A0                    ; 0F45 +А
    SUBK.ST 1                 ; 0F46 −К↑
    ADD A0                    ; 0F47 +А
    XORI $09                  ; 0F48 ДС
    BW1 branch_0FFC           ; 0F4A УП1
    ADD.L A5                  ; 0F4C +МА
    ST.H [A0]                 ; 0F4D ↑С(А)
    SUB.L A5                  ; 0F4E −МА

branch_0F4F:
    ADD.L A5                  ; 0F4F +МА
    ST.L [A0]                 ; 0F50 ↑М(А)

loop_0F51:
    SUB BE                    ; 0F51 −В
    BW2 loop_0F69             ; 0F52 УП2
    CALL previous_program_byte ; 0F54 ПВ
    ADD BE                    ; 0F56 +В
    SUBK.ST 1                 ; 0F57 −К↑
    ADD.H A5                  ; 0F58 +СА
    XORI $02                  ; 0F59 ДС
    BW1 loop_0F00             ; 0F5B УП1
    ADD.L A3                  ; 0F5D +МА
    XORI $04                  ; 0F5E ДС
    BNW1 branch_0FD5          ; 0F60 УП0
    ADD A5                    ; 0F62 +А
    XORI $14                  ; 0F63 ДС
    BW1 loop_0F51             ; 0F65 УП1
    JMP branch_0FA9           ; 0F67 БП

loop_0F69:
    PAGE                      ; 0F69 УСМ
    ADD A0                    ; 0F6A +А
    SUBK 1                    ; 0F6B −К
    ADD [position_low]        ; 0F6C +Я
    BNW1 branch_0FAF          ; 0F6E УП0
    ADD A0                    ; 0F70 +А
    SUBK.ST 1                 ; 0F71 −К↑

loop_0F72:
    PAGE                      ; 0F72 УСМ
    ST [A0]                   ; 0F73 ↑(А)
    ADDI $40                  ; 0F74 +С

loop_0F76:
    ST B3                     ; 0F76 ↑В
    CALL sub_17CC             ; 0F77 ПВ
    ADD [$34]                 ; 0F79 +Я
    ST A4                     ; 0F7B ↑А
    ST.L A3                   ; 0F7C ↑МА
    RET                       ; 0F7D ВВ

loop_0F7E:
    CALL begin_long_clear     ; 0F7E ПВ ?
    JMP loop_0F72             ; 0F80 БП ?

; Traced | reads 9 addresses | writes 6 addresses
case_0F82:
    ADD.L A5                  ; 0F82 +МА
    ST.L A4                   ; 0F83 ↑МА

loop_0F84:
    ADD.L A3                  ; 0F84 +МА
    JMP loop_0F24             ; 0F85 БП

; Traced | reads 10 addresses | writes 7 addresses
case_0F87:
    ADD.L A4                  ; 0F87 +МА
    ST.H A1                   ; 0F88 ↑СА
    ADD.L A5                  ; 0F89 +МА
    ST.L A1                   ; 0F8A ↑МА
    CALL sub_1709             ; 0F8B ПВ
    ADD A1                    ; 0F8D +А
    ST A4                     ; 0F8E ↑А
    JMP loop_0F84             ; 0F8F БП

branch_0F91:
    ADDI $F6                  ; 0F91 +С
    ADD.L A5                  ; 0F93 +МА
    DISPATCH $0F              ; 0F94 ПК
    .byte lo(case_0FA0), lo(case_0FD2) ; 0F96 dispatch offsets

loop_0F98:
    SUB.L A3                  ; 0F98 −МА
    BNW1 loop_0F51            ; 0F99 УП0
    ADD [$34]                 ; 0F9B +Я ?
    ST A4                     ; 0F9D ↑А ?
    JMP loop_0F51             ; 0F9E БП ?

; Traced | reads 9 addresses | writes 6 addresses
case_0FA0:
    ADD.L A3                  ; 0FA0 +МА
    XORI $02                  ; 0FA1 ДС
    BNW1 loop_0F98            ; 0FA3 УП0
    SUBK 1                    ; 0FA5 −К
    ADDK 4                    ; 0FA6 +К
    JMP loop_0F25             ; 0FA7 БП

branch_0FA9:
    ADD B3                    ; 0FA9 +В
    XORI $40                  ; 0FAA ДС
    ST B3                     ; 0FAC ↑В
    JMP loop_0F51             ; 0FAD БП

branch_0FAF:
    ADD B3                    ; 0FAF +В
    ANDI $40                  ; 0FB0 ∧
    BW1 branch_0FB6           ; 0FB2 УП1
    SUB A4                    ; 0FB4 −А
    SUB A4                    ; 0FB5 −А

branch_0FB6:
    ADD A4                    ; 0FB6 +А
    ADD [$33]                 ; 0FB7 +Я
    ST A4                     ; 0FB9 ↑А
    ADD A4                    ; 0FBA +А
    ANDI $C0                  ; 0FBB ∧
    XORI $80                  ; 0FBD ДС
    BW1 loop_0F7E             ; 0FBF УП1
    ADD A4                    ; 0FC1 +А
    ANDI $C0                  ; 0FC2 ∧
    XORI $40                  ; 0FC4 ДС
    BW1 branch_0FFE           ; 0FC6 УП1
    ADD A4                    ; 0FC8 +А
    ANDI $7F                  ; 0FC9 ∧
    ST A4                     ; 0FCB ↑А
    ADD B3                    ; 0FCC +В
    ANDI sign_bit             ; 0FCD ∧
    ADD A4                    ; 0FCF +А
    JMP loop_0F76             ; 0FD0 БП

; Traced | reads 9 addresses | writes 6 addresses
case_0FD2:
    ADDK 4                    ; 0FD2 +К
    JMP loop_0F25             ; 0FD3 БП

branch_0FD5:
    ADD A5                    ; 0FD5 +А
    XORI $3F                  ; 0FD6 ДС
    BNW1 loop_0F69            ; 0FD8 УП0
    ADD B3                    ; 0FDA +В
    XORI $80                  ; 0FDB ДС
    ST B3                     ; 0FDD ↑В
    JMP loop_0F51             ; 0FDE БП

; observed · Carry from $4E into $4F
; Traced | reads $4E,$4F | writes $4E,$4F
increment_line_number:
    ADD [line_low]            ; 0FE0 +Я
    ADDK.ST 1                 ; 0FE2 +К↑
    BW2 branch_0FE6           ; 0FE3 УП2
    RET                       ; 0FE5 ВВ

branch_0FE6:
    ADD [line_high]           ; 0FE6 +Я
    ADDK.ST 1                 ; 0FE8 +К↑
    RET                       ; 0FE9 ВВ

; Traced | reads $19,$1A,$31,$32 | writes $18,$19,$1A,$2F
sub_0FEA:
    ADD [$31]                 ; 0FEA +Я
    ST A1                     ; 0FEC ↑А
    ADD [$32]                 ; 0FED +Я
    ST A2                     ; 0FEF ↑А
    ADD A1                    ; 0FF0 +А
    ADDI $E0                  ; 0FF1 +С
    ST A0                     ; 0FF3 ↑А
    BW2 branch_0FF7           ; 0FF4 УП2
    SUBK 1                    ; 0FF6 −К

branch_0FF7:
    ADD A2                    ; 0FF7 +А
    ST BF                     ; 0FF8 ↑В
    CALL store_a5_0670        ; 0FF9 ПВ
    RET                       ; 0FFB ВВ

branch_0FFC:
    CALL sub_13D4             ; 0FFC ПВ ?

branch_0FFE:
    CALL sub_13D7             ; 0FFE ПВ ?
