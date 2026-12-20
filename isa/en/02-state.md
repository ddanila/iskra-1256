# Programmer’s model

An instruction observes the incoming state, reads operands and commits its result. Unless an entry changes a field or leaves it unspecified, carry it forward. The following names describe the instruction boundary, independent of how many physical latches implement it.

| Name | Width | Meaning |
|---|---|---|
| PC | 14 bits | Address of the current opcode |
| ACC | 8 bits | Accumulator, high half HI and low half LO |
| W1, W2 | 1 bit each | Condition latches with operation-dependent meanings |
| BANK | 1 bit | Supplies the missing page bit for CALL |
| PAGE | 8 bits | High byte for indirect RAM references |
| EA | 16 bits | Address retained by the reconstructed RAM path |
| SP | 4 bits | Current slot in the reconstructed stack |
| STACK | 16 × 14 bits | Logical continuations, newest at SP |
| IN, OUT | 8 bits each | Input and output bytes |
| DEVICE | 8 bits | Device selected by the command adapter |

## One example of hidden state

Suppose RAM[001B] contains 43 and PAGE is 02. Executing `ADD [A3]` reads 0243. A later `ADDK.ST 1` writes 0043, even though its instruction byte contains no address. A compatible emulator therefore needs the retained cell number as well as ACC and PAGE.

## State outside the contract

ROM bytes and their availability, installed RAM capacity, device requests and responses are environmental inputs. The validity of simulated stack slots and the functional interpreter’s repeated-poll stop are bookkeeping. Neither is a software-readable status register.

Rules · ARCH · K · SEQ · IO
