/* Trainer 0F10 polls between instructions and while idle. Wait for a
 * repeat of the five-instruction idle loop before consuming a contact.
 * polled belongs to the host wait detector, not to the CPU registers. */
static bool trainer_continue(iskra_functional *m, uint64_t *last_poll) {
  if (m->pc != 0x0f10) return false;
  bool idle = *last_poll && m->instructions - *last_poll == 5;
  *last_poll = m->instructions;
  if (!idle) m->polled = false;
  return !idle;
}
