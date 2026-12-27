; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Shared translation pages and embedded readers
; =============================================

; Focus · Shared translation 4 · Compare ALGOL and FORTRAN reader offsets.
.org $1A00
    grammar_depth $09         ; 1A00 descriptor · if-format-prefix
    grammar_action $01        ; 1A01 descriptor · if-format-prefix
    grammar_option $23        ; 1A02 lookup
    grammar_action $01        ; 1A03 descriptor · f-ne-1
    grammar_action $07        ; 1A04 lookup
    grammar_action $00        ; 1A05 lookup
    .byte $3C, $3E            ; 1A06 lookup
    grammar_option $3D        ; 1A08 lookup
    grammar_action $08        ; 1A09 descriptor · f-ge-0
    grammar_action $00        ; 1A0A descriptor · f-ge-0
    .byte $3C                 ; 1A0B lookup
    .byte $3E                 ; 1A0C lookup
    grammar_depth $09         ; 1A0D descriptor · f-ge-0
    grammar_option $3D        ; 1A0E descriptor · f-ge-0
    grammar_action $01        ; 1A0F descriptor · f-ge-0
    grammar_action $00        ; 1A10 lookup
    .byte $3C, $3E            ; 1A11 lookup
    grammar_action $02        ; 1A13 lookup
    grammar_argument $02, $00 ; 1A14 lookup
    grammar_option $E3        ; 1A16 lookup
    grammar_call $1A1D        ; 1A17 descriptor · pass-boolean-array
    grammar_action $01        ; 1A19 descriptor · pass-boolean-array
    grammar_call $1A2A        ; 1A1A lookup
    grammar_action $02        ; 1A1C lookup
    grammar_call $19A3        ; 1A1D descriptor · pass-boolean-array
    grammar_option $DB        ; 1A1F descriptor · pass-boolean-array
    grammar_depth $03         ; 1A20 descriptor · pass-boolean-array
    grammar_call $1A2A        ; 1A21 descriptor · pass-boolean-array
    grammar_depth $05         ; 1A23 descriptor · pass-boolean-array
    grammar_option $DA        ; 1A24 descriptor · pass-boolean-array
    grammar_depth $03         ; 1A25 descriptor · pass-boolean-array
    grammar_call $1A14        ; 1A26 descriptor · pass-boolean-array
    grammar_depth $05         ; 1A28 descriptor · pass-boolean-array
    grammar_action $02        ; 1A29 descriptor · pass-boolean-array
    grammar_action $05        ; 1A2A lookup
    grammar_call $1A38        ; 1A2B lookup
    grammar_depth $09         ; 1A2D lookup
    grammar_action $06        ; 1A2E lookup
    grammar_call $1A4B        ; 1A2F lookup
    grammar_action $03        ; 1A31 lookup
    grammar_call $1A3C        ; 1A32 lookup
    grammar_call $1A4B        ; 1A34 lookup
    grammar_action $04        ; 1A36 lookup
    grammar_action $02        ; 1A37 lookup
    grammar_option $2B        ; 1A38 lookup
    grammar_action $01        ; 1A39 lookup
    grammar_option $2D        ; 1A3A lookup
    grammar_action $02        ; 1A3B lookup
    grammar_call $1A38        ; 1A3C lookup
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
    grammar_call $1A14        ; 1A4C lookup
    grammar_option $29        ; 1A4E lookup
    grammar_action $01        ; 1A4F lookup
    grammar_call $1EB4        ; 1A50 lookup
    grammar_argument_depth $08, $04 ; 1A52 lookup
    grammar_call $1A64        ; 1A54 lookup
    grammar_action $01        ; 1A56 lookup
    grammar_call $1A5A        ; 1A57 lookup
    grammar_action $02        ; 1A59 lookup
    grammar_call $1B05        ; 1A5A lookup
    grammar_call $1B21        ; 1A5C lookup
    grammar_action $01        ; 1A5E lookup
    grammar_action $00        ; 1A5F lookup
    .byte $30, $32            ; 1A60 lookup
    grammar_depth $09         ; 1A62 lookup
    grammar_action $02        ; 1A63 lookup
    grammar_argument $02, $00 ; 1A64 lookup
    grammar_call $1A76        ; 1A66 lookup
    grammar_action $01        ; 1A68 lookup
    grammar_action $07        ; 1A69 lookup
    grammar_argument $02, $80 ; 1A6A lookup
    grammar_option $28        ; 1A6C lookup
    grammar_action $08        ; 1A6D lookup
    grammar_call $1A83        ; 1A6E lookup
    grammar_action $01        ; 1A70 lookup
    grammar_action $05        ; 1A71 lookup
    grammar_action $06        ; 1A72 lookup
    grammar_argument_depth $07, $02 ; 1A73 lookup
    grammar_action $02        ; 1A75 lookup
    grammar_option $5B        ; 1A76 lookup
    grammar_call $1AF0        ; 1A77 lookup
    grammar_option $5D        ; 1A79 lookup
    grammar_action $01        ; 1A7A lookup
    grammar_argument_depth $07, $04 ; 1A7B lookup
    grammar_call $1AA7        ; 1A7D descriptor · pass-function
    grammar_action $01        ; 1A7F descriptor · pass-function
    grammar_call $1A9F        ; 1A80 lookup
    grammar_action $02        ; 1A82 lookup
    grammar_argument_depth $07, $08 ; 1A83 lookup
    grammar_call $1AA7        ; 1A85 descriptor · statement-id
    grammar_action $01        ; 1A87 descriptor · statement-id
    grammar_argument_depth $07, $03 ; 1A88 lookup
    grammar_option $28        ; 1A8A lookup
    grammar_argument_depth $05, $CD ; 1A8B lookup
    grammar_call $1AF0        ; 1A8D lookup
    grammar_option $29        ; 1A8F lookup
    grammar_action $01        ; 1A90 lookup
    grammar_call $1A9F        ; 1A91 lookup
    grammar_action $01        ; 1A93 lookup
    grammar_action $05        ; 1A94 lookup via $1AC5
    grammar_argument_depth $07, $09 ; 1A95 lookup via $1AC5
    grammar_argument_depth $06, $0F ; 1A97 lookup via $1AC5
    grammar_action $06        ; 1A99 lookup via $1AC5
    grammar_argument_depth $07, $04 ; 1A9A lookup via $1AC5
    grammar_call $1AA7        ; 1A9C lookup via $1AC5
    grammar_action $02        ; 1A9E lookup via $1AC5
    grammar_argument_depth $07, $01 ; 1A9F lookup
    grammar_option $28        ; 1AA1 lookup
    grammar_depth $09         ; 1AA2 lookup
    grammar_call $1A14        ; 1AA3 lookup
    grammar_option $29        ; 1AA5 lookup
    grammar_action $02        ; 1AA6 lookup
    grammar_depth $0B         ; 1AA7 lookup via $1AC5
