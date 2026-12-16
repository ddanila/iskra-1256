/* Single-machine browser adapter. Run inside a worker. The two arrays in
 * image.h are generated together so an unresolved byte always traps. */
#include "functional.h"
#include "screen.h"
#include "image.h"

static iskra_functional cpu;
static iskra_screen screen;

#define EXPORT(name) __attribute__((export_name(#name)))
EXPORT(cells) const uint8_t *cells(void) { return screen.cells[0]; }
EXPORT(width) unsigned width(void) { return screen.width; }
EXPORT(height) unsigned height(void) { return screen.height; }
EXPORT(x) unsigned x(void) { return screen.x; }
EXPORT(y) unsigned y(void) { return screen.y; }
EXPORT(pc) unsigned pc(void) { return cpu.pc; }
EXPORT(fault) unsigned fault(void) { return cpu.fault; }

static void press(unsigned code) {
  unsigned key = (code & 127) + 1;
  if (code & 128) iskra_contact(&cpu.keys, ISKRA_SHIFT, true);
  iskra_contact(&cpu.keys, key, true);
  iskra_contact(&cpu.keys, key, false);
  if (code & 128) iskra_contact(&cpu.keys, ISKRA_SHIFT, false);
}

/* Mirror terminal.c. A negative contact requests cold power. */
EXPORT(advance) int advance(int code, unsigned stop_after) {
  if (code < 0) {
    iskra_functional_init(&cpu, image, valid);
    iskra_screen_init(&screen);
  } else {
    if (!cpu.keys.armed || code > 255 || (code & 127) >= ISKRA_RESET-1) return -1;
    press(code);
  }
  bool stopping = false;
  uint64_t end = cpu.instructions + 20000000;
  while (cpu.instructions < end) {
    if (stopping && cpu.keys.armed) {
      press(0x4e);
      stopping = false;
    }
    iskra_functional_result result = stopping ? iskra_functional_step(&cpu) :
        iskra_functional_run(&cpu, (size_t)(end - cpu.instructions));
    if (result == ISKRA_F_DISPLAY) {
      iskra_screen_write(&screen, cpu.output);
      if (stop_after && !--stop_after) stopping = true;
    } else if (result == ISKRA_F_WAIT) {
      return (cpu.keys.armed && !stopping && !stop_after) ? 0 : -1;
    } else if (result != ISKRA_F_STEP) return result;
  }
  return ISKRA_F_LIMIT;
}
