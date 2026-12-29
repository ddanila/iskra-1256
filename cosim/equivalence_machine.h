/* The CPU proofs start from a machine with arbitrary contents. An arbitrary
 * pointer to an optional part would send the solver through every such part,
 * so each proof disconnects them all and then attaches what it needs.
 * tests/test_equivalence.py names a field of the machine that is missing here. */
#ifndef EQUIVALENCE_MACHINE_H
#define EQUIVALENCE_MACHINE_H
#include "functional.h"

static inline void disconnect(iskra_functional *m) {
    m->valid = NULL;
    m->card = NULL;
    m->reads = NULL;
    m->observe = NULL;
    m->tape = NULL;
    m->adc = NULL;
    m->analog = NULL;
    m->daro = NULL;
}
#endif
