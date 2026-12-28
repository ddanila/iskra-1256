/* Observe existing CPU retirements. No bytecode operations in the host. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char image[16384], valid[16384];
static unsigned long long visits[16384], ticks[16384];

/* A contact after 0xfe and a three-byte delay, in units of 256 ticks, is
   pressed that long after the previous one, whether or not the program is
   ready for it. The press is lost if the keyboard is not armed. */
enum { TIMED = 0xfe };
static int next_timed(unsigned long long now, unsigned long long *due) {
  int c=getchar();
  if(c!=TIMED) {
    if(c!=EOF) ungetc(c,stdin);
    return -1;
  }
  unsigned delay=0;
  for(int i=0;i<3;i++) delay=delay*256+(unsigned)(getchar()&255);
  *due=now+delay*256ull;
  return getchar();
}

int main(int argc, char **argv) {
  if(argc!=4) return 2;
  int trainer=!strcmp(argv[1],"trainer"), demo=!strcmp(argv[1],"demo");
  unsigned done=atoi(argv[2]), fault=atoi(argv[3]);
  iskra_functional m;
  iskra_functional_init(&m,image,valid);
  if(fread(image,1,sizeof image,stdin)!=sizeof image ||
     fread(valid,1,sizeof valid,stdin)!=sizeof valid ||
     fread(m.ram,1,4096,stdin)!=4096) return 2;
  unsigned depth=0,peak=0,display=0;
  unsigned long long total=0;
  uint64_t poll=0;
  int timed=-1, look=demo;
  unsigned long long due=0;
  for(unsigned i=0;i<300000000;i++) {
    unsigned pc=m.pc, acc=m.acc, sp=m.sp;
    if(pc==done) break;
    if(pc==fault) {fprintf(stderr,"arithmetic fault\n"); return 1;}
    if(trainer && pc==0x2908) {
      unsigned at=m.ram[0x6a]*256+m.ram[0x6b];
      if(at>=4096) return 2;
      printf("T %u %u %u %llu %u\n",at,m.ram[at],display,total,(unsigned)m.instructions);
    }
    if(look) {timed=next_timed(total,&due); look=0;}
    if(timed>=0 && total>=due) {
      printf("%c %d %llu %u\n",m.keys.armed?'K':'L',timed,total,display);
      if(m.keys.armed && !iskra_tap(&m,(unsigned)timed)) return 3;
      look=1;
      timed=-1;
      continue;
    }
    /* The editor polls between iterations. A scripted STOP after RUN
       arrives at the first such poll. Other keys wait for the next prompt. */
    m.continuous=demo && iskra_semantic(image[pc])==I_POLL;
    if(m.continuous && m.keys.armed && timed<0) {
      int key=getchar();
      if(key==0x5e) {
        if(!iskra_tap(&m,key)) return 3;
        printf("K %u %llu %u\n",key,total,display);
        look=demo;
      } else if(key!=EOF && ungetc(key,stdin)==EOF) return 2;
    }
    iskra_functional_result result=iskra_functional_step(&m);
    if(result==ISKRA_F_WAIT) {
      if(trainer && trainer_continue(&m,&poll)) continue;
      if(timed>=0) {
        total=due;
        continue;
      }
      int key=getchar();
      if(key==EOF) {
        if(!trainer && !demo) return 2;
        break;
      }
      if(!iskra_tap(&m,key)) return 3;
      printf("K %u %llu %u\n",key,total,display);
      look=demo;
      continue;
    }
    if(result!=ISKRA_F_STEP && result!=ISKRA_F_DISPLAY) {
      fprintf(stderr,"stopped %x status %d\n",pc,result);
      return 4;
    }
    if(!trainer && m.sp!=sp) {
      if(m.sp==((sp+1)&15)) ++depth;
      else if(depth) --depth;
      if(depth>peak) peak=depth;
      if(depth>16) return 5;
    }
    unsigned dt=iskra_duration(iskra_semantic(image[pc]),acc,m.w1);
    visits[pc]++;
    ticks[pc]+=dt;
    total+=dt;
    if(result==ISKRA_F_DISPLAY) {
      printf("D %u %llu\n",m.output,total);
      ++display;
    }
    if(i==299999999) return 6;
  }
  if(timed>=0 || getchar()!=EOF || (!demo && !trainer && m.pc!=done)) return 7;
  printf("R %llu %u %llu\n",total,peak,(unsigned long long)m.instructions);
  if(!trainer) for(unsigned i=0;i<16384;i++)
    if(visits[i]) printf("P %u %llu %llu\n",i,visits[i],ticks[i]);
  puts("M");
  return fwrite(m.ram,1,4096,stdout)!=4096;
}
