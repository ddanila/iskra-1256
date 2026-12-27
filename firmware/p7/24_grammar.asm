; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Grammar byte streams and their page-local readers
; =================================================

; Focus · Grammar stream 0 · The page-local TABLE returns the byte consumed at $2A48.
.org $2400
    .byte $84, $CE, $05, $A7  ; 2400 lookup
    .byte $41                 ; 2404 unclassified
    .byte $83, $CE, $0C, $83, $CE, $C3 ; 2405 lookup
    .byte $41                 ; 240B unclassified
    .byte $04, $11, $00, $42, $04, $11, $6F, $63 ; 240C lookup
    .byte $04, $12, $73, $46, $04, $11, $94, $43 ; 2414 lookup
    .byte $04, $10, $C6, $53, $04, $11, $BE, $48 ; 241C lookup
    .byte $04, $12, $00, $70, $04, $12, $D0, $50 ; 2424 lookup
    .byte $04, $0E, $E0, $4D, $81 ; 242C lookup
    .byte $3F, $3F, $3F, $3F, $3F ; 2431 unclassified
    .byte $83, $CF, $00, $85, $50, $49, $80, $11 ; 2436 lookup
    .byte $84, $49, $80, $11, $83, $CE, $46, $81 ; 243E lookup
    .byte $85, $69, $89, $D3, $CC, $86, $41, $CE ; 2446 lookup
    .byte $5F, $93, $83, $81, $86, $30, $94, $95 ; 244E lookup
    .byte $CF, $E7, $86, $31, $94, $95, $CF, $EF ; 2456 lookup
    .byte $41                 ; 245E lookup via $24F3
    .byte $86, $69, $8C, $CE, $52, $94, $83, $CE ; 245F lookup
    .byte $79                 ; 2467 lookup
    .byte $41                 ; 2468 unclassified
    .byte $85, $CE, $36, $CF, $2B, $8A, $28, $A3 ; 2469 lookup
    .byte $CE, $69, $29, $80, $1C, $CF, $2B, $81 ; 2471 lookup
    .byte $89, $30, $94, $95, $CF, $E7, $94, $8A ; 2479 lookup
    .byte $96, $86, $31, $94, $95, $CE, $99, $88 ; 2481 lookup
    .byte $32, $94, $95, $CF, $E7, $94, $8A, $88 ; 2489 lookup
    .byte $33, $94, $95, $CF, $F7, $94, $8A ; 2491 lookup
    .byte $41                 ; 2498 lookup via $24F3
    .byte $86, $CF, $EF, $94, $8A, $96, $85, $CF ; 2499 lookup
    .byte $D1, $94, $8A       ; 24A1 lookup
    .byte $41                 ; 24A4 lookup via $24F3
    .byte $05, $0E, $AB, $CE, $69, $81, $04, $0E ; 24A5 lookup
    .byte $D3, $3D, $05, $0E, $B5, $CE, $CA ; 24AD lookup
    .byte $41                 ; 24B4 unclassified
    .byte $8D, $CE, $69       ; 24B5 lookup
    .iskra7 "ПЕРЕХ М"         ; 24B8 grammar spelling
    .byte $8D, $D3, $D3, $41, $83, $CE ; 24BF lookup
    .byte $A5, $83, $D0, $C6, $41, $84, $3E, $80 ; 24C5 lookup
    .byte $1A, $84, $3C, $80, $1B, $41, $87, $3E ; 24CD lookup
    .byte $80, $13, $AD, $CE, $46, $05, $0E, $B5 ; 24D5 lookup
    .byte $80, $19            ; 24DD lookup
    .byte $41                 ; 24DF unclassified
    .byte $84, $88, $D3, $D3  ; 24E0 lookup
    .byte $81                 ; 24E4 unclassified
    .byte $86, $30, $94, $95, $CF, $E7, $86, $31 ; 24E5 lookup
    .byte $94, $95, $CF, $EF  ; 24ED lookup
    .byte $41                 ; 24F1 lookup via $24F3

; observed · Use A0 as the offset on ROM page $24
read_grammar_table_0:
    ADD A0                    ; 24F2 +А
    TABLE                     ; 24F3 ТАБ
    RET                       ; 24F4 ВВ

