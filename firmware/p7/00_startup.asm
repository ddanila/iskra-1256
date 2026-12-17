; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0000

; observed · Cold start in circuit boot
; Traced | reads 5 addresses | writes 234 addresses
power_on:
    ST A0                     ; 0000 ↑А
    SUBK.ST 1                 ; 0001 −К↑
    PAGE                      ; 0002 УСМ

; observed · Walk [A0] until the W2 loop ends
clear_first_page:
    ST [A0]                   ; 0003 ↑(А)
    ADD A0                    ; 0004 +А
    SUBK.ST 1                 ; 0005 −К↑
    BW2 clear_first_page      ; 0006 УП2

; observed · Select page from BD and test via [A1]
probe_ram_page:
    SUBK 1                    ; 0008 −К
    ADD BD                    ; 0009 +В
    PAGE                      ; 000A УСМ
    SUBK 1                    ; 000B −К
    ST [A1]                   ; 000C ↑(А)
    ADD [A1]                  ; 000D +(А)
    ADDK 1                    ; 000E +К
    BW2 record_ram_limit      ; 000F УП2
    ADDI $F0                  ; 0011 +С
    ADD BD                    ; 0013 +В
    ST BD                     ; 0014 ↑В
    JMP probe_ram_page        ; 0015 БП

; observed · Store BD in $50 before initialization
record_ram_limit:
    ADD BD                    ; 0017 +В
    ST [ram_limit]            ; 0018 ↑Я
    CALL store_ef_02E2        ; 001A ПВ
    BANK                      ; 001C УСП
    CALL sub_27F9             ; 001D ПВ
    ADDI $08                  ; 001F +С
    ST A0                     ; 0021 ↑А
    ADD A0                    ; 0022 +А
    ST [$41]                  ; 0023 ↑Я
    ADD A0                    ; 0025 +А
    ST [$43]                  ; 0026 ↑Я
    BANK                      ; 0028 УСП
    CALL sub_3CF9             ; 0029 ПВ
    ADD A0                    ; 002B +А
    ST [$5D]                  ; 002C ↑Я
    ADD A0                    ; 002E +А
    ST [$61]                  ; 002F ↑Я
    ADDI $40                  ; 0031 +С
    ST [$3F]                  ; 0033 ↑Я
    ADDI $40                  ; 0035 +С
    ST [$44]                  ; 0037 ↑Я
    ADDI $88                  ; 0039 +С
    ST [$42]                  ; 003B ↑Я
    ADDI $88                  ; 003D +С
    ST [$5E]                  ; 003F ↑Я
    ADDI $05                  ; 0041 +С
    ST [$40]                  ; 0043 ↑Я
    ADDI $05                  ; 0045 +С
    ST [$65]                  ; 0047 ↑Я
    ADDI $20                  ; 0049 +С
    ST [$3E]                  ; 004B ↑Я
    ADDK 1                    ; 004D +К
    ST [$62]                  ; 004E ↑Я
    ADDK 1                    ; 0050 +К
    ST [$63]                  ; 0051 ↑Я
    ADDK 1                    ; 0053 +К
    ST [$64]                  ; 0054 ↑Я
    ADDI $14                  ; 0056 +С
    ST [$76]                  ; 0058 ↑Я
    ADDK 3                    ; 005A +К
    ST B1                     ; 005B ↑В
    CALL sub_0794             ; 005C ПВ
    CALL reset_line           ; 005E ПВ

; Traced | reads $1D
sub_0060:
    BANK                      ; 0060 УСП
    CALL sub_31F9             ; 0061 ПВ
    ADD A5                    ; 0063 +А
    XORI $2C                  ; 0064 ДС
    BW1 branch_00E4           ; 0066 УП1
    CALL call_1E93_057D       ; 0068 ПВ
    CALL sub_16F7             ; 006A ПВ
    BANK                      ; 006C УСП
    CALL end_check            ; 006D ПВ

; Traced | reads $2F,$35,$36 | writes $1B,$1F,$2D
call_0CF6_006F:
    CALL sub_0CF6             ; 006F ПВ
    ADD BF                    ; 0071 +В
    SUBK 1                    ; 0072 −К
    BW2 branch_0076           ; 0073 УП2
    ADDK 2                    ; 0075 +К

branch_0076:
    ST.H A3                   ; 0076 ↑СА
    CALL sub_1E90             ; 0077 ПВ
    CALL sub_1400             ; 0079 ПВ
    CALL store_a7_1E93        ; 007B ПВ
    CALL call_00B4_19D7       ; 007D ПВ
    ADD [position_low]        ; 007F +Я
    ST A7                     ; 0081 ↑А
    ADD [position_page]       ; 0082 +Я
    ST BD                     ; 0084 ↑В

