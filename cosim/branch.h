#include <stdlib.h>
#include <string.h>
/* Harness-only continuation after a strict digit stop. Each process owns
 * its device state. Never share buffered input offsets across branches. */
#include <unistd.h>
#include <stdio.h>
#include <sys/wait.h>

static int branch_machine(iskra_machine *m, FILE **keys, const char *path, bool change_key) {
  iskra_state saved=iskra_machine_save(m);
  long offset=ftell(*keys);
  assert(offset>=0 && fflush(NULL)==0);
  const char *batch=change_key ? getenv("ISKRA_BATCH") : NULL;
  int count=batch ? atoi(batch) : 2;
  assert(count>0);
  for(int n=1;n<=count;++n) {
    pid_t pid=fork();
    assert(pid>=0);
    if(!pid) {
      char file[64];
      snprintf(file,sizeof file,"branch%d.trace",n);
      assert(freopen(getenv("ISKRA_SCAN") ? "/dev/null" : file,"wb",stdout));
      snprintf(file,sizeof file,"branch%d.native",n);
      assert(freopen(file,"w",stderr));
      if(batch) {
        snprintf(file,sizeof file,"branch%d.keys",n);
        *keys=fopen(file,"r");
        assert(*keys);
      } else {
        *keys=fopen(change_key && n==2 ? "alternate.keys" : path,"r");
        assert(*keys && !fseek(*keys,offset,SEEK_SET));
      }
      assert(iskra_machine_load(m,&saved));
      return n;
    }
    int status;
    assert(waitpid(pid,&status,0)==pid && WIFEXITED(status) && !WEXITSTATUS(status));
  }
  return 0;
}

// A digit-local adjustment can wrap through bit 4 twice on invalid
// operands. A byte-wide correction passes the second wrap to the high digit.
static void trial_digit(iskra_state *s,int mode,int *wrap) {
  iskra_decimal *d=&s->bcd;
  int shift=d->phase==3 ? 0 : 4;
  int a=(d->a>>shift)&15, b=(d->b>>shift)&15;
  int v=a+(d->minus ? -1 : 1)*(b+d->borrow_or_carry);
  bool carry=d->minus ? v<0 : v>9;
  int adjusted=(v&15)+(carry ? (d->minus ? -6 : 6) : 0);
  if(!shift) *wrap=adjusted<0 ? -1 : v>=26;
  else if(mode==2) adjusted+=*wrap;
  d->a=(d->a&~(15<<shift))|((adjusted&15)<<shift);
  d->borrow_or_carry=carry;
  iskra_level w=(carry!=d->minus) ? ISKRA_HIGH : ISKRA_LOW;
  if(!shift) s->regs.w1=w;
  else s->regs.w2=d->minus && d->src>=16 ? s->regs.w1 : w;
  ++d->phase;
  s->events=0;
  ++s->edges;
}

// Brent checkpoints at retirement boundaries. Once the suffix starts there
// are no further contacts. Do not elide a pending timed interrupt or STOP.
// The output-only CRT cannot affect execution. Count its traffic separately.
static unsigned cycle_length(const iskra_state *s,unsigned step,unsigned pc,
                             unsigned last_poll,unsigned age,unsigned repeats,
                             unsigned display) {
  static iskra_state saved;
  static unsigned base,at,poll,elapsed,count,frames,period;
  if(age>5) age=6; // only the five-retirement poll spacing is significant
  saved.edges=s->edges;
  if(base && pc==at && last_poll==poll && elapsed==age && repeats==count &&
     !memcmp(&saved,s,sizeof saved)) {
    if(!period) period=step-base;
    else if(step-base==2*period) {
      fprintf(stderr,"cycle %u %u %04x %u\n",base,period,pc,display-frames);
      return period;
    }
  }
  if(!period && !(step&(step-1))) {
    base=step; at=pc; poll=last_poll; elapsed=age; count=repeats; frames=display;
    memcpy(&saved,s,sizeof saved);
  }
  return 0;
}
