; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3600

; inferred · Media study, call from 20DE
tape_entry_3600:
    .byte $24, $41, $0E, $A5, $24, $4D, $17, $06 ; 3600 unclassified
    .byte $6D, $25, $5F, $B5, $20, $2F, $2D, $49 ; 3608 unclassified
    .byte $0E, $AD, $25, $72, $3F, $16, $DE, $24 ; 3610 unclassified
    .byte $78, $F1            ; 3618 unclassified

loop_361A:
    ADDK 1                    ; 361A +К ?
    PAGE                      ; 361B УСМ ?
    ADD [A1]                  ; 361C +(А) ?
    XORI $17                  ; 361D ДС ?
    BW1 branch_3632           ; 361F УП1 ?
    CALL store_b5_2EDD        ; 3621 ПВ ?
    ADD B5                    ; 3623 +В ?
    ADDI $F9                  ; 3624 +С ?
    ST [$37]                  ; 3626 ↑Я ?
    ADD A0                    ; 3628 +А ?
    ST [$78]                  ; 3629 ↑Я ?
    ADDK 1                    ; 362B +К ?
    ST BE                     ; 362C ↑В ?
    ADDI $0B                  ; 362D +С ?
    ST.H A4                   ; 362F ↑СА ?

loop_3630:
    CALL sub_223F             ; 3630 ПВ ?

branch_3632:
    ADD BD                    ; 3632 +В ?
    ST [$31]                  ; 3633 ↑Я ?
    CALL sub_2F8E             ; 3635 ПВ ?
    ADD A5                    ; 3637 +А ?
    XORI $1C                  ; 3638 ДС ?
    BNW1 branch_3640          ; 363A УП0 ?
    ADD A6                    ; 363C +А ?
    SUBK.ST 1                 ; 363D −К↑ ?
    CALL sub_2FCA             ; 363E ПВ ?

branch_3640:
    CALL sub_2F8A             ; 3640 ПВ ?
    CALL sub_3000             ; 3642 ПВ ?
    ADD [$31]                 ; 3644 +Я ?
    ST BD                     ; 3646 ↑В ?
    JMP loop_361A             ; 3647 БП ?
    .byte $0E, $CB, $6C, $3F, $B9, $20, $17, $2C ; 3649 unclassified
    .byte $61, $0F, $8E, $B5, $18, $1C, $2D, $64 ; 3651 unclassified
    .byte $16, $E6, $0F, $8A, $10, $00, $2F, $4B ; 3659 unclassified
    .byte $0E, $DD, $85, $CE, $6C, $C2, $0E, $E4 ; 3661 unclassified
    .byte $31, $03, $F2, $24, $78, $F1, $B6, $58 ; 3669 unclassified
    .byte $2E, $4B            ; 3671 unclassified

loop_3673:
    CALL call_2F8E_29F4       ; 3673 ПВ ?
    CALL sub_2FD3             ; 3675 ПВ ?

; inferred · Media study, call from 20E4
; Static candidate
tape_entry_3677:
    ADD [$42]                 ; 3677 +Я ?
    CALL store_60_2EA5        ; 3679 ПВ ?
    CALL sub_2CE0             ; 367B ПВ ?
    ADD A1                    ; 367D +А ?
    ST [$78]                  ; 367E ↑Я ?
    BANK                      ; 3680 УСП ?
    CALL previous_program_byte ; 3681 ПВ ?
    ADD A5                    ; 3683 +А ?
    XORI $2F                  ; 3684 ДС ?
    BW1 branch_36A7           ; 3686 УП1 ?
    CALL sub_2EAD             ; 3688 ПВ ?
    ADD B5                    ; 368A +В ?
    ADDI $09                  ; 368B +С ?
    ST [$72]                  ; 368D ↑Я ?

loop_368F:
    ADDK 3                    ; 368F +К ?
    ST.H A4                   ; 3690 ↑СА ?
    CALL sub_2EC2             ; 3691 ПВ ?
    BW2 loop_3630             ; 3693 УП2 ?
    ADD BD                    ; 3695 +В ?
    ST [$31]                  ; 3696 ↑Я ?
    SUB A6                    ; 3698 −А ?
    BW2 branch_36D3           ; 3699 УП2 ?
    CALL call_27F2_2F93       ; 369B ПВ ?
    CALL call_28E0_2AF4       ; 369D ПВ ?
    ADD A1                    ; 369F +А ?
    ST [$78]                  ; 36A0 ↑Я ?
    ADD [$31]                 ; 36A2 +Я ?
    ST BD                     ; 36A4 ↑В ?
    JMP loop_368F             ; 36A5 БП ?

