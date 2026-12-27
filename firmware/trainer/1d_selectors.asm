; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Translation pages, selectors and scanning
; =========================================

; Focus · Translation 7 · Inspect the selectors used by the page reader.
.org $1D00
    grammar_argument $02, $04 ; 1D00 lookup
    grammar_action $05        ; 1D02 lookup
    grammar_action $06        ; 1D03 lookup
    grammar_call $1F00        ; 1D04 lookup
    grammar_argument_depth $02, $0B ; 1D06 lookup
    grammar_option $2C        ; 1D08 lookup
    grammar_argument_depth $05, $98 ; 1D09 lookup
    grammar_call $1F00        ; 1D0B lookup
    grammar_argument_depth $02, $0B ; 1D0D lookup
    grammar_option $2C        ; 1D0F lookup
    grammar_argument_depth $05, $99 ; 1D10 lookup
    grammar_call $1F00        ; 1D12 lookup
    grammar_argument_depth $02, $0B ; 1D14 lookup
    grammar_action $05        ; 1D16 lookup
    grammar_option $20        ; 1D17 lookup
    .byte $86                 ; 1D18 lookup
    grammar_action $01        ; 1D19 lookup
    grammar_depth $03         ; 1D1A lookup
    grammar_call $1CB4        ; 1D1B lookup
    grammar_argument_depth $04, $09 ; 1D1D lookup
    grammar_action $02        ; 1D1F lookup

; observed · Read a byte for FORTRAN transfers and I/O at the offset in ACC
; Contract · With ACC holding the offset into page $1D,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the list of targets at $1D82 in a computed GO TO.
read_transfer_grammar:
    TABLE                     ; 1D20 ТАБ
    RET                       ; 1D21 ВВ
    grammar_argument_depth $00, $40 ; 1D22 lookup
    grammar_call $1F00        ; 1D24 lookup
    grammar_argument $01, $24 ; 1D26 lookup
    grammar_argument_depth $02, $0B ; 1D28 lookup
    grammar_action $05        ; 1D2A lookup
    grammar_option $20        ; 1D2B lookup
    .byte $86                 ; 1D2C lookup
    grammar_depth $0A         ; 1D2D lookup
    grammar_call $1D46        ; 1D2E lookup
    grammar_depth $0A         ; 1D30 lookup
    grammar_depth $03         ; 1D31 lookup
    grammar_depth $00         ; 1D32 lookup
    grammar_call $1D3D        ; 1D33 lookup
    grammar_depth $08         ; 1D35 lookup
    grammar_argument_depth $04, $09 ; 1D36 lookup
    grammar_argument_depth $01, $06 ; 1D38 lookup
    grammar_argument_depth $04, $05 ; 1D3A lookup
    grammar_action $02        ; 1D3C lookup
    grammar_action $03        ; 1D3D lookup
    grammar_call $1CA5        ; 1D3E lookup
    grammar_action $04        ; 1D40 lookup
    grammar_depth $0E         ; 1D41 lookup
    grammar_call $1CB4        ; 1D42 lookup
    grammar_depth $0F         ; 1D44 lookup
    grammar_action $02        ; 1D45 lookup
    grammar_call $1EBB        ; 1D46 lookup
    grammar_argument_depth $07, $02 ; 1D48 lookup
    grammar_option $3D        ; 1D4A lookup
    grammar_call $1A14        ; 1D4B lookup
    grammar_option $2C        ; 1D4D lookup
    grammar_argument_depth $05, $93 ; 1D4E lookup
    grammar_call $1A14        ; 1D50 lookup
    grammar_action $05        ; 1D52 lookup
    grammar_option $2C        ; 1D53 lookup
    grammar_argument_depth $05, $94 ; 1D54 descriptor · fortran-primes
    grammar_call $1A14        ; 1D56 descriptor · fortran-primes
    grammar_action $06        ; 1D58 descriptor · fortran-primes
    grammar_action $02        ; 1D59 lookup
    grammar_option $3D        ; 1D5A descriptor · common-scalar
    grammar_call $1C36        ; 1D5B descriptor · f-syntax-0
    grammar_action $01        ; 1D5D descriptor · f-syntax-0
    grammar_action $02        ; 1D5E descriptor · common-scalar
    grammar_call $1F00        ; 1D5F lookup
    grammar_argument_depth $02, $0B ; 1D61 lookup
    grammar_action $01        ; 1D63 lookup
    grammar_argument $01, $04 ; 1D64 descriptor · f-syntax-1
    grammar_argument $01, $05 ; 1D66 descriptor · f-syntax-1
    grammar_action $0F        ; 1D68 descriptor · f-syntax-1
    grammar_argument_depth $06, $06 ; 1D69 descriptor · f-syntax-1
    grammar_argument_depth $02, $02 ; 1D6B descriptor · f-syntax-1
    grammar_depth $03         ; 1D6D descriptor · f-syntax-1
    grammar_depth $0B         ; 1D6E descriptor · f-syntax-1
    grammar_option $28        ; 1D6F descriptor · f-syntax-1
    grammar_call $1D82        ; 1D70 descriptor · f-syntax-1
    grammar_action $03        ; 1D72 descriptor · computed-jump
    grammar_option $2C        ; 1D73 descriptor · computed-jump
    grammar_call $1D82        ; 1D74 descriptor · computed-jump
    grammar_action $04        ; 1D76 descriptor · computed-jump
    grammar_option $29        ; 1D77 descriptor · computed-jump
    grammar_option $2C        ; 1D78 descriptor · computed-jump
    grammar_depth $0D         ; 1D79 descriptor · computed-jump
    grammar_depth $05         ; 1D7A descriptor · computed-jump
    grammar_call $1EB4        ; 1D7B descriptor · computed-jump
    grammar_argument_depth $07, $02 ; 1D7D descriptor · computed-jump
    grammar_action $02        ; 1D7F descriptor · computed-jump
