; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0A00

; observed · Choose between pages ten and eleven using B9
select_lookup_page:
    SUB B9                    ; 0A00 −В
    BW1 .add_b8               ; 0A01 УП1
    DISPATCH $0B              ; 0A03 ПК
    .byte lo(lookup_b8)            ; 0A05 dispatch offset

.add_b8:
    ADD B8                    ; 0A06 +В
    TABLE                     ; 0A07 ТАБ
    RET                       ; 0A08 ВВ
    .byte $52, $45, $43, $4F, $52, $44, $2D ; 0A09 unclassified
    .byte $52, $55, $4E       ; 0A10 lookup
    .byte $45, $52, $52, $4F, $52, $20, $20, $54 ; 0A13 unclassified
    .byte $52, $41, $43, $45, $44, $49, $54, $52 ; 0A1B unclassified
    .byte $41, $4E, $42, $55, $53, $54, $50, $41 ; 0A23 unclassified
    .byte $55, $53, $45, $4E, $44, $20, $4F, $46 ; 0A2B unclassified
    .byte $20, $46, $49, $4C, $45, $52, $41, $53 ; 0A33 unclassified
    .byte $45, $58, $45, $43, $54, $41, $50, $45 ; 0A3B unclassified
    .byte $52, $45, $43, $41, $4C, $4C, $49, $53 ; 0A43 unclassified
    .byte $54, $4F, $4F, $20, $42, $49, $47, $44 ; 0A4B unclassified
    .byte $45, $42, $55, $47, $53, $55, $50, $50 ; 0A53 unclassified
    .byte $52, $45, $53       ; 0A5B unclassified
    .byte $27, $53, $54, $45, $50, $27, $55, $4E ; 0A5E lookup
    .byte $54, $49, $4C, $27  ; 0A66 lookup
    .byte $57, $48, $49, $4C, $45 ; 0A6A unclassified
    .byte $27, $44, $4F, $27, $45, $4E, $44, $27 ; 0A6F lookup
    .byte $45, $51, $55, $49, $56, $27, $49, $4D ; 0A77 unclassified
    .byte $50, $4C, $27, $4F, $52, $27, $41, $4E ; 0A7F unclassified
    .byte $44, $27, $4E, $4F, $54, $27, $45, $4C ; 0A87 unclassified
    .byte $53, $45, $27, $54, $48, $45, $4E ; 0A8F unclassified
    .byte $27, $53, $54, $4F, $50, $20, $50, $52 ; 0A96 lookup
    .byte $4F, $47, $52, $41, $4D, $20, $3A, $3D ; 0A9E lookup
    .byte $27, $42, $45, $47, $49, $4E, $27, $46 ; 0AA6 lookup
    .byte $4F, $52, $27, $49, $46, $27, $52, $45 ; 0AAE lookup
    .byte $41, $44, $28, $27, $42, $42, $4F, $64 ; 0AB6 lookup
    .byte $27, $28, $20, $57, $52, $49, $54, $45 ; 0ABE lookup
    .byte $28, $27, $42, $79, $42, $4F, $64, $27 ; 0AC6 lookup
    .byte $28                 ; 0ACE lookup
    .byte $27, $54, $52, $55, $45 ; 0ACF unclassified
    .byte $27, $47, $4F, $20, $54, $4F, $27 ; 0AD4 lookup
    .byte $46, $41, $4C, $53, $45, $27, $52, $45 ; 0ADB unclassified
    .byte $54, $55, $52, $4E, $27, $43, $4F, $4D ; 0AE3 unclassified
    .byte $4D, $45, $4E, $54, $27, $45, $58, $54 ; 0AEB unclassified
    .byte $45, $52, $4E, $41, $4C ; 0AF3 unclassified
    .byte $20, $46, $4F, $52, $4D, $41, $54, $28 ; 0AF8 lookup

.org $0B00

