; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Translation pages, selectors and scanning
; =========================================

; Focus · Translation 7 · Inspect the selectors used by the page reader.
.org $1D00
    grammar_argument $02      ; 1D00 lookup
    .byte $04                 ; 1D01 lookup
    grammar_action $05        ; 1D02 lookup
    grammar_action $06        ; 1D03 lookup
    grammar_call $09          ; 1D04 lookup
    .byte $00                 ; 1D05 lookup via $1D20
    grammar_argument_depth $02 ; 1D06 lookup
    .byte $0B                 ; 1D07 lookup via $1D20
    grammar_option $2C        ; 1D08 lookup
    grammar_argument_depth $05 ; 1D09 lookup
    .byte $98                 ; 1D0A lookup via $1D20
    grammar_call $09          ; 1D0B lookup
    .byte $00                 ; 1D0C lookup via $1D20
    grammar_argument_depth $02 ; 1D0D lookup
    .byte $0B                 ; 1D0E lookup via $1D20
    grammar_option $2C        ; 1D0F lookup
    grammar_argument_depth $05 ; 1D10 lookup
    .byte $99                 ; 1D11 lookup via $1D20
    grammar_call $09          ; 1D12 lookup
    .byte $00                 ; 1D13 lookup via $1D20
    grammar_argument_depth $02 ; 1D14 lookup
    .byte $0B                 ; 1D15 lookup via $1D20
    grammar_action $05        ; 1D16 lookup
    grammar_option $20        ; 1D17 lookup
    .byte $86                 ; 1D18 lookup
    grammar_action $01        ; 1D19 lookup
    grammar_depth $03         ; 1D1A lookup
    grammar_call $06          ; 1D1B lookup
    .byte $B4                 ; 1D1C lookup
    grammar_argument_depth $04 ; 1D1D lookup
    .byte $09                 ; 1D1E lookup
    grammar_action $02        ; 1D1F lookup

