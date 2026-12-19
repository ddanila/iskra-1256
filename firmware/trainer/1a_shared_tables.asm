; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Shared translation pages and embedded readers
; =============================================

; Focus · Shared translation 4 · Compare ALGOL and FORTRAN reader offsets.
.org $1A00
    .byte $A9, $81            ; 1A00 lookup
    grammar_option $23        ; 1A02 lookup
    .byte $81                 ; 1A03 lookup
    grammar_action $07        ; 1A04 lookup
    grammar_action $00        ; 1A05 lookup
    .byte $3C, $3E            ; 1A06 lookup
    grammar_option $3D        ; 1A08 lookup
    .byte $88, $80, $3C, $3E, $A9, $3D, $81 ; 1A09 lookup
    grammar_action $00        ; 1A10 lookup
    .byte $3C, $3E            ; 1A11 lookup
    grammar_action $02        ; 1A13 lookup
    grammar_argument $02      ; 1A14 lookup
    .byte $00                 ; 1A15 lookup
    grammar_option $E3        ; 1A16 lookup
    grammar_call $04          ; 1A17 descriptor · pass-boolean-array
    .byte $1D                 ; 1A18 lookup via $1AC5
    grammar_action $01        ; 1A19 descriptor · pass-boolean-array
    grammar_call $04          ; 1A1A lookup
    .byte $2A                 ; 1A1B lookup
    grammar_action $02        ; 1A1C lookup
    grammar_call $03          ; 1A1D descriptor · pass-boolean-array
    .byte $A3                 ; 1A1E lookup via $1AC5
    grammar_option $DB        ; 1A1F descriptor · pass-boolean-array
    grammar_depth $03         ; 1A20 descriptor · pass-boolean-array
    grammar_call $04          ; 1A21 descriptor · pass-boolean-array
    .byte $2A                 ; 1A22 lookup via $1AC5
    grammar_depth $05         ; 1A23 descriptor · pass-boolean-array
    grammar_option $DA        ; 1A24 descriptor · pass-boolean-array
    grammar_depth $03         ; 1A25 descriptor · pass-boolean-array
    grammar_call $04          ; 1A26 descriptor · pass-boolean-array
    .byte $14                 ; 1A27 lookup via $1AC5
    grammar_depth $05         ; 1A28 descriptor · pass-boolean-array
    grammar_action $02        ; 1A29 descriptor · pass-boolean-array
    grammar_action $05        ; 1A2A lookup
    grammar_call $04          ; 1A2B lookup
    .byte $38                 ; 1A2C lookup
    grammar_depth $09         ; 1A2D lookup
    grammar_action $06        ; 1A2E lookup
    grammar_call $04          ; 1A2F lookup
    .byte $4B                 ; 1A30 lookup
    grammar_action $03        ; 1A31 lookup
    grammar_call $04          ; 1A32 lookup
    .byte $3C                 ; 1A33 lookup
    grammar_call $04          ; 1A34 lookup
    .byte $4B                 ; 1A35 lookup
    grammar_action $04        ; 1A36 lookup
    grammar_action $02        ; 1A37 lookup
    grammar_option $2B        ; 1A38 lookup
    grammar_action $01        ; 1A39 lookup
    grammar_option $2D        ; 1A3A lookup
    grammar_action $02        ; 1A3B lookup
    grammar_call $04          ; 1A3C lookup
    .byte $38                 ; 1A3D lookup
    grammar_action $01        ; 1A3E lookup
    grammar_action $07        ; 1A3F lookup
    grammar_option $2A        ; 1A40 lookup
    grammar_option $2A        ; 1A41 lookup
    grammar_action $08        ; 1A42 descriptor · odd-power
    grammar_option $2A        ; 1A43 descriptor · odd-power
    grammar_depth $09         ; 1A44 descriptor · odd-power
    grammar_option $2A        ; 1A45 descriptor · odd-power
    grammar_action $01        ; 1A46 descriptor · odd-power
    grammar_option $2A        ; 1A47 lookup
    grammar_action $01        ; 1A48 lookup
    grammar_option $2F        ; 1A49 lookup
    grammar_action $02        ; 1A4A lookup
    grammar_option $28        ; 1A4B lookup
    grammar_call $04          ; 1A4C lookup
    .byte $14                 ; 1A4D lookup
    grammar_option $29        ; 1A4E lookup
    grammar_action $01        ; 1A4F lookup
    grammar_call $08          ; 1A50 lookup
    .byte $B4                 ; 1A51 lookup
    grammar_argument_depth $08 ; 1A52 lookup
    .byte $04                 ; 1A53 lookup
    grammar_call $04          ; 1A54 lookup
    .byte $64                 ; 1A55 lookup
    grammar_action $01        ; 1A56 lookup
    grammar_call $04          ; 1A57 lookup
    .byte $5A                 ; 1A58 lookup
    grammar_action $02        ; 1A59 lookup
    grammar_call $05          ; 1A5A lookup
    .byte $05                 ; 1A5B lookup
    grammar_call $05          ; 1A5C lookup
    .byte $21                 ; 1A5D lookup
    grammar_action $01        ; 1A5E lookup
    grammar_action $00        ; 1A5F lookup
    .byte $30, $32            ; 1A60 lookup
    grammar_depth $09         ; 1A62 lookup
    grammar_action $02        ; 1A63 lookup
    grammar_argument $02      ; 1A64 lookup
    .byte $00                 ; 1A65 lookup
    grammar_call $04          ; 1A66 lookup
    .byte $76                 ; 1A67 lookup
    grammar_action $01        ; 1A68 lookup
    grammar_action $07        ; 1A69 lookup
    grammar_argument $02      ; 1A6A lookup
    .byte $80                 ; 1A6B lookup
    grammar_option $28        ; 1A6C lookup
    grammar_action $08        ; 1A6D lookup
    grammar_call $04          ; 1A6E lookup
    .byte $83                 ; 1A6F lookup
    grammar_action $01        ; 1A70 lookup
    grammar_action $05        ; 1A71 lookup
    grammar_action $06        ; 1A72 lookup
    grammar_argument_depth $07 ; 1A73 lookup
    .byte $02                 ; 1A74 lookup
    grammar_action $02        ; 1A75 lookup
    grammar_option $5B        ; 1A76 lookup
    grammar_call $04          ; 1A77 lookup
    .byte $F0                 ; 1A78 lookup via $1AC5
    grammar_option $5D        ; 1A79 lookup
    grammar_action $01        ; 1A7A lookup
    grammar_argument_depth $07 ; 1A7B lookup
    .byte $04                 ; 1A7C lookup
    grammar_call $04          ; 1A7D descriptor · pass-function
    .byte $A7                 ; 1A7E lookup via $1AC5
    grammar_action $01        ; 1A7F descriptor · pass-function
    grammar_call $04          ; 1A80 lookup
    .byte $9F                 ; 1A81 lookup
    grammar_action $02        ; 1A82 lookup
    grammar_argument_depth $07 ; 1A83 lookup
    .byte $08, $04            ; 1A84 lookup
    .byte $A7                 ; 1A86 unclassified
    .byte $81                 ; 1A87 lookup
    grammar_argument_depth $07 ; 1A88 lookup
    .byte $03                 ; 1A89 lookup
    grammar_option $28        ; 1A8A lookup
    grammar_argument_depth $05 ; 1A8B lookup
    .byte $CD                 ; 1A8C lookup
    grammar_call $04          ; 1A8D lookup
    .byte $F0                 ; 1A8E lookup
    grammar_option $29        ; 1A8F lookup
    grammar_action $01        ; 1A90 lookup
    grammar_call $04          ; 1A91 lookup
    .byte $9F                 ; 1A92 lookup
    grammar_action $01        ; 1A93 lookup
    grammar_action $05        ; 1A94 lookup via $1AC5
    grammar_argument_depth $07 ; 1A95 lookup via $1AC5
    .byte $09                 ; 1A96 lookup via $1AC5
    grammar_argument_depth $06 ; 1A97 lookup via $1AC5
    .byte $0F                 ; 1A98 lookup via $1AC5
    grammar_action $06        ; 1A99 lookup via $1AC5
    grammar_argument_depth $07 ; 1A9A lookup via $1AC5
    .byte $04                 ; 1A9B lookup via $1AC5
    grammar_call $04          ; 1A9C lookup via $1AC5
    .byte $A7                 ; 1A9D lookup via $1AC5
    grammar_action $02        ; 1A9E lookup via $1AC5
    grammar_argument_depth $07 ; 1A9F lookup
    .byte $01                 ; 1AA0 lookup
    grammar_option $28        ; 1AA1 lookup
    grammar_depth $09         ; 1AA2 lookup
    grammar_call $04          ; 1AA3 lookup
    .byte $14                 ; 1AA4 lookup
    grammar_option $29        ; 1AA5 lookup
    grammar_action $02        ; 1AA6 lookup
    grammar_depth $0B         ; 1AA7 lookup via $1AC5
    grammar_argument_depth $08 ; 1AA8 lookup via $1AC5
    .byte $06                 ; 1AA9 lookup via $1AC5
    grammar_action $05        ; 1AAA lookup via $1AC5
    grammar_option $28        ; 1AAB lookup via $1AC5
    grammar_depth $09         ; 1AAC lookup via $1AC5
    grammar_argument_depth $04 ; 1AAD lookup via $1AC5
    .byte $0B                 ; 1AAE lookup via $1AC5
    grammar_call $04          ; 1AAF lookup via $1AC5
    .byte $BB                 ; 1AB0 lookup via $1AC5
    grammar_action $03        ; 1AB1 lookup via $1AC5
    grammar_call $02          ; 1AB2 lookup via $1AC5
    .byte $3C                 ; 1AB3 lookup via $1AC5
    grammar_call $04          ; 1AB4 descriptor · argument-comma
    .byte $BB                 ; 1AB5 lookup via $1AC5
    grammar_action $04        ; 1AB6 descriptor · value-list
    grammar_option $29        ; 1AB7 lookup via $1AC5
    grammar_action $06        ; 1AB8 lookup via $1AC5
    grammar_depth $0D         ; 1AB9 lookup via $1AC5
    grammar_action $02        ; 1ABA lookup via $1AC5
    grammar_depth $0E         ; 1ABB lookup via $1AC5
    grammar_argument_depth $04 ; 1ABC lookup via $1AC5
    .byte $01                 ; 1ABD lookup via $1AC5
    grammar_call $04          ; 1ABE lookup via $1AC5
    .byte $C7                 ; 1ABF lookup via $1AC5
    grammar_argument_depth $04 ; 1AC0 lookup via $1AC5
    .byte $02                 ; 1AC1 lookup via $1AC5
    grammar_depth $0F         ; 1AC2 lookup via $1AC5
    grammar_depth $0C         ; 1AC3 lookup via $1AC5
    grammar_action $02        ; 1AC4 lookup via $1AC5

