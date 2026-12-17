; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3000

; Traced | reads $68
sub_3000:
    ADD [$68]                 ; 3000 +Я
    ANDI $03                  ; 3002 ∧
    BNW1 branch_3007          ; 3004 УП0
    RET                       ; 3006 ВВ

branch_3007:
    CALL call_2F8E_29F4       ; 3007 ПВ ?
    CALL entry_23CD           ; 3009 ПВ ?

; Traced | reads 8 addresses | writes 7 addresses
store_a0_300B:
    ST A0                     ; 300B ↑А
    ADD [$60]                 ; 300C +Я
    ST B4                     ; 300E ↑В
    ADD [$6B]                 ; 300F +Я
    ST A0                     ; 3011 ↑А
    ADD.L A0                  ; 3012 +МА
    ST B5                     ; 3013 ↑В
    ST [$68]                  ; 3014 ↑Я
    ADD BD                    ; 3016 +В
    SUB B3                    ; 3017 −В
    ST B3                     ; 3018 ↑В
    ADD A7                    ; 3019 +А
    SUB A2                    ; 301A −А
    ST A2                     ; 301B ↑А
    BW2 branch_3081           ; 301C УП2
    ADD B3                    ; 301E +В
    SUBK.ST 1                 ; 301F −К↑

loop_3020:
    ST A1                     ; 3020 ↑А
    ADD B4                    ; 3021 +В
    ADD B4                    ; 3022 +В
    ST A0                     ; 3023 ↑А
    ADD A0                    ; 3024 +А
    ADD A0                    ; 3025 +А
    ST A0                     ; 3026 ↑А
    ADD.H A0                  ; 3027 +СА
    DISPATCH $30              ; 3028 ПК
    .byte lo(case_303D), lo(store_a1_3072), lo(call_3300_305E), lo(case_3058) ; 302A dispatch offsets
    .byte $67, $72, $58, $58  ; 302E unclassified
    .byte lo(case_304C)       ; 3032 dispatch offsets
    .byte $4C, $58, $58, $58, $58, $58, $58, $13 ; 3033 unclassified
    .byte $EE, $3B            ; 303B unclassified

; Traced | reads $24,$25,$2E | writes $1C,$2E
case_303D:
    SUB B5                    ; 303D −В
    BNW1 branch_3050          ; 303E УП0
    ADDI $0D                  ; 3040 +С
    ST BE                     ; 3042 ↑В
    ADD BE                    ; 3043 +В
    ST A4                     ; 3044 ↑А
    ADD B4                    ; 3045 +В
    BANK                      ; 3046 УСП
    CALL device_io_11AA       ; 3047 ПВ
    CALL device_io_3161       ; 3049 ПВ
    RET                       ; 304B ВВ

; Traced | reads $25
case_304C:
    ADD B5                    ; 304C +В
    DISPATCH $30              ; 304D ПК
    .byte lo(call_31CC_306F)  ; 304F dispatch offsets

branch_3050:
    SUB.L A2                  ; 3050 −МА ?
    SUB.L A5                  ; 3051 −МА ?
    CALL sub_3198             ; 3052 ПВ ?
    RET                       ; 3054 ВВ ?

loop_3055:
    CALL store_a0_3190        ; 3055 ПВ ?
    RET                       ; 3057 ВВ ?

; Traced | reads $25
case_3058:
    ADD B5                    ; 3058 +В
    DISPATCH $30              ; 3059 ПК
    .byte $61                 ; 305B unclassified
    .byte lo(call_3100_3064)  ; 305C dispatch offsets
    .byte $55                 ; 305D unclassified

; Traced
call_3300_305E:
    CALL tape_select          ; 305E ПВ
    RET                       ; 3060 ВВ
    .byte $11, $57, $3B       ; 3061 unclassified