; rec-active / rec-completed · $2EEE tests the saved tag bit at $3E.
; P ($31) reports octal 2251 at $1AA9. Q ($21) advances to $2E7C.
; In p12-pause-cursor a one-bit page error substitutes this test
; for $1BA8 with $35 still set. $2EF3 defers the mismatch.
    grammar_argument_depth $08, $06 ; 1AA8 lookup via $1AC5
    grammar_action $05        ; 1AAA lookup via $1AC5
    grammar_option $28        ; 1AAB lookup via $1AC5
    grammar_depth $09         ; 1AAC lookup via $1AC5
    grammar_argument_depth $04, $0B ; 1AAD lookup via $1AC5
    grammar_call $1ABB        ; 1AAF lookup via $1AC5
    grammar_action $03        ; 1AB1 lookup via $1AC5
    grammar_call $183C        ; 1AB2 lookup via $1AC5
    grammar_call $1ABB        ; 1AB4 descriptor · argument-comma
    grammar_action $04        ; 1AB6 descriptor · value-list
    grammar_option $29        ; 1AB7 lookup via $1AC5
    grammar_action $06        ; 1AB8 lookup via $1AC5
    grammar_depth $0D         ; 1AB9 lookup via $1AC5
    grammar_action $02        ; 1ABA lookup via $1AC5
    grammar_depth $0E         ; 1ABB lookup via $1AC5
    grammar_argument_depth $04, $01 ; 1ABC lookup via $1AC5
    grammar_call $1AC7        ; 1ABE lookup via $1AC5
    grammar_argument_depth $04, $02 ; 1AC0 lookup via $1AC5
    grammar_depth $0F         ; 1AC2 lookup via $1AC5
    grammar_depth $0C         ; 1AC3 lookup via $1AC5
    grammar_action $02        ; 1AC4 lookup via $1AC5

