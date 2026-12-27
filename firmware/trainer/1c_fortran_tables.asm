; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; FORTRAN translation page and embedded reader
; ============================================

; Focus · FORTRAN grammar · Locate the FORTRAN-specific byte fetch.
.org $1C00
    grammar_action $02        ; 1C00 descriptor · common-single
    grammar_call $1EC6        ; 1C01 lookup
    grammar_argument_depth $06, $03 ; 1C03 lookup
    grammar_argument_depth $02, $03 ; 1C05 lookup
    grammar_option $28        ; 1C07 lookup
    grammar_argument_depth $05, $CC ; 1C08 lookup
    grammar_argument_depth $03, $00 ; 1C0A lookup
    grammar_depth $0B         ; 1C0C lookup
    grammar_call $1B00        ; 1C0D lookup
    grammar_depth $0C         ; 1C0F lookup
    grammar_action $03        ; 1C10 lookup
    grammar_option $2C        ; 1C11 lookup
    grammar_argument_depth $05, $96 ; 1C12 descriptor · dimension-row
    grammar_call $1B00        ; 1C14 descriptor · dimension-row
    grammar_depth $0C         ; 1C16 descriptor · dimension-row
    grammar_action $04        ; 1C17 descriptor · dimension-row
    grammar_option $29        ; 1C18 lookup
    grammar_depth $0D         ; 1C19 lookup
    grammar_action $02        ; 1C1A lookup
    grammar_call $1C25        ; 1C1B descriptor · array-extra
    grammar_action $03        ; 1C1D descriptor · array-extra
    grammar_option $2C        ; 1C1E descriptor · array-extra
    grammar_argument_depth $05, $90 ; 1C1F descriptor · array-extra
    grammar_call $1C25        ; 1C21 descriptor · array-extra
    grammar_action $04        ; 1C23 descriptor · array-extra
    grammar_action $02        ; 1C24 descriptor · array-extra
    grammar_action $07        ; 1C25 descriptor · array-extra
    grammar_call $1EF2        ; 1C26 descriptor · array-extra
    grammar_option $2A        ; 1C28 descriptor · array-extra
