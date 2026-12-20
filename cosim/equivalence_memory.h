#include "memory_ref.h"

typedef struct {
    unsigned pc, acc, w1, w2, page, address, mode, action, present, mask, data;
} memory_result;

static memory_result transition(unsigned op, unsigned arg, unsigned pc, unsigned a,
                                unsigned w1, unsigned w2, unsigned page, unsigned latch,
                                unsigned ptr, unsigned cell, unsigned size) {
    unsigned mode = ref_mode(op), action = ref_action(op), field = ref_field(op);
    unsigned idx = ref_idx(mode, op, arg, latch);
    unsigned addr = ref_target(mode, idx, page, ptr);
    unsigned present = ref_present(addr, size);
    unsigned old = present ? cell : 0;
    unsigned b = ref_operand(op, arg, ref_constant(op), ref_selected(field, old));
    unsigned sub = action == 1, v = ref_calc(a, b, sub);
    return (memory_result){
        ref_advance(op, pc), ref_result(action, mode, v),
        ref_flag(action, w1, ref_half(a, b, sub)), ref_flag(action, w2, ref_full(a, b, sub)),
        ref_load(action, page, a), addr, mode, action, present, ref_mask(field),
        ref_datum(action, mode, v, ref_merged(field, old, a))
    };
}
