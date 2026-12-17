; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0300
    .byte $50, $49, $3D, $3E, $FA, $48, $E7, $50 ; 0300 lookup
    .byte $50, $E7, $4C, $4E, $53, $49, $4E, $43 ; 0308 lookup
    .byte $4F, $53, $54, $41, $4E, $41, $52, $43 ; 0310 lookup
    .byte $48, $49, $50, $41, $42, $53, $45, $58 ; 0318 lookup
    .byte $50, $49, $4E, $54, $53, $51, $52, $48 ; 0320 lookup
    .byte $45, $58, $E3, $E9, $4B, $EC, $53, $54 ; 0328 lookup
    .byte $52, $28, $43, $54, $4F, $F0, $50, $45 ; 0330 lookup
    .byte $E4, $20, $43, $FE, $45, $54, $20, $42 ; 0338 lookup
    .byte $42, $4F, $E4, $20, $08, $08, $08, $08 ; 0340 lookup
    .byte $08, $09, $09, $09, $09, $09, $42, $F9 ; 0348 lookup
    .byte $42, $4F, $E4, $20, $43, $E2, $50, $4F ; 0350 lookup
    .byte $43, $20, $F0, $45, $50, $45, $58, $20 ; 0358 lookup
    .byte $F0, $50, $4F, $E7, $50, $20, $F0, $45 ; 0360 lookup
    .byte $FE, $41, $54, $F8, $43, $45, $EC, $45 ; 0368 lookup
    .byte $4B, $54, $28, $0C, $18 ; 0370 lookup

; Traced | reads $24 | writes $1D
lookup_0375:
    ADD B4                    ; 0375 +В
    TABLE                     ; 0376 ТАБ
    ST A5                     ; 0377 ↑А
    RET                       ; 0378 ВВ
    .byte $6C, $23, $7F       ; 0379 unclassified

; Traced
sub_037C:
    ADDI $1E                  ; 037C +С
    CALL store_a5_04CE        ; 037E ПВ
    RET                       ; 0380 ВВ

; Traced | reads $1A,$1B | writes $1A,$1B
sub_0381:
    ADD.H A2                  ; 0381 +СА
    ADDI $3C                  ; 0382 +С
    CALL lookup_0662          ; 0384 ПВ
    ADD.H A2                  ; 0386 +СА
    ST.L A3                   ; 0387 ↑МА
    ADD.L A2                  ; 0388 +МА
    ST A2                     ; 0389 ↑А
    ADD.L A3                  ; 038A +МА
    XORI $08                  ; 038B ДС
    BNW1 branch_0393          ; 038D УП0
    ADD A2                    ; 038F +А
    ADDI $10                  ; 0390 +С
    ST A2                     ; 0392 ↑А

branch_0393:
    ADD.L A3                  ; 0393 +МА
    ADDI $07                  ; 0394 +С
    BNW1 branch_039D          ; 0396 УП0
    ADD.L A3                  ; 0398 +МА
    ADDI $52                  ; 0399 +С
    CALL lookup_0662          ; 039B ПВ

branch_039D:
    CALL call_1321_1C73       ; 039D ПВ
    RET                       ; 039F ВВ

; Traced | reads 4109 addresses | writes $19,$24,$25,$2E
sub_03A0:
    ADD B2                    ; 03A0 +В
    PAGE                      ; 03A1 УСМ
    ADD [A0]                  ; 03A2 +(А)
    ST A1                     ; 03A3 ↑А

loop_03A4:
    ADD B3                    ; 03A4 +В
    PAGE                      ; 03A5 УСМ
    ADD [A2]                  ; 03A6 +(А)
    ST B4                     ; 03A7 ↑В

loop_03A8:
    ADD B4                    ; 03A8 +В
    SUB A1                    ; 03A9 −А
    BW2 branch_03AF           ; 03AA УП2
    ST A1                     ; 03AC ↑А
    ADDK.ST 1                 ; 03AD +К↑
    RET                       ; 03AE ВВ

branch_03AF:
    ADD A1                    ; 03AF +А
    SUB B4                    ; 03B0 −В
    SUBK 1                    ; 03B1 −К
    BW2 loop_03DB             ; 03B2 УП2
    ADD BE                    ; 03B4 +В
    SUBK.ST 1                 ; 03B5 −К↑
    ADD B5                    ; 03B6 +В
    SUBK.ST 1                 ; 03B7 −К↑

; Traced | reads 3083 addresses | writes $19,$24,$25,$2E
sub_03B8:
    SUB BE                    ; 03B8 −В
    BW2 branch_03C2           ; 03B9 УП2
    SUB B5                    ; 03BB −В
    BW2 branch_03CE           ; 03BC УП2
    CALL sub_04ED             ; 03BE ПВ
    JMP sub_03A0              ; 03C0 БП

branch_03C2:
    SUB B5                    ; 03C2 −В
    BW2 branch_03DD           ; 03C3 УП2
    CALL sub_04F3             ; 03C5 ПВ ?
    ADD BE                    ; 03C7 +В ?
    ADDK.ST 1                 ; 03C8 +К↑ ?
    ADDI $20                  ; 03C9 +С ?
    ST A1                     ; 03CB ↑А ?
    JMP loop_03A4             ; 03CC БП ?

branch_03CE:
    CALL sub_04ED             ; 03CE ПВ
    ADD B5                    ; 03D0 +В
    ADDK.ST 1                 ; 03D1 +К↑
    ADDI $20                  ; 03D2 +С
    ST B4                     ; 03D4 ↑В
    ADD B2                    ; 03D5 +В
    PAGE                      ; 03D6 УСМ
    ADD [A0]                  ; 03D7 +(А)
    ST A1                     ; 03D8 ↑А
    JMP loop_03A8             ; 03D9 БП

loop_03DB:
    ST A1                     ; 03DB ↑А
    RET                       ; 03DC ВВ

branch_03DD:
    ST A1                     ; 03DD ↑А
    ADDK 1                    ; 03DE +К
    ST.H A1                   ; 03DF ↑СА
    RET                       ; 03E0 ВВ

; Traced | reads 1446 addresses | writes 6007 addresses
sub_03E1:
    ADD B2                    ; 03E1 +В
    PAGE                      ; 03E2 УСМ
    ADD [A0]                  ; 03E3 +(А)
    ST A1                     ; 03E4 ↑А
    ADD B3                    ; 03E5 +В
    PAGE                      ; 03E6 УСМ
    ADD A1                    ; 03E7 +А
    ST [A2]                   ; 03E8 ↑(А)
    CALL sub_04ED             ; 03E9 ПВ
    ADD BE                    ; 03EB +В
    SUBK.ST 1                 ; 03EC −К↑

