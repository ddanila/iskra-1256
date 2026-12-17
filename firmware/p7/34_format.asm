; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3400

; Traced | reads 5 addresses | writes 5 addresses
sub_3400:
    ADD [$6E]                 ; 3400 +Я
    ST B2                     ; 3402 ↑В
    ADD [$6F]                 ; 3403 +Я
    ST B9                     ; 3405 ↑В
    ADD [$6D]                 ; 3406 +Я
    ST B1                     ; 3408 ↑В
    ADD [$0A]                 ; 3409 +Я
    ADDK 1                    ; 340B +К
    ST A1                     ; 340C ↑А
    CALL loc_217f             ; 340D ПВ
    BANK                      ; 340F УСП
    CALL sub_14EA             ; 3410 ПВ
    ADD [$8A]                 ; 3412 +Я
    SUBK.ST 1                 ; 3414 −К↑
    RET                       ; 3415 ВВ

; observed · ПЕЧАТЬ formatting path
; Traced
format_print:
    CALL sub_3A10             ; 3416 ПВ

; Traced | reads $1D
call_31F9_3418:
    CALL sub_31F9             ; 3418 ПВ

loop_341A:
    ADD.H A5                  ; 341A +СА
    DISPATCH $34              ; 341B ПК
    .byte $18                 ; 341D unclassified
    .byte lo(case_3427), lo(call_351F_34F3), lo(case_343C), lo(call_31F9_3451) ; 341E dispatch offsets
    .byte $18                 ; 3422 unclassified
    .byte lo(case_34C8), lo(case_34C8), lo(case_34C8), lo(case_34C8) ; 3423 dispatch offsets

; Traced | reads $1A,$1D | writes $1A
case_3427:
    ADD.L A5                  ; 3427 +МА
    XORI $0C                  ; 3428 ДС
    BW1 branch_3435           ; 342A УП1
    ADD.L A5                  ; 342C +МА
    XORI $06                  ; 342D ДС
    BNW1 branch_3441          ; 342F УП0
    CALL sub_2DA9             ; 3431 ПВ
    JMP branch_3437           ; 3433 БП

branch_3435:
    CALL call_2DA9_3A3D       ; 3435 ПВ

branch_3437:
    BANK                      ; 3437 УСП
    CALL sub_0D2F             ; 3438 ПВ
    CALL loop_body            ; 343A ПВ

; Traced | reads $1A,$1D | writes $1A,$32
case_343C:
    ADD.L A5                  ; 343C +МА
    XORI $02                  ; 343D ДС
    BNW1 branch_34AE          ; 343F УП0

branch_3441:
    CALL sub_31F9             ; 3441 ПВ
    ADD A5                    ; 3443 +А
    ST A2                     ; 3444 ↑А

loop_3445:
    CALL sub_31F9             ; 3445 ПВ
    ADD A2                    ; 3447 +А
    SUBK.ST 1                 ; 3448 −К↑
    BW2 branch_344D           ; 3449 УП2
    JMP loop_341A             ; 344B БП

branch_344D:
    CALL sub_2FA1             ; 344D ПВ
    JMP loop_3445             ; 344F БП

; Traced | reads 7 addresses | writes 7 addresses
call_31F9_3451:
    CALL sub_31F9             ; 3451 ПВ
    SUB.L A5                  ; 3453 −МА
    BW2 branch_345F           ; 3454 УП2
    BANK                      ; 3456 УСП
    CALL call_0914_041F       ; 3457 ПВ
    BW2 branch_347F           ; 3459 УП2
    ADD A1                    ; 345B +А
    ST A5                     ; 345C ↑А
    JMP loop_3461             ; 345D БП

branch_345F:
    CALL sub_31F9             ; 345F ПВ

loop_3461:
    ADD [$78]                 ; 3461 +Я
    ST A1                     ; 3463 ↑А
    SUBK 1                    ; 3464 −К
    SUB A5                    ; 3465 −А
    SUB A1                    ; 3466 −А
    ST A0                     ; 3467 ↑А
    BW2 call_31F9_3418        ; 3468 УП2
    ADD [$44]                 ; 346A +Я
    SUB A5                    ; 346C −А
    BW2 branch_3473           ; 346D УП2
    CALL call_2DA9_3A3D       ; 346F ПВ ?
    JMP call_31F9_3418        ; 3471 БП ?

branch_3473:
    SUB A0                    ; 3473 −А
    SUBK.ST 1                 ; 3474 −К↑

loop_3475:
    ADDI $20                  ; 3475 +С
    CALL store_a5_2FA2        ; 3477 ПВ
    ADD A0                    ; 3479 +А
    SUBK.ST 1                 ; 347A −К↑
    BW2 loop_3475             ; 347B УП2
    JMP call_31F9_3418        ; 347D БП

