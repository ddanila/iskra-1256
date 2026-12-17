/* Fit each unresolved upper input independently using the P6 route.
 * Compare at the bus, before memory pulls or ALU writeback. */
#include "machine.h"
#include <assert.h>
#include <stdio.h>

static unsigned bus(unsigned op,unsigned pin,unsigned raw) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  rom[0]=op;
  iskra_machine m;
  iskra_profile p={.strict_data=true,.experiment={.writeback=true,.empty_expansion=true,
    .local_cpu_byte=true,.released_high=true,.explicit_b=true,
    .read=ISKRA_READ_PLUS,.group_k=ISKRA_K_PRESET_PLUS}};
  iskra_byte *level=pin==4 ? &p.experiment.select4 :
                    pin==5 ? &p.experiment.select5 : &p.experiment.select6;
  *level=(iskra_byte){raw,pin==4 ? 252 : 240};
  assert(iskra_machine_init(&m,rom,sizeof rom,p));
  for(unsigned i=0;i<32;i++) {
    assert(iskra_machine_tick(&m)==ISKRA_PROGRESS);
    if(m.state.events & (pin==4 ? ISKRA_EV_K_BUS : ISKRA_EV_AO)) {
      assert(m.state.route.m1.known==255);
      return m.state.route.m1.value ^ 255;
    }
  }
  assert(0);
}

int main(void) {
  for(unsigned pin=4;pin<=6;pin++) {
    unsigned matches=0;
    for(unsigned raw=0;raw<256;raw+=pin==4 ? 4 : 16) {
      unsigned hits=0, count=1u<<(pin-2);
      for(unsigned n=0;n<count;n++) {
        unsigned op=(pin==4 ? 0x6c : pin==5 ? 0xf0 : 0xc0)+n;
        hits+=bus(op,pin,raw)==(pin==4 ? 0 : pin==5 ? 24 : 32)+n;
      }
      if(hits==count) {
        printf("select %u raw %02x matches %u\n",pin,raw,hits);
        assert(raw==(pin==4 ? 252 : pin==5 ? 224 : 208));
        matches++;
      }
    }
    assert(matches==1);
  }
  return 0;
}
