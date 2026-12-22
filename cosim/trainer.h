/* Trainer 0F10 polls between instructions and while idle. Wait for a
 * repeat of the five-instruction idle loop before consuming a contact.
 * polled belongs to the host wait detector, not to the CPU registers. */
static inline bool trainer_continue(iskra_functional *m, uint64_t *last_poll) {
  if (m->pc != 0x0f10) return false;
  bool idle = *last_poll && m->instructions - *last_poll == 5;
  *last_poll = m->instructions;
  if (!idle) m->polled = false;
  return !idle;
}

/* S108 has its own wire. A closed contact selects the preset page bit
 * with a cleared AP low byte (P6, X1:30 high). Mirror the circuit's entry
 * pulse on the functional model. Keep RAM, the P2 page, keyboard latches,
 * peripherals and host instruction count. No key code is queued.
 * Complete the undriven address latch as FF, as in circuit.c. */
static inline void trainer_reset(iskra_functional *m) {
  iskra_contact(&m->keys, ISKRA_RESET, true);
  m->pc = (uint16_t)iskra_reset_pressed(&m->keys) << 8;
  m->acc = m->sp = m->device = m->input = m->output = 0;
  m->bank = m->written = 0;
  m->address = 0xff;
  m->w1 = m->w2 = m->polled = false;
  iskra_contact(&m->keys, ISKRA_RESET, false);
}
