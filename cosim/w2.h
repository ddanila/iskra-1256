/* Research-only retirement instrument. The core runs unmodified. Levels
 * 0,1,2 mean unknown, low, high. Track dependencies across calls and returns. */
#include "alu.h"
static unsigned writer=0xffff, operand_a, operand_b, prior, carry, low_carry;
static unsigned previous_acc, previous_w2, last_logic;
static int rule=-1;
static bool verbose_power;
static unsigned cells[256];
#ifndef REFERENCE
static unsigned sampled, latched;
static unsigned long long sample_tick, latch_tick;
#endif

static bool writes_high(unsigned op) {
  return op==I_ADDI || op==I_ADD_RAM || op==I_POLL || op==I_IO ||
         op==I_BCDADD || op==I_BCDSUB || (op>=I_SUB_B && op<I_STORE_B);
}

static unsigned watch(unsigned pc,unsigned next,unsigned acc,unsigned w1,unsigned w2) {
  unsigned op=iskra_semantic(rom[pc]);
  if(op>=I_XOR && op<=I_OR) {
    writer=pc;
    last_logic=retired;
    operand_a=previous_acc;
    operand_b=rom[iskra_next(pc,1)];
    prior=previous_w2;
    static const unsigned select[]={9,14,11};
    iskra_alu_output y=iskra_alu(255-operand_a,255-operand_b,select[op-I_XOR],true,false);
    carry=1+y.carry8_n;
    low_carry=1+y.carry4_n;
    assert(acc==255u-y.f && w1==1u+!acc);
#ifndef REFERENCE
    assert(carry==w2 && sampled==carry && latched==carry && sample_tick<latch_tick);
    if(verbose_power && trainer && pc==0x3a9b)
      printf("T %llu %llu %u\n",sample_tick,latch_tick,latched);
    sampled=latched=0;
#endif
    /* H4 uses the native edge latch, with no retirement override. */
#ifdef REFERENCE
    assert(rule!=4);
#endif
    unsigned candidates[]={1,carry,prior,3-carry,w2,0};
    if(rule>=0) w2=candidates[rule];
  } else if(op==I_BW2) {
    if(writer!=0xffff) {
      printf("L %04x %04x %02x %02x %u %u %u %u %u %04x %u\n",
             writer,pc,operand_a,operand_b,prior,low_carry,carry,w1,w2,next,retired-last_logic);
      if(!w2) exit(3);
    }
  } else if(writes_high(op)) writer=0xffff;
  if(verbose_power && trainer && ((pc>=0x3a93 && pc<=0x3abe) ||
      (pc>=0x0800 && pc<=0x0812) || (pc>=0x004e && pc<=0x0059) ||
      (pc>=0x02f2 && pc<=0x02fa)))
    printf("V %u %04x %04x %02x %u %u %02x %02x %02x %02x\n",
           retired+1,pc,next,acc,w1,w2,cells[0x23],cells[0x38],cells[0x3d],cells[0x44]);
  previous_acc=acc;
  previous_w2=w2;
  return w2;
}
