/* Direct REAL operators, isolated from the quotient-split campaign.
 * Inputs use the same group order as the captured interpreter entry.
 * Output: result and header, exit class, rounded multiplier and signed scale,
 * normalized group and scale, nibble shifts, B1, input guard, fault, steps. */
static bool vector(const iskra_functional *m) {
  unsigned pc = m->pc, op = rom[pc];
  if (op == I_BCDADD || op == I_BCDSUB) {
    fprintf(stderr, "vector 01%02x%02x%02x%02x%02x%02x", op, m->acc,
            pc & 255, pc >> 8, m->w1, m->w2);
    for (unsigned i = 0; i < 24; i++) fprintf(stderr, "%02x", m->ram[i]);
  } else if (op >= I_BNW1 && op <= I_BW2) {
    fprintf(stderr, "vector %02x%02x%02x%02x%02x%02x%02x00", op, rom[pc+1],
            pc >> 8, pc & 255, m->acc, m->w1, m->w2);
  } else return false;
  return true;
}

static void arithmetic_run(const uint8_t in[20], uint8_t out[36]) {
  restore(&entry);
  iskra_functional *m = &live.cpu;
  if (in[0] == 1) {
    memcpy(m->ram, in + 1, 16);
    memcpy(m->ram + 34, in + 17, 2);
  } else if (in[0]) abort();
  unsigned steps = 0;
  bool zero_divisor = false;
  memset(out, 0, 36);
  out[31] = 1;
  out[29] = m->ram[33];
  if (operation == 0x302) out[30] = m->ram[out[29]] >> 4;
  while (steps < limit) {
    unsigned pc = m->pc;
    if (trace) {
      fprintf(stderr, "%04x acc=%02x w=%d%d sp=%x b2=%02x\n",
              pc, m->acc, m->w1, m->w2, m->sp, m->ram[34]);
      if (pc == 0x306 || pc == 0x664 || pc == 0x7f1 || pc == 0x7a1) {
        fprintf(stderr, "  group ");
        for (int i = 7; i >= 0; --i) fprintf(stderr, "%02x", m->ram[i]);
        fputc('\n', stderr);
      }
    }
    if (pc == 0x306) {
      memcpy(out+10, m->ram, 8);
      out[18] = m->ram[34];
    }
    if (pc == 0x649) out[28]++;
    if (pc == 0x664) {
      memcpy(out+19, m->ram, 8);
      out[27] = m->ram[34];
    }
    if (pc == 0x7f1 || pc == 0x9d6 || pc == 0x2f2 || pc == 0x9b0) {
      out[31] = 0;
      if (pc == 0x2f2) out[9] = zero_divisor ? 1 : 2;
      else if (pc == 0x9b0) out[9] = 3;
      else {
        memcpy(out, m->ram, 8);
        out[8] = m->ram[34];
      }
      break;
    }
    bool sampled = trace == 2 && vector(m);
    int status = iskra_functional_step(m);
    if (sampled) {
      fprintf(stderr, " %04x%02x%02x", m->pc, m->w1, m->w2);
      for (unsigned j = 0; j < 8; j++) fprintf(stderr, "%02x", m->ram[j]);
      fputc('\n', stderr);
    }
    if (status != ISKRA_F_STEP) { out[31] = 10 + status; break; }
    steps++;
    visit(pc, m->pc);
    if (pc == 0x8a6) zero_divisor = m->pc == 0x8b3;
    /* Deliberate one-step perturbations, never edits to the image or core. */
    if (fault == 1 && pc == 0x304) m->ram[36] ^= 128;
    if (fault == 2 && pc == 0x710 && m->pc == 0x707) m->pc = 0x712;
    if (fault == 3 && pc == 0x7a1) m->w2 = !m->w2;
    if (fault == 4 && pc == 0x704 && m->acc == 16) m->w1 = false;
    if (fault == 5 && pc == 0x648) m->pc = 0x655;
    if (fault == 6 && pc == 0x338) m->ram[34]++;
    if (fault == 7 && pc == 0x8a6 && zero_divisor) m->pc = 0x8a8;
  }
  for (unsigned i = 0; i < 4; i++) out[32+i] = steps >> (8*i);
}
