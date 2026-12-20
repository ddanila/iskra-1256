/* Harness-only continuation after a strict digit stop. Each process owns
 * its device state. Never share buffered input offsets across branches. */
#include <unistd.h>
#include <stdio.h>
#include <sys/wait.h>

static int branch_machine(iskra_machine *m, FILE **keys, const char *path, bool change_key) {
  iskra_state saved=iskra_machine_save(m);
  long offset=ftell(*keys);
  assert(offset>=0 && fflush(NULL)==0);
  for(int n=1;n<=2;++n) {
    pid_t pid=fork();
    assert(pid>=0);
    if(!pid) {
      char file[64];
      snprintf(file,sizeof file,"branch%d.trace",n);
      assert(freopen(file,"wb",stdout));
      snprintf(file,sizeof file,"branch%d.native",n);
      assert(freopen(file,"w",stderr));
      *keys=fopen(change_key && n==2 ? "alternate.keys" : path,"r");
      assert(*keys && !fseek(*keys,offset,SEEK_SET));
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
