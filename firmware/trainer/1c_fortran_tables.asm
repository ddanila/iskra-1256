; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; FORTRAN translation page and embedded reader
; ============================================

; Focus · FORTRAN grammar · Locate the FORTRAN-specific byte fetch.
.org $1C00
    grammar_action $02        ; 1C00 descriptor · common-single
    grammar_call $08          ; 1C01 lookup
    .byte $C6                 ; 1C02 lookup
    grammar_argument_depth $06 ; 1C03 lookup
    .byte $03                 ; 1C04 lookup
    grammar_argument_depth $02 ; 1C05 lookup
    .byte $03                 ; 1C06 lookup
    grammar_option $28        ; 1C07 lookup
    grammar_argument_depth $05 ; 1C08 lookup
    .byte $CC                 ; 1C09 lookup
    grammar_argument_depth $03 ; 1C0A lookup
    .byte $00                 ; 1C0B lookup
    grammar_depth $0B         ; 1C0C lookup
    grammar_call $05          ; 1C0D lookup
    .byte $00                 ; 1C0E lookup
    grammar_depth $0C         ; 1C0F lookup
    grammar_action $03        ; 1C10 lookup
    grammar_option $2C        ; 1C11 lookup
    grammar_argument_depth $05 ; 1C12 descriptor · dimension-row
    .byte $96                 ; 1C13 lookup
    grammar_call $05          ; 1C14 descriptor · dimension-row
    .byte $00                 ; 1C15 lookup
    grammar_depth $0C         ; 1C16 descriptor · dimension-row
    grammar_action $04        ; 1C17 descriptor · dimension-row
    grammar_option $29        ; 1C18 lookup
    grammar_depth $0D         ; 1C19 lookup
    grammar_action $02        ; 1C1A lookup
    grammar_call $06          ; 1C1B descriptor · array-extra
    .byte $25                 ; 1C1C lookup
    grammar_action $03        ; 1C1D descriptor · array-extra
    grammar_option $2C        ; 1C1E descriptor · array-extra
    grammar_argument_depth $05 ; 1C1F descriptor · array-extra
    .byte $90                 ; 1C20 lookup
    grammar_call $06          ; 1C21 descriptor · array-extra
    .byte $25                 ; 1C22 lookup
    grammar_action $04        ; 1C23 descriptor · array-extra
    grammar_action $02        ; 1C24 descriptor · array-extra
    grammar_action $07        ; 1C25 descriptor · array-extra
    grammar_call $08          ; 1C26 descriptor · array-extra
    .byte $F2                 ; 1C27 lookup
    grammar_option $2A        ; 1C28 descriptor · array-extra
    .byte $88, $08            ; 1C29 lookup
    .byte $F2                 ; 1C2B unclassified
    .byte $2A, $B5            ; 1C2C lookup
    .byte $C2                 ; 1C2E unclassified
    .byte $A2, $06            ; 1C2F lookup
    .byte $36                 ; 1C31 unclassified
    .byte $81                 ; 1C32 lookup
    grammar_call $06          ; 1C33 descriptor · array-extra
    .byte $36                 ; 1C34 lookup
    grammar_action $02        ; 1C35 descriptor · array-extra
    grammar_argument $02      ; 1C36 descriptor · array-extra
    .byte $04                 ; 1C37 lookup
    grammar_action $05        ; 1C38 descriptor · array-extra
    grammar_call $04          ; 1C39 descriptor · array-extra
    .byte $38                 ; 1C3A lookup
    .byte $A9                 ; 1C3B lookup
    .byte $86                 ; 1C3C lookup
    grammar_call $04          ; 1C3D descriptor · array-extra
    .byte $5A                 ; 1C3E lookup
    grammar_action $01        ; 1C3F descriptor · array-extra
    .byte $03                 ; 1C40 lookup via $1CA3
    .byte $FB                 ; 1C41 lookup via $1CA3
    .byte $82                 ; 1C42 lookup via $1CA3
    grammar_call $06          ; 1C43 descriptor · common-parameter
    .byte $55                 ; 1C44 lookup via $1CA3
    grammar_action $03        ; 1C45 descriptor · common-single
    grammar_option $2C        ; 1C46 descriptor · common-single
    .byte $B5                 ; 1C47 lookup via $1CA3
    .byte $95                 ; 1C48 lookup via $1CA3
    .byte $06                 ; 1C49 lookup via $1CA3
    .byte $55                 ; 1C4A lookup via $1CA3
    .byte $84                 ; 1C4B lookup via $1CA3
    grammar_action $05        ; 1C4C descriptor · common-single
    grammar_argument_depth $07 ; 1C4D descriptor · common-single
    .byte $03                 ; 1C4E lookup via $1CA3
    grammar_option $3D        ; 1C4F descriptor · common-single
    grammar_call $06          ; 1C50 descriptor · common-single
    .byte $1B                 ; 1C51 cursor $06:$1B for the initializer
    grammar_action $06        ; 1C52 descriptor · common-single
    grammar_depth $0A         ; 1C53 descriptor · common-single
    grammar_action $02        ; 1C54 descriptor · common-single
    grammar_action $07        ; 1C55 descriptor · common-parameter
    grammar_call $08          ; 1C56 descriptor · common-parameter
    .byte $C6                 ; 1C57 lookup via $1CA3
    grammar_option $28        ; 1C58 descriptor · common-parameter
    grammar_action $08        ; 1C59 descriptor · common-parameter
    grammar_call $05          ; 1C5A descriptor · common-parameter
    .byte $DF                 ; 1C5B lookup via $1CA3
    grammar_action $01        ; 1C5C descriptor · common-single
    grammar_call $08          ; 1C5D descriptor · common-other
    .byte $C6                 ; 1C5E lookup via $1CA3
    grammar_argument_depth $06 ; 1C5F descriptor · common-other
    .byte $02                 ; 1C60 lookup via $1CA3
    grammar_argument_depth $02 ; 1C61 descriptor · common-other
    .byte $05                 ; 1C62 lookup via $1CA3
    grammar_call $07          ; 1C63 descriptor · common-other
    .byte $5A                 ; 1C64 lookup via $1CA3
    grammar_action $02        ; 1C65 descriptor · common-other
    grammar_option $EC        ; 1C66 lookup
    .byte $06                 ; 1C67 lookup
    .byte $78                 ; 1C68 lookup via $1CA3
    .byte $81                 ; 1C69 lookup
    grammar_action $07        ; 1C6A lookup
    grammar_call $09          ; 1C6B lookup
    .byte $00                 ; 1C6C lookup
    grammar_option $ED        ; 1C6D lookup
    grammar_action $08        ; 1C6E lookup
    grammar_call $09          ; 1C6F lookup
    .byte $00                 ; 1C70 lookup
    grammar_argument $01      ; 1C71 lookup
    .byte $15                 ; 1C72 lookup
    grammar_argument_depth $02 ; 1C73 lookup
    .byte $07                 ; 1C74 lookup
    grammar_call $08          ; 1C75 lookup
    .byte $2E                 ; 1C76 lookup
    grammar_action $02        ; 1C77 lookup
    .byte $A4, $89, $83, $3B, $81, $01, $78, $84 ; 1C78 lookup via $1CA3
    .byte $21, $8A, $A5, $82  ; 1C80 lookup via $1CA3
    grammar_action $07        ; 1C84 lookup
    grammar_call $08          ; 1C85 lookup
    .byte $C6                 ; 1C86 lookup
    grammar_option $28        ; 1C87 lookup
    grammar_action $08        ; 1C88 lookup
    grammar_call $08          ; 1C89 lookup
    .byte $C6                 ; 1C8A lookup via $1CA3
    grammar_argument_depth $06 ; 1C8B lookup
    .byte $08                 ; 1C8C lookup via $1CA3
    grammar_argument_depth $02 ; 1C8D lookup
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
    .byte $AA, $81            ; 1C9E lookup
    grammar_call $06          ; 1CA0 lookup
    .byte $66, $82            ; 1CA1 lookup

