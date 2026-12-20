# Entry and limits of execution

Initial setup enters 0000. The Reset key enters 0100. Both clear ACC. Supply RAM contents and incoming flags explicitly. The reconstruction starts with SP zero, an empty logical stack and BANK zero. A zero-filled teaching machine is one possible initial state.

## Where the model stops

A missing ROM byte, unknown opcode or invalid operand produces an explicit outcome. No software trap vector is inferred. An absent RAM cell reads as zero and ignores writes in the functional reconstruction. Portable code should stay inside installed memory.

A RET to a never-written slot has no supported continuation. The functional model invalidates popped slots. The RTL observer tracks writes since reset. The drawing shows storage that can retain a popped address. After sixteen pushes and sixteen returns, an extra return can therefore read stale data in the RTL. This is outside the matched-call contract.

## Unlisted bytes

The six experimental aliases share decoder controls in tested models. The raw byte remains observable, including during a lookup that reads the opcode. The default profile leaves unlisted encodings unresolved. Experimental execution requires explicit selection.

The documented decimal domain excludes packed digits above nine. The functional emulator computes a result for invalid canonical inputs. Experimental aliases reject them. Likewise, a DISPATCH page above 3F can give the canonical interpreter an out-of-range PC. The RTL loads only six page bits. The C alias and both Lean forms reject high pages. These observations establish no physical guarantee.

## Using the reference

Read the field diagram, substitute operands from the incoming state, then apply the specified updates. Every worked entry uses the same initial fixture. A profile-specific choice in an example illustrates one legal execution, without constraining a free flag.

Rules · ARCH · ALIAS · OPEN · COUNT