; observed · Read the indexed byte on ROM page $1D
read_translation_table_7:
    TABLE                     ; 1D20 ТАБ
    RET                       ; 1D21 ВВ
    grammar_argument_depth $00 ; 1D22 lookup
    .byte $40                 ; 1D23 lookup
    grammar_call $09          ; 1D24 lookup
    .byte $00                 ; 1D25 lookup
    grammar_argument $01      ; 1D26 lookup
    .byte $24                 ; 1D27 lookup
    grammar_argument_depth $02 ; 1D28 lookup
    .byte $0B                 ; 1D29 lookup
    grammar_action $05        ; 1D2A lookup
    grammar_option $20        ; 1D2B lookup
    .byte $86                 ; 1D2C lookup
    grammar_depth $0A         ; 1D2D lookup
    grammar_call $07          ; 1D2E lookup
    .byte $46                 ; 1D2F lookup
    grammar_depth $0A         ; 1D30 lookup
    grammar_depth $03         ; 1D31 lookup
    grammar_depth $00         ; 1D32 lookup
    grammar_call $07          ; 1D33 lookup
    .byte $3D                 ; 1D34 lookup
    grammar_depth $08         ; 1D35 lookup
    grammar_argument_depth $04 ; 1D36 lookup
    .byte $09                 ; 1D37 lookup
    grammar_argument_depth $01 ; 1D38 lookup
    .byte $06                 ; 1D39 lookup
    grammar_argument_depth $04 ; 1D3A lookup
    .byte $05                 ; 1D3B lookup
    grammar_action $02        ; 1D3C lookup
    grammar_action $03        ; 1D3D lookup
    grammar_call $06          ; 1D3E lookup
    .byte $A5                 ; 1D3F lookup
    grammar_action $04        ; 1D40 lookup
    grammar_depth $0E         ; 1D41 lookup
    grammar_call $06          ; 1D42 lookup
    .byte $B4                 ; 1D43 lookup
    grammar_depth $0F         ; 1D44 lookup
    grammar_action $02        ; 1D45 lookup
    grammar_call $08          ; 1D46 lookup
    .byte $BB                 ; 1D47 lookup
    grammar_argument_depth $07 ; 1D48 lookup
    .byte $02                 ; 1D49 lookup
    grammar_option $3D        ; 1D4A lookup
    grammar_call $04          ; 1D4B lookup
    .byte $14                 ; 1D4C lookup
    grammar_option $2C        ; 1D4D lookup
    grammar_argument_depth $05 ; 1D4E lookup
    .byte $93                 ; 1D4F lookup
    grammar_call $04          ; 1D50 lookup
    .byte $14                 ; 1D51 lookup
    grammar_action $05        ; 1D52 lookup
    grammar_option $2C        ; 1D53 lookup
    .byte $B5                 ; 1D54 lookup
    .byte $94                 ; 1D55 lookup via $1D20
    .byte $04                 ; 1D56 lookup
    .byte $14                 ; 1D57 lookup via $1D20
    .byte $86                 ; 1D58 lookup
    grammar_action $02        ; 1D59 lookup
    grammar_option $3D        ; 1D5A descriptor · common-scalar
    .byte $06                 ; 1D5B lookup
    .byte $36                 ; 1D5C lookup via $1D20
    .byte $81                 ; 1D5D lookup
    grammar_action $02        ; 1D5E descriptor · common-scalar
    grammar_call $09          ; 1D5F lookup
    .byte $00                 ; 1D60 lookup
    grammar_argument_depth $02 ; 1D61 lookup
    .byte $0B                 ; 1D62 lookup
    grammar_action $01        ; 1D63 lookup
    .byte $91, $04, $91, $05, $8F, $B6, $06, $B2 ; 1D64 lookup via $1D20
    .byte $02, $A3, $AB, $28, $07, $82 ; 1D6C lookup via $1D20
    .byte $83, $2C            ; 1D72 unclassified
    .byte $07, $82, $84, $29, $2C, $AD, $A5, $08 ; 1D74 unclassified
    .byte $B4, $B7, $02, $82, $26, $3B ; 1D7C unclassified
    .byte $09, $00            ; 1D82 lookup via $1D20
    .byte $B2                 ; 1D84 lookup via $1D20
    .byte $0B                 ; 1D85 unclassified
    .byte $AC, $82            ; 1D86 lookup via $1D20
    grammar_call $07          ; 1D88 descriptor · alias-b
    .byte $93                 ; 1D89 lookup
    grammar_action $03        ; 1D8A descriptor · alias-b
    grammar_option $2C        ; 1D8B descriptor · alias-b
    .byte $B5                 ; 1D8C lookup
    .byte $95                 ; 1D8D lookup
    .byte $07                 ; 1D8E lookup
    .byte $93                 ; 1D8F lookup
    .byte $84                 ; 1D90 lookup
    grammar_depth $0A         ; 1D91 descriptor · alias-b
    grammar_action $02        ; 1D92 descriptor · alias-b
    grammar_call $08          ; 1D93 descriptor · alias-b
    .byte $C6                 ; 1D94 lookup
    grammar_argument_depth $06 ; 1D95 descriptor · alias-b
    .byte $02                 ; 1D96 lookup
    grammar_argument $01      ; 1D97 descriptor · alias-b
    .byte $15                 ; 1D98 lookup
    grammar_argument_depth $02 ; 1D99 descriptor · alias-b
    .byte $11                 ; 1D9A lookup
    grammar_call $07          ; 1D9B descriptor · alias-b
    .byte $5A                 ; 1D9C lookup
    grammar_action $02        ; 1D9D descriptor · alias-b
    grammar_call $07          ; 1D9E descriptor · common-scalar
    .byte $A9                 ; 1D9F lookup via $1D20
    grammar_action $03        ; 1DA0 descriptor · common-scalar
    grammar_option $2C        ; 1DA1 descriptor · common-scalar
    .byte $B5                 ; 1DA2 lookup via $1D20
    .byte $95                 ; 1DA3 unclassified
    .byte $07                 ; 1DA4 lookup via $1D20
    .byte $A9                 ; 1DA5 unclassified
    .byte $84                 ; 1DA6 lookup via $1D20
    grammar_depth $0A         ; 1DA7 descriptor · common-scalar
    grammar_action $02        ; 1DA8 descriptor · common-scalar
    grammar_call $08          ; 1DA9 descriptor · common-scalar
    .byte $C6                 ; 1DAA lookup via $1D20
    grammar_argument_depth $06 ; 1DAB descriptor · common-scalar
    .byte $02                 ; 1DAC lookup via $1D20
    grammar_argument $01      ; 1DAD descriptor · common-scalar
    .byte $05                 ; 1DAE lookup via $1D20
    grammar_argument_depth $02 ; 1DAF descriptor · common-scalar
    .byte $11                 ; 1DB0 lookup via $1D20
    grammar_call $07          ; 1DB1 descriptor · common-scalar
    .byte $5A                 ; 1DB2 lookup via $1D20
    grammar_action $02        ; 1DB3 descriptor · common-scalar
    grammar_option $28        ; 1DB4 lookup
    grammar_argument_depth $05 ; 1DB5 lookup
    .byte $CD                 ; 1DB6 lookup
    grammar_call $04          ; 1DB7 lookup
    .byte $F0                 ; 1DB8 lookup
    grammar_option $29        ; 1DB9 lookup
    grammar_action $01        ; 1DBA lookup
    grammar_call $07          ; 1DBB lookup
    .byte $BE                 ; 1DBC lookup
    grammar_action $02        ; 1DBD lookup
    grammar_argument_depth $07 ; 1DBE lookup
    .byte $04                 ; 1DBF lookup
    grammar_action $05        ; 1DC0 lookup
    grammar_action $06        ; 1DC1 lookup
    grammar_argument_depth $08 ; 1DC2 lookup
    .byte $16                 ; 1DC3 lookup
    grammar_argument_depth $04 ; 1DC4 lookup
    .byte $0E                 ; 1DC5 lookup
    grammar_action $01        ; 1DC6 lookup
    grammar_action $05        ; 1DC7 lookup
    grammar_action $06        ; 1DC8 lookup
    grammar_argument_depth $07 ; 1DC9 lookup
    .byte $02                 ; 1DCA lookup
    grammar_action $02        ; 1DCB lookup
    grammar_call $08          ; 1DCC lookup
    .byte $B4                 ; 1DCD lookup
    grammar_action $05        ; 1DCE lookup
    grammar_argument_depth $07 ; 1DCF lookup
    .byte $09                 ; 1DD0 lookup via $1D20
    grammar_argument_depth $06 ; 1DD1 descriptor · external-call
    .byte $0F                 ; 1DD2 $1DD1 argument in CALL F after EXTERNAL F
    grammar_action $06        ; 1DD3 descriptor · external-call
    grammar_argument_depth $07 ; 1DD4 lookup
    .byte $05                 ; 1DD5 lookup via $1D20
    grammar_argument_depth $08 ; 1DD6 lookup
    .byte $07                 ; 1DD7 lookup via $1D20
    grammar_call $04          ; 1DD8 lookup
    .byte $A7                 ; 1DD9 lookup via $1D20
    grammar_action $02        ; 1DDA lookup
    grammar_call $07          ; 1DDB lookup
    .byte $E5                 ; 1DDC lookup
    grammar_action $03        ; 1DDD lookup
    grammar_option $2C        ; 1DDE lookup
    grammar_argument_depth $05 ; 1DDF descriptor · format-reversion
    .byte $96                 ; 1DE0 lookup
    grammar_call $07          ; 1DE1 descriptor · format-reversion
    .byte $E5                 ; 1DE2 lookup
    grammar_action $04        ; 1DE3 descriptor · format-reversion
    grammar_action $02        ; 1DE4 lookup
    grammar_option $28        ; 1DE5 lookup
    .byte $08, $0A, $29, $81  ; 1DE6 lookup
    grammar_call $07          ; 1DEA lookup
    .byte $ED                 ; 1DEB lookup
    grammar_action $02        ; 1DEC lookup
    grammar_argument $02      ; 1DED lookup
    .byte $81                 ; 1DEE lookup
    grammar_depth $06         ; 1DEF lookup
    grammar_call $08          ; 1DF0 lookup
    .byte $BB                 ; 1DF1 lookup
    grammar_call $07          ; 1DF2 lookup
    .byte $FB                 ; 1DF3 lookup
    grammar_action $01        ; 1DF4 lookup
    grammar_depth $06         ; 1DF5 lookup
    grammar_call $08          ; 1DF6 lookup
    .byte $B4                 ; 1DF7 lookup
    grammar_call $07          ; 1DF8 lookup
    .byte $FB                 ; 1DF9 lookup
    grammar_action $02        ; 1DFA lookup
    grammar_option $28        ; 1DFB lookup
    grammar_argument_depth $05 ; 1DFC lookup
    .byte $CD                 ; 1DFD lookup
    grammar_call $04          ; 1DFE lookup
    .byte $F0                 ; 1DFF lookup

