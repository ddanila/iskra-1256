; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0C00

; inferred · Called from 0F25, device 1 input through B1
; Traced | reads $21 | writes $20,$21 | devices $01
read_keyboard:
    ADDK 1                    ; 0C00 +К
    XCHG                      ; 0C01 Обмен
    ST B0                     ; 0C02 ↑В
    IO                        ; 0C03 Вызов
    ST B0                     ; 0C04 ↑В
    ADDK 4                    ; 0C05 +К
    IO                        ; 0C06 Вызов
    XCHG                      ; 0C07 Обмен
    ST B1                     ; 0C08 ↑В
    ADDK 2                    ; 0C09 +К
    IO                        ; 0C0A Вызов
    ST B0                     ; 0C0B ↑В
    ADDI $0D                  ; 0C0C +С
    IO                        ; 0C0E Вызов
    ST B0                     ; 0C0F ↑В
    ADD B1                    ; 0C10 +В
    RET                       ; 0C11 ВВ

; inferred · Device 5 selection at 0C14 and 0C1F
; Traced | writes $20,$21,$24 | devices $05
select_crt:
    ST B0                     ; 0C12 ↑В
    ST B4                     ; 0C13 ↑В
    ADDI crt_device           ; 0C14 +С
    JMP select_device         ; 0C16 БП

; Static candidate | writes $21 | devices $05
store_b0_0C18:
    ST B0                     ; 0C18 ↑В ?
    ADDK 1                    ; 0C19 +К ?
    ST B4                     ; 0C1A ↑В ?
    ADDI $0C                  ; 0C1B +С ?

; observed · Exchange output and issue device selection
select_device:
    XCHG                      ; 0C1D Обмен
    ST B1                     ; 0C1E ↑В
    IO                        ; 0C1F Вызов
    BNW1 branch_0C3B          ; 0C20 УП0
    CALL sub_1FC6             ; 0C22 ПВ
    ADDK 4                    ; 0C24 +К

; observed · Poll command 4
crt_status:
    IO                        ; 0C25 Вызов
    DISPATCH $0C              ; 0C26 ПК
    .byte $3B, $24            ; 0C28 unclassified
    .byte lo(device_io_0C2B)  ; 0C2A dispatch offsets

; Traced | reads $20,$24 | writes $20 | devices $05
device_io_0C2B:
    ADDI $5F                  ; 0C2B +С
    SUB B0                    ; 0C2D −В
    BW2 branch_0C32           ; 0C2E УП2
    ADDI $80                  ; 0C30 +С

branch_0C32:
    ADD B0                    ; 0C32 +В
    XCHG                      ; 0C33 Обмен
    ST B0                     ; 0C34 ↑В
    ADD B4                    ; 0C35 +В
    ADDI write_character      ; 0C36 +С

; observed · Device 5 command 9
crt_write:
    IO                        ; 0C38 Вызов
    ST B0                     ; 0C39 ↑В
    RET                       ; 0C3A ВВ

branch_0C3B:
    ST [$86]                  ; 0C3B ↑Я ?
    ST [$62]                  ; 0C3D ↑Я ?
    ADDI $62                  ; 0C3F +С ?
    CALL call_0D76_0D82       ; 0C41 ПВ ?
    ST [$60]                  ; 0C43 ↑Я ?
    RET                       ; 0C45 ВВ ?

; Traced | reads $62 | writes $21
store_b1_0C46:
    ST B1                     ; 0C46 ↑В
    ADD [$62]                 ; 0C47 +Я
    SUBK 1                    ; 0C49 −К
    BNW1 branch_0C4F          ; 0C4A УП0
    ADD B1                    ; 0C4C +В ?
    CALL store_b0_0C18        ; 0C4D ПВ ?

branch_0C4F:
    RET                       ; 0C4F ВВ

; Traced
sub_0C50:
    ADDI $0D                  ; 0C50 +С
    CALL store_b1_0C46        ; 0C52 ПВ
    ADDI $0A                  ; 0C54 +С
    CALL store_b1_0C46        ; 0C56 ПВ
    RET                       ; 0C58 ВВ

; Traced | reads $25,$53,$55 | writes $25,$53,$55
store_b5_0C59:
    ST B5                     ; 0C59 ↑В
    ADD B5                    ; 0C5A +В
    XORI $03                  ; 0C5B ДС
    BNW1 branch_0C69          ; 0C5D УП0
    CALL sub_0C50             ; 0C5F ПВ
    ST [$53]                  ; 0C61 ↑Я
    ST [$55]                  ; 0C63 ↑Я

loop_0C65:
    ADD B5                    ; 0C65 +В
    CALL select_crt           ; 0C66 ПВ

loop_0C68:
    RET                       ; 0C68 ВВ

branch_0C69:
    ADD B5                    ; 0C69 +В
    XORI $0A                  ; 0C6A ДС
    BNW1 branch_0C7D          ; 0C6C УП0

