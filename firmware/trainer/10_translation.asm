; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1000
    .byte $24, $88, $25, $84, $24, $89, $25, $85 ; 1000 unclassified
    .byte $3B                 ; 1008 unclassified

; Traced | reads $2F
case_1009:
    ADD BF                    ; 1009 +В
    ADDI $F4                  ; 100A +С
    DISPATCH $10              ; 100C ПК
    .byte $20, $C6, $C6       ; 100E unclassified
    .byte lo(case_10E2)       ; 1011 dispatch offsets
    .byte $F5, $F5, $6F, $6E, $6C, $6C, $6C, $23 ; 1012 unclassified
    .byte $13, $0D, $82, $30, $0F, $0E, $24, $31 ; 101A unclassified
    .byte $69, $2D, $16, $24, $84, $C0, $24, $88 ; 1022 unclassified
    .byte $40, $68, $2E, $38, $24, $85, $C0, $24 ; 102A unclassified
    .byte $89, $40, $20, $00, $2D, $18, $23, $85 ; 1032 unclassified
    .byte $31, $00, $59, $23, $84, $0B, $FC, $CF ; 103A unclassified
    .byte $8F, $20, $21, $2D, $72, $24, $53, $68 ; 1042 unclassified
    .byte $2E, $53, $23, $40, $25, $53, $24, $55 ; 104A unclassified
    .byte $58, $8F, $23, $30, $2E, $5C, $6C, $C6 ; 1052 unclassified
    .byte $2F, $60, $8F, $0B, $6F, $C6, $24, $53 ; 105A unclassified
    .byte $46, $25, $53, $0D, $27, $46, $2D, $79 ; 1062 unclassified
    .byte $23, $20, $0C, $12, $86, $58, $2F, $67 ; 106A unclassified
    .byte $24, $54, $25, $53, $24, $55, $58, $0D ; 1072 unclassified
    .byte $27, $0C, $50, $23, $21, $0C, $46, $23 ; 107A unclassified
    .byte $44, $0C, $46, $0C, $50, $24, $31, $68 ; 1082 unclassified
    .byte $2D, $91, $31, $06, $D9, $2F, $94, $31 ; 108A unclassified
    .byte $00, $69, $31, $23, $F4, $00, $A2, $31 ; 1092 unclassified
    .byte $23, $F3, $00, $A2, $31, $23, $4E, $00 ; 109A unclassified
    .byte $96, $2D, $B5, $31, $00, $20, $31, $02 ; 10A2 unclassified
    .byte $27, $31, $02, $7A, $31, $23, $43, $00 ; 10AA unclassified
    .byte $A2, $2F, $9E, $31, $23, $83, $00, $59 ; 10B2 unclassified
    .byte $24, $31, $68, $2D, $C2, $30, $23, $7B ; 10BA unclassified
    .byte $25, $5E, $2F, $1D, $8F, $23, $F4, $25 ; 10C2 unclassified
    .byte $60                 ; 10CA unclassified

loop_10CB:
    ADD [$31]                 ; 10CB +Я
    DISPATCH $10              ; 10CD ПК
    .byte $D3, $D3            ; 10CF unclassified
    .byte lo(dispatch_10DF)   ; 10D1 dispatch offsets
    .byte $15, $24, $5E, $68, $2D, $17, $31, $23 ; 10D2 unclassified
    .byte $2E, $00, $96, $2D, $19 ; 10DA unclassified

; Traced
dispatch_10DF:
    DISPATCH $0F              ; 10DF ПК
    .byte lo(dispatch_0F18)   ; 10E1 dispatch offsets

; Traced | reads $31,$55,$62 | writes $60
case_10E2:
    ADDK 3                    ; 10E2 +К
    ST [$60]                  ; 10E3 ↑Я
    ADD [$55]                 ; 10E5 +Я
    XORI $0F                  ; 10E7 ДС
    BNW1 loop_10CB            ; 10E9 УП0
    ADD [$62]                 ; 10EB +Я
    SUBK 1                    ; 10ED −К
    BW1 loop_10CB             ; 10EE УП1
    ADDK 3                    ; 10F0 +К
    CALL store_b5_0C59        ; 10F1 ПВ
    JMP loop_10CB             ; 10F3 БП
    .byte $24, $31, $20, $03, $2D, $14, $30, $16 ; 10F5 unclassified
    .byte $0D, $38, $38       ; 10FD unclassified

.org $1100

; Traced | reads $1F,$20,$2E | writes $1F,$20,$60
sub_1100:
    ADD BE                    ; 1100 +В
    XORI $03                  ; 1101 ДС
    BW1 branch_1110           ; 1103 УП1
    ADD A7                    ; 1105 +А
    ST B0                     ; 1106 ↑В
    BANK                      ; 1107 УСП
    CALL call_222C_2231       ; 1108 ПВ
    ADD B0                    ; 110A +В
    ST A7                     ; 110B ↑А
    BANK                      ; 110C УСП
    CALL increment_pair_6a    ; 110D ПВ
    RET                       ; 110F ВВ

branch_1110:
    ST [$60]                  ; 1110 ↑Я
    CALL keyboard_poll        ; 1112 ПВ
    RET                       ; 1114 ВВ

; Static candidate
sub_1115:
    ADDK 1                    ; 1115 +К ?
    ST A2                     ; 1116 ↑А ?
    ADD [pointer_1_high]      ; 1117 +Я ?
    ST [$41]                  ; 1119 ↑Я ?
    RET                       ; 111B ВВ ?
    .byte $00                 ; 111C unclassified

