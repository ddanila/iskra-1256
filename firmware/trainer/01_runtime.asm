; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0100

; observed · Trainer reset vector
; Static candidate
reset_line:
    DISPATCH $0F              ; 0100 ПК ?
    .byte $00                 ; 0102 unclassified
    .byte $69, $7F, $0B, $E0, $E7 ; 0103 lookup
    .byte $93                 ; 0108 unclassified
    .byte $7B, $17, $09, $0A, $18, $74, $67, $A2 ; 0109 lookup
    .byte $8D, $EA, $6B, $3C  ; 0111 lookup
    .byte $23, $08, $1F, $5E, $23, $0F, $1F, $5E ; 0115 unclassified
    .byte $23, $63, $0D, $82, $6C, $F3, $6C, $68 ; 011D unclassified
    .byte $3B, $CB, $60, $9F, $A2, $69, $E9, $7E ; 0125 unclassified
    .byte $12, $E7, $09, $E9, $9F, $E7, $34, $9E ; 012D unclassified
    .byte $17, $9D, $9F, $A2, $E7, $3C, $9F, $17 ; 0135 unclassified
    .byte $9D, $DE, $7D, $37, $18, $59, $01, $BD ; 013D unclassified
    .byte $58, $86, $26, $11, $98, $07, $8A, $01 ; 0145 unclassified
    .byte $64, $7C, $01, $74, $6C, $01, $64, $79 ; 014D unclassified
    .byte $72, $70, $18, $70, $74, $6C, $BB, $62 ; 0155 unclassified
    .byte $69, $11, $78, $C6, $39, $72, $78, $11 ; 015D unclassified
    .byte $69, $6F, $07, $B7, $4B, $00, $B0, $1E ; 0165 unclassified
    .byte $66, $ED, $14, $68, $6D, $48, $72, $60 ; 016D unclassified
    .byte $19, $61, $80, $47, $9B, $DF, $08, $88 ; 0175 unclassified
    .byte $AE, $9F, $1E       ; 017D unclassified
    .byte $6C, $B7, $6F, $0E, $C7, $F0 ; 0180 lookup
    .byte $C0                 ; 0186 unclassified
    .byte $6E, $08, $F7       ; 0187 lookup
    .byte $61, $E0, $93, $7B, $AE, $08, $F0, $B8 ; 018A unclassified
    .byte $6B, $97, $E0, $94  ; 0192 lookup
    .byte $FE                 ; 0196 unclassified
    .byte $7B, $42, $74, $87, $91, $07, $87, $11 ; 0197 lookup
    .byte $46, $90, $1B, $DF, $89, $DB, $50, $88 ; 019F lookup
    .byte $77, $C6, $9D, $86, $E1, $AE ; 01A7 lookup
    .byte $9D, $78, $71, $19  ; 01AD unclassified
    .byte $7B, $26, $D1, $61, $85, $A2, $9B, $D5 ; 01B1 lookup
    .byte $81, $16, $91, $74, $73, $86, $B3, $8A ; 01B9 lookup
    .byte $0C, $01, $1C, $BC, $79, $BC, $64, $7C ; 01C1 unclassified
    .byte $01, $14, $67, $A2, $CA, $29, $BD, $59 ; 01C9 unclassified
    .byte $72, $78, $AE, $01, $60, $C5, $4E ; 01D1 unclassified
    .byte $72, $78, $64, $40, $35, $60, $25, $60 ; 01D8 lookup
    .byte $15, $7C, $72, $78, $6A, $44, $50, $45 ; 01E0 lookup
    .byte $63, $50, $35, $6A, $30, $CD, $BE ; 01E8 lookup
    .byte $7E, $0B, $EC, $93  ; 01EF unclassified

; observed · Index by B5 plus three and dispatch to page nine
dispatch_decimal_lookup:
    ADD B5                    ; 01F3 +В
    ADDK 3                    ; 01F4 +К
    TABLE                     ; 01F5 ТАБ
    ST A2                     ; 01F6 ↑А
    DISPATCH $09              ; 01F7 ПК
    .byte lo(test_a4_high_against_01) ; 01F9 dispatch offset
    .byte $38, $38, $38, $38, $26, $3B ; 01FA unclassified

.org $0200
    .byte $00                 ; 0200 unclassified
    .byte $08, $16            ; 0201 lookup
    .byte $0C, $1A            ; 0203 unclassified
    .byte $32, $D5, $F9, $2B  ; 0205 lookup

; Traced
runtime_add_1:
    ADDK 1                    ; 0209 +К

; Traced | writes $1B
; Dispatch $00F2 index $00
set_mode_and_clear_digits:
    ST.L A3                   ; 020A ↑МА

; Traced
; Dispatch $020F index $0E
clear_before_decimal_lookup:
    CALL begin_long_clear     ; 020B ПВ
    CALL dispatch_decimal_lookup ; 020D ПВ
    DISPATCH $02              ; 020F ПК
    .byte lo(runtime_store_via_a0) ; 0211 dispatch offset
    .byte lo(set_high_digit_one) ; 0212 dispatch offset
    .byte lo(set_high_digit_three) ; 0213 dispatch offset
    .byte lo(add_5_via_ladder)     ; 0214 dispatch offset
    .byte lo(add_7_via_ladder)     ; 0215 dispatch offset
    .byte lo(add_9_via_ladder)     ; 0216 dispatch offset
    .byte lo(subtract_b1_from_08)  ; 0217 dispatch offset
    .byte lo(check_b5_threshold) ; 0218 dispatch offset
    .byte lo(fetch_decimal_table_entry) ; 0219 dispatch offset
    .byte lo(dispatch_decimal_lookup_into_a1) ; 021A dispatch offset
    .byte lo(lookup_arithmetic_byte_with_a4) ; 021B dispatch offset
    .byte lo(advance_b5_and_copy_class) ; 021C dispatch offset
    .byte lo(begin_dispatch_decimal_lookup) ; 021D dispatch offset
    .byte lo(increment_a4)         ; 021E dispatch offset
    .byte lo(clear_before_decimal_lookup) ; 021F dispatch offset
    .byte $F2                 ; 0220 unclassified