; p12-grammar-text-flip skips two records at $1D7C and $1D7E,
; then reads both bytes below in skip mode. This is the encoding
; of TABLE followed by RET elsewhere. No execution observed here.
    .byte $26, $3B            ; 1D80 skipped heads via $1D20
    grammar_call $1F00        ; 1D82 descriptor · f-syntax-1
    grammar_argument_depth $02, $0B ; 1D84 descriptor · computed-jump
    grammar_depth $0C         ; 1D86 descriptor · computed-jump
    grammar_action $02        ; 1D87 descriptor · computed-jump
    grammar_call $1D93        ; 1D88 descriptor · alias-b
    grammar_action $03        ; 1D8A descriptor · alias-b
    grammar_option $2C        ; 1D8B descriptor · alias-b
    grammar_argument_depth $05, $95 ; 1D8C descriptor · catalog-calibration2
    grammar_call $1D93        ; 1D8E descriptor · catalog-calibration2
    grammar_action $04        ; 1D90 descriptor · catalog-calibration2
    grammar_depth $0A         ; 1D91 descriptor · alias-b
    grammar_action $02        ; 1D92 descriptor · alias-b
    grammar_call $1EC6        ; 1D93 descriptor · alias-b
    grammar_argument_depth $06, $02 ; 1D95 descriptor · alias-b
    grammar_argument $01, $15 ; 1D97 descriptor · alias-b
    grammar_argument_depth $02, $11 ; 1D99 descriptor · alias-b
    grammar_call $1D5A        ; 1D9B descriptor · alias-b
    grammar_action $02        ; 1D9D descriptor · alias-b
    grammar_call $1DA9        ; 1D9E descriptor · common-scalar
    grammar_action $03        ; 1DA0 descriptor · common-scalar
    grammar_option $2C        ; 1DA1 descriptor · common-scalar
    grammar_argument_depth $05, $95 ; 1DA2 descriptor · statement-int
    grammar_call $1DA9        ; 1DA4 descriptor · statement-int
    grammar_action $04        ; 1DA6 descriptor · statement-int
    grammar_depth $0A         ; 1DA7 descriptor · common-scalar
    grammar_action $02        ; 1DA8 descriptor · common-scalar
    grammar_call $1EC6        ; 1DA9 descriptor · common-scalar
    grammar_argument_depth $06, $02 ; 1DAB descriptor · common-scalar
    grammar_argument $01, $05 ; 1DAD descriptor · common-scalar
    grammar_argument_depth $02, $11 ; 1DAF descriptor · common-scalar
    grammar_call $1D5A        ; 1DB1 descriptor · common-scalar
    grammar_action $02        ; 1DB3 descriptor · common-scalar
    grammar_option $28        ; 1DB4 lookup
    grammar_argument_depth $05, $CD ; 1DB5 lookup
    grammar_call $1AF0        ; 1DB7 lookup
    grammar_option $29        ; 1DB9 lookup
    grammar_action $01        ; 1DBA lookup
    grammar_call $1DBE        ; 1DBB lookup
    grammar_action $02        ; 1DBD lookup
    grammar_argument_depth $07, $04 ; 1DBE lookup
    grammar_action $05        ; 1DC0 lookup
    grammar_action $06        ; 1DC1 lookup
    grammar_argument_depth $08, $16 ; 1DC2 lookup
    grammar_argument_depth $04, $0E ; 1DC4 lookup
    grammar_action $01        ; 1DC6 lookup
    grammar_action $05        ; 1DC7 lookup
    grammar_action $06        ; 1DC8 lookup
    grammar_argument_depth $07, $02 ; 1DC9 lookup
    grammar_action $02        ; 1DCB lookup
    grammar_call $1EB4        ; 1DCC lookup
    grammar_action $05        ; 1DCE lookup
    grammar_argument_depth $07, $09 ; 1DCF lookup
    grammar_argument_depth $06, $0F ; 1DD1 descriptor · external-call · argument in CALL F after EXTERNAL F
    grammar_action $06        ; 1DD3 descriptor · external-call
    grammar_argument_depth $07, $05 ; 1DD4 lookup
    grammar_argument_depth $08, $07 ; 1DD6 lookup
    grammar_call $1AA7        ; 1DD8 lookup
    grammar_action $02        ; 1DDA lookup
    grammar_call $1DE5        ; 1DDB lookup
    grammar_action $03        ; 1DDD lookup
    grammar_option $2C        ; 1DDE lookup
    grammar_argument_depth $05, $96 ; 1DDF descriptor · format-reversion
    grammar_call $1DE5        ; 1DE1 descriptor · format-reversion
    grammar_action $04        ; 1DE3 descriptor · format-reversion
    grammar_action $02        ; 1DE4 lookup
    grammar_option $28        ; 1DE5 lookup
    grammar_call $1E0A        ; 1DE6 descriptor · catalog-calibration2
    grammar_option $29        ; 1DE8 descriptor · catalog-calibration2
    grammar_action $01        ; 1DE9 descriptor · catalog-calibration2
    grammar_call $1DED        ; 1DEA lookup
    grammar_action $02        ; 1DEC lookup
    grammar_argument $02, $81 ; 1DED lookup
    grammar_depth $06         ; 1DEF lookup
    grammar_call $1EBB        ; 1DF0 lookup
    grammar_call $1DFB        ; 1DF2 lookup
    grammar_action $01        ; 1DF4 lookup
    grammar_depth $06         ; 1DF5 lookup
    grammar_call $1EB4        ; 1DF6 lookup
    grammar_call $1DFB        ; 1DF8 lookup
    grammar_action $02        ; 1DFA lookup
    grammar_option $28        ; 1DFB lookup
    grammar_argument_depth $05, $CD ; 1DFC lookup
    grammar_call $1AF0        ; 1DFE lookup