; observed · Read the indexed byte on ROM page $1A
read_translation_table_4:
    TABLE                     ; 1AC5 ТАБ
    RET                       ; 1AC6 ВВ
    grammar_action $07        ; 1AC7 lookup via $1AC5
    grammar_call $08          ; 1AC8 lookup via $1AC5
    .byte $C6                 ; 1AC9 lookup via $1AC5
    grammar_call $04          ; 1ACA lookup via $1AC5
    .byte $EC                 ; 1ACB lookup via $1AC5
    grammar_action $08        ; 1ACC lookup via $1AC5
    grammar_depth $06         ; 1ACD lookup via $1AC5
    grammar_call $08          ; 1ACE lookup via $1AC5
    .byte $C6                 ; 1ACF lookup via $1AC5
    grammar_argument_depth $06 ; 1AD0 lookup via $1AC5
    .byte $02                 ; 1AD1 lookup via $1AC5
    grammar_argument $01      ; 1AD2 lookup via $1AC5
    .byte $82                 ; 1AD3 lookup via $1AC5
    grammar_argument_depth $02 ; 1AD4 lookup via $1AC5
    .byte $0F                 ; 1AD5 lookup via $1AC5
    grammar_argument_depth $08 ; 1AD6 lookup via $1AC5
    .byte $06                 ; 1AD7 lookup via $1AC5
    grammar_action $01        ; 1AD8 lookup via $1AC5
    grammar_argument $02      ; 1AD9 lookup via $1AC5
    .byte $00                 ; 1ADA lookup via $1AC5
    grammar_call $04          ; 1ADB descriptor · argument-element
    .byte $E5                 ; 1ADC lookup via $1AC5
    grammar_argument $01      ; 1ADD descriptor · argument-element
    .byte $02                 ; 1ADE lookup via $1AC5
    grammar_action $01        ; 1ADF descriptor · argument-element
    grammar_call $04          ; 1AE0 lookup via $1AC5
    .byte $14                 ; 1AE1 lookup via $1AC5
    grammar_argument $01      ; 1AE2 lookup via $1AC5
    .byte $02                 ; 1AE3 lookup via $1AC5
    grammar_action $02        ; 1AE4 lookup via $1AC5
    grammar_argument $01      ; 1AE5 lookup
    .byte $03                 ; 1AE6 lookup
    grammar_argument $01      ; 1AE7 lookup
    .byte $24                 ; 1AE8 lookup
    grammar_call $03          ; 1AE9 lookup
    .byte $86                 ; 1AEA lookup
    grammar_action $02        ; 1AEB lookup
    grammar_option $2C        ; 1AEC lookup
    grammar_action $01        ; 1AED descriptor · array-io
    grammar_option $29        ; 1AEE lookup
    grammar_action $02        ; 1AEF lookup
    grammar_depth $0B         ; 1AF0 lookup
    grammar_argument_depth $07 ; 1AF1 lookup
    .byte $03                 ; 1AF2 lookup
    grammar_call $05          ; 1AF3 lookup
    .byte $00                 ; 1AF4 lookup
    grammar_depth $0C         ; 1AF5 lookup
    grammar_action $03        ; 1AF6 lookup
    grammar_option $2C        ; 1AF7 lookup
    grammar_argument_depth $05 ; 1AF8 lookup
    .byte $91                 ; 1AF9 lookup
    grammar_call $05          ; 1AFA lookup
    .byte $00                 ; 1AFB lookup
    grammar_depth $0C         ; 1AFC lookup
    grammar_action $04        ; 1AFD lookup
    grammar_depth $0D         ; 1AFE lookup
    grammar_action $02        ; 1AFF lookup