; Traced | reads $18 | writes $0F,$23
runtime_store_via_a0:
    ST [A0]                   ; 0221 ↑(А)
    ORI $40                   ; 0222 ∨
    JMP resume_st_b3          ; 0224 БП

; Traced
add_9_via_ladder:
    ADDK 2                    ; 0226 +К

; Traced
add_7_via_ladder:
    ADDK 2                    ; 0227 +К

; Traced
add_5_via_ladder:
    ADDK 2                    ; 0228 +К

; Traced
; Dispatch $020F index $02
set_high_digit_three:
    ADDK 2                    ; 0229 +К

; Traced | reads $18,$1B | writes $0F,$23
; Dispatch $020F index $01
set_high_digit_one:
    ADDK 1                    ; 022A +К
    ST.H [A0]                 ; 022B ↑С(А)
    SUB.L A3                  ; 022C −МА

resume_st_b3:
    ST B3                     ; 022D ↑В

; Traced | reads $18,$1D | writes $08,$0E,$0F
runtime_store_low_via_a0:
    ST.L [A0]                 ; 022E ↑М(А)
    CALL step_digit_group     ; 022F ПВ

repeat_add_l_a5:
    ADD.L A5                  ; 0231 +МА
    DISPATCH $03              ; 0232 ПК
    .byte lo(combine_signs) ; 0234 dispatch offset
    .byte lo(compare_b3_with_80)   ; 0235 dispatch offset
    .byte lo(multiply_decimal_operands) ; 0236 dispatch offset
    .byte lo(runtime_set_bits_08_in_a1) ; 0237 dispatch offset
    .byte lo(divide_decimal_operands) ; 0238 dispatch offset
    .byte lo(combine_sign_and_exponent) ; 0239 dispatch offset
    .byte lo(dispatch_to_page_06)  ; 023A dispatch offset
    .byte lo(extract_sign_then_add_a0) ; 023B dispatch offset
    .byte lo(initialize_decimal_pair) ; 023C dispatch offset
    .byte lo(dispatch_aligned_digits) ; 023D dispatch offset
    .byte $FD, $E0, $E0       ; 023E unclassified

; Traced | reads $1D,$21,$25,$27 | writes $19
; Dispatch $020F index $07
check_b5_threshold:
    SUB B5                    ; 0241 −В
    ADDI $E8                  ; 0242 +С
    BW2 subtract_b1_from_07   ; 0244 УП2
    JMP resume_ori_e8         ; 0246 БП ?

; Traced | reads $21,$37 | writes $1C,$1D,$1E,$37
decrement_cell_37:
    ADD [$37]                 ; 0248 +Я
    SUBK.ST 1                 ; 024A −К↑
    ORI $12                   ; 024B ∨
    ST A4                     ; 024D ↑А
    ST A6                     ; 024E ↑А
    ADDK 2                    ; 024F +К
    ST.L A5                   ; 0250 ↑МА

resume_ori_e8:
    ORI $E8                   ; 0251 ∨
    ADD B1                    ; 0253 +В

; Traced | reads $1D,$21,$27 | writes $19
subtract_b1_from_08:
    ADDI $08                  ; 0254 +С
    SUB B1                    ; 0256 −В

subtract_b1_from_07:
    ADDI $07                  ; 0257 +С
    SUB B1                    ; 0259 −В
    ADD B7                    ; 025A +В
    ST A1                     ; 025B ↑А
    CALL begin_long_clear     ; 025C ПВ
    CALL load_via_a1_into_via_a0 ; 025E ПВ
    JMP repeat_add_l_a5       ; 0260 БП

; Traced | reads $1C,$25 | writes $1D,$1F
; Dispatch $020F index $0B
advance_b5_and_copy_class:
    ADD B5                    ; 0262 +В
    ADDK 1                    ; 0263 +К
    ST A7                     ; 0264 ↑А
    ADD.H A4                  ; 0265 +СА
    ST.H A5                   ; 0266 ↑СА

; Traced | reads $19,$1B | writes $19,$1C,$25
begin_dispatch_decimal_lookup:
    CALL dispatch_decimal_lookup ; 0267 ПВ
    ST.H A1                   ; 0269 ↑СА
    CALL dispatch_decimal_lookup ; 026A ПВ
    ST.L A1                   ; 026C ↑МА
    ADD A1                    ; 026D +А
    ST B5                     ; 026E ↑В
    ST.H A4                   ; 026F ↑СА
    SUB.L A3                  ; 0270 −МА
    BW1 clear_before_decimal_lookup ; 0271 УП1
    JMP runtime_set_bits_09   ; 0273 БП

; Traced | reads $1C | writes $1C
increment_a4:
    ADD A4                    ; 0275 +А
    ADDK.ST 1                 ; 0276 +К↑
    JMP clear_before_decimal_lookup ; 0277 БП

; Traced | reads $1C | writes $1C,$25
lookup_arithmetic_byte_with_a4:
    ADD A4                    ; 0279 +А
    CALL lookup_arithmetic_byte ; 027A ПВ
    ST B5                     ; 027C ↑В
    ST.H A4                   ; 027D ↑СА
    JMP runtime_set_bits_09   ; 027E БП