; Focus · Translation 8 · Compare the page offsets used by each language.
.org $1E00
    grammar_option $29        ; 1E00 lookup
    grammar_action $01        ; 1E01 lookup
    grammar_argument_depth $07, $03 ; 1E02 lookup
    grammar_action $01        ; 1E04 descriptor · format-reversion
    grammar_action $05        ; 1E05 lookup
    grammar_action $06        ; 1E06 lookup
    grammar_argument_depth $07, $02 ; 1E07 lookup
    grammar_action $02        ; 1E09 lookup
; Implied DO list. Emit $CF and parse the first item. The optional
; additional items use $96 at $1E16. End the list with $97 and
; parse the index control at $1D46. Follow io-pair and io-inner.
    grammar_argument_depth $05, $CF ; 1E0A descriptor · catalog-calibration2
    grammar_depth $03         ; 1E0C descriptor · catalog-calibration2
    grammar_call $1DE5        ; 1E0D descriptor · catalog-calibration2
    grammar_option $2C        ; 1E0F descriptor · catalog-calibration2
    grammar_argument_depth $05, $96 ; 1E10 descriptor · catalog-calibration2
    grammar_action $03        ; 1E12 descriptor · catalog-calibration2
    grammar_call $1E1F        ; 1E13 descriptor · catalog-calibration2
    grammar_option $2C        ; 1E15 descriptor · io-pair
    grammar_argument_depth $05, $96 ; 1E16 descriptor · io-pair
    grammar_action $04        ; 1E18 descriptor · io-pair
    grammar_argument_depth $05, $97 ; 1E19 descriptor · catalog-calibration2
    grammar_depth $05         ; 1E1B descriptor · catalog-calibration2
    grammar_call $1D46        ; 1E1C descriptor · catalog-calibration2
    grammar_action $02        ; 1E1E descriptor · catalog-calibration2
; A parenthesized item can call the same list grammar recursively.
    grammar_option $28        ; 1E1F descriptor · catalog-calibration2
    grammar_call $1E0A        ; 1E20 descriptor · io-inner
    grammar_option $29        ; 1E22 descriptor · io-inner
    grammar_action $01        ; 1E23 descriptor · io-inner
    grammar_action $07        ; 1E24 descriptor · catalog-calibration2
    grammar_call $1EC6        ; 1E25 descriptor · catalog-calibration2
    grammar_call $1DFB        ; 1E27 descriptor · catalog-calibration2
    grammar_option $2C        ; 1E29 descriptor · catalog-calibration2