; Traced | reads $2E,$2F,$58
sub_111D:
    ADD BE                    ; 111D +В
    XORI $03                  ; 111E ДС
    BW1 branch_112D           ; 1120 УП1
    ADD BE                    ; 1122 +В
    SUBK 2                    ; 1123 −К
    BW2 branch_1127           ; 1124 УП2
    RET                       ; 1126 ВВ ?

branch_1127:
    ADD [$58]                 ; 1127 +Я
    XORI $02                  ; 1129 ДС
    BNW1 branch_1130          ; 112B УП0

branch_112D:
    ADD BF                    ; 112D +В
    CALL store_b6_0CAE        ; 112E ПВ

branch_1130:
    RET                       ; 1130 ВВ

; Traced | reads $2E,$2F,$31,$5B | writes 10 addresses
sub_1131:
    ADD [$31]                 ; 1131 +Я
    ST BE                     ; 1133 ↑В
    ADD BE                    ; 1134 +В
    XORI $03                  ; 1135 ДС
    BNW1 branch_115E          ; 1137 УП0
    BANK                      ; 1139 УСП
    CALL sub_22B8             ; 113A ПВ
    BW1 branch_115E           ; 113C УП1
    ADDI $20                  ; 113E +С ?
    ST [$3C]                  ; 1140 ↑Я ?

loop_1142:
    CALL sub_1100             ; 1142 ПВ ?
    CALL sub_111D             ; 1144 ПВ ?
    ADD BF                    ; 1146 +В ?
    XORI $EA                  ; 1147 ДС ?
    BNW1 branch_1150          ; 1149 УП0 ?

loop_114B:
    ST [$42]                  ; 114B ↑Я ?
    CALL sub_12BB             ; 114D ПВ ?
    RET                       ; 114F ВВ ?

branch_1150:
    ADD BF                    ; 1150 +В ?
    XORI $E8                  ; 1151 ДС ?
    BNW1 branch_1158          ; 1153 УП0 ?
    ADDK 1                    ; 1155 +К ?
    JMP loop_114B             ; 1156 БП ?

branch_1158:
    ADDI $5F                  ; 1158 +С ?
    CALL call_0D76_0D82       ; 115A ПВ ?
    JMP loop_1142             ; 115C БП ?

branch_115E:
    CALL call_00D1_08C8       ; 115E ПВ
    ST [$63]                  ; 1160 ↑Я
    ST B2                     ; 1162 ↑В
    ADDI $87                  ; 1163 +С
    ST [$98]                  ; 1165 ↑Я
    ST [$3C]                  ; 1167 ↑Я
    ST A7                     ; 1169 ↑А
    ST A6                     ; 116A ↑А
    ADD [$5B]                 ; 116B +Я
    ST.L A6                   ; 116D ↑МА
    ST BB                     ; 116E ↑В
    ST BC                     ; 116F ↑В
    ST BD                     ; 1170 ↑В

loop_1171:
    CALL sub_1100             ; 1171 ПВ
    CALL sub_09B6             ; 1173 ПВ
    BNW1 branch_117B          ; 1175 УП0
    CALL sub_111D             ; 1177 ПВ ?
    JMP loop_1171             ; 1179 БП ?

branch_117B:
    ADD BF                    ; 117B +В
    XORI $2B                  ; 117C ДС
    BW1 branch_1188           ; 117E УП1
    ADD BF                    ; 1180 +В
    XORI $2D                  ; 1181 ДС
    BNW1 branch_118C          ; 1183 УП0
    ADDI $80                  ; 1185 +С
    ST B2                     ; 1187 ↑В

branch_1188:
    CALL sub_111D             ; 1188 ПВ
    CALL sub_1100             ; 118A ПВ

branch_118C:
    ADD BF                    ; 118C +В
    XORI $45                  ; 118D ДС
    BNW1 case_1196            ; 118F УП0
    CALL sub_111D             ; 1191 ПВ ?
    DISPATCH $12              ; 1193 ПК ?
    .byte $26                 ; 1195 unclassified

; Traced | reads 8 addresses | writes 9 addresses
case_1196:
    ADD BF                    ; 1196 +В
    XORI $2E                  ; 1197 ДС
    BNW1 branch_11A1          ; 1199 УП0
    SUBK 1                    ; 119B −К
    ST BD                     ; 119C ↑В
    CALL sub_111D             ; 119D ПВ
    CALL sub_1100             ; 119F ПВ

branch_11A1:
    ADD BF                    ; 11A1 +В
    BANK                      ; 11A2 УСП
    CALL store_b0_20CA        ; 11A3 ПВ
    BW2 branch_11B3           ; 11A5 УП2
    ADD BD                    ; 11A7 +В
    ADDK 1                    ; 11A8 +К
    BNW1 branch_11D5          ; 11A9 УП0
    SUB.L A7                  ; 11AB −МА
    BNW1 branch_11D5          ; 11AC УП0
    CALL sub_111D             ; 11AE ПВ ?
    DISPATCH $12              ; 11B0 ПК ?
    .byte $25                 ; 11B2 unclassified

branch_11B3:
    ADDK 1                    ; 11B3 +К
    ST.L A7                   ; 11B4 ↑МА

loop_11B5:
    CALL sub_111D             ; 11B5 ПВ
    SUB.H A6                  ; 11B7 −СА
    BNW1 branch_11C1          ; 11B8 УП0
    ADD BF                    ; 11BA +В
    XORI $30                  ; 11BB ДС
    BW1 loop_11CA             ; 11BD УП1
    ADDK 1                    ; 11BF +К
    ST.H A6                   ; 11C0 ↑СА

