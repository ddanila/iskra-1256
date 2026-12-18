; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Shared translation pages and embedded readers
; =============================================

; Focus · Shared translation 4 · Compare ALGOL and FORTRAN reader offsets.
.org $1A00
    .byte $A9, $81, $23, $81, $87, $80, $3C, $3E ; 1A00 lookup
    .byte $3D, $88, $80, $3C, $3E, $A9, $3D, $81 ; 1A08 lookup
    .byte $80, $3C, $3E, $82, $92, $00, $E3, $04 ; 1A10 lookup
    .byte $1D                 ; 1A18 lookup via $1AC5
    .byte $81, $04, $2A, $82  ; 1A19 lookup
    .byte $03, $A3, $DB, $A3, $04, $2A, $A5, $DA ; 1A1D lookup via $1AC5
    .byte $A3, $04, $14, $A5, $82 ; 1A25 lookup via $1AC5
    .byte $85, $04, $38, $A9, $86, $04, $4B, $83 ; 1A2A lookup
    .byte $04, $3C, $04, $4B, $84, $82, $2B, $81 ; 1A32 lookup
    .byte $2D, $82, $04, $38, $81, $87, $2A, $2A ; 1A3A lookup
    .byte $88, $2A, $A9, $2A, $81, $2A, $81, $2F ; 1A42 lookup
    .byte $82, $28, $04, $14, $29, $81, $08, $B4 ; 1A4A lookup
    .byte $B8, $04, $04, $64, $81, $04, $5A, $82 ; 1A52 lookup
    .byte $05, $05, $05, $21, $81, $80, $30, $32 ; 1A5A lookup
    .byte $A9, $82, $92, $00, $04, $76, $81, $87 ; 1A62 lookup
    .byte $92, $80, $28, $88, $04, $83, $81, $85 ; 1A6A lookup
    .byte $86, $B7, $02, $82, $5B, $04 ; 1A72 lookup
    .byte $F0                 ; 1A78 lookup via $1AC5
    .byte $5D, $81, $B7, $04, $04 ; 1A79 lookup
    .byte $A7                 ; 1A7E lookup via $1AC5
    .byte $81, $04, $9F, $82, $B7, $08, $04 ; 1A7F lookup
    .byte $A7                 ; 1A86 unclassified
    .byte $81, $B7, $03, $28, $B5, $CD, $04, $F0 ; 1A87 lookup
    .byte $29, $81, $04, $9F, $81 ; 1A8F lookup
    .byte $85, $B7, $09, $B6, $0F, $86, $B7, $04 ; 1A94 lookup via $1AC5
    .byte $04, $A7, $82       ; 1A9C lookup via $1AC5
    .byte $B7, $01, $28, $A9, $04, $14, $29, $82 ; 1A9F lookup
    .byte $AB, $B8, $06, $85, $28, $A9, $B4, $0B ; 1AA7 lookup via $1AC5
    .byte $04, $BB, $83, $02, $3C, $04, $BB, $84 ; 1AAF lookup via $1AC5
    .byte $29, $86, $AD, $82, $AE, $B4, $01, $04 ; 1AB7 lookup via $1AC5
    .byte $C7, $B4, $02, $AF, $AC, $82 ; 1ABF lookup via $1AC5

; observed · Read the indexed byte on ROM page $1A
read_translation_table_4:
    TABLE                     ; 1AC5 ТАБ
    RET                       ; 1AC6 ВВ
    .byte $87, $08, $C6, $04, $EC, $88, $A6, $08 ; 1AC7 lookup via $1AC5
    .byte $C6, $B6, $02, $91, $82, $B2, $0F, $B8 ; 1ACF lookup via $1AC5
    .byte $06, $81, $92, $00, $04, $E5, $91, $02 ; 1AD7 lookup via $1AC5
    .byte $81, $04, $14, $91, $02, $82 ; 1ADF lookup via $1AC5
    .byte $91, $03, $91, $24, $03, $86, $82, $2C ; 1AE5 lookup
    .byte $81, $29, $82, $AB, $B7, $03, $05, $00 ; 1AED lookup
    .byte $AC, $83, $2C, $B5, $91, $05, $00, $AC ; 1AF5 lookup
    .byte $84, $AD, $82       ; 1AFD lookup