; Focus · Translation 8 · Compare the page offsets used by each language.
.org $1E00
    grammar_option $29        ; 1E00 lookup
    grammar_action $01        ; 1E01 lookup
    grammar_argument_depth $07 ; 1E02 lookup
    .byte $03                 ; 1E03 lookup
    grammar_action $01        ; 1E04 descriptor · format-reversion
    grammar_action $05        ; 1E05 lookup
    grammar_action $06        ; 1E06 lookup
    grammar_argument_depth $07 ; 1E07 lookup
    .byte $02                 ; 1E08 lookup
    grammar_action $02        ; 1E09 lookup
    .byte $B5, $CF, $A3, $07, $E5, $2C ; 1E0A lookup
    .byte $B5, $96, $83, $08, $1F, $2C, $B5 ; 1E10 lookup
    .byte $96                 ; 1E17 unclassified
    .byte $84, $B5, $97, $A5, $07, $46, $82, $28 ; 1E18 lookup
    .byte $08                 ; 1E20 lookup
    .byte $0A                 ; 1E21 unclassified
    .byte $29, $81, $87, $08, $C6, $07, $FB, $2C ; 1E22 lookup
    .byte $88, $07            ; 1E2A lookup
    .byte $ED                 ; 1E2C unclassified
    .byte $82                 ; 1E2D lookup
    grammar_option $ED        ; 1E2E lookup
    grammar_depth $03         ; 1E2F lookup
    grammar_argument $01      ; 1E30 lookup
    .byte $03                 ; 1E31 lookup
    grammar_call $08          ; 1E32 lookup
    .byte $37                 ; 1E33 lookup
    grammar_depth $05         ; 1E34 lookup
    grammar_option $29        ; 1E35 lookup
    grammar_action $02        ; 1E36 lookup
    grammar_action $03        ; 1E37 lookup
    grammar_option $2F        ; 1E38 lookup
    grammar_argument_depth $05 ; 1E39 descriptor · format-slash
    .byte $C3                 ; 1E3A $1E39 argument · encode slash as $C3 before 4075 in format-slash
    grammar_action $04        ; 1E3B descriptor · format-slash
    grammar_call $08          ; 1E3C lookup
    .byte $43                 ; 1E3D lookup
    grammar_action $03        ; 1E3E lookup
    grammar_call $08          ; 1E3F lookup
    .byte $43                 ; 1E40 lookup
    grammar_action $04        ; 1E41 descriptor · edit-format
    grammar_action $02        ; 1E42 lookup
    grammar_call $08          ; 1E43 lookup
    .byte $50                 ; 1E44 lookup
    grammar_action $03        ; 1E45 lookup
    grammar_option $2C        ; 1E46 lookup
    grammar_call $08          ; 1E47 descriptor · edit-format
    .byte $50                 ; 1E48 lookup
    grammar_action $04        ; 1E49 descriptor · edit-format
    grammar_action $03        ; 1E4A lookup
    grammar_option $2F        ; 1E4B lookup
    grammar_argument_depth $05 ; 1E4C descriptor · edit-format
    .byte $C3                 ; 1E4D $1E4C argument · slash between I4 and F6.2 in edit-format
    grammar_action $04        ; 1E4E descriptor · edit-format
    grammar_action $02        ; 1E4F lookup
    grammar_option $27        ; 1E50 lookup
    .byte $08, $AD            ; 1E51 lookup
    .byte $27, $81            ; 1E53 lookup
    grammar_call $08          ; 1E55 lookup
    .byte $F2                 ; 1E56 lookup
    grammar_call $08          ; 1E57 descriptor · format-reversion
    .byte $60                 ; 1E58 lookup
    grammar_action $01        ; 1E59 descriptor · format-reversion
    grammar_action $0F        ; 1E5A lookup
    grammar_call $08          ; 1E5B lookup
    .byte $69                 ; 1E5C lookup
    grammar_action $02        ; 1E5D lookup