branch_11C1:
    SUB.L A6                  ; 11C1 −МА
    BNW1 branch_11D8          ; 11C2 УП0
    ADD BD                    ; 11C4 +В ?
    ADDK 1                    ; 11C5 +К ?
    BW1 branch_11CD           ; 11C6 УП1 ?
    ADDK 1                    ; 11C8 +К ?
    ST BD                     ; 11C9 ↑В ?

loop_11CA:
    ADD BD                    ; 11CA +В
    ADD BB                    ; 11CB +В
    ST BB                     ; 11CC ↑В

branch_11CD:
    CALL sub_1100             ; 11CD ПВ
    ADD BF                    ; 11CF +В
    BANK                      ; 11D0 УСП
    CALL store_b0_20CA        ; 11D1 ПВ
    BW2 loop_11B5             ; 11D3 УП2

branch_11D5:
    DISPATCH $12              ; 11D5 ПК
    .byte lo(case_1200)       ; 11D7 dispatch offsets

branch_11D8:
    ADD BB                    ; 11D8 +В
    ADDK.ST 1                 ; 11D9 +К↑
    ADD [$98]                 ; 11DA +Я
    ST A0                     ; 11DC ↑А
    ADD A0                    ; 11DD +А
    ADDI $80                  ; 11DE +С
    ST A1                     ; 11E0 ↑А
    BW2 branch_11ED           ; 11E1 УП2
    ADD BF                    ; 11E3 +В
    ADDI $D0                  ; 11E4 +С
    ST.L [A0]                 ; 11E6 ↑М(А)
    ADD A1                    ; 11E7 +А
    SUBK 1                    ; 11E8 −К
    ST [$98]                  ; 11E9 ↑Я
    JMP branch_11F4           ; 11EB БП

branch_11ED:
    ADD BF                    ; 11ED +В
    ADDI $D0                  ; 11EE +С
    ST.H [A1]                 ; 11F0 ↑С(А)
    ADD A1                    ; 11F1 +А
    ST [$98]                  ; 11F2 ↑Я

branch_11F4:
    ADD A6                    ; 11F4 +А
    SUBK.ST 1                 ; 11F5 −К↑
    JMP loop_11CA             ; 11F6 БП
    .byte $25, $5B, $11, $31, $3B, $38, $26, $3B ; 11F8 unclassified

.org $1200

; Traced | reads 8 addresses | writes 5 addresses
case_1200:
    ADD BF                    ; 1200 +В
    XORI $45                  ; 1201 ДС
    BW1 branch_1231           ; 1203 УП1
    ADD BD                    ; 1205 +В
    ADDK 1                    ; 1206 +К
    BW1 loop_1211             ; 1207 УП1
    ADD BF                    ; 1209 +В
    XORI $2E                  ; 120A ДС
    BNW1 loop_1211            ; 120C УП0
    DISPATCH $11              ; 120E ПК
    .byte lo(case_1196)       ; 1210 dispatch offsets

loop_1211:
    ADD BE                    ; 1211 +В
    XORI $03                  ; 1212 ДС
    BW1 loop_121B             ; 1214 УП1
    BANK                      ; 1216 УСП
    CALL sub_2069             ; 1217 ПВ
    JMP branch_1277           ; 1219 БП

loop_121B:
    CALL sub_111D             ; 121B ПВ
    CALL sub_09B6             ; 121D ПВ
    BW1 branch_1277           ; 121F УП1
    JMP branch_1224           ; 1221 БП ?

loop_1223:
    ADDK 1                    ; 1223 +К ?

branch_1224:
    ADDK 1                    ; 1224 +К ?
    ADDK 1                    ; 1225 +К ?
    ADDI $47                  ; 1226 +С ?
    CALL call_0D76_0D82       ; 1228 ПВ ?

loop_122A:
    ADDI $0A                  ; 122A +С ?
    CALL call_0D76_0D89       ; 122C ПВ ?
    DISPATCH $11              ; 122E ПК ?
    .byte $5E                 ; 1230 unclassified

branch_1231:
    CALL sub_111D             ; 1231 ПВ
    SUBK 1                    ; 1233 −К
    ST BD                     ; 1234 ↑В
    CALL sub_1100             ; 1235 ПВ
    ADD BF                    ; 1237 +В
    XORI $2B                  ; 1238 ДС
    BW1 branch_1243           ; 123A УП1
    ADD BF                    ; 123C +В
    XORI $2D                  ; 123D ДС
    BNW1 branch_1247          ; 123F УП0
    ADDK 1                    ; 1241 +К
    ST.H A7                   ; 1242 ↑СА

branch_1243:
    CALL sub_111D             ; 1243 ПВ
    CALL sub_1100             ; 1245 ПВ

branch_1247:
    CALL sub_111D             ; 1247 ПВ
    ADD BF                    ; 1249 +В
    BANK                      ; 124A УСП
    CALL store_b0_20CA        ; 124B ПВ
    BW2 branch_1251           ; 124D УП2
    JMP loop_1223             ; 124F БП ?

branch_1251:
    ADD BC                    ; 1251 +В
    ADD BF                    ; 1252 +В
    ADDI $D0                  ; 1253 +С
    ST BC                     ; 1255 ↑В
    CALL sub_1100             ; 1256 ПВ
    ADD BF                    ; 1258 +В
    BANK                      ; 1259 УСП
    CALL store_b0_20CA        ; 125A ПВ
    BW2 branch_1260           ; 125C УП2
    JMP loop_1211             ; 125E БП

