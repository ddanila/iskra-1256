/* Private, chronological captures. Record retired steps only. The shadow is
 * necessary for nibble stores and for multiple writes in a single BCD step. */
typedef struct {
  FILE *out;
  uint8_t ram[65536];
} journey;

static void journey_step(journey *j, const iskra_functional *m, unsigned pc,
                         unsigned state, unsigned sp) {
  uint32_t row[JOURNEY_WORDS];
  unsigned n=journey_row(row,j->ram,m,pc,state,sp);
  fprintf(j->out,"%u %u %u %u %u %u %u",row[0],row[1],row[2],row[3],row[4],row[5],row[6]);
  for(unsigned i=7;i<n;++i) fprintf(j->out," %u",(unsigned)row[i]);
  fputc('\n',j->out);
}