; Asterisk after a decimal count. Read the digits again through
; $1EF2, replace '*' with $C2 and append the binary count before
; returning to $1C36 for the signed value. See repeat-two.
    grammar_action $08        ; 1C29 descriptor · repeat-two
    grammar_call $1EF2        ; 1C2A descriptor · repeat-two
    grammar_option $2A        ; 1C2C descriptor · repeat-two
    grammar_argument_depth $05, $C2 ; 1C2D descriptor · repeat-two
    grammar_depth $02         ; 1C2F descriptor · repeat-two
    grammar_call $1C36        ; 1C30 descriptor · repeat-two
    grammar_action $01        ; 1C32 descriptor · repeat-two
    grammar_call $1C36        ; 1C33 descriptor · array-extra
    grammar_action $02        ; 1C35 descriptor · array-extra
    grammar_argument $02, $04 ; 1C36 descriptor · array-extra
    grammar_action $05        ; 1C38 descriptor · array-extra
    grammar_call $1A38        ; 1C39 descriptor · array-extra
    grammar_depth $09         ; 1C3B descriptor · repeat-many
    grammar_action $06        ; 1C3C descriptor · repeat-many
    grammar_call $1A5A        ; 1C3D descriptor · array-extra
    grammar_action $01        ; 1C3F descriptor · array-extra
    grammar_call $19FB        ; 1C40 descriptor · a-syntax-5
    grammar_action $02        ; 1C42 descriptor · init-boolean
    grammar_call $1C55        ; 1C43 descriptor · common-parameter
    grammar_action $03        ; 1C45 descriptor · common-single
    grammar_option $2C        ; 1C46 descriptor · common-single
    grammar_argument_depth $05, $95 ; 1C47 descriptor · f-common-scalar
    grammar_call $1C55        ; 1C49 descriptor · f-common-scalar
    grammar_action $04        ; 1C4B descriptor · f-common-scalar
    grammar_action $05        ; 1C4C descriptor · common-single
    grammar_argument_depth $07, $03 ; 1C4D descriptor · common-single
    grammar_option $3D        ; 1C4F descriptor · common-single
    grammar_call $1C1B        ; 1C50 descriptor · common-single · for the initializer
    grammar_action $06        ; 1C52 descriptor · common-single
    grammar_depth $0A         ; 1C53 descriptor · common-single
    grammar_action $02        ; 1C54 descriptor · common-single
    grammar_action $07        ; 1C55 descriptor · common-parameter
    grammar_call $1EC6        ; 1C56 descriptor · common-parameter
    grammar_option $28        ; 1C58 descriptor · common-parameter
    grammar_action $08        ; 1C59 descriptor · common-parameter
    grammar_call $1BDF        ; 1C5A descriptor · common-parameter
    grammar_action $01        ; 1C5C descriptor · common-single
    grammar_call $1EC6        ; 1C5D descriptor · common-other
    grammar_argument_depth $06, $02 ; 1C5F descriptor · common-other
    grammar_argument_depth $02, $05 ; 1C61 descriptor · common-other
    grammar_call $1D5A        ; 1C63 descriptor · common-other
    grammar_action $02        ; 1C65 descriptor · common-other
    grammar_option $EC        ; 1C66 lookup
    grammar_call $1C78        ; 1C67 descriptor · f-comment
    grammar_action $01        ; 1C69 descriptor · f-comment
    grammar_action $07        ; 1C6A lookup
    grammar_call $1F00        ; 1C6B lookup
    grammar_option $ED        ; 1C6D lookup
    grammar_action $08        ; 1C6E lookup
    grammar_call $1F00        ; 1C6F lookup
    grammar_argument $01, $15 ; 1C71 lookup
    grammar_argument_depth $02, $07 ; 1C73 lookup
    grammar_call $1E2E        ; 1C75 lookup
    grammar_action $02        ; 1C77 lookup
    grammar_depth $04         ; 1C78 descriptor · f-comment
    grammar_action $09        ; 1C79 descriptor · f-comment
    grammar_action $03        ; 1C7A descriptor · f-comment
    grammar_option $3B        ; 1C7B descriptor · f-comment
    .byte $81                 ; 1C7C lookup via $1CA3
    grammar_call $1778        ; 1C7D descriptor · f-comment
    grammar_action $04        ; 1C7F descriptor · f-comment
    grammar_option $21        ; 1C80 descriptor · f-comment
    grammar_action $0A        ; 1C81 descriptor · f-comment
    grammar_depth $05         ; 1C82 descriptor · f-comment
    grammar_action $02        ; 1C83 descriptor · f-comment
    grammar_action $07        ; 1C84 lookup
    grammar_call $1EC6        ; 1C85 lookup
    grammar_option $28        ; 1C87 lookup
    grammar_action $08        ; 1C88 lookup
    grammar_call $1EC6        ; 1C89 lookup
    grammar_argument_depth $06, $08 ; 1C8B lookup
    grammar_argument_depth $02, $04 ; 1C8D lookup
    grammar_depth $03         ; 1C8F descriptor · f-syntax-2
    grammar_argument_depth $00, $00 ; 1C90 descriptor · f-syntax-2
    grammar_depth $07         ; 1C92 descriptor · f-syntax-2
    grammar_call $1821        ; 1C93 descriptor · f-syntax-2
    grammar_option $3D        ; 1C95 descriptor · f-syntax-2
; Collect formal names in F(T)=T. The $1A14 call handles the name
; inside the parentheses. Compare edit-header before the equals sign.
    grammar_argument_depth $04, $00 ; 1C96 descriptor · statement-id
    grammar_call $1A14        ; 1C98 descriptor · statement-id
    grammar_argument_depth $01, $03 ; 1C9A descriptor · statement-id
    grammar_argument_depth $04, $09 ; 1C9C descriptor · statement-id
    grammar_depth $0A         ; 1C9E descriptor · statement-id
    grammar_action $01        ; 1C9F descriptor · statement-id
    grammar_call $1C66        ; 1CA0 lookup
    .byte $82                 ; 1CA2 lookup

