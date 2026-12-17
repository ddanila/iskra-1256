/* СЕЛЕКТ(17,1,1) arms asynchronous keyboard input. Some programs then
 * spin in an unconditional branch. Offer a host input boundary after a
 * quiet interval, without changing CPU state or synthesizing a poll.
 * Opt in only for these sessions. This is a pacing heuristic. */
static bool interrupt_idle(const iskra_functional *m, uint64_t active) {
  return m->keys.armed && m->keys.irq_enable && m->instructions - active >= 150000;
}
