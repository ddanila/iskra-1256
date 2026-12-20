# Reading the architecture

Iskra-1256 executes byte-coded micro-operations from read-only memory. The programs in this manual run at that level. BASIC, FORTRAN and ALGOL statements belong to interpreters built from these operations.

## Which behavior to implement

Start with the reconstructed machine. An entry gives the predicted update for ordinary use. The circuit audit identifies the drawing and assumptions behind each disputed prediction. Read the errata before reproducing behavior outside the documented domain.

For portable programs, keep to the historical guarantees. For example, XORI sets W1 for zero. The circuit predicts a particular W2, while the printed description allows either value. Code that depends on that bit needs the reconstructed profile.

## Conventions

Hexadecimal is the default for addresses, data and opcodes. Assembly prefixes hexadecimal numbers with `$`. Counts, bit widths, decimal digits and times are decimal. Bit zero is the least significant bit. The Soviet table and the original RAM layout also use octal notation. The octal map prints three digits per byte.

The mnemonic column uses the existing assembler dialect. The Soviet column preserves the printed operation signs, normalized as in the transcription. Cyrillic В and Latin B can look identical. In assembly use ASCII B.

## Evidence and limits

The primary source is 3.030.002 ТО, appendix 1, printed pages 36–44. Section references in the catalogue refer to that appendix. Table 1 gives nominal times. The text counts 45 operations. Table 12 has 44 visible rows. No extra row is inferred from this discrepancy.

**Documented** names a printed rule. **Reconstructed** names a circuit or model interpretation. **Experimental** marks a candidate such as a decoder alias. **Unspecified** means the contract allows alternatives. **Unresolved** means the evidence does not settle a question. Passing a test does not change a rule's historical status.

Rules · ARCH · ENC · COUNT · FREE · CARRY
