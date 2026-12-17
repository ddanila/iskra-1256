; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0600

; Traced
dispatch_0600:
    DISPATCH $08              ; 0600 ПК
    .byte lo(call_00CE_08A3)  ; 0602 dispatch offsets
    .byte $38                 ; 0603 unclassified

; Traced | reads 10 addresses | writes 9 addresses
call_0796_0604:
    CALL sub_0796             ; 0604 ПВ
    ADD B4                    ; 0606 +В
    ST B4                     ; 0607 ↑В
    CALL begin_short_clear    ; 0608 ПВ
    ADD A0                    ; 060A +А
    ST A2                     ; 060B ↑А
    ORI $10                   ; 060C ∨
    ST A1                     ; 060E ↑А
    CALL sub_000F             ; 060F ПВ
    SUB B4                    ; 0611 −В
    BNW1 branch_061C          ; 0612 УП0
    ADD B2                    ; 0614 +В
    SUBK.ST 1                 ; 0615 −К↑
    CALL sub_0796             ; 0616 ПВ
    ADD B4                    ; 0618 +В
    ST B4                     ; 0619 ↑В
    CALL sub_0742             ; 061A ПВ

branch_061C:
    CALL begin_digit_clear    ; 061C ПВ
    ST A1                     ; 061E ↑А
    ADD A0                    ; 061F +А
    ADD A0                    ; 0620 +А
    ST A2                     ; 0621 ↑А
    JMP branch_0625           ; 0622 БП

loop_0624:
    ADD.H [A2]                ; 0624 +С(А)

branch_0625:
    CALL sub_0793             ; 0625 ПВ
    ST.H [A0]                 ; 0627 ↑С(А)
    ADD A2                    ; 0628 +А
    ADDK.ST 1                 ; 0629 +К↑
    ADD.L [A2]                ; 062A +М(А)
    CALL sub_0793             ; 062B ПВ
    ST.L [A0]                 ; 062D ↑М(А)
    ADD A0                    ; 062E +А
    SUBK.ST 1                 ; 062F −К↑
    ADD A1                    ; 0630 +А
    ADDK.ST 1                 ; 0631 +К↑
    ADD B1                    ; 0632 +В
    SUB A0                    ; 0633 −А
    BNW1 loop_0624            ; 0634 УП0
    CALL store_a0_077F        ; 0636 ПВ
    ADD B4                    ; 0638 +В
    ST.H [A1]                 ; 0639 ↑С(А)
    ADD B4                    ; 063A +В
    ANDI sign_bit             ; 063B ∧
    ST B4                     ; 063D ↑В
    CALL begin_digit_clear    ; 063E ПВ

; Traced | reads 11 addresses | writes $00,$18,$19,$22
case_0640:
    SUB [A0]                  ; 0640 −(А)
    BW2 branch_064D           ; 0641 УП2
    ADD.H [A0]                ; 0643 +С(А)
    SUBK 1                    ; 0644 −К
    BW1 branch_0655           ; 0645 УП1
    ADD B2                    ; 0647 +В
    SUBK.ST 1                 ; 0648 −К↑
    CALL sub_074D             ; 0649 ПВ
    JMP branch_065D           ; 064B БП

branch_064D:
    ADD B2                    ; 064D +В
    SUBK.ST 2                 ; 064E −К↑
    ADD A0                    ; 064F +А
    SUBK.ST 1                 ; 0650 −К↑
    BW2 case_0640             ; 0651 УП2
    JMP branch_0676           ; 0653 БП

branch_0655:
    ORI $09                   ; 0655 ∨
    ADD A0                    ; 0657 +А
    BW1 case_0661             ; 0658 УП1
    CALL sub_044D             ; 065A ПВ

loop_065C:
    ST [A1]                   ; 065C ↑(А)

branch_065D:
    ADD A1                    ; 065D +А
    SUBK.ST 1                 ; 065E −К↑
    BW1 loop_065C             ; 065F УП1

; Traced | reads $19,$1B,$22 | writes $19
case_0661:
    SUB.L A3                  ; 0661 −МА
    BW1 branch_0666           ; 0662 УП1
    CALL sub_0700             ; 0664 ПВ

branch_0666:
    ORI $C0                   ; 0666 ∨
    ADD B2                    ; 0668 +В
    ANDI $C0                  ; 0669 ∧
    ST A1                     ; 066B ↑А
    BW1 branch_067F           ; 066C УП1
    ADD A1                    ; 066E +А
    ADD A1                    ; 066F +А
    BW2 branch_067C           ; 0670 УП2
    DISPATCH $09              ; 0672 ПК ?
    .byte $D7, $25            ; 0674 unclassified

branch_0676:
    ORI $40                   ; 0676 ∨

loop_0678:
    ST B2                     ; 0678 ↑В
    DISPATCH $09              ; 0679 ПК
    .byte lo(case_09CE)       ; 067B dispatch offsets

branch_067C:
    DISPATCH $08              ; 067C ПК
    .byte lo(case_08AB)       ; 067E dispatch offsets

branch_067F:
    DISPATCH $08              ; 067F ПК ?
    .byte $B3                 ; 0681 unclassified