branch_36A7:
    CALL call_32F4_2ECB       ; 36A7 ПВ ?
    ADD B5                    ; 36A9 +В ?
    ADDK 2                    ; 36AA +К ?
    ST [$72]                  ; 36AB ↑Я ?

loop_36AD:
    CALL sub_2EC2             ; 36AD ПВ ?
    BW2 branch_36B8           ; 36AF УП2 ?
    CALL call_27F2_2F93       ; 36B1 ПВ ?
    CALL call_28E0_2AF4       ; 36B3 ПВ ?
    ADD A1                    ; 36B5 +А ?
    ST [$78]                  ; 36B6 ↑Я ?

branch_36B8:
    CALL sub_2EE4             ; 36B8 ПВ ?
    ADD A2                    ; 36BA +А ?
    ST A0                     ; 36BB ↑А ?
    ADD B3                    ; 36BC +В ?
    ST B2                     ; 36BD ↑В ?
    ADD B5                    ; 36BE +В ?
    ST BE                     ; 36BF ↑В ?
    ADD [$78]                 ; 36C0 +Я ?
    ST A2                     ; 36C2 ↑А ?
    ADDK 1                    ; 36C3 +К ?
    ST B3                     ; 36C4 ↑В ?
    BANK                      ; 36C5 УСП ?
    CALL sub_03E1             ; 36C6 ПВ ?
    ADD A2                    ; 36C8 +А ?
    ST A1                     ; 36C9 ↑А ?
    CALL sub_27EF             ; 36CA ПВ ?
    ADD A1                    ; 36CC +А ?
    ST [$78]                  ; 36CD ↑Я ?
    ADD A6                    ; 36CF +А ?
    SUBK.ST 1                 ; 36D0 −К↑ ?
    BW2 loop_36AD             ; 36D1 УП2 ?

branch_36D3:
    ADD [$3A]                 ; 36D3 +Я ?
    ST A6                     ; 36D5 ↑А ?
    CALL call_2F93_3FB0       ; 36D6 ПВ ?
    CALL call_2F8E_3CBF       ; 36D8 ПВ ?
    CALL sub_3CD2             ; 36DA ПВ ?
    CALL sub_3CC8             ; 36DC ПВ ?
    ADD [$41]                 ; 36DE +Я ?
    ST [$60]                  ; 36E0 ↑Я ?
    SUB A6                    ; 36E2 −А ?
    BW2 loop_3673             ; 36E3 УП2 ?
    RET                       ; 36E5 ВВ ?
    .byte $69, $25, $78, $3B  ; 36E6 unclassified

; Static candidate
sub_36EA:
    ADD A5                    ; 36EA +А ?
    ST [$10]                  ; 36EB ↑Я ?
    SUBK 1                    ; 36ED −К ?
    RET                       ; 36EE ВВ ?
    .byte $31, $09, $14, $95, $31, $13, $6A, $3B ; 36EF unclassified

; Static candidate
call_386D_36F7:
    CALL call_29E4_386D       ; 36F7 ПВ ?
    CALL sub_3F1F             ; 36F9 ПВ ?

; Traced | reads $25
sub_36FB:
    ADD B5                    ; 36FB +В
    SUBK 1                    ; 36FC −К
    CALL sub_30EF             ; 36FD ПВ
    RET                       ; 36FF ВВ

.org $3700

; Traced | reads $1A,$2B | writes 420 addresses
store_a2_3700:
    ST [A2]                   ; 3700 ↑(А)
    CALL sub_350A             ; 3701 ПВ
    ADD BB                    ; 3703 +В
    PAGE                      ; 3704 УСМ
    RET                       ; 3705 ВВ

; Traced | reads $1D,$1F,$2D | writes 6 addresses
store_30_3706:
    ST [$30]                  ; 3706 ↑Я
    BANK                      ; 3708 УСП
    CALL save_work_position   ; 3709 ПВ

