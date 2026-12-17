/* Native raster oracle for Wasm, plus physical mask inputs for the HDL. */
#include "screen.h"
#include "bosgi.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
  uint8_t raster[ISKRA_RASTER_BYTES];
  iskra_screen s;
  iskra_screen_init(&s);
  if (argc == 2 && !strcmp(argv[1], "masks")) {
    for (unsigned i=0; i<4; ++i)
      for (unsigned j=0; j<256; ++j) printf("%x\n",bosgi_mask[i][j]);
    return 0;
  }
  if (argc == 2 && !strcmp(argv[1], "vectors")) {
    for (unsigned w=32; w<=64; w*=2) {
      s.width=w;
      s.height=w/4;
      for (unsigned y=0; y<s.height; ++y)
        for (unsigned x=0; x<w; ++x)
          s.cells[y][x]=(y*w+x)&255;
      s.x=w-1;
      s.y=s.height-1;
      iskra_screen_render(&s,1,raster);
      for (unsigned i=0; i<w*s.height*ISKRA_CELL_LINES; ++i)
        printf("%02x\n",raster[i]);
    }
    return 0;
  }
  int width;
  while ((width=getchar())!=EOF) {
    if (width!=32 && width!=64) return 1;
    s.width=width;
    s.height=width/4;
    s.x=getchar();
    s.y=getchar();
    int cursor=getchar();
    if (fread(s.cells,1,sizeof s.cells,stdin)!=sizeof s.cells) return 1;
    iskra_screen_render(&s,cursor,raster);
    size_t n=s.width*s.height*ISKRA_CELL_LINES;
    if (fwrite(raster,1,n,stdout)!=n) return 1;
  }
  return ferror(stdin)!=0;
}