loop_03ED:
    ADD B5                    ; 03ED +В
    SUBK.ST 1                 ; 03EE −К↑
    SUB B5                    ; 03EF −В
    BW2 loop_03DB             ; 03F0 УП2
    SUB BE                    ; 03F2 −В
    BW2 branch_03F7           ; 03F3 УП2
    JMP sub_03E1              ; 03F5 БП

branch_03F7:
    ADD B3                    ; 03F7 +В
    PAGE                      ; 03F8 УСМ
    ADDI $20                  ; 03F9 +С
    ST [A2]                   ; 03FB ↑(А)
    CALL sub_04F3             ; 03FC ПВ
    JMP loop_03ED             ; 03FE БП

.org $0400
    .byte $00, $02, $04, $06, $08, $0A, $8C, $8F ; 0400 lookup
    .byte $92, $95, $98, $9B, $9E, $A1, $A4, $A7 ; 0408 lookup
    .byte $2A, $2E, $32, $36, $BA, $BF, $C4, $C9 ; 0410 lookup
    .byte $4E, $54, $5A, $60, $66, $EC, $73 ; 0418 lookup

; Traced
call_0914_041F:
    CALL previous_program_byte ; 041F ПВ

; Traced | reads $1D
sub_0421:
    ADD.H A5                  ; 0421 +СА
    ADDI $FA                  ; 0422 +С
    DISPATCH $04              ; 0424 ПК
    .byte lo(call_0767_0440), lo(sub_0431), lo(case_042F), lo(call_0767_042A) ; 0426 dispatch offsets

; Traced | reads $19,$24,$3E | writes $18,$24
call_0767_042A:
    CALL sub_0767             ; 042A ПВ
    ADD A1                    ; 042C +А
    JMP branch_0432           ; 042D БП

; Traced
case_042F:
    ADDI $10                  ; 042F +С

; Traced | reads $1D,$24,$3E | writes $18,$24
sub_0431:
    ADD.L A5                  ; 0431 +МА

branch_0432:
    ADDK 1                    ; 0432 +К
    ST B4                     ; 0433 ↑В
    BW2 branch_04FE           ; 0434 УП2
    ADD [$3E]                 ; 0436 +Я
    SUB B4                    ; 0438 −В
    ST A0                     ; 0439 ↑А
    BW2 branch_0442           ; 043A УП2
    CALL sub_13DE             ; 043C ПВ ?

; Traced
call_0914_043E:
    CALL previous_program_byte ; 043E ПВ

; Traced
call_0767_0440:
    CALL sub_0767             ; 0440 ПВ

branch_0442:
    RET                       ; 0442 ВВ

; Traced | reads $24 | writes $1D
lookup_0443:
    ADD B4                    ; 0443 +В
    TABLE                     ; 0444 ТАБ
    ST A5                     ; 0445 ↑А
    RET                       ; 0446 ВВ

; Traced | reads $24,$25 | writes $24,$25
sub_0447:
    ADD B4                    ; 0447 +В
    ADDK.ST 1                 ; 0448 +К↑
    JMP branch_04AF           ; 0449 БП

; Traced | reads $18,$1D,$25 | writes $18,$1D,$24,$25
sub_044B:
    ADDK 1                    ; 044B +К
    ST B5                     ; 044C ↑В
    ADD A5                    ; 044D +А
    ANDI $7F                  ; 044E ∧
    ST A0                     ; 0450 ↑А
    ADD.H A0                  ; 0451 +СА
    ANDI $0F                  ; 0452 ∧
    BW1 branch_046A           ; 0454 УП1
    ADD A0                    ; 0456 +А
    XORI $6A                  ; 0457 ДС
    BW1 branch_047D           ; 0459 УП1
    ADD A0                    ; 045B +А
    ADDI $A5                  ; 045C +С
    BW2 branch_04B7           ; 045E УП2
    ADD A0                    ; 0460 +А
    ADDI $B5                  ; 0461 +С
    BW2 branch_046A           ; 0463 УП2
    ADD A5                    ; 0465 +А
    ADDI $80                  ; 0466 +С
    BW2 branch_046D           ; 0468 УП2

branch_046A:
    ADD A0                    ; 046A +А
    JMP branch_0472           ; 046B БП

branch_046D:
    ADD A5                    ; 046D +А
    ADDI $DB                  ; 046E +С

loop_0470:
    ADDI $F1                  ; 0470 +С

branch_0472:
    ST B4                     ; 0472 ↑В
    CALL lookup_02DE          ; 0473 ПВ
    ADD A5                    ; 0475 +А
    ADDI $80                  ; 0476 +С
    BW2 branch_0480           ; 0478 УП2

loop_047A:
    ADD B5                    ; 047A +В
    SUBK.ST 1                 ; 047B −К↑
    RET                       ; 047C ВВ

branch_047D:
    ADD A0                    ; 047D +А
    JMP loop_0470             ; 047E БП

branch_0480:
    ADD A5                    ; 0480 +А
    ADDI $40                  ; 0481 +С
    BW2 loop_047A             ; 0483 УП2
    ADD.H A5                  ; 0485 +СА
    XORI $0B                  ; 0486 ДС
    BW1 branch_04B3           ; 0488 УП1
    ADD.H A5                  ; 048A +СА
    XORI $0A                  ; 048B ДС
    BW1 branch_0496           ; 048D УП1
    ADD.H A5                  ; 048F +СА
    XORI $09                  ; 0490 ДС
    BW1 branch_049C           ; 0492 УП1
    JMP branch_049E           ; 0494 БП

branch_0496:
    ADD A5                    ; 0496 +А
    ADDI $F8                  ; 0497 +С
    ST A5                     ; 0499 ↑А
    ADD B5                    ; 049A +В
    ADDK.ST 2                 ; 049B +К↑

branch_049C:
    ADD B5                    ; 049C +В
    ADDK.ST 2                 ; 049D +К↑

branch_049E:
    ADDI $80                  ; 049E +С
    ADD A5                    ; 04A0 +А

loop_04A1:
    ST B4                     ; 04A1 ↑В
    ADD B5                    ; 04A2 +В
    ADDK.ST 1                 ; 04A3 +К↑
    CALL lookup_0443          ; 04A4 ПВ
    ADD A5                    ; 04A6 +А
    ADDI $80                  ; 04A7 +С
    BW2 branch_04CA           ; 04A9 УП2

loop_04AB:
    ADD A5                    ; 04AB +А
    ANDI $7F                  ; 04AC ∧
    ST B4                     ; 04AE ↑В

branch_04AF:
    CALL lookup_0375          ; 04AF ПВ
    JMP loop_047A             ; 04B1 БП