loop_0682:
    DISPATCH $03              ; 0682 ПК
    .byte lo(call_00D1_03F3)  ; 0684 dispatch offsets
    .byte $38                 ; 0685 unclassified

; observed · Prefix shared with П7 $105C
; Traced | reads 9 addresses | writes 6 addresses
decimal_sequence:
    CALL sub_00DD             ; 0686 ПВ
    ORI $17                   ; 0688 ∨
    ST A0                     ; 068A ↑А
    ADD A0                    ; 068B +А
    ST A2                     ; 068C ↑А
    CALL store_a0_0725        ; 068D ПВ
    ADD B2                    ; 068F +В
    SUB B3                    ; 0690 −В
    ST B2                     ; 0691 ↑В
    ADD B2                    ; 0692 +В
    ADD B2                    ; 0693 +В
    BW2 branch_06D7           ; 0694 УП2
    CALL sub_07B3             ; 0696 ПВ
    ST.H [A2]                 ; 0698 ↑С(А)
    ADD A0                    ; 0699 +А
    ST B3                     ; 069A ↑В
    SUB B2                    ; 069B −В
    BW2 branch_06D3           ; 069C УП2
    ORI $08                   ; 069E ∨ ?
    CALL store_a0_077F        ; 06A0 ПВ ?
    ADD.H [A2]                ; 06A2 +С(А) ?
    SUBK 1                    ; 06A3 −К ?
    BW1 branch_06AE           ; 06A4 УП1 ?

loop_06A6:
    CALL sub_07B3             ; 06A6 ПВ ?
    ST.H [A2]                 ; 06A8 ↑С(А) ?
    CALL sub_073E             ; 06A9 ПВ ?
    SUB B2                    ; 06AB −В ?
    BW2 branch_06C2           ; 06AC УП2 ?

branch_06AE:
    CALL sub_07B3             ; 06AE ПВ ?
    ST.L [A2]                 ; 06B0 ↑М(А) ?
    CALL sub_073E             ; 06B1 ПВ ?
    ADD A2                    ; 06B3 +А ?
    SUBK.ST 1                 ; 06B4 −К↑ ?
    BNW1 branch_06BC          ; 06B5 УП0 ?
    SUB B2                    ; 06B7 −В ?
    BW2 branch_06C1           ; 06B8 УП2 ?
    JMP loop_06A6             ; 06BA БП ?

branch_06BC:
    CALL begin_digit_clear    ; 06BC ПВ ?
    CALL store_a0_0725        ; 06BE ПВ ?
    ADD B2                    ; 06C0 +В ?

branch_06C1:
    SUBK 1                    ; 06C1 −К ?

branch_06C2:
    ADDI $2E                  ; 06C2 +С ?
    SUB A2                    ; 06C4 −А ?
    SUB A2                    ; 06C5 −А ?

loop_06C6:
    ADD B4                    ; 06C6 +В

loop_06C7:
    ST A2                     ; 06C7 ↑А
    SUB.L A3                  ; 06C8 −МА
    BW2 branch_06DB           ; 06C9 УП2
    ST A1                     ; 06CB ↑А ?
    ORI $10                   ; 06CC ∨ ?
    CALL store_a0_076C        ; 06CE ПВ ?
    ADD A2                    ; 06D0 +А ?
    JMP loop_0678             ; 06D1 БП ?

branch_06D3:
    ADD.H [A2]                ; 06D3 +С(А)
    SUBK 1                    ; 06D4 −К
    BW1 loop_06C6             ; 06D5 УП1

branch_06D7:
    ORI $40                   ; 06D7 ∨ ?
    JMP loop_06C7             ; 06D9 БП ?

branch_06DB:
    ORI $10                   ; 06DB ∨
    ADD B1                    ; 06DD +В
    ST A0                     ; 06DE ↑А
    ADD B7                    ; 06DF +В
    ST A1                     ; 06E0 ↑А
    ADD A2                    ; 06E1 +А
    CALL store_a1_075C        ; 06E2 ПВ
    ADD B2                    ; 06E4 +В
    ADD B3                    ; 06E5 +В
    ST B2                     ; 06E6 ↑В
    JMP loop_0682             ; 06E7 БП

; Traced | reads $1A,$23 | writes $22,$23
call_09E0_06E9:
    CALL sub_09E0             ; 06E9 ПВ
    ADD B3                    ; 06EB +В
    ST B2                     ; 06EC ↑В
    ADD A2                    ; 06ED +А
    ST B3                     ; 06EE ↑В

; Traced | reads 19 addresses | writes 19 addresses
sub_06EF:
    ORI $08                   ; 06EF ∨
    ST A1                     ; 06F1 ↑А
    ST A0                     ; 06F2 ↑А

loop_06F3:
    ADD [A1]                  ; 06F3 +(А)
    ST A2                     ; 06F4 ↑А
    ADD [A0]                  ; 06F5 +(А)
    ST [A1]                   ; 06F6 ↑(А)
    ADD A2                    ; 06F7 +А
    ST [A0]                   ; 06F8 ↑(А)
    ADD A0                    ; 06F9 +А
    ADDK.ST 1                 ; 06FA +К↑
    ADD A1                    ; 06FB +А
    ADDK.ST 1                 ; 06FC +К↑
    BNW1 loop_06F3            ; 06FD УП0
    RET                       ; 06FF ВВ

