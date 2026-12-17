/* Cell stream filter. No file framing, pulses, or tape container here. */
#include "crb.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
  if(argc!=4) return 2;
  iskra_crb_format fmt={!strcmp(argv[2],"lsb"),!strcmp(argv[3],"odd")};
  uint8_t cells[10], byte;
  if(!strcmp(argv[1],"encode")) {
    while(fread(&byte,1,1,stdin)==1) {
      iskra_crb_encode(fmt,byte,cells);
      if(fwrite(cells,1,10,stdout)!=10) return 2;
    }
  } else if(!strcmp(argv[1],"decode")) {
    size_t n;
    while((n=fread(cells,1,10,stdin))) {
      if(n!=10 || !iskra_crb_decode(fmt,cells,&byte)) return 1;
      if(putchar(byte)==EOF) return 2;
    }
  } else return 2;
  return ferror(stdin) || ferror(stdout);
}
