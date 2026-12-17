/* Aggregate observations while retiring instructions. Keep each workload in a
 * separate file. Keys include the access mask, so digit writes stay distinct. */
typedef struct {
  uint64_t key, hits;
  unsigned first, last, min, max;
} semantic_event;

typedef struct {
  semantic_event *events;
  size_t capacity, used;
  unsigned phase, frames[16], inputs[16];
  bool valid[16];
} semantic_log;

static semantic_event *event_slot(semantic_log *s, uint64_t key) {
  size_t i=(key*UINT64_C(11400714819323198485) >> 24) & (s->capacity-1);
  while (s->events[i].key && s->events[i].key!=key) i=(i+1)&(s->capacity-1);
  return s->events+i;
}

static void observe_event(semantic_log *s, unsigned pc, unsigned tag, unsigned addr,
                          unsigned mask, unsigned value) {
  if (s->used*2 >= s->capacity) {
    size_t old=s->capacity;
    semantic_event *prev=s->events;
    s->capacity=old?2*old:32768;
    s->events=calloc(s->capacity,sizeof *prev);
    if (!s->events) { perror("semantic events"); exit(2); }
    for (size_t i=0;i<old;i++)
      if (prev[i].key) *event_slot(s,prev[i].key)=prev[i];
    free(prev);
  }
  uint64_t key=((uint64_t)pc<<32) | ((uint64_t)addr<<16) | (mask<<8) | tag;
  semantic_event *e=event_slot(s,key);
  if (!e->hits++) {
    e->key=key;
    e->first=e->min=e->max=value;
    s->used++;
  }
  e->last=value;
  if (value<e->min) e->min=value;
  if (value>e->max) e->max=value;
}

static unsigned semantic_state(const iskra_functional *m) {
  return m->acc | (m->w1<<8) | (m->w2<<9) | ((m->bank>>13)<<10) | (m->page<<11);
}

static void semantic_step(semantic_log *s, const iskra_functional *m, unsigned pc,
                          unsigned state, unsigned sp) {
  unsigned op=iskra_semantic(m->image[pc]);
  observe_event(s,pc,'P',s->phase,0,state);
  observe_event(s,pc,'B',state>>10&1,state>>8&3,semantic_state(m));
  if (op<I_XOR) {
    s->frames[m->sp]=m->pc;
    s->inputs[m->sp]=state;
    s->valid[m->sp]=true;
  }
  if (op==I_RET && s->valid[sp]) {
    unsigned entry=s->frames[sp];
    observe_event(s,entry,'I',pc,0,s->inputs[sp]);
    observe_event(s,entry,'O',pc,0,semantic_state(m));
    s->valid[sp]=false;
  }
  if (op==I_IO) observe_event(s,pc,'D',m->device,state&255,m->output);
  if (op==I_DISPATCH || op==I_TABLE) {
    unsigned slot=op==I_TABLE ? ((pc&0x3f00)|(state&255)) : iskra_next(pc,2+(state&255));
    observe_event(s,pc,'T',slot,state&255,op==I_TABLE ? m->acc : m->pc);
  }
  if (op<I_XOR || op==I_RET || (op>=I_BNW1 && op<=I_DISPATCH))
    observe_event(s,pc,'E',m->pc,0,state&255);
  for(unsigned j=0;j<m->observe->count;j++) {
    const iskra_access *a=m->observe->access+j;
    if (a->kind!=ISKRA_RAM_READ && a->kind!=ISKRA_RAM_WRITE) continue;
    unsigned tag=a->kind==ISKRA_RAM_READ?'R':'W';
    observe_event(s,pc,a->present?tag:tag+32,a->address,a->mask,a->value);
  }
}

static int semantic_save(semantic_log *s, const char *path) {
  FILE *f=fopen(path,"w");
  if (!f) return 0;
  for(size_t i=0;i<s->capacity;i++) {
    const semantic_event *e=s->events+i;
    if (!e->hits) continue;
    fprintf(f,"%c %u %u %u %" PRIu64 " %u %u %u %u\n",(int)(e->key&255),
      (unsigned)(e->key>>32),(unsigned)(e->key>>16&65535),(unsigned)(e->key>>8&255),
      e->hits,e->first,e->last,e->min,e->max);
  }
  free(s->events);
  int ok=!ferror(f);
  return fclose(f)==0 && ok;
}