; After the trial, use the expression route for a further item.
    grammar_action $08        ; 1E2A descriptor · io-pair
    grammar_call $1DED        ; 1E2B descriptor · io-pair
    grammar_action $02        ; 1E2D descriptor · io-pair
    grammar_option $ED        ; 1E2E lookup
    grammar_depth $03         ; 1E2F lookup
    grammar_argument $01, $03 ; 1E30 lookup
    grammar_call $1E37        ; 1E32 lookup
    grammar_depth $05         ; 1E34 lookup
    grammar_option $29        ; 1E35 lookup
    grammar_action $02        ; 1E36 lookup
    grammar_action $03        ; 1E37 lookup
    grammar_option $2F        ; 1E38 lookup
    grammar_argument_depth $05, $C3 ; 1E39 descriptor · format-slash · encode slash as $C3 before 4075 in format-slash
    grammar_action $04        ; 1E3B descriptor · format-slash
    grammar_call $1E43        ; 1E3C lookup
    grammar_action $03        ; 1E3E lookup
    grammar_call $1E43        ; 1E3F lookup
    grammar_action $04        ; 1E41 descriptor · edit-format
    grammar_action $02        ; 1E42 lookup
    grammar_call $1E50        ; 1E43 lookup
    grammar_action $03        ; 1E45 lookup
    grammar_option $2C        ; 1E46 lookup
    grammar_call $1E50        ; 1E47 descriptor · edit-format
    grammar_action $04        ; 1E49 descriptor · edit-format
    grammar_action $03        ; 1E4A lookup
    grammar_option $2F        ; 1E4B lookup
    grammar_argument_depth $05, $C3 ; 1E4C descriptor · edit-format · slash between I4 and F6.2 in edit-format
    grammar_action $04        ; 1E4E descriptor · edit-format
    grammar_action $02        ; 1E4F lookup
    grammar_option $27        ; 1E50 lookup
    grammar_call $1EAD        ; 1E51 descriptor · catalog-boiler
    grammar_option $27        ; 1E53 descriptor · catalog-boiler
    grammar_action $01        ; 1E54 descriptor · catalog-boiler
    grammar_call $1EF2        ; 1E55 lookup
    grammar_call $1E60        ; 1E57 descriptor · format-reversion
    grammar_action $01        ; 1E59 descriptor · format-reversion
    grammar_action $0F        ; 1E5A lookup
    grammar_call $1E69        ; 1E5B lookup
    grammar_action $02        ; 1E5D lookup

; observed · Read a byte for I/O lists and shared names at the offset in ACC
; Contract · With ACC holding the offset into page $1E,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the recursive call at $1E20 in io-inner.
read_io_list_grammar:
    TABLE                     ; 1E5E ТАБ
    RET                       ; 1E5F ВВ
    grammar_option $48        ; 1E60 descriptor · format-reversion
    grammar_depth $09         ; 1E61 descriptor · edit-format
    grammar_depth $02         ; 1E62 descriptor · edit-format
    grammar_call $1E9D        ; 1E63 descriptor · edit-format
    grammar_action $01        ; 1E65 descriptor · edit-format
    grammar_call $1E69        ; 1E66 descriptor · format-reversion
    grammar_action $02        ; 1E68 descriptor · format-reversion
    grammar_option $58        ; 1E69 lookup
    grammar_argument_depth $05, $C7 ; 1E6A descriptor · edit-format · X record
    grammar_depth $02         ; 1E6C descriptor · edit-format
    grammar_action $01        ; 1E6D descriptor · edit-format
    grammar_argument $02, $03 ; 1E6E lookup
    grammar_option $28        ; 1E70 lookup
    grammar_argument_depth $05, $C0 ; 1E71 descriptor · edit-format · inner opening parenthesis
    grammar_depth $02         ; 1E73 descriptor · edit-format
    grammar_argument $01, $83 ; 1E74 descriptor · edit-format
    grammar_call $1E37        ; 1E76 descriptor · edit-format
    grammar_argument $01, $03 ; 1E78 descriptor · edit-format
    grammar_option $29        ; 1E7A descriptor · edit-format
    grammar_argument_depth $05, $C1 ; 1E7B descriptor · edit-format · inner closing parenthesis
    grammar_action $01        ; 1E7D descriptor · edit-format
    grammar_option $49        ; 1E7E lookup
    grammar_depth $09         ; 1E7F descriptor · format-zero-field
    grammar_depth $02         ; 1E80 descriptor · format-zero-field
    grammar_argument_depth $04, $07 ; 1E81 descriptor · format-zero-field
    grammar_call $1EF2        ; 1E83 descriptor · format-zero-field
    grammar_argument_depth $04, $08 ; 1E85 descriptor · format-zero-field
    grammar_action $01        ; 1E87 descriptor · format-zero-field
    grammar_action $00        ; 1E88 lookup
    .byte $45, $46            ; 1E89 lookup
    grammar_depth $09         ; 1E8B lookup
    grammar_depth $02         ; 1E8C lookup
    grammar_argument_depth $04, $07 ; 1E8D lookup
    grammar_call $1EF2        ; 1E8F lookup
    grammar_argument_depth $04, $08 ; 1E91 lookup
    grammar_option $2E        ; 1E93 lookup
    grammar_argument_depth $05, $C4 ; 1E94 lookup
    grammar_argument_depth $04, $07 ; 1E96 lookup
    grammar_call $1F26        ; 1E98 lookup
    grammar_argument_depth $04, $08 ; 1E9A lookup
    grammar_action $02        ; 1E9C lookup
    grammar_action $09        ; 1E9D descriptor · edit-format
    grammar_action $03        ; 1E9E descriptor · edit-format
    grammar_call $1EA8        ; 1E9F descriptor · edit-format
    grammar_argument $00, $01 ; 1EA1 descriptor · edit-format
    grammar_action $01        ; 1EA3 descriptor · edit-format
    grammar_option $21        ; 1EA4 descriptor · edit-format
    .byte $84                  ; 1EA5 lookup via $1E5E
    grammar_action $0A        ; 1EA6 descriptor · edit-format
    grammar_action $02        ; 1EA7 descriptor · edit-format
    grammar_option $3B        ; 1EA8 descriptor · edit-format
    .byte $81                  ; 1EA9 lookup via $1E5E
    grammar_call $1778        ; 1EAA descriptor · edit-format
    grammar_action $02        ; 1EAC descriptor · edit-format
    grammar_action $03        ; 1EAD descriptor · quoted-text
    grammar_option $3B        ; 1EAE descriptor · quoted-text
    .byte $81                 ; 1EAF lookup
    grammar_call $177D        ; 1EB0 descriptor · quoted-text
    grammar_action $04        ; 1EB2 descriptor · quoted-text
    grammar_action $02        ; 1EB3 descriptor · quoted-text
    grammar_call $1EC6        ; 1EB4 lookup
    grammar_argument_depth $06, $0F ; 1EB6 lookup
    grammar_argument_depth $02, $00 ; 1EB8 lookup
    grammar_action $02        ; 1EBA lookup
    grammar_call $1EC6        ; 1EBB lookup
    grammar_argument_depth $06, $02 ; 1EBD lookup
    grammar_argument $01, $82 ; 1EBF lookup
    grammar_argument_depth $02, $00 ; 1EC1 lookup
    grammar_argument_depth $08, $07 ; 1EC3 lookup
    grammar_action $02        ; 1EC5 lookup