.org $0700

; Traced | reads $21 | writes $18
sub_0700:
    ADD B1                    ; 0700 +В
    ST A0                     ; 0701 ↑А

; Traced | reads 5 addresses
sub_0702:
    ORI $0B                   ; 0702 ∨
    ADD.H [A0]                ; 0704 +С(А)
    BNW1 branch_0720          ; 0705 УП0

; Traced | reads 6 addresses | writes $18,$22
sub_0707:
    ADD A0                    ; 0707 +А
    ADDK.ST 1                 ; 0708 +К↑
    ADD A0                    ; 0709 +А
    ADD A0                    ; 070A +А
    BW1 branch_071A           ; 070B УП1
    ORI $67                   ; 070D ∨
    ADD [A0]                  ; 070F +(А)
    BW2 sub_0707              ; 0710 УП2
    BNW1 branch_0716          ; 0712 УП0
    ORI $06                   ; 0714 ∨

branch_0716:
    ADDK 1                    ; 0716 +К
    ADD [A0]                  ; 0717 +(А)
    JMP branch_0720           ; 0718 БП

branch_071A:
    ADD B2                    ; 071A +В
    ADDK.ST 1                 ; 071B +К↑
    ADD A0                    ; 071C +А
    SUBK.ST 1                 ; 071D −К↑

; Traced
sub_071E:
    ORI $10                   ; 071E ∨

branch_0720:
    JMP store_a0_0725         ; 0720 БП
    .byte $22, $40, $C3       ; 0722 unclassified

; Traced | reads $18 | writes 24 addresses
store_a0_0725:
    ST [A0]                   ; 0725 ↑(А)

; Traced | reads $18 | writes $18
sub_0726:
    ADD A0                    ; 0726 +А
    SUBK.ST 1                 ; 0727 −К↑
    ADD A0                    ; 0728 +А
    ADDK 1                    ; 0729 +К
    ANDI $07                  ; 072A ∧
    BNW1 store_a0_0725        ; 072C УП0
    RET                       ; 072E ВВ

; Traced | reads 26 addresses | writes 10 addresses
sub_072F:
    ADDK 3                    ; 072F +К
    ST.H A1                   ; 0730 ↑СА
    ADD A1                    ; 0731 +А
    XORI $08                  ; 0732 ДС
    ST A1                     ; 0734 ↑А
    JMP branch_0739           ; 0735 БП

loop_0737:
    ADD A1                    ; 0737 +А
    BCDADD                    ; 0738 ЦСЛ

branch_0739:
    ADD B3                    ; 0739 +В
    SUBK.ST 1                 ; 073A −К↑
    BW2 loop_0737             ; 073B УП2
    RET                       ; 073D ВВ

; Static candidate
sub_073E:
    ADD A0                    ; 073E +А ?
    ST B3                     ; 073F ↑В ?
    ADD B2                    ; 0740 +В ?
    SUBK.ST 1                 ; 0741 −К↑ ?

; Traced | reads $18 | writes $18,$19
sub_0742:
    ORI $07                   ; 0742 ∨
    ST A0                     ; 0744 ↑А
    ADD A0                    ; 0745 +А
    ST A1                     ; 0746 ↑А
    JMP sub_074D              ; 0747 БП

loop_0749:
    ADD.H [A0]                ; 0749 +С(А)
    ST.L [A1]                 ; 074A ↑М(А)
    ADD A1                    ; 074B +А
    SUBK.ST 1                 ; 074C −К↑

; Traced | reads 10 addresses | writes 10 addresses
sub_074D:
    ADD.L [A0]                ; 074D +М(А)
    ST.H [A1]                 ; 074E ↑С(А)
    ADD A0                    ; 074F +А
    SUBK.ST 1                 ; 0750 −К↑
    BW1 loop_0749             ; 0751 УП1
    ST.L [A1]                 ; 0753 ↑М(А)
    RET                       ; 0754 ВВ

; Traced | reads $21,$22 | writes $18,$19
store_a1_0755:
    ST A1                     ; 0755 ↑А
    ADD B1                    ; 0756 +В
    ST A0                     ; 0757 ↑А
    ADD B2                    ; 0758 +В
    JMP store_a1_075C         ; 0759 БП

; Traced | reads 21 addresses
sub_075B:
    ADD [A0]                  ; 075B +(А)

; Traced | reads $18,$19 | writes 33 addresses
store_a1_075C:
    ST [A1]                   ; 075C ↑(А)
    ADD A0                    ; 075D +А
    ADDK.ST 1                 ; 075E +К↑
    ADD A1                    ; 075F +А
    ADDK.ST 1                 ; 0760 +К↑
    ADD A0                    ; 0761 +А
    ANDI $07                  ; 0762 ∧
    BNW1 sub_075B             ; 0764 УП0
    RET                       ; 0766 ВВ

; Traced | writes $19
call_09E4_0767:
    CALL sub_09E4             ; 0767 ПВ
    ST A1                     ; 0769 ↑А