branch_04B3:
    ADDI $1E                  ; 04B3 +С
    JMP loop_04A1             ; 04B5 БП

branch_04B7:
    ADD A5                    ; 04B7 +А ?
    ADDI $80                  ; 04B8 +С ?
    BW2 branch_04C6           ; 04BA УП2 ?
    ADDI $A6                  ; 04BC +С ?

loop_04BE:
    BANK                      ; 04BE УСП ?
    CALL sub_36EA             ; 04BF ПВ ?
    ST.L A3                   ; 04C1 ↑МА ?
    CALL call_1E40_080F       ; 04C2 ПВ ?
    CALL call_1ACA_05B3       ; 04C4 ПВ ?

branch_04C6:
    ADDI $35                  ; 04C6 +С ?
    JMP loop_04BE             ; 04C8 БП ?

branch_04CA:
    ADD B5                    ; 04CA +В
    ADDK.ST 1                 ; 04CB +К↑
    JMP loop_04AB             ; 04CC БП

; Traced | writes $1D
store_a5_04CE:
    ST A5                     ; 04CE ↑А
    CALL sub_044B             ; 04CF ПВ

; Traced | reads $19,$22,$25 | writes $31
sub_04D1:
    ADD B2                    ; 04D1 +В
    SUB A1                    ; 04D2 −А
    BW2 branch_04E9           ; 04D3 УП2
    BANK                      ; 04D5 УСП
    CALL sub_2BE6             ; 04D6 ПВ
    ADD B2                    ; 04D8 +В
    SUB A1                    ; 04D9 −А
    BW2 branch_04E9           ; 04DA УП2

loop_04DC:
    SUB B5                    ; 04DC −В
    BW2 branch_04EA           ; 04DD УП2
    CALL sub_0447             ; 04DF ПВ
    BANK                      ; 04E1 УСП
    CALL sub_2BE6             ; 04E2 ПВ
    ADD B2                    ; 04E4 +В
    SUB A1                    ; 04E5 −А
    SUBK 1                    ; 04E6 −К
    BW2 loop_04DC             ; 04E7 УП2

branch_04E9:
    ADDK 1                    ; 04E9 +К ?

branch_04EA:
    ST [$31]                  ; 04EA ↑Я
    RET                       ; 04EC ВВ

; Traced | reads $18,$22 | writes $18,$22
sub_04ED:
    ADD A0                    ; 04ED +А
    SUBK.ST 1                 ; 04EE −К↑
    BW2 sub_04F3              ; 04EF УП2
    ADD B2                    ; 04F1 +В
    SUBK.ST 1                 ; 04F2 −К↑

; Traced | reads $1A,$23 | writes $1A,$23
sub_04F3:
    ADD A2                    ; 04F3 +А
    SUBK.ST 1                 ; 04F4 −К↑
    BW2 branch_04F9           ; 04F5 УП2
    ADD B3                    ; 04F7 +В
    SUBK.ST 1                 ; 04F8 −К↑

branch_04F9:
    RET                       ; 04F9 ВВ

; Traced
call_122F_04FA:
    CALL sub_122F             ; 04FA ПВ
    CALL sub_12F5             ; 04FC ПВ

branch_04FE:
    CALL sub_13DE             ; 04FE ПВ ?

.org $0500
    .byte $4F, $FB, $E9, $E2, $4B, $41, $20 ; 0500 lookup
    .byte $48, $45, $20, $42, $F9, $F0, $4F, $EC ; 0507 unclassified
    .byte $48, $45, $48       ; 050F unclassified
    .byte $43, $42, $4F, $E2, $4F, $E4, $48, $41 ; 0512 lookup
    .byte $F1, $20, $F0, $41, $4D, $F1, $54, $F8 ; 051A lookup
    .byte $3D, $4F, $43, $54, $41, $48, $4F, $42 ; 0522 lookup

; Traced
sub_052A:
    ADDI $06                  ; 052A +С
    ADDK 3                    ; 052C +К
    ADDK 1                    ; 052D +К

; Traced | writes $1C
sub_052E:
    ADDI $07                  ; 052E +С
    ST A4                     ; 0530 ↑А
    RET                       ; 0531 ВВ

; Traced
sub_0532:
    ADDI $11                  ; 0532 +С

; Traced
sub_0534:
    ADDI $08                  ; 0534 +С
    ADDK 3                    ; 0536 +К
    ADDI $07                  ; 0537 +С

; Traced | writes $24
store_b4_0539:
    ST B4                     ; 0539 ↑В
    RET                       ; 053A ВВ

; Traced | reads $45 | writes $24
sub_053B:
    ADD [$45]                 ; 053B +Я
    SUBK 1                    ; 053D −К
    ST B4                     ; 053E ↑В
    RET                       ; 053F ВВ

; Traced | reads $19 | writes $19
call_076E_0540:
    CALL sub_076E             ; 0540 ПВ
    ADD A1                    ; 0542 +А
    ADDI $F5                  ; 0543 +С
    ST A1                     ; 0545 ↑А
    RET                       ; 0546 ВВ

; Traced | reads $24 | writes $1D
lookup_0547:
    ADD B4                    ; 0547 +В
    TABLE                     ; 0548 ТАБ
    ST A5                     ; 0549 ↑А
    RET                       ; 054A ВВ

; Traced
sub_054B:
    ADDK 1                    ; 054B +К

; Traced | reads $1C,$24 | writes $1C,$1F,$24
store_a7_054C:
    ST A7                     ; 054C ↑А

loop_054D:
    CALL lookup_0547          ; 054D ПВ
    CALL sub_0E03             ; 054F ПВ
    ADD A4                    ; 0551 +А
    SUBK.ST 1                 ; 0552 −К↑
    SUB A4                    ; 0553 −А
    BW2 branch_055A           ; 0554 УП2
    ADD B4                    ; 0556 +В
    ADDK.ST 1                 ; 0557 +К↑
    JMP loop_054D             ; 0558 БП

branch_055A:
    RET                       ; 055A ВВ

; Traced | reads 307 addresses | writes 5 addresses
sub_055B:
    SUBK 1                    ; 055B −К
    SUB.L A5                  ; 055C −МА
    SUB.L A5                  ; 055D −МА
    ADD [$4B]                 ; 055E +Я
    ST A0                     ; 0560 ↑А
    BW2 branch_0564           ; 0561 УП2
    SUBK 1                    ; 0563 −К

