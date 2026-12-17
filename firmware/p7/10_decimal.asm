; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1000

loop_1000:
    ADD A0                    ; 1000 +А
    SUBK.ST 1                 ; 1001 −К↑

; Traced | reads 9 addresses | writes 9 addresses
sub_1002:
    ADD [A0]                  ; 1002 +(А)
    ST [A1]                   ; 1003 ↑(А)
    ADD A1                    ; 1004 +А
    SUBK.ST 1                 ; 1005 −К↑
    ADD A0                    ; 1006 +А
    ANDI $07                  ; 1007 ∧
    BNW1 loop_1000            ; 1009 УП0
    RET                       ; 100B ВВ

; Traced
call_1B00_100C:
    CALL exchange_decimal_bytes ; 100C ПВ

; observed · Division probe only among 9+3, 9-3, 9*3, 9/3 and 9
; Traced | reads 13 addresses | writes 11 addresses
divide_path:
    CALL sub_1C05             ; 100E ПВ
    ADD B2                    ; 1010 +В
    SUB B3                    ; 1011 −В
    ST B2                     ; 1012 ↑В
    CALL begin_long_clear     ; 1013 ПВ
    SUB [A0]                  ; 1015 −(А)
    BW2 branch_10FE           ; 1016 УП2
    CALL sub_111A             ; 1018 ПВ
    ADD B4                    ; 101A +В
    ST B4                     ; 101B ↑В
    CALL begin_short_clear    ; 101C ПВ
    ADD A0                    ; 101E +А
    ST A2                     ; 101F ↑А
    ORI $10                   ; 1020 ∨
    ST A1                     ; 1022 ↑А
    CALL sub_1308             ; 1023 ПВ
    SUB B4                    ; 1025 −В
    BNW1 branch_1030          ; 1026 УП0
    ADD B2                    ; 1028 +В
    SUBK.ST 1                 ; 1029 −К↑
    CALL sub_111A             ; 102A ПВ
    ADD B4                    ; 102C +В
    ST B4                     ; 102D ↑В
    CALL sub_1104             ; 102E ПВ

branch_1030:
    CALL begin_digit_clear    ; 1030 ПВ
    ST A1                     ; 1032 ↑А
    ADD A0                    ; 1033 +А
    ADD A0                    ; 1034 +А
    ST A2                     ; 1035 ↑А
    JMP branch_1039           ; 1036 БП

loop_1038:
    ADD.H [A2]                ; 1038 +С(А)

branch_1039:
    CALL sub_1117             ; 1039 ПВ
    ST.H [A0]                 ; 103B ↑С(А)
    ADD A2                    ; 103C +А
    ADDK.ST 1                 ; 103D +К↑
    ADD.L [A2]                ; 103E +М(А)
    CALL sub_1117             ; 103F ПВ
    ST.L [A0]                 ; 1041 ↑М(А)
    ADD A0                    ; 1042 +А
    SUBK.ST 1                 ; 1043 −К↑
    ADD A1                    ; 1044 +А
    ADDK.ST 1                 ; 1045 +К↑
    ADD B1                    ; 1046 +В
    SUB A0                    ; 1047 −А
    BNW1 loop_1038            ; 1048 УП0
    CALL store_a0_0900        ; 104A ПВ
    ADD B4                    ; 104C +В
    ST.H [A1]                 ; 104D ↑С(А)
    ADD B4                    ; 104E +В
    ANDI sign_bit             ; 104F ∧
    ST B4                     ; 1051 ↑В
    CALL finish_arithmetic    ; 1052 ПВ
    RET                       ; 1054 ВВ

; Traced | reads $1B | writes $1B,$23
call_1C1D_1055:
    CALL begin_long_clear     ; 1055 ПВ
    CALL sub_17C9             ; 1057 ПВ
    ST B3                     ; 1059 ↑В
    ADD A3                    ; 105A +А
    ADDK.ST 2                 ; 105B +К↑

; observed · Prefix shared with trainer $0686
; Traced | reads 13 addresses | writes 15 addresses
decimal_sequence:
    CALL sub_1C08             ; 105C ПВ
    ORI $17                   ; 105E ∨
    ST A0                     ; 1060 ↑А
    ADD A0                    ; 1061 +А
    ST A2                     ; 1062 ↑А
    CALL store_a0_17CB        ; 1063 ПВ
    ADD B2                    ; 1065 +В
    SUB B3                    ; 1066 −В
    ST B2                     ; 1067 ↑В
    ADD B2                    ; 1068 +В
    ADD B2                    ; 1069 +В
    BW2 branch_10B1           ; 106A УП2
    CALL sub_112E             ; 106C ПВ
    ST.H [A2]                 ; 106E ↑С(А)
    ADD A0                    ; 106F +А
    ST B3                     ; 1070 ↑В
    SUB B2                    ; 1071 −В
    BW2 branch_10AD           ; 1072 УП2
    ORI $08                   ; 1074 ∨
    CALL store_a0_0900        ; 1076 ПВ
    ADD.H [A2]                ; 1078 +С(А)
    SUBK 1                    ; 1079 −К
    BW1 branch_1084           ; 107A УП1

loop_107C:
    CALL sub_112E             ; 107C ПВ
    ST.H [A2]                 ; 107E ↑С(А)
    CALL sub_1100             ; 107F ПВ
    SUB B2                    ; 1081 −В
    BW2 branch_1098           ; 1082 УП2

