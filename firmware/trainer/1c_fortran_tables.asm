; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; FORTRAN translation page and embedded reader
; ============================================

; Focus · FORTRAN grammar · Locate the FORTRAN-specific byte fetch.
.org $1C00
    .byte $82                 ; 1C00 lookup via $1CA3
    .byte $08, $C6, $B6, $03, $B2, $03, $28, $B5 ; 1C01 lookup
    .byte $CC, $B3, $00, $AB, $05, $00, $AC, $83 ; 1C09 lookup
    .byte $2C, $B5, $96, $05, $00, $AC, $84, $29 ; 1C11 lookup
    .byte $AD, $82, $06, $25, $83, $2C, $B5, $90 ; 1C19 lookup
    .byte $06, $25, $84, $82, $87, $08, $F2, $2A ; 1C21 lookup
    .byte $88, $08            ; 1C29 lookup
    .byte $F2                 ; 1C2B unclassified
    .byte $2A, $B5            ; 1C2C lookup
    .byte $C2                 ; 1C2E unclassified
    .byte $A2, $06            ; 1C2F lookup
    .byte $36                 ; 1C31 unclassified
    .byte $81, $06, $36, $82, $92, $04, $85, $04 ; 1C32 lookup
    .byte $38, $A9, $86, $04, $5A, $81 ; 1C3A lookup
    .byte $03, $FB, $82, $06, $55, $83, $2C, $B5 ; 1C40 lookup via $1CA3
    .byte $95, $06, $55, $84, $85, $B7, $03, $3D ; 1C48 lookup via $1CA3
    .byte $06                 ; 1C50 lookup via $1CA3
    .byte $1B                 ; 1C51 unclassified
    .byte $86, $AA, $82, $87, $08, $C6 ; 1C52 lookup via $1CA3
    .byte $28, $88, $05, $DF, $81, $08, $C6, $B6 ; 1C58 lookup via $1CA3
    .byte $02, $B2, $05, $07, $5A, $82 ; 1C60 lookup via $1CA3
    .byte $EC, $06            ; 1C66 lookup
    .byte $78                 ; 1C68 lookup via $1CA3
    .byte $81, $87, $09, $00, $ED, $88, $09, $00 ; 1C69 lookup
    .byte $91, $15, $B2, $07, $08, $2E, $82 ; 1C71 lookup
    .byte $A4, $89, $83, $3B, $81, $01, $78, $84 ; 1C78 lookup via $1CA3
    .byte $21, $8A, $A5, $82  ; 1C80 lookup via $1CA3
    .byte $87, $08, $C6, $28, $88, $08 ; 1C84 lookup
    .byte $C6                 ; 1C8A lookup via $1CA3
    .byte $B6                 ; 1C8B lookup
    .byte $08                 ; 1C8C lookup via $1CA3
    .byte $B2                 ; 1C8D lookup
    .byte $04                 ; 1C8E lookup via $1CA3
    .byte $A3, $B0            ; 1C8F lookup
    .byte $00                 ; 1C91 lookup via $1CA3
    .byte $A7, $02            ; 1C92 lookup
    .byte $21                 ; 1C94 lookup via $1CA3
    .byte $3D, $B4            ; 1C95 lookup
    .byte $00                 ; 1C97 unclassified
    .byte $04                 ; 1C98 lookup
    .byte $14                 ; 1C99 unclassified
    .byte $B1                 ; 1C9A lookup
    .byte $03                 ; 1C9B unclassified
    .byte $B4                 ; 1C9C lookup
    .byte $09                 ; 1C9D unclassified
    .byte $AA, $81, $06, $66, $82 ; 1C9E lookup

; observed · Read the indexed byte on ROM page $1C
read_fortran_grammar:
    TABLE                     ; 1CA3 ТАБ
    RET                       ; 1CA4 ВВ
    .byte $06, $66, $81, $09, $00, $B2, $09, $06 ; 1CA5 lookup
    .byte $B4, $AA, $81, $06, $B4, $AA, $82, $E3 ; 1CAD lookup
    .byte $06, $F7, $81, $D3, $07, $22, $81, $06 ; 1CB5 lookup
    .byte $C2, $85, $20, $86, $82, $E9, $07, $5F ; 1CBD lookup
    .byte $81, $DC, $81, $EB, $B4 ; 1CC5 lookup
    .byte $0A                 ; 1CCA lookup via $1CA3
    .byte $81, $08, $BB, $07, $B4, $3D, $04, $14 ; 1CCB lookup
    .byte $81, $FB, $81, $FC, $07 ; 1CD3 lookup
    .byte $CC                 ; 1CD8 lookup via $1CA3
    .byte $81, $91, $01, $E4, $35, $A9, $29, $91 ; 1CD9 lookup
    .byte $81, $07, $DB, $81, $E6, $80, $36, $37 ; 1CE1 lookup
    .byte $A9, $2C, $09, $00, $91, $15, $B2, $10 ; 1CE9 lookup
    .byte $29, $85, $00, $28, $86, $82, $28, $B5 ; 1CF1 lookup
    .byte $CE, $04, $E5, $29, $07, $00, $82 ; 1CF9 lookup