branch_0564:
    ADD [$4C]                 ; 0564 +Я
    ST A2                     ; 0566 ↑А
    ADD A2                    ; 0567 +А
    PAGE                      ; 0568 УСМ
    SUB [A0]                  ; 0569 −(А)
    BW2 branch_0579           ; 056A УП2
    ADD [A0]                  ; 056C +(А)
    ST BD                     ; 056D ↑В
    ADD A0                    ; 056E +А
    SUBK.ST 1                 ; 056F −К↑
    BW2 branch_0575           ; 0570 УП2
    SUBK 1                    ; 0572 −К ?
    ADD A2                    ; 0573 +А ?
    PAGE                      ; 0574 УСМ ?

branch_0575:
    ADD [A0]                  ; 0575 +(А)
    ST A7                     ; 0576 ↑А
    JMP branch_057A           ; 0577 БП

branch_0579:
    ADDK 1                    ; 0579 +К

branch_057A:
    ST [$39]                  ; 057A ↑Я
    RET                       ; 057C ВВ

; Traced | reads 5 addresses | writes $2F
call_1E93_057D:
    CALL store_a7_1E93        ; 057D ПВ

loop_057F:
    CALL increment_line_number ; 057F ПВ
    CALL save_program_position ; 0581 ПВ
    ADD [$51]                 ; 0583 +Я
    ST BF                     ; 0585 ↑В
    ADD [position_page]       ; 0586 +Я
    SUB BF                    ; 0588 −В
    SUBK 1                    ; 0589 −К
    BW2 loop_057F             ; 058A УП2
    ADD [$48]                 ; 058C +Я
    ST BF                     ; 058E ↑В
    ADD [position_low]        ; 058F +Я
    SUB BF                    ; 0591 −В
    SUBK 1                    ; 0592 −К
    BW2 loop_057F             ; 0593 УП2
    CALL call_17D5_0760       ; 0595 ПВ
    RET                       ; 0597 ВВ

; Traced | reads $2F | writes $1B
call_0CF6_0598:
    CALL sub_0CF6             ; 0598 ПВ
    ADD BF                    ; 059A +В
    SUBK 1                    ; 059B −К
    BW2 branch_05A6           ; 059C УП2
    CALL previous_program_byte ; 059E ПВ ?
    ADD A5                    ; 05A0 +А ?
    XORI $12                  ; 05A1 ДС ?
    BNW1 branch_05B8          ; 05A3 УП0 ?
    ADDK 2                    ; 05A5 +К ?

branch_05A6:
    ST.H A3                   ; 05A6 ↑СА
    CALL sub_1E90             ; 05A7 ПВ
    CALL sub_1400             ; 05A9 ПВ
    CALL store_a0_0666        ; 05AB ПВ
    CALL sub_0D84             ; 05AD ПВ
    CALL store_a7_1E93        ; 05AF ПВ
    CALL store_ef_0085        ; 05B1 ПВ

; Static candidate
call_1ACA_05B3:
    CALL sub_1ACA             ; 05B3 ПВ ?
    CALL sub_05C5             ; 05B5 ПВ ?
    PAGE                      ; 05B7 УСМ ?

branch_05B8:
    CALL previous_program_byte ; 05B8 ПВ ?
    SUBK 1                    ; 05BA −К ?
    ST.L A3                   ; 05BB ↑МА ?
    ADD A5                    ; 05BC +А ?
    ST [$10]                  ; 05BD ↑Я ?
    CALL sub_0CF6             ; 05BF ПВ ?
    SUB BF                    ; 05C1 −В ?
    BNW1 sub_05C5             ; 05C2 УП0 ?
    ADDK 2                    ; 05C4 +К ?

; Static candidate
sub_05C5:
    ST.H A3                   ; 05C5 ↑СА ?
    CALL sub_1E90             ; 05C6 ПВ ?
    CALL sub_1400             ; 05C8 ПВ ?
    ADD [$10]                 ; 05CA +Я ?
    ST A5                     ; 05CC ↑А ?
    PAGE                      ; 05CD УСМ ?
    PAGE                      ; 05CE УСМ ?
    PAGE                      ; 05CF УСМ ?
    CALL sub_1132             ; 05D0 ПВ ?
    ADD [$39]                 ; 05D2 +Я ?
    SUBK 1                    ; 05D4 −К ?
    BNW1 branch_05FD          ; 05D5 УП0 ?
    CALL sub_091A             ; 05D7 ПВ ?
    ADD A5                    ; 05D9 +А ?
    ST [$EF]                  ; 05DA ↑Я ?
    CALL previous_program_byte ; 05DC ПВ ?
    ADD A5                    ; 05DE +А ?
    ST [$51]                  ; 05DF ↑Я ?
    CALL previous_program_byte ; 05E1 ПВ ?
    ADD A5                    ; 05E3 +А ?
    ST [$48]                  ; 05E4 ↑Я ?
    ADDI $EF                  ; 05E6 +С ?
    ST [$4A]                  ; 05E8 ↑Я ?
    ADD A7                    ; 05EA +А ?
    ST [$4B]                  ; 05EB ↑Я ?
    ADD BD                    ; 05ED +В ?
    ST [$4C]                  ; 05EE ↑Я ?
    ADD A5                    ; 05F0 +А ?
    ST A7                     ; 05F1 ↑А ?
    ADD [$51]                 ; 05F2 +Я ?
    ST BD                     ; 05F4 ↑В ?

; Traced | writes $4A
sub_05F5:
    ADDI $EF                  ; 05F5 +С
    ST [$4A]                  ; 05F7 ↑Я
    CALL sub_180D             ; 05F9 ПВ
    PAGE                      ; 05FB УСМ ?
    PAGE                      ; 05FC УСМ ?

branch_05FD:
    CALL sub_13E4             ; 05FD ПВ ?
    .byte $00                 ; 05FF unclassified

.org $0600
    .byte $B9, $B9            ; 0600 unclassified
    .byte $B9                 ; 0602 lookup
    .byte $B8, $B8, $B8       ; 0603 unclassified
    .byte $BB, $AD, $AD, $C2  ; 0606 lookup
    .byte $3B, $3B            ; 060A unclassified
    .byte $0C                 ; 060C lookup
    .byte $0B, $0E, $0D, $B0, $9A ; 060D unclassified
    .byte $C6                 ; 0612 lookup
    .byte $21                 ; 0613 unclassified
    .byte $0C, $0B            ; 0614 lookup
    .byte $0E                 ; 0616 unclassified
    .byte $1F, $AA, $9B       ; 0617 lookup
    .byte $9D, $9E            ; 061A unclassified
    .byte $2B, $2A            ; 061C lookup
    .byte $0F                 ; 061E unclassified
    .byte $92, $00, $01, $02, $03, $04, $05, $06 ; 061F lookup
    .byte $07, $08, $09, $0A  ; 0627 lookup
    .byte $30, $3B, $31, $31  ; 062B unclassified
    .byte $43, $AA            ; 062F lookup
    .byte $27                 ; 0631 unclassified
    .byte $B6                 ; 0632 lookup
    .byte $C4, $A9, $26, $AB, $29, $23, $24, $25 ; 0633 unclassified
    .byte $28                 ; 063B lookup
    .byte $A6, $A7, $A8, $22, $B7 ; 063C unclassified
    .byte $44, $45, $3A, $3A, $3A, $BB, $21, $0C ; 0641 lookup
    .byte $0B, $0E, $1F, $3A, $3B ; 0649 unclassified
    .byte $44                 ; 064E lookup
    .byte $3A, $3B, $44       ; 064F unclassified
    .byte $3B, $0E, $2A, $2A  ; 0652 lookup
    .byte $44, $3B, $43       ; 0656 unclassified
    .byte $3A, $02, $45, $44, $3A, $3A ; 0659 lookup
    .byte $3A, $3A, $3A       ; 065F unclassified

