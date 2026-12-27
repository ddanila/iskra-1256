; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Positive inputs. Trial subtraction also detects equality on the next test.
again:
    ADD B0
    SUB B1
    ST B2
    BW2 check
    ADD B1
    SUB B0
    ST B1
    JMP again
check:
    ADD B2
    XORI 0
    BW1 done
    ADD B2
    ST B0
    JMP again
done:
    JMP done