branch_1084:
    CALL sub_112E             ; 1084 ПВ
    ST.L [A2]                 ; 1086 ↑М(А)
    CALL sub_1100             ; 1087 ПВ
    ADD A2                    ; 1089 +А
    SUBK.ST 1                 ; 108A −К↑
    BNW1 branch_1092          ; 108B УП0
    SUB B2                    ; 108D −В
    BW2 branch_1097           ; 108E УП2
    JMP loop_107C             ; 1090 БП

branch_1092:
    CALL begin_digit_clear    ; 1092 ПВ ?
    CALL store_a0_17CB        ; 1094 ПВ ?
    ADD B2                    ; 1096 +В ?

branch_1097:
    SUBK 1                    ; 1097 −К

branch_1098:
    ADDI $2E                  ; 1098 +С
    SUB A2                    ; 109A −А
    SUB A2                    ; 109B −А

loop_109C:
    ADD B4                    ; 109C +В

loop_109D:
    ST A2                     ; 109D ↑А
    SUB.L A3                  ; 109E −МА
    BW2 branch_10B5           ; 109F УП2
    ST A1                     ; 10A1 ↑А
    ADD A2                    ; 10A2 +А
    ST [$5A]                  ; 10A3 ↑Я
    ORI $10                   ; 10A5 ∨
    CALL store_a0_1241        ; 10A7 ПВ
    ADD [$5A]                 ; 10A9 +Я
    ST B2                     ; 10AB ↑В
    RET                       ; 10AC ВВ

branch_10AD:
    ADD.H [A2]                ; 10AD +С(А)
    SUBK 1                    ; 10AE −К
    BW1 loop_109C             ; 10AF УП1

branch_10B1:
    ORI $40                   ; 10B1 ∨
    JMP loop_109D             ; 10B3 БП

branch_10B5:
    ORI $11                   ; 10B5 ∨
    ADD B1                    ; 10B7 +В
    ST A0                     ; 10B8 ↑А
    ADD A2                    ; 10B9 +А
    ST [$55]                  ; 10BA ↑Я
    ADD B7                    ; 10BC +В
    ST A1                     ; 10BD ↑А
    ADD BB                    ; 10BE +В
    ST A2                     ; 10BF ↑А
    ADD A2                    ; 10C0 +А
    PAGE                      ; 10C1 УСМ
    ADD [$55]                 ; 10C2 +Я
    ST [A1]                   ; 10C4 ↑(А)
    ADD A1                    ; 10C5 +А
    ADDK.ST 1                 ; 10C6 +К↑
    BW2 branch_10CB           ; 10C7 УП2
    JMP branch_10CD           ; 10C9 БП

branch_10CB:
    ADD A2                    ; 10CB +А ?
    ADDK.ST 1                 ; 10CC +К↑ ?

branch_10CD:
    CALL sub_1243             ; 10CD ПВ
    ADD B2                    ; 10CF +В
    ADD B3                    ; 10D0 +В
    ST B2                     ; 10D1 ↑В
    PAGE                      ; 10D2 УСМ
    CALL call_1C20_1698       ; 10D3 ПВ
    RET                       ; 10D5 ВВ

; Traced | reads 5 addresses | writes 5 addresses
call_16F7_10D6:
    CALL sub_16F7             ; 10D6 ПВ
    ADD [$77]                 ; 10D8 +Я
    ST B6                     ; 10DA ↑В
    ADD [$78]                 ; 10DB +Я
    ST B0                     ; 10DD ↑В
    ADD [$8A]                 ; 10DE +Я
    SUBK.ST 2                 ; 10E0 −К↑
    ADD B6                    ; 10E1 +В
    ST B7                     ; 10E2 ↑В
    ADD B0                    ; 10E3 +В
    ST BB                     ; 10E4 ↑В

; Traced | reads $7A,$7B | writes $2A,$2C
sub_10E5:
    ADD [$7A]                 ; 10E5 +Я
    ST BC                     ; 10E7 ↑В
    ADD [$7B]                 ; 10E8 +Я
    ST BA                     ; 10EA ↑В
    RET                       ; 10EB ВВ

; Traced | reads $1D,$2E | writes $2E
sub_10EC:
    ADD BE                    ; 10EC +В
    XORI $01                  ; 10ED ДС
    BNW1 branch_10F9          ; 10EF УП0
    ADD.H A5                  ; 10F1 +СА
    XORI $02                  ; 10F2 ДС
    BW1 branch_10F9           ; 10F4 УП1
    CALL call_0421_0B00       ; 10F6 ПВ
    RET                       ; 10F8 ВВ

branch_10F9:
    ADD BE                    ; 10F9 +В
    SUBK.ST 1                 ; 10FA −К↑
    CALL sub_0F03             ; 10FB ПВ
    RET                       ; 10FD ВВ

branch_10FE:
    CALL zero_divisor_path    ; 10FE ПВ

.org $1100

; Traced | reads $18,$22 | writes $22,$23
sub_1100:
    ADD A0                    ; 1100 +А
    ST B3                     ; 1101 ↑В
    ADD B2                    ; 1102 +В
    SUBK.ST 1                 ; 1103 −К↑

; Traced | reads $18 | writes $18,$19
sub_1104:
    ORI $07                   ; 1104 ∨
    ST A0                     ; 1106 ↑А
    ADD A0                    ; 1107 +А
    ST A1                     ; 1108 ↑А
    JMP sub_110F              ; 1109 БП

