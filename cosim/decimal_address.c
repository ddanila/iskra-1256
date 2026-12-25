/* ЦСЛ/ЦВЧ followed by ±К↑ on the edge model and the fast core. */
#include "functional.h"
#include "isa.h"
#include "stop.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static iskra_machine a;

static void put(iskra_ram *ram,unsigned addr,unsigned byte) {
  iskra_memory_bus bus={0};
  iskra_memory_request w={.address=addr/2,.upper=addr&1,.write=true,.data={byte,255}};
  assert(iskra_memory_begin(&bus,w) && iskra_memory_answer(&bus,ram));
}

static unsigned get(iskra_ram *ram,unsigned addr) {
  iskra_memory_bus bus={0};
  iskra_memory_request r={.address=addr/2,.upper=addr&1};
  assert(iskra_memory_begin(&bus,r) && iskra_memory_answer(&bus,ram));
  assert(bus.response.known==255);
  return bus.response.data;
}

int main(void) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  unsigned trials=0;
  for(unsigned op=0x35;op<=0x36;op++)
    for(unsigned acc=0;acc<256;acc++)
      for(unsigned store=0x58;store<=0x5f;store++) {
        if(acc&0x70) continue;
        iskra_profile p=iskra_circuit_boot();
        p.experiment.decimal=true;
        memset(rom,0,sizeof rom);
        rom[0x100]=op; rom[0x101]=store;
        assert(iskra_machine_init(&a,rom,sizeof rom,p));
        iskra_state *s=&a.state;
        s->seq.page=1; s->seq.ap.low=0;
        s->regs.rgcm=(iskra_byte){255-acc,255};
        s->regs.w1=s->regs.w2=1;
        s->p2.rso=(iskra_byte){0xfd,255};
        s->ao_n=(iskra_byte){255-0x43,255};
        iskra_functional f;
        iskra_functional_init(&f,rom,NULL);
        f.pc=0x100; f.acc=acc; f.page=2; f.address=0x43;
        for(unsigned i=0;i<256;i++) {
          unsigned v=i<24 ? i*3%10*16+i*7%10 : 0xaa;
          put(&s->ram,i,f.ram[i]=v);
        }
        assert(iskra_functional_step(&f)==ISKRA_F_STEP);
        unsigned cell=f.address;
        assert(cell==((acc&8 ? 0xf0u : 0x70u)|(7-(acc&7))));
        assert(iskra_functional_step(&f)==ISKRA_F_STEP);
        assert(f.ram[cell]!=0xaa && f.ram[0x43]==0xaa);
        unsigned retired=0;
        for(unsigned edge=0;retired<2;edge++) {
          iskra_result r=iskra_machine_tick(&a);
          if(edge>9999 || (r!=ISKRA_PROGRESS && r!=ISKRA_MEMORY_WAIT)) {
            fprintf(stderr,"stop %02x %02x %02x: %d\n",op,acc,store,r);
            return 1;
          }
          retired+=!!(r==ISKRA_PROGRESS && s->events&ISKRA_EV_RETIRE);
        }
        for(unsigned i=0;i<256;i++) {
          unsigned v=get(&s->ram,i);
          if(v!=f.ram[i]) {
            fprintf(stderr,"cell %02x after %02x %02x %02x: circuit %02x fast %02x\n",i,op,acc,store,v,f.ram[i]);
            return 1;
          }
        }
        trials++;
      }
  printf("PASS %u decimal and retained store pairs\n",trials);
}
