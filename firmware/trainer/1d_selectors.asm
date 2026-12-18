; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Translation pages, selectors and scanning
; =========================================

; Focus · Translation 7 · Inspect the selectors used by the page reader.
.org $1D00
    .byte $92, $04, $85, $86, $09 ; 1D00 lookup
    .byte $00                 ; 1D05 lookup via $1D20
    .byte $B2                 ; 1D06 lookup
    .byte $0B                 ; 1D07 lookup via $1D20
    .byte $2C, $B5            ; 1D08 lookup
    .byte $98                 ; 1D0A lookup via $1D20
    .byte $09                 ; 1D0B lookup
    .byte $00                 ; 1D0C lookup via $1D20
    .byte $B2                 ; 1D0D lookup
    .byte $0B                 ; 1D0E lookup via $1D20
    .byte $2C, $B5            ; 1D0F lookup
    .byte $99                 ; 1D11 lookup via $1D20
    .byte $09                 ; 1D12 lookup
    .byte $00                 ; 1D13 lookup via $1D20
    .byte $B2                 ; 1D14 lookup
    .byte $0B                 ; 1D15 lookup via $1D20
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
    .byte $94                 ; 1D55 lookup via $1D20
    .byte $04                 ; 1D56 lookup
    .byte $14                 ; 1D57 lookup via $1D20
    .byte $86, $82, $3D, $06  ; 1D58 lookup
    .byte $36                 ; 1D5C lookup via $1D20
    .byte $81, $82, $09, $00, $B2, $0B, $81 ; 1D5D lookup
    .byte $91, $04, $91, $05, $8F, $B6, $06, $B2 ; 1D64 lookup via $1D20
    .byte $02, $A3, $AB, $28, $07, $82 ; 1D6C lookup via $1D20
    .byte $83, $2C            ; 1D72 unclassified
    .byte $07, $82, $84, $29, $2C, $AD, $A5, $08 ; 1D74 unclassified
    .byte $B4, $B7, $02, $82, $26, $3B ; 1D7C unclassified
    .byte $09, $00            ; 1D82 lookup via $1D20
    .byte $B2                 ; 1D84 lookup via $1D20
    .byte $0B                 ; 1D85 unclassified
    .byte $AC, $82            ; 1D86 lookup via $1D20
    .byte $07, $93, $83, $2C, $B5, $95, $07, $93 ; 1D88 lookup
    .byte $84, $AA, $82, $08, $C6, $B6, $02, $91 ; 1D90 lookup
    .byte $15, $B2, $11, $07, $5A, $82 ; 1D98 lookup
    .byte $07, $A9, $83, $2C, $B5 ; 1D9E lookup via $1D20
    .byte $95                 ; 1DA3 unclassified
    .byte $07                 ; 1DA4 lookup via $1D20
    .byte $A9                 ; 1DA5 unclassified
    .byte $84, $AA, $82, $08, $C6, $B6, $02, $91 ; 1DA6 lookup via $1D20
    .byte $05, $B2, $11, $07, $5A, $82 ; 1DAE lookup via $1D20
    .byte $28, $B5, $CD, $04, $F0, $29, $81, $07 ; 1DB4 lookup
    .byte $BE, $82, $B7, $04, $85, $86, $B8, $16 ; 1DBC lookup
    .byte $B4, $0E, $81, $85, $86, $B7, $02, $82 ; 1DC4 lookup
    .byte $08, $B4, $85, $B7  ; 1DCC lookup
    .byte $09                 ; 1DD0 lookup via $1D20
    .byte $B6                 ; 1DD1 lookup
    .byte $0F                 ; 1DD2 unclassified
    .byte $86, $B7            ; 1DD3 lookup
    .byte $05                 ; 1DD5 lookup via $1D20
    .byte $B8                 ; 1DD6 lookup
    .byte $07                 ; 1DD7 lookup via $1D20
    .byte $04                 ; 1DD8 lookup
    .byte $A7                 ; 1DD9 lookup via $1D20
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
    .byte $9D                  ; 1E64 lookup via $1E5E
    .byte $81, $08, $69, $82, $58, $B5 ; 1E65 lookup
    .byte $C7                 ; 1E6B lookup via $1E5E
    .byte $A2, $81, $92, $03, $28, $B5 ; 1E6C lookup
    .byte $C0                  ; 1E72 lookup via $1E5E
    .byte $A2, $91            ; 1E73 lookup
    .byte $83                  ; 1E75 lookup via $1E5E
    .byte $08                 ; 1E76 lookup
    .byte $37                  ; 1E77 lookup via $1E5E
    .byte $91                 ; 1E78 lookup
    .byte $03                  ; 1E79 lookup via $1E5E
    .byte $29, $B5            ; 1E7A lookup
    .byte $C1                  ; 1E7C lookup via $1E5E
    .byte $81, $49, $A9, $A2, $B4 ; 1E7D lookup
    .byte $07                 ; 1E82 lookup via $1E5E
    .byte $08                 ; 1E83 lookup
    .byte $F2                 ; 1E84 lookup via $1E5E
    .byte $B4                 ; 1E85 lookup
    .byte $08                 ; 1E86 lookup via $1E5E
    .byte $81, $80, $45, $46, $A9, $A2, $B4, $07 ; 1E87 lookup
    .byte $08, $F2, $B4, $08, $2E, $B5, $C4, $B4 ; 1E8F lookup
    .byte $07, $09, $26, $B4, $08, $82 ; 1E97 lookup
    .byte $89                  ; 1E9D lookup via $1E5E
    .byte $83                  ; 1E9E lookup via $1E5E
    .byte $08                  ; 1E9F lookup via $1E5E
    .byte $A8                  ; 1EA0 lookup via $1E5E
    .byte $90                  ; 1EA1 lookup via $1E5E
    .byte $01                  ; 1EA2 lookup via $1E5E
    .byte $81                  ; 1EA3 lookup via $1E5E
    .byte $21                  ; 1EA4 lookup via $1E5E
    .byte $84                  ; 1EA5 lookup via $1E5E
    .byte $8A                  ; 1EA6 lookup via $1E5E
    .byte $82                  ; 1EA7 lookup via $1E5E
    .byte $3B                  ; 1EA8 lookup via $1E5E
    .byte $81                  ; 1EA9 lookup via $1E5E
    .byte $01                  ; 1EAA lookup via $1E5E
    .byte $78                  ; 1EAB lookup via $1E5E
    .byte $82                  ; 1EAC lookup via $1E5E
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
    .byte $20, $81, $A1, $89, $05, $3E, $8A, $82 ; 1F1E lookup via $1F34
    .byte $08, $F2, $81, $30, $82, $08, $C6, $91 ; 1F26 lookup
    .byte $04                 ; 1F2E lookup via $1F34
    .byte $91                 ; 1F2F lookup
    .byte $05                 ; 1F30 lookup via $1F34
    .byte $B6                 ; 1F31 lookup
    .byte $07                 ; 1F32 lookup via $1F34
    .byte $82                 ; 1F33 lookup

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