; Traced | writes $EF
store_ef_0085:
    ST [$EF]                  ; 0085 ↑Я
    CALL sub_05F5             ; 0087 ПВ

; Traced | reads $1F,$2D | writes $48,$51
call_16F7_0089:
    CALL sub_16F7             ; 0089 ПВ
    ADD A7                    ; 008B +А
    ST [$48]                  ; 008C ↑Я
    ADD BD                    ; 008E +В
    ST [$51]                  ; 008F ↑Я
    RET                       ; 0091 ВВ

; Traced | reads $19,$35,$36 | writes $19,$2A,$2C
call_1E90_0092:
    CALL sub_1E90             ; 0092 ПВ
    CALL call_1395_0DBA       ; 0094 ПВ
    CALL call_076E_17D5       ; 0096 ПВ
    CALL sub_07CC             ; 0098 ПВ
    ADD [position_low]        ; 009A +Я
    ST BC                     ; 009C ↑В
    ADD [position_page]       ; 009D +Я
    ST BA                     ; 009F ↑В
    ADD A1                    ; 00A0 +А
    ADDK.ST 1                 ; 00A1 +К↑

; Traced
sub_00A2:
    BANK                      ; 00A2 УСП
    CALL edit_entry           ; 00A3 ПВ

; Traced | reads $2D | writes $5F,$73
store_73_00A5:
    ST [$73]                  ; 00A5 ↑Я
    ADD BD                    ; 00A7 +В
    ST [$5F]                  ; 00A8 ↑Я
    RET                       ; 00AA ВВ

; Traced | reads $5F,$73 | writes $2D
sub_00AB:
    ADD [$5F]                 ; 00AB +Я
    ST BD                     ; 00AD ↑В
    ADD [$73]                 ; 00AE +Я
    RET                       ; 00B0 ВВ

; Traced | reads $50 | writes $2D
sub_00B1:
    ADD [ram_limit]           ; 00B1 +Я
    ST BD                     ; 00B3 ↑В

; Traced | reads $3A
call_139B_00B4:
    CALL sub_139B             ; 00B4 ПВ
    ADD [$3A]                 ; 00B6 +Я
    SUBK 1                    ; 00B8 −К
    BW2 branch_00BC           ; 00B9 УП2
    RET                       ; 00BB ВВ

branch_00BC:
    CALL sub_13DC             ; 00BC ПВ ?

; Static candidate
sub_00BE:
    ADD B3                    ; 00BE +В ?
    ANDI sign_bit             ; 00BF ∧ ?
    ADD BF                    ; 00C1 +В ?
    ADDK 1                    ; 00C2 +К ?
    ST B3                     ; 00C3 ↑В ?
    RET                       ; 00C4 ВВ ?

; Traced | reads $2D
sub_00C5:
    ADD BD                    ; 00C5 +В
    XORI $01                  ; 00C6 ДС
    RET                       ; 00C8 ВВ

; Traced | reads $19,$23 | writes $19,$1E,$23
sub_00C9:
    BANK                      ; 00C9 УСП
    CALL sub_3DA0             ; 00CA ПВ
    ADD A1                    ; 00CC +А
    ST B3                     ; 00CD ↑В
    BANK                      ; 00CE УСП
    CALL read_count           ; 00CF ПВ
    ST A6                     ; 00D1 ↑А
    ADD B3                    ; 00D2 +В
    ST A1                     ; 00D3 ↑А
    BANK                      ; 00D4 УСП
    CALL sub_3DAD             ; 00D5 ПВ
    RET                       ; 00D7 ВВ
    .byte $3F, $3F            ; 00D8 unclassified

; Static candidate
sub_00DA:
    BANK                      ; 00DA УСП ?
    CALL call_29F4_30FA       ; 00DB ПВ ?
    ADD.L A4                  ; 00DD +МА ?
    XORI $01                  ; 00DE ДС ?
    BW1 branch_00E8           ; 00E0 УП1 ?
    CALL sub_13BD             ; 00E2 ПВ ?

branch_00E4:
    CALL sub_1529             ; 00E4 ПВ ?
    PAGE                      ; 00E6 УСМ ?
    PAGE                      ; 00E7 УСМ ?

branch_00E8:
    CALL sub_13BE             ; 00E8 ПВ ?

; Traced
call_018D_00EA:
    CALL call_02E4_018D       ; 00EA ПВ

; Traced
call_01BC_00EC:
    CALL call_0CF6_01BC       ; 00EC ПВ

; Traced
call_0598_00EE:
    CALL call_0CF6_0598       ; 00EE ПВ

; Traced
call_06D1_00F0:
    CALL call_0CF6_06D1       ; 00F0 ПВ

