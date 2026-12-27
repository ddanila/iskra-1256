; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Unlock, select $203F, write 42 and lock before executing the patched ADDI.
.org $2000
ADDI $F1
BANK
CALL13 $0700
ADDI $F2
BANK
CALL13 $0700
ADDI $AF
BANK
CALL13 $0700
ADDI $B3
BANK
CALL13 $0700
ADDI $C0
BANK
CALL13 $0700
ADDI $8A
BANK
CALL13 $0700
ADDI $92
BANK
CALL13 $0700
ADDI $F3
BANK
CALL13 $0700
JMP patched
.org $203E
patched: ADDI 1
done: JMP done