; Traced
lookup_0662:
    TABLE                     ; 0662 ТАБ
    CALL store_a5_04CE        ; 0663 ПВ
    RET                       ; 0665 ВВ

; Traced | reads $29,$3B | writes $18,$19,$1A,$2F
store_a0_0666:
    ST A0                     ; 0666 ↑А
    ADDK 2                    ; 0667 +К
    ST BF                     ; 0668 ↑В
    ADD [$3B]                 ; 0669 +Я
    ST A2                     ; 066B ↑А
    ADD B9                    ; 066C +В
    ST A1                     ; 066D ↑А
    ADDI $20                  ; 066E +С

; Traced | writes $1D
store_a5_0670:
    ST A5                     ; 0670 ↑А
    CALL sub_0AE9             ; 0671 ПВ
    RET                       ; 0673 ВВ

; Traced | reads $1E,$2E | writes $2E
sub_0674:
    BW2 branch_067F           ; 0674 УП2
    ADD BE                    ; 0676 +В
    SUBK.ST 2                 ; 0677 −К↑
    ADD A6                    ; 0678 +А
    SUBK 1                    ; 0679 −К
    SUB BE                    ; 067A −В
    BW2 branch_068B           ; 067B УП2

loop_067D:
    CALL sub_13CF             ; 067D ПВ ?

branch_067F:
    ADD BE                    ; 067F +В
    SUBK 2                    ; 0680 −К
    BW2 loop_067D             ; 0681 УП2
    SUB A6                    ; 0683 −А
    BW2 branch_068B           ; 0684 УП2
    SUB BE                    ; 0686 −В ?
    BW2 branch_068B           ; 0687 УП2 ?
    CALL sub_13CF             ; 0689 ПВ ?

branch_068B:
    RET                       ; 068B ВВ

; Traced | reads $7E | writes $18 | devices $01,$05
device_io_068C:
    ADD [$7E]                 ; 068C +Я
    XCHG                      ; 068E Обмен
    ST A0                     ; 068F ↑А
    CALL device_io_06BC       ; 0690 ПВ
    ADDK 2                    ; 0692 +К
    IO                        ; 0693 Вызов
    ST A0                     ; 0694 ↑А
    ADDI $0D                  ; 0695 +С
    IO                        ; 0697 Вызов
    ST A0                     ; 0698 ↑А
    RET                       ; 0699 ВВ

; Traced | reads $1B
call_0D2F_069A:
    CALL sub_0D2F             ; 069A ПВ
    ADD.H A3                  ; 069C +СА
    XORI $01                  ; 069D ДС
    BW1 branch_06A2           ; 069F УП1
    RET                       ; 06A1 ВВ

branch_06A2:
    CALL sub_01CC             ; 06A2 ПВ

; Traced | reads $1B | writes $26,$2A,$5F
store_ba_06A4:
    ST BA                     ; 06A4 ↑В
    ST B6                     ; 06A5 ↑В
    ADD.H A3                  ; 06A6 +СА
    ST [$5F]                  ; 06A7 ↑Я
    RET                       ; 06A9 ВВ

; Static candidate
sub_06AA:
    ADD [$5F]                 ; 06AA +Я ?
    ST.H A3                   ; 06AC ↑СА ?
    RET                       ; 06AD ВВ ?
    .byte $24, $47, $72, $2E, $B5, $13, $DD, $24 ; 06AE unclassified
    .byte $47, $3B            ; 06B6 unclassified

; Traced | writes $82
store_82_06B8:
    ST [$82]                  ; 06B8 ↑Я
    CALL call_1E90_01C1       ; 06BA ПВ

; Traced | writes $18 | devices $01,$05
device_io_06BC:
    IO                        ; 06BC Вызов
    ST A0                     ; 06BD ↑А
    BNW1 branch_06C1          ; 06BE УП0
    RET                       ; 06C0 ВВ

branch_06C1:
    CALL sub_13C8             ; 06C1 ПВ ?
    PAGE                      ; 06C3 УСМ ?
    ADD.H [A5]                ; 06C4 +С(А) ?
    RET                       ; 06C5 ВВ ?

; Static candidate
sub_06C6:
    ADD A7                    ; 06C6 +А ?
    ST B2                     ; 06C7 ↑В ?
    CALL sub_1ACA             ; 06C8 ПВ ?
    RET                       ; 06CA ВВ ?

; Static candidate
call_0FE0_06CB:
    CALL increment_line_number ; 06CB ПВ ?
    ADDK 1                    ; 06CD +К ?
    ST.H A3                   ; 06CE ↑СА ?
    CALL sub_13E4             ; 06CF ПВ ?

; Traced | reads $1B,$2F,$3A | writes $2F
call_0CF6_06D1:
    CALL sub_0CF6             ; 06D1 ПВ
    SUB BF                    ; 06D3 −В
    BNW1 branch_06D7          ; 06D4 УП0
    SUBK 1                    ; 06D6 −К ?

branch_06D7:
    ST BF                     ; 06D7 ↑В
    CALL sub_1E90             ; 06D8 ПВ

loop_06DA:
    CALL sub_1395             ; 06DA ПВ
    ADD [$3A]                 ; 06DC +Я
    XORI $00                  ; 06DE ДС
    BNW1 call_0FE0_06CB       ; 06E0 УП0
    CALL increment_line_number ; 06E2 ПВ
    CALL save_program_position ; 06E4 ПВ
    ADD BF                    ; 06E6 +В
    ADDK 1                    ; 06E7 +К
    BW1 branch_06EC           ; 06E8 УП1
    CALL call_17D5_0760       ; 06EA ПВ

