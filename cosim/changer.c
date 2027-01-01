/* One UnHarvard machine whose cassettes and keys change while it is on.
 * stdin holds the monitor, 8192 bytes. The arguments are carried out in order:
 *   kib=N         install this much data RAM before power comes on, 4 at first
 *   firmware=FILE give the card 16 KiB of firmware, before power comes on
 *   rom=FILE      put these 16 KiB in the place of the П7 ROM and take the card out,
 *                 before power comes on
 *   power=N       switch on, with RAM and registers filled from the seed N
 *   reset         press Reset, which keeps RAM and enters 0100
 *   insert=FILE   put in a cassette of whole zones, or a blank one without FILE
 *   save=FILE     write out the cassette that is in the drive
 *   key=N         press a contact
 *   run           go on until a key is awaited or jumps lead back to themselves
 *   ram=FILE      write out the data RAM
 *   program=FILE  write out the 8 KiB of program RAM
 *   state=PREFIX  write out the state now and whenever the monitor begins again. The
 *                 Nth one is PREFIXN.ram, PREFIXN.tap and PREFIXN.at, which has the
 *                 instructions so far, the position of the tape and the number of
 *                 characters displayed
 *   -             go on with actions from stdin, one in each line
 * Each run prints why and where it stopped, its time in units of 0.1 us, the
 * instructions, the peak depth of the stack, the zones read and written, the
 * rewinds, the bytes of RAM written since the program at 2000 began, and what
 * it displayed, in hexadecimal. Times count from power-on or Reset. */
#include "functional.h"
#include "isa.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { ZONES=1024*1024, BUDGET=1000000000 };
static uint8_t image[16384], valid[16384], media[ZONES], firmware[16384];
static bool written[65536];
static unsigned ram_size=4096;
static iskra_functional m;
static iskra_unharvard card;
static iskra_tape tape;
static iskra_observation bus;
static uint64_t start_ticks, start_steps;
static unsigned depth, peak, loaded, recorded, rewinds, displayed;
static bool guest, stocked, bare;
static bool stating;
static char states[1000];
static unsigned state_count;

static FILE *file(const char *name, const char *mode) {
  FILE *f=fopen(name,mode);
  if(!f) {perror(name); exit(2);}
  return f;
}
static void dump(const char *name, const uint8_t *data, size_t size) {
  FILE *f=file(name,"wb");
  if(fwrite(data,1,size,f)!=size || fclose(f)) exit(2);
}
static void state(void) {
  char name[1024];
  int stem=snprintf(name,sizeof name-4,"%s%u",states,state_count++);
  if(stem<0 || (size_t)stem>=sizeof name-4) exit(2);
  strcpy(name+stem,".ram");
  dump(name,m.ram,ram_size);
  strcpy(name+stem,".tap");
  dump(name,media,tape.length);
  strcpy(name+stem,".at");
  FILE *f=file(name,"w");
  fprintf(f,"%" PRIu64 " %zu %u\n",m.instructions-start_steps,tape.position,displayed);
  if(fclose(f)) exit(2);
}
static void count(void) {
  start_ticks=m.ticks;
  start_steps=m.instructions;
  depth=peak=loaded=recorded=rewinds=displayed=0;
  guest=false;
}
static void insert(const char *name) {
  tape=(iskra_tape){.data=media,.capacity=ZONES};
  if(!*name) return;
  FILE *f=file(name,"rb");
  tape.length=fread(media,1,ZONES,f);
  if(tape.length%256 || !feof(f) || fclose(f)) {fprintf(stderr,"bad cassette\n"); exit(2);}
}
static void power(unsigned seed) {
  iskra_functional_init(&m,image,valid);
  card=(iskra_unharvard){.firmware=stocked ? firmware : NULL};
  m.ram_size=ram_size;
  m.card=bare ? NULL : &card;
  m.tape=&tape;
  m.observe=&bus;
  /* RAM and the page register hold anything when power comes on. */
  uint32_t x=seed*2654435761u+1;
  for(unsigned i=0;i<ram_size;i++) {
    x=x*1664525u+1013904223u;
    m.ram[i]=seed ? x>>24 : 0;
  }
  m.page=seed ? x>>16 : 0;
  count();
}