loop_370B:
    CALL sub_2F8A             ; 370B ПВ
    CALL sub_3000             ; 370D ПВ
    ADD A5                    ; 370F +А
    SUBK 2                    ; 3710 −К
    BW2 loop_370B             ; 3711 УП2
    ST [$77]                  ; 3713 ↑Я
    ST B5                     ; 3715 ↑В
    BANK                      ; 3716 УСП
    CALL sub_16F7             ; 3717 ПВ
    CALL sub_31F9             ; 3719 ПВ
    ADD A5                    ; 371B +А
    XORI $1F                  ; 371C ДС
    BNW1 branch_3723          ; 371E УП0
    CALL sub_31F9             ; 3720 ПВ ?
    ADD A5                    ; 3722 +А ?

branch_3723:
    ST BE                     ; 3723 ↑В
    ADD A7                    ; 3724 +А
    ST A0                     ; 3725 ↑А
    ADD BD                    ; 3726 +В
    ST B2                     ; 3727 ↑В

; Traced | reads 5 addresses | writes 8 addresses
call_2BEB_3728:
    CALL sub_2BEB             ; 3728 ПВ
    ADD A5                    ; 372A +А
    XORI $1F                  ; 372B ДС
    BW1 branch_3733           ; 372D УП1
    ADD B5                    ; 372F +В ?
    ADDK.ST 1                 ; 3730 +К↑ ?
    JMP call_2BEB_3728        ; 3731 БП ?

branch_3733:
    ADD A1                    ; 3733 +А
    ST [$78]                  ; 3734 ↑Я
    SUBK 1                    ; 3736 −К
    ST A2                     ; 3737 ↑А
    ADDK 1                    ; 3738 +К
    ST B3                     ; 3739 ↑В
    SUB BE                    ; 373A −В
    BW2 branch_374B           ; 373B УП2
    BANK                      ; 373D УСП ?
    CALL sub_03B8             ; 373E ПВ ?
    ADDK 1                    ; 3740 +К ?
    SUB A1                    ; 3741 −А ?
    BW2 loop_370B             ; 3742 УП2 ?
    ADD A0                    ; 3744 +А ?
    ST A7                     ; 3745 ↑А ?
    CALL sub_3FF8             ; 3746 ПВ ?
    BANK                      ; 3748 УСП ?
    CALL sub_0BC2             ; 3749 ПВ ?

branch_374B:
    CALL sub_31FC             ; 374B ПВ
    RET                       ; 374D ВВ

; Traced | reads $1B
sub_374E:
    SUB.H A3                  ; 374E −СА
    BW2 branch_3756           ; 374F УП2
    CALL copy_tail            ; 3751 ПВ
    BANK                      ; 3753 УСП
    CALL sub_1400             ; 3754 ПВ

branch_3756:
    RET                       ; 3756 ВВ

; observed · ВВОД М path
; Traced | reads 9 addresses | writes 10 addresses
read_tape_array:
    ADDI $10                  ; 3757 +С
    ST A1                     ; 3759 ↑А
    CALL sub_31F9             ; 375A ПВ
    ADD A5                    ; 375C +А
    ST.L A1                   ; 375D ↑МА
    ADD A1                    ; 375E +А
    ANDI $01                  ; 375F ∧
    BW1 branch_3769           ; 3761 УП1
    CALL sub_31F9             ; 3763 ПВ
    ADD A5                    ; 3765 +А
    SUBK 1                    ; 3766 −К
    ST [$32]                  ; 3767 ↑Я

branch_3769:
    ADD A1                    ; 3769 +А
    ANDI $02                  ; 376A ∧
    BW1 branch_3773           ; 376C УП1
    CALL sub_31F9             ; 376E ПВ ?
    ADD A5                    ; 3770 +А ?
    ST [position_low]         ; 3771 ↑Я ?

branch_3773:
    ADD A1                    ; 3773 +А
    ANDI $04                  ; 3774 ∧
    BW1 branch_377D           ; 3776 УП1
    CALL sub_31F9             ; 3778 ПВ
    ADD A5                    ; 377A +А
    ST [position_page]        ; 377B ↑Я