; Traced
call_3100_3064:
    CALL sub_3100             ; 3064 ПВ
    RET                       ; 3066 ВВ
    .byte $F0, $85, $20, $01, $2C, $55, $2F, $78 ; 3067 unclassified

; Traced
call_31CC_306F:
    CALL sub_31CC             ; 306F ПВ
    RET                       ; 3071 ВВ

; Traced | reads $24,$25,$2E | writes $19,$1C,$2E
store_a1_3072:
    ST A1                     ; 3072 ↑А
    ADD B5                    ; 3073 +В
    XORI $01                  ; 3074 ДС
    BNW1 loop_3055            ; 3076 УП0
    ADDI $09                  ; 3078 +С
    ST BE                     ; 307A ↑В
    ADD BE                    ; 307B +В
    ST A4                     ; 307C ↑А
    ADD B4                    ; 307D +В
    CALL select_output        ; 307E ПВ

loop_3080:
    RET                       ; 3080 ВВ

branch_3081:
    SUB A2                    ; 3081 −А
    BW2 branch_3086           ; 3082 УП2
    JMP loop_3020             ; 3084 БП

branch_3086:
    SUB B3                    ; 3086 −В
    BW2 loop_3080             ; 3087 УП2
    JMP loop_3020             ; 3089 БП

; Traced | reads $18,$24,$25 | writes $18,$25,$2E
store_b5_308B:
    ST B5                     ; 308B ↑В
    ST B5                     ; 308C ↑В

loop_308D:
    CALL call_32E6_33B7       ; 308D ПВ
    SUB.L A0                  ; 308F −МА
    BNW1 branch_30AB          ; 3090 УП0
    ADD B5                    ; 3092 +В
    ADDI $9F                  ; 3093 +С
    BW2 branch_30A0           ; 3095 УП2
    ST BE                     ; 3097 ↑В
    ADDK 1                    ; 3098 +К
    ST A0                     ; 3099 ↑А
    CALL sub_32D7             ; 309A ПВ
    ADD B5                    ; 309C +В
    ADDK.ST 1                 ; 309D +К↑
    JMP loop_308D             ; 309E БП

branch_30A0:
    ST B5                     ; 30A0 ↑В
    SUB B4                    ; 30A1 −В
    BW2 branch_30C1           ; 30A2 УП2
    ADD B4                    ; 30A4 +В ?
    ADDI $A0                  ; 30A5 +С ?
    BW2 branch_30B6           ; 30A7 УП2 ?
    JMP branch_30B8           ; 30A9 БП ?

branch_30AB:
    ST B5                     ; 30AB ↑В ?
    ADD B4                    ; 30AC +В ?
    ADDK.ST 1                 ; 30AD +К↑ ?
    BW2 branch_30B2           ; 30AE УП2 ?
    JMP loop_308D             ; 30B0 БП ?

branch_30B2:
    SUBK 1                    ; 30B2 −К ?
    ST B4                     ; 30B3 ↑В ?
    JMP loop_308D             ; 30B4 БП ?

branch_30B6:
    ADDI $07                  ; 30B6 +С ?

branch_30B8:
    ADDI $07                  ; 30B8 +С ?
    ST B5                     ; 30BA ↑В ?

loop_30BB:
    CALL sub_32CB             ; 30BB ПВ ?
    ADD B5                    ; 30BD +В ?
    SUBK.ST 1                 ; 30BE −К↑ ?
    BW2 loop_30BB             ; 30BF УП2 ?

branch_30C1:
    RET                       ; 30C1 ВВ

; observed · Buffered output source
; Traced | reads $1A,$23 | writes $19,$1A,$23
fetch_buffer_byte:
    CALL sub_31FC             ; 30C2 ПВ
    BANK                      ; 30C4 УСП
    CALL sub_0BC2             ; 30C5 ПВ
    ADD A2                    ; 30C7 +А
    SUBK.ST 1                 ; 30C8 −К↑
    BW2 branch_30CF           ; 30C9 УП2
    ADD B3                    ; 30CB +В
    SUBK.ST 1                 ; 30CC −К↑
    BW2 branch_30DA           ; 30CD УП2

