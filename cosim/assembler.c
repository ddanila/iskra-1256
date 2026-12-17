#include "assembly.h"
#include "isa.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static iskra_assembly a;
static char source[2097153];

int main(int argc, char **argv) {
  int experimental=0;
  unsigned ram=4096;
  const char *mode="";
  for(int i=1;i<argc;i++) {
    if(!strcmp(argv[i],"--experimental")) experimental=1;
    else if (!strncmp(argv[i],"--ram=",6)) ram=(unsigned)strtoul(argv[i]+6,NULL,10);
    else mode=argv[i];
  }
  if (!strcmp(mode, "--isa")) {
    puts("opcode\tname\tmanual\tform\tsize\teffect\tmicroseconds");
    for (unsigned i=0; i<256; ++i) {
      const iskra_instruction *d=experimental ? iskra_describe_extended(i) : iskra_describe(i);
      if (d) printf("%02X\t%s\t%s\t%s\t%u\t%s\t%s\n",i,d->name,d->manual,d->form,d->size,d->effect,d->time_us);
      else printf("%02X\t.byte\t-\tunknown\t1\t%s\t-\n",i,iskra_semantic(i)!=i?"experimental alias":"trap");
    }
    return 0;
  }
  if (!strcmp(mode, "--decode")) {
    if (fread(a.bytes,1,I_ROM,stdin)!=I_ROM || getchar()!=EOF) return 2;
    for (unsigned pc=0;pc<I_ROM;pc++) {
      char line[64];
      unsigned op=a.bytes[pc];
      unsigned size=iskra_disassemble_mode(line,pc,op,a.bytes[iskra_next(pc,1)],experimental);
      const iskra_instruction *d=experimental ? iskra_describe_extended(op) : iskra_describe(op);
      printf("%u\t%s\t%s\n",size,line,d?d->manual:"-");
    }
    return 0;
  }
  size_t n=fread(source,1,sizeof source,stdin);
  if (n==sizeof source || memchr(source,0,n) || ferror(stdin)) return 2;
  if (!iskra_assemble_ram(&a,source,!strcmp(mode,"--wrap"),experimental,ram)) {
    fprintf(stderr,"Line %u:%u: %s\n",a.error_line,a.error_column,a.error);
    return 1;
  }
  for (unsigned i=0;i<I_ROM;i++) {
    if (a.line[i]) printf("B %u %u %u %u %u %u\n",i,a.bytes[i],a.kind[i],a.line[i],a.origin[i],a.instruction[i]);
    if (a.check[i]) printf("E %u %u\n",i,a.expected[i]);
  }
  for (unsigned i=0;i<a.count;i++) printf("S %s %d %u %u %u\n",a.symbols[i].name,a.symbols[i].value,
      a.symbols[i].type,a.symbols[i].length,a.symbols[i].line);
  return 0;
}