; observed · Initialize A0 and the page selector from $03 and $02
load_grammar_position:
    ADD [saved_grammar_offset] ; 24F5 +Я
    ST A0                     ; 24F7 ↑А
    ADD [saved_grammar_page]  ; 24F8 +Я
    ST [grammar_page_code]    ; 24FA ↑Я
    ST [grammar_state]        ; 24FC ↑Я
    ST.L A3                   ; 24FE ↑МА
    RET                       ; 24FF ВВ

; Focus · Grammar stream 1 · Compare the selected offset with the previous page.
.org $2500
    .byte $86, $30, $84, $83, $CF, $17, $88, $CF ; 2500 lookup
    .byte $E7, $84, $83, $CF, $0F, $A0, $81, $08 ; 2508 lookup
    .byte $0F, $0F, $CF, $E7, $84, $83, $B0, $09 ; 2510 lookup
    .byte $0F, $0F, $2E, $80, $2A, $CF, $53, $B0 ; 2518 lookup
    .byte $84, $45, $D4, $28, $86, $7A, $48, $80 ; 2520 lookup
    .byte $3F, $B0, $C1, $05, $0F, $2B, $CF, $76 ; 2528 lookup
; Infix operators · $25FD reads the spelling at +3 and reaches the token at +5 on a match.
; In the grouped probes $2C2B writes the token to $0FFB. The last field's role is open.
.scope
; Each invocation emits exactly one record. Keep the final byte explicit until decoded.
.macro infix spelling, token, trailer
    .byte 7, $0E, $69, spelling, $80, token, trailer
.endmacro
.equ plus_token, $14
.equ minus_token, $15
.equ times_token, $16
.equ divide_token, $17
    infix $2B, plus_token, $AC ; 2530 lookup +
    infix $2D, minus_token, $AB ; 2537 lookup -
    infix $2A, times_token, $AA ; 253E lookup *
    infix $2F, divide_token, $A9 ; 2545 lookup /
.endscope
    .byte $06, $14, $07, $5E ; 254C lookup
    .byte $80, $18, $C1, $07, $0F, $53, $CF, $E7 ; 2550 lookup
    .byte $84, $83, $C1, $84, $2B, $80, $14, $84 ; 2558 lookup
    .byte $2D, $80, $15       ; 2560 lookup
    .byte $41                 ; 2563 unclassified
    .byte $89, $CF, $EF, $84, $83, $CF, $E7, $84 ; 2564 lookup
    .byte $83                 ; 256C lookup
    .byte $88, $36, $80, $26, $CF, $F1, $84, $83 ; 256D unclassified
    .byte $41                 ; 2575 unclassified
    .byte $85, $7A, $48, $80, $3F, $86, $49, $4E ; 2576 lookup
    .byte $54, $80, $34, $85, $4C, $4E, $80, $3B ; 257E lookup
    .byte $86, $45, $58, $50, $80, $37, $85, $50 ; 2586 lookup
    .byte $67, $80, $3D, $85, $67, $50, $80, $3C ; 258E lookup
    .byte $86, $43, $4F, $53, $80, $39, $86, $54 ; 2596 lookup
    .byte $41, $4E, $80, $3A, $84, $41, $CF, $DA ; 259E lookup
    .byte $08, $0F, $B3, $48, $49, $50, $80, $31 ; 25A6 lookup
    .byte $04, $0F, $C6, $53, $81, $86, $53, $49 ; 25AE lookup
    .byte $4E, $80, $38, $86, $43, $4F, $53, $80 ; 25B6 lookup
    .byte $39, $86, $54, $41, $4E, $80, $3A ; 25BE lookup
    .byte $41                 ; 25C5 unclassified
    .byte $85, $51, $52, $80, $36, $85, $49, $4E ; 25C6 lookup
    .byte $80, $38            ; 25CE lookup
    .byte $41                 ; 25D0 unclassified
    .byte $82, $36, $82, $37, $82, $38, $82, $39 ; 25D1 lookup
    .byte $81                 ; 25D9 lookup via $25FD
    .byte $07, $0F, $B3, $52, $43, $80, $35, $85 ; 25DA lookup
    .byte $42, $53, $80, $3E  ; 25E2 lookup
    .byte $41                 ; 25E6 lookup via $25FD
    .byte $82, $39, $82, $38, $82, $37, $82, $36 ; 25E7 lookup
    .byte $82, $35, $82, $34, $82, $33, $82, $32 ; 25EF lookup
    .byte $82, $31, $82, $30, $81 ; 25F7 lookup