branch_30CF:
    ADD A2                    ; 30CF +А
    ADD B3                    ; 30D0 +В
    BW2 branch_30DA           ; 30D1 УП2
    ADD A2                    ; 30D3 +А
    ADD B3                    ; 30D4 +В
    XORI $00                  ; 30D5 ДС
    BNW1 branch_30DA          ; 30D7 УП0
    ADDK 1                    ; 30D9 +К

branch_30DA:
    ST.L A1                   ; 30DA ↑МА
    RET                       ; 30DB ВВ

; Traced | reads 5 addresses | writes 1285 addresses
sub_30DC:
    ADD BD                    ; 30DC +В
    PAGE                      ; 30DD УСМ
    ADD A5                    ; 30DE +А
    ST [A7]                   ; 30DF ↑(А)
    BANK                      ; 30E0 УСП
    CALL sub_0BC2             ; 30E1 ПВ
    ADD A2                    ; 30E3 +А
    SUBK 3                    ; 30E4 −К
    BW2 branch_30EC           ; 30E5 УП2
    ADD B3                    ; 30E7 +В
    SUBK 1                    ; 30E8 −К
    BW2 branch_30ED           ; 30E9 УП2
    ADDK 1                    ; 30EB +К

branch_30EC:
    ST.L A1                   ; 30EC ↑МА

branch_30ED:
    ADD A2                    ; 30ED +А
    SUBK.ST 1                 ; 30EE −К↑

; Traced | reads $23 | writes $23
sub_30EF:
    BW2 branch_30F9           ; 30EF УП2
    ADD B3                    ; 30F1 +В
    SUBK.ST 1                 ; 30F2 −К↑
    RET                       ; 30F3 ВВ
    .byte $13, $EE, $3B, $13, $EE ; 30F4 unclassified

branch_30F9:
    RET                       ; 30F9 ВВ

; Static candidate
call_29F4_30FA:
    CALL call_2F8E_29F4       ; 30FA ПВ ?
    ST [$66]                  ; 30FC ↑Я ?
    RET                       ; 30FE ВВ ?
    .byte $00                 ; 30FF unclassified

.org $3100

; Traced | reads $19,$24,$2E | writes $1C,$2E
sub_3100:
    ADD B4                    ; 3100 +В
    BANK                      ; 3101 УСП
    CALL device_io_11AA       ; 3102 ПВ
    ADDI $08                  ; 3104 +С
    ST A4                     ; 3106 ↑А
    ADDI $0A                  ; 3107 +С
    ST BE                     ; 3109 ↑В

loop_310A:
    CALL store_a0_3123        ; 310A ПВ
    ADD A1                    ; 310C +А
    SUBK 1                    ; 310D −К
    BW2 return_3140           ; 310E УП2
    CALL fetch_buffer_byte    ; 3110 ПВ
    ADD A1                    ; 3112 +А
    SUBK 1                    ; 3113 −К
    BW2 branch_311E           ; 3114 УП2
    CALL send_buffer_byte     ; 3116 ПВ
    ST A4                     ; 3118 ↑А
    ADDI $09                  ; 3119 +С
    ST A4                     ; 311B ↑А
    JMP loop_310A             ; 311C БП

branch_311E:
    ADD BE                    ; 311E +В
    ST A4                     ; 311F ↑А
    CALL send_buffer_byte     ; 3120 ПВ
    RET                       ; 3122 ВВ

; Traced | writes $18 | devices $01,$0C
store_a0_3123:
    ST A0                     ; 3123 ↑А
    ADDK 4                    ; 3124 +К

; observed · Poll selected device
query_output_status:
    IO                        ; 3125 Вызов
    ST A0                     ; 3126 ↑А
    BNW1 branch_31F6          ; 3127 УП0