; Name grammar. $0E clears $43. $0F counts the initial letter
; and each later digit ($1ED1) or letter ($1ED5). The latter two
; positions print as 4321 and 4325 on overflow.
    grammar_option $20        ; 1EC6 lookup
    grammar_action $01        ; 1EC7 end the skip in mode one
    grammar_action $09        ; 1EC8 save translation cursors on a match
    grammar_action $0E        ; 1EC9 clear the count via $2440 or skip via $23BB
    grammar_call $1EDB        ; 1ECA lookup
    grammar_action $0F        ; 1ECC lookup
    grammar_action $03        ; 1ECD lookup
    grammar_action $00        ; 1ECE lookup
    .byte $30                 ; 1ECF lookup
    .byte $39                 ; 1ED0 lookup
    grammar_action $0F        ; 1ED1 descriptor · catalog-calibration2
    grammar_action $01        ; 1ED2 descriptor · catalog-calibration2
    grammar_call $1F16        ; 1ED3 lookup
    grammar_action $0F        ; 1ED5 lookup
    grammar_action $04        ; 1ED6 lookup
    grammar_action $0A        ; 1ED7 lookup
    grammar_argument $01, $02 ; 1ED8 lookup
    grammar_action $02        ; 1EDA lookup
; Try the initial I–N range before the general letter rule.
; The argument at $1EE3 differs by $10 from $1EEE.
    grammar_action $00        ; 1EDB lookup
    .byte $49                 ; 1EDC lookup
    .byte $4E                 ; 1EDD lookup
    grammar_action $05        ; 1EDE lookup
    grammar_argument $02, $80 ; 1EDF lookup
    grammar_argument $01, $04 ; 1EE1 lookup
    grammar_argument $01, $05 ; 1EE3 lookup
    grammar_action $06        ; 1EE5 lookup
    grammar_action $01        ; 1EE6 lookup
    grammar_call $1F16        ; 1EE7 lookup
    grammar_action $05        ; 1EE9 lookup
    grammar_argument $02, $80 ; 1EEA lookup
    grammar_argument $01, $04 ; 1EEC lookup
    grammar_argument $01, $15 ; 1EEE lookup
    grammar_action $06        ; 1EF0 lookup
    grammar_action $02        ; 1EF1 lookup
    grammar_action $0E        ; 1EF2 lookup
    grammar_action $00        ; 1EF3 lookup
    .byte $31                 ; 1EF4 lookup
    .byte $39                 ; 1EF5 lookup
    grammar_argument $00, $02 ; 1EF6 lookup
    grammar_action $03        ; 1EF8 lookup
    grammar_action $00        ; 1EF9 lookup
    .byte $30, $39            ; 1EFA lookup
    grammar_argument $00, $02 ; 1EFC lookup
    grammar_action $04        ; 1EFE lookup
    grammar_action $02        ; 1EFF lookup

; Focus · Translation 9 · Separate grammar reads from the pointer-copy helper.
.org $1F00
; FORTRAN statement number. Start at 1–9, repeat 0–9. The
; sixteenth digit fails at $1F0C, offset $090C or octal 4414.
    grammar_option $20        ; 1F00 lookup
    .byte $81                 ; 1F01 lookup
    grammar_action $09        ; 1F02 lookup
    grammar_action $0E        ; 1F03 lookup
    grammar_action $00        ; 1F04 lookup
    .byte $31, $39            ; 1F05 lookup
    grammar_action $0F        ; 1F07 lookup
    grammar_action $03        ; 1F08 lookup
    grammar_action $00        ; 1F09 lookup
    .byte $30                 ; 1F0A lookup
    .byte $39                 ; 1F0B lookup
    grammar_action $0F        ; 1F0C descriptor · edit-label-pair
    grammar_action $04        ; 1F0D descriptor · edit-label-pair
    grammar_action $0A        ; 1F0E lookup
    grammar_argument_depth $06, $07 ; 1F0F lookup
    grammar_argument $01, $04 ; 1F11 lookup
    grammar_argument $01, $05 ; 1F13 lookup
    grammar_action $02        ; 1F15 lookup