; observed · Read a byte for shared expressions at the offset in ACC
; Contract · With ACC holding the offset into page $1A,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the second asterisk in odd-power.
read_expression_grammar:
    TABLE                     ; 1AC5 ТАБ
    RET                       ; 1AC6 ВВ
    grammar_action $07        ; 1AC7 lookup via $1AC5
    grammar_call $1EC6        ; 1AC8 lookup via $1AC5
    grammar_call $1AEC        ; 1ACA lookup via $1AC5
    grammar_action $08        ; 1ACC lookup via $1AC5
    grammar_depth $06         ; 1ACD lookup via $1AC5
    grammar_call $1EC6        ; 1ACE lookup via $1AC5
    grammar_argument_depth $06, $02 ; 1AD0 lookup via $1AC5
    grammar_argument $01, $82 ; 1AD2 lookup via $1AC5
    grammar_argument_depth $02, $0F ; 1AD4 lookup via $1AC5
    grammar_argument_depth $08, $06 ; 1AD6 lookup via $1AC5
    grammar_action $01        ; 1AD8 lookup via $1AC5
    grammar_argument $02, $00 ; 1AD9 lookup via $1AC5
    grammar_call $1AE5        ; 1ADB descriptor · argument-element
    grammar_argument $01, $02 ; 1ADD descriptor · argument-element
    grammar_action $01        ; 1ADF descriptor · argument-element
    grammar_call $1A14        ; 1AE0 lookup via $1AC5
    grammar_argument $01, $02 ; 1AE2 lookup via $1AC5
    grammar_action $02        ; 1AE4 lookup via $1AC5
    grammar_argument $01, $03 ; 1AE5 lookup
    grammar_argument $01, $24 ; 1AE7 lookup
    grammar_call $1986        ; 1AE9 lookup
    grammar_action $02        ; 1AEB lookup
    grammar_option $2C        ; 1AEC lookup
    grammar_action $01        ; 1AED descriptor · array-io
    grammar_option $29        ; 1AEE lookup
    grammar_action $02        ; 1AEF lookup
    grammar_depth $0B         ; 1AF0 lookup
    grammar_argument_depth $07, $03 ; 1AF1 lookup
    grammar_call $1B00        ; 1AF3 lookup
    grammar_depth $0C         ; 1AF5 lookup
    grammar_action $03        ; 1AF6 lookup
    grammar_option $2C        ; 1AF7 lookup
    grammar_argument_depth $05, $91 ; 1AF8 lookup
    grammar_call $1B00        ; 1AFA lookup
    grammar_depth $0C         ; 1AFC lookup
    grammar_action $04        ; 1AFD lookup
    grammar_depth $0D         ; 1AFE lookup
    grammar_action $02        ; 1AFF lookup