; observed · Read the page eleven table at index B8
lookup_b8:
    ADD B8                    ; 0B00 +В
    TABLE                     ; 0B01 ТАБ
    RET                       ; 0B02 ВВ
    .byte $20, $43, $4F, $4D, $4D, $4F, $4E, $27 ; 0B03 unclassified
    .byte $56, $41, $4C, $55, $45, $27, $4C, $41 ; 0B0B unclassified
    .byte $42, $45, $4C, $27, $53, $57, $49, $54 ; 0B13 unclassified
    .byte $43, $48, $27, $41, $52, $52, $41, $59 ; 0B1B unclassified
    .byte $27, $52, $45, $41, $4C, $27, $49, $4E ; 0B23 lookup
    .byte $54, $45, $47, $45, $52, $27 ; 0B2B lookup
    .byte $42, $4F, $4F, $4C, $45, $41, $4E, $27 ; 0B31 unclassified
    .byte $50, $52, $4F, $43, $45, $44, $55, $52 ; 0B39 unclassified
    .byte $45, $27, $53, $55, $42, $52, $4F, $55 ; 0B41 unclassified
    .byte $54, $49, $4E, $45, $20, $46, $55, $4E ; 0B49 unclassified
    .byte $43, $54, $49, $4F, $4E ; 0B51 unclassified
    .byte $20, $44, $49, $4D, $45, $4E, $53, $49 ; 0B56 lookup
    .byte $4F, $4E, $20, $43, $4F, $4E, $54, $49 ; 0B5E lookup
    .byte $4E, $55, $45, $20  ; 0B66 lookup
    .byte $43, $41, $4C, $4C, $20 ; 0B6A unclassified

; observed · Add $B5 to the index before reading
lookup_with_bias:
    ADDI $B5                  ; 0B6F +С
    TABLE                     ; 0B71 ТАБ
    RET                       ; 0B72 ВВ
    .byte $04, $04            ; 0B73 unclassified
    .byte $03                 ; 0B75 lookup
    .byte $05, $04, $05, $05, $04, $07, $05, $07 ; 0B76 unclassified
    .byte $06, $05, $04       ; 0B7E unclassified
    .byte $04                 ; 0B81 lookup
    .byte $04, $06, $0B       ; 0B82 unclassified
    .byte $06, $07            ; 0B85 lookup
    .byte $07                 ; 0B87 unclassified
    .byte $04, $05            ; 0B88 lookup
    .byte $07, $06, $04, $05, $05, $06, $06 ; 0B8A unclassified
    .byte $06, $02            ; 0B91 lookup
    .byte $07, $02            ; 0B93 unclassified
    .byte $09, $07, $05, $04, $06, $07, $07, $08 ; 0B95 lookup
    .byte $06                 ; 0B9D unclassified
    .byte $07                 ; 0B9E lookup
    .byte $07, $08, $09       ; 0B9F unclassified
    .byte $08                 ; 0BA2 lookup
    .byte $0A, $08, $07, $07, $08, $07 ; 0BA3 unclassified
    .byte $06, $09            ; 0BA9 lookup
    .byte $09, $0B, $0C, $0A  ; 0BAB unclassified
    .byte $0B, $0A            ; 0BAF lookup
    .byte $06                 ; 0BB1 unclassified

; Traced | reads $26 | writes $29
compare_ee_with_b6:
    ADDI $EE                  ; 0BB2 +С
    SUB B6                    ; 0BB4 −В
    BW2 .st_b9                ; 0BB5 УП2
    ADDK 1                    ; 0BB7 +К

.st_b9:
    ST B9                     ; 0BB8 ↑В
    ADD B6                    ; 0BB9 +В
    SUBK 1                    ; 0BBA −К
    TABLE                     ; 0BBB ТАБ
    RET                       ; 0BBC ВВ
    .byte $1E, $21            ; 0BBD unclassified
    .byte $10                 ; 0BBF lookup
    .byte $0E, $3B, $1A, $52, $48, $57, $37, $4B ; 0BC0 unclassified
    .byte $43, $29, $25       ; 0BC8 unclassified
    .byte $97                 ; 0BCB lookup
    .byte $3F, $09, $2D       ; 0BCC unclassified
    .byte $5E, $63            ; 0BCF lookup
    .byte $69                 ; 0BD1 unclassified
    .byte $6F, $72            ; 0BD2 lookup
    .byte $76, $7C, $81, $84, $88, $8C, $91 ; 0BD4 unclassified
    .byte $96, $A4            ; 0BDB lookup
    .byte $13, $9C            ; 0BDD unclassified
    .byte $9B, $A6, $AC, $B0, $B3, $B9, $C0, $C7 ; 0BDF lookup
    .byte $CF                 ; 0BE7 unclassified
    .byte $D4                 ; 0BE8 lookup
    .byte $DA, $E0, $E7       ; 0BE9 unclassified
    .byte $F8                 ; 0BEC lookup
    .byte $EF, $03, $0A, $10, $16, $1D ; 0BED unclassified
    .byte $23, $28            ; 0BF3 lookup
    .byte $30, $38, $42, $4D  ; 0BF5 unclassified
    .byte $56, $60            ; 0BF9 lookup
    .byte $69, $31, $01, $30, $3B ; 0BFB unclassified