; Letter intervals include Й ($6A) and У ($75). Ъ at $5F
; is outside both intervals.
    grammar_action $00        ; 1F16 lookup
    .byte $41                 ; 1F17 lookup
    .byte $5A                 ; 1F18 lookup
    grammar_action $01        ; 1F19 lookup
    grammar_action $00        ; 1F1A lookup
    .byte $60, $7E            ; 1F1B second letter interval, inclusive
    grammar_action $02        ; 1F1D descriptor · bridge-af-late
    grammar_option $20        ; 1F1E descriptor · common-single
    .byte $81                 ; 1F1F lookup via $1F34
    grammar_depth $01         ; 1F20 descriptor · common-single
    grammar_action $09        ; 1F21 descriptor · common-single
    grammar_call $1B3E        ; 1F22 descriptor · common-single
    grammar_action $0A        ; 1F24 descriptor · common-single
    grammar_action $02        ; 1F25 descriptor · common-single
    grammar_call $1EF2        ; 1F26 lookup
    grammar_action $01        ; 1F28 lookup
    grammar_option $30        ; 1F29 descriptor · format-no-places
    grammar_action $02        ; 1F2A descriptor · format-no-places
    grammar_call $1EC6        ; 1F2B lookup
    grammar_argument $01, $04 ; 1F2D lookup
    grammar_argument $01, $05 ; 1F2F lookup
    grammar_argument_depth $06, $07 ; 1F31 lookup
    grammar_action $02        ; 1F33 lookup

; observed · Read a byte for character ranges at the offset in ACC
; Contract · With ACC holding the offset into page $1F,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the two letter intervals at $1F16 in bridge-af-late.
read_character_grammar:
    TABLE                     ; 1F34 ТАБ
    RET                       ; 1F35 ВВ

; Entry · ACC zero. Test the device left selected by the caller. A clear ready bit reports 0143 and returns W1 set. Otherwise skip rewind for the beginning marker in A1. After motion stops delay one interval and retest ready. Use A1, A4…A7 and B0. Preserve A0 and A2 on success.
rewind_if_needed:
    CALL test_drive_ready     ; 1F36 ПВ
    BW1 return_rewind_status  ; 1F38 УП1
    ADD drive_flags           ; 1F3A +А
    ANDI start_marker_mask    ; 1F3B ∧
    BNW1 settle_drive         ; 1F3D УП0
    ADDI rewind_motion        ; 1F3F +С
    CALL send_tape_motion     ; 1F41 ПВ

; Entry · Repeat status $0F while bit three is set on IN. No count limit. This loop tests motion alone. Readiness is checked after the delay.
wait_for_rewind:
    ADDI drive_status_command ; 1F43 +С
    IO                        ; 1F45 Вызов
    XCHG                      ; 1F46 Обмен
    ANDI drive_moving_mask    ; 1F47 ∧
    BNW1 wait_for_rewind      ; 1F49 УП0

settle_drive:
    ADDK 1                    ; 1F4B +К
    CALL transfer_delay       ; 1F4C ПВ
    CALL test_drive_ready     ; 1F4E ПВ

return_rewind_status:
    RET                       ; 1F50 ВВ

; Entry · Test IN after $0F, ignoring the reply code. Bit zero set returns ACC zero, W1 clear, leaving the full input in A1. Otherwise report 0143 and return W1 set with A3 = 1. After a checksum write error the selected device is the CRT and IN stays zero in the model.
test_drive_ready:
    ADDI drive_status_command ; 1F51 +С
    IO                        ; 1F53 Вызов
    XCHG                      ; 1F54 Обмен · move the status code to OUT, read IN instead
    ST drive_flags            ; 1F55 ↑А
    ADD drive_flags           ; 1F56 +А
    ANDI drive_ready_mask     ; 1F57 ∧
    BNW1 return_device_reply  ; 1F59 УП0
    CALL report_tape_offline  ; 1F5B ПВ

return_device_reply:
    RET                       ; 1F5D ВВ

; Entry · Send ACC on OUT using command $0B without reselecting a device. For the cassette zero or four stop or start writing, eight or twelve stop or start playback, fifteen rewinds. Return ACC zero, reply in B0 and flags from IO. Preserve A and PAGE.
send_tape_motion:
    XCHG                      ; 1F5E Обмен
    ST B0                     ; 1F5F ↑В
    ADDI motion_command       ; 1F60 +С
    IO                        ; 1F62 Вызов · in p12-end-sum the last three calls go to device five
    ST B0                     ; 1F63 ↑В
    RET                       ; 1F64 ВВ
