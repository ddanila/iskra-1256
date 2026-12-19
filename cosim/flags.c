/* Directed experiments only. The cold-start matrix never seeds registers. */
#include "functional.h"
#include "machine.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t rom[ISKRA_ROM_SIZE];

static void binary(void) {
  iskra_functional m;
  iskra_functional_init(&m,rom,NULL);
  for(unsigned sub=0;sub<2;sub++)
    for(unsigned a=0;a<256;a++) for(unsigned b=0;b<256;b++) {
      rom[0]=sub ? 0x40 : 0x80;
      m.pc=0; m.acc=a; m.ram[32]=b;
      assert(iskra_functional_step(&m)==ISKRA_F_STEP);
      for(unsigned cin=0;cin<2;cin++) {
        iskra_registers r={.rgcm={255-a,255},.w0=cin ? ISKRA_HIGH : ISKRA_LOW};
        iskra_datapath bus=iskra_p3(r,sub ? 0x3e : 0x3d,0,(iskra_byte){255-b,255},(iskra_byte){0});
        unsigned sum=a+(sub ? 255-b : b)+cin;
        unsigned low=(a&15)+(sub ? 15-(b&15) : (b&15))+cin;
        assert(bus.f.known==255 && bus.f.value==(255-(sum&255)));
        assert(bus.c4_n==1+(low>>4) && bus.c8_n==1+(sum>>8));
        if(cin==sub) assert(m.acc==(sum&255) && m.w1==low>>4 && m.w2==sum>>8);
      }
    }
  for(unsigned op=44;op<=47;op++) for(unsigned mask=0;mask<4;mask++) {
    m.pc=0; rom[0]=op; rom[1]=0x55;
    m.w1=mask&1; m.w2=mask&2;
    iskra_registers r={.w1=1+m.w1,.w2=1+m.w2};
    assert(iskra_functional_step(&m)==ISKRA_F_STEP);
    assert(m.pc==(iskra_p4_condition(r,op)==ISKRA_HIGH ? 0x55 : 2));
    assert(m.w1+2u*m.w2==mask);
  }
  puts("PASS binary P3 inputs 262144, functional byte pairs 131072, branch conditions 16");
}

static void decimal(void) {
  iskra_functional m;
  iskra_functional_init(&m,rom,NULL);
  for(unsigned sub=0;sub<2;sub++) for(unsigned reg=0;reg<2;reg++)
    for(int a=0;a<10;a++) for(int b=0;b<10;b++) for(int extra=0;extra<2;extra++) {
      rom[0]=sub ? 0x36 : 0x35;
      m.pc=0; m.acc=7|(reg<<3)|(extra<<7);
      m.ram[0]=a;
      m.ram[reg ? 15 : 23]=b;
      m.ram[1]=0x57;
      assert(iskra_functional_step(&m)==ISKRA_F_STEP);
      int value=sub ? a-b-extra : a+b+extra;
      int decimal=(value+100)%100;
      assert(m.ram[0]==16*(decimal/10)+decimal%10 && m.ram[1]==0x57);
      assert(m.w1==(sub ? value>=0 : value>=10));
      assert(m.w2==(sub && value>=0));
    }
  puts("PASS 800 functional decimal digit and register cases");
}

static void banks(void) {
  for(unsigned pc=0;pc<=8192;pc+=8192)
    for(unsigned flags=0;flags<4;flags++) for(unsigned bank=0;bank<=8192;bank+=8192)
      for(unsigned op=0x31;op<=0x39;op+=8) {
        memset(rom,0,sizeof rom);
        rom[pc]=op; rom[pc+1]=1; rom[pc+2]=0x23;
        unsigned target=(pc^8192)+0x123;
        rom[target]=0x3b;
        iskra_functional f;
        iskra_functional_init(&f,rom,NULL);
        f.pc=pc; f.bank=bank; f.w1=flags&1; f.w2=flags&2;
        iskra_machine m;
        iskra_profile p={.strict_data=true,.experiment={.writeback=true,.local_cpu_byte=true,
          .read=ISKRA_READ_PLUS,.group_k=ISKRA_K_PRESET_PLUS}};
        assert(iskra_machine_init(&m,rom,sizeof rom,p));
        m.state.seq.page=pc>>8;
        m.state.seq.usp=bank!=0;
        m.state.regs.w1=1+f.w1; m.state.regs.w2=1+f.w2;
        unsigned path[]={pc+1,target,pc+3};
        unsigned pulses=0;
        for(unsigned i=0;i<3;i++) {
          assert(iskra_functional_step(&f)==ISKRA_F_STEP && f.pc==path[i]);
          for(unsigned n=0;;n++) {
            assert(n<100);
            iskra_result result=iskra_machine_run(&m,1,path[i]);
            if(result==ISKRA_BREAK) break;
            assert(result==ISKRA_BUDGET);
            pulses+=!!(m.state.events&ISKRA_EV_USP);
          }
          assert(m.state.seq.usp_valid && m.state.seq.usp==(f.bank!=0));
          assert(f.bank==(i==2 ? pc : pc^8192));
          assert(m.state.regs.w1==1u+f.w1 && m.state.regs.w2==1u+f.w2);
          assert(f.w1+2u*f.w2==flags && m.state.seq.sp==f.sp);
        }
        assert(pulses==1);
      }
  puts("PASS 31/39 directed BANK, CALL and RET sequences 32");
}

int main(int argc,char **argv) {
  if(argc!=2) return 2;
  if(!strcmp(argv[1],"binary")) binary();
  else if(!strcmp(argv[1],"decimal")) decimal();
  else if(!strcmp(argv[1],"banks")) banks();
  else return 2;
}