; Traced
call_0195_00F2:
    CALL call_0914_0195       ; 00F2 ПВ

; Traced
call_1ACA_00F4:
    CALL sub_1ACA             ; 00F4 ПВ
    CALL call_1E46_1C24       ; 00F6 ПВ
    RET                       ; 00F8 ВВ
    .byte $13, $57, $03, $7C, $3B, $00, $00 ; 00F9 unclassified

.org $0100

; observed · Reset vector in circuit boot
; Traced | writes $45,$7E,$7F
reset_line:
    ADDI $40                  ; 0100 +С
    ST [$45]                  ; 0102 ↑Я
    ADDI $05                  ; 0104 +С
    ST [output_device]        ; 0106 ↑Я
    ADDK 1                    ; 0108 +К
    ST [$7E]                  ; 0109 ↑Я
    CALL sub_02C7             ; 010B ПВ
    JMP call_1E90_01C1        ; 010D БП

; Traced | reads $22,$72,$FF | writes $22,$FE,$FF
sub_010F:
    ADD [$72]                 ; 010F +Я
    SUBK 1                    ; 0111 −К
    BW2 branch_012A           ; 0112 УП2
    ADDI $09                  ; 0114 +С
    SUB B2                    ; 0116 −В
    ST B2                     ; 0117 ↑В

loop_0118:
    ADDK 1                    ; 0118 +К

loop_0119:
    ST [$FE]                  ; 0119 ↑Я
    SUB B2                    ; 011B −В
    BW2 branch_012D           ; 011C УП2
    ADD B2                    ; 011E +В
    SUBK.ST 1                 ; 011F −К↑
    ADD [$FF]                 ; 0120 +Я
    ADD [$FF]                 ; 0122 +Я
    ST [$FF]                  ; 0124 ↑Я
    BW2 loop_0118             ; 0126 УП2
    JMP loop_0119             ; 0128 БП ?

branch_012A:
    CALL save_work_position   ; 012A ПВ ?
    RET                       ; 012C ВВ ?

branch_012D:
    CALL sub_180D             ; 012D ПВ

; Traced | reads $1E,$28 | writes $76,$8B
call_16F0_012F:
    CALL save_work_position   ; 012F ПВ
    ADD B8                    ; 0131 +В
    ST [$8B]                  ; 0132 ↑Я
    ADD A6                    ; 0134 +А
    ST [$76]                  ; 0135 ↑Я
    RET                       ; 0137 ВВ

; Traced | reads $1D
sub_0138:
    ADD A5                    ; 0138 +А
    XORI $1D                  ; 0139 ДС
    BNW1 branch_0143          ; 013B УП0

loop_013D:
    CALL call_0914_12EF       ; 013D ПВ
    BNW1 loop_013D            ; 013F УП0
    CALL previous_program_byte ; 0141 ПВ

branch_0143:
    RET                       ; 0143 ВВ

; Traced | reads $25,$3F,$49 | writes $18,$25
sub_0144:
    ADD [$3F]                 ; 0144 +Я
    ST B5                     ; 0146 ↑В
    SUB B5                    ; 0147 −В
    BW2 branch_014F           ; 0148 УП2
    ADD [$49]                 ; 014A +Я
    SUBK 1                    ; 014C −К
    ST A0                     ; 014D ↑А
    RET                       ; 014E ВВ

branch_014F:
    ADD [$49]                 ; 014F +Я ?
    ST B5                     ; 0151 ↑В ?
    SUB B5                    ; 0152 −В ?
    BW2 branch_0158           ; 0153 УП2 ?
    SUBK 1                    ; 0155 −К ?
    ST A0                     ; 0156 ↑А ?
    RET                       ; 0157 ВВ ?

branch_0158:
    CALL sub_13DD             ; 0158 ПВ ?

; Traced | reads $76,$8B | writes $1E,$28
call_10D6_015A:
    CALL call_16F7_10D6       ; 015A ПВ
    ADD [$8B]                 ; 015C +Я
    ST B8                     ; 015E ↑В
    ADD [$76]                 ; 015F +Я
    ST A6                     ; 0161 ↑А
    RET                       ; 0162 ВВ
    .byte $3F, $3F, $3F, $3F  ; 0163 unclassified

; Static candidate
sub_0167:
    ADDK 1                    ; 0167 +К ?
    ST.L A4                   ; 0168 ↑МА ?
    CALL sub_00DA             ; 0169 ПВ ?

; Traced | reads $52
sub_016B:
    ADD [$52]                 ; 016B +Я
    ADDK 1                    ; 016D +К
    BW2 sub_0174              ; 016E УП2
    CALL sub_0712             ; 0170 ПВ ?
    CALL sub_00A2             ; 0172 ПВ ?