; Traced | reads $22 | writes $1B,$1D
runtime_set_bits_7e:
    ORI $7E                   ; 0280 ∨
    SUB B2                    ; 0282 −В
    SUB B2                    ; 0283 −В
    BW2 .addi_07              ; 0284 УП2
    ORI $80                   ; 0286 ∨ ?
    ST A6                     ; 0288 ↑А ?
    ADDK 3                    ; 0289 +К ?

.addi_07:
    ADDI $07                  ; 028A +С
    ST.L A5                   ; 028C ↑МА
    ADDK 2                    ; 028D +К
    ST.L A3                   ; 028E ↑МА

; Traced | reads $19,$1E | writes $19,$1A,$1E,$24
; Dispatch $020F index $08
fetch_decimal_table_entry:
    CALL dispatch_decimal_lookup ; 028F ПВ
    TABLE                     ; 0291 ТАБ
    JMP add_a6_into_a6        ; 0292 БП

; Traced | reads $19,$1E,$22,$24 | writes 5 addresses
; Dispatch $07E5 index $00
clear_sign_if_b4_zero:
    SUB B4                    ; 0294 −В
    BNW1 runtime_set_bits_09  ; 0295 УП0
    ADD B2                    ; 0297 +В
    ANDI $7F                  ; 0298 ∧
    ST B2                     ; 029A ↑В
    ADDK 1                    ; 029B +К

add_a6_into_a6:
    ADD A6                    ; 029C +А
    ST A6                     ; 029D ↑А
    ADD A6                    ; 029E +А
    ST A1                     ; 029F ↑А
    ADD A1                    ; 02A0 +А
    XORI $8F                  ; 02A1 ДС
    BW1 set_high_digit_one    ; 02A3 УП1
    ADD A1                    ; 02A5 +А
    ADD A1                    ; 02A6 +А
    BW2 runtime_store_via_a0  ; 02A7 УП2
    ORI $E0                   ; 02A9 ∨
    ADD A1                    ; 02AB +А
    BW2 resume_ori_0b         ; 02AC УП2

repeat_ori_1d:
    ORI $1D                   ; 02AE ∨
    ST A2                     ; 02B0 ↑А

add_1_into_b4:
    ADDK 1                    ; 02B1 +К
    ST B4                     ; 02B2 ↑В
    CALL begin_long_clear     ; 02B3 ПВ
    DISPATCH $05              ; 02B5 ПК
    .byte lo(lookup_by_a1)         ; 02B7 dispatch offset
    .byte $6E, $D5            ; 02B8 unclassified

; Traced | reads $19 | writes $19,$1A,$24
dispatch_decimal_lookup_into_a1:
    CALL dispatch_decimal_lookup ; 02BA ПВ
    ST A1                     ; 02BC ↑А
    ADD A1                    ; 02BD +А
    ADDK 4                    ; 02BE +К
    BNW1 repeat_ori_1d        ; 02BF УП0
    ADD A1                    ; 02C1 +А
    ADDI $35                  ; 02C2 +С
    ST A1                     ; 02C4 ↑А

resume_ori_0b:
    ORI $0B                   ; 02C5 ∨
    ST A2                     ; 02C7 ↑А
    ORI $06                   ; 02C8 ∨
    JMP add_1_into_b4         ; 02CA БП

; Traced | reads $1D,$1F | writes $1C,$1F,$25
; Dispatch $00A0 index $05
test_a7_before_copy:
    SUB A7                    ; 02CC −А
    BW2 dispatch_to_page_05   ; 02CD УП2
    ADD A7                    ; 02CF +А
    ST B5                     ; 02D0 ↑В
    ST A7                     ; 02D1 ↑А
    ADD.H A5                  ; 02D2 +СА
    ST.H A4                   ; 02D3 ↑СА
    DISPATCH $00              ; 02D4 ПК
    .byte lo(decimal_dispatch_decimal_lookup) ; 02D6 dispatch offset

; Traced | reads $21
; Dispatch $00A0 index $01
adjust_digit_pointer:
    ORI $08                   ; 02D7 ∨
    SUB B1                    ; 02D9 −В

; Traced | reads $27
save_a1_and_copy_b1_to_a0_with_b7:
    ADD B7                    ; 02DA +В
    CALL save_a1_and_copy_b1_to_a0 ; 02DB ПВ

; Traced | writes $1D
runtime_set_bits_09:
    ORI $09                   ; 02DD ∨
    ST.L A5                   ; 02DF ↑МА
    JMP set_mode_and_clear_digits ; 02E0 БП

; Traced
dispatch_decimal_lookup_and_dispatch:
    CALL dispatch_decimal_lookup ; 02E2 ПВ
    DISPATCH $04              ; 02E4 ПК
    .byte $3A                 ; 02E6 unclassified
    .byte lo(decimal_add_b2_then_add_b2) ; 02E7 dispatch offset
    .byte lo(prepare_and_test_exponent) ; 02E8 dispatch offset
    .byte lo(sum_b2_and_be)        ; 02E9 dispatch offset
    .byte lo(move_exponent_to_be) ; 02EA dispatch offset
    .byte lo(isolate_sign_from_be) ; 02EB dispatch offset
    .byte $5A                 ; 02EC unclassified
    .byte lo(mask_b2_with_80)      ; 02ED dispatch offset
    .byte $B8                 ; 02EE unclassified
    .byte lo(increment_cell_37)    ; 02EF dispatch offset
    .byte $C5, $30, $53, $2C, $F8, $00, $53, $3B ; 02F0 unclassified
    .byte $00, $4E, $3B       ; 02F8 unclassified

dispatch_to_page_05:
    DISPATCH $05              ; 02FB ПК
    .byte lo(mask_cell_37_with_01) ; 02FD dispatch offset
    .byte $26, $3B            ; 02FE unclassified