; Only changed blocks reach these bytes in the recordings.
; COMMON skips $1F66, $1F68 and $1F6B. Three different contexts
; instead enter at exactly those bytes. See trainer-grammar-faults.md.
    .byte $80                 ; 1F65 skipped action zero advances twice
    .byte $31                 ; 1F66 option after a changed return from END
    .byte $0C                 ; 1F67 skipped call advances twice
    fault_cursor $00, $3B     ; 1F68 after F6.1) read $163B, second byte also a skipped head
    .byte $80                 ; 1F6A skipped action zero advances twice
    fault_cursor $11, $FE     ; 1F6B after Ъ, $164C takes $165F, second byte also a skipped head
    .byte $3B                 ; 1F6D skipped option via $1F34

; Contract · From $2F8A select П9 and copy pointer ten to four. Load A3 from $43. The caller writes that many $A2 markers, starting at $00D4 in pass-label. Return at $1F76 with ACC zero.
open_label_marker_span:
    ADDI (10 << 4) | 4        ; 1F6E +С · label-scalar
    BANK                      ; 1F70 УСП · label-scalar
    CALL copy_pointer         ; 1F71 ПВ · label-scalar
.scope
.reg markers_left, A3
    ADD [expression_state]    ; 1F73 +Я · label-scalar
    ST markers_left           ; 1F75 ↑А · label-scalar
.endscope
    RET                       ; 1F76 ВВ · label-scalar
    grammar_action $07        ; 1F77 lookup
    grammar_call $1EC6        ; 1F78 lookup
    grammar_option $5B        ; 1F7A lookup
    grammar_action $08        ; 1F7B lookup
    grammar_call $1974        ; 1F7C lookup
    grammar_action $01        ; 1F7E lookup
    grammar_call $196D        ; 1F7F lookup
    grammar_action $02        ; 1F81 lookup

; Observed from $2D26. See a-reference.
; Entry · Select pointer twelve from five, increment $7E:$7F and fetch the addressed control byte. If selector_count.low is at least the control byte’s low nibble at the comma, dispatch via $1F99 to report the source position. Otherwise continue at $1F9A.
check_formal_limit:
    ADDI $5C                  ; 1F82 +С
    BANK                      ; 1F84 УСП
    CALL copy_pointer         ; 1F85 ПВ
    ADDI $7F                  ; 1F87 +С
    BANK                      ; 1F89 УСП
    CALL increment_pointer    ; 1F8A ПВ
    ADDI $7E                  ; 1F8C +С
    BANK                      ; 1F8E УСП
    CALL read_pointed_byte    ; 1F8F ПВ
.scope
.reg formal_control, A5
    ST formal_control         ; 1F91 ↑А
    ADD [selector_count]      ; 1F92 +Я
    SUB.L formal_control      ; 1F94 −МА
    BNW1 advance_to_next_formal ; 1F95 УП0
.endscope
    DISPATCH $2E              ; 1F97 ПК · argument-comma
    .byte lo(report_grammar_position) ; 1F99 dispatch offset from $1F97

; Entry · Add three to pointer four. Dispatch back to П9 to scan
;   for the next formal. A comma leaves four in the heading, a spelled
;   separator can leave it on the patch in the call.
advance_to_next_formal:
    ADDI (4 << 4) | 3         ; 1F9A +С
    BANK                      ; 1F9C УСП
    CALL advance_pointer_by_digit ; 1F9D ПВ
    DISPATCH $2D              ; 1F9F ПК
    .byte lo(scan_formal_tag) ; 1FA1 dispatch offset from $1F9F

; observed · Return $44 with bit four cleared
mask_control_bit_four:
    ADD [control_flags]       ; 1FA2 +Я
    ANDI $EF                  ; 1FA4 ∧
    RET                       ; 1FA6 ВВ

push_and_clear_workspace_mode:
    ADDI $79                  ; 1FA7 +С
    BANK                      ; 1FA9 УСП
    CALL push_pair            ; 1FAA ПВ
    ST [workspace_mode]       ; 1FAC ↑Я
    RET                       ; 1FAE ВВ

; Contract · From $091D scan backward in the digit group with A0. Return via $1FB3 if every tested pair is zero. Otherwise reload the cutoff from B2, then use $1FB8 to resume at $0920. A0, A2 and flags change.
find_fraction_tail:
    CALL scan_for_nonzero     ; 1FAF ПВ
    BNW1 .adjust_digit_index  ; 1FB1 УП0
    RET                       ; 1FB3 ВВ

.adjust_digit_index:
    CALL adjust_digit_index   ; 1FB4 ПВ · trainer-966
    DISPATCH $09              ; 1FB6 ПК · trainer-966
    .byte $20                 ; 1FB8 dispatch offset via $1FB6

.scope
.reg pair_cursor, A0
; Contract · With ACC zero, scan the current page backwards from A0. Return on a nonzero byte with W1 clear or at a group boundary with W1 set.
scan_for_nonzero:
    ADD [pair_cursor]         ; 1FB9 +(А)
    XORI $00                  ; 1FBA ДС
    BW1 retreat_scan_pointer  ; 1FBC УП1
    RET                       ; 1FBE ВВ · trainer-966