static void run(void) {
  static const char *names[]={"step","key","display","hole","opcode","stack","limit"};
  const char *why="budget";
  unsigned pc=0;
  printf("R ");
  /* The display goes to a buffer, since the figures precede it. */
  static char shown[65536];
  size_t length=0;
  /* Jumps in a row, and an address that they came through. */
  unsigned jumps=0, through=0;
  for(unsigned i=0;i<BUDGET;i++) {
    pc=m.pc;
    if(pc==0x2000 && !guest) {
      guest=true;
      memset(written,0,sizeof written);
    }
    unsigned sp=m.sp, op=iskra_semantic(iskra_program_byte(&m,pc)), command=m.acc, out=m.output;
    size_t position=tape.position;
    bool writing=tape.writing;
    m.continuous=true;
    /* A continuous machine goes on polling, so see the wait here. */
    if(op==I_IO && command==4 && m.device==1 && !m.keys.ready) {why="key"; break;}
    iskra_functional_result r=iskra_functional_step(&m);
    for(unsigned j=0;j<bus.count;j++)
      if(bus.access[j].kind==ISKRA_RAM_WRITE && bus.access[j].address<ram_size)
        written[bus.access[j].address]=true;
    if(op==I_IO && (m.device&127)==8) {
      if(command==11 && out==15) rewinds++;
      else if(tape.position>position) (writing ? recorded++ : loaded++);
    }
    if(r==ISKRA_F_DISPLAY) {
      if(length==sizeof shown) break;
      shown[length++]=(char)m.output;
      displayed++;
    } else if(r!=ISKRA_F_STEP) {
      why=r<sizeof names/sizeof *names ? names[r] : "fault";
      break;
    }
    if(m.sp!=sp) {
      if(m.sp==((sp+1)&15)) ++depth;
      else if(depth) --depth;
      if(depth>peak) peak=depth;
    }
    /* A jump clears ACC, so jumps alone that come back to an address never end.
     * Later addresses replace the first one, which may be before their circle. */
    if(stating && pc && !m.pc) state();
    if(op!=I_JMP && op!=I_DISPATCH) jumps=0;
    else {
      if(m.pc==pc || (jumps && m.pc==through)) {why="stop"; break;}
      if(!(jumps&(jumps-1))) through=m.pc;
      jumps++;
    }
  }
  unsigned touched=0;
  for(unsigned i=0;i<ram_size;i++) touched+=written[i];
  printf("%s %u %" PRIu64 " %" PRIu64 " %u %u %u %u %u ",why,pc,m.ticks-start_ticks,
         m.instructions-start_steps,peak,loaded,recorded,rewinds,touched);
  for(size_t i=0;i<length;i++) printf("%02x",(unsigned char)shown[i]);
  puts(".");
  fflush(stdout);
}

static int act(char *name) {
  char *value=strchr(name,'=');
  if(value) *value++=0;
  if(!strcmp(name,"run") && !value) run();
  else if(!strcmp(name,"reset") && !value) {
    m.pc=0x100;
    m.bank=0;
    count();
  } else if(!value) return 2;
  else if(!strcmp(name,"kib")) {
    ram_size=(unsigned)atoi(value)*1024;
    if(!ram_size || ram_size>sizeof m.ram) return 2;
  } else if(!strcmp(name,"firmware")) {
    FILE *f=file(value,"rb");
    if(fread(firmware,1,sizeof firmware,f)!=sizeof firmware || fclose(f)) return 2;
    stocked=true;
  } else if(!strcmp(name,"rom")) {
    FILE *f=file(value,"rb");
    if(fread(image,1,sizeof image,f)!=sizeof image || fclose(f)) return 2;
    memset(valid,1,sizeof valid);
    bare=true;
  } else if(!strcmp(name,"power")) power((unsigned)atoi(value));
  else if(!strcmp(name,"insert")) insert(value);
  else if(!strcmp(name,"save")) dump(value,media,tape.length);
  else if(!strcmp(name,"ram")) dump(value,m.ram,ram_size);
  else if(!strcmp(name,"program")) dump(value,card.bytes,ISKRA_CARD_SIZE);
  else if(!strcmp(name,"state")) {
    /* A line from stdin does not outlive the next one. */
    if(strlen(value)>=sizeof states) return 2;
    strcpy(states,value);
    stating=true;
    state();
  } else if(!strcmp(name,"key")) {
    if(!iskra_tap(&m,(unsigned)atoi(value))) {fprintf(stderr,"the keyboard is off\n"); return 1;}
  } else return 2;
  return 0;
}

int main(int argc, char **argv) {
  if(fread(image,1,8192,stdin)!=8192) return 2;
  memset(valid,1,8192);
  insert("");
  power(0);
  for(int i=1;i<argc;i++) {
    int wrong=0;
    if(strcmp(argv[i],"-")) wrong=act(argv[i]);
    else {
      static char line[1024];
      while(!wrong && fgets(line,sizeof line,stdin)) {
        line[strcspn(line,"\n")]=0;
        wrong=act(line);
      }
    }
    if(wrong) return wrong;
  }
  return fflush(stdout)!=0;
}