.org $0300

; Traced
runtime_set_bits_08_in_a1:
    CALL set_bits_08_in_a1    ; 0300 ПВ

; Traced | reads 15 addresses | writes 9 addresses
; observed · Both languages route 9*3 here through $0854 with A0.H = 3.
multiply_decimal_operands:
    CALL mask_b3_with_80      ; 0302 ПВ
    CALL load_b1_into_a0      ; 0304 ПВ
    ADD B3                    ; 0306 +В
    ADD B2                    ; 0307 +В
    ADDK.ST 1                 ; 0308 +К↑
    CALL begin_short_clear    ; 0309 ПВ
    ADD A0                    ; 030B +А
    ST A1                     ; 030C ↑А
    ORI $10                   ; 030D ∨
    ST A2                     ; 030F ↑А
    CALL copy_via_a0_high_to_via_a2_low ; 0310 ПВ
    ADD B1                    ; 0312 +В
    ST A0                     ; 0313 ↑А
    ORI $06                   ; 0314 ∨
    SUB B1                    ; 0316 −В
    ST A1                     ; 0317 ↑А
    ORI $16                   ; 0318 ∨
    SUB B1                    ; 031A −В
    ST A2                     ; 031B ↑А

.add_a0:
    ADD A0                    ; 031C +А
    ADDK.ST 1                 ; 031D +К↑
    ADD.L [A0]                ; 031E +М(А)
    ST B3                     ; 031F ↑В
    ST.L [A0]                 ; 0320 ↑М(А)
    ADD.L [A2]                ; 0321 +М(А)
    CALL add_decimal_digits   ; 0322 ПВ
    ADD A2                    ; 0324 +А
    SUBK.ST 1                 ; 0325 −К↑
    ADD.H [A0]                ; 0326 +С(А)
    ST B3                     ; 0327 ↑В
    ST.H [A0]                 ; 0328 ↑С(А)
    ADD.H [A2]                ; 0329 +С(А)
    CALL add_decimal_digits   ; 032A ПВ
    ADD A1                    ; 032C +А
    SUBK.ST 1                 ; 032D −К↑
    BW1 .add_a0               ; 032E УП1
    JMP clear_before_normalization ; 0330 БП

; observed · Mask B3 and subtract it from B2
combine_sign_and_exponent:
    CALL begin_load_b2_into_a2 ; 0332 ПВ

; Traced | reads $22,$23 | writes $22
; observed · Both languages route 9/3 here through $0854 with A0.H = 0.
divide_decimal_operands:
    CALL mask_b3_with_80      ; 0334 ПВ
    ADD B2                    ; 0336 +В
    SUB B3                    ; 0337 −В
    ST B2                     ; 0338 ↑В
    DISPATCH $06              ; 0339 ПК
    .byte lo(dispatch_to_page_08)  ; 033B dispatch offset

; Traced
; Dispatch $0854 index $05
prepare_sign_and_digit_index:
    CALL begin_load_b2_into_a2 ; 033C ПВ

; Traced | reads 7 addresses | writes $19,$24
extract_sign_then_add_a0:
    CALL extract_sign         ; 033E ПВ
    ADD A0                    ; 0340 +А
    ADD B4                    ; 0341 +В
    SUBK 1                    ; 0342 −К
    BW2 .add_b4               ; 0343 УП2
    ADD B4                    ; 0345 +В
    ANDI $F0                  ; 0346 ∧
    BW1 .add_b2               ; 0348 УП1
    CALL begin_load_b2_into_a2 ; 034A ПВ ?

.add_b2:
    ADD B2                    ; 034C +В
    SUB B3                    ; 034D −В
    ST B4                     ; 034E ↑В
    SUB B4                    ; 034F −В
    BW2 .begin_digit_clear    ; 0350 УП2

.add_b4:
    ADD B4                    ; 0352 +В
    ADD B4                    ; 0353 +В
    BW2 repeat_dispatch_page_08 ; 0354 УП2
    JMP dispatch_to_page_07   ; 0356 БП

.begin_digit_clear:
    CALL begin_digit_clear    ; 0358 ПВ
    ORI $0F                   ; 035A ∨
    ST A1                     ; 035C ↑А

.sub_via_a1:
    SUB [A1]                  ; 035D −(А)
    SUBK 1                    ; 035E −К
    ADD [A0]                  ; 035F +(А)
    BW2 dispatch_to_page_07   ; 0360 УП2
    SUB [A0]                  ; 0362 −(А)
    SUBK 1                    ; 0363 −К
    ADD [A1]                  ; 0364 +(А)
    BW2 repeat_dispatch_page_08 ; 0365 УП2
    ADD A1                    ; 0367 +А ?
    SUBK.ST 1                 ; 0368 −К↑ ?
    ADD A0                    ; 0369 +А ?
    SUBK.ST 1                 ; 036A −К↑ ?
    BW1 .sub_via_a1           ; 036B УП1 ?

repeat_dispatch_page_08:
    DISPATCH $08              ; 036D ПК
    .byte lo(load_1_into_b4)       ; 036F dispatch offset

; Traced | reads 6 addresses | writes $00,$08,$18,$19
; Dispatch $0232 index $08
initialize_decimal_pair:
    ST A0                     ; 0370 ↑А
    ORI $08                   ; 0371 ∨
    ST A1                     ; 0373 ↑А
    ADD B2                    ; 0374 +В
    ST [A0]                   ; 0375 ↑(А)
    ADD B3                    ; 0376 +В
    ST [A1]                   ; 0377 ↑(А)