; observed · Use A0 as the offset on ROM page $25
read_grammar_table_1:
    ADD A0                    ; 25FC +А
    TABLE                     ; 25FD ТАБ
    RET                       ; 25FE ВВ
    .byte $00                 ; 25FF unclassified

; Focus · Grammar stream 2 · Distinguish table bytes from the bank-crossing reader.
.org $2600
    .byte $88, $22, $80, $1F, $82, $81, $01, $A6 ; 2600 lookup
    .byte $8F, $45, $58, $80, $32, $82, $81, $01 ; 2608 lookup
    .byte $28, $D0, $28, $D0, $E4, $85, $29, $90 ; 2610 lookup
    .byte $48, $45, $58, $80, $32, $82, $81, $01 ; 2618 lookup
    .byte $28, $D0, $28, $D0, $E4, $85, $29, $81 ; 2620 lookup
    .byte $88, $D0, $31, $99, $D0, $31, $9B, $83 ; 2628 lookup
    .byte $81, $84, $41, $8D, $9A, $84, $42 ; 2630 lookup
    .byte $8E, $9A            ; 2637 unclassified
    .byte $84, $43, $8F, $9A, $84, $44, $90, $9A ; 2639 lookup
    .byte $84, $45, $91, $9A, $84, $46, $92, $9A ; 2641 lookup
    .byte $84, $CF, $E7, $98, $81, $96, $54, $52 ; 2649 lookup
    .byte $80, $33, $28, $82, $81, $01, $AA, $D0 ; 2651 lookup
    .byte $83, $A0, $2C, $D0, $9A, $2C, $B0, $D0 ; 2659 lookup
    .byte $9A, $86, $29, $97, $53, $54, $52, $80 ; 2661 lookup
    .byte $33, $28, $82, $81, $01, $AA, $D0, $83 ; 2669 lookup
    .byte $A0, $2C, $D0, $9A, $2C, $B0, $D0, $9A ; 2671 lookup
    .byte $86, $29, $81, $87, $41, $80, $2F, $D0 ; 2679 lookup
    .byte $8D, $83, $89, $43, $41, $AF ; 2681 lookup
    .byte $80, $2F            ; 2687 lookup via $26EB
    .byte $D0, $8D, $83, $81, $85, $D0, $A3, $94 ; 2689 lookup
    .byte $97, $87, $69, $89, $CE, $52, $94, $93 ; 2691 lookup
    .byte $41                 ; 2699 lookup via $26EB
    .byte $84, $CE, $46, $9D, $84, $D4, $23, $9E ; 269A lookup
    .byte $41                 ; 26A2 unclassified
    .byte $87, $CF, $E9, $94, $95, $CF, $E7, $86 ; 26A3 lookup
    .byte $39                 ; 26AB lookup
    .byte $94, $95, $CF, $EF  ; 26AC unclassified
    .byte $81, $83, $D0, $00, $83, $D0, $4E, $04 ; 26B0 lookup
    .byte $10, $BB, $43, $87, $69, $80, $2A, $89 ; 26B8 lookup
    .byte $D3, $CC, $83, $D0, $7C, $81, $05, $10 ; 26C0 lookup
    .byte $CC, $D0, $B1, $81, $04, $12, $B6, $3D ; 26C8 lookup
    .byte $05                 ; 26D0 lookup via $26EB
    .byte $10                 ; 26D1 lookup via $26EB
    .byte $D6                 ; 26D2 lookup via $26EB
    .byte $CE                 ; 26D3 lookup via $26EB
    .byte $CA                 ; 26D4 lookup via $26EB
    .byte $41                 ; 26D5 unclassified
    .byte $8D, $D4, $18       ; 26D6 lookup
    .iskra7 "ПЕРЕХ М"         ; 26D9 grammar spelling
    .byte $8D, $D3, $D3       ; 26E0 lookup
    .byte $41                 ; 26E3 unclassified
    .byte $05, $10, $E4, $D0, $28, $C1 ; 26E4 lookup