branch_1260:
    CALL sub_111D             ; 1260 ПВ
    ADD BC                    ; 1262 +В
    ADD BC                    ; 1263 +В
    ST BC                     ; 1264 ↑В
    ADD BC                    ; 1265 +В
    ADD BC                    ; 1266 +В
    ADD BC                    ; 1267 +В
    ADD BC                    ; 1268 +В
    ADD BC                    ; 1269 +В
    ADD BF                    ; 126A +В
    ADDI $D0                  ; 126B +С
    ST BC                     ; 126D ↑В
    ADD BE                    ; 126E +В
    XORI $03                  ; 126F ДС
    BNW1 branch_1277          ; 1271 УП0
    CALL sub_1100             ; 1273 ПВ
    JMP loop_121B             ; 1275 БП

branch_1277:
    SUB.H A6                  ; 1277 −СА
    BW1 branch_12A3           ; 1278 УП1
    ADD.H A7                  ; 127A +СА
    SUBK 1                    ; 127B −К
    BNW1 branch_1280          ; 127C УП0
    SUB BC                    ; 127E −В
    ST BC                     ; 127F ↑В

branch_1280:
    ADD BB                    ; 1280 +В
    ADD BC                    ; 1281 +В
    SUBK.ST 1                 ; 1282 −К↑
    ADD BD                    ; 1283 +В
    XORI $01                  ; 1284 ДС
    BW1 branch_12AC           ; 1286 УП1
    ADD BC                    ; 1288 +В
    ANDI $C0                  ; 1289 ∧
    XORI $40                  ; 128B ДС
    BW1 branch_12AB           ; 128D УП1
    ADD BC                    ; 128F +В
    ANDI $C0                  ; 1290 ∧
    XORI $80                  ; 1292 ДС
    BW1 branch_12A9           ; 1294 УП1
    SUB BD                    ; 1296 −В
    BW2 branch_129B           ; 1297 УП2
    ADDI $10                  ; 1299 +С

branch_129B:
    ST [$3D]                  ; 129B ↑Я
    ADD BC                    ; 129D +В
    ANDI $7F                  ; 129E ∧
    ADD B2                    ; 12A0 +В
    ST B2                     ; 12A1 ↑В

loop_12A2:
    RET                       ; 12A2 ВВ

branch_12A3:
    CALL call_00D1_08C8       ; 12A3 ПВ
    ST [$3D]                  ; 12A5 ↑Я
    JMP loop_12A2             ; 12A7 БП

branch_12A9:
    ADDI $0B                  ; 12A9 +С ?

branch_12AB:
    ADDK 1                    ; 12AB +К ?

branch_12AC:
    ADDI $4B                  ; 12AC +С ?
    BANK                      ; 12AE УСП ?
    CALL sub_214D             ; 12AF ПВ ?
    ADD BE                    ; 12B1 +В ?
    XORI $03                  ; 12B2 ДС ?
    BW1 loop_122A             ; 12B4 УП1 ?
    RET                       ; 12B6 ВВ ?

loop_12B7:
    PAGE                      ; 12B7 УСМ
    ADDK 1                    ; 12B8 +К
    JMP branch_12F7           ; 12B9 БП

; Traced
sub_12BB:
    ADDI $20                  ; 12BB +С
    CALL store_b5_0C59        ; 12BD ПВ
    RET                       ; 12BF ВВ

; Traced | reads $19,$20,$31,$45 | writes $20
store_b0_12C0:
    ST B0                     ; 12C0 ↑В
    ADD [$31]                 ; 12C1 +Я
    XORI $04                  ; 12C3 ДС
    BNW1 branch_12D4          ; 12C5 УП0
    SUB A1                    ; 12C7 −А
    BW1 branch_12D4           ; 12C8 УП1
    ADD [$45]                 ; 12CA +Я
    XORI $06                  ; 12CC ДС
    BNW1 branch_12D4          ; 12CE УП0
    ADD B0                    ; 12D0 +В ?
    CALL store_b0_0C18        ; 12D1 ПВ ?
    RET                       ; 12D3 ВВ ?

branch_12D4:
    ADD B0                    ; 12D4 +В
    CALL store_b6_0CAE        ; 12D5 ПВ
    RET                       ; 12D7 ВВ

; Traced | reads 6 addresses | writes $1C,$20,$2D
sub_12D8:
    SUB BD                    ; 12D8 −В
    BW1 loop_12B7             ; 12D9 УП1
    ADD.L [A4]                ; 12DB +М(А)
    ST B0                     ; 12DC ↑В
    ADD A4                    ; 12DD +А
    SUBK.ST 1                 ; 12DE −К↑
    ST BD                     ; 12DF ↑В
    ST BD                     ; 12E0 ↑В
    ADD B0                    ; 12E1 +В
    JMP branch_12F9           ; 12E2 БП

; Traced | writes $2B
store_bb_12E4:
    ST BB                     ; 12E4 ↑В
    JMP branch_12E9           ; 12E5 БП

; Static candidate
store_bb_12E7:
    ST BB                     ; 12E7 ↑В ?
    ADDK 4                    ; 12E8 +К ?

branch_12E9:
    ADDI $20                  ; 12E9 +С

; Traced | reads $2B,$2C | writes $2B,$2C
store_bc_12EB:
    ST BC                     ; 12EB ↑В

loop_12EC:
    SUB BB                    ; 12EC −В
    BW2 branch_12F6           ; 12ED УП2
    ADD BC                    ; 12EF +В
    CALL store_b0_12C0        ; 12F0 ПВ
    ADD BB                    ; 12F2 +В
    SUBK.ST 1                 ; 12F3 −К↑
    JMP loop_12EC             ; 12F4 БП