; Traced
sub_076A:
    ADDI $08                  ; 076A +С

; Traced | writes $18
store_a0_076C:
    ST A0                     ; 076C ↑А
    JMP sub_075B              ; 076D БП
    .byte $44, $2E, $F9, $94, $2F, $F2 ; 076F unclassified

; Traced | writes $1A
store_a2_0775:
    ST A2                     ; 0775 ↑А

; Traced | reads $1A | writes $1A
sub_0776:
    ADD A2                    ; 0776 +А
    ADD A2                    ; 0777 +А
    ADD A2                    ; 0778 +А
    ADD A2                    ; 0779 +А
    ST A2                     ; 077A ↑А
    ADD A2                    ; 077B +А
    ADD A2                    ; 077C +А
    ST A2                     ; 077D ↑А
    RET                       ; 077E ВВ

; Traced | reads $18 | writes $18,$19
store_a0_077F:
    ST A0                     ; 077F ↑А
    ADD A0                    ; 0780 +А
    ST A1                     ; 0781 ↑А
    JMP sub_0788              ; 0782 БП

loop_0784:
    ADD.L [A0]                ; 0784 +М(А)
    ST.H [A1]                 ; 0785 ↑С(А)
    ADD A1                    ; 0786 +А
    ADDK.ST 1                 ; 0787 +К↑

; Traced | reads 18 addresses | writes 18 addresses
sub_0788:
    ADD.H [A0]                ; 0788 +С(А)
    ST.L [A1]                 ; 0789 ↑М(А)
    ADD A0                    ; 078A +А
    ADDK.ST 1                 ; 078B +К↑
    ADD A0                    ; 078C +А
    ANDI $07                  ; 078D ∧
    BNW1 loop_0784            ; 078F УП0
    ST.H [A1]                 ; 0791 ↑С(А)
    RET                       ; 0792 ВВ

; Traced | reads $19 | writes $19
sub_0793:
    ADDK 3                    ; 0793 +К
    ST.H A1                   ; 0794 ↑СА
    ADD A1                    ; 0795 +А

; Traced | reads 26 addresses | writes 10 addresses
sub_0796:
    XORI $08                  ; 0796 ДС
    ST A1                     ; 0798 ↑А
    ST B3                     ; 0799 ↑В
    ADDI $06                  ; 079A +С

; observed · Flags study, BCD subtraction at 07A1
decimal_loop:
    ADD B3                    ; 079C +В
    ADDK.ST 1                 ; 079D +К↑
    BW1 branch_07A6           ; 079E УП1
    ADD A1                    ; 07A0 +А
    BCDSUB                    ; 07A1 ЦВЧ
    BW2 decimal_loop          ; 07A2 УП2
    ADD A1                    ; 07A4 +А
    BCDADD                    ; 07A5 ЦСЛ

branch_07A6:
    ORI $F9                   ; 07A6 ∨
    ADD B3                    ; 07A8 +В
    RET                       ; 07A9 ВВ

; Static candidate
sub_07AA:
    SUB.H A1                  ; 07AA −СА ?
    SUB.H A1                  ; 07AB −СА ?
    SUB.H A1                  ; 07AC −СА ?
    SUB.H A1                  ; 07AD −СА ?
    SUB.H A1                  ; 07AE −СА ?
    SUB.H A1                  ; 07AF −СА ?
    ADD A1                    ; 07B0 +А ?
    ST A1                     ; 07B1 ↑А ?
    RET                       ; 07B2 ВВ ?

; Traced | reads $23 | writes $18
sub_07B3:
    ADD B3                    ; 07B3 +В
    ST A0                     ; 07B4 ↑А
    JMP sub_0796              ; 07B5 БП

loop_07B7:
    ADD A0                    ; 07B7 +А
    ADDK.ST 1                 ; 07B8 +К↑

; Traced | reads 9 addresses | writes 9 addresses
sub_07B9:
    SUB [A0]                  ; 07B9 −(А)
    BNW1 branch_07C0          ; 07BA УП0
    BW2 loop_07B7             ; 07BC УП2
    ADDI $06                  ; 07BE +С

branch_07C0:
    ADDK 1                    ; 07C0 +К

loop_07C1:
    ADDI $99                  ; 07C1 +С
    SUB [A0]                  ; 07C3 −(А)
    ST [A0]                   ; 07C4 ↑(А)
    ADD A0                    ; 07C5 +А
    ADDK.ST 1                 ; 07C6 +К↑
    ADD A0                    ; 07C7 +А
    ANDI $07                  ; 07C8 ∧
    BNW1 loop_07C1            ; 07CA УП0
    RET                       ; 07CC ВВ
    .byte $22, $C8, $C0, $64, $2C, $66, $2F, $67 ; 07CD unclassified
    .byte $C2                 ; 07D5 unclassified

; Traced | writes $24
store_b4_07D6:
    ST B4                     ; 07D6 ↑В

; Traced | reads $1B
case_07D7:
    ADD.L A3                  ; 07D7 +МА
    DISPATCH $07              ; 07D8 ПК
    .byte lo(dispatch_07E2), lo(dispatch_07E8), lo(dispatch_07E5) ; 07DA dispatch offsets
    .byte $38                 ; 07DD unclassified
    .byte lo(return_07F1)     ; 07DE dispatch offsets
    .byte $F1                 ; 07DF unclassified
    .byte lo(case_07EB), lo(case_07EB) ; 07E0 dispatch offsets