; observed · Use A0 as the offset on ROM page $26
read_grammar_table_2:
    ADD A0                    ; 26EA +А
    TABLE                     ; 26EB ТАБ
    RET                       ; 26EC ВВ

; Static call candidate. Bank selection and return path need a trace.
grammar_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 26ED ПВ ?
    ADD A5                    ; 26EF +А ?
    ST [position_page]        ; 26F0 ↑Я ?
    CALL previous_byte_across_banks ; 26F2 ПВ ?
    ADD A5                    ; 26F4 +А ?
    ST [position_low]         ; 26F5 ↑Я ?
    ADDI $DF                  ; 26F7 +С ?
    BANK                      ; 26F9 УСП ?
    CALL adjust_cursor_offset ; 26FA ПВ ?
    CALL check_cursor_bounds  ; 26FC ПВ ?
    RET                       ; 26FE ВВ ?
    .byte $3F                 ; 26FF unclassified

; Focus · Grammar stream 3 · Follow the page reader to the common decoder.
.org $2700
    .byte $09, $11, $11       ; 2700 lookup
    .iskra7 "ЫВОД "           ; 2703 grammar spelling
    .byte $95, $07, $11, $11  ; 2708 lookup
    .iskra7 "ВОД А"           ; 270C grammar spelling
    .byte $90, $70, $80, $01, $9F, $80, $04, $28 ; 2711 lookup
    .byte $D1, $66, $2C, $D1, $53, $29, $80, $1C ; 2719 lookup
    .byte $91, $41            ; 2721 lookup
    .byte $80, $00, $9F, $80, $03, $28, $D1, $66 ; 2723 lookup via $27ED
    .byte $2C, $D1, $5A, $2C, $D4, $23, $29 ; 272B lookup via $27ED
    .byte $A0, $4D, $80, $02, $9F ; 2732 lookup
    .byte $80, $05            ; 2737 lookup
    .byte $28, $82, $81, $01, $D2, $C9, $A1, $A8 ; 2739 lookup
    .byte $2C, $D1, $61, $A1, $2C, $D1, $DB, $AE ; 2741 lookup
    .byte $2C, $86, $AA, $D0, $83, $2C, $D4, $23 ; 2749 lookup
    .byte $29                 ; 2751 lookup
    .byte $41                 ; 2752 lookup via $27ED
    .byte $86, $70            ; 2753 lookup
    .byte $80                 ; 2755 lookup via $27ED
    .byte $2C                 ; 2756 lookup via $27ED
    .byte $D4                 ; 2757 lookup via $27ED
    .byte $23                 ; 2758 lookup via $27ED
    .byte $C1                 ; 2759 lookup
    .byte $83, $CE, $4B, $83, $D0, $7C ; 275A lookup via $27ED
    .byte $41                 ; 2760 unclassified
    .byte $84, $D0, $28       ; 2761 lookup
    .byte $A9                 ; 2764 unclassified
    .byte $C1, $88, $22       ; 2765 lookup
    .byte $80, $1F, $82, $81, $01, $A6 ; 2768 lookup via $27ED
    .byte $C1, $06, $11, $76  ; 276E lookup
    .iskra7 "ИКЛ"             ; 2772 grammar spelling
    .byte $41                 ; 2775 lookup via $27ED
    .byte $97, $28, $80, $08, $CE, $46, $2C, $82 ; 2776 lookup
    .byte $81, $01, $D4, $00, $85, $2C, $82, $81 ; 277E lookup
    .byte $01, $D4, $00, $85, $81, $02, $29, $86 ; 2786 lookup
    .byte $2A, $80, $07, $81, $02 ; 278E lookup
    .byte $41                 ; 2793 lookup via $27ED
    .byte $8C                 ; 2794 lookup
    .iskra7 "ЕЛЕКТ"           ; 2795 grammar spelling
    .byte $80, $10            ; 279A lookup
    .byte $28, $D1, $AD, $29, $86, $54, $4F, $70 ; 279C lookup
    .byte $80, $12, $83, $D0, $C6, $83, $D3, $89 ; 27A4 lookup
    .byte $41                 ; 27AC unclassified
    .byte $89, $D4, $23, $2C, $D4, $23, $2C, $D4 ; 27AD lookup
    .byte $23                 ; 27B5 lookup
    .byte $41                 ; 27B6 unclassified
    .byte $86, $CF, $E7, $A2, $D2, $C9 ; 27B7 lookup
    .byte $81                 ; 27BD lookup via $27ED
    .byte $08, $14, $1B, $43, $80, $2E, $3D, $3E ; 27BE lookup
    .byte $83, $D0, $C6, $07, $0E, $46, $80, $2D ; 27C6 lookup
    .byte $3D, $3E            ; 27CE lookup
    .byte $41                 ; 27D0 lookup via $27ED
    .byte $86, $48, $45, $58, $80, $32, $83, $D4 ; 27D1 lookup
    .byte $23                 ; 27D9 lookup
    .byte $41                 ; 27DA unclassified
    .byte $84, $D0, $28, $AB, $C1, $86, $45 ; 27DB lookup
    .byte $80, $2B, $D4, $23  ; 27E2 unclassified
    .byte $85, $D4, $23, $D2, $6C ; 27E6 lookup
    .byte $41                 ; 27EB unclassified