branch_12F6:
    RET                       ; 12F6 ВВ

branch_12F7:
    ST BD                     ; 12F7 ↑В
    ADD.H [A4]                ; 12F8 +С(А)

branch_12F9:
    ADDI $30                  ; 12F9 +С
    CALL store_b0_12C0        ; 12FB ПВ
    RET                       ; 12FD ВВ
    .byte $26, $3B            ; 12FE unclassified

.org $1300

; Traced | reads $18
sub_1300:
    ADD A0                    ; 1300 +А
    ANDI sign_bit             ; 1301 ∧
    XORI $80                  ; 1303 ДС
    BNW1 branch_1308          ; 1305 УП0
    RET                       ; 1307 ВВ

branch_1308:
    ADD A0                    ; 1308 +А
    XORI $00                  ; 1309 ДС
    RET                       ; 130B ВВ

; Traced | reads 8 addresses | writes $18,$1A,$1E,$1F
sub_130C:
    SUB A3                    ; 130C −А
    BW1 branch_1313           ; 130D УП1
    ADDI $2D                  ; 130F +С ?
    CALL store_b0_12C0        ; 1311 ПВ ?

branch_1313:
    ADD [$5B]                 ; 1313 +Я
    SUBK 1                    ; 1315 −К
    SUB BA                    ; 1316 −В
    BW2 branch_131D           ; 1317 УП2
    ADD [$5B]                 ; 1319 +Я
    ST A2                     ; 131B ↑А
    RET                       ; 131C ВВ

branch_131D:
    ADD A0                    ; 131D +А
    ST A6                     ; 131E ↑А
    ADD BA                    ; 131F +В
    JMP branch_13F2           ; 1320 БП

; Traced | reads $3C,$3D
sub_1322:
    ADD [$3C]                 ; 1322 +Я
    XORI $00                  ; 1324 ДС
    BW1 branch_1333           ; 1326 УП1
    ADD [$42]                 ; 1328 +Я ?
    SUBK 1                    ; 132A −К ?
    BW2 branch_132E           ; 132B УП2 ?
    ADDK 2                    ; 132D +К ?

branch_132E:
    ADDI $E8                  ; 132E +С ?
    CALL store_b6_0CAE        ; 1330 ПВ ?
    RET                       ; 1332 ВВ ?

branch_1333:
    ADD [$3D]                 ; 1333 +Я

; Traced | reads 10 addresses | writes 10 addresses
store_a5_1335:
    ST A5                     ; 1335 ↑А
    ADD B2                    ; 1336 +В
    ST A0                     ; 1337 ↑А
    ADD [$5C]                 ; 1338 +Я
    ST A1                     ; 133A ↑А
    ADD [$4B]                 ; 133B +Я
    ST A2                     ; 133D ↑А
    SUB A1                    ; 133E −А
    BW2 branch_135B           ; 133F УП2
    SUB A5                    ; 1341 −А
    BW2 branch_135B           ; 1342 УП2
    ADD [$3F]                 ; 1344 +Я
    SUBK 1                    ; 1346 −К
    BNW1 branch_134E          ; 1347 УП0
    ADDI $06                  ; 1349 +С
    SUB A2                    ; 134B −А
    BW2 loop_1357             ; 134C УП2

branch_134E:
    ADD [$3F]                 ; 134E +Я
    SUBK 1                    ; 1350 −К
    BW1 branch_135B           ; 1351 УП1
    ADD A2                    ; 1353 +А
    SUBK 3                    ; 1354 −К
    BW2 branch_135B           ; 1355 УП2

loop_1357:
    ADD A2                    ; 1357 +А ?

loop_1358:
    CALL store_bb_12E7        ; 1358 ПВ ?

loop_135A:
    RET                       ; 135A ВВ

branch_135B:
    CALL sub_0995             ; 135B ПВ
    BW1 branch_1368           ; 135D УП1
    ADD A0                    ; 135F +А
    ANDI $40                  ; 1360 ∧
    BW1 branch_1382           ; 1362 УП1
    ADD A5                    ; 1364 +А
    SUBK 1                    ; 1365 −К
    BW2 branch_1382           ; 1366 УП2

branch_1368:
    SUB A5                    ; 1368 −А ?
    BW2 branch_1379           ; 1369 УП2 ?
    SUB A1                    ; 136B −А ?
    BW2 branch_1372           ; 136C УП2 ?
    ADD A2                    ; 136E +А ?
    SUBK 3                    ; 136F −К ?
    CALL store_bb_12E4        ; 1370 ПВ ?

branch_1372:
    CALL sub_13E7             ; 1372 ПВ ?

loop_1374:
    ADDI $30                  ; 1374 +С ?
    CALL store_b0_12C0        ; 1376 ПВ ?
    RET                       ; 1378 ВВ ?

branch_1379:
    SUB A1                    ; 1379 −А ?
    BW2 loop_1374             ; 137A УП2 ?
    ADD A2                    ; 137C +А ?
    SUBK 1                    ; 137D −К ?
    CALL store_bb_12E4        ; 137E ПВ ?
    JMP loop_1374             ; 1380 БП ?

branch_1382:
    ADD A0                    ; 1382 +А
    ANDI sign_bit             ; 1383 ∧
    BW1 branch_1388           ; 1385 УП1
    ADDK 1                    ; 1387 +К ?

branch_1388:
    ST A3                     ; 1388 ↑А
    ADD A0                    ; 1389 +А
    ANDI $7F                  ; 138A ∧
    ST A0                     ; 138C ↑А
    ADD A0                    ; 138D +А
    ANDI $40                  ; 138E ∧
    BW1 branch_1396           ; 1390 УП1
    ADD A0                    ; 1392 +А
    ORI $80                   ; 1393 ∨
    ST A0                     ; 1395 ↑А