; Static call candidate. Bank selection and return path need a trace.
copy_pointer_with_a4:
    ADDI $A4                  ; 1F6E +С ?
    BANK                      ; 1F70 УСП ?
    CALL copy_pointer         ; 1F71 ПВ ?
    ADD [$43]                 ; 1F73 +Я ?
    ST A3                     ; 1F75 ↑А ?
    RET                       ; 1F76 ВВ ?
    .byte $87, $08, $C6, $5B, $88, $03 ; 1F77 lookup
    .byte $74                 ; 1F7D lookup via $1F34
    .byte $81, $03, $6D, $82  ; 1F7E lookup

; Observed from $2D26. See a-reference.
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
    ST A5                     ; 1F91 ↑А
    ADD [selector_count]      ; 1F92 +Я
    SUB.L A5                  ; 1F94 −МА
    BNW1 advance_before_execution ; 1F95 УП0
    .byte $30, $2E, $F5       ; 1F97 unclassified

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

; Static call candidate. Bank selection and return path need a trace.
normalize_digit_index:
    CALL scan_for_nonzero     ; 1FAF ПВ
    BNW1 .adjust_digit_index  ; 1FB1 УП0
    RET                       ; 1FB3 ВВ

.adjust_digit_index:
    CALL adjust_digit_index   ; 1FB4 ПВ · trainer-966
    DISPATCH $09              ; 1FB6 ПК · trainer-966
    .byte $20                 ; 1FB8 dispatch offset via $1FB6

; inferred · Check bytes through A0 for a nonzero value
scan_for_nonzero:
    ADD [A0]                  ; 1FB9 +(А)
    XORI $00                  ; 1FBA ДС
    BW1 retreat_scan_pointer  ; 1FBC УП1
    RET                       ; 1FBE ВВ · trainer-966

; inferred · Decrement the scan offset in A0
retreat_scan_pointer:
    ADD A0                    ; 1FBF +А
    SUBK.ST 1                 ; 1FC0 −К↑
    ADD A0                    ; 1FC1 +А
    ADDK 1                    ; 1FC2 +К
    BNW1 scan_for_nonzero     ; 1FC3 УП0
    RET                       ; 1FC5 ВВ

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