; observed · Use A0 as the offset on ROM page $27
read_grammar_table_3:
    ADD A0                    ; 27EC +А
    TABLE                     ; 27ED ТАБ
    RET                       ; 27EE ВВ

write_editor_code_1f:
    ADDK 3                    ; 27EF +К

write_editor_code_1c:
    ADDI $05                  ; 27F0 +С

write_editor_code_17:
    ADDI $16                  ; 27F2 +С

write_editor_code_01:
    ADDK 1                    ; 27F4 +К

append_editor_code:
    ST A5                     ; 27F5 ↑А
    CALL write_editor_byte_and_step ; 27F6 ПВ
    RET                       ; 27F8 ВВ

; observed · Save BC at $46 and BA at $47
save_ba_bc:
    ADD BC                    ; 27F9 +В
    ST [window_low]           ; 27FA ↑Я
    ADD BA                    ; 27FC +В
    ST [window_page]          ; 27FD ↑Я
    RET                       ; 27FF ВВ

; Focus · Grammar stream 4 · Separate the tape write entry from the lookup stream.
.org $2800
    .byte $04, $12, $78, $45, $88, $70, $80, $0B ; 2800 lookup
    .byte $28, $CE, $46, $29, $88, $4D, $80, $0A ; 2808 lookup
    .byte $28, $CE, $46, $29, $0B, $12, $99 ; 2810 lookup
    .iskra7 "РОГР"            ; 2817 grammar spelling
    .byte $80, $A1, $A4, $20, $85 ; 281B lookup
    .byte $80, $2C, $D4, $23  ; 2820 lookup
    .byte $41                 ; 2824 unclassified
    .byte $85, $4D, $8D, $D3, $D3, $86, $70, $80 ; 2825 lookup
    .byte $06, $D4, $23       ; 282D lookup
    .byte $41                 ; 2830 lookup via $28DE
    .byte $12, $12, $31, $46, $30, $39, $80, $49 ; 2831 lookup
    .byte $28, $82, $81, $01, $B0, $D0, $9A, $29 ; 2839 lookup
    .byte $86, $2C, $07, $12, $31, $CE, $46, $D2 ; 2841 lookup
    .byte $5F, $07, $12, $31, $D0, $B1, $D2, $52 ; 2849 lookup
    .byte $C1, $8A, $28, $80, $1D, $D1, $D1, $29 ; 2851 lookup
    .byte $80, $1C, $2C, $82, $2C ; 2859 lookup
    .byte $81                 ; 285E lookup via $28DE
    .byte $8A, $28, $80, $1D, $D1, $E0, $29, $80 ; 285F lookup
    .byte $1C, $2C, $82, $2C  ; 2867 lookup
    .byte $81                 ; 286B lookup via $28DE
    .byte $86, $2E, $80, $2A, $D4, $23 ; 286C lookup
    .byte $C1                 ; 2872 lookup
    .byte $04, $13, $00, $30  ; 2873 lookup
    .byte $41                 ; 2877 lookup via $28DE
    .byte $0C, $12, $AC       ; 2878 lookup
    .iskra7 "ЧАТЬ"            ; 287B grammar spelling
    .byte $80                 ; 287F lookup
    .byte $09, $28, $D2, $31, $07, $12, $25 ; 2880 lookup
    .iskra7 "РЕХ А"           ; 2887 grammar spelling