branch_347F:
    CALL sub_3A26             ; 347F ПВ
    ADD B2                    ; 3481 +В
    ANDI sign_bit             ; 3482 ∧
    BNW1 branch_34F5          ; 3484 УП0
    BANK                      ; 3486 УСП
    CALL call_1C1D_1055       ; 3487 ПВ
    ADDK 2                    ; 3489 +К
    ST B3                     ; 348A ↑В
    ADDI $25                  ; 348B +С
    ST [$0F]                  ; 348D ↑Я
    ADDI $50                  ; 348F +С
    ST [$0E]                  ; 3491 ↑Я
    BANK                      ; 3493 УСП
    CALL call_1C00_1165       ; 3494 ПВ
    XORI $01                  ; 3496 ДС
    BNW1 branch_34F8          ; 3498 УП0
    ADDK 2                    ; 349A +К
    SUB B2                    ; 349B −В
    ST B2                     ; 349C ↑В

loop_349D:
    BANK                      ; 349D УСП
    CALL store_a0_0900        ; 349E ПВ
    ADD B2                    ; 34A0 +В
    SUBK.ST 1                 ; 34A1 −К↑
    BW2 loop_349D             ; 34A2 УП2
    BANK                      ; 34A4 УСП
    CALL sub_1706             ; 34A5 ПВ
    BANK                      ; 34A7 УСП
    CALL sub_1F00             ; 34A8 ПВ
    ADD B5                    ; 34AA +В
    ST A5                     ; 34AB ↑А
    JMP loop_3461             ; 34AC БП

branch_34AE:
    BANK                      ; 34AE УСП
    CALL sub_1C7B             ; 34AF ПВ
    CALL call_31F9_3527       ; 34B1 ПВ

loop_34B3:
    CALL sub_3A26             ; 34B3 ПВ
    CALL sub_2CCA             ; 34B5 ПВ
    CALL sub_31F9             ; 34B7 ПВ
    ADD A5                    ; 34B9 +А
    XORI $1D                  ; 34BA ДС
    BW1 branch_34FB           ; 34BC УП1
    ADD A5                    ; 34BE +А
    ST [$32]                  ; 34BF ↑Я
    CALL call_2BFC_2DDE       ; 34C1 ПВ

; Traced | reads $1D,$32 | writes $1D
sub_34C3:
    ADD [$32]                 ; 34C3 +Я
    ST A5                     ; 34C5 ↑А
    JMP loop_341A             ; 34C6 БП

; Traced | reads $11,$1A,$1D | writes $19,$32
case_34C8:
    BANK                      ; 34C8 УСП
    CALL sub_0421             ; 34C9 ПВ
    BW2 loop_34B3             ; 34CB УП2
    BANK                      ; 34CD УСП
    CALL store_11_1318        ; 34CE ПВ
    ADD [$11]                 ; 34D0 +Я
    ANDI $0F                  ; 34D2 ∧
    BW1 branch_34E4           ; 34D4 УП1
    ADD [$11]                 ; 34D6 +Я
    CALL store_a5_2F9E        ; 34D8 ПВ

loop_34DA:
    CALL sub_2E9E             ; 34DA ПВ

loop_34DC:
    CALL sub_31F9             ; 34DC ПВ
    BANK                      ; 34DE УСП
    CALL sub_0138             ; 34DF ПВ
    JMP loop_341A             ; 34E1 БП
    .byte $3F                 ; 34E3 unclassified

branch_34E4:
    CALL sub_2BF8             ; 34E4 ПВ
    ST A1                     ; 34E6 ↑А
    ADD.H A2                  ; 34E7 +СА
    ANDI $0F                  ; 34E8 ∧
    BNW1 loop_34DA            ; 34EA УП0
    CALL sub_2BF8             ; 34EC ПВ
    ST A1                     ; 34EE ↑А
    CALL sub_2EA1             ; 34EF ПВ
    JMP loop_34DC             ; 34F1 БП

; Traced
call_351F_34F3:
    CALL sub_351F             ; 34F3 ПВ

branch_34F5:
    BANK                      ; 34F5 УСП ?
    CALL sub_13CB             ; 34F6 ПВ ?

branch_34F8:
    BANK                      ; 34F8 УСП ?
    CALL sub_13CA             ; 34F9 ПВ ?

branch_34FB:
    CALL store_32_3586        ; 34FB ПВ
    CALL sub_2000             ; 34FD ПВ ?
    .byte $00                 ; 34FF unclassified

.org $3500
    ADD [$0C]                 ; 3500 +Я ?
    ST B0                     ; 3502 ↑В ?
    ADD [$05]                 ; 3503 +Я ?
    ST B6                     ; 3505 ↑В ?
    ADD [$08]                 ; 3506 +Я ?
    ST A1                     ; 3508 ↑А ?
    RET                       ; 3509 ВВ ?

