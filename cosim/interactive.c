/* Run a ROM and report its keys, its display and the time of each instruction. */
#include "functional.h"
#include "attached.h"
#include "physical.h"
#include "isa.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char image[16384], valid[16384];
static unsigned long long visits[16384], ticks[16384];

/* A contact after 0xfe and a three-byte delay, in units of 256 ticks, is
   pressed that long after the previous one, whether or not the program is
   ready for it. The press is lost if the keyboard is not armed. The run ends
   when END is due. */
enum { TIMED = 0xfe, END = 0xff };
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

/* Optional cassette. tape=IN:OUT holds whole zones that move at once, and
   flux=IN:OUT holds pulses for the timed drive. IN may be empty. */
static uint8_t zones[1024*1024];
static iskra_tape tape={.data=zones,.capacity=sizeof zones};
static char *before, *after;
static bool insert(char *option) {
  bool timed=!strncmp(option,"flux=",5);
  if(!timed && strncmp(option,"tape=",5)) return false;
  before=option+5;
  after=strchr(before,':');
  if(!after) return false;
  *after++=0;
  if(timed) physical_open(&tape,*before ? before : NULL);
  else if(*before) {
    FILE *f=physical_file(before,"rb");
    tape.length=fread(zones,1,sizeof zones,f);
    if(tape.length%256 || fclose(f)) return false;
  }
  return true;
}
static bool eject(void) {
  if(tape.physical) {
    physical_close(after);
    return true;
  }
  FILE *f=physical_file(after,"wb");
  bool ok=fwrite(zones,1,tape.length,f)==tape.length;
  return !fclose(f) && ok;
}

/* A program that has stopped on an error repeats the same few instructions. Without a
   device or a key to come, a machine that is as it was before never does anything else. */
static iskra_functional earlier;
static bool repeats(const iskra_functional *m, unsigned step) {
  if(m->pc==earlier.pc && m->acc==earlier.acc && m->sp==earlier.sp) {
    earlier.instructions=m->instructions;
    earlier.ticks=m->ticks;
    if(!memcmp(m,&earlier,sizeof earlier)) return true;
  }
  if(!(step&(step-1))) memcpy(&earlier,m,sizeof earlier);
  return false;
}

int main(int argc, char **argv) {
  /* П7 polls at its prompt, so a repeated poll there waits for a key, unless
     the time of the next key is known. */
  bool polls=argc>5 && !strcmp(argv[5],"p7");
  bool cassette=argc==6+polls;
  if((!cassette && argc!=5+polls) || (cassette && !insert(argv[5+polls]))) return 2;
  unsigned done=atoi(argv[1]), fault=atoi(argv[2]), prompt=atoi(argv[3]);
  unsigned size=atoi(argv[4]);
  iskra_functional m;
  iskra_functional_init(&m,image,valid);
  if(size>sizeof m.ram) return 2;
  m.ram_size=size;
  if(cassette) m.tape=&tape;
  if(!attach(&m)) return 2;
  if(fread(image,1,sizeof image,stdin)!=sizeof image ||
     fread(valid,1,sizeof valid,stdin)!=sizeof valid ||
     fread(m.ram,1,size,stdin)!=size) return 2;
  unsigned depth=0,peak=0,display=0;
  unsigned long long total=0,due=0;
  uint64_t driven[4]={0};
  int timed=-1,look=1;
  bool alone=!m.tape && !m.analog && !m.printer;
  for(unsigned i=0;;i++) {
    if(i==1000000000) return 6;
    unsigned pc=m.pc, acc=m.acc, sp=m.sp;
    if(pc==done) break;
    if(pc==fault) {fprintf(stderr,"arithmetic fault\n"); return 1;}
    /* An error returns to the prompt from any depth. The stack is a ring. */
    if(pc==prompt) depth=0;
    if(look) {
      timed=next_timed(total,&due);
      look=0;
      earlier.pc=0xffff;
    }
    if(alone && timed<0 && repeats(&m,i)) return 6;
    if(timed>=0 && total>=due) {
      if(timed==END) {
        timed=-1;
        break;
      }
      printf("%c %d %llu %u\n",m.keys.armed?'K':'L',timed,total,display);
      if(m.keys.armed && !iskra_tap(&m,(unsigned)timed)) return 3;
      look=1;
      timed=-1;
      continue;
    }
    /* A program polls between statements. A STOP without a time arrives at
       the first such poll. Other keys wait until the program waits. */
    m.continuous=polls ? timed>=0 : iskra_semantic(image[pc])==I_POLL;
    if(!polls && m.continuous && m.keys.armed && timed<0) {
      int key=getchar();
      if(key==0x5e) {
        if(!iskra_tap(&m,key)) return 3;
        printf("K %u %llu %u\n",key,total,display);
        look=1;
      } else if(key!=EOF && ungetc(key,stdin)==EOF) return 2;
    }
    if(tape.physical) unit.time=total*100;
    iskra_functional_result result=iskra_functional_step(&m);
    if(result==ISKRA_F_WAIT) {
      if(timed>=0) {
        total=due;
        continue;
      }
      int key=getchar();
      if(key==EOF) break;
      if(!iskra_tap(&m,key)) return 3;
      printf("K %u %llu %u\n",key,total,display);
      look=1;
      continue;
    }
    if(result!=ISKRA_F_STEP && result!=ISKRA_F_DISPLAY &&
       result!=ISKRA_F_PRINT) {
      fprintf(stderr,"stopped %x status %d\n",pc,result);
      return 4;
    }
    if(m.sp!=sp) {
      if(m.sp==((sp+1)&15)) ++depth;
      else if(depth) --depth;
      if(depth>peak) peak=depth;
      if(depth>16 && !polls) return 5;
    }
    unsigned dt=iskra_duration(iskra_semantic(image[pc]),acc,m.w1);
    visits[pc]++;
    ticks[pc]+=dt;
    total+=dt;
    if(result==ISKRA_F_DISPLAY) {
      printf("D %u %llu\n",m.output,total);
      ++display;
    }
    /* Everything that goes to the first output converter. */
    if(m.device==36 && iskra_semantic(image[pc])==I_IO && acc) printf("O %u %u %llu\n",acc,m.output,total);
    if(result==ISKRA_F_PRINT) printf("W %u %llu\n",m.output,total);
    for(unsigned n=0;m.analog && n<4;n++) {
      uint64_t deadline=converters.out[n].due;
      if(deadline && deadline!=driven[n]) printf("A %u %d %llu\n",n+1,converters.out[n].target,total);
      driven[n]=deadline;
    }
  }
  if(timed>=0 || getchar()!=EOF) return 7;
  if(cassette && !eject()) return 2;
  printf("R %llu %u %llu\n",total,peak,(unsigned long long)m.instructions);
  for(unsigned i=0;i<16384;i++)
    if(visits[i]) printf("P %u %llu %llu\n",i,visits[i],ticks[i]);
  puts("M");
  return fwrite(m.ram,1,size,stdout)!=size;
}