; Focus · Shared translation 5 · Check which source constructs reach the reader.
.org $1B00
    grammar_depth $0E         ; 1B00 lookup
    grammar_call $04          ; 1B01 lookup
    .byte $14                 ; 1B02 lookup
    grammar_depth $0F         ; 1B03 lookup
    grammar_action $02        ; 1B04 lookup
    grammar_action $07        ; 1B05 lookup
    grammar_action $00        ; 1B06 lookup
    .byte $33                 ; 1B07 lookup
    .byte $39                 ; 1B08 lookup
    grammar_action $08        ; 1B09 lookup
    grammar_action $01        ; 1B0A lookup
    grammar_action $07        ; 1B0B lookup
    grammar_action $00        ; 1B0C lookup
    .byte $30, $32            ; 1B0D lookup
    grammar_action $09        ; 1B0F lookup
    grammar_call $05          ; 1B10 lookup
    .byte $19                 ; 1B11 lookup
    grammar_action $0A        ; 1B12 lookup
    grammar_action $08        ; 1B13 lookup
    grammar_action $01        ; 1B14 lookup
    grammar_action $07        ; 1B15 lookup
    grammar_option $2E        ; 1B16 lookup
    .byte $88                 ; 1B17 lookup
    .byte $82                 ; 1B18 lookup
    grammar_option $2E        ; 1B19 lookup
    grammar_action $01        ; 1B1A lookup
    grammar_action $00        ; 1B1B lookup
    .byte $30, $39            ; 1B1C lookup
    grammar_action $01        ; 1B1E lookup
    grammar_option $45        ; 1B1F lookup
    .byte $82                 ; 1B20 lookup
    grammar_option $20        ; 1B21 lookup
    .byte $81                 ; 1B22 lookup
    grammar_depth $01         ; 1B23 lookup
    grammar_action $09        ; 1B24 lookup
    grammar_call $05          ; 1B25 lookup
    .byte $2E                 ; 1B26 lookup
    grammar_action $05        ; 1B27 lookup
    grammar_option $45        ; 1B28 lookup
    grammar_call $05          ; 1B29 descriptor · fortran-limit
    .byte $47                 ; 1B2A lookup
    grammar_action $06        ; 1B2B descriptor · fortran-limit
    grammar_action $0A        ; 1B2C lookup
    grammar_action $02        ; 1B2D lookup
    grammar_call $05          ; 1B2E lookup
    .byte $3E                 ; 1B2F lookup
    grammar_action $05        ; 1B30 lookup
    grammar_option $2E        ; 1B31 lookup
    grammar_call $05          ; 1B32 lookup
    .byte $3A                 ; 1B33 lookup
    grammar_action $06        ; 1B34 lookup
    grammar_action $01        ; 1B35 lookup
    .byte $2E                 ; 1B36 lookup via $1BDD
    .byte $05                 ; 1B37 lookup via $1BDD
    .byte $3E                 ; 1B38 lookup via $1BDD
    .byte $82                 ; 1B39 lookup via $1BDD
    grammar_call $05          ; 1B3A lookup
    .byte $3E                 ; 1B3B lookup
    grammar_action $01        ; 1B3C lookup
    grammar_action $02        ; 1B3D lookup
    grammar_action $00        ; 1B3E lookup
    .byte $30, $39            ; 1B3F lookup
    grammar_action $03        ; 1B41 lookup
    grammar_action $00        ; 1B42 lookup
    .byte $30, $39            ; 1B43 lookup
    grammar_action $04        ; 1B45 lookup
    grammar_action $02        ; 1B46 lookup
    grammar_action $05        ; 1B47 descriptor · fortran-limit
    grammar_call $04          ; 1B48 descriptor · fortran-limit
    .byte $38                 ; 1B49 lookup
    grammar_action $06        ; 1B4A descriptor · format-tiny
    grammar_action $00        ; 1B4B descriptor · fortran-limit
    .byte $30                 ; 1B4C lookup
    .byte $39                 ; 1B4D lookup
    grammar_action $05        ; 1B4E descriptor · fortran-limit
    grammar_action $00        ; 1B4F descriptor · fortran-limit
    .byte $30                 ; 1B50 lookup
    .byte $39                 ; 1B51 lookup via $1BDD
    grammar_action $06        ; 1B52 descriptor · count-repeat
    grammar_action $02        ; 1B53 descriptor · fortran-limit
    grammar_call $05          ; 1B54 lookup
    .byte $5E                 ; 1B55 lookup
    grammar_action $03        ; 1B56 lookup
    grammar_option $2C        ; 1B57 lookup
    grammar_argument_depth $05 ; 1B58 descriptor · array-io
    .byte $96                 ; 1B59 $1B58 argument for the input comma
    grammar_call $05          ; 1B5A descriptor · array-io
    .byte $5E                 ; 1B5B cursor $05:$5E for another input item
    grammar_action $04        ; 1B5C descriptor · array-io
    grammar_action $02        ; 1B5D lookup
    grammar_option $27        ; 1B5E lookup
    grammar_call $08          ; 1B5F descriptor · quoted-prompt
    .byte $AD                 ; 1B60 cursor $08:$AD for the input prompt
    grammar_option $27        ; 1B61 descriptor · quoted-prompt
    grammar_action $01        ; 1B62 descriptor · quoted-prompt
    grammar_depth $06         ; 1B63 lookup
    grammar_call $08          ; 1B64 lookup
    .byte $BB                 ; 1B65 lookup
    grammar_call $05          ; 1B66 lookup
    .byte $89                 ; 1B67 lookup
    grammar_action $02        ; 1B68 lookup
    grammar_call $05          ; 1B69 lookup
    .byte $73                 ; 1B6A lookup
    grammar_action $03        ; 1B6B lookup
    grammar_option $2C        ; 1B6C lookup
    grammar_argument_depth $05 ; 1B6D descriptor · array-io
    .byte $96                 ; 1B6E $1B6D argument for the output comma
    grammar_call $05          ; 1B6F descriptor · array-io
    .byte $73                 ; 1B70 cursor $05:$73 for another output item
    grammar_action $04        ; 1B71 descriptor · array-io
    grammar_action $02        ; 1B72 lookup
    grammar_option $27        ; 1B73 lookup
    grammar_call $08          ; 1B74 descriptor · quoted-text
    .byte $AD                 ; 1B75 cursor $08:$AD for quoted output
    grammar_option $27        ; 1B76 descriptor · quoted-text
    grammar_action $01        ; 1B77 descriptor · quoted-text
    grammar_action $07        ; 1B78 lookup
    grammar_call $08          ; 1B79 lookup
    .byte $C6                 ; 1B7A lookup
    grammar_call $05          ; 1B7B lookup
    .byte $89                 ; 1B7C lookup
    grammar_call $04          ; 1B7D lookup
    .byte $EC                 ; 1B7E lookup
    grammar_action $08        ; 1B7F lookup
    grammar_depth $06         ; 1B80 lookup
    grammar_call $08          ; 1B81 lookup
    .byte $B4                 ; 1B82 lookup
    grammar_call $05          ; 1B83 lookup
    .byte $89                 ; 1B84 lookup
    grammar_action $01        ; 1B85 lookup
    grammar_call $04          ; 1B86 descriptor · boolean-literal
    .byte $E5                 ; 1B87 lookup via $1BDD
    grammar_action $02        ; 1B88 descriptor · boolean-literal
    grammar_option $5B        ; 1B89 lookup
    grammar_call $04          ; 1B8A descriptor · array-subscript
    .byte $F0                 ; 1B8B cursor $04:$F0 after the left bracket
    grammar_option $5D        ; 1B8C descriptor · array-subscript
    grammar_action $01        ; 1B8D descriptor · array-subscript
    grammar_argument_depth $07 ; 1B8E lookup
    .byte $03                 ; 1B8F lookup
    grammar_action $01        ; 1B90 lookup
    grammar_action $05        ; 1B91 lookup
    grammar_action $06        ; 1B92 lookup
    grammar_argument_depth $07 ; 1B93 lookup
    .byte $02                 ; 1B94 lookup
    grammar_action $02        ; 1B95 lookup
    grammar_action $03        ; 1B96 lookup
    grammar_call $05          ; 1B97 lookup
    .byte $A8                 ; 1B98 lookup
    grammar_action $04        ; 1B99 lookup
    grammar_action $03        ; 1B9A lookup
    grammar_call $06          ; 1B9B lookup
    .byte $84, $84            ; 1B9C lookup
    grammar_depth $00         ; 1B9E lookup
    grammar_call $06          ; 1B9F lookup
    .byte $A5                 ; 1BA0 lookup
    grammar_action $03        ; 1BA1 lookup
    grammar_call $06          ; 1BA2 lookup
    .byte $A5                 ; 1BA3 lookup
    grammar_action $04        ; 1BA4 lookup
    grammar_depth $08         ; 1BA5 lookup
    grammar_option $D4        ; 1BA6 lookup
    grammar_action $02        ; 1BA7 lookup
    grammar_option $EE        ; 1BA8 lookup
    grammar_call $05          ; 1BA9 lookup
    .byte $BF                 ; 1BAA lookup via $1BDD
    grammar_action $01        ; 1BAB lookup
    grammar_option $FA        ; 1BAC lookup
    grammar_call $05          ; 1BAD lookup
    .byte $CD                 ; 1BAE lookup
    grammar_action $01        ; 1BAF lookup
    grammar_option $EF        ; 1BB0 lookup
    grammar_call $06          ; 1BB1 descriptor · common-parameter
    .byte $43                 ; 1BB2 lookup via $1BDD
    grammar_action $01        ; 1BB3 descriptor · common-single
    grammar_option $F4        ; 1BB4 lookup
    grammar_call $07          ; 1BB5 descriptor · alias-b
    .byte $88                 ; 1BB6 lookup
    grammar_action $01        ; 1BB7 descriptor · alias-b
    grammar_option $F5        ; 1BB8 lookup
    grammar_call $07          ; 1BB9 descriptor · common-scalar
    .byte $9E                 ; 1BBA lookup via $1BDD
    grammar_action $01        ; 1BBB descriptor · common-scalar
    grammar_call $06          ; 1BBC lookup
    .byte $66                 ; 1BBD lookup
    grammar_action $02        ; 1BBE descriptor · edit-format
    grammar_argument_depth $06 ; 1BBF lookup via $1BDD
    .byte $09                 ; 1BC0 lookup via $1BDD
    grammar_call $08          ; 1BC1 lookup via $1BDD
    .byte $C6                 ; 1BC2 lookup via $1BDD
    grammar_argument_depth $02 ; 1BC3 lookup via $1BDD
    .byte $0A                 ; 1BC4 lookup via $1BDD
    grammar_action $03        ; 1BC5 lookup via $1BDD
    grammar_option $2C        ; 1BC6 lookup via $1BDD
    grammar_call $08          ; 1BC7 descriptor · external-list
    .byte $C6                 ; 1BC8 cursor $08:$C6 for another EXTERNAL name
    grammar_argument_depth $02 ; 1BC9 descriptor · external-list
    .byte $0A                 ; 1BCA $1BC9 argument for the EXTERNAL list
    grammar_action $04        ; 1BCB descriptor · external-list
    grammar_action $02        ; 1BCC lookup via $1BDD
    grammar_call $06          ; 1BCD lookup
    .byte $01                 ; 1BCE lookup
    grammar_action $03        ; 1BCF lookup
    grammar_option $2C        ; 1BD0 lookup
    .byte $B5, $95, $06, $01  ; 1BD1 lookup
    .byte $84                 ; 1BD5 lookup
    grammar_action $05        ; 1BD6 lookup
    grammar_option $3D        ; 1BD7 lookup
    grammar_call $06          ; 1BD8 descriptor · array-extra
    .byte $1B                 ; 1BD9 lookup
    grammar_action $06        ; 1BDA descriptor · array-extra
    grammar_depth $0A         ; 1BDB lookup
    grammar_action $02        ; 1BDC lookup

