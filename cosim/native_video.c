// One execution path for the native trace and the browser exhibit.
#include "functional.h"
#include "screen.h"
#include <stdio.h>
#include <stdlib.h>
#ifndef __wasm__
#include "physical.h"
static FILE *events;
#endif

#ifdef __wasm__
#define API(name) __attribute__((export_name(#name)))
#else
#define API(name)
#endif

static iskra_functional cpu;
static iskra_screen crt;
static iskra_tape tape;
static uint8_t image[16384], data[61440], dots[ISKRA_RASTER_BYTES];
static unsigned frames;
static uint64_t drawing, start;
API(rom) uint8_t *rom(void) { return image; }
API(media) uint8_t *media(void) { return data; }
API(ticks) double ticks(void) { return cpu.ticks; }
API(steps) double steps(void) { return cpu.instructions; }
API(drawTicks) double draw_ticks(void) { return drawing; }
API(position) unsigned position(void) { return tape.position; }
API(count) unsigned count(void) { return frames; }
API(width) unsigned width(void) { return crt.width; }
API(cells) uint8_t *cells(void) { return &crt.cells[0][0]; }
API(raster) uint8_t *raster(void) {
  iskra_screen_render(&crt, 0, dots);
  return dots;
}
API(tap) int tap(unsigned key) { return iskra_tap(&cpu, key); }
API(init) int init(unsigned kib, unsigned length) {
  if ((kib != 4 && kib != 8 && kib != 64) || length > sizeof data || length % 256)
    return 0;
  iskra_functional_init(&cpu, image, NULL);
  iskra_screen_init(&crt);
  tape = (iskra_tape){.data=data, .length=length, .capacity=sizeof data};
  cpu.tape = &tape;
  cpu.ram_size = kib * 1024;
  cpu.continuous = true;
  drawing = start = frames = 0;
  return 1;
}

// Return at every completed guest frame, even when called with a later deadline.
API(advance) int advance(double deadline) {
  while (ticks() < deadline) {
#ifndef __wasm__
    unsigned opcode = image[cpu.pc];
#endif
    iskra_functional_result result = iskra_functional_step(&cpu);
#ifndef __wasm__
    if (tape.physical) physical_retire(opcode);
    if (events && result == ISKRA_F_DISPLAY)
      fprintf(events, "%.0f %u %u\n", ticks(), frames, cpu.output);
#endif
    if (result == ISKRA_F_DISPLAY) iskra_screen_write(&crt, cpu.output);
    else if (result != ISKRA_F_STEP) return -1;
    switch (cpu.pc) {
    case 0x300: start = cpu.ticks; break;
    case 0x380: drawing += cpu.ticks - start; break;
    case 0x500: ++frames; return 1;
    case 0x600: return -2;
    }
  }
  return 0;
}

#ifndef __wasm__
int main(int argc, char **argv) {
  if (argc != 4 || fread(image,1,sizeof image,stdin) != sizeof image) return 1;
  size_t len = fread(data,1,sizeof data,stdin);
  if (getchar() != EOF || !init(atoi(argv[1]),len)) return 1;
  unsigned limit = atoi(argv[2]), w = atoi(argv[3]);
  if (!w || w > 64) return 1;
  if (getenv("ICV_EVENTS")) {
    events = fopen(getenv("ICV_EVENTS"),"w");
    if (!events) return 1;
  }
  if (getenv("ISKRA_TAPE_IN")) physical_open(&tape,getenv("ISKRA_TAPE_IN"));
  while (frames < limit) {
    int r = advance(ticks()+200000000);
    if (r != 1) {
      fprintf(stderr,"status %d PC %04x ACC %u position %u frames %u CRT %c\n",
              r,cpu.pc,cpu.acc,position(),frames,crt.cells[0][0]);
      if (tape.physical) physical_close(NULL);
      return 2;
    }
    printf("%.0f %.0f %llu %u ",ticks(),steps(),(unsigned long long)drawing,position());
    for (unsigned y=0;y<(w==48?10:w/4);++y)
      for (unsigned x=0;x<w;++x) printf("%02x",crt.cells[y][x]);
    puts("");
    drawing=0;
  }
  if (tape.physical) physical_close(NULL);
  if (events && fclose(events)) return 1;
}
#endif
