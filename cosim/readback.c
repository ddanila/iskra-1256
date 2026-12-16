/* Each trial starts from power. Only the board hypothesis changes. */
#include "machine.h"
#include <assert.h>
#include <stdio.h>

static uint8_t rom[ISKRA_ROM_SIZE] = {
  0x21,0, 0x3f, 0x23,0, 0x25,0x8a, 0x21,0, 0x24,0x8a, 0x21,1, 0x2c,0xfd
};

static void trial(unsigned value, bool add) {
  iskra_machine m;
  iskra_profile profile={.strict_data=true,.experiment={
    .local_cpu_byte=true,.released_high=true,.read=add ? ISKRA_READ_PLUS : ISKRA_READ_IDLE}};
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  iskra_state *s=&m.state;
  unsigned consumers=0;
  iskra_route route={0};
  iskra_datapath bus={0};
  iskra_result result;
  do {
    result=iskra_machine_run(&m,1,13);
    if (s->events & ISKRA_EV_READ_ACC) {
      ++consumers;
      route=s->route;
      bus=s->sample;
    }
  } while (result==ISKRA_BUDGET && s->edges<190);
  assert(result==ISKRA_BREAK && consumers==1 && bus.m2.known==255 && bus.f.known==255);
  assert(s->regs.w1!=ISKRA_X && s->p2.rno.known==255 && s->p2.rno.value==255-value);
  assert(iskra_machine_run(&m,24,ISKRA_ROM_SIZE)==ISKRA_BUDGET);
  unsigned ap=iskra_machine_observe(&m).address;
  assert(ap==((add && (value&1)) ? 0xfd : 15));
  printf("%02x %u %02x %02x %02x %02x %u %02x\n",value,add,route.m1.value,
         bus.m2.value,bus.f.value,s->regs.rgcm.value,s->regs.w1==ISKRA_HIGH,ap);
}

int main(void) {
  for (unsigned i=0;i<256;++i) {
    iskra_machine m;
    rom[4]=i;
    assert(iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){.strict_data=true,.experiment={.local_cpu_byte=true,.released_high=true}}));
    assert(iskra_machine_run(&m,190,ISKRA_ROM_SIZE)==ISKRA_NEED_READ_PATH);
    assert(m.state.p2.rno.known==255 && m.state.p2.rno.value==255-i);
    assert(m.state.regs.rgcm.known==255 && m.state.regs.rgcm.value==255);
    assert(m.state.regs.w0==ISKRA_LOW);
    trial(i,false);
    trial(i,true);
    assert(iskra_machine_tick(&m)==ISKRA_NEED_READ_PATH);
  }
  /* Both candidate pulses for every raw input pair and carry level. */
  for (unsigned i=0;i<262144;++i) {
    unsigned a=i>>10, b=(i>>2)&255;
    iskra_registers r={.rgcm={a,255},.w0=(i&2) ? ISKRA_HIGH : ISKRA_LOW};
    iskra_datapath bus=iskra_p3(r,(i&1) ? 0x3d : 0x3f,0,(iskra_byte){b,255},(iskra_byte){0});
    assert(bus.f.known==255);
    iskra_p3_write(&r,bus,true,false,false);
    r.w0=ISKRA_LOW;
    iskra_datapath literal=iskra_p3(r,15,0,(iskra_byte){254,255},(iskra_byte){0});
    iskra_p3_write(&r,literal,true,true,true);
    unsigned bit=(i&1) ? (a ^ b ^ !(i&2)) & 1 : 1;
    assert(r.w1==(bit ? ISKRA_HIGH : ISKRA_LOW));
    printf("%02x %d\n",bus.f.value,bit);
  }
  for (unsigned i=0;i<1024;++i) {
    iskra_byte out=iskra_p2_address_latch((iskra_byte){0xa5,255},(iskra_byte){i>>2,255},i&2,i&1);
    assert(out.known==255);
    printf("%02x\n",out.value);
  }
  return ferror(stdout);
}