.add_via_a0:
    ADD [A0]                  ; 0378 +(А)
    SUB [A1]                  ; 0379 −(А)
    SUBK 1                    ; 037A −К
    BW2 repeat_dispatch_page_08 ; 037B УП2
    ADD A0                    ; 037D +А ?
    ADDK.ST 1                 ; 037E +К↑ ?
    ADD A1                    ; 037F +А ?
    ADDK.ST 1                 ; 0380 +К↑ ?
    BNW1 .add_via_a0          ; 0381 УП0 ?

dispatch_to_page_07:
    DISPATCH $07              ; 0383 ПК
    .byte lo(save_b4_then_add_l_a3) ; 0385 dispatch offset

; Traced | reads $23 | writes $23
compare_b3_with_80:
    ADD B3                    ; 0386 +В
    XORI $80                  ; 0387 ДС
    ST B3                     ; 0389 ↑В

; Traced | reads 22 addresses | writes 15 addresses
; observed · Both languages route addition and subtraction here through $0854.
combine_signs:
    CALL extract_sign         ; 038A ПВ
    ADD B2                    ; 038C +В
    SUB B3                    ; 038D −В
    ST A2                     ; 038E ↑А
    ADD A0                    ; 038F +А
    ST B3                     ; 0390 ↑В
    SUB A2                    ; 0391 −А
    BW2 .add_b3               ; 0392 УП2
    ADD A2                    ; 0394 +А
    ADD A2                    ; 0395 +А
    BW2 .sub_a2               ; 0396 УП2
    ORI $08                   ; 0398 ∨

.st_a1:
    ST A1                     ; 039A ↑А
    ADD A1                    ; 039B +А
    ST A0                     ; 039C ↑А
    SUB.H A2                  ; 039D −СА
    BW1 .begin_sum_a2_and_a2  ; 039E УП1
    CALL load_08_into_a0      ; 03A0 ПВ
    SUB.H A1                  ; 03A2 −СА
    BNW1 .route_digits        ; 03A3 УП0
    ADD B3                    ; 03A5 +В
    ST B4                     ; 03A6 ↑В

.route_digits:
    JMP .dispatch_to_page_06  ; 03A7 БП

.sub_a2:
    SUB A2                    ; 03A9 −А
    ST A2                     ; 03AA ↑А
    ADD A2                    ; 03AB +А
    ADD B2                    ; 03AC +В
    ST B2                     ; 03AD ↑В
    JMP .st_a1                ; 03AE БП

.begin_sum_a2_and_a2:
    CALL sum_a2_and_a2        ; 03B0 ПВ
    ADD A0                    ; 03B2 +А
    ADD.H A2                  ; 03B3 +СА
    ST A0                     ; 03B4 ↑А
    ADD.L A2                  ; 03B5 +МА
    ADD.L A2                  ; 03B6 +МА
    BNW1 .load_via_a0_into_via_a1 ; 03B7 УП0
    CALL copy_via_a0_high_to_via_a1_low ; 03B9 ПВ
    JMP .add_a1               ; 03BB БП

.load_via_a0_into_via_a1:
    CALL load_via_a0_into_via_a1 ; 03BD ПВ

.st_via_a1:
    ST [A1]                   ; 03BF ↑(А)

.add_a1:
    ADD A1                    ; 03C0 +А
    ADDK.ST 1                 ; 03C1 +К↑
    ADD A1                    ; 03C2 +А
    ANDI $07                  ; 03C3 ∧
    BNW1 .st_via_a1           ; 03C5 УП0

.add_b3:
    ADD B3                    ; 03C7 +В
    ADD B4                    ; 03C8 +В
    SUBK 1                    ; 03C9 −К
    BW2 resume_sub_b4         ; 03CA УП2
    ORI $08                   ; 03CC ∨
    BCDADD                    ; 03CE ЦСЛ
    BW2 .save_a0_and_copy_a0_to_a1 ; 03CF УП2
    JMP .dispatch_to_page_06  ; 03D1 БП

.save_a0_and_copy_a0_to_a1:
    CALL save_a0_and_copy_a0_to_a1 ; 03D3 ПВ
    ADDK 1                    ; 03D5 +К
    ST.H [A1]                 ; 03D6 ↑С(А)
    ADD B2                    ; 03D7 +В
    ADDK.ST 1                 ; 03D8 +К↑

.dispatch_to_page_06:
    DISPATCH $06              ; 03D9 ПК
    .byte lo(test_a3_low)          ; 03DB dispatch offset

; Traced
; Dispatch $0232 index $09
dispatch_aligned_digits:
    DISPATCH $08              ; 03DC ПК
    .byte lo(load_b3_into_b2_into_a1_and_dispatch) ; 03DE dispatch offset
    .byte $38, $07, $CD, $38  ; 03DF unclassified

resume_sub_b4:
    SUB B4                    ; 03E3 −В
    BW2 .ori_08               ; 03E4 УП2
    CALL set_bits_08_in_a1    ; 03E6 ПВ

.ori_08:
    ORI $08                   ; 03E8 ∨
    BCDSUB                    ; 03EA ЦВЧ
    BW2 .st_b4                ; 03EB УП2
    ST A0                     ; 03ED ↑А
    CALL test_via_a0_w1       ; 03EE ПВ
    ORI $80                   ; 03F0 ∨

.st_b4:
    ST B4                     ; 03F2 ↑В

; Traced | reads $18 | writes $19
; Dispatch $0682 index $00
clear_before_normalization:
    CALL begin_digit_clear    ; 03F3 ПВ
    ADD A0                    ; 03F5 +А
    ST A1                     ; 03F6 ↑А
    DISPATCH $06              ; 03F7 ПК
    .byte lo(normalize_decimal_digits) ; 03F9 dispatch offset