; Traced
dispatch_07E2:
    DISPATCH $00              ; 07E2 ПК
    .byte lo(call_01F3_0094)  ; 07E4 dispatch offsets

; Traced
dispatch_07E5:
    DISPATCH $02              ; 07E5 ПК
    .byte lo(case_0294)       ; 07E7 dispatch offsets

; Traced
dispatch_07E8:
    DISPATCH $00              ; 07E8 ПК
    .byte lo(case_00F5)       ; 07EA dispatch offsets

; Traced | writes $1B,$20
case_07EB:
    ORI $C0                   ; 07EB ∨
    ST B0                     ; 07ED ↑В
    ST.L A3                   ; 07EE ↑МА
    PAGE                      ; 07EF УСМ
    RET                       ; 07F0 ВВ

; Traced
return_07F1:
    RET                       ; 07F1 ВВ
    .byte $B4, $04, $1B, $C5, $30, $02, $7D, $30 ; 07F2 unclassified
    .byte $02, $79, $3B, $38, $26, $3B ; 07FA unclassified

.org $0800

; Traced | reads $23
sub_0800:
    PAGE                      ; 0800 УСМ
    CALL sub_099F             ; 0801 ПВ
    ADD B3                    ; 0803 +В
    ANDI $7F                  ; 0804 ∧
    SUBK 1                    ; 0806 −К
    .byte $2E                 ; 0807 overlap

; Static candidate
; Static call at 0949 lands on the operand of BW2 at 0807. Keep both bytes literal.
entry_0808:
    .byte $42                 ; 0808 overlap
    ADDK 4                    ; 0809 +К
    ST.L A3                   ; 080A ↑МА
    CALL begin_long_clear     ; 080B ПВ
    ADD [A0]                  ; 080D +(А)
    ADDI $70                  ; 080E +С
    BW2 branch_0842           ; 0810 УП2
    ADD.H [A0]                ; 0812 +С(А)
    ST BE                     ; 0813 ↑В
    ADD B1                    ; 0814 +В
    SUBK.ST 1                 ; 0815 −К↑
    ADD B3                    ; 0816 +В
    ST B5                     ; 0817 ↑В
    ADD B2                    ; 0818 +В
    ST A4                     ; 0819 ↑А
    ADD B2                    ; 081A +В
    ST B3                     ; 081B ↑В
    ORI $08                   ; 081C ∨
    ST A1                     ; 081E ↑А
    ST A0                     ; 081F ↑А
    CALL sub_075B             ; 0820 ПВ

loop_0822:
    ADD BE                    ; 0822 +В
    SUBK.ST 1                 ; 0823 −К↑
    ADD BE                    ; 0824 +В
    SUBK 1                    ; 0825 −К
    BW2 branch_0836           ; 0826 УП2
    ADD B5                    ; 0828 +В
    ANDI sign_bit             ; 0829 ∧
    BW1 branch_0831           ; 082B УП1
    CALL sub_09C7             ; 082D ПВ ?
    CALL call_06E9_0332       ; 082F ПВ ?

branch_0831:
    ADD B1                    ; 0831 +В
    ADDK.ST 1                 ; 0832 +К↑
    CALL sub_0700             ; 0833 ПВ
    RET                       ; 0835 ВВ

branch_0836:
    CALL call_00DA_0302       ; 0836 ПВ
    CALL begin_long_clear     ; 0838 ПВ
    ADD A0                    ; 083A +А
    ST A1                     ; 083B ↑А
    CALL sub_044B             ; 083C ПВ
    ADD A4                    ; 083E +А
    ST B3                     ; 083F ↑В
    JMP loop_0822             ; 0840 БП

branch_0842:
    ADDI $0E                  ; 0842 +С ?
    CALL lookup_005F          ; 0844 ПВ ?
    RET                       ; 0846 ВВ ?

; Traced | reads $18 | writes $18,$1B
store_a0_0847:
    ST A0                     ; 0847 ↑А
    CALL sub_00AB             ; 0848 ПВ
    ADDI $0E                  ; 084A +С
    SUB A0                    ; 084C −А
    BW2 branch_085D           ; 084D УП2
    ADDK 4                    ; 084F +К
    ST.L A3                   ; 0850 ↑МА
    ADD.H A0                  ; 0851 +СА
    ST.H A3                   ; 0852 ↑СА
    ADD.H A0                  ; 0853 +СА
    DISPATCH $03              ; 0854 ПК
    .byte lo(call_00DA_0334), lo(call_00D5_038A), lo(case_0386), lo(call_00DA_0302), lo(call_00D5_033E), lo(call_06E9_033C) ; 0856 dispatch offsets
    .byte $70                 ; 085C unclassified

branch_085D:
    ADD.L A0                  ; 085D +МА
    CALL lookup_005F          ; 085E ПВ
    RET                       ; 0860 ВВ
    .byte $09, $95, $2D, $72, $82, $21, $80, $2D ; 0861 unclassified
    .byte $6C                 ; 0869 unclassified