branch_06EC:
    CALL sub_0D9B             ; 06EC ПВ
    SUB.L A3                  ; 06EE −МА
    BW1 loop_06DA             ; 06EF УП1
    ADD BF                    ; 06F1 +В
    ADDK 1                    ; 06F2 +К
    BW1 branch_06FB           ; 06F3 УП1
    CALL increment_line_number ; 06F5 ПВ
    CALL sub_07CC             ; 06F7 ПВ
    CALL sub_01CC             ; 06F9 ПВ

branch_06FB:
    CALL sub_01D3             ; 06FB ПВ ?
    PAGE                      ; 06FD УСМ ?
    PAGE                      ; 06FE УСМ ?
    .byte $00                 ; 06FF unclassified

.org $0700
    .byte $00                 ; 0700 lookup
    .byte $01, $02            ; 0701 unclassified
    .byte $03, $04            ; 0703 lookup
    .byte $05, $06, $07, $08, $09, $3A, $39, $43 ; 0705 unclassified
    .byte $BF, $30, $B7       ; 070D unclassified

; Traced
sub_0710:
    ADDK 1                    ; 0710 +К
    ADDK 1                    ; 0711 +К

; Traced
sub_0712:
    ADDK 1                    ; 0712 +К

; Traced
sub_0713:
    ADDK 1                    ; 0713 +К

; Traced | reads $2E,$32,$82,$84 | writes 5 addresses
sub_0714:
    ADDK 1                    ; 0714 +К
    ST BE                     ; 0715 ↑В
    ST BF                     ; 0716 ↑В
    CALL sub_02C7             ; 0717 ПВ
    ADD [$82]                 ; 0719 +Я
    SUB BE                    ; 071B −В
    SUBK 1                    ; 071C −К
    BW2 branch_0725           ; 071D УП2
    ADD [$84]                 ; 071F +Я
    ST A5                     ; 0721 ↑А
    ST B4                     ; 0722 ↑В
    CALL store_66_1ECB        ; 0723 ПВ

branch_0725:
    CALL sub_053B             ; 0725 ПВ
    ADDI $0A                  ; 0727 +С
    ST B5                     ; 0729 ↑В
    CALL sub_0818             ; 072A ПВ
    CALL sub_052E             ; 072C ПВ
    CALL sub_0A0A             ; 072E ПВ
    CALL store_b4_0539        ; 0730 ПВ
    CALL store_a7_054C        ; 0732 ПВ
    CALL store_a0_1A50        ; 0734 ПВ
    CALL sub_1E00             ; 0736 ПВ
    CALL sub_1278             ; 0738 ПВ
    ADD [$32]                 ; 073A +Я
    ADDI $FA                  ; 073C +С
    BW2 branch_07FE           ; 073E УП2
    RET                       ; 0740 ВВ

; Traced | reads $19,$22,$32 | writes $22,$2E,$32,$78
sub_0741:
    ADD B2                    ; 0741 +В
    ST [$32]                  ; 0742 ↑Я
    CALL sub_076E             ; 0744 ПВ
    CALL sub_053B             ; 0746 ПВ
    ADDK 1                    ; 0748 +К
    ST BE                     ; 0749 ↑В
    SUBK 1                    ; 074A −К
    ST [$78]                  ; 074B ↑Я
    ADDI $3D                  ; 074D +С
    BANK                      ; 074F УСП
    CALL store_a5_2FA2        ; 0750 ПВ
    ADD [$32]                 ; 0752 +Я
    ST B2                     ; 0754 ↑В
    BANK                      ; 0755 УСП
    CALL sub_2CCA             ; 0756 ПВ
    BANK                      ; 0758 УСП
    CALL call_2BFC_2DDE       ; 0759 ПВ
    ADD A1                    ; 075B +А
    ST B2                     ; 075C ↑В
    CALL call_17E3_0762       ; 075D ПВ
    RET                       ; 075F ВВ

; Traced
call_17D5_0760:
    CALL call_076E_17D5       ; 0760 ПВ

; Traced
call_17E3_0762:
    CALL call_053B_17E3       ; 0762 ПВ
    CALL sub_1278             ; 0764 ПВ
    RET                       ; 0766 ВВ

; Traced | reads 18 addresses | writes $19,$1A
sub_0767:
    SUBK 1                    ; 0767 −К
    SUB.L A5                  ; 0768 −МА
    ST A2                     ; 0769 ↑А
    PAGE                      ; 076A УСМ
    ADD [A2]                  ; 076B +(А)
    ST A1                     ; 076C ↑А
    RET                       ; 076D ВВ

; Traced | reads $19,$1C | writes 259 addresses
sub_076E:
    SUBK 1                    ; 076E −К
    ST A4                     ; 076F ↑А
    ADDK 1                    ; 0770 +К
    PAGE                      ; 0771 УСМ
    ST A1                     ; 0772 ↑А

loop_0773:
    ADDI $20                  ; 0773 +С
    ST [A1]                   ; 0775 ↑(А)
    ADD A1                    ; 0776 +А
    SUB A4                    ; 0777 −А
    BW2 branch_077E           ; 0778 УП2
    ADD A1                    ; 077A +А
    ADDK.ST 1                 ; 077B +К↑
    JMP loop_0773             ; 077C БП

branch_077E:
    ADD A1                    ; 077E +А
    ST B2                     ; 077F ↑В
    RET                       ; 0780 ВВ

; Traced | reads $19,$20,$22 | writes $20,$21
sub_0781:
    ADD A1                    ; 0781 +А
    SUB B2                    ; 0782 −В
    ST B0                     ; 0783 ↑В
    ADD B0                    ; 0784 +В
    ST B1                     ; 0785 ↑В
    RET                       ; 0786 ВВ

; Traced | reads $1A,$1D | writes $1A
call_0914_0787:
    CALL previous_program_byte ; 0787 ПВ
    ADD.L A5                  ; 0789 +МА
    ST.L A2                   ; 078A ↑МА
    ADD.H A5                  ; 078B +СА
    TABLE                     ; 078C ТАБ
    CALL store_a5_04CE        ; 078D ПВ
    ADD.L A2                  ; 078F +МА
    TABLE                     ; 0790 ТАБ
    CALL store_a5_04CE        ; 0791 ПВ
    RET                       ; 0793 ВВ

; Traced | reads $19,$1A | writes $19,$1A,$29,$3B
sub_0794:
    BANK                      ; 0794 УСП
    CALL copy_tail            ; 0795 ПВ
    ADDK 2                    ; 0797 +К
    ST A2                     ; 0798 ↑А
    ST A1                     ; 0799 ↑А
    CALL sub_0144             ; 079A ПВ
    JMP branch_07A1           ; 079C БП
    .byte $3F, $3F, $3F       ; 079E unclassified