; Traced | reads $18 | writes $1D
sub_3129:
    XCHG                      ; 3129 Обмен
    ST A5                     ; 312A ↑А
    ADD.L A0                  ; 312B +МА
    DISPATCH $31              ; 312C ПК
    .byte $36                 ; 312E unclassified
    .byte lo(store_a0_3123), lo(return_3140) ; 312F dispatch offsets
    .byte $39, $36, $36, $36, $41, $31, $13, $C5 ; 3131 unclassified
    .byte $D0, $24, $68, $22, $01, $25, $68 ; 3139 unclassified

; Traced
return_3140:
    RET                       ; 3140 ВВ
    .byte $F1, $5C, $3B       ; 3141 unclassified

; observed · Transfer A5 via XCHG and A4, CRT or printer
; Traced | reads $18,$1C,$1D | writes $18 | devices $05,$0C
send_buffer_byte:
    ADD A5                    ; 3144 +А
    XCHG                      ; 3145 Обмен
    ST A0                     ; 3146 ↑А
    ADD A4                    ; 3147 +А
    IO                        ; 3148 Вызов
    ST A0                     ; 3149 ↑А
    BNW1 branch_31F6          ; 314A УП0
    ADD.L A0                  ; 314C +МА
    DISPATCH $31              ; 314D ПК
    .byte $36, $40            ; 314F unclassified
    .byte lo(return_3140)     ; 3151 dispatch offsets
    .byte $39, $36, $36, $36, $41, $84, $31, $11 ; 3152 unclassified
    .byte $AA, $23, $0C, $F4, $23, $0E, $CE ; 315A unclassified

; Traced | reads 5 addresses | writes $18,$1C | devices $01,$20
device_io_3161:
    ADD B3                    ; 3161 +В
    SUBK 1                    ; 3162 −К
    BW2 loop_316B             ; 3163 УП2
    ADD A2                    ; 3165 +А
    SUBK 2                    ; 3166 −К
    BW2 loop_316B             ; 3167 УП2
    JMP branch_3186           ; 3169 БП

loop_316B:
    ST A0                     ; 316B ↑А
    ADD A4                    ; 316C +А
    IO                        ; 316D Вызов
    ST A0                     ; 316E ↑А
    BNW1 branch_31F6          ; 316F УП0
    CALL sub_3129             ; 3171 ПВ
    ADD A1                    ; 3173 +А
    SUBK 1                    ; 3174 −К
    BW2 loop_318D             ; 3175 УП2
    CALL sub_30DC             ; 3177 ПВ
    ADD A1                    ; 3179 +А
    SUBK 1                    ; 317A −К
    BW2 branch_3186           ; 317B УП2
    ADDI $0D                  ; 317D +С
    ST A4                     ; 317F ↑А
    JMP loop_316B             ; 3180 БП

; Traced | reads $2E | writes $18,$2E | devices $01,$20
device_io_3182:
    ADDK 2                    ; 3182 +К
    ADDI $0C                  ; 3183 +С
    ST BE                     ; 3185 ↑В

branch_3186:
    ADD BE                    ; 3186 +В
    IO                        ; 3187 Вызов
    ST A0                     ; 3188 ↑А
    BNW1 branch_31F6          ; 3189 УП0
    CALL sub_3129             ; 318B ПВ

loop_318D:
    CALL sub_30DC             ; 318D ПВ
    RET                       ; 318F ВВ

; Static candidate
store_a0_3190:
    ST A0                     ; 3190 ↑А ?
    ADD [$68]                 ; 3191 +Я ?
    ORI $02                   ; 3193 ∨ ?
    ST [$68]                  ; 3195 ↑Я ?
    RET                       ; 3197 ВВ ?