; observed · Read the indexed byte on ROM page $1C
read_fortran_grammar:
    TABLE                     ; 1CA3 ТАБ
    RET                       ; 1CA4 ВВ
    grammar_call $06          ; 1CA5 lookup
    .byte $66                 ; 1CA6 lookup
    grammar_action $01        ; 1CA7 lookup
    grammar_call $09          ; 1CA8 lookup
    .byte $00                 ; 1CA9 lookup
    grammar_argument_depth $02 ; 1CAA lookup
    .byte $09                 ; 1CAB lookup
    grammar_call $06          ; 1CAC lookup
    .byte $B4                 ; 1CAD lookup
    grammar_depth $0A         ; 1CAE lookup
    grammar_action $01        ; 1CAF lookup
    grammar_call $06          ; 1CB0 lookup
    .byte $B4                 ; 1CB1 lookup
    grammar_depth $0A         ; 1CB2 lookup
    grammar_action $02        ; 1CB3 lookup
    grammar_option $E3        ; 1CB4 lookup
    grammar_call $06          ; 1CB5 lookup
    .byte $F7                 ; 1CB6 lookup
    grammar_action $01        ; 1CB7 lookup
    grammar_option $D3        ; 1CB8 lookup
    grammar_call $07          ; 1CB9 lookup
    .byte $22                 ; 1CBA lookup
    grammar_action $01        ; 1CBB lookup
    grammar_call $06          ; 1CBC lookup
    .byte $C2                 ; 1CBD lookup
    grammar_action $05        ; 1CBE lookup
    grammar_option $20        ; 1CBF lookup
    .byte $86                 ; 1CC0 lookup
    grammar_action $02        ; 1CC1 lookup
    grammar_option $E9        ; 1CC2 lookup
    grammar_call $07          ; 1CC3 lookup
    .byte $5F                 ; 1CC4 lookup
    grammar_action $01        ; 1CC5 lookup
    grammar_option $DC        ; 1CC6 lookup
    grammar_action $01        ; 1CC7 lookup
    grammar_option $EB        ; 1CC8 lookup
    grammar_argument_depth $04 ; 1CC9 lookup
    .byte $0A                 ; 1CCA lookup via $1CA3
    grammar_action $01        ; 1CCB lookup
    grammar_call $08          ; 1CCC lookup
    .byte $BB                 ; 1CCD lookup
    grammar_call $07          ; 1CCE lookup
    .byte $B4                 ; 1CCF lookup
    grammar_option $3D        ; 1CD0 lookup
    grammar_call $04          ; 1CD1 lookup
    .byte $14                 ; 1CD2 lookup
    grammar_action $01        ; 1CD3 lookup
    grammar_option $FB        ; 1CD4 lookup
    .byte $81                 ; 1CD5 lookup
    grammar_option $FC        ; 1CD6 lookup
    grammar_call $07          ; 1CD7 descriptor · external-call
    .byte $CC                 ; 1CD8 lookup via $1CA3
    grammar_action $01        ; 1CD9 descriptor · external-call
    grammar_argument $01      ; 1CDA lookup
    .byte $01                 ; 1CDB lookup
    grammar_option $E4        ; 1CDC lookup
    grammar_option $35        ; 1CDD lookup
    grammar_depth $09         ; 1CDE lookup
    grammar_option $29        ; 1CDF lookup
    grammar_argument $01      ; 1CE0 lookup
    .byte $81                 ; 1CE1 lookup
    grammar_call $07          ; 1CE2 lookup
    .byte $DB                 ; 1CE3 lookup
    grammar_action $01        ; 1CE4 lookup
    grammar_option $E6        ; 1CE5 lookup
    grammar_action $00        ; 1CE6 lookup
    .byte $36, $37            ; 1CE7 lookup
    grammar_depth $09         ; 1CE9 lookup
    grammar_option $2C        ; 1CEA lookup
    grammar_call $09          ; 1CEB lookup
    .byte $00                 ; 1CEC lookup
    grammar_argument $01      ; 1CED lookup
    .byte $15                 ; 1CEE lookup
    grammar_argument_depth $02 ; 1CEF lookup
    .byte $10                 ; 1CF0 lookup
    grammar_option $29        ; 1CF1 lookup
    grammar_action $05        ; 1CF2 lookup
    grammar_call $00          ; 1CF3 lookup
    .byte $28                 ; 1CF4 lookup
    grammar_action $06        ; 1CF5 lookup
    grammar_action $02        ; 1CF6 lookup
    grammar_option $28        ; 1CF7 lookup
    grammar_argument_depth $05 ; 1CF8 lookup
    .byte $CE                 ; 1CF9 lookup
    grammar_call $04          ; 1CFA lookup
    .byte $E5                 ; 1CFB lookup
    grammar_option $29        ; 1CFC lookup
    grammar_call $07          ; 1CFD lookup
    .byte $00                 ; 1CFE lookup
    grammar_action $02        ; 1CFF lookup