; Traced
dispatch_to_page_06:
    DISPATCH $06              ; 03FA ПК
    .byte lo(decimal_sequence)     ; 03FC dispatch offset
    .byte $30, $02, $DD       ; 03FD unclassified

.org $0400
    .byte $C6, $C7            ; 0400 unclassified
    .byte $7D                 ; 0402 lookup
    .byte $C1                 ; 0403 unclassified
    .byte $0B, $0B, $0B, $10  ; 0404 lookup
    .byte $49, $4A, $4C, $4D, $4F, $50, $4F, $50 ; 0408 unclassified
    .byte $93, $93, $93, $C0, $BE, $93, $BF, $7D ; 0410 unclassified
    .byte $7B, $D1, $D2       ; 0418 unclassified

; observed · Read the byte indexed by ACC on page four
lookup_arithmetic_byte:
    TABLE                     ; 041B ТАБ
    RET                       ; 041C ВВ

; Traced | reads $07,$18,$22,$27 | writes $18,$22,$2E,$98
; Dispatch $02E4 index $04
move_exponent_to_be:
    CALL decimal_add_b2       ; 041D ПВ
    ADD B2                    ; 041F +В
    ST BE                     ; 0420 ↑В
    ST B2                     ; 0421 ↑В
    ADD B7                    ; 0422 +В
    ST A0                     ; 0423 ↑А
    ST [A0]                   ; 0424 ↑(А)
    CALL begin_digit_clear    ; 0425 ПВ
    ORI $13                   ; 0427 ∨
    SUB [A0]                  ; 0429 −(А)
    BW2 runtime_resume_dispatch_page_02 ; 042A УП2
    DISPATCH $02              ; 042C ПК
    .byte lo(runtime_set_bits_7e)  ; 042E dispatch offset
    .byte $38, $82, $21, $40, $2C, $3A, $82, $21 ; 042F unclassified
    .byte $7F, $2C, $57, $82, $21, $7F, $C2, $82 ; 0437 unclassified
    .byte $41, $21, $7F, $23, $87, $23, $39, $2E ; 043F unclassified
    .byte $F6, $30, $02, $D7  ; 0447 unclassified

; Traced | reads $18 | writes $18
runtime_add_a0:
    ADD A0                    ; 044B +А
    SUBK.ST 1                 ; 044C −К↑

; Traced | reads 16 addresses | writes 15 addresses
runtime_add_via_a0:
    ADD [A0]                  ; 044D +(А)
    ST [A1]                   ; 044E ↑(А)
    ADD A1                    ; 044F +А
    SUBK.ST 1                 ; 0450 −К↑
    ADD A0                    ; 0451 +А
    ANDI $07                  ; 0452 ∧
    BNW1 runtime_add_a0       ; 0454 УП0
    RET                       ; 0456 ВВ
    .byte $30, $02, $F2, $82, $22, $80, $2F, $9D ; 0457 unclassified

; Traced | reads $18,$19,$1A,$22 | writes 5 addresses
decimal_add_b2_then_add_b2:
    CALL decimal_add_b2       ; 045F ПВ
    ADD B2                    ; 0461 +В
    ST A0                     ; 0462 ↑А
    ADDK 3                    ; 0463 +К
    ST.L A4                   ; 0464 ↑МА
    ADD.H A0                  ; 0465 +СА
    CALL save_a2_then_add_a2  ; 0466 ПВ
    ADD A2                    ; 0468 +А
    ST A1                     ; 0469 ↑А
    ADD.L A0                  ; 046A +МА
    CALL save_a2_then_add_a2  ; 046B ПВ
    ADD.H A2                  ; 046D +СА
    ADD A1                    ; 046E +А
    ST BE                     ; 046F ↑В
    ADD B2                    ; 0470 +В
    ANDI $01                  ; 0471 ∧
    ST B2                     ; 0473 ↑В
    JMP isolate_sign_from_be_dispatch_page_02 ; 0474 БП

; observed · Select the digit block then mask B2 with $3E
prepare_and_test_exponent:
    CALL begin_digit_clear    ; 0476 ПВ
    CALL decimal_add_b2       ; 0478 ПВ
    ADD B2                    ; 047A +В
    ANDI $3E                  ; 047B ∧
    BNW1 resume_dispatch_page_07 ; 047D УП0
    SUB B2                    ; 047F −В
    BW1 .add_h_via_a0         ; 0480 УП1
    ORI $9D                   ; 0482 ∨ ?
    ADD [A0]                  ; 0484 +(А) ?
    BW2 resume_dispatch_page_07 ; 0485 УП2 ?
    ADD [A0]                  ; 0487 +(А) ?
    ST A1                     ; 0488 ↑А ?
    CALL arithmetic_subtract_high_a1 ; 0489 ПВ ?
    ADD A1                    ; 048B +А ?
    JMP .st_be                ; 048C БП ?

.add_h_via_a0:
    ADD.H [A0]                ; 048E +С(А)

.st_be:
    ST BE                     ; 048F ↑В
    SUB B4                    ; 0490 −В
    BW2 runtime_dispatch_page_02 ; 0491 УП2
    SUB BE                    ; 0493 −В ?
    ST BE                     ; 0494 ↑В ?
    JMP runtime_dispatch_page_02 ; 0495 БП ?

; Traced | reads $22,$2E,$37 | writes $22
sum_b2_and_be:
    ADD B2                    ; 0497 +В
    ADD BE                    ; 0498 +В
    ANDI $7F                  ; 0499 ∧
    ADD [$37]                 ; 049B +Я
    ST B2                     ; 049D ↑В
    JMP resume_dispatch_page_00 ; 049E БП