; Static candidate
sub_3198:
    ADD B4                    ; 3198 +В ?
    BANK                      ; 3199 УСП ?
    CALL device_io_11AA       ; 319A ПВ ?
    ST A1                     ; 319C ↑А ?
    ST B5                     ; 319D ↑В ?
    ST BF                     ; 319E ↑В ?
    CALL store_a0_3123        ; 319F ПВ ?
    ADD A1                    ; 31A1 +А ?
    SUBK 1                    ; 31A2 −К ?
    BW2 return_3140           ; 31A3 УП2 ?
    CALL fetch_buffer_byte    ; 31A5 ПВ ?
    ADD A1                    ; 31A7 +А ?
    SUBK 1                    ; 31A8 −К ?
    BW2 branch_31C3           ; 31A9 УП2 ?

loop_31AB:
    ADD B5                    ; 31AB +В ?
    DISPATCH $31              ; 31AC ПК ?
    .byte $B0, $B7, $23, $08, $F4, $6C, $C5, $2F ; 31AE unclassified
    .byte $BB, $23, $0A, $F4, $C5, $11, $44, $F0 ; 31B6 unclassified
    .byte $8F, $30, $31, $9F, $40 ; 31BE unclassified

branch_31C3:
    ADD BF                    ; 31C3 +В ?
    ADDK.ST 1                 ; 31C4 +К↑ ?
    JMP loop_31AB             ; 31C5 БП ?

loop_31C7:
    ADD B5                    ; 31C7 +В
    DISPATCH $31              ; 31C8 ПК
    .byte $83                 ; 31CA unclassified
    .byte lo(device_io_3182)  ; 31CB dispatch offsets

; Traced | reads $24,$25 | writes $25
sub_31CC:
    ADD B4                    ; 31CC +В
    BANK                      ; 31CD УСП
    CALL device_io_11AA       ; 31CE ПВ
    ST B5                     ; 31D0 ↑В

loop_31D1:
    ADD B5                    ; 31D1 +В
    DISPATCH $31              ; 31D2 ПК
    .byte lo(store_a1_31D6), lo(store_a1_31DE) ; 31D4 dispatch offsets

; Traced | reads $19,$1C,$25 | writes $18,$19,$1C,$25 | devices $20
store_a1_31D6:
    ST A1                     ; 31D6 ↑А
    ADDI $0C                  ; 31D7 +С
    ST A4                     ; 31D9 ↑А
    ADDK 1                    ; 31DA +К
    ST B5                     ; 31DB ↑В
    JMP branch_31E3           ; 31DC БП

; Traced | reads $19,$1C,$25 | writes $18,$19,$1C,$25 | devices $20
store_a1_31DE:
    ST A1                     ; 31DE ↑А
    ADDI $0E                  ; 31DF +С
    ST A4                     ; 31E1 ↑А
    ST B5                     ; 31E2 ↑В

branch_31E3:
    ADD A4                    ; 31E3 +А

; observed · Device 32 commands 12 and 14 in ADC session
sample_adc:
    IO                        ; 31E4 Вызов
    ST A0                     ; 31E5 ↑А
    BNW1 branch_31F6          ; 31E6 УП0
    CALL sub_3129             ; 31E8 ПВ
    ADD A1                    ; 31EA +А
    SUBK 1                    ; 31EB −К
    BW2 loop_318D             ; 31EC УП2
    CALL sub_30DC             ; 31EE ПВ
    ADD A1                    ; 31F0 +А
    SUBK 1                    ; 31F1 −К
    BW2 loop_31C7             ; 31F2 УП2
    JMP loop_31D1             ; 31F4 БП

branch_31F6:
    BANK                      ; 31F6 УСП ?
    CALL sub_13C6             ; 31F7 ПВ ?

; Traced
sub_31F9:
    BANK                      ; 31F9 УСП
    CALL sub_0BC2             ; 31FA ПВ

; Traced
sub_31FC:
    BANK                      ; 31FC УСП
    CALL sub_091A             ; 31FD ПВ
    RET                       ; 31FF ВВ