; observed · Read the indexed byte on ROM page $1B
read_translation_table_5:
    TABLE                     ; 1BDD ТАБ
    RET                       ; 1BDE ВВ
    grammar_call $08          ; 1BDF descriptor · common-parameter
    .byte $C6                 ; 1BE0 lookup via $1BDD
    grammar_argument_depth $06 ; 1BE1 descriptor · common-parameter
    .byte $03                 ; 1BE2 lookup via $1BDD
    grammar_argument_depth $02 ; 1BE3 descriptor · common-parameter
    .byte $05                 ; 1BE4 lookup via $1BDD
    grammar_option $28        ; 1BE5 descriptor · common-single
    grammar_argument_depth $05 ; 1BE6 descriptor · common-single
    .byte $CC                 ; 1BE7 lookup via $1BDD
    grammar_argument_depth $03 ; 1BE8 descriptor · common-single
    .byte $00                 ; 1BE9 lookup via $1BDD
    grammar_depth $0B         ; 1BEA descriptor · common-single
    grammar_call $09          ; 1BEB descriptor · common-single
    .byte $1E                 ; 1BEC lookup via $1BDD
    grammar_argument_depth $03 ; 1BED descriptor · common-single
    .byte $04                 ; 1BEE lookup via $1BDD
    grammar_action $03        ; 1BEF descriptor · common-single
    grammar_option $2C        ; 1BF0 descriptor · common-single
    grammar_argument_depth $05 ; 1BF1 descriptor · common-row
    .byte $96                 ; 1BF2 $1BF1 argument on the comma path
    grammar_argument_depth $03 ; 1BF3 descriptor · common-row
    .byte $01                 ; 1BF4 $1BF3 argument · exchange the first extent into the second digit group
    grammar_call $09          ; 1BF5 descriptor · common-row
    .byte $1E                 ; 1BF6 cursor $09:$1E for the following extent
    grammar_argument_depth $03 ; 1BF7 descriptor · common-row
    .byte $04                 ; 1BF8 $1BF7 argument · scan the next extent
    grammar_argument_depth $03 ; 1BF9 descriptor · common-row
    .byte $02                 ; 1BFA $1BF9 argument · multiply extents
    grammar_action $04        ; 1BFB descriptor · common-row
    grammar_option $29        ; 1BFC descriptor · common-single
    grammar_depth $0D         ; 1BFD descriptor · common-single
    grammar_argument_depth $03 ; 1BFE descriptor · common-single
    .byte $03                 ; 1BFF lookup via $1BDD