loop_110B:
    ADD.H [A0]                ; 110B +С(А)
    ST.L [A1]                 ; 110C ↑М(А)
    ADD A1                    ; 110D +А
    SUBK.ST 1                 ; 110E −К↑

; Traced | reads 10 addresses | writes 10 addresses
sub_110F:
    ADD.L [A0]                ; 110F +М(А)
    ST.H [A1]                 ; 1110 ↑С(А)
    ADD A0                    ; 1111 +А
    SUBK.ST 1                 ; 1112 −К↑
    BW1 loop_110B             ; 1113 УП1
    ST.L [A1]                 ; 1115 ↑М(А)
    RET                       ; 1116 ВВ

; Traced | reads $19 | writes $19
sub_1117:
    ADDK 3                    ; 1117 +К
    ST.H A1                   ; 1118 ↑СА
    ADD A1                    ; 1119 +А

; Traced | reads 26 addresses | writes 10 addresses
sub_111A:
    XORI $08                  ; 111A ДС
    ST A1                     ; 111C ↑А
    ST B3                     ; 111D ↑В
    ADDI $06                  ; 111E +С

; observed · Flags study, BCD subtraction at 1125
decimal_loop:
    ADD B3                    ; 1120 +В
    ADDK.ST 1                 ; 1121 +К↑
    BW1 branch_112A           ; 1122 УП1
    ADD A1                    ; 1124 +А
    BCDSUB                    ; 1125 ЦВЧ
    BW2 decimal_loop          ; 1126 УП2
    ADD A1                    ; 1128 +А
    BCDADD                    ; 1129 ЦСЛ

branch_112A:
    ORI $F9                   ; 112A ∨
    ADD B3                    ; 112C +В
    RET                       ; 112D ВВ

; Traced | reads $23 | writes $18
sub_112E:
    ADD B3                    ; 112E +В
    ST A0                     ; 112F ↑А
    JMP sub_111A              ; 1130 БП

; Traced | reads $1D
sub_1132:
    SUB A5                    ; 1132 −А
    BW2 branch_11F7           ; 1133 УП2

; Traced | reads 8 addresses | writes $1F,$2D,$39,$3A
sub_1135:
    ADD A5                    ; 1135 +А
    ST [$3A]                  ; 1136 ↑Я
    ADD BC                    ; 1138 +В
    ADDI $DF                  ; 1139 +С
    ST A7                     ; 113B ↑А
    BW2 branch_113F           ; 113C УП2
    SUBK 1                    ; 113E −К

branch_113F:
    ADD BA                    ; 113F +В
    ST BD                     ; 1140 ↑В
    JMP branch_114B           ; 1141 БП

loop_1143:
    ADD A7                    ; 1143 +А
    ADDI $DE                  ; 1144 +С
    ST A7                     ; 1146 ↑А
    BW2 branch_114B           ; 1147 УП2
    ADD BD                    ; 1149 +В
    SUBK.ST 1                 ; 114A −К↑

branch_114B:
    ADD [$47]                 ; 114B +Я
    SUB BD                    ; 114D −В
    BW2 branch_1152           ; 114E УП2
    JMP branch_1157           ; 1150 БП

branch_1152:
    ADD [$46]                 ; 1152 +Я
    SUB A7                    ; 1154 −А
    BW2 branch_1160           ; 1155 УП2

branch_1157:
    CALL previous_program_byte ; 1157 ПВ
    ADD [$3A]                 ; 1159 +Я
    SUB A5                    ; 115B −А
    SUBK 1                    ; 115C −К
    BW2 loop_1143             ; 115D УП2
    ADDK 1                    ; 115F +К

branch_1160:
    ST [$39]                  ; 1160 ↑Я
    RET                       ; 1162 ВВ

; Traced
call_1B00_1163:
    CALL exchange_decimal_bytes ; 1163 ПВ

; Traced | reads 21 addresses | writes $18,$19,$24
call_1C00_1165:
    CALL extract_sign         ; 1165 ПВ
    ADD A0                    ; 1167 +А
    ADD B4                    ; 1168 +В
    SUBK 1                    ; 1169 −К
    BW2 branch_1179           ; 116A УП2
    ADD B4                    ; 116C +В
    ANDI $F0                  ; 116D ∧
    BW1 branch_1173           ; 116F УП1
    CALL exchange_decimal_bytes ; 1171 ПВ

branch_1173:
    ADD B2                    ; 1173 +В
    SUB B3                    ; 1174 −В
    ST B4                     ; 1175 ↑В
    SUB B4                    ; 1176 −В
    BW2 branch_117E           ; 1177 УП2

branch_1179:
    ADD B4                    ; 1179 +В
    ADD B4                    ; 117A +В
    BW2 loop_1194             ; 117B УП2
    RET                       ; 117D ВВ

branch_117E:
    CALL begin_digit_clear    ; 117E ПВ
    ORI $0F                   ; 1180 ∨
    ST A1                     ; 1182 ↑А

loop_1183:
    PAGE                      ; 1183 УСМ
    SUB [A1]                  ; 1184 −(А)
    SUBK 1                    ; 1185 −К
    ADD [A0]                  ; 1186 +(А)
    BW2 branch_11A9           ; 1187 УП2
    SUB [A0]                  ; 1189 −(А)
    SUBK 1                    ; 118A −К
    ADD [A1]                  ; 118B +(А)
    BW2 loop_1194             ; 118C УП2
    ADD A1                    ; 118E +А
    SUBK.ST 1                 ; 118F −К↑
    ADD A0                    ; 1190 +А
    SUBK.ST 1                 ; 1191 −К↑
    BW1 loop_1183             ; 1192 УП1