loop_0C6E:
    ADDI $0A                  ; 0C6E +С
    CALL store_b1_0C46        ; 0C70 ПВ
    ADD [$55]                 ; 0C72 +Я
    XORI $0F                  ; 0C74 ДС
    BW1 branch_0C86           ; 0C76 УП1
    ADD [$55]                 ; 0C78 +Я
    ADDK.ST 1                 ; 0C7A +К↑
    JMP loop_0C65             ; 0C7B БП

branch_0C7D:
    ADD B5                    ; 0C7D +В
    XORI $0D                  ; 0C7E ДС
    BNW1 branch_0C8A          ; 0C80 УП0
    ADDI $0D                  ; 0C82 +С
    CALL store_b1_0C46        ; 0C84 ПВ

branch_0C86:
    ST [$53]                  ; 0C86 ↑Я
    JMP loop_0C65             ; 0C88 БП

branch_0C8A:
    ADD B5                    ; 0C8A +В
    CALL store_b1_0C46        ; 0C8B ПВ
    ADD [$53]                 ; 0C8D +Я
    ADDK 1                    ; 0C8F +К
    ANDI $3F                  ; 0C90 ∧
    ST [$53]                  ; 0C92 ↑Я
    ADD B5                    ; 0C94 +В
    CALL select_crt           ; 0C95 ПВ
    ADD [$53]                 ; 0C97 +Я
    SUBK 1                    ; 0C99 −К
    BW2 loop_0C68             ; 0C9A УП2
    ADDI $0A                  ; 0C9C +С
    ST B5                     ; 0C9E ↑В
    ADDI $0D                  ; 0C9F +С
    CALL store_b1_0C46        ; 0CA1 ПВ
    JMP loop_0C6E             ; 0CA3 БП

; Traced
sub_0CA5:
    ADDI $0D                  ; 0CA5 +С
    CALL store_b5_0C59        ; 0CA7 ПВ
    ADDI $0A                  ; 0CA9 +С
    CALL store_b5_0C59        ; 0CAB ПВ
    RET                       ; 0CAD ВВ

; Traced | reads $26 | writes $26
store_b6_0CAE:
    ST B6                     ; 0CAE ↑В
    ADD B6                    ; 0CAF +В
    ADDI $30                  ; 0CB0 +С
    BW2 branch_0CE6           ; 0CB2 УП2
    ADD B6                    ; 0CB4 +В
    ANDI $7F                  ; 0CB5 ∧
    ST B6                     ; 0CB7 ↑В
    ADD B6                    ; 0CB8 +В
    XORI $21                  ; 0CB9 ДС
    BW1 branch_0CFC           ; 0CBB УП1
    ADD B6                    ; 0CBD +В
    CALL store_b5_0C59        ; 0CBE ПВ

; Traced | reads $55,$60
case_0CC0:
    ADD [$60]                 ; 0CC0 +Я
    XORI $01                  ; 0CC2 ДС
    BW1 branch_0CE3           ; 0CC4 УП1
    ADD [$60]                 ; 0CC6 +Я
    XORI $02                  ; 0CC8 ДС
    BNW1 branch_0CD2          ; 0CCA УП0
    ADD [$53]                 ; 0CCC +Я ?
    XORI $00                  ; 0CCE ДС ?
    BW1 branch_0CE3           ; 0CD0 УП1 ?

branch_0CD2:
    ADD [$60]                 ; 0CD2 +Я
    XORI $03                  ; 0CD4 ДС
    BNW1 branch_0CE5          ; 0CD6 УП0
    ADD [$55]                 ; 0CD8 +Я
    XORI $0F                  ; 0CDA ДС
    BNW1 branch_0CE5          ; 0CDC УП0
    ADD [$62]                 ; 0CDE +Я ?
    SUBK 1                    ; 0CE0 −К ?
    BW2 branch_0CE5           ; 0CE1 УП2 ?

branch_0CE3:
    ST [$60]                  ; 0CE3 ↑Я ?

branch_0CE5:
    RET                       ; 0CE5 ВВ

branch_0CE6:
    ADD B6                    ; 0CE6 +В

; Traced | reads $27,$53 | writes $27,$28
call_0B6F_0CE7:
    CALL lookup_0B6F          ; 0CE7 ПВ
    ST B7                     ; 0CE9 ↑В
    CALL lookup_0BB2          ; 0CEA ПВ
    ST B8                     ; 0CEC ↑В
    ADD [$53]                 ; 0CED +Я
    ADD B7                    ; 0CEF +В
    ADDI $BF                  ; 0CF0 +С
    BW2 branch_0CF7           ; 0CF2 УП2
    DISPATCH $0D              ; 0CF4 ПК
    .byte lo(call_0A00_0D00)  ; 0CF6 dispatch offsets

branch_0CF7:
    CALL sub_0CA5             ; 0CF7 ПВ ?
    DISPATCH $0D              ; 0CF9 ПК ?
    .byte $1D                 ; 0CFB unclassified

branch_0CFC:
    CALL sub_0CA5             ; 0CFC ПВ
    JMP case_0CC0             ; 0CFE БП