; observed · Read the indexed byte on ROM page $1E
read_translation_table_8:
    TABLE                     ; 1E5E ТАБ
    RET                       ; 1E5F ВВ
    grammar_option $48        ; 1E60 descriptor · format-reversion
    grammar_depth $09         ; 1E61 descriptor · edit-format
    grammar_depth $02         ; 1E62 descriptor · edit-format
    grammar_call $08          ; 1E63 descriptor · edit-format
    .byte $9D                  ; 1E64 lookup via $1E5E
    grammar_action $01        ; 1E65 descriptor · edit-format
    grammar_call $08          ; 1E66 descriptor · format-reversion
    .byte $69                 ; 1E67 lookup
    grammar_action $02        ; 1E68 descriptor · format-reversion
    grammar_option $58        ; 1E69 lookup
    grammar_argument_depth $05 ; 1E6A descriptor · edit-format
    .byte $C7                 ; 1E6B $1E6A argument · X record
    grammar_depth $02         ; 1E6C descriptor · edit-format
    grammar_action $01        ; 1E6D descriptor · edit-format
    grammar_argument $02      ; 1E6E lookup
    .byte $03                 ; 1E6F lookup
    grammar_option $28        ; 1E70 lookup
    grammar_argument_depth $05 ; 1E71 descriptor · edit-format
    .byte $C0                 ; 1E72 $1E71 argument · inner opening parenthesis
    grammar_depth $02         ; 1E73 descriptor · edit-format
    grammar_argument $01      ; 1E74 descriptor · edit-format
    .byte $83                  ; 1E75 lookup via $1E5E
    grammar_call $08          ; 1E76 descriptor · edit-format
    .byte $37                  ; 1E77 lookup via $1E5E
    grammar_argument $01      ; 1E78 descriptor · edit-format
    .byte $03                  ; 1E79 lookup via $1E5E
    grammar_option $29        ; 1E7A descriptor · edit-format
    grammar_argument_depth $05 ; 1E7B descriptor · edit-format
    .byte $C1                 ; 1E7C $1E7B argument · inner closing parenthesis
    grammar_action $01        ; 1E7D descriptor · edit-format
    grammar_option $49        ; 1E7E lookup
    grammar_depth $09         ; 1E7F descriptor · format-zero-field
    grammar_depth $02         ; 1E80 descriptor · format-zero-field
    grammar_argument_depth $04 ; 1E81 descriptor · format-zero-field
    .byte $07                 ; 1E82 lookup via $1E5E
    grammar_call $08          ; 1E83 descriptor · format-zero-field
    .byte $F2                 ; 1E84 lookup via $1E5E
    grammar_argument_depth $04 ; 1E85 descriptor · format-zero-field
    .byte $08                 ; 1E86 lookup via $1E5E
    grammar_action $01        ; 1E87 descriptor · format-zero-field
    grammar_action $00        ; 1E88 lookup
    .byte $45, $46            ; 1E89 lookup
    grammar_depth $09         ; 1E8B lookup
    grammar_depth $02         ; 1E8C lookup
    grammar_argument_depth $04 ; 1E8D lookup
    .byte $07                 ; 1E8E lookup
    grammar_call $08          ; 1E8F lookup
    .byte $F2                 ; 1E90 lookup
    grammar_argument_depth $04 ; 1E91 lookup
    .byte $08                 ; 1E92 lookup
    grammar_option $2E        ; 1E93 lookup
    grammar_argument_depth $05 ; 1E94 lookup
    .byte $C4                 ; 1E95 lookup
    grammar_argument_depth $04 ; 1E96 lookup
    .byte $07                 ; 1E97 lookup
    grammar_call $09          ; 1E98 lookup
    .byte $26                 ; 1E99 lookup
    grammar_argument_depth $04 ; 1E9A lookup
    .byte $08                 ; 1E9B lookup
    grammar_action $02        ; 1E9C lookup
    grammar_action $09        ; 1E9D descriptor · edit-format
    grammar_action $03        ; 1E9E descriptor · edit-format
    grammar_call $08          ; 1E9F descriptor · edit-format
    .byte $A8                  ; 1EA0 lookup via $1E5E
    grammar_argument $00      ; 1EA1 descriptor · edit-format
    .byte $01                  ; 1EA2 lookup via $1E5E
    grammar_action $01        ; 1EA3 descriptor · edit-format
    grammar_option $21        ; 1EA4 descriptor · edit-format
    .byte $84                  ; 1EA5 lookup via $1E5E
    grammar_action $0A        ; 1EA6 descriptor · edit-format
    grammar_action $02        ; 1EA7 descriptor · edit-format
    grammar_option $3B        ; 1EA8 descriptor · edit-format
    .byte $81                  ; 1EA9 lookup via $1E5E
    grammar_call $01          ; 1EAA descriptor · edit-format
    .byte $78                  ; 1EAB lookup via $1E5E
    grammar_action $02        ; 1EAC descriptor · edit-format
    grammar_action $03        ; 1EAD descriptor · quoted-text
    grammar_option $3B        ; 1EAE descriptor · quoted-text
    .byte $81                 ; 1EAF lookup
    grammar_call $01          ; 1EB0 descriptor · quoted-text
    .byte $7D                 ; 1EB1 lookup
    grammar_action $04        ; 1EB2 descriptor · quoted-text
    grammar_action $02        ; 1EB3 descriptor · quoted-text
    grammar_call $08          ; 1EB4 lookup
    .byte $C6                 ; 1EB5 lookup
    grammar_argument_depth $06 ; 1EB6 lookup
    .byte $0F                 ; 1EB7 lookup
    grammar_argument_depth $02 ; 1EB8 lookup
    .byte $00                 ; 1EB9 lookup
    grammar_action $02        ; 1EBA lookup
    grammar_call $08          ; 1EBB lookup
    .byte $C6                 ; 1EBC lookup
    grammar_argument_depth $06 ; 1EBD lookup
    .byte $02                 ; 1EBE lookup
    grammar_argument $01      ; 1EBF lookup
    .byte $82                 ; 1EC0 lookup
    grammar_argument_depth $02 ; 1EC1 lookup
    .byte $00                 ; 1EC2 lookup
    grammar_argument_depth $08 ; 1EC3 lookup
    .byte $07                 ; 1EC4 lookup
    grammar_action $02        ; 1EC5 lookup
    grammar_option $20        ; 1EC6 lookup
    .byte $81                 ; 1EC7 lookup
    grammar_action $09        ; 1EC8 lookup
    grammar_action $0E        ; 1EC9 lookup
    grammar_call $08          ; 1ECA lookup
    .byte $DB                 ; 1ECB lookup
    grammar_action $0F        ; 1ECC lookup
    grammar_action $03        ; 1ECD lookup
    grammar_action $00        ; 1ECE lookup
    .byte $30, $39, $8F, $81  ; 1ECF lookup
    grammar_call $09          ; 1ED3 lookup
    .byte $16                 ; 1ED4 lookup
    grammar_action $0F        ; 1ED5 lookup
    grammar_action $04        ; 1ED6 lookup
    grammar_action $0A        ; 1ED7 lookup
    grammar_argument $01      ; 1ED8 lookup
    .byte $02                 ; 1ED9 lookup
    grammar_action $02        ; 1EDA lookup
    grammar_action $00        ; 1EDB lookup
    .byte $49                 ; 1EDC lookup
    .byte $4E                 ; 1EDD lookup
    grammar_action $05        ; 1EDE lookup
    grammar_argument $02      ; 1EDF lookup
    .byte $80                 ; 1EE0 lookup
    grammar_argument $01      ; 1EE1 lookup
    .byte $04                 ; 1EE2 lookup
    grammar_argument $01      ; 1EE3 lookup
    .byte $05                 ; 1EE4 lookup
    grammar_action $06        ; 1EE5 lookup
    grammar_action $01        ; 1EE6 lookup
    grammar_call $09          ; 1EE7 lookup
    .byte $16                 ; 1EE8 lookup
    grammar_action $05        ; 1EE9 lookup
    grammar_argument $02      ; 1EEA lookup
    .byte $80                 ; 1EEB lookup
    grammar_argument $01      ; 1EEC lookup
    .byte $04                 ; 1EED lookup
    grammar_argument $01      ; 1EEE lookup
    .byte $15                 ; 1EEF lookup
    grammar_action $06        ; 1EF0 lookup
    grammar_action $02        ; 1EF1 lookup
    grammar_action $0E        ; 1EF2 lookup
    grammar_action $00        ; 1EF3 lookup
    .byte $31                 ; 1EF4 lookup
    .byte $39                 ; 1EF5 lookup
    grammar_argument $00      ; 1EF6 lookup
    .byte $02                 ; 1EF7 lookup
    grammar_action $03        ; 1EF8 lookup
    grammar_action $00        ; 1EF9 lookup
    .byte $30, $39            ; 1EFA lookup
    grammar_argument $00      ; 1EFC lookup
    .byte $02                 ; 1EFD lookup
    grammar_action $04        ; 1EFE lookup
    grammar_action $02        ; 1EFF lookup