loop_1194:
    ADDK 1                    ; 1194 +К
    RET                       ; 1195 ВВ

; Traced | reads 20 addresses | writes $00,$08,$18,$19
store_a0_1196:
    ST A0                     ; 1196 ↑А
    ORI $08                   ; 1197 ∨
    ST A1                     ; 1199 ↑А
    ADD B2                    ; 119A +В
    ST [A0]                   ; 119B ↑(А)
    ADD B3                    ; 119C +В
    ST [A1]                   ; 119D ↑(А)

loop_119E:
    ADD [A0]                  ; 119E +(А)
    SUB [A1]                  ; 119F −(А)
    SUBK 1                    ; 11A0 −К
    BW2 loop_1194             ; 11A1 УП2
    ADD A0                    ; 11A3 +А
    ADDK.ST 1                 ; 11A4 +К↑
    ADD A1                    ; 11A5 +А
    ADDK.ST 1                 ; 11A6 +К↑
    BNW1 loop_119E            ; 11A7 УП0

branch_11A9:
    RET                       ; 11A9 ВВ

; Traced | reads $1B | writes $1B | devices 6 addresses
device_io_11AA:
    XCHG                      ; 11AA Обмен
    ST.L A3                   ; 11AB ↑МА
    IO                        ; 11AC Вызов
    ST.L A3                   ; 11AD ↑МА
    BNW1 branch_11F9          ; 11AE УП0
    ADD.L A3                  ; 11B0 +МА
    XORI $02                  ; 11B1 ДС
    BNW1 branch_11FB          ; 11B3 УП0
    RET                       ; 11B5 ВВ

; Traced | reads 19 addresses | writes 10 addresses
sub_11B6:
    ADD [$4A]                 ; 11B6 +Я
    ADDK 1                    ; 11B8 +К
    ST A0                     ; 11B9 ↑А
    ADD A0                    ; 11BA +А
    XORI $F0                  ; 11BB ДС
    BW1 branch_11E9           ; 11BD УП1
    PAGE                      ; 11BF УСМ
    ADD [A0]                  ; 11C0 +(А)
    ST BE                     ; 11C1 ↑В
    ADD A0                    ; 11C2 +А
    ADDK.ST 1                 ; 11C3 +К↑
    ADD [A0]                  ; 11C4 +(А)
    ST B4                     ; 11C5 ↑В
    ADD A0                    ; 11C6 +А
    ADDK.ST 1                 ; 11C7 +К↑
    ADD [A0]                  ; 11C8 +(А)
    ST A5                     ; 11C9 ↑А
    SUB A5                    ; 11CA −А
    BW2 branch_11EB           ; 11CB УП2
    CALL sub_1135             ; 11CD ПВ
    SUBK 1                    ; 11CF −К
    ADD [$39]                 ; 11D0 +Я
    BNW1 branch_11FD          ; 11D2 УП0
    ADD A7                    ; 11D4 +А
    SUBK 2                    ; 11D5 −К
    ST [$4B]                  ; 11D6 ↑Я
    BW2 branch_11DB           ; 11D8 УП2
    SUBK 1                    ; 11DA −К ?

branch_11DB:
    ADD BD                    ; 11DB +В
    ST [$4C]                  ; 11DC ↑Я

loop_11DE:
    ADD BE                    ; 11DE +В
    ST BD                     ; 11DF ↑В
    ADD B4                    ; 11E0 +В
    ST A7                     ; 11E1 ↑А
    ST [$60]                  ; 11E2 ↑Я
    ADD A0                    ; 11E4 +А
    ST [$4A]                  ; 11E5 ↑Я
    CALL sub_180D             ; 11E7 ПВ

branch_11E9:
    CALL store_82_06B8        ; 11E9 ПВ

branch_11EB:
    ADD BC                    ; 11EB +В
    SUBK 1                    ; 11EC −К
    ST [$4B]                  ; 11ED ↑Я
    BW2 branch_11F2           ; 11EF УП2
    SUBK 1                    ; 11F1 −К ?

branch_11F2:
    ADD BA                    ; 11F2 +В
    ST [$4C]                  ; 11F3 ↑Я
    JMP loop_11DE             ; 11F5 БП

branch_11F7:
    CALL sub_13E0             ; 11F7 ПВ ?

branch_11F9:
    CALL sub_13C6             ; 11F9 ПВ ?

branch_11FB:
    CALL sub_13C5             ; 11FB ПВ ?

branch_11FD:
    CALL sub_13E4             ; 11FD ПВ ?
    .byte $00                 ; 11FF unclassified

.org $1200

; Traced | reads 8 addresses | writes 27 addresses
sub_1200:
    ADD B7                    ; 1200 +В
    ST A1                     ; 1201 ↑А
    ADD BB                    ; 1202 +В
    ST A2                     ; 1203 ↑А
    ORI $09                   ; 1204 ∨
    SUB B1                    ; 1206 −В
    ADD B7                    ; 1207 +В
    ST B7                     ; 1208 ↑В
    BW2 branch_120D           ; 1209 УП2
    JMP branch_120F           ; 120B БП