branch_1396:
    ADD A0                    ; 1396 +А
    ADDK.ST 1                 ; 1397 +К↑
    SUB A1                    ; 1398 −А
    BW2 branch_13B1           ; 1399 УП2
    ADD [$3F]                 ; 139B +Я
    SUBK 1                    ; 139D −К
    BNW1 branch_13A4          ; 139E УП0
    ADD A5                    ; 13A0 +А
    SUBK 1                    ; 13A1 −К
    BW2 branch_13B1           ; 13A2 УП2

branch_13A4:
    SUB A5                    ; 13A4 −А
    BW2 branch_13A8           ; 13A5 УП2
    SUBK 1                    ; 13A7 −К

branch_13A8:
    ADD A2                    ; 13A8 +А
    SUB A3                    ; 13A9 −А
    SUB A0                    ; 13AA −А
    BW2 branch_13B1           ; 13AB УП2
    ADD.H A0                  ; 13AD +СА
    ADDK 4                    ; 13AE +К
    BNW1 loop_1357            ; 13AF УП0

branch_13B1:
    ADD A5                    ; 13B1 +А
    SUBK 1                    ; 13B2 −К
    BW2 branch_13DA           ; 13B3 УП2
    ADD [$5B]                 ; 13B5 +Я
    SUB A0                    ; 13B7 −А
    BW2 branch_13BE           ; 13B8 УП2
    ADD [$5B]                 ; 13BA +Я ?
    JMP loop_1358             ; 13BC БП ?

branch_13BE:
    SUB A1                    ; 13BE −А
    BW2 branch_13C6           ; 13BF УП2
    ADD A2                    ; 13C1 +А ?
    SUB A3                    ; 13C2 −А ?
    SUB A0                    ; 13C3 −А ?
    CALL store_bb_12E4        ; 13C4 ПВ ?

branch_13C6:
    SUB A3                    ; 13C6 −А
    BW1 branch_13CD           ; 13C7 УП1
    ADDI $2D                  ; 13C9 +С ?
    CALL store_b0_12C0        ; 13CB ПВ ?

branch_13CD:
    ADDI $07                  ; 13CD +С
    ST A4                     ; 13CF ↑А
    ST BD                     ; 13D0 ↑В

loop_13D1:
    SUB A0                    ; 13D1 −А
    BW2 loop_135A             ; 13D2 УП2
    CALL sub_12D8             ; 13D4 ПВ
    ADD A0                    ; 13D6 +А
    SUBK.ST 1                 ; 13D7 −К↑
    JMP loop_13D1             ; 13D8 БП

branch_13DA:
    ST A6                     ; 13DA ↑А
    ADDI $10                  ; 13DB +С
    ST A7                     ; 13DD ↑А
    BANK                      ; 13DE УСП
    CALL sub_296E             ; 13DF ПВ
    ADD B2                    ; 13E1 +В
    ST [$65]                  ; 13E2 ↑Я
    DISPATCH $14              ; 13E4 ПК
    .byte lo(case_1406)       ; 13E6 dispatch offsets

; Traced
sub_13E7:
    ADDI $30                  ; 13E7 +С
    CALL store_b0_12C0        ; 13E9 ПВ

; Traced | writes $1B
sub_13EB:
    ADDI $2E                  ; 13EB +С
    CALL store_b0_12C0        ; 13ED ПВ
    ADDK 1                    ; 13EF +К
    ST A3                     ; 13F0 ↑А
    RET                       ; 13F1 ВВ

branch_13F2:
    ST A7                     ; 13F2 ↑А
    ADD BA                    ; 13F3 +В
    CALL call_08F5_0955       ; 13F4 ПВ
    ADD [$65]                 ; 13F6 +Я
    ADD B2                    ; 13F8 +В
    ANDI $01                  ; 13F9 ∧
    ADD A6                    ; 13FB +А
    ST A0                     ; 13FC ↑А
    ADD A7                    ; 13FD +А
    ST A2                     ; 13FE ↑А
    RET                       ; 13FF ВВ

.org $1400

; Traced | writes $2B
store_bb_1400:
    ST BB                     ; 1400 ↑В
    ADDI $30                  ; 1401 +С
    CALL store_bc_12EB        ; 1403 ПВ
    RET                       ; 1405 ВВ

; Traced | reads 11 addresses | writes 10 addresses
case_1406:
    SUB A1                    ; 1406 −А
    BW2 branch_148D           ; 1407 УП2
    ADD [$3F]                 ; 1409 +Я
    SUBK 1                    ; 140B −К
    BNW1 branch_14A2          ; 140C УП0
    ADDI $06                  ; 140E +С
    ADD A3                    ; 1410 +А
    ADD [$4C]                 ; 1411 +Я
    ST B0                     ; 1413 ↑В
    ADD A2                    ; 1414 +А
    SUB B0                    ; 1415 −В
    ST B0                     ; 1416 ↑В
    BW2 branch_1420           ; 1417 УП2
    ADD A2                    ; 1419 +А ?
    SUB A3                    ; 141A −А ?
    SUBK 3                    ; 141B −К ?
    SUBK 3                    ; 141C −К ?
    ST BA                     ; 141D ↑В ?
    JMP branch_1426           ; 141E БП ?

branch_1420:
    ADD B0                    ; 1420 +В
    CALL store_bb_12E4        ; 1421 ПВ
    ADD [$4C]                 ; 1423 +Я
    ST BA                     ; 1425 ↑В