; Traced | reads 5 addresses | writes 5 addresses
sub_0174:
    ADD A7                    ; 0174 +А
    ST B2                     ; 0175 ↑В
    ADD BC                    ; 0176 +В
    ST A7                     ; 0177 ↑А
    ADD BA                    ; 0178 +В
    ST BD                     ; 0179 ↑В
    ADD [ram_limit]           ; 017A +Я
    ST [$51]                  ; 017C ↑Я
    ST [$48]                  ; 017E ↑Я
    CALL previous_program_byte ; 0180 ПВ
    ADD.L A5                  ; 0182 +МА
    DISPATCH $00              ; 0183 ПК
    .byte lo(call_018D_00EA), lo(call_01BC_00EC), lo(call_0598_00EE), lo(call_06D1_00F0), lo(call_0CF6_006F), lo(call_1E90_0092), lo(call_0195_00F2) ; 0185 dispatch offsets
    .byte $A5                 ; 018C unclassified

; Traced
call_02E4_018D:
    CALL store_bc_02E4        ; 018D ПВ
    CALL store_a0_0666        ; 018F ПВ
    CALL sub_0D84             ; 0191 ПВ
    JMP sub_01CC              ; 0193 БП

; Traced | reads $1D,$35,$36,$81 | writes $7A,$7B,$81
call_0914_0195:
    CALL previous_program_byte ; 0195 ПВ
    SUB A5                    ; 0197 −А
    ST [$81]                  ; 0198 ↑Я
    CALL sub_1E90             ; 019A ПВ
    CALL call_1395_0DBA       ; 019C ПВ
    ADD [position_low]        ; 019E +Я
    ST [$7A]                  ; 01A0 ↑Я
    ADD [position_page]       ; 01A2 +Я
    ST [$7B]                  ; 01A4 ↑Я

loop_01A6:
    ADD [$81]                 ; 01A6 +Я
    ADDK.ST 1                 ; 01A8 +К↑
    BW2 branch_01B6           ; 01A9 УП2
    CALL sub_1395             ; 01AB ПВ ?
    ADD [$3A]                 ; 01AD +Я ?
    SUBK 1                    ; 01AF −К ?
    BW2 branch_01B6           ; 01B0 УП2 ?
    CALL save_program_position ; 01B2 ПВ ?
    JMP loop_01A6             ; 01B4 БП ?

branch_01B6:
    CALL sub_07CC             ; 01B6 ПВ
    CALL sub_10E5             ; 01B8 ПВ
    JMP sub_01CC              ; 01BA БП

; Traced
call_0CF6_01BC:
    CALL sub_0CF6             ; 01BC ПВ
    PAGE                      ; 01BE УСМ
    PAGE                      ; 01BF УСМ
    PAGE                      ; 01C0 УСМ

; Traced | reads $2D | writes $37,$38
call_1E90_01C1:
    CALL sub_1E90             ; 01C1 ПВ
    CALL increment_line_number ; 01C3 ПВ
    ADD BD                    ; 01C5 +В
    ST [$38]                  ; 01C6 ↑Я
    ST [$37]                  ; 01C8 ↑Я
    CALL sub_07CC             ; 01CA ПВ

; Traced
sub_01CC:
    BANK                      ; 01CC УСП
    CALL prompt_continue      ; 01CD ПВ

loop_01CF:
    CALL save_program_position ; 01CF ПВ ?
    CALL increment_line_number ; 01D1 ПВ ?

; Static candidate
sub_01D3:
    ADD [$45]                 ; 01D3 +Я ?
    ST [$71]                  ; 01D5 ↑Я ?
    ADD [output_device]       ; 01D7 +Я ?
    ST [$72]                  ; 01D9 ↑Я ?
    ADD [$40]                 ; 01DB +Я ?
    ST [output_device]        ; 01DD ↑Я ?
    ADD [$44]                 ; 01DF +Я ?
    ST [$45]                  ; 01E1 ↑Я ?
    CALL call_17D5_0760       ; 01E3 ПВ ?
    ADD [$71]                 ; 01E5 +Я ?
    ST [$45]                  ; 01E7 ↑Я ?
    ADD [$72]                 ; 01E9 +Я ?
    ST [output_device]        ; 01EB ↑Я ?
    CALL sub_1395             ; 01ED ПВ ?
    ADD [$3A]                 ; 01EF +Я ?
    SUBK 1                    ; 01F1 −К ?
    BW2 branch_01F6           ; 01F2 УП2 ?
    JMP loop_01CF             ; 01F4 БП ?

branch_01F6:
    CALL increment_line_number ; 01F6 ПВ ?
    JMP sub_01CC              ; 01F8 БП ?
    .byte $3F, $3F, $31, $16, $EF, $3B ; 01FA unclassified
