#include "machine.h"
#include "decode.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
  static uint8_t image[ISKRA_ROM_SIZE];
  for (int op=0x50;op<=0x6f;++op) {
    if (op>=0x60 && op<0x68) continue;
    image[0]=op;
    assert(iskra_cycle_pin(op)==(op<0x58));
    for (int mode=1;mode<=2;++mode) for (int a=0;a<256;++a) {
      iskra_machine m;
      iskra_profile p={.strict_data=true,.experiment={.group_k=mode,.select4={252,252}}};
      assert(iskra_machine_init(&m,image,sizeof image,p));
      m.state.regs.rgcm=(iskra_byte){a,255};
      iskra_result result=iskra_machine_run(&m,6,ISKRA_ROM_SIZE);
      if (op<0x58) {
        assert(result==ISKRA_NEED_BUS);
        printf("%x %x %x 0 0 0 0 0 0\n",op,a,mode);
        continue;
      }
      iskra_state *s=&m.state;
      assert(result==ISKRA_BUDGET && (s->events & ISKRA_EV_K_BUS));
      assert(s->sampled && s->route.m1.known==255 && s->regs.rgcm.value==a);
      assert(iskra_machine_tick(&m)==ISKRA_PROGRESS && (s->events & ISKRA_EV_WRITE));
      assert(s->regs.rgcm.known==255 && s->regs.w0 && s->regs.w1 && s->regs.w2);
      printf("%x %x %x 1 %x %x %x %x %x\n",op,a,mode,s->route.m1.value,
             s->regs.w0-1,s->regs.rgcm.value,s->regs.w1-1,s->regs.w2-1);
      assert(iskra_machine_run(&m,6,1)==ISKRA_BREAK);
    }
  }
}