branch_07A1:
    CALL sub_0BA3             ; 07A1 ПВ
    ADD A1                    ; 07A3 +А
    ST B9                     ; 07A4 ↑В
    ADD A2                    ; 07A5 +А
    ST [$3B]                  ; 07A6 ↑Я
    CALL store_a0_0666        ; 07A8 ПВ

; Traced | reads 6 addresses | writes 10 addresses
sub_07AA:
    BANK                      ; 07AA УСП
    CALL copy_tail            ; 07AB ПВ
    ADD B9                    ; 07AD +В
    ST A1                     ; 07AE ↑А
    ADD [$3B]                 ; 07AF +Я
    ST A2                     ; 07B1 ↑А
    ADD [$3E]                 ; 07B2 +Я
    ST B5                     ; 07B4 ↑В
    ORI $07                   ; 07B5 ∨
    SUB B1                    ; 07B7 −В
    ST A0                     ; 07B8 ↑А
    CALL sub_0BA3             ; 07B9 ПВ
    ADD A1                    ; 07BB +А
    ST [$5B]                  ; 07BC ↑Я
    ADD A2                    ; 07BE +А
    ST [$5C]                  ; 07BF ↑Я
    ADD A1                    ; 07C1 +А
    ST B6                     ; 07C2 ↑В
    ADD A2                    ; 07C3 +А
    ST B0                     ; 07C4 ↑В
    ADD A1                    ; 07C5 +А
    ST B7                     ; 07C6 ↑В
    ADD A2                    ; 07C7 +А
    ST BB                     ; 07C8 ↑В
    CALL sub_0D84             ; 07C9 ПВ
    RET                       ; 07CB ВВ

; Traced | reads 3569 addresses | writes 4147 addresses
sub_07CC:
    ADD B6                    ; 07CC +В
    ST A0                     ; 07CD ↑А
    ADD BC                    ; 07CE +В
    ST A4                     ; 07CF ↑А

loop_07D0:
    ADD [$38]                 ; 07D0 +Я
    SUB BA                    ; 07D2 −В
    SUBK 1                    ; 07D3 −К
    BW2 branch_07E6           ; 07D4 УП2
    ADD [$37]                 ; 07D6 +Я
    SUB A4                    ; 07D8 −А
    SUBK 1                    ; 07D9 −К
    BW2 branch_07E6           ; 07DA УП2
    PAGE                      ; 07DC УСМ
    ADD A0                    ; 07DD +А
    ST B7                     ; 07DE ↑В
    ADD B0                    ; 07DF +В
    ST BB                     ; 07E0 ↑В
    ADD A0                    ; 07E1 +А
    ST B6                     ; 07E2 ↑В
    ADD A4                    ; 07E3 +А
    ST BC                     ; 07E4 ↑В
    RET                       ; 07E5 ВВ

branch_07E6:
    ADD BA                    ; 07E6 +В
    PAGE                      ; 07E7 УСМ
    ADD [A4]                  ; 07E8 +(А)
    ST A2                     ; 07E9 ↑А
    ADD B0                    ; 07EA +В
    PAGE                      ; 07EB УСМ
    ADD A2                    ; 07EC +А
    ST [A0]                   ; 07ED ↑(А)
    ADD A0                    ; 07EE +А
    ADDK.ST 1                 ; 07EF +К↑
    BW2 branch_07F3           ; 07F0 УП2
    SUBK 1                    ; 07F2 −К

branch_07F3:
    ADD B0                    ; 07F3 +В
    ADDK.ST 1                 ; 07F4 +К↑
    ADD A4                    ; 07F5 +А
    ADDK.ST 1                 ; 07F6 +К↑
    BW2 branch_07FA           ; 07F7 УП2
    SUBK 1                    ; 07F9 −К

branch_07FA:
    ADD BA                    ; 07FA +В
    ADDK.ST 1                 ; 07FB +К↑
    JMP loop_07D0             ; 07FC БП

branch_07FE:
    CALL sub_13EE             ; 07FE ПВ

.org $0800

; Traced
call_1E3F_0800:
    CALL sub_1E3F             ; 0800 ПВ
    JMP branch_0806           ; 0802 БП

; Traced
call_1E3E_0804:
    CALL sub_1E3E             ; 0804 ПВ

branch_0806:
    CALL sub_1E46             ; 0806 ПВ
    RET                       ; 0808 ВВ

; Traced | reads $24 | writes $24
sub_0809:
    SUB B4                    ; 0809 −В
    BW2 call_1E40_080F        ; 080A УП2

loop_080C:
    ADD B4                    ; 080C +В
    SUBK.ST 1                 ; 080D −К↑
    RET                       ; 080E ВВ

; Traced | reads $24,$45 | writes $24
call_1E40_080F:
    CALL sub_1E40             ; 080F ПВ
    CALL sub_1E42             ; 0811 ПВ
    ADD [$45]                 ; 0813 +Я
    ST B4                     ; 0815 ↑В
    JMP loop_080C             ; 0816 БП

; Traced | reads $25 | writes $25
sub_0818:
    SUB B5                    ; 0818 −В
    BW2 branch_0823           ; 0819 УП2
    ADD B5                    ; 081B +В
    SUBK.ST 1                 ; 081C −К↑
    CALL sub_1E43             ; 081D ПВ
    CALL sub_0809             ; 081F ПВ
    JMP sub_0818              ; 0821 БП

branch_0823:
    RET                       ; 0823 ВВ

; Traced | reads $1A,$1D | writes $1A,$1B
sub_0824:
    ADD A5                    ; 0824 +А
    ST A2                     ; 0825 ↑А
    ADD.H A5                  ; 0826 +СА
    ANDI $0C                  ; 0827 ∧
    BW1 branch_0832           ; 0829 УП1
    SUB.H A5                  ; 082B −СА
    ADDK 4                    ; 082C +К
    BW1 branch_08EA           ; 082D УП1
    CALL sub_0381             ; 082F ПВ

loop_0831:
    RET                       ; 0831 ВВ

branch_0832:
    ADD A5                    ; 0832 +А
    CALL lookup_0662          ; 0833 ПВ
    ADD.H A2                  ; 0835 +СА
    DISPATCH $08              ; 0836 ПК
    .byte lo(case_083C), lo(case_0841), lo(case_0858), lo(case_0891) ; 0838 dispatch offsets

; Traced
case_083C:
    ADDI $2A                  ; 083C +С
    CALL store_a5_04CE        ; 083E ПВ
    RET                       ; 0840 ВВ

; Traced | reads $1A,$1D | writes $1A
case_0841:
    ADD.L A2                  ; 0841 +МА
    ADDK 1                    ; 0842 +К
    BNW1 loop_0831            ; 0843 УП0
    CALL call_0914_1E50       ; 0845 ПВ
    SUB A5                    ; 0847 −А
    BW2 branch_0853           ; 0848 УП2