loop_086A:
    ADDI $80                  ; 086A +С ?

; Traced | writes $22
store_b2_086C:
    ST B2                     ; 086C ↑В
    PAGE                      ; 086D УСМ
    CALL begin_digit_clear    ; 086E ПВ
    CALL sub_071E             ; 0870 ПВ
    RET                       ; 0872 ВВ

; Traced | reads $22 | writes $22
case_0873:
    ADD B2                    ; 0873 +В
    ANDI $7F                  ; 0874 ∧
    ST B2                     ; 0876 ↑В
    RET                       ; 0877 ВВ

; Static candidate
sub_0878:
    ADDK 1                    ; 0878 +К ?

; Traced | reads $22,$5B | writes $1B
sub_0879:
    ADDK 1                    ; 0879 +К
    ST.L A3                   ; 087A ↑МА
    PAGE                      ; 087B УСМ
    JMP branch_08B9           ; 087C БП
    .byte $2F, $B9, $B8, $C2  ; 087E unclassified

loop_0882:
    DISPATCH $07              ; 0882 ПК
    .byte lo(store_a0_0725)   ; 0884 dispatch offsets

; Traced | reads $0B,$18 | writes $23
case_0885:
    ADD [A0]                  ; 0885 +(А)
    ST B3                     ; 0886 ↑В
    JMP loop_0882             ; 0887 БП

; Traced | writes $24
case_0889:
    ADDK 1                    ; 0889 +К
    ST B4                     ; 088A ↑В
    DISPATCH $07              ; 088B ПК
    .byte lo(case_07D7)       ; 088D dispatch offsets

; Traced
call_0767_088E:
    CALL call_09E4_0767       ; 088E ПВ
    DISPATCH $00              ; 0890 ПК
    .byte lo(call_01F3_0094)  ; 0892 dispatch offsets
    .byte $23, $0E, $23, $35, $F1, $30, $02, $C5 ; 0893 unclassified

; Traced | reads $18,$19,$1A | writes $18,$19
case_089B:
    ADD A0                    ; 089B +А
    SUBK.ST 1                 ; 089C −К↑
    ADD A2                    ; 089D +А
    ADD A1                    ; 089E +А
    ST A1                     ; 089F ↑А
    DISPATCH $05              ; 08A0 ПК
    .byte lo(lookup_05E5)     ; 08A2 dispatch offsets

; Traced | reads $0F,$18
call_00CE_08A3:
    CALL begin_long_clear     ; 08A3 ПВ
    SUB [A0]                  ; 08A5 −(А)
    BW2 branch_08B3           ; 08A6 УП2
    DISPATCH $06              ; 08A8 ПК
    .byte lo(call_0796_0604)  ; 08AA dispatch offsets

; Traced | reads $22,$24 | writes $22
case_08AB:
    ADD B2                    ; 08AB +В
    ANDI $7F                  ; 08AC ∧
    ADD B4                    ; 08AE +В
    ST B2                     ; 08AF ↑В
    DISPATCH $07              ; 08B0 ПК
    .byte lo(store_b4_07D6)   ; 08B2 dispatch offsets

branch_08B3:
    DISPATCH $02              ; 08B3 ПК ?
    .byte $F2, $38, $38, $38  ; 08B5 unclassified

branch_08B9:
    ADD B2                    ; 08B9 +В
    ANDI $40                  ; 08BA ∧
    BW1 branch_08E0           ; 08BC УП1
    SUB.L A3                  ; 08BE −МА ?
    BW2 branch_08D9           ; 08BF УП2 ?
    ADD B2                    ; 08C1 +В ?
    ADDK 1                    ; 08C2 +К ?
    ANDI $7F                  ; 08C3 ∧ ?
    BW1 branch_08D0           ; 08C5 УП1 ?

; Traced
sub_08C7:
    PAGE                      ; 08C7 УСМ

; Traced | writes $22
call_00D1_08C8:
    CALL begin_digit_clear    ; 08C8 ПВ
    CALL store_a0_0725        ; 08CA ПВ
    ORI $40                   ; 08CC ∨
    ST B2                     ; 08CE ↑В
    RET                       ; 08CF ВВ

branch_08D0:
    ADD.L A3                  ; 08D0 +МА ?
    SUBK 1                    ; 08D1 −К ?
    BW2 sub_08C7              ; 08D2 УП2 ?

loop_08D4:
    CALL sub_08F3             ; 08D4 ПВ
    DISPATCH $09              ; 08D6 ПК
    .byte lo(case_0900)       ; 08D8 dispatch offsets

branch_08D9:
    ADD B2                    ; 08D9 +В ?
    ADDI $80                  ; 08DA +С ?
    BW2 loop_086A             ; 08DC УП2 ?
    JMP sub_08C7              ; 08DE БП ?

branch_08E0:
    ADD [$5B]                 ; 08E0 +Я
    SUBK 1                    ; 08E2 −К
    SUB B2                    ; 08E3 −В
    BW1 loop_08D4             ; 08E4 УП1
    SUB.L A3                  ; 08E6 −МА ?
    BW2 branch_08EF           ; 08E7 УП2 ?
    ADDI $44                  ; 08E9 +С ?

