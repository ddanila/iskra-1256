/* Private, chronological captures. Record retired steps only. The shadow is
 * necessary for nibble stores and for multiple writes in a single BCD step. */
typedef struct {
  FILE *out;
  uint8_t ram[65536];
} journey;

static void journey_step(journey *j, const iskra_functional *m, unsigned pc,
                         unsigned state, unsigned sp) {
  unsigned op=iskra_semantic(m->image[pc]);
  unsigned type=op<I_XOR ? 1 : op==I_RET ? 2 : op==I_DISPATCH ? 3 :
                op==I_TABLE ? 4 : op==I_IO ? 5 : op==I_POLL ? 6 :
                op==I_EXCHANGE ? 7 : 0;
  fprintf(j->out,"%u %u %u %u %u %u %u",pc,m->pc,type,state,semantic_state(m),sp,m->sp);
  if (type==3 || type==4) {
    unsigned slot=type==3 ? iskra_next(pc,2+(state&255)) : (pc&0x3f00)|(state&255);
    fprintf(j->out," %u %u",slot,m->image[slot]);
  } else if (type>=5) fprintf(j->out," %u %u %u",m->device,m->input,m->output);
  for(unsigned i=0;i<m->observe->count;i++) {
    iskra_access a=m->observe->access[i];
    if(a.kind!=ISKRA_RAM_READ && a.kind!=ISKRA_RAM_WRITE) continue;
    unsigned write=a.kind==ISKRA_RAM_WRITE;
    fprintf(j->out," %u %u %u %u %u",write+2*!a.present,a.address,a.mask,
            a.present ? j->ram[a.address] : 0,a.value);
    if(write && a.present) j->ram[a.address]=a.value;
  }
  fputc('\n',j->out);
}