; Focus · Shared translation 5 · Check which source constructs reach the reader.
.org $1B00
    grammar_depth $0E         ; 1B00 lookup
    grammar_call $1A14        ; 1B01 lookup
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
    grammar_call $1B19        ; 1B10 lookup
    grammar_action $0A        ; 1B12 lookup
    grammar_action $08        ; 1B13 lookup
    grammar_action $01        ; 1B14 lookup
    grammar_action $07        ; 1B15 lookup
    grammar_option $2E        ; 1B16 lookup
    grammar_action $08        ; 1B17 descriptor · partial-ch
    grammar_action $02        ; 1B18 descriptor · partial-ch
    grammar_option $2E        ; 1B19 lookup
    grammar_action $01        ; 1B1A lookup
    grammar_action $00        ; 1B1B lookup
    .byte $30, $39            ; 1B1C lookup
    grammar_action $01        ; 1B1E lookup
    grammar_option $45        ; 1B1F lookup
    grammar_action $02        ; 1B20 descriptor · f-diagnostic-12
    grammar_option $20        ; 1B21 lookup
    .byte $81                 ; 1B22 lookup
    grammar_depth $01         ; 1B23 lookup
    grammar_action $09        ; 1B24 lookup
    grammar_call $1B2E        ; 1B25 lookup
    grammar_action $05        ; 1B27 lookup
    grammar_option $45        ; 1B28 lookup
    grammar_call $1B47        ; 1B29 descriptor · fortran-limit
    grammar_action $06        ; 1B2B descriptor · fortran-limit
    grammar_action $0A        ; 1B2C lookup
    grammar_action $02        ; 1B2D lookup
    grammar_call $1B3E        ; 1B2E lookup
    grammar_action $05        ; 1B30 lookup
    grammar_option $2E        ; 1B31 lookup
    grammar_call $1B3A        ; 1B32 lookup
    grammar_action $06        ; 1B34 lookup
    grammar_action $01        ; 1B35 lookup
    grammar_option $2E        ; 1B36 descriptor · partial-ch
    grammar_call $1B3E        ; 1B37 descriptor · partial-ch
    grammar_action $02        ; 1B39 descriptor · partial-ch
    grammar_call $1B3E        ; 1B3A lookup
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
    grammar_call $1A38        ; 1B48 descriptor · fortran-limit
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
    grammar_call $1B5E        ; 1B54 lookup
    grammar_action $03        ; 1B56 lookup
    grammar_option $2C        ; 1B57 lookup
    grammar_argument_depth $05, $96 ; 1B58 descriptor · array-io · argument for the input comma
    grammar_call $1B5E        ; 1B5A descriptor · array-io · for another input item
    grammar_action $04        ; 1B5C descriptor · array-io
    grammar_action $02        ; 1B5D lookup
    grammar_option $27        ; 1B5E lookup
    grammar_call $1EAD        ; 1B5F descriptor · quoted-prompt · for the input prompt
    grammar_option $27        ; 1B61 descriptor · quoted-prompt
    grammar_action $01        ; 1B62 descriptor · quoted-prompt
    grammar_depth $06         ; 1B63 lookup
    grammar_call $1EBB        ; 1B64 lookup
    grammar_call $1B89        ; 1B66 lookup
    grammar_action $02        ; 1B68 lookup
    grammar_call $1B73        ; 1B69 lookup
    grammar_action $03        ; 1B6B lookup
    grammar_option $2C        ; 1B6C lookup
    grammar_argument_depth $05, $96 ; 1B6D descriptor · array-io · argument for the output comma
    grammar_call $1B73        ; 1B6F descriptor · array-io · for another output item
    grammar_action $04        ; 1B71 descriptor · array-io
    grammar_action $02        ; 1B72 lookup
    grammar_option $27        ; 1B73 lookup
    grammar_call $1EAD        ; 1B74 descriptor · quoted-text · for quoted output
    grammar_option $27        ; 1B76 descriptor · quoted-text
    grammar_action $01        ; 1B77 descriptor · quoted-text
    grammar_action $07        ; 1B78 lookup
    grammar_call $1EC6        ; 1B79 lookup
    grammar_call $1B89        ; 1B7B lookup
    grammar_call $1AEC        ; 1B7D lookup
    grammar_action $08        ; 1B7F lookup
    grammar_depth $06         ; 1B80 lookup
    grammar_call $1EB4        ; 1B81 lookup
    grammar_call $1B89        ; 1B83 lookup
    grammar_action $01        ; 1B85 lookup
    grammar_call $1AE5        ; 1B86 descriptor · boolean-literal
    grammar_action $02        ; 1B88 descriptor · boolean-literal
    grammar_option $5B        ; 1B89 lookup
    grammar_call $1AF0        ; 1B8A descriptor · array-subscript · after the left bracket
    grammar_option $5D        ; 1B8C descriptor · array-subscript
    grammar_action $01        ; 1B8D descriptor · array-subscript
    grammar_argument_depth $07, $03 ; 1B8E lookup
    grammar_action $01        ; 1B90 lookup
    grammar_action $05        ; 1B91 lookup
    grammar_action $06        ; 1B92 lookup
    grammar_argument_depth $07, $02 ; 1B93 lookup
    grammar_action $02        ; 1B95 lookup
    grammar_action $03        ; 1B96 lookup
    grammar_call $1BA8        ; 1B97 lookup
    grammar_action $04        ; 1B99 lookup
    grammar_action $03        ; 1B9A lookup
    grammar_call $1C84        ; 1B9B lookup
    grammar_action $04        ; 1B9D descriptor · statement-id
    grammar_depth $00         ; 1B9E lookup
    grammar_call $1CA5        ; 1B9F lookup
    grammar_action $03        ; 1BA1 lookup
    grammar_call $1CA5        ; 1BA2 lookup
    grammar_action $04        ; 1BA4 lookup
    grammar_depth $08         ; 1BA5 lookup
    grammar_option $D4        ; 1BA6 lookup
    grammar_action $02        ; 1BA7 lookup
    grammar_option $EE        ; 1BA8 option after FUNCTION F(X) in p12-pause-heading
    grammar_call $1BBF        ; 1BA9 lookup
    grammar_action $01        ; 1BAB lookup
    grammar_option $FA        ; 1BAC lookup
    grammar_call $1BCD        ; 1BAD lookup
    grammar_action $01        ; 1BAF lookup
    grammar_option $EF        ; 1BB0 lookup
    grammar_call $1C43        ; 1BB1 descriptor · common-parameter
    grammar_action $01        ; 1BB3 descriptor · common-single
    grammar_option $F4        ; 1BB4 lookup
    grammar_call $1D88        ; 1BB5 descriptor · alias-b
    grammar_action $01        ; 1BB7 descriptor · alias-b
    grammar_option $F5        ; 1BB8 lookup
    grammar_call $1D9E        ; 1BB9 descriptor · common-scalar
    grammar_action $01        ; 1BBB descriptor · common-scalar
    grammar_call $1C66        ; 1BBC lookup
    grammar_action $02        ; 1BBE descriptor · edit-format
    grammar_argument_depth $06, $09 ; 1BBF lookup via $1BDD
    grammar_call $1EC6        ; 1BC1 lookup via $1BDD
    grammar_argument_depth $02, $0A ; 1BC3 lookup via $1BDD
    grammar_action $03        ; 1BC5 lookup via $1BDD
    grammar_option $2C        ; 1BC6 lookup via $1BDD
    grammar_call $1EC6        ; 1BC7 descriptor · external-list · for another EXTERNAL name
    grammar_argument_depth $02, $0A ; 1BC9 descriptor · external-list · argument for the EXTERNAL list
    grammar_action $04        ; 1BCB descriptor · external-list
    grammar_action $02        ; 1BCC lookup via $1BDD
    grammar_call $1C01        ; 1BCD lookup
    grammar_action $03        ; 1BCF lookup
    grammar_option $2C        ; 1BD0 lookup
    grammar_argument_depth $05, $95 ; 1BD1 descriptor · catalog-calibration2
    grammar_call $1C01        ; 1BD3 descriptor · catalog-calibration2
    grammar_action $04        ; 1BD5 descriptor · catalog-calibration2
    grammar_action $05        ; 1BD6 lookup
    grammar_option $3D        ; 1BD7 lookup
    grammar_call $1C1B        ; 1BD8 descriptor · array-extra
    grammar_action $06        ; 1BDA descriptor · array-extra
    grammar_depth $0A         ; 1BDB lookup
    grammar_action $02        ; 1BDC lookup

