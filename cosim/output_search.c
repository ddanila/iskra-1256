/* Private П7 snapshot. No peripheral buffers or observations are shared. */
#include "functional.h"
#include <stdio.h>
#include <string.h>

static uint8_t rom[16384], valid[16384];
static iskra_functional start, trial;
enum { hole = 0x20e8, budget = 30000 };

static const char *check(const char *want) {
  trial = start;
  for (int i = 0; i < budget; i++) {
    switch (iskra_functional_step(&trial)) {
    case ISKRA_F_STEP: break;
    case ISKRA_F_DISPLAY:
      if (!*want || trial.output != (unsigned char)*want++) return "output";
      break;
    case ISKRA_F_PRINT: return "printer";
    case ISKRA_F_WAIT:
      return trial.keys.armed && !*want ? "match" : "short";
    case ISKRA_F_HOLE: return "guard";
    case ISKRA_F_STACK: return "stack";
    default: return "invalid";
    }
  }
  return "budget";
}

int main(int argc, char **argv) {
  if (argc != 2 || fread(rom,1,sizeof rom,stdin)!=sizeof rom ||
      fread(valid,1,sizeof valid,stdin)!=sizeof valid || valid[hole] || valid[hole+1])
    return 2;
  iskra_functional_init(&start,rom,valid);
  start.ram_size = 4096;
  start.printer = true;
  for (unsigned i=0; start.pc!=hole; i++) {
    if (i>=2000000) return 3;
    iskra_functional_result event = iskra_functional_step(&start);
    if (event==ISKRA_F_STEP || event==ISKRA_F_DISPLAY) continue;
    unsigned key;
    if (event!=ISKRA_F_WAIT || !start.keys.armed || scanf("%x",&key)!=1 || key>255)
      return 4;
    iskra_keyboard *k = &start.keys;
    if (key&128) iskra_contact(k,ISKRA_SHIFT,true);
    iskra_contact(k,1+(key&127),true);
    iskra_contact(k,1+(key&127),false);
    if (key&128) iskra_contact(k,ISKRA_SHIFT,false);
    if (!k->ready) return 5;
  }
  unsigned extra;
  if (scanf("%x",&extra)!=EOF) return 6;
  valid[hole]=valid[hole+1]=2;
  for (unsigned pair=0; pair<65536; pair++) {
    rom[hole]=pair>>8;
    rom[hole+1]=pair&255;
    printf("%04x\t%s\n",pair,check(argv[1]));
  }
}