; Traced | reads $1A,$2B | writes $1A,$2B
sub_350A:
    ADD A2                    ; 350A +А
    ADDK.ST 1                 ; 350B +К↑
    BW2 branch_350F           ; 350C УП2
    SUBK 1                    ; 350E −К

branch_350F:
    ADD BB                    ; 350F +В
    ADDK.ST 1                 ; 3510 +К↑
    CALL sub_2A00             ; 3511 ПВ
    RET                       ; 3513 ВВ

; Traced | reads $32 | writes $19,$32
sub_3514:
    ADD [$32]                 ; 3514 +Я
    SUBK.ST 1                 ; 3516 −К↑
    BW2 branch_351A           ; 3517 УП2
    RET                       ; 3519 ВВ

branch_351A:
    CALL sub_2BF8             ; 351A ПВ
    ST A1                     ; 351C ↑А
    JMP sub_3514              ; 351D БП

; Traced | reads $1D | writes $1A,$23,$25
sub_351F:
    ADD.L A5                  ; 351F +МА
    XORI $0A                  ; 3520 ДС
    BW1 branch_3543           ; 3522 УП1
    BANK                      ; 3524 УСП
    CALL call_0914_0DCD       ; 3525 ПВ

; Traced | reads 2152 addresses | writes $1A,$23,$25,$32
call_31F9_3527:
    CALL sub_31F9             ; 3527 ПВ
    ADD A5                    ; 3529 +А
    XORI $1D                  ; 352A ДС
    BW1 branch_354D           ; 352C УП1
    ADD A5                    ; 352E +А
    ST [$32]                  ; 352F ↑Я

loop_3531:
    ADD B3                    ; 3531 +В
    PAGE                      ; 3532 УСМ
    ADD [A2]                  ; 3533 +(А)
    CALL store_a5_2FA2        ; 3534 ПВ
    ADD B5                    ; 3536 +В
    SUBK.ST 1                 ; 3537 −К↑
    SUB B5                    ; 3538 −В
    BW2 branch_35FE           ; 3539 УП2
    ADD A2                    ; 353B +А
    SUBK.ST 1                 ; 353C −К↑
    BW2 loop_3531             ; 353D УП2
    ADD B3                    ; 353F +В
    SUBK.ST 1                 ; 3540 −К↑
    JMP loop_3531             ; 3541 БП

branch_3543:
    CALL sub_31F9             ; 3543 ПВ
    SUBK 1                    ; 3545 −К
    SUB.L A5                  ; 3546 −МА
    ST A2                     ; 3547 ↑А
    ST B3                     ; 3548 ↑В
    ADDK 1                    ; 3549 +К
    ST B5                     ; 354A ↑В
    JMP call_31F9_3527        ; 354B БП

branch_354D:
    CALL sub_31F9             ; 354D ПВ
    ADD A5                    ; 354F +А
    XORI $32                  ; 3550 ДС
    BW1 loop_3561             ; 3552 УП1
    SUB A5                    ; 3554 −А
    BW2 branch_355D           ; 3555 УП2
    ADD A5                    ; 3557 +А
    SUB B5                    ; 3558 −В
    BW2 branch_355D           ; 3559 УП2
    ADD A5                    ; 355B +А
    ST B5                     ; 355C ↑В

branch_355D:
    CALL sub_31F9             ; 355D ПВ
    JMP call_31F9_3527        ; 355F БП

loop_3561:
    ADD B3                    ; 3561 +В ?
    PAGE                      ; 3562 УСМ ?
    ADD.H [A2]                ; 3563 +С(А) ?
    CALL store_b4_3A2D        ; 3564 ПВ ?
    ADD B3                    ; 3566 +В ?
    PAGE                      ; 3567 УСМ ?
    ADD.L [A2]                ; 3568 +М(А) ?
    CALL store_b4_3A2D        ; 3569 ПВ ?
    ADD B5                    ; 356B +В ?
    SUBK.ST 1                 ; 356C −К↑ ?
    SUB B5                    ; 356D −В ?
    BW2 branch_3582           ; 356E УП2 ?
    ADD A2                    ; 3570 +А ?
    SUBK.ST 1                 ; 3571 −К↑ ?
    BW2 loop_3561             ; 3572 УП2 ?
    ADD B3                    ; 3574 +В ?
    SUBK.ST 1                 ; 3575 −К↑ ?
    JMP loop_3561             ; 3576 БП ?

loop_3578:
    CALL sub_31F9             ; 3578 ПВ ?
    SUB A5                    ; 357A −А ?
    BW2 branch_3582           ; 357B УП2 ?
    ADD A5                    ; 357D +А ?

loop_357E:
    SUBK 1                    ; 357E −К ?
    ST B5                     ; 357F ↑В ?
    CALL sub_2DEA             ; 3580 ПВ ?

