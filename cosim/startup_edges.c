/* Reference observations for the settled RTL startup trial. */
#include "power.h"
#include "decode.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

static void bits(unsigned value,unsigned known,int width) {
  putchar(' ');
  for (int bit=1<<(width-1);bit;bit>>=1)
    putchar(known&bit ? (value&bit ? '1' : '0') : 'x');
}

static void byte(iskra_byte b) { bits(b.value,b.known,8); }

static void snapshot(const iskra_ram *ram) {
  for (int bank=0;bank<2;bank++) for (int i=0;i<1024;i++) {
    iskra_word w=ram->cells[bank][i];
    bits(w.data,w.known,16);
    putchar('\n');
  }
}

static void trace(iskra_machine *m) {
  iskra_state *s=&m->state;
  const char *level="x01";
  unsigned time=(s->timer.period<<6)|(s->timer.phase<<4)|(s->timer.clk<<3)|
                (s->timer.q1<<2)|(s->timer.q2<<1)|s->request;
  printf("%04x %02x %05x %02x %x %x %04x %04x %c%c%c",iskra_machine_observe(m).address,
         s->seq.rgm,s->events,time,s->seq.sp,s->seq.usp,s->seq.written,s->seq.stack[s->seq.sp],
         level[s->regs.w0],level[s->regs.w1],level[s->regs.w2]);
  byte(s->regs.rgcm);
  byte(s->ao_n);
  byte(s->address_latch);
  byte(s->p2.rio);
  byte(s->p2.rso);
  if (s->events & ISKRA_EV_CAPTURE) {
    iskra_decode d=iskra_decode_byte(s->seq.rgm);
    printf(" %04x%04x%04x%04x%04x",d.p4_d1,d.p4_d3,d.p5_d1,d.p5_d2,d.p5_d3);
  }
  if (s->events & ISKRA_EV_AO) {
    // During the second indirect phase RIO overrides the П6 bus.
    iskra_decode d=iskra_decode_byte(s->seq.rgm);
    bool pointer=s->timer.period && (d.p5_d2 & 0x8080);
    unsigned sel=s->timer.period ? 2 : (d.p5_d2 & 0xc0c0) ? 5 : 6;
    printf(" %u",pointer ? 8 : sel);
    byte(s->route.m1);
  }
  if (s->events & ISKRA_EV_ACCESS_SET) {
    iskra_memory_controls p=iskra_machine_memory_controls(s);
    assert(p.eligible || p.resolved_n.known==65535);
    printf(" %04x %d",65535^p.resolved_n.data,p.write==ISKRA_HIGH);
  }
  if (s->events & ISKRA_EV_ANSWER) {
    iskra_memory_request r=s->memory.request;
    iskra_word w=r.write ? r.data : s->memory.response;
    assert(!r.wide);
    printf(" %03x %d",2*r.address+r.upper,r.write);
    bits(w.data,w.known,8);
  }
  if (s->sampled || (s->events & ISKRA_EV_READ_ACC)) {
    byte(s->route.m1);
    byte(s->sample.m2);
    byte(s->sample.f);
    printf(" %02x %c%c",16*s->sample.logic+s->sample.select,
           level[s->sample.c4_n],level[s->sample.c8_n]);
  }
  putchar('\n');
}

int main(int argc,char **argv) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  if (argc==2 && !strcmp(argv[1],"--seeds")) {
    for (unsigned i=0;i<sizeof seeds/sizeof *seeds;i++) printf("%u\n",i);
    return 0;
  }
  if (argc!=2 || fread(rom,1,sizeof rom,stdin)!=sizeof rom) return 2;
  bool raw=!strcmp(argv[1],"raw");
  unsigned seed=raw ? 0 : atoi(argv[1]);
  if (seed>=sizeof seeds/sizeof *seeds) return 2;
  iskra_machine m;
  iskra_profile profile={.strict_data=true,.experiment={.writeback=true,.empty_expansion=true,
      .local_cpu_byte=true,.released_high=true,.select4={252,252},.select5={240,240},
      .read=ISKRA_READ_PLUS,.group_k=ISKRA_K_PRESET_PLUS}};
  if (!iskra_machine_init(&m,rom,sizeof rom,profile)) return 1;
  static uint8_t present[ISKRA_ROM_SIZE];
  if (raw) {
    for (unsigned i=0;i<sizeof present;i++)
      present[i]=i<0x2000 || i>=0x2400 || !(i&64);
    m.valid=present;
  }
  iskra_state *s=&m.state;
  fill(&s->ram,seed);
  unsigned stores=0,timeouts=0;
  bool cleared=false,capacity=false;
  for (unsigned edge=1;edge<=28000;edge++) {
    unsigned before=iskra_machine_observe(&m).address;
    iskra_result result=iskra_machine_tick(&m);
    if (raw && result==ISKRA_ROM_HOLE) {
      assert(before==0x216a && cleared && capacity);
      return ferror(stdout);
    }
    if (result!=ISKRA_PROGRESS) return 1;
    trace(&m);
    if (s->events & ISKRA_EV_TIMEOUT) {
      assert(s->seq.rgm==(timeouts%2 ? 0xb9 : 0xf9));
      assert(s->p2.rso.value==16*(timeouts/2) && s->address_latch.value==255);
      timeouts++;
    }
    if ((s->events & ISKRA_EV_ANSWER) && s->memory.request.write) {
      iskra_memory_request r=s->memory.request;
      unsigned addr=2*r.address+r.upper;
      assert((r.data.known & 255)==255);
      if (s->seq.rgm==0xf8) {
        assert(addr==255-stores && !(r.data.data & 255));
        stores++;
      }
      if (s->seq.rgm==0x25 && addr==0x50) {
        assert((r.data.data & 255)==0x10);
        capacity=true;
      }
    }
    if (!(s->events & ISKRA_EV_CAPTURE)) continue;
    if (!cleared && before==8) {
      assert(stores==248);
      snapshot(&s->ram);
      cleared=true;
    }
    if (before==0x2e2) {
      assert(cleared && capacity && timeouts==30 && s->seq.sp==1 && s->seq.stack[1]==0x1b);
      snapshot(&s->ram);
      if (!raw) return ferror(stdout);
    }
  }
  return 1;
}