branch_377D:
    ADD A1                    ; 377D +А
    ST [$34]                  ; 377E ↑Я
    CALL sub_32F4             ; 3780 ПВ
    CALL sub_3879             ; 3782 ПВ
    ADD [$34]                 ; 3784 +Я
    ST A1                     ; 3786 ↑А
    ADD A1                    ; 3787 +А
    ANDI $10                  ; 3788 ∧
    BW1 branch_3799           ; 378A УП1
    ADD [$64]                 ; 378C +Я
    ST [$60]                  ; 378E ↑Я
    ST [$6B]                  ; 3790 ↑Я
    CALL store_a0_300B        ; 3792 ПВ
    CALL loc_204a             ; 3794 ПВ
    ADD [$34]                 ; 3796 +Я
    ST A1                     ; 3798 ↑А

branch_3799:
    CALL sub_3DA7             ; 3799 ПВ
    ADD [position_page]       ; 379B +Я
    ST B5                     ; 379D ↑В
    ADD [position_low]        ; 379E +Я
    ST B4                     ; 37A0 ↑В
    CALL sub_31FC             ; 37A1 ПВ
    ADD.L A1                  ; 37A3 +МА
    ANDI $02                  ; 37A4 ∧
    BW1 branch_37B2           ; 37A6 УП1

loop_37A8:
    ADD A5                    ; 37A8 +А ?
    SUB B4                    ; 37A9 −В ?
    ORI $00                   ; 37AA ∨ ?
    BW1 branch_37B2           ; 37AC УП1 ?
    CALL call_31F9_33F1       ; 37AE ПВ ?
    JMP loop_37A8             ; 37B0 БП ?

branch_37B2:
    ADD [$32]                 ; 37B2 +Я
    ST B4                     ; 37B4 ↑В
    ADD A7                    ; 37B5 +А
    ST A4                     ; 37B6 ↑А
    ADD BD                    ; 37B7 +В
    ST BE                     ; 37B8 ↑В
    ADD.L A1                  ; 37B9 +МА
    DISPATCH $37              ; 37BA ПК
    .byte lo(sub_37E0)        ; 37BC dispatch offsets
    .byte $FA, $E0, $FA, $D6  ; 37BD unclassified
    .byte lo(case_37C4)       ; 37C1 dispatch offsets
    .byte $DC, $CA            ; 37C2 unclassified

; Traced | reads $1D,$24,$25 | writes $24
case_37C4:
    ADD A5                    ; 37C4 +А
    SUB B5                    ; 37C5 −В
    ORI $00                   ; 37C6 ∨
    BW1 sub_37EA              ; 37C8 УП1
    CALL sub_31F9             ; 37CA ПВ
    ADD B4                    ; 37CC +В
    SUBK.ST 1                 ; 37CD −К↑
    BW2 branch_37D2           ; 37CE УП2
    CALL error_37             ; 37D0 ПВ

branch_37D2:
    CALL sub_33F3             ; 37D2 ПВ
    JMP case_37C4             ; 37D4 БП
    .byte $B5, $45, $22, $00, $2D, $EA, $13, $F1 ; 37D6 unclassified
    .byte $2F, $D6            ; 37DE unclassified

; Traced | reads $1A,$23 | writes $1F,$2D
sub_37E0:
    ADD A2                    ; 37E0 +А
    ADDK 1                    ; 37E1 +К
    ST A7                     ; 37E2 ↑А
    BW2 branch_37E7           ; 37E3 УП2
    JMP branch_37E8           ; 37E5 БП ?

branch_37E7:
    ADDK 1                    ; 37E7 +К

branch_37E8:
    ADD B3                    ; 37E8 +В
    ST BD                     ; 37E9 ↑В

; Traced | reads $19
sub_37EA:
    ADD A1                    ; 37EA +А
    ANDI $10                  ; 37EB ∧
    BW1 branch_37FC           ; 37ED УП1
    CALL sub_388E             ; 37EF ПВ

; Static candidate
store_57_37F1:
    ST [$57]                  ; 37F1 ↑Я ?
    BANK                      ; 37F3 УСП ?
    CALL sub_0BC2             ; 37F4 ПВ ?
    RET                       ; 37F6 ВВ ?
    .byte $3F, $3F, $3F, $1D, $E9 ; 37F7 unclassified

branch_37FC:
    CALL sub_38DB             ; 37FC ПВ ?
    CALL sub_2000             ; 37FE ПВ ?