; observed · Read a byte for initializers and FORTRAN statements at the offset in ACC
; Contract · With ACC holding the offset into page $1C,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the same list at $1C1B for DIMENSION and ALGOL ARRAY.
read_initializer_grammar:
    TABLE                     ; 1CA3 ТАБ
    RET                       ; 1CA4 ВВ
    grammar_call $1C66        ; 1CA5 lookup
    grammar_action $01        ; 1CA7 lookup
    grammar_call $1F00        ; 1CA8 lookup
    grammar_argument_depth $02, $09 ; 1CAA lookup
    grammar_call $1CB4        ; 1CAC lookup
    grammar_depth $0A         ; 1CAE lookup
    grammar_action $01        ; 1CAF lookup
    grammar_call $1CB4        ; 1CB0 lookup
    grammar_depth $0A         ; 1CB2 lookup
    grammar_action $02        ; 1CB3 lookup
    grammar_option $E3        ; 1CB4 lookup
    grammar_call $1CF7        ; 1CB5 lookup
    grammar_action $01        ; 1CB7 lookup
    grammar_option $D3        ; 1CB8 lookup
    grammar_call $1D22        ; 1CB9 lookup
    grammar_action $01        ; 1CBB lookup
    grammar_call $1CC2        ; 1CBC lookup
    grammar_action $05        ; 1CBE lookup
    grammar_option $20        ; 1CBF lookup
    .byte $86                 ; 1CC0 lookup
    grammar_action $02        ; 1CC1 lookup
    grammar_option $E9        ; 1CC2 lookup
    grammar_call $1D5F        ; 1CC3 lookup
    grammar_action $01        ; 1CC5 lookup
    grammar_option $DC        ; 1CC6 lookup
    grammar_action $01        ; 1CC7 lookup
    grammar_option $EB        ; 1CC8 lookup
    grammar_argument_depth $04, $0A ; 1CC9 lookup
    grammar_action $01        ; 1CCB lookup
    grammar_call $1EBB        ; 1CCC lookup
    grammar_call $1DB4        ; 1CCE lookup
    grammar_option $3D        ; 1CD0 lookup
    grammar_call $1A14        ; 1CD1 lookup
    grammar_action $01        ; 1CD3 lookup
    grammar_option $FB        ; 1CD4 lookup
    grammar_action $01        ; 1CD5 descriptor · catalog-calibration2
    grammar_option $FC        ; 1CD6 lookup
    grammar_call $1DCC        ; 1CD7 descriptor · external-call
    grammar_action $01        ; 1CD9 descriptor · external-call
    grammar_argument $01, $01 ; 1CDA lookup
    grammar_option $E4        ; 1CDC lookup
    grammar_option $35        ; 1CDD lookup
    grammar_depth $09         ; 1CDE lookup
    grammar_option $29        ; 1CDF lookup
    grammar_argument $01, $81 ; 1CE0 lookup
    grammar_call $1DDB        ; 1CE2 lookup
    grammar_action $01        ; 1CE4 lookup
    grammar_option $E6        ; 1CE5 lookup
    grammar_action $00        ; 1CE6 lookup
    .byte $36, $37            ; 1CE7 lookup
    grammar_depth $09         ; 1CE9 lookup
    grammar_option $2C        ; 1CEA lookup
    grammar_call $1F00        ; 1CEB lookup
    grammar_argument $01, $15 ; 1CED lookup
    grammar_argument_depth $02, $10 ; 1CEF lookup
    grammar_option $29        ; 1CF1 lookup
    grammar_action $05        ; 1CF2 lookup
    grammar_call $1628        ; 1CF3 lookup
    grammar_action $06        ; 1CF5 lookup
    grammar_action $02        ; 1CF6 lookup
    grammar_option $28        ; 1CF7 lookup
    grammar_argument_depth $05, $CE ; 1CF8 lookup
    grammar_call $1AE5        ; 1CFA lookup
    grammar_option $29        ; 1CFC lookup
    grammar_call $1D00        ; 1CFD lookup
    grammar_action $02        ; 1CFF lookup