branch_3582:
    CALL sub_31F9             ; 3582 ПВ ?

loop_3584:
    CALL call_31F9_3418       ; 3584 ПВ ?

; Traced | reads 5 addresses | writes 5 addresses
store_32_3586:
    ST [$32]                  ; 3586 ↑Я

loop_3588:
    CALL sub_31F9             ; 3588 ПВ
    ADD A5                    ; 358A +А
    XORI $2B                  ; 358B ДС
    BW1 loop_3578             ; 358D УП1
    ADD A5                    ; 358F +А
    XORI $2A                  ; 3590 ДС
    BW1 branch_359D           ; 3592 УП1
    ADD A5                    ; 3594 +А
    XORI $1C                  ; 3595 ДС
    BW1 branch_35A3           ; 3597 УП1
    ADD A5                    ; 3599 +А
    ST A4                     ; 359A ↑А
    JMP loop_3588             ; 359B БП

branch_359D:
    ADDK 1                    ; 359D +К
    ST BF                     ; 359E ↑В
    ADD A4                    ; 359F +А
    ST B4                     ; 35A0 ↑В
    JMP loop_3588             ; 35A1 БП

branch_35A3:
    SUB BF                    ; 35A3 −В
    BW2 branch_35B0           ; 35A4 УП2
    CALL sub_2BFC             ; 35A6 ПВ
    BW1 branch_35D8           ; 35A8 УП1
    ADD B4                    ; 35AA +В
    SUBK 1                    ; 35AB −К
    ST [$32]                  ; 35AC ↑Я
    BW2 branch_35CD           ; 35AE УП2

branch_35B0:
    SUB A4                    ; 35B0 −А ?
    BW2 loop_3584             ; 35B1 УП2 ?
    CALL sub_2BFC             ; 35B3 ПВ ?
    BW1 branch_35BF           ; 35B5 УП1 ?
    SUB BF                    ; 35B7 −В ?
    BW2 branch_35BC           ; 35B8 УП2 ?
    JMP branch_35D2           ; 35BA БП ?

branch_35BC:
    SUBK 1                    ; 35BC −К ?
    JMP branch_35D2           ; 35BD БП ?

branch_35BF:
    ADD A4                    ; 35BF +А ?
    SUBK 1                    ; 35C0 −К ?
    SUB B2                    ; 35C1 −В ?
    BW2 branch_35CA           ; 35C2 УП2 ?
    BANK                      ; 35C4 УСП ?
    CALL next_program_position ; 35C5 ПВ ?
    ADD A4                    ; 35C7 +А ?
    JMP loop_357E             ; 35C8 БП ?

branch_35CA:
    SUBK 1                    ; 35CA −К ?
    JMP branch_35FA           ; 35CB БП ?

branch_35CD:
    CALL sub_3514             ; 35CD ПВ
    SUB A4                    ; 35CF −А
    BW2 branch_35D3           ; 35D0 УП2

branch_35D2:
    ADD A4                    ; 35D2 +А

branch_35D3:
    ST B5                     ; 35D3 ↑В
    CALL sub_2DEF             ; 35D4 ПВ
    CALL call_31F9_3418       ; 35D6 ПВ

branch_35D8:
    SUB B4                    ; 35D8 −В
    BW2 branch_35F6           ; 35D9 УП2
    ADD B2                    ; 35DB +В
    SUB B4                    ; 35DC −В
    ST BF                     ; 35DD ↑В
    BW2 branch_35E8           ; 35DE УП2
    SUB BF                    ; 35E0 −В
    SUBK 1                    ; 35E1 −К
    ST [$32]                  ; 35E2 ↑Я
    CALL sub_3514             ; 35E4 ПВ
    JMP branch_35F9           ; 35E6 БП

branch_35E8:
    ADD B4                    ; 35E8 +В ?
    SUBK 1                    ; 35E9 −К ?
    ST B2                     ; 35EA ↑В ?
    ADD B2                    ; 35EB +В ?
    ADD A4                    ; 35EC +А ?
    ST B5                     ; 35ED ↑В ?
    BANK                      ; 35EE УСП ?
    CALL sub_00BE             ; 35EF ПВ ?
    ADDK 2                    ; 35F1 +К ?

loop_35F2:
    CALL sub_2DF9             ; 35F2 ПВ
    CALL call_31F9_3418       ; 35F4 ПВ

branch_35F6:
    SUB A4                    ; 35F6 −А ?
    BW2 loop_3584             ; 35F7 УП2 ?

branch_35F9:
    ADD B2                    ; 35F9 +В

branch_35FA:
    ADD A4                    ; 35FA +А
    ST B5                     ; 35FB ↑В
    JMP loop_35F2             ; 35FC БП

branch_35FE:
    CALL sub_34C3             ; 35FE ПВ