loop_08EB:
    BANK                      ; 08EB УСП ?
    CALL sub_214D             ; 08EC ПВ ?
    RET                       ; 08EE ВВ ?

branch_08EF:
    ADDI $58                  ; 08EF +С ?
    JMP loop_08EB             ; 08F1 БП ?

; Traced | reads $22
sub_08F3:
    ADD B2                    ; 08F3 +В
    ADDK 1                    ; 08F4 +К

; Traced | reads $18,$1A | writes $18
call_0775_08F5:
    CALL store_a2_0775        ; 08F5 ПВ
    CALL begin_digit_clear    ; 08F7 ПВ
    ADD A0                    ; 08F9 +А
    SUB.H A2                  ; 08FA −СА
    ST A0                     ; 08FB ↑А
    RET                       ; 08FC ВВ
    .byte $38, $26, $3B       ; 08FD unclassified

.org $0900

; Traced | reads $1A,$1B,$22
case_0900:
    ADD.L A3                  ; 0900 +МА
    SUBK 2                    ; 0901 −К
    BW2 branch_0950           ; 0902 УП2
    ADD B2                    ; 0904 +В
    ADDI $80                  ; 0905 +С
    BW2 branch_0914           ; 0907 УП2

loop_0909:
    ADD.L A2                  ; 0909 +МА
    ADDI $08                  ; 090A +С
    BNW1 branch_0911          ; 090C УП0
    CALL sub_096A             ; 090E ПВ
    RET                       ; 0910 ВВ

branch_0911:
    CALL store_a0_0725        ; 0911 ПВ ?
    RET                       ; 0913 ВВ ?

branch_0914:
    ADD.L A3                  ; 0914 +МА ?
    SUBK 1                    ; 0915 −К ?
    BW2 loop_0909             ; 0916 УП2 ?
    ADD.L A2                  ; 0918 +МА ?
    ADDI $08                  ; 0919 +С ?
    BW1 branch_092C           ; 091B УП1 ?
    CALL call_1FB9_1FAF       ; 091D ПВ ?
    SUB B9                    ; 091F −В ?
    CALL sub_0707             ; 0920 ПВ ?

loop_0922:
    ADD [$5B]                 ; 0922 +Я ?
    SUB B2                    ; 0924 −В ?
    SUBK 1                    ; 0925 −К ?
    BW1 branch_092B           ; 0926 УП1 ?
    DISPATCH $08              ; 0928 ПК ?
    .byte $E6                 ; 092A unclassified

branch_092B:
    RET                       ; 092B ВВ ?

branch_092C:
    ADD.L [A0]                ; 092C +М(А) ?
    JMP branch_0940           ; 092D БП ?
    .byte $38                 ; 092F unclassified

; Traced | reads $1A,$1C,$25 | writes $1C,$25
case_0930:
    ADD.H A4                  ; 0930 +СА
    XORI $01                  ; 0931 ДС
    ST.H A4                   ; 0933 ↑СА
    BNW1 branch_093A          ; 0934 УП0
    ADD B5                    ; 0936 +В
    ADDK.ST 1                 ; 0937 +К↑
    ADD.L A2                  ; 0938 +МА
    RET                       ; 0939 ВВ

branch_093A:
    ADD.H A2                  ; 093A +СА
    RET                       ; 093B ВВ
    .byte $26, $3B, $38, $38  ; 093C unclassified

branch_0940:
    XORI $00                  ; 0940 ДС ?
    BNW1 branch_094B          ; 0942 УП0 ?
    CALL sub_1FBF             ; 0944 ПВ ?
    BNW1 branch_0949          ; 0946 УП0 ?
    RET                       ; 0948 ВВ ?

branch_0949:
    CALL entry_0808           ; 0949 ПВ ?

branch_094B:
    ST A3                     ; 094B ↑А ?
    ST.L [A0]                 ; 094C ↑М(А) ?
    CALL sub_096E             ; 094D ПВ ?
    .byte $2F                 ; 094F unclassified

branch_0950:
    .byte $22, $57            ; 0950 unclassified
    JMP loop_0922             ; 0952 БП ?
    .byte $69                 ; 0954 unclassified

; Traced | reads 5 addresses | writes $18
call_08F5_0955:
    CALL call_0775_08F5       ; 0955 ПВ
    ADD.L A2                  ; 0957 +МА
    ADDI $08                  ; 0958 +С
    BW1 branch_0965           ; 095A УП1
    CALL sub_0702             ; 095C ПВ
    ADDI $07                  ; 095E +С
    ST A0                     ; 0960 ↑А
    SUB [A0]                  ; 0961 −(А)
    BW2 branch_097C           ; 0962 УП2
    RET                       ; 0964 ВВ

branch_0965:
    ADD.L [A0]                ; 0965 +М(А)
    ADDI $0B                  ; 0966 +С
    BW1 sub_096E              ; 0968 УП1

; Traced | reads $18 | writes $05,$06,$07
sub_096A:
    ST.L [A0]                 ; 096A ↑М(А)

loop_096B:
    CALL sub_0726             ; 096B ПВ
    RET                       ; 096D ВВ

