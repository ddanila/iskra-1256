; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Translation pages, selectors and scanning
; =========================================

; Focus · Translation 7 · Inspect the selectors used by the page reader.
.org $1D00
    .byte $92, $04, $85, $86, $09 ; 1D00 lookup
    .byte $00                 ; 1D05 unclassified
    .byte $B2                 ; 1D06 lookup
    .byte $0B                 ; 1D07 unclassified
    .byte $2C, $B5            ; 1D08 lookup
    .byte $98                 ; 1D0A unclassified
    .byte $09                 ; 1D0B lookup
    .byte $00                 ; 1D0C unclassified
    .byte $B2                 ; 1D0D lookup
    .byte $0B                 ; 1D0E unclassified
    .byte $2C, $B5            ; 1D0F lookup
    .byte $99                 ; 1D11 unclassified
    .byte $09                 ; 1D12 lookup
    .byte $00                 ; 1D13 unclassified
    .byte $B2                 ; 1D14 lookup
    .byte $0B                 ; 1D15 unclassified
    .byte $85, $20, $86, $81, $A3, $06, $B4, $B4 ; 1D16 lookup
    .byte $09, $82            ; 1D1E lookup

; observed · Read the indexed byte on ROM page $1D
read_translation_table_7:
    TABLE                     ; 1D20 ТАБ
    RET                       ; 1D21 ВВ
    .byte $B0, $40, $09, $00, $91, $24, $B2, $0B ; 1D22 lookup
    .byte $85, $20, $86, $AA, $07, $46, $AA, $A3 ; 1D2A lookup
    .byte $A0, $07, $3D, $A8, $B4, $09, $B1, $06 ; 1D32 lookup
    .byte $B4, $05, $82, $83, $06, $A5, $84, $AE ; 1D3A lookup
    .byte $06, $B4, $AF, $82, $08, $BB, $B7, $02 ; 1D42 lookup
    .byte $3D, $04, $14, $2C, $B5, $93, $04, $14 ; 1D4A lookup
    .byte $85, $2C, $B5       ; 1D52 lookup
    .byte $94                 ; 1D55 unclassified
    .byte $04                 ; 1D56 lookup
    .byte $14                 ; 1D57 unclassified
    .byte $86, $82, $3D, $06  ; 1D58 lookup
    .byte $36                 ; 1D5C unclassified
    .byte $81, $82, $09, $00, $B2, $0B, $81 ; 1D5D lookup
    .byte $91, $04, $91, $05, $8F, $B6, $06, $B2 ; 1D64 unclassified
    .byte $02, $A3, $AB, $28, $07, $82, $83, $2C ; 1D6C unclassified
    .byte $07, $82, $84, $29, $2C, $AD, $A5, $08 ; 1D74 unclassified
    .byte $B4, $B7, $02, $82, $26, $3B, $09, $00 ; 1D7C unclassified
    .byte $B2, $0B, $AC, $82  ; 1D84 unclassified
    .byte $07, $93, $83, $2C, $B5, $95, $07, $93 ; 1D88 lookup
    .byte $84, $AA, $82, $08, $C6, $B6, $02, $91 ; 1D90 lookup
    .byte $15, $B2, $11, $07, $5A, $82 ; 1D98 lookup
    .byte $07, $A9, $83, $2C, $B5, $95, $07, $A9 ; 1D9E unclassified
    .byte $84, $AA, $82, $08, $C6, $B6, $02, $91 ; 1DA6 unclassified
    .byte $05, $B2, $11, $07, $5A, $82 ; 1DAE unclassified
    .byte $28, $B5, $CD, $04, $F0, $29, $81, $07 ; 1DB4 lookup
    .byte $BE, $82, $B7, $04, $85, $86, $B8, $16 ; 1DBC lookup
    .byte $B4, $0E, $81, $85, $86, $B7, $02, $82 ; 1DC4 lookup
    .byte $08, $B4, $85, $B7  ; 1DCC lookup
    .byte $09                 ; 1DD0 unclassified
    .byte $B6                 ; 1DD1 lookup
    .byte $0F                 ; 1DD2 unclassified
    .byte $86, $B7            ; 1DD3 lookup
    .byte $05                 ; 1DD5 unclassified
    .byte $B8                 ; 1DD6 lookup
    .byte $07                 ; 1DD7 unclassified
    .byte $04                 ; 1DD8 lookup
    .byte $A7                 ; 1DD9 unclassified
    .byte $82, $07, $E5, $83, $2C, $B5, $96, $07 ; 1DDA lookup
    .byte $E5, $84, $82, $28, $08, $0A, $29, $81 ; 1DE2 lookup
    .byte $07, $ED, $82, $92, $81, $A6, $08, $BB ; 1DEA lookup
    .byte $07, $FB, $81, $A6, $08, $B4, $07, $FB ; 1DF2 lookup
    .byte $82, $28, $B5, $CD, $04, $F0 ; 1DFA lookup