branch_120D:
    ADD BB                    ; 120D +В ?
    ADDK.ST 1                 ; 120E +К↑ ?

branch_120F:
    ADD BB                    ; 120F +В
    SUB A6                    ; 1210 −А
    BW2 branch_1215           ; 1211 УП2
    JMP branch_121B           ; 1213 БП

branch_1215:
    ADD B8                    ; 1215 +В
    SUB B7                    ; 1216 −В
    BW2 branch_121B           ; 1217 УП2
    CALL sub_13DD             ; 1219 ПВ ?

branch_121B:
    ADD A2                    ; 121B +А
    PAGE                      ; 121C УСМ
    ADD A4                    ; 121D +А
    ST [A1]                   ; 121E ↑(А)
    ADD A1                    ; 121F +А
    ADDK 1                    ; 1220 +К

; Traced | reads 5 addresses | writes 226 addresses
store_a1_1221:
    ST A1                     ; 1221 ↑А
    BW2 branch_1226           ; 1222 УП2
    JMP branch_1228           ; 1224 БП

branch_1226:
    ADD A2                    ; 1226 +А ?
    ADDK.ST 1                 ; 1227 +К↑ ?

branch_1228:
    ADD A2                    ; 1228 +А
    PAGE                      ; 1229 УСМ
    ADD B1                    ; 122A +В
    ST A0                     ; 122B ↑А
    ADD B2                    ; 122C +В
    JMP branch_124B           ; 122D БП

; Traced | reads $22 | writes $19,$23
sub_122F:
    ADD B2                    ; 122F +В
    ST B3                     ; 1230 ↑В
    ORI $08                   ; 1231 ∨
    ST A1                     ; 1233 ↑А
    JMP store_a0_1241         ; 1234 БП

; Traced | writes $2F
sub_1236:
    ORI $C8                   ; 1236 ∨
    ST BF                     ; 1238 ↑В

; Traced | reads $1C
sub_1239:
    SUB.H A4                  ; 1239 −СА
    BNW1 branch_125B          ; 123A УП0

; Traced | reads $23 | writes $19,$22
sub_123C:
    ADD B3                    ; 123C +В
    ST B2                     ; 123D ↑В
    ST A1                     ; 123E ↑А

; Traced
sub_123F:
    ADDI $08                  ; 123F +С

; Traced | writes $18,$1A
store_a0_1241:
    ST A0                     ; 1241 ↑А
    ST A2                     ; 1242 ↑А

; Traced | reads 28 addresses | writes 227 addresses
sub_1243:
    PAGE                      ; 1243 УСМ
    ADD [A0]                  ; 1244 +(А)
    ST [$55]                  ; 1245 ↑Я
    ADD A2                    ; 1247 +А
    PAGE                      ; 1248 УСМ
    ADD [$55]                 ; 1249 +Я

branch_124B:
    ST [A1]                   ; 124B ↑(А)
    ADD A0                    ; 124C +А
    ADDK.ST 1                 ; 124D +К↑
    ADD A1                    ; 124E +А
    ADDK.ST 1                 ; 124F +К↑
    BW2 branch_1254           ; 1250 УП2
    JMP branch_1256           ; 1252 БП

branch_1254:
    ADD A2                    ; 1254 +А ?
    ADDK.ST 1                 ; 1255 +К↑ ?

branch_1256:
    ADD A0                    ; 1256 +А
    ANDI $07                  ; 1257 ∧
    BNW1 sub_1243             ; 1259 УП0

branch_125B:
    RET                       ; 125B ВВ

; observed · Call $1E49 then $0809
; Traced
emit_character:
    CALL choose_output        ; 125C ПВ
    CALL sub_0809             ; 125E ПВ
    RET                       ; 1260 ВВ

loop_1261:
    CALL sub_1E41             ; 1261 ПВ
    ST B4                     ; 1263 ↑В

; Traced | reads $1C,$24,$25,$45 | writes $1C,$24,$25
sub_1264:
    SUB B5                    ; 1264 −В
    BW2 branch_1277           ; 1265 УП2
    ADD B5                    ; 1267 +В
    SUBK.ST 1                 ; 1268 −К↑
    CALL sub_1E44             ; 1269 ПВ
    ADD [$45]                 ; 126B +Я
    SUBK 1                    ; 126D −К
    ST A4                     ; 126E ↑А
    ADD B4                    ; 126F +В
    SUB A4                    ; 1270 −А
    BW2 loop_1261             ; 1271 УП2
    ADD B4                    ; 1273 +В
    ADDK.ST 1                 ; 1274 +К↑
    JMP sub_1264              ; 1275 БП

branch_1277:
    RET                       ; 1277 ВВ

; Traced | reads $1C,$24,$45 | writes $1C,$24
sub_1278:
    ADD [$45]                 ; 1278 +Я
    SUBK 1                    ; 127A −К
    ST A4                     ; 127B ↑А
    ADD B4                    ; 127C +В
    SUB A4                    ; 127D −А
    BW2 branch_1286           ; 127E УП2
    CALL sub_1E40             ; 1280 ПВ
    CALL sub_1E42             ; 1282 ПВ
    ADD A4                    ; 1284 +А
    ST B4                     ; 1285 ↑В

branch_1286:
    RET                       ; 1286 ВВ

