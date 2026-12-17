; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3C00

; Traced
call_33C9_3C00:
    CALL sub_33C9             ; 3C00 ПВ

loop_3C02:
    DISPATCH $39              ; 3C02 ПК
    .byte lo(call_2152_3950)  ; 3C04 dispatch offsets

; Traced | reads $38
case_3C05:
    ADD [$38]                 ; 3C05 +Я
    SUBK 1                    ; 3C07 −К
    BW2 loop_3C02             ; 3C08 УП2
    CALL call_2195_3EDE       ; 3C0A ПВ ?
    CALL sub_2FFA             ; 3C0C ПВ ?
    CALL sub_29A8             ; 3C0E ПВ ?
    CALL arithmetic_common    ; 3C10 ПВ ?
    JMP loop_3C02             ; 3C12 БП ?

; Traced | reads 6 addresses | writes $1D,$32,$3D
case_3C14:
    ADD BF                    ; 3C14 +В
    XORI $94                  ; 3C15 ДС
    BW1 loop_3CD1             ; 3C17 УП1
    CALL store_a6_299E        ; 3C19 ПВ
    ADD [$3D]                 ; 3C1B +Я
    ST [$32]                  ; 3C1D ↑Я
    BANK                      ; 3C1F УСП
    CALL store_b2_086C        ; 3C20 ПВ
    ST [$3D]                  ; 3C22 ↑Я
    JMP branch_3C2C           ; 3C24 БП
    .byte $01, $95, $25, $32, $1E, $EC ; 3C26 unclassified

branch_3C2C:
    CALL call_3258_3269       ; 3C2C ПВ
    BANK                      ; 3C2E УСП
    CALL call_09E0_06E9       ; 3C2F ПВ
    CALL sub_29B1             ; 3C31 ПВ
    ADD [$32]                 ; 3C33 +Я
    ST [$3D]                  ; 3C35 ↑Я
    CALL call_32F6_328F       ; 3C37 ПВ
    ADD [$43]                 ; 3C39 +Я
    XORI $00                  ; 3C3B ДС
    BW1 loop_3C02             ; 3C3D УП1
    ADD [$42]                 ; 3C3F +Я
    SUBK 1                    ; 3C41 −К
    BW2 branch_3CDB           ; 3C42 УП2
    CALL call_2025_32A0       ; 3C44 ПВ
    CALL fetch_pair_66        ; 3C46 ПВ
    ST A5                     ; 3C48 ↑А
    ADD A5                    ; 3C49 +А
    XORI $1F                  ; 3C4A ДС
    BNW1 branch_3CD0          ; 3C4C УП0
    CALL sub_21D2             ; 3C4E ПВ
    CALL sub_21D2             ; 3C50 ПВ
    ADDI $05                  ; 3C52 +С
    CALL subtract_low_digit   ; 3C54 ПВ
    ADDI $46                  ; 3C56 +С
    CALL call_207B_2096       ; 3C58 ПВ
    BNW1 loop_3CD1            ; 3C5A УП0

; Traced
call_2054_3C5C:
    CALL sub_2054             ; 3C5C ПВ
    CALL sub_34EC             ; 3C5E ПВ
    CALL call_332B_35F8       ; 3C60 ПВ

loop_3C62:
    DISPATCH $29              ; 3C62 ПК
    .byte lo(case_292B)       ; 3C64 dispatch offsets
    .byte $23, $6B, $02, $15  ; 3C65 unclassified

; Traced
call_21E6_3C69:
    CALL sub_21E6             ; 3C69 ПВ
    ADDI $22                  ; 3C6B +С
    CALL store_b0_20BC        ; 3C6D ПВ
    JMP loop_3CD1             ; 3C6F БП
    .byte $38, $38, $13, $C9, $24, $48, $58, $24 ; 3C71 unclassified
    .byte $48, $68, $2E, $81, $00, $25, $2F, $02 ; 3C79 unclassified
    .byte $1F, $C0, $2F, $73  ; 3C81 unclassified