; Focus · Translation 9 · Separate grammar reads from the pointer-copy helper.
.org $1F00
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
    grammar_argument_depth $06 ; 1F0F lookup
    .byte $07                 ; 1F10 lookup
    grammar_argument $01      ; 1F11 lookup
    .byte $04                 ; 1F12 lookup
    grammar_argument $01      ; 1F13 lookup
    .byte $05                 ; 1F14 lookup
    grammar_action $02        ; 1F15 lookup
    grammar_action $00        ; 1F16 lookup
    .byte $41                 ; 1F17 lookup
    .byte $5A                 ; 1F18 lookup
    grammar_action $01        ; 1F19 lookup
    grammar_action $00        ; 1F1A lookup
    .byte $60, $7E, $82       ; 1F1B lookup
    grammar_option $20        ; 1F1E descriptor · common-single
    .byte $81                 ; 1F1F lookup via $1F34
    grammar_depth $01         ; 1F20 descriptor · common-single
    grammar_action $09        ; 1F21 descriptor · common-single
    grammar_call $05          ; 1F22 descriptor · common-single
    .byte $3E                 ; 1F23 lookup via $1F34
    grammar_action $0A        ; 1F24 descriptor · common-single
    grammar_action $02        ; 1F25 descriptor · common-single
    grammar_call $08          ; 1F26 lookup
    .byte $F2                 ; 1F27 lookup
    grammar_action $01        ; 1F28 lookup
    grammar_option $30        ; 1F29 descriptor · format-no-places
    grammar_action $02        ; 1F2A descriptor · format-no-places
    grammar_call $08          ; 1F2B lookup
    .byte $C6                 ; 1F2C lookup
    grammar_argument $01      ; 1F2D lookup
    .byte $04                 ; 1F2E lookup via $1F34
    grammar_argument $01      ; 1F2F lookup
    .byte $05                 ; 1F30 lookup via $1F34
    grammar_argument_depth $06 ; 1F31 lookup
    .byte $07                 ; 1F32 lookup via $1F34
    grammar_action $02        ; 1F33 lookup