; Traced | reads $1D
call_0914_1287:
    CALL previous_program_byte ; 1287 ПВ
    ADD.H A5                  ; 1289 +СА
    DISPATCH $12              ; 128A ПК
    .byte $87                 ; 128C unclassified
    .byte lo(case_1296), lo(call_0BC2_12AA), lo(call_12E3_12AE), lo(call_0BC1_12BA) ; 128D dispatch offsets
    .byte $87                 ; 1291 unclassified
    .byte lo(call_0914_1287), lo(call_0914_1287), lo(call_0914_1287), lo(call_0914_1287) ; 1292 dispatch offsets

; Traced | reads $1D
case_1296:
    ADD A5                    ; 1296 +А
    XORI $16                  ; 1297 ДС
    BW1 return_12BE           ; 1299 УП1
    ADD.L A5                  ; 129B +МА
    ADDI $F4                  ; 129C +С
    DISPATCH $12              ; 129E ПК
    .byte lo(return_12BE), lo(call_12EF_12A4) ; 12A0 dispatch offsets
    .byte $87                 ; 12A2 unclassified
    .byte lo(call_0DC3_12B6)  ; 12A3 dispatch offsets

; Traced
call_12EF_12A4:
    CALL call_0914_12EF       ; 12A4 ПВ
    BW1 call_0914_1287        ; 12A6 УП1
    JMP call_12EF_12A4        ; 12A8 БП

; Traced
call_0BC2_12AA:
    CALL sub_0BC2             ; 12AA ПВ
    JMP call_0914_1287        ; 12AC БП

; Traced
call_12E3_12AE:
    CALL sub_12E3             ; 12AE ПВ
    BW1 call_0DC3_12B6        ; 12B0 УП1
    CALL sub_0BBF             ; 12B2 ПВ
    JMP call_0914_1287        ; 12B4 БП

; Traced
call_0DC3_12B6:
    CALL call_0914_0DC3       ; 12B6 ПВ
    JMP call_0914_1287        ; 12B8 БП

; Traced
call_0BC1_12BA:
    CALL sub_0BC1             ; 12BA ПВ
    JMP call_0914_1287        ; 12BC БП

; Traced
return_12BE:
    RET                       ; 12BE ВВ
    .byte $12, $EF, $2D, $D7, $B5, $20, $1F, $2C ; 12BF unclassified
    .byte $CE, $0D, $C3, $12, $EF, $2D, $D7, $B5 ; 12C7 unclassified
    .byte $20, $2C, $2C, $D5, $0B, $C2, $0B, $C2 ; 12CF unclassified
    .byte $3B                 ; 12D7 unclassified

; Traced | writes $1D
call_0BC2_12D8:
    CALL sub_0BC2             ; 12D8 ПВ
    CALL call_0914_0DC3       ; 12DA ПВ
    CALL call_0914_0DC3       ; 12DC ПВ
    ST A5                     ; 12DE ↑А
    ADDK.ST 2                 ; 12DF +К↑
    CALL sub_0DC5             ; 12E0 ПВ
    RET                       ; 12E2 ВВ

; Traced | reads $1D
sub_12E3:
    ADD A5                    ; 12E3 +А
    XORI $32                  ; 12E4 ДС
    RET                       ; 12E6 ВВ

; Traced | reads $1D
sub_12E7:
    ADD A5                    ; 12E7 +А
    XORI $33                  ; 12E8 ДС
    RET                       ; 12EA ВВ

; Traced | reads $1D
sub_12EB:
    ADD A5                    ; 12EB +А
    XORI $2F                  ; 12EC ДС
    RET                       ; 12EE ВВ

; Traced | reads $1D
call_0914_12EF:
    CALL previous_program_byte ; 12EF ПВ
    ADD A5                    ; 12F1 +А
    XORI $1C                  ; 12F2 ДС
    RET                       ; 12F4 ВВ

; Traced | reads $23 | writes $1C
sub_12F5:
    ADD B3                    ; 12F5 +В
    ST A4                     ; 12F6 ↑А
    CALL call_1602_15A2       ; 12F7 ПВ

; Traced | reads $1C | writes $1C,$23
sub_12F9:
    ADD A4                    ; 12F9 +А
    ST B3                     ; 12FA ↑В
    ST A4                     ; 12FB ↑А
    ORI $E0                   ; 12FC ∨
    CALL store_bf_151F        ; 12FE ПВ

.org $1300

loop_1300:
    ADD [A0]                  ; 1300 +(А)
    ST [A1]                   ; 1301 ↑(А)
    ADD A1                    ; 1302 +А
    ADDK.ST 1                 ; 1303 +К↑
    ADD.L [A0]                ; 1304 +М(А)
    ST.H [A2]                 ; 1305 ↑С(А)
    ADD A2                    ; 1306 +А
    ADDK.ST 1                 ; 1307 +К↑

; Traced | reads 11 addresses | writes 19 addresses
sub_1308:
    ADD.H [A0]                ; 1308 +С(А)
    ST.L [A2]                 ; 1309 ↑М(А)
    ADD A0                    ; 130A +А
    ADDK.ST 1                 ; 130B +К↑
    BNW1 loop_1300            ; 130C УП0
    ST [A1]                   ; 130E ↑(А)
    ST.H [A2]                 ; 130F ↑С(А)
    RET                       ; 1310 ВВ

loop_1311:
    ORI $9C                   ; 1311 ∨
    ADD A1                    ; 1313 +А
    ST A1                     ; 1314 ↑А
    ADD [$11]                 ; 1315 +Я
    ADDK 1                    ; 1317 +К