; Traced | reads $21,$22,$27 | writes $1E,$22,$37
mask_b2_with_80:
    ADD B2                    ; 04A0 +В
    ANDI sign_bit             ; 04A1 ∧
    ST [$37]                  ; 04A3 ↑Я
    ORI $08                   ; 04A5 ∨
    SUB B1                    ; 04A7 −В
    ADD B7                    ; 04A8 +В
    CALL save_a1_and_copy_b1_to_a0 ; 04A9 ПВ
    CALL load_b3_into_b2_into_a1 ; 04AB ПВ
    JMP .addi_88              ; 04AD БП
    .byte $26, $3B            ; 04AF unclassified

.addi_88:
    ADDI $88                  ; 04B1 +С
    CALL save_a1_and_copy_b1_to_a0 ; 04B3 ПВ
    ST A6                     ; 04B5 ↑А
    JMP add_b2_then_andi_7f   ; 04B6 БП
    .byte $25, $37, $2F, $ED  ; 04B8 unclassified

; Traced | reads $22,$37 | writes $22,$37
increment_cell_37:
    ADD [$37]                 ; 04BC +Я
    ADDK.ST 1                 ; 04BE +К↑

add_b2_then_andi_7f:
    ADD B2                    ; 04BF +В
    ANDI $7F                  ; 04C0 ∧
    ST B2                     ; 04C2 ↑В
    JMP isolate_sign_from_be_dispatch_page_02 ; 04C3 БП
    .byte $B5, $5D, $00, $CE, $6D, $2F, $FC ; 04C5 unclassified

; Traced | reads $1A,$2E | writes $1A,$23
; Dispatch $02E4 index $05
isolate_sign_from_be:
    ADD BE                    ; 04CC +В
    ANDI sign_bit             ; 04CD ∧
    ST B3                     ; 04CF ↑В
    BW1 .add_be               ; 04D0 УП1
    SUB BE                    ; 04D2 −В ?
    ST BE                     ; 04D3 ↑В ?

.add_be:
    ADD BE                    ; 04D4 +В
    ST A2                     ; 04D5 ↑А
    CALL mask_a2_with_f8      ; 04D6 ПВ
    CALL begin_long_clear     ; 04D8 ПВ
    SUB.H A2                  ; 04DA −СА
    BW2 .add_l_a2             ; 04DB УП2
    ADD B3                    ; 04DD +В ?
    ADDK.ST 1                 ; 04DE +К↑ ?
    JMP .add_a2               ; 04DF БП ?

.add_l_a2:
    ADD.L A2                  ; 04E1 +МА
    ST.H A2                   ; 04E2 ↑СА
    ST.L A2                   ; 04E3 ↑МА

.add_a2:
    ADD A2                    ; 04E4 +А
    CALL fill_digit_group     ; 04E5 ПВ
    DISPATCH $03              ; 04E7 ПК
    .byte lo(runtime_set_bits_08_in_a1) ; 04E9 dispatch offset

resume_dispatch_page_07:
    DISPATCH $07              ; 04EA ПК ?
    .byte $6F                 ; 04EC unclassified

runtime_dispatch_page_02:
    DISPATCH $02              ; 04ED ПК
    .byte lo(runtime_set_bits_09)  ; 04EF dispatch offset

runtime_resume_dispatch_page_02:
    DISPATCH $02              ; 04F0 ПК ?
    .byte $86                 ; 04F2 unclassified

isolate_sign_from_be_dispatch_page_02:
    DISPATCH $02              ; 04F3 ПК
    .byte lo(save_a1_and_copy_b1_to_a0_with_b7) ; 04F5 dispatch offset
    .byte $30, $05, $AD       ; 04F6 unclassified

resume_dispatch_page_00:
    DISPATCH $00              ; 04F9 ПК
    .byte lo(decimal_dispatch_decimal_lookup) ; 04FB dispatch offset
    .byte $E8, $30, $02, $2C  ; 04FC unclassified

.org $0500
    .byte $10, $12, $50, $40, $16 ; 0500 lookup
    .byte $60, $10, $10       ; 0505 unclassified
    .byte $58, $11            ; 0508 lookup
    .byte $17, $23, $26, $52, $78, $13 ; 050A unclassified
    .byte $23                 ; 0510 lookup
    .byte $42, $75, $13, $41, $76 ; 0511 unclassified
    .byte $17, $31            ; 0516 lookup
    .byte $56, $10, $26, $57, $10 ; 0518 unclassified
    .byte $09, $07, $07, $08, $09 ; 051D lookup
    .byte $09, $0A, $06       ; 0522 unclassified
    .byte $07, $68            ; 0525 lookup
    .byte $38, $18, $27, $37, $67, $48 ; 0527 unclassified
    .byte $98                 ; 052D lookup
    .byte $58, $48, $27, $47, $77 ; 052E unclassified
    .byte $98, $88            ; 0533 lookup
    .byte $38, $09, $87, $77, $08, $29 ; 0535 unclassified
    .byte $87                 ; 053B lookup
    .byte $14, $20, $13, $39, $65, $20 ; 053C unclassified
    .byte $23                 ; 0542 lookup
    .byte $31, $15, $26       ; 0543 unclassified
    .byte $12                 ; 0546 lookup
    .byte $46, $20, $12, $25, $42, $62 ; 0547 unclassified
    .byte $02                 ; 054D lookup
    .byte $41, $70, $69       ; 054E unclassified
    .byte $93                 ; 0551 lookup
    .byte $91, $22, $41, $16, $92, $64 ; 0552 unclassified
    .byte $58                 ; 0558 lookup
    .byte $59, $79, $61       ; 0559 unclassified
    .byte $36                 ; 055C lookup
    .byte $89, $21, $26, $78, $62, $80 ; 055D unclassified
    .byte $50                 ; 0563 lookup
    .byte $26, $63, $39       ; 0564 unclassified
    .byte $59                 ; 0567 lookup
    .byte $82, $82, $05, $10, $76, $62 ; 0568 unclassified
    .byte $92                 ; 056E lookup
    .byte $53, $26, $62       ; 056F unclassified
    .byte $43                 ; 0572 lookup
    .byte $93, $01, $09, $48, $45, $47 ; 0573 unclassified
    .byte $99                 ; 0579 lookup
    .byte $58, $79, $82       ; 057A unclassified
    .byte $41                 ; 057D lookup
    .byte $63, $98, $81, $34, $88, $09 ; 057E unclassified
    .byte $40                 ; 0584 lookup
    .byte $97, $49, $07       ; 0585 unclassified
    .byte $97                 ; 0588 lookup
    .byte $38, $78, $77, $77, $67, $6D ; 0589 unclassified
    .byte $58                 ; 058F lookup
    .byte $98, $08            ; 0590 unclassified