; Focus · Translation 8 · Compare the page offsets used by each language.
.org $1E00
    .byte $29, $81, $B7, $03, $81, $85, $86, $B7 ; 1E00 lookup
    .byte $02, $82, $B5, $CF, $A3, $07, $E5, $2C ; 1E08 lookup
    .byte $B5, $96, $83, $08, $1F, $2C, $B5 ; 1E10 lookup
    .byte $96                 ; 1E17 unclassified
    .byte $84, $B5, $97, $A5, $07, $46, $82, $28 ; 1E18 lookup
    .byte $08                 ; 1E20 lookup
    .byte $0A                 ; 1E21 unclassified
    .byte $29, $81, $87, $08, $C6, $07, $FB, $2C ; 1E22 lookup
    .byte $88, $07            ; 1E2A lookup
    .byte $ED                 ; 1E2C unclassified
    .byte $82, $ED, $A3, $91, $03, $08, $37, $A5 ; 1E2D lookup
    .byte $29, $82, $83, $2F, $B5 ; 1E35 lookup
    .byte $C3                 ; 1E3A unclassified
    .byte $84, $08, $43, $83, $08, $43, $84, $82 ; 1E3B lookup
    .byte $08, $50, $83, $2C, $08, $50, $84, $83 ; 1E43 lookup
    .byte $2F, $B5, $C3, $84, $82, $27, $08, $AD ; 1E4B lookup
    .byte $27, $81, $08, $F2, $08, $60, $81, $8F ; 1E53 lookup
    .byte $08, $69, $82       ; 1E5B lookup

; observed · Read the indexed byte on ROM page $1E
read_translation_table_8:
    TABLE                     ; 1E5E ТАБ
    RET                       ; 1E5F ВВ
    .byte $48, $A9, $A2, $08  ; 1E60 lookup
    .byte $9D                 ; 1E64 unclassified
    .byte $81, $08, $69, $82, $58, $B5 ; 1E65 lookup
    .byte $C7                 ; 1E6B unclassified
    .byte $A2, $81, $92, $03, $28, $B5 ; 1E6C lookup
    .byte $C0                 ; 1E72 unclassified
    .byte $A2, $91            ; 1E73 lookup
    .byte $83                 ; 1E75 unclassified
    .byte $08                 ; 1E76 lookup
    .byte $37                 ; 1E77 unclassified
    .byte $91                 ; 1E78 lookup
    .byte $03                 ; 1E79 unclassified
    .byte $29, $B5            ; 1E7A lookup
    .byte $C1                 ; 1E7C unclassified
    .byte $81, $49, $A9, $A2, $B4 ; 1E7D lookup
    .byte $07                 ; 1E82 unclassified
    .byte $08                 ; 1E83 lookup
    .byte $F2                 ; 1E84 unclassified
    .byte $B4                 ; 1E85 lookup
    .byte $08                 ; 1E86 unclassified
    .byte $81, $80, $45, $46, $A9, $A2, $B4, $07 ; 1E87 lookup
    .byte $08, $F2, $B4, $08, $2E, $B5, $C4, $B4 ; 1E8F lookup
    .byte $07, $09, $26, $B4, $08, $82 ; 1E97 lookup
    .byte $89, $83, $08, $A8, $90, $01, $81, $21 ; 1E9D unclassified
    .byte $84, $8A, $82, $3B, $81, $01, $78, $82 ; 1EA5 unclassified
    .byte $83, $3B, $81, $01, $7D, $84, $82, $08 ; 1EAD lookup
    .byte $C6, $B6, $0F, $B2, $00, $82, $08, $C6 ; 1EB5 lookup
    .byte $B6, $02, $91, $82, $B2, $00, $B8, $07 ; 1EBD lookup
    .byte $82, $20, $81, $89, $8E, $08, $DB, $8F ; 1EC5 lookup
    .byte $83, $80, $30, $39, $8F, $81, $09, $16 ; 1ECD lookup
    .byte $8F, $84, $8A, $91, $02, $82, $80, $49 ; 1ED5 lookup
    .byte $4E, $85, $92, $80, $91, $04, $91, $05 ; 1EDD lookup
    .byte $86, $81, $09, $16, $85, $92, $80, $91 ; 1EE5 lookup
    .byte $04, $91, $15, $86, $82, $8E, $80, $31 ; 1EED lookup
    .byte $39, $90, $02, $83, $80, $30, $39, $90 ; 1EF5 lookup
    .byte $02, $84, $82       ; 1EFD lookup

