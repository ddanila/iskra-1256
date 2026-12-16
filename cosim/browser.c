/* Single-machine browser adapter. Run inside a worker. The two arrays in
 * image.h are generated together so an unresolved byte always traps. */
#include <string.h>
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

/* Mirror terminal.c. Power (-1) and the separate Reset line (-2). */
static bool stopping;
static unsigned until_stop;
static uint64_t end;

/* Return 1 between slices so the browser can deliver ОСТАН during СЧЕТ.
 * Resume with -3. Use -4 to request a stop on the next armed poll. */
EXPORT(slice) int slice(int code, unsigned stop_after) {
  if (code >= -2) {
    stopping = false;
    until_stop = stop_after;
  }
  if (code == -4) stopping = true;
  if (code == -2) {
    /* X1:30 high, keyboard Reset at 0100. Retain the physical RAM. */
    uint8_t ram[sizeof cpu.ram];
    memcpy(ram, cpu.ram, sizeof ram);
    iskra_functional_init(&cpu, image, valid);
    memcpy(cpu.ram, ram, sizeof ram);
    cpu.pc = 0x100;
    iskra_screen_init(&screen);
  } else if (code == -1) {
    iskra_functional_init(&cpu, image, valid);
    iskra_screen_init(&screen);
  } else if (code >= 0) {
    if (!cpu.keys.armed || code > 255 || (code & 127) >= ISKRA_RESET-1) return -1;
    press(code);
  }
  if (code >= -2) end = cpu.instructions + 20000000;
  uint64_t limit = cpu.instructions + 200000;
  if (limit > end) limit = end;
  while (cpu.instructions < limit) {
    if (stopping && cpu.keys.armed) {
      press(0x4e);
      stopping = false;
    }
    iskra_functional_result result = stopping ? iskra_functional_step(&cpu) :
        iskra_functional_run(&cpu, (size_t)(limit - cpu.instructions));
    if (result == ISKRA_F_LIMIT) break;
    if (result == ISKRA_F_DISPLAY) {
      iskra_screen_write(&screen, cpu.output);
      if (until_stop && !--until_stop) stopping = true;
    } else if (result == ISKRA_F_WAIT) {
      return (cpu.keys.armed && !stopping && !until_stop) ? 0 : -1;
    } else if (result != ISKRA_F_STEP) return result;
  }
  return cpu.instructions < end ? 1 : ISKRA_F_LIMIT;
}

EXPORT(advance) int advance(int code, unsigned stop_after) {
  int result = slice(code, stop_after);
  while (result == 1) result = slice(-3, 0);
  return result;
}