; Traced | reads $11,$19 | writes $11,$19,$1A
store_11_1318:
    ST [$11]                  ; 1318 ↑Я
    ORI $9C                   ; 131A ∨
    ADD A1                    ; 131C +А
    BW2 loop_1311             ; 131D УП2
    ADD A1                    ; 131F +А
    ST A2                     ; 1320 ↑А

; Traced | reads $1A | writes $1A
sub_1321:
    ADD A2                    ; 1321 +А
    ANDI $F8                  ; 1322 ∧
    ADD A2                    ; 1324 +А
    ST A2                     ; 1325 ↑А
    SUB.H A2                  ; 1326 −СА
    BW1 branch_133F           ; 1327 УП1
    ADD.H A2                  ; 1329 +СА
    ADD.H A2                  ; 132A +СА
    BNW1 branch_1335          ; 132B УП0
    ADD.H A2                  ; 132D +СА
    ADDK 4                    ; 132E +К
    BNW1 branch_1333          ; 132F УП0
    ADDI $FA                  ; 1331 +С

branch_1333:
    ADDI $FA                  ; 1333 +С

branch_1335:
    SUB.H A2                  ; 1335 −СА
    SUB.H A2                  ; 1336 −СА
    ADDI $06                  ; 1337 +С

loop_1339:
    ADDI $FA                  ; 1339 +С
    ADD A2                    ; 133B +А
    ST A2                     ; 133C ↑А
    BNW1 loop_1339            ; 133D УП0

branch_133F:
    RET                       ; 133F ВВ

; Traced | reads 26 addresses | writes 10 addresses
sub_1340:
    ADDK 3                    ; 1340 +К
    ST.H A1                   ; 1341 ↑СА
    ADD A1                    ; 1342 +А
    XORI $08                  ; 1343 ДС
    ST A1                     ; 1345 ↑А
    JMP branch_134A           ; 1346 БП

loop_1348:
    ADD A1                    ; 1348 +А
    BCDADD                    ; 1349 ЦСЛ

branch_134A:
    ADD B3                    ; 134A +В
    SUBK.ST 1                 ; 134B −К↑
    BW2 loop_1348             ; 134C УП2
    RET                       ; 134E ВВ

; Traced | reads $2E | writes $19
sub_134F:
    ADD BE                    ; 134F +В
    ST A1                     ; 1350 ↑А
    CALL call_1318_0920       ; 1351 ПВ

; Traced | writes $2F
call_123C_1353:
    CALL sub_123C             ; 1353 ПВ
    ST BF                     ; 1355 ↑В
    RET                       ; 1356 ВВ

; Traced
call_0914_1357:
    CALL previous_program_byte ; 1357 ПВ
    CALL sub_0824             ; 1359 ПВ
    RET                       ; 135B ВВ

; Traced | reads $1A | writes $1A
sub_135C:
    ADDI $B7                  ; 135C +С
    CALL store_a5_04CE        ; 135E ПВ
    ADD.L A2                  ; 1360 +МА
    ST A2                     ; 1361 ↑А
    CALL call_1321_1C73       ; 1362 ПВ
    ADDI $2A                  ; 1364 +С
    CALL store_a5_04CE        ; 1366 ПВ
    RET                       ; 1368 ВВ

; Traced | reads $1A
sub_1369:
    ADD.H A2                  ; 1369 +СА

; Traced
sub_136A:
    ADDI $20                  ; 136A +С
    CALL lookup_0662          ; 136C ПВ
    RET                       ; 136E ВВ
    .byte $09, $14, $B5, $F4, $B4, $58, $2E, $78 ; 136F unclassified
    .byte $3B, $13, $57, $2F, $73 ; 1377 unclassified

; Traced | reads 286 addresses | writes 530 addresses
sub_137C:
    SUB.L A5                  ; 137C −МА
    SUB.L A5                  ; 137D −МА
    SUBK 1                    ; 137E −К
    ADD [$31]                 ; 137F +Я
    ST A0                     ; 1381 ↑А
    BW2 branch_1385           ; 1382 УП2
    SUBK 1                    ; 1384 −К

branch_1385:
    ADD [$32]                 ; 1385 +Я
    ST A1                     ; 1387 ↑А
    ADD A1                    ; 1388 +А
    PAGE                      ; 1389 УСМ
    ADD [A0]                  ; 138A +(А)
    SUBK 1                    ; 138B −К
    BW2 branch_13E1           ; 138C УП2
    ADD BD                    ; 138E +В
    ST [A0]                   ; 138F ↑(А)
    CALL sub_08F7             ; 1390 ПВ
    ADD A7                    ; 1392 +А
    ST [A0]                   ; 1393 ↑(А)
    RET                       ; 1394 ВВ

; Traced | reads $37,$38 | writes $1F,$2D
sub_1395:
    ADD [$37]                 ; 1395 +Я
    ST A7                     ; 1397 ↑А
    ADD [$38]                 ; 1398 +Я
    ST BD                     ; 139A ↑В

; Traced | reads $1F,$2A,$2C,$2D | writes $3A
sub_139B:
    ADD BA                    ; 139B +В
    SUB BD                    ; 139C −В
    SUBK 1                    ; 139D −К
    BW2 branch_13A6           ; 139E УП2
    ADD BC                    ; 13A0 +В
    SUB A7                    ; 13A1 −А
    SUBK 1                    ; 13A2 −К
    BW2 branch_13A6           ; 13A3 УП2
    ADDK 1                    ; 13A5 +К