repeat_add_a0:
    ADD A0                    ; 0592 +А
    SUBK.ST 1                 ; 0593 −К↑

; Traced | reads 18 addresses | writes 7 addresses
load_via_a1_into_via_a0:
    ADD [A1]                  ; 0594 +(А)
    ST [A0]                   ; 0595 ↑(А)
    ADD A1                    ; 0596 +А
    SUBK.ST 1                 ; 0597 −К↑
    ADD B1                    ; 0598 +В
    SUB A0                    ; 0599 −А
    ANDI $07                  ; 059A ∧
    BNW1 repeat_add_a0        ; 059C УП0
    ADD A0                    ; 059E +А
    ADD A0                    ; 059F +А
    BW1 resume_dispatch_page_08 ; 05A0 УП1

; Traced | reads $18 | writes $20
load_a0_into_b0:
    ADD A0                    ; 05A2 +А
    ST B0                     ; 05A3 ↑В
    CALL fill_digit_group     ; 05A4 ПВ
    DISPATCH $3F              ; 05A6 ПК
    .byte lo(compare_b4_with_06)   ; 05A8 dispatch offset
    .byte $38                 ; 05A9 unclassified

resume_dispatch_page_08:
    DISPATCH $08              ; 05AA ПК
    .byte lo(load_via_a0_into_b3)  ; 05AC dispatch offset

; Traced | reads $21,$35,$37 | writes $1B,$1C,$1D,$21
mask_cell_37_with_01:
    ADD [$37]                 ; 05AD +Я
    ANDI $01                  ; 05AF ∧
    BNW1 lookup_by_a1_dispatch_page_02 ; 05B1 УП0
    JMP .add_b1               ; 05B3 БП
    .byte $26, $3B            ; 05B5 unclassified

.add_b1:
    ADD B1                    ; 05B7 +В
    ADDK.ST 1                 ; 05B8 +К↑
    ADD [$35]                 ; 05B9 +Я
    ANDI $0F                  ; 05BB ∧
    XORI $0E                  ; 05BD ДС
    BNW1 .addi_06             ; 05BF УП0
    ADDK 1                    ; 05C1 +К

.addi_06:
    ADDI $06                  ; 05C2 +С
    ST.L A3                   ; 05C4 ↑МА
    CALL begin_long_clear     ; 05C5 ПВ
    ST.L A5                   ; 05C7 ↑МА
    ST A4                     ; 05C8 ↑А
    ADD [$35]                 ; 05C9 +Я
    SUBK 3                    ; 05CB −К
    BW1 dispatch_runtime_result ; 05CC УП1
    ADD [$35]                 ; 05CE +Я ?
    ANDI sign_bit             ; 05D0 ∧ ?
    ADD B2                    ; 05D2 +В ?
    ST B2                     ; 05D3 ↑В ?
    ADD [$35]                 ; 05D4 +Я ?
    ANDI $0F                  ; 05D6 ∧ ?
    XORI $01                  ; 05D8 ДС ?
    BNW1 dispatch_runtime_result ; 05DA УП0 ?
    ADD B2                    ; 05DC +В ?
    ANDI sign_bit             ; 05DD ∧ ?
    BW1 dispatch_runtime_result ; 05DF УП1 ?
    DISPATCH $08              ; 05E1 ПК ?
    .byte $93, $38            ; 05E3 unclassified

; Traced | reads 5 addresses | writes 9 addresses
lookup_by_a1:
    ADD A1                    ; 05E5 +А
    TABLE                     ; 05E6 ТАБ
    ST [A0]                   ; 05E7 ↑(А)
    ADD A0                    ; 05E8 +А
    ADD B4                    ; 05E9 +В
    BW1 .dispatch_to_page_08  ; 05EA УП1
    ORI $F8                   ; 05EC ∨
    ADD.L [A0]                ; 05EE +М(А)
    ANDI $7F                  ; 05EF ∧
    ST B3                     ; 05F1 ↑В
    DISPATCH $02              ; 05F2 ПК
    .byte lo(runtime_store_low_via_a0) ; 05F4 dispatch offset

.dispatch_to_page_08:
    DISPATCH $08              ; 05F5 ПК
    .byte lo(decrement_a0)         ; 05F7 dispatch offset

lookup_by_a1_dispatch_page_02:
    DISPATCH $02              ; 05F8 ПК
    .byte lo(decrement_cell_37)    ; 05FA dispatch offset
    .byte $38                 ; 05FB unclassified

; observed · Transfer to page two through the inline table
dispatch_runtime_result:
    DISPATCH $02              ; 05FC ПК
    .byte lo(runtime_store_via_a0) ; 05FE dispatch offset
    .byte $81                 ; 05FF unclassified