; Focus · Shared translation 5 · Check which source constructs reach the reader.
.org $1B00
    .byte $AE, $04, $14, $AF, $82, $87, $80, $33 ; 1B00 lookup
    .byte $39, $88, $81, $87, $80, $30, $32, $89 ; 1B08 lookup
    .byte $05, $19, $8A, $88, $81, $87, $2E, $88 ; 1B10 lookup
    .byte $82, $2E, $81, $80, $30, $39, $81, $45 ; 1B18 lookup
    .byte $82, $20, $81, $A1, $89, $05, $2E, $85 ; 1B20 lookup
    .byte $45, $05, $47, $86, $8A, $82, $05, $3E ; 1B28 lookup
    .byte $85, $2E, $05, $3A, $86, $81 ; 1B30 lookup
    .byte $2E                 ; 1B36 lookup via $1BDD
    .byte $05                 ; 1B37 lookup via $1BDD
    .byte $3E                 ; 1B38 lookup via $1BDD
    .byte $82                 ; 1B39 lookup via $1BDD
    .byte $05, $3E, $81, $82, $80, $30, $39, $83 ; 1B3A lookup
    .byte $80, $30, $39, $84, $82, $85, $04, $38 ; 1B42 lookup
    .byte $86, $80, $30, $39, $85, $80, $30 ; 1B4A lookup
    .byte $39                 ; 1B51 lookup via $1BDD
    .byte $86, $82, $05, $5E, $83, $2C, $B5 ; 1B52 lookup
    .byte $96                 ; 1B59 unclassified
    .byte $05                 ; 1B5A lookup
    .byte $5E                 ; 1B5B unclassified
    .byte $84, $82, $27, $08  ; 1B5C lookup
    .byte $AD                 ; 1B60 unclassified
    .byte $27, $81, $A6, $08, $BB, $05, $89, $82 ; 1B61 lookup
    .byte $05, $73, $83, $2C, $B5 ; 1B69 lookup
    .byte $96                 ; 1B6E unclassified
    .byte $05                 ; 1B6F lookup
    .byte $73                 ; 1B70 unclassified
    .byte $84, $82, $27, $08  ; 1B71 lookup
    .byte $AD                 ; 1B75 unclassified
    .byte $27, $81, $87, $08, $C6, $05, $89, $04 ; 1B76 lookup
    .byte $EC, $88, $A6, $08, $B4, $05, $89, $81 ; 1B7E lookup
    .byte $04, $E5, $82       ; 1B86 lookup via $1BDD
    .byte $5B, $04            ; 1B89 lookup
    .byte $F0                 ; 1B8B unclassified
    .byte $5D, $81, $B7, $03, $81, $85, $86, $B7 ; 1B8C lookup
    .byte $02, $82, $83, $05, $A8, $84, $83, $06 ; 1B94 lookup
    .byte $84, $84, $A0, $06, $A5, $83, $06, $A5 ; 1B9C lookup
    .byte $84, $A8, $D4, $82, $EE, $05 ; 1BA4 lookup
    .byte $BF                 ; 1BAA lookup via $1BDD
    .byte $81, $FA, $05, $CD, $81, $EF, $06 ; 1BAB lookup
    .byte $43                 ; 1BB2 lookup via $1BDD
    .byte $81, $F4, $07, $88, $81, $F5, $07 ; 1BB3 lookup
    .byte $9E                 ; 1BBA lookup via $1BDD
    .byte $81, $06, $66, $82  ; 1BBB lookup
    .byte $B6, $09, $08, $C6, $B2, $0A, $83, $2C ; 1BBF lookup via $1BDD
    .byte $08                 ; 1BC7 lookup via $1BDD
    .byte $C6                 ; 1BC8 unclassified
    .byte $B2                 ; 1BC9 lookup via $1BDD
    .byte $0A                 ; 1BCA unclassified
    .byte $84, $82            ; 1BCB lookup via $1BDD
    .byte $06, $01, $83, $2C, $B5, $95, $06, $01 ; 1BCD lookup
    .byte $84, $85, $3D, $06, $1B, $86, $AA, $82 ; 1BD5 lookup

; observed · Read the indexed byte on ROM page $1B
read_translation_table_5:
    TABLE                     ; 1BDD ТАБ
    RET                       ; 1BDE ВВ
    .byte $08, $C6, $B6, $03, $B2, $05, $28, $B5 ; 1BDF lookup via $1BDD
    .byte $CC, $B3, $00, $AB, $09, $1E, $B3, $04 ; 1BE7 lookup via $1BDD
    .byte $83, $2C, $B5       ; 1BEF lookup via $1BDD
    .byte $96                 ; 1BF2 unclassified
    .byte $B3                 ; 1BF3 lookup via $1BDD
    .byte $01                 ; 1BF4 unclassified
    .byte $09                 ; 1BF5 lookup via $1BDD
    .byte $1E                 ; 1BF6 unclassified
    .byte $B3                 ; 1BF7 lookup via $1BDD
    .byte $04                 ; 1BF8 unclassified
    .byte $B3                 ; 1BF9 lookup via $1BDD
    .byte $02                 ; 1BFA unclassified
    .byte $84, $29, $AD, $B3  ; 1BFB lookup via $1BDD
    .byte $03                 ; 1BFF lookup via $1BDD