branch_13A6:
    ST [$3A]                  ; 13A6 ↑Я
    RET                       ; 13A8 ВВ

; Traced | reads $20,$46,$47 | writes $1E,$28
sub_13A9:
    ADD [$47]                 ; 13A9 +Я
    SUB B0                    ; 13AB −В
    SUBK 1                    ; 13AC −К
    BW2 branch_13B6           ; 13AD УП2
    ADD [$46]                 ; 13AF +Я ?
    SUB B6                    ; 13B1 −В ?
    BW2 branch_13B6           ; 13B2 УП2 ?
    JMP sub_13DD              ; 13B4 БП ?

branch_13B6:
    ADD [$46]                 ; 13B6 +Я
    ST B8                     ; 13B8 ↑В
    ADD [$47]                 ; 13B9 +Я
    ST A6                     ; 13BB ↑А
    RET                       ; 13BC ВВ

; Static candidate
sub_13BD:
    ADDK 1                    ; 13BD +К ?

; Static candidate
sub_13BE:
    ADDK 1                    ; 13BE +К ?
    ADDK 1                    ; 13BF +К ?
    ADDK 1                    ; 13C0 +К ?
    ADDK 1                    ; 13C1 +К ?
    ADDK 1                    ; 13C2 +К ?
    ADDK 1                    ; 13C3 +К ?
    ADDK 1                    ; 13C4 +К ?

; Static candidate
sub_13C5:
    ADDK 1                    ; 13C5 +К ?

; Static candidate
sub_13C6:
    ADDK 1                    ; 13C6 +К ?

; Static candidate
sub_13C7:
    ADDK 1                    ; 13C7 +К ?

; Static candidate
sub_13C8:
    ADDK 1                    ; 13C8 +К ?
    ADDK 1                    ; 13C9 +К ?

; Static candidate
sub_13CA:
    ADDK 1                    ; 13CA +К ?

; Static candidate
sub_13CB:
    ADDK 1                    ; 13CB +К ?

; observed · ОШИБКА 37 path
; Traced
report_37:
    ADDK 1                    ; 13CC +К

; Traced
sub_13CD:
    ADDK 1                    ; 13CD +К
    ADDK 1                    ; 13CE +К

; Traced
sub_13CF:
    ADDK 1                    ; 13CF +К

; Traced
sub_13D0:
    ADDK 1                    ; 13D0 +К

; observed · ОШИБКА 32 path
; Traced
report_32:
    ADDK 1                    ; 13D1 +К

; Traced
sub_13D2:
    ADDK 1                    ; 13D2 +К
    ADDK 1                    ; 13D3 +К

; Traced
sub_13D4:
    ADDK 1                    ; 13D4 +К

; Traced
sub_13D5:
    ADDK 1                    ; 13D5 +К

; Traced
sub_13D6:
    ADDK 1                    ; 13D6 +К

; Traced
sub_13D7:
    ADDK 1                    ; 13D7 +К

; observed · Probe 9/0 reaches the error path
; Traced
zero_divisor_path:
    ADDK 1                    ; 13D8 +К
    ADDK 1                    ; 13D9 +К

; Traced
sub_13DA:
    ADDK 1                    ; 13DA +К

; Traced
sub_13DB:
    ADDK 1                    ; 13DB +К

; Traced
sub_13DC:
    ADDK 1                    ; 13DC +К

; Traced
sub_13DD:
    ADDK 1                    ; 13DD +К

; Traced
sub_13DE:
    ADDK 1                    ; 13DE +К

; Traced
sub_13DF:
    ADDK 1                    ; 13DF +К

; Traced
sub_13E0:
    ADDK 1                    ; 13E0 +К

branch_13E1:
    ADDK 1                    ; 13E1 +К

; Traced
sub_13E2:
    ADDK 1                    ; 13E2 +К

; Traced
sub_13E3:
    ADDK 1                    ; 13E3 +К

; Traced
sub_13E4:
    ADDK 1                    ; 13E4 +К
    ADDK 1                    ; 13E5 +К
    ADDK 1                    ; 13E6 +К
    ADDK 1                    ; 13E7 +К

; Traced
sub_13E8:
    ADDK 1                    ; 13E8 +К

; Traced
sub_13E9:
    ADDK 1                    ; 13E9 +К

; observed · ОШИБКА 7 path
; Traced
report_7:
    ADDK 1                    ; 13EA +К

; Traced
sub_13EB:
    ADDK 1                    ; 13EB +К
    CALL sub_0710             ; 13EC ПВ

; Traced | reads $1B,$2A,$50
sub_13EE:
    SUB.H A3                  ; 13EE −СА
    BNW1 branch_13F7          ; 13EF УП0
    ADD [ram_limit]           ; 13F1 +Я
    SUB BA                    ; 13F3 −В
    SUBK 1                    ; 13F4 −К
    BW2 call_057D_13F9        ; 13F5 УП2

branch_13F7:
    CALL sub_01CC             ; 13F7 ПВ

; Traced
call_057D_13F9:
    CALL call_1E93_057D       ; 13F9 ПВ
    CALL call_1E90_01C1       ; 13FB ПВ
    CALL power_on             ; 13FD ПВ ?
    .byte $00                 ; 13FF unclassified