; After decrement, adding one tests the old low nibble. A carry means
; the old pointer ended in zero. Stop before reading the previous group.
; Contract · Predecrement A0 with ACC zero, then scan within the same 16-byte group. A0 keeps the final offset. Both exits clear ACC.
retreat_scan_pointer:
    ADD pair_cursor           ; 1FBF +А
    SUBK.ST 1                 ; 1FC0 −К↑
    ADD pair_cursor           ; 1FC1 +А
    ADDK 1                    ; 1FC2 +К
    BNW1 scan_for_nonzero     ; 1FC3 УП0
    RET                       ; 1FC5 ВВ

.endscope

; Compare an immediately ready printer with a busy one.
.scope
.reg pending_byte, B0
.reg poll_low, B1
.reg command_bias, B4
.equ poll_high_limit, $A8
; The cold start at $0001 and a failure at $0C3B clear printer_state.
; Contract · From $0C22 in П10 with ACC zero, B0 the output byte and B4 zero for CRT or one for printer. Full carry on zero minus B4 bypasses printer setup. Otherwise use state $86 and commands one and four to choose B4. B1 is scratch. Return zero at $1FFD without changing page or bank.
prepare_printer_command:
    SUB command_bias          ; 1FC6 −В
    BW2 finish_printer_selection ; 1FC7 УП2

; Entry · Read printer_state. Zero initializes the device. One keeps the bias. Two counts ready replies. The initial poll at $1FD4 fixes this choice until an error or restart.
route_printer_state:
    ADD [printer_state]       ; 1FC9 +Я
    DISPATCH $1F              ; 1FCB ПК
    .byte lo(initialize_printer) ; 1FCD dispatch offset from $1FCB
    .byte lo(finish_printer_selection) ; 1FCE no initial ready reply
    .byte lo(count_ready_replies) ; 1FCF dispatch offset from $1FCB

; Entry · Send initialization command one and seed poll_low from its reply. Query immediately. Only reply two takes both increments and selects state two. Busy and fault both choose one. $0C25 distinguishes them.
initialize_printer:
    ADDK 1                    ; 1FD0 +К
    IO                        ; 1FD1 Вызов
    ST poll_low               ; 1FD2 ↑В
    ADDK query_ready          ; 1FD3 +К
    IO                        ; 1FD4 Вызов
    XORI $02                  ; 1FD5 ДС
    BNW1 store_printer_state  ; 1FD7 УП0
    ADDK 1                    ; 1FD9 +К

store_printer_state:
    ADDK 1                    ; 1FDA +К
    ST [printer_state]        ; 1FDB ↑Я
    JMP route_printer_state   ; 1FDD БП

; Entry · In state two poll command four. While ready, count up in command_bias:poll_low. B1 overflow sets W2 and advances B4. A nonready reply branches to $1FF8 before incrementing either byte.
count_ready_replies:
    ADDK query_ready          ; 1FDF +К
    IO                        ; 1FE0 Вызов
    XORI $02                  ; 1FE1 ДС
    BNW1 select_printer_byte_command ; 1FE3 УП0
    ADD poll_low              ; 1FE5 +В
    ADDK.ST 1                 ; 1FE6 +К↑
    BW2 advance_ready_counter ; 1FE7 УП2
    JMP prepare_printer_command ; 1FE9 БП

; Entry · On each wrap of B1 increment B4. At $A8 send command one again, save the reply in B1 and use command nine. From $0100 this takes $A700 ready replies.
advance_ready_counter:
    ADD command_bias          ; 1FEB +В
    ADDK.ST 1                 ; 1FEC +К↑
    ADD command_bias          ; 1FED +В
    XORI poll_high_limit      ; 1FEE ДС
    BNW1 prepare_printer_command ; 1FF0 УП0
    ADDK 1                    ; 1FF2 +К
    IO                        ; 1FF3 Вызов
    ST poll_low               ; 1FF4 ↑В
clear_printer_command_bias:
    ST command_bias           ; 1FF5 ↑В
    JMP finish_printer_selection ; 1FF6 БП

; Entry · A nonready poll at $1FE3 clears ACC. Preserve the bias for CR and clear it for all other characters. With two busy polls per byte the bias is still one. See paper-list-first.
select_printer_byte_command:
    ADD pending_byte          ; 1FF8 +В
    XORI carriage_return      ; 1FF9 ДС
    BNW1 clear_printer_command_bias ; 1FFB УП0

; Entry · ACC zero. Return to $0C24 to poll for completion. B0 is unchanged. The write command at $0C36 is nine plus B4.
finish_printer_selection:
    RET                       ; 1FFD ВВ
.endscope
; A changed grammar return on X[1]:= reaches both bytes.
; $16C6 then reads the opcode at $1600 as an option.
    fault_cursor $00, $00     ; 1FFE p12-grammar-array-flip