; Traced | writes $48,$49
case_3C85:
    ADDI $4B                  ; 3C85 +С
    CALL copy_pointer         ; 3C87 ПВ
    ADDI $B2                  ; 3C89 +С
    CALL add_low_digit        ; 3C8B ПВ
    ADDK 1                    ; 3C8D +К
    ST [$48]                  ; 3C8E ↑Я
    ADDK 1                    ; 3C90 +К
    ST [$49]                  ; 3C91 ↑Я
    DISPATCH $38              ; 3C93 ПК
    .byte lo(call_331F_38CD)  ; 3C95 dispatch offsets
    .byte $23, $74, $01, $75, $23, $70, $01, $75 ; 3C96 unclassified
    .byte $23, $52, $00, $38, $23, $75, $08, $17 ; 3C9E unclassified
    .byte $2F, $02            ; 3CA6 unclassified

; Traced | writes $44
call_2152_3CA8:
    CALL fetch_pair_66        ; 3CA8 ПВ
    ST [$44]                  ; 3CAA ↑Я
    ADDI $37                  ; 3CAC +С
    CALL copy_pointer         ; 3CAE ПВ
    ADDI $83                  ; 3CB0 +С
    CALL copy_pointer         ; 3CB2 ПВ
    CALL sub_333D             ; 3CB4 ПВ
    CALL sub_2312             ; 3CB6 ПВ
    CALL sub_21D2             ; 3CB8 ПВ
    ADDI $C4                  ; 3CBA +С
    CALL call_206E_2817       ; 3CBC ПВ
    ADDI $73                  ; 3CBE +С
    CALL copy_pointer         ; 3CC0 ПВ
    JMP loop_3CD1             ; 3CC2 БП

; Traced
case_3CC4:
    ADDK 1                    ; 3CC4 +К

; Traced
dispatch_3CC5:
    DISPATCH $3F              ; 3CC5 ПК
    .byte lo(call_2A49_3F4D), lo(call_20B2_3F3C) ; 3CC7 dispatch offsets

; Traced | reads $3C,$42
call_331F_3CC9:
    CALL sub_331F             ; 3CC9 ПВ
    ADD [$3C]                 ; 3CCB +Я
    SUBK 1                    ; 3CCD −К
    BW2 branch_3CD5           ; 3CCE УП2

branch_3CD0:
    ADDK 1                    ; 3CD0 +К

loop_3CD1:
    DISPATCH $39              ; 3CD1 ПК
    .byte lo(case_395D), lo(call_2064_395B) ; 3CD3 dispatch offsets

branch_3CD5:
    ADD [$42]                 ; 3CD5 +Я
    XORI $00                  ; 3CD7 ДС
    BW1 loop_3C62             ; 3CD9 УП1

branch_3CDB:
    DISPATCH $36              ; 3CDB ПК
    .byte lo(case_36DA)       ; 3CDD dispatch offsets

; Traced | reads $1D,$42 | writes $1D
case_3CDE:
    ADD [$42]                 ; 3CDE +Я
    SUBK 1                    ; 3CE0 −К
    BW2 branch_3CE7           ; 3CE1 УП2
    CALL call_2025_32A0       ; 3CE3 ПВ
    JMP loop_3CD1             ; 3CE5 БП

branch_3CE7:
    CALL sub_21D2             ; 3CE7 ПВ
    ADDI $6A                  ; 3CE9 +С
    CALL store_a1_2175        ; 3CEB ПВ
    CALL fetch_pair_66        ; 3CED ПВ
    ST A5                     ; 3CEF ↑А
    ADDI $23                  ; 3CF0 +С
    CALL add_low_digit        ; 3CF2 ПВ
    ADDI $06                  ; 3CF4 +С
    CALL subtract_low_digit   ; 3CF6 ПВ
    ADD A5                    ; 3CF8 +А
    CALL store_b0_20BC        ; 3CF9 ПВ
    DISPATCH $38              ; 3CFB ПК
    .byte lo(store_3a_38D3)   ; 3CFD dispatch offsets
    .byte $38, $38            ; 3CFE unclassified