; observed · Read the indexed byte on ROM page $1F
read_translation_table_9:
    TABLE                     ; 1F34 ТАБ
    RET                       ; 1F35 ВВ

; Observed from $150F, $1573. See cold-record.
read_and_check_console:
    CALL read_device_status  ; 1F36 ПВ
    BW1 return_console_status ; 1F38 УП1
    ADD A1                    ; 1F3A +А
    ANDI $02                  ; 1F3B ∧
    BNW1 delay_before_status  ; 1F3D УП0
    ADDI $0F                  ; 1F3F +С
    CALL exchange_console_parameter ; 1F41 ПВ

poll_device_bit_three:
    ADDI $0F                  ; 1F43 +С
    IO                        ; 1F45 Вызов
    XCHG                      ; 1F46 Обмен
    ANDI $08                  ; 1F47 ∧
    BNW1 poll_device_bit_three ; 1F49 УП0

delay_before_status:
    ADDK 1                    ; 1F4B +К
    CALL transfer_delay       ; 1F4C ПВ
    CALL read_device_status   ; 1F4E ПВ

return_console_status:
    RET                       ; 1F50 ВВ

; Observed from $1F36. See cold-record.
read_device_status:
    ADDI $0F                  ; 1F51 +С
    IO                        ; 1F53 Вызов
    XCHG                      ; 1F54 Обмен
    ST A1                     ; 1F55 ↑А
    ADD A1                    ; 1F56 +А
    ANDI $01                  ; 1F57 ∧
    BNW1 return_device_reply  ; 1F59 УП0
    CALL send_console_setup_sequence ; 1F5B ПВ