; observed · Read a byte for output and FORTRAN storage declarations at the offset in ACC
; Contract · With ACC holding the offset into page $1B,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the COMMON extent at $1BF5 in common-row.
read_storage_grammar:
    TABLE                     ; 1BDD ТАБ
    RET                       ; 1BDE ВВ
    grammar_call $1EC6        ; 1BDF descriptor · common-parameter
    grammar_argument_depth $06, $03 ; 1BE1 descriptor · common-parameter
    grammar_argument_depth $02, $05 ; 1BE3 descriptor · common-parameter
    grammar_option $28        ; 1BE5 descriptor · common-single
    grammar_argument_depth $05, $CC ; 1BE6 descriptor · common-single
    grammar_argument_depth $03, $00 ; 1BE8 descriptor · common-single
    grammar_depth $0B         ; 1BEA descriptor · common-single
    grammar_call $1F1E        ; 1BEB descriptor · common-single
    grammar_argument_depth $03, $04 ; 1BED descriptor · common-single
    grammar_action $03        ; 1BEF descriptor · common-single
    grammar_option $2C        ; 1BF0 descriptor · common-single
    grammar_argument_depth $05, $96 ; 1BF1 descriptor · common-row · argument on the comma path
    grammar_argument_depth $03, $01 ; 1BF3 descriptor · common-row · exchange the first extent into the second digit group
    grammar_call $1F1E        ; 1BF5 descriptor · common-row · for the following extent
    grammar_argument_depth $03, $04 ; 1BF7 descriptor · common-row · scan the next extent
    grammar_argument_depth $03, $02 ; 1BF9 descriptor · common-row · multiply extents
    grammar_action $04        ; 1BFB descriptor · common-row
    grammar_option $29        ; 1BFC descriptor · common-single
    grammar_depth $0D         ; 1BFD descriptor · common-single
    grammar_argument_depth $03, $03 ; 1BFE descriptor · common-single