select_tape_write_then_copy_tail:
    CALL select_tape_write    ; 288C ПВ
    CALL copy_tail            ; 288E ПВ
    RET                       ; 2890 ВВ
    .byte $3F, $3F, $3F, $3F, $3F, $3F, $3F, $3F ; 2891 unclassified
    .byte $08, $12, $A2, $D3, $DA, $9C, $80, $A3 ; 2899 lookup
    .byte $C1, $89            ; 28A1 lookup
    .iskra7 "ПЕЧАТЬ"          ; 28A3 ПРОГР n ПЕЧАТЬ via $28DE
    .byte $80, $09            ; 28A9 lookup via $28DE · word-print
    .byte $C1, $84, $29, $80, $1C, $85, $2C, $29 ; 28AB lookup
    .byte $80, $16            ; 28B3 lookup
    .byte $41                 ; 28B5 lookup via $28DE
    .byte $86, $3E, $80, $13, $D4, $1B, $05, $10 ; 28B6 lookup
    .byte $D6, $80, $19       ; 28BE lookup
    .byte $41                 ; 28C1 unclassified
    .byte $06, $12, $C2, $CF, $E7, $A5, $C1, $06 ; 28C2 lookup
    .byte $12, $C9, $CF, $E7, $A2, $C1, $89, $45 ; 28CA lookup
    .byte $64, $80, $A5, $A4, $20, $D3, $DA, $83 ; 28D2 lookup
    .byte $CE, $A5            ; 28DA lookup
    .byte $41                 ; 28DC lookup via $28DE

; observed · Use A0 as the offset on ROM page $28
read_grammar_table_4:
    ADD A0                    ; 28DD +А
    TABLE                     ; 28DE ТАБ
    RET                       ; 28DF ВВ

; observed · Set the transfer direction during ВЫВОД П
select_tape_write:
    ST A2                     ; 28E0 ↑А
    ADDK 1                    ; 28E1 +К
    JMP resume_start_input_transfer ; 28E2 БП

; observed · Clear the direction during ВВОД П
select_tape_read:
    ST A2                     ; 28E4 ↑А

resume_start_input_transfer:
    ST [transfer_flag]        ; 28E5 ↑Я

prepare_grammar_offset:
    SUBK 1                    ; 28E7 −К
    ST A7                     ; 28E8 ↑А
    ADDK 1                    ; 28E9 +К
    ST BD                     ; 28EA ↑В
    SUB A2                    ; 28EB −А
    BW2 .save_displacement ; 28EC УП2
    ADDK 1                    ; 28EE +К ?

.save_displacement:
    ST B3                     ; 28EF ↑В
    ADD A7                    ; 28F0 +А
    SUB A2                    ; 28F1 −А
    ST A2                     ; 28F2 ↑А
    CALL prepare_transfer_fields ; 28F3 ПВ
    RET                       ; 28F5 ВВ

begin_read_workspace_byte:
    CALL read_workspace_byte  ; 28F6 ПВ
    ADD.L A5                  ; 28F8 +МА
    ANDI $04                  ; 28F9 ∧
    BW1 .done                 ; 28FB УП1
    ADDI $80                  ; 28FD +С

.done:
    RET                       ; 28FF ВВ