return_device_reply:
    RET                       ; 1F5D ВВ

; Observed from $0117, $011B. See cold-record.
exchange_console_parameter:
    XCHG                      ; 1F5E Обмен
    ST B0                     ; 1F5F ↑В
    ADDI $0B                  ; 1F60 +С
    IO                        ; 1F62 Вызов
    ST B0                     ; 1F63 ↑В
    RET                       ; 1F64 ВВ
    .byte $80                 ; 1F65 unclassified
    .byte $31, $0C, $00, $3B, $80, $11, $FE, $3B ; 1F66 unclassified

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
    grammar_call $08          ; 1F78 lookup
    .byte $C6                 ; 1F79 lookup
    grammar_option $5B        ; 1F7A lookup
    grammar_action $08        ; 1F7B lookup
    grammar_call $03          ; 1F7C lookup
    .byte $74                 ; 1F7D lookup via $1F34
    grammar_action $01        ; 1F7E lookup
    grammar_call $03          ; 1F7F lookup
    .byte $6D                 ; 1F80 lookup
    grammar_action $02        ; 1F81 lookup

; Observed from $2D26. See a-reference.
; Entry · Select pointer twelve from five, increment $7E:$7F and fetch the addressed control byte. If selector_count.low is at least the control byte’s low nibble at the comma, dispatch via $1F99 to report the source position. Otherwise continue at $1F9A.
prepare_pointer_pairs:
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
    BNW1 advance_before_execution ; 1F95 УП0