branch_1426:
    CALL sub_130C             ; 1426 ПВ

loop_1428:
    CALL sub_13E7             ; 1428 ПВ
    ADD BA                    ; 142A +В
    XORI $00                  ; 142B ДС
    BW1 branch_1457           ; 142D УП1

loop_142F:
    ADDI $07                  ; 142F +С
    ST A4                     ; 1431 ↑А
    ST BD                     ; 1432 ↑В

loop_1433:
    CALL sub_12D8             ; 1433 ПВ
    ADD A3                    ; 1435 +А
    SUBK 1                    ; 1436 −К
    BW1 branch_1441           ; 1437 УП1
    ADD A0                    ; 1439 +А
    SUBK.ST 1                 ; 143A −К↑
    ADD A0                    ; 143B +А
    SUBK 1                    ; 143C −К
    BW2 branch_1441           ; 143D УП2
    CALL sub_13EB             ; 143F ПВ

branch_1441:
    ADD BA                    ; 1441 +В
    SUBK.ST 1                 ; 1442 −К↑
    ADD A2                    ; 1443 +А
    SUBK.ST 1                 ; 1444 −К↑
    ADD BA                    ; 1445 +В
    XORI $00                  ; 1446 ДС
    BW1 branch_1457           ; 1448 УП1
    ADD A2                    ; 144A +А
    SUBK 1                    ; 144B −К
    BW2 loop_1433             ; 144C УП2
    ADD BA                    ; 144E +В
    CALL store_bb_1400        ; 144F ПВ
    SUB A3                    ; 1451 −А
    BNW1 branch_1457          ; 1452 УП0
    ADD A0                    ; 1454 +А
    SUB BA                    ; 1455 −В
    ST A0                     ; 1456 ↑А

branch_1457:
    SUB A1                    ; 1457 −А
    BW2 branch_145F           ; 1458 УП2
    ADD [$3F]                 ; 145A +Я
    SUBK 1                    ; 145C −К
    BW1 branch_1462           ; 145D УП1

branch_145F:
    SUB A0                    ; 145F −А
    BW2 loop_1482             ; 1460 УП2

branch_1462:
    ADDI $45                  ; 1462 +С
    CALL store_b0_12C0        ; 1464 ПВ
    ADD.H A0                  ; 1466 +СА
    ADDK 4                    ; 1467 +К
    BNW1 branch_1470          ; 1468 УП0
    SUB A0                    ; 146A −А ?
    ST A0                     ; 146B ↑А ?
    ADDI $2D                  ; 146C +С ?
    JMP branch_1472           ; 146E БП ?

branch_1470:
    ADDI $2B                  ; 1470 +С

branch_1472:
    CALL store_b0_12C0        ; 1472 ПВ
    ADD A0                    ; 1474 +А
    ST A2                     ; 1475 ↑А
    CALL sub_00AF             ; 1476 ПВ
    ADD.H A2                  ; 1478 +СА
    ADDI $30                  ; 1479 +С
    CALL store_b0_12C0        ; 147B ПВ
    ADD.L A2                  ; 147D +МА
    ADDI $30                  ; 147E +С
    CALL store_b0_12C0        ; 1480 ПВ

loop_1482:
    ADDI $10                  ; 1482 +С
    ST A6                     ; 1484 ↑А
    ST A7                     ; 1485 ↑А
    BANK                      ; 1486 УСП
    CALL sub_296E             ; 1487 ПВ
    ADD [$65]                 ; 1489 +Я
    ST B2                     ; 148B ↑В
    RET                       ; 148C ВВ

branch_148D:
    ADD [$31]                 ; 148D +Я
    XORI $04                  ; 148F ДС
    BW1 branch_1496           ; 1491 УП1
    ADDK 3                    ; 1493 +К ?
    JMP branch_1498           ; 1494 БП ?

branch_1496:
    ADD [$5B]                 ; 1496 +Я

branch_1498:
    ST BA                     ; 1498 ↑В
    CALL sub_130C             ; 1499 ПВ
    CALL sub_1300             ; 149B ПВ
    BW1 loop_1428             ; 149D УП1

loop_149F:
    ST A3                     ; 149F ↑А
    JMP loop_142F             ; 14A0 БП

branch_14A2:
    CALL sub_1300             ; 14A2 ПВ
    BW1 branch_14A9           ; 14A4 УП1
    ADD A0                    ; 14A6 +А
    JMP branch_14AA           ; 14A7 БП

branch_14A9:
    ADDK 1                    ; 14A9 +К

branch_14AA:
    ADD [$4C]                 ; 14AA +Я
    ADD A3                    ; 14AC +А
    ADDK 1                    ; 14AD +К
    ST BA                     ; 14AE ↑В
    ADD A2                    ; 14AF +А
    SUB BA                    ; 14B0 −В
    BW2 branch_14B7           ; 14B1 УП2
    ADD A2                    ; 14B3 +А ?
    ST BA                     ; 14B4 ↑В ?
    JMP branch_14BB           ; 14B5 БП ?

branch_14B7:
    ADD A2                    ; 14B7 +А
    SUB BA                    ; 14B8 −В
    CALL store_bb_12E4        ; 14B9 ПВ