; Focus · Grammar stream 5 · Compare the final reader with the program pair fetch.
.org $2900
    .byte $91, $30, $80, $40, $28, $D0, $B4, $2C ; 2900 lookup
    .byte $43, $69, $89, $D3, $CC, $2C, $CE, $46 ; 2908 lookup
    .byte $29, $8E, $31, $80, $41, $28, $69, $89 ; 2910 lookup
    .byte $D3, $CC, $2C, $4D, $CE, $E0, $29, $9D ; 2918 lookup
    .byte $32, $80, $42, $28, $AA, $D0, $83, $A0 ; 2920 lookup
    .byte $2C, $D4, $23, $2C, $CE, $4B, $2C, $D4 ; 2928 lookup
    .byte $23, $2C, $D4, $23, $A0, $A0, $A0, $A0 ; 2930 lookup
    .byte $A0, $A0, $A0, $29, $9C, $33, $80, $43 ; 2938 lookup
    .byte $28, $CE, $4B, $2C, $D4, $23, $2C, $AA ; 2940 lookup
    .byte $D0, $83, $2C, $D4, $23, $2C, $D4, $23 ; 2948 lookup
    .byte $A0, $A0, $A0, $A0, $A0, $A0, $A0, $29 ; 2950 lookup
    .byte $8A, $34            ; 2958 lookup
    .byte $80, $44, $28, $CF, $E7, $84, $83, $29 ; 295A lookup via $29E2
    .byte $92, $35, $80, $45, $28, $CF, $E7, $84 ; 2962 lookup
    .byte $83, $2C, $82, $81, $01, $B0, $D0, $9A ; 296A lookup
    .byte $29, $86, $8C, $36  ; 2972 lookup
    .byte $80, $46, $28, $D4, $23, $2C, $4D, $CE ; 2976 unclassified
    .byte $E0, $29            ; 297E unclassified
    .byte $84, $37, $80, $47, $84, $38, $80, $48 ; 2980 lookup
    .byte $41                 ; 2988 lookup via $29E2
    .byte $0B, $13, $9F       ; 2989 lookup
    .iskra7 "БРОС"            ; 298C grammar spelling
    .byte $80                 ; 2990 lookup
    .byte $A0, $A4, $20, $0A, $13, $B0, $7E, $45 ; 2991 lookup
    .byte $54, $80, $A2, $A4, $20 ; 2999 lookup
    .byte $41                 ; 299E lookup via $29E2
    .byte $89, $D3, $DA, $9C, $80, $A6, $2C, $D4 ; 299F lookup
    .byte $23, $C1            ; 29A7 lookup
    .byte $3F, $3F, $3F, $3F, $3F, $3F, $3F ; 29A9 unclassified
    .byte $08, $13, $C4, $70  ; 29B0 lookup
    .byte $80, $2C, $D4, $23  ; 29B4 unclassified
    .byte $08, $13, $C4, $D3, $DA, $9C, $80, $A4 ; 29B8 lookup
    .byte $83, $D3, $C4       ; 29C0 lookup
    .byte $C1                 ; 29C3 unclassified
    .byte $87                 ; 29C4 lookup
    .iskra7 "СТОП"            ; 29C5 grammar spelling
    .byte $80, $12, $C1       ; 29C9 lookup
    .byte $86, $CE, $52, $94, $93, $83 ; 29CC lookup
    .byte $41                 ; 29D2 unclassified
    .byte $86, $CE, $E5, $94, $93, $83 ; 29D3 lookup
    .byte $41                 ; 29D9 unclassified
    .byte $86, $CF, $E7, $A5, $D2, $C2, $81 ; 29DA lookup

; observed · Use A0 as the offset on ROM page $29
read_grammar_table_5:
    ADD A0                    ; 29E1 +А
    TABLE                     ; 29E2 ТАБ
    RET                       ; 29E3 ВВ

; inferred · Read two preceding bytes through the upper bank into B5 and B4
fetch_program_pair:
    CALL previous_byte_across_banks ; 29E4 ПВ ?
    ADD A5                    ; 29E6 +А ?
    ST B5                     ; 29E7 ↑В ?
    CALL previous_byte_across_banks ; 29E8 ПВ ?
    ADD A5                    ; 29EA +А ?
    ST B4                     ; 29EB ↑В ?
    ADD B4                    ; 29EC +В ?
    ADDK.ST 2                 ; 29ED +К↑ ?
    BW2 .advance_field        ; 29EE УП2 ?
    RET                       ; 29F0 ВВ ?

.advance_field:
    ADD B5                    ; 29F1 +В ?
    ADDK.ST 1                 ; 29F2 +К↑ ?
    RET                       ; 29F3 ВВ ?

; inferred · Read editor bytes until code $1C
scan_to_separator:
    CALL read_last_editor_byte ; 29F4 ПВ · p7-string-rewind

.check_record_end:
    ADD A5                    ; 29F6 +А · p7-string-rewind
    XORI $1C                  ; 29F7 ДС · p7-string-rewind
    BNW1 .read_tape_setting   ; 29F9 УП0 · p7-string-rewind
    RET                       ; 29FB ВВ · p7-string-rewind

.read_tape_setting:
    CALL read_tape_setting    ; 29FC ПВ · p7-string-rewind
    JMP .check_record_end     ; 29FE БП · p7-string-rewind