.endscope
    DISPATCH $2E              ; 1F97 ПК · argument-comma
    .byte lo(resume_enable_position_report) ; 1F99 dispatch offset from $1F97

advance_before_execution:
    ADDI $43                  ; 1F9A +С
    BANK                      ; 1F9C УСП
    CALL advance_pointer_by_digit ; 1F9D ПВ
    DISPATCH $2D              ; 1F9F ПК
    .byte lo(fetch_before_saving_pairs) ; 1FA1 dispatch offset from $1F9F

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

; observed · Test B4 and dispatch on $86
dispatch_output_status:
    SUB B4                    ; 1FC6 −В
    BW2 unobserved_console_reply.done                 ; 1FC7 УП2

route_console_state:
    ADD [console_state]       ; 1FC9 +Я
    DISPATCH $1F              ; 1FCB ПК
    .byte lo(read_console_channels) ; 1FCD dispatch offset from $1FCB
    .byte $FD                 ; 1FCE unclassified
    .byte lo(check_console_reply) ; 1FCF dispatch offset from $1FCB

; Observed from $1FCB. See key-list.
read_console_channels:
    ADDK 1                    ; 1FD0 +К
    IO                        ; 1FD1 Вызов
    ST B1                     ; 1FD2 ↑В
    ADDK 4                    ; 1FD3 +К
    IO                        ; 1FD4 Вызов
    XORI $02                  ; 1FD5 ДС
    BNW1 advance_console_state ; 1FD7 УП0
    ADDK 1                    ; 1FD9 +К

advance_console_state:
    ADDK 1                    ; 1FDA +К
    ST [console_state]        ; 1FDB ↑Я
    JMP route_console_state   ; 1FDD БП

; Observed from $1FCB. See key-list.
check_console_reply:
    ADDK 4                    ; 1FDF +К
    IO                        ; 1FE0 Вызов
    XORI $02                  ; 1FE1 ДС
    BNW1 unobserved_console_reply ; 1FE3 УП0
    ADD B1                    ; 1FE5 +В
    ADDK.ST 1                 ; 1FE6 +К↑
    BW2 count_console_transfers ; 1FE7 УП2
    JMP dispatch_output_status ; 1FE9 БП

count_console_transfers:
    ADD B4                    ; 1FEB +В
    ADDK.ST 1                 ; 1FEC +К↑
    ADD B4                    ; 1FED +В
    XORI $A8                  ; 1FEE ДС
    BNW1 dispatch_output_status ; 1FF0 УП0
    ADDK 1                    ; 1FF2 +К
    IO                        ; 1FF3 Вызов
    ST B1                     ; 1FF4 ↑В
    ST B4                     ; 1FF5 ↑В
    JMP unobserved_console_reply.done ; 1FF6 БП

; Branch destination only. No observed entry.
unobserved_console_reply:
    .byte $80, $20, $0D, $2C, $F5 ; 1FF8 unclassified

.done:
    RET                       ; 1FFD ВВ
    .byte $00, $00            ; 1FFE unclassified