branch_14BB:
    ADD BA                    ; 14BB +В
    SUB A3                    ; 14BC −А
    SUBK 1                    ; 14BD −К
    ST BA                     ; 14BE ↑В
    CALL sub_130C             ; 14BF ПВ
    CALL sub_1300             ; 14C1 ПВ
    BNW1 loop_149F            ; 14C3 УП0
    CALL sub_13E7             ; 14C5 ПВ
    ADD BA                    ; 14C7 +В
    SUBK.ST 1                 ; 14C8 −К↑
    SUB BA                    ; 14C9 −В
    BW2 loop_1482             ; 14CA УП2
    SUB A0                    ; 14CC −А
    SUB BA                    ; 14CD −В
    BW2 branch_14D9           ; 14CE УП2
    SUB A0                    ; 14D0 −А
    CALL store_bb_1400        ; 14D1 ПВ
    ADD BA                    ; 14D3 +В
    ADD A0                    ; 14D4 +А
    ST BA                     ; 14D5 ↑В
    ST A0                     ; 14D6 ↑А
    JMP loop_142F             ; 14D7 БП

branch_14D9:
    ADD BA                    ; 14D9 +В ?
    CALL store_bb_1400        ; 14DA ПВ ?
    JMP loop_1482             ; 14DC БП ?
    .byte $F4, $F5, $F6, $F7, $B4, $75, $68, $2E ; 14DE unclassified
    .byte $E8, $3B, $22, $00, $22, $00, $B7, $5C ; 14E6 unclassified
    .byte $2E, $F2, $2F, $E8, $B6, $5C, $2E, $F8 ; 14EE unclassified
    .byte $2F, $E8, $B5, $5C, $2F, $E2, $38, $38 ; 14F6 unclassified
    .byte $26, $3B            ; 14FE unclassified

.org $1500
    .byte $F0, $8F, $20, $10, $2C, $0F, $15, $72 ; 1500 unclassified
    .byte $15, $B2, $2D, $06, $30, $0F, $10, $1F ; 1508 unclassified
    .byte $36, $2D, $0C, $23, $0F, $29, $27, $21 ; 1510 unclassified
    .byte $10, $2D, $21, $23, $64, $0D, $82, $2F ; 1518 unclassified
    .byte $0C, $6F, $1F, $5E, $23, $05, $14, $DE ; 1520 unclassified
    .byte $F6, $F7, $F5, $24, $00, $F4, $15, $CE ; 1528 unclassified
    .byte $B4, $27, $C0, $23, $08, $29, $15, $5B ; 1530 unclassified
    .byte $2D, $0C, $B6, $20, $10, $2D, $4A, $B6 ; 1538 unclassified
    .byte $3F, $BF, $F4, $15, $CE, $B4, $09, $E8 ; 1540 unclassified
    .byte $2F, $38, $B5, $09, $E8, $6C, $14, $DE ; 1548 unclassified
    .byte $1F, $5E, $6C, $15, $72, $15, $B2, $2D ; 1550 unclassified
    .byte $0F, $2F, $0C, $C0, $1F, $51, $2D, $71 ; 1558 unclassified
    .byte $6F, $29, $21, $03, $30, $15, $6A, $5B ; 1560 unclassified
    .byte $6F, $6C, $01, $15, $6C, $68, $3B, $23 ; 1568 unclassified
    .byte $00, $3B, $F2, $1F, $36, $2D, $B1, $23 ; 1570 unclassified
    .byte $0C, $1F, $5E, $6D, $14, $DE, $23, $0C ; 1578 unclassified
    .byte $29, $15, $5B, $2D, $B1, $F6, $F7, $F5 ; 1580 unclassified
    .byte $23, $0D, $29, $15, $5B, $2D, $B1, $27 ; 1588 unclassified
    .byte $F4, $B6, $20, $10, $2D, $A8, $B6, $3F ; 1590 unclassified
    .byte $72, $2D, $A4, $BF, $74, $68, $2E, $6C ; 1598 unclassified
    .byte $15, $CE, $2F, $88, $B4, $FF, $2F, $A0 ; 15A0 unclassified
    .byte $23, $08, $1F, $5E, $B4, $75, $68, $2E ; 15A8 unclassified
    .byte $6C, $3B, $2D, $BA, $23, $12, $0D, $89 ; 15B0 unclassified
    .byte $2F, $6F, $73, $2C, $6F, $B0, $20, $02 ; 15B8 unclassified
    .byte $2D, $C6, $B0, $5C, $2F, $6C, $15, $A8 ; 15C0 unclassified
    .byte $23, $65, $0D, $82, $2F, $6F, $76, $2C ; 15C8 unclassified
    .byte $D9, $B7, $20, $17, $2C, $D9, $23, $1F ; 15D0 unclassified
    .byte $F7, $B5, $B4, $F5, $B7, $5C, $2E, $E1 ; 15D8 unclassified
    .byte $3B, $B6, $5C, $3B, $38, $38, $38, $38 ; 15E0 unclassified
    .byte $38, $38, $38, $0C, $50, $30, $0F, $10 ; 15E8 unclassified

; Traced | reads $31
case_15F0:
    ADD [$31]                 ; 15F0 +Я
    DISPATCH $15              ; 15F2 ПК
    .byte lo(dispatch_15FA)   ; 15F4 dispatch offsets
    .byte $FA                 ; 15F5 unclassified
    .byte lo(dispatch_15FD), lo(return_15F9) ; 15F6 dispatch offsets
    .byte $26                 ; 15F8 unclassified

; Traced
return_15F9:
    RET                       ; 15F9 ВВ

; Traced
dispatch_15FA:
    DISPATCH $25              ; 15FA ПК
    .byte lo(case_25A5)       ; 15FC dispatch offsets

; Traced
dispatch_15FD:
    DISPATCH $29              ; 15FD ПК
    .byte lo(call_222C_290A)  ; 15FF dispatch offsets