loop_084A:
    CALL previous_program_byte ; 084A ПВ
    PAGE                      ; 084C УСМ
    CALL sub_04D1             ; 084D ПВ
    ADD A2                    ; 084F +А
    SUBK.ST 1                 ; 0850 −К↑
    BW2 loop_084A             ; 0851 УП2

branch_0853:
    ADDI $92                  ; 0853 +С
    CALL store_a5_04CE        ; 0855 ПВ
    RET                       ; 0857 ВВ

; Traced | reads $1A
case_0858:
    ADD.L A2                  ; 0858 +МА
    ADDI $06                  ; 0859 +С
    BNW1 loop_0831            ; 085B УП0
    ADD.L A2                  ; 085D +МА
    ADDI $F6                  ; 085E +С
    DISPATCH $08              ; 0860 ПК
    .byte lo(call_0914_0868)  ; 0862 dispatch offsets
    .byte $31, $7D, $89, $80  ; 0863 unclassified
    .byte lo(call_0D50_088E)  ; 0867 dispatch offsets

; Traced | reads $1D | writes $1A
call_0914_0868:
    CALL previous_program_byte ; 0868 ПВ
    ADD A5                    ; 086A +А
    ST A2                     ; 086B ↑А
    ADD.H A5                  ; 086C +СА
    XORI $06                  ; 086D ДС
    BW1 branch_0874           ; 086F УП1
    CALL next_program_position ; 0871 ПВ
    RET                       ; 0873 ВВ

branch_0874:
    ADD A1                    ; 0874 +А ?
    ADDK.ST 1                 ; 0875 +К↑ ?
    ADDI $43                  ; 0876 +С ?
    CALL store_a5_04CE        ; 0878 ПВ ?
    CALL sub_0381             ; 087A ПВ ?
    RET                       ; 087C ВВ ?
    .byte $0D, $6A, $3B       ; 087D unclassified

loop_0880:
    ADD A2                    ; 0880 +А
    ADDI $2A                  ; 0881 +С
    CALL lookup_0662          ; 0883 ПВ
    ADD.H A2                  ; 0885 +СА
    SUBK 3                    ; 0886 −К
    BW1 loop_0831             ; 0887 УП1

; Traced
sub_0889:
    ADDI $A1                  ; 0889 +С
    CALL store_a5_04CE        ; 088B ПВ
    RET                       ; 088D ВВ

; Traced
call_0D50_088E:
    CALL sub_0D50             ; 088E ПВ
    RET                       ; 0890 ВВ

; Traced | reads $1A,$1D,$33 | writes $33
case_0891:
    SUB.L A2                  ; 0891 −МА
    BW1 loop_0880             ; 0892 УП1
    ADD.L A2                  ; 0894 +МА
    XORI $02                  ; 0895 ДС
    BW1 branch_08D7           ; 0897 УП1
    ADD.L A2                  ; 0899 +МА
    XORI $03                  ; 089A ДС
    BNW1 loop_0831            ; 089C УП0
    CALL previous_program_byte ; 089E ПВ ?
    ADD A5                    ; 08A0 +А ?
    ST [$34]                  ; 08A1 ↑Я ?
    ADDI $43                  ; 08A3 +С ?
    CALL store_a5_04CE        ; 08A5 ПВ ?
    ADDI $2F                  ; 08A7 +С ?
    ST A2                     ; 08A9 ↑А ?
    CALL sub_0D50             ; 08AA ПВ ?
    CALL sub_037C             ; 08AC ПВ ?
    ADD [$34]                 ; 08AE +Я ?
    ST A2                     ; 08B0 ↑А ?
    ADD.L A2                  ; 08B1 +МА ?
    ST [$34]                  ; 08B2 ↑Я ?
    SUB.H A2                  ; 08B4 −СА ?
    BW1 branch_08BF           ; 08B5 УП1 ?
    CALL previous_program_byte ; 08B7 ПВ ?
    ADD A5                    ; 08B9 +А ?
    ST A2                     ; 08BA ↑А ?
    CALL sub_0381             ; 08BB ПВ ?
    JMP branch_08C1           ; 08BD БП ?

branch_08BF:
    CALL call_0914_0D6A       ; 08BF ПВ ?

branch_08C1:
    CALL sub_037C             ; 08C1 ПВ ?
    ADD [$34]                 ; 08C3 +Я ?
    SUBK 1                    ; 08C5 −К ?
    BW2 loop_08CC             ; 08C6 УП2 ?
    CALL call_0914_0D6A       ; 08C8 ПВ ?
    JMP loop_08D2             ; 08CA БП ?

loop_08CC:
    CALL previous_program_byte ; 08CC ПВ ?
    ADD A5                    ; 08CE +А ?
    ST A2                     ; 08CF ↑А ?
    CALL sub_0381             ; 08D0 ПВ ?

loop_08D2:
    ADDI $2B                  ; 08D2 +С
    CALL store_a5_04CE        ; 08D4 ПВ
    RET                       ; 08D6 ВВ

branch_08D7:
    ADDI $2A                  ; 08D7 +С
    CALL store_a5_04CE        ; 08D9 ПВ
    CALL previous_program_byte ; 08DB ПВ
    ADD A5                    ; 08DD +А
    SUBK 1                    ; 08DE −К
    ST [$33]                  ; 08DF ↑Я

loop_08E1:
    CALL call_0914_0787       ; 08E1 ПВ
    ADD [$33]                 ; 08E3 +Я
    SUBK.ST 1                 ; 08E5 −К↑
    BW2 loop_08E1             ; 08E6 УП2
    JMP loop_08D2             ; 08E8 БП

branch_08EA:
    CALL sub_135C             ; 08EA ПВ
    CALL previous_program_byte ; 08EC ПВ
    ADD A5                    ; 08EE +А
    ST.L A3                   ; 08EF ↑МА
    SUB A5                    ; 08F0 −А
    BNW1 loop_08CC            ; 08F1 УП0
    CALL call_0914_0D6A       ; 08F3 ПВ
    JMP loop_08D2             ; 08F5 БП

; Traced | reads $18,$19 | writes $18,$19
sub_08F7:
    ADD A0                    ; 08F7 +А
    SUBK.ST 1                 ; 08F8 −К↑
    BW2 branch_08FF           ; 08F9 УП2
    ADD A1                    ; 08FB +А
    SUBK.ST 1                 ; 08FC −К↑
    ADD A1                    ; 08FD +А
    PAGE                      ; 08FE УСМ

branch_08FF:
    RET                       ; 08FF ВВ