; Traced | reads $05,$07,$18 | writes $05,$07
sub_096E:
    ADD.H [A0]                ; 096E +С(А)
    ADDI $07                  ; 096F +С
    BW1 branch_0979           ; 0971 УП1
    ADD.H [A0]                ; 0973 +С(А)
    ADDK 1                    ; 0974 +К
    ST.H [A0]                 ; 0975 ↑С(А)
    ST.L [A0]                 ; 0976 ↑М(А)
    JMP loop_096B             ; 0977 БП

branch_0979:
    CALL sub_0707             ; 0979 ПВ
    RET                       ; 097B ВВ

branch_097C:
    DISPATCH $08              ; 097C ПК ?
    .byte $C7                 ; 097E unclassified

; Traced | reads $1A | writes $20
store_b0_097F:
    ST B0                     ; 097F ↑В
    PAGE                      ; 0980 УСМ
    CALL sub_0995             ; 0981 ПВ
    BNW1 branch_0988          ; 0983 УП0
    CALL store_b2_086C        ; 0985 ПВ
    RET                       ; 0987 ВВ

branch_0988:
    CALL sub_08F3             ; 0988 ПВ
    ADD.L A2                  ; 098A +МА
    ADDI $08                  ; 098B +С
    BW1 branch_0992           ; 098D УП1
    CALL sub_0707             ; 098F ПВ
    RET                       ; 0991 ВВ

branch_0992:
    CALL sub_096E             ; 0992 ПВ
    RET                       ; 0994 ВВ

; Traced | reads $07,$22
sub_0995:
    ADD B2                    ; 0995 +В
    XORI $40                  ; 0996 ДС
    BNW1 branch_099E          ; 0998 УП0
    ADD [$07]                 ; 099A +Я
    XORI $00                  ; 099C ДС

branch_099E:
    RET                       ; 099E ВВ

; Traced | reads $1A,$5B | writes $21
sub_099F:
    ADD [$5B]                 ; 099F +Я
    CALL store_a2_0775        ; 09A1 ПВ
    ADDI $07                  ; 09A3 +С
    SUB.H A2                  ; 09A5 −СА
    ST B1                     ; 09A6 ↑В
    RET                       ; 09A7 ВВ
    .byte $93, $20, $04, $2D, $B0, $30, $07, $D6 ; 09A8 unclassified
    .byte $23, $57, $31, $01, $4D, $3B ; 09B0 unclassified

; Traced | reads $2F
sub_09B6:
    ADD BF                    ; 09B6 +В
    XORI $20                  ; 09B7 ДС
    BW1 branch_09BE           ; 09B9 УП1
    ADD BF                    ; 09BB +В
    XORI $21                  ; 09BC ДС

branch_09BE:
    RET                       ; 09BE ВВ

; Traced | reads $1E
sub_09BF:
    ADD A6                    ; 09BF +А
    ADDI $F4                  ; 09C0 +С
    DISPATCH $08              ; 09C2 ПК
    .byte lo(case_0873)       ; 09C4 dispatch offsets
    .byte $61, $7A            ; 09C5 unclassified

; Traced | writes $23
sub_09C7:
    PAGE                      ; 09C7 УСМ
    CALL begin_long_clear     ; 09C8 ПВ
    CALL sub_071E             ; 09CA ПВ
    ST B3                     ; 09CC ↑В
    RET                       ; 09CD ВВ

; Traced | reads $1B
case_09CE:
    ADD.L A3                  ; 09CE +МА
    XORI $04                  ; 09CF ДС
    BW1 branch_09D6           ; 09D1 УП1
    DISPATCH $07              ; 09D3 ПК ?
    .byte $D6                 ; 09D5 unclassified

branch_09D6:
    RET                       ; 09D6 ВВ
    .byte $00, $D1, $07, $25, $22, $40, $C2, $2F ; 09D7 unclassified
    .byte $A8                 ; 09DF unclassified

; Traced | reads $22 | writes $1A
sub_09E0:
    ADD B2                    ; 09E0 +В
    ST A2                     ; 09E1 ↑А
    PAGE                      ; 09E2 УСМ
    RET                       ; 09E3 ВВ

; Traced | reads $23 | writes $22
sub_09E4:
    ADD B3                    ; 09E4 +В
    ST B2                     ; 09E5 ↑В
    PAGE                      ; 09E6 УСМ
    RET                       ; 09E7 ВВ
    .byte $27, $C0, $23, $09, $29, $15, $5B, $3B ; 09E8 unclassified
    .byte $38                 ; 09F0 unclassified

; Traced | reads $20,$45 | writes $20
store_b0_09F1:
    ST B0                     ; 09F1 ↑В
    ADD [$45]                 ; 09F2 +Я
    XORI $06                  ; 09F4 ДС
    BNW1 branch_09FC          ; 09F6 УП0
    ADD B0                    ; 09F8 +В ?
    CALL store_b0_0C18        ; 09F9 ПВ ?
    RET                       ; 09FB ВВ ?

branch_09FC:
    ADD B0                    ; 09FC +В
    CALL store_b6_0CAE        ; 09FD ПВ
    RET                       ; 09FF ВВ
