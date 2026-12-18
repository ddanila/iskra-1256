/* Trainer cassette trace. Keep all commands and dispatch counts even if
 * a stalled controller polls past the detailed trace limit. */
typedef struct {
  FILE *out;
  unsigned commands[16][256], dispatch[4], rows;
} transfer_log;

static void transfer_step(transfer_log *log, const iskra_functional *m,
                          unsigned pc, unsigned state, unsigned sp) {
  unsigned cmd = state & 15;
  if (iskra_semantic(m->image[pc]) == I_IO && (m->device & 127) == 8) {
    log->commands[cmd][m->acc]++;
  } else {
    switch (pc) {
      case 0x1564: log->dispatch[state & 3]++; break;
      case 0x152b: case 0x1541: case 0x154a: case 0x1557:
      case 0x159b: case 0x159e: case 0x15a5: case 0x15af:
      case 0x15b2: case 0x15bd: case 0x15c0: case 0x15ca:
      case 0x15cc: case 0x0de9: case 0x1f59: break;
      default: return;
    }
  }
  if (log->rows++ >= 150000) return;
  unsigned addr=65536, value=0;
  for (unsigned i=0; i<m->observe->count; i++) {
    iskra_access a=m->observe->access[i];
    if (a.kind==ISKRA_RAM_READ || a.kind==ISKRA_RAM_WRITE) {
      addr=a.address;
      value=a.value;
    }
  }
  fprintf(log->out,"%04x %04x %u %u %u %u %u %u %u %u %u %u %zu\n",
          pc,m->pc,state&1023,m->acc,sp,m->sp,m->input,m->output,
          addr,value,m->ram[28],m->ram[29],m->tape ? m->tape->position : 0);
}

static bool transfer_save(transfer_log *log, const iskra_tape *t) {
  FILE *out=log->out;
  for (unsigned cmd=0;cmd<16;cmd++)
    for (unsigned reply=0;reply<256;reply++)
      if (log->commands[cmd][reply])
        fprintf(out,"C %u %u %u\n",cmd,reply,log->commands[cmd][reply]);
  fprintf(out,"D %u %u %u %u %u\n",log->dispatch[0],log->dispatch[1],
          log->dispatch[2],log->dispatch[3],log->rows);
  if (t) fprintf(out,"T %zu %zu %u %u %u %u\n",t->length,t->position,t->offset,
                 t->status,t->reading,t->writing);
  return !ferror(out) && !fclose(out);
}