; Focus · Translation 9 · Separate grammar reads from the pointer-copy helper.
.org $1F00
    .byte $20, $81, $89, $8E, $80, $31, $39, $8F ; 1F00 lookup
    .byte $83, $80, $30, $39, $8F, $84, $8A, $B6 ; 1F08 lookup
    .byte $07, $91, $04, $91, $05, $82, $80, $41 ; 1F10 lookup
    .byte $5A, $81, $80, $60, $7E, $82 ; 1F18 lookup
    .byte $20, $81, $A1, $89, $05, $3E, $8A, $82 ; 1F1E unclassified
    .byte $08, $F2, $81, $30, $82, $08, $C6, $91 ; 1F26 lookup
    .byte $04                 ; 1F2E unclassified
    .byte $91                 ; 1F2F lookup
    .byte $05                 ; 1F30 unclassified
    .byte $B6                 ; 1F31 lookup
    .byte $07                 ; 1F32 unclassified
    .byte $82                 ; 1F33 lookup

; observed · Read the indexed byte on ROM page $1F
read_translation_table_9:
    TABLE                     ; 1F34 ТАБ
    RET                       ; 1F35 ВВ
    .byte $1F, $51, $2D, $50, $B1, $21, $02, $2C ; 1F36 unclassified
    .byte $4B, $23, $0F, $1F, $5E, $23, $0F, $29 ; 1F3E unclassified
    .byte $27, $21, $08, $2C, $43, $6C, $14, $DE ; 1F46 unclassified
    .byte $1F, $51, $3B, $23, $0F, $29, $27, $F1 ; 1F4E unclassified
    .byte $B1, $21, $01, $2C, $5D, $01, $15, $3B ; 1F56 unclassified
    .byte $27, $C0, $23, $0B, $29, $C0, $3B, $80 ; 1F5E unclassified
    .byte $31, $0C, $00, $3B, $80, $11, $FE, $3B ; 1F66 unclassified

; Static call candidate. Bank selection and return path need a trace.
copy_pointer_with_a4:
    ADDI $A4                  ; 1F6E +С ?
    BANK                      ; 1F70 УСП ?
    CALL copy_pointer         ; 1F71 ПВ ?
    ADD [$43]                 ; 1F73 +Я ?
    ST A3                     ; 1F75 ↑А ?
    RET                       ; 1F76 ВВ ?
    .byte $87, $08, $C6, $5B, $88, $03 ; 1F77 lookup
    .byte $74                 ; 1F7D unclassified
    .byte $81, $03, $6D, $82  ; 1F7E lookup
    .byte $23, $5C, $31, $00, $A2, $23, $7F, $31 ; 1F82 unclassified
    .byte $00, $14, $23, $7E, $31, $01, $30, $F5 ; 1F8A unclassified
    .byte $24, $4E, $55, $2C, $9A, $30, $2E, $F5 ; 1F92 unclassified
    .byte $23, $43, $31, $00, $38, $30, $2D, $29 ; 1F9A unclassified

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

; Static call candidate. Bank selection and return path need a trace.
normalize_digit_index:
    CALL scan_for_nonzero     ; 1FAF ПВ ?
    BNW1 .adjust_digit_index  ; 1FB1 УП0 ?
    RET                       ; 1FB3 ВВ ?

.adjust_digit_index:
    CALL adjust_digit_index   ; 1FB4 ПВ ?
    DISPATCH $09              ; 1FB6 ПК ?
    .byte $20                 ; 1FB8 unclassified

; inferred · Check bytes through A0 for a nonzero value
scan_for_nonzero:
    ADD [A0]                  ; 1FB9 +(А) ?
    XORI $00                  ; 1FBA ДС ?
    BW1 retreat_scan_pointer  ; 1FBC УП1 ?
    RET                       ; 1FBE ВВ ?

; inferred · Decrement the scan offset in A0
retreat_scan_pointer:
    ADD A0                    ; 1FBF +А ?
    SUBK.ST 1                 ; 1FC0 −К↑ ?
    ADD A0                    ; 1FC1 +А ?
    ADDK 1                    ; 1FC2 +К ?
    BNW1 scan_for_nonzero     ; 1FC3 УП0 ?
    RET                       ; 1FC5 ВВ ?

; observed · Test B4 and dispatch on $86
dispatch_output_status:
    SUB B4                    ; 1FC6 −В
    BW2 .done                 ; 1FC7 УП2
    ADD [console_state]       ; 1FC9 +Я ?
    DISPATCH $1F              ; 1FCB ПК ?
    .byte $D0, $FD, $DF, $6C, $29, $C1, $6F, $29 ; 1FCD unclassified
    .byte $20, $02, $2C, $DA, $6C, $6C, $25, $86 ; 1FD5 unclassified
    .byte $2F, $C9, $6F, $29, $20, $02, $2C, $F8 ; 1FDD unclassified
    .byte $81, $5C, $2E, $EB, $2F, $C6, $84, $5C ; 1FE5 unclassified
    .byte $84, $20, $A8, $2C, $C6, $6C, $29, $C1 ; 1FED unclassified
    .byte $C4, $2F, $FD, $80, $20, $0D, $2C, $F5 ; 1FF5 unclassified

.done:
    RET                       ; 1FFD ВВ
    .byte $00, $00            ; 1FFE unclassified
