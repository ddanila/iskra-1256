/* Single-machine browser adapter. Run inside a worker. The П7 arrays in
 * image.h are generated together so an unresolved byte always traps. */
#include <string.h>
#include "functional.h"
#include "trainer.h"
#include "rally.h"
#include "screen.h"
#include "adc.h"
#include "image.h"

static iskra_functional cpu;
static iskra_screen screen;

#define EXPORT(name) __attribute__((export_name(#name)))
EXPORT(cells) const uint8_t *cells(void) { return screen.cells[0]; }
EXPORT(raster) const uint8_t *raster(int cursor) {
  static uint8_t dots[ISKRA_RASTER_BYTES];
  iskra_screen_render(&screen, cursor, dots);
  return dots;
}
EXPORT(width) unsigned width(void) { return screen.width; }
EXPORT(height) unsigned height(void) { return screen.height; }
EXPORT(x) unsigned x(void) { return screen.x; }
EXPORT(y) unsigned y(void) { return screen.y; }
EXPORT(pc) unsigned pc(void) { return cpu.pc; }
EXPORT(fault) unsigned fault(void) { return cpu.fault; }

static uint8_t paper[4096];
static unsigned pending;
EXPORT(print_data) const uint8_t *print_data(void) { return paper; }
EXPORT(take_print) unsigned take_print(void) {
  unsigned n = pending;
  pending = 0;
  return n;
}

static iskra_adc adc;
static bool simulate_adc;
EXPORT(adc_demo) void adc_demo(int enabled) { simulate_adc = enabled != 0; }

static bool trainer;
static uint64_t last_poll;
EXPORT(trainer_mode) void trainer_mode(int enabled) { trainer = enabled != 0; }

/* A modern program may bring its own ROM in place of П7. */
static const uint8_t *board_rom = image, *board_valid = valid;
static uint8_t own_image[sizeof image], own_known[sizeof valid];
EXPORT(own_rom) uint8_t *own_rom(void) { return own_image; }
EXPORT(own_valid) uint8_t *own_valid(void) { return own_known; }
EXPORT(use_own_rom) void use_own_rom(int enabled) {
  board_rom = enabled ? own_image : image;
  board_valid = enabled ? own_known : valid;
}

static unsigned ram_bytes = 4096;
static uint8_t media[1024 * 1024];
static iskra_tape tape = {.data=media, .capacity=sizeof media};
static bool printer_attached = true;
static iskra_daro daro;
static bool use_daro;
EXPORT(printer_handshake) void printer_handshake(unsigned reset, unsigned byte, int out) {
  daro = (iskra_daro){.reset_polls=reset, .byte_polls=byte, .paper_out=out != 0};
  use_daro = true;
  cpu.daro = &daro;
}
EXPORT(attach_printer) void attach_printer(int attached) {
  printer_attached = attached != 0;
  cpu.printer = printer_attached;
  cpu.daro = use_daro ? &daro : NULL;
}
static bool cassette_attached = true;
EXPORT(attach_cassette) void attach_cassette(int attached) {
  cassette_attached = attached != 0;
  cpu.tape = cassette_attached ? &tape : NULL;
}
EXPORT(configure) int configure(unsigned kib) {
  if (kib != 4 && kib != 8 && kib != 16 && kib != 32 && kib != 48 && kib != 64) return -1;
  ram_bytes = kib * 1024;
  return 0;
}
EXPORT(tape_data) uint8_t *tape_data(void) { return media; }
EXPORT(tape_size) unsigned tape_size(void) { return tape.length; }
EXPORT(tape_position) unsigned tape_position(void) { return tape.position; }
EXPORT(mount) int mount(unsigned length) {
  if (length > sizeof media || length % 256) return -1;
  tape = (iskra_tape){.data=media, .capacity=sizeof media, .length=length};
  attach_cassette(1);
  return 0;
}

/* The block length includes the checksum. Never round it to a TAP zone. */
EXPORT(mount_p12) int mount_p12(unsigned length, unsigned byte_polls, unsigned rewind_polls,
                                unsigned bad_frame, unsigned loss_at, unsigned disconnect_after,
                                int at_beginning, int protected_media) {
  static iskra_p12 drive;
  if (length > sizeof media) return -1;
  drive = (iskra_p12){
    .byte_polls=byte_polls, .rewind_polls=rewind_polls, .bad_frame=bad_frame,
    .loss_at=loss_at, .disconnect_after=disconnect_after,
    .at_beginning=at_beginning!=0, .protected_media=protected_media!=0
  };
  tape = (iskra_tape){.data=media, .capacity=sizeof media, .length=length, .p12=&drive};
  attach_cassette(1);
  return 0;
}

static void press(unsigned code) {
  unsigned key = (code & 127) + 1;
  if (code & 128) iskra_contact(&cpu.keys, ISKRA_SHIFT, true);
  iskra_contact(&cpu.keys, key, true);
  iskra_contact(&cpu.keys, key, false);
  if (code & 128) iskra_contact(&cpu.keys, ISKRA_SHIFT, false);
}

/* Mirror terminal.c. Power (-1) and the separate Reset line (-2). */
static bool rally, paced;
static uint64_t active;
EXPORT(rally_mode) void rally_mode(int enabled) { rally = enabled != 0; }
EXPORT(rally_idle) int rally_idle(void) { return rally && interrupt_idle(&cpu,active); }
EXPORT(pace) void pace(int enabled) { paced = enabled != 0; }
EXPORT(return_key) int return_key(void) {
  if (!rally || !cpu.keys.armed) return 0;
  press(1);
  return 1;
}
static bool stopping;
static unsigned until_stop;
static uint64_t end;

/* The scripted loader and the clocked worker share one machine. Deadlines
 * are absolute tenths of a microsecond, representable exactly by JS for
 * decades of continuous execution. */
static uint64_t writes;
EXPORT(live_ticks) double live_ticks(void) { return (double)cpu.ticks; }
EXPORT(live_steps) double live_steps(void) { return (double)cpu.instructions; }
EXPORT(live_writes) double live_writes(void) { return (double)writes; }
EXPORT(live_keys) unsigned live_keys(void) { return cpu.keys.armed | cpu.keys.ready << 1; }
EXPORT(live_key) int live_key(unsigned code) { return iskra_tap(&cpu, code); }
EXPORT(live_until) int live_until(double deadline) {
  if (trainer || !(deadline >= 0 && deadline <= live_ticks() + 10000000)) return -1;
  while (cpu.ticks < (uint64_t)deadline) {
    if (pending == sizeof paper) return 1;
    iskra_functional_result result = iskra_run_until(&cpu, (uint64_t)deadline);
    if (result == ISKRA_F_LIMIT) break;
    if (result == ISKRA_F_DISPLAY) {
      iskra_screen_write(&screen, cpu.output);
      ++writes;
    } else if (result == ISKRA_F_PRINT) paper[pending++] = cpu.output;
    else return result;
  }
  return 0;
}

/* Return 1 between slices so the browser can deliver ОСТАН during СЧЕТ.
 * Resume with -3. Use -4 to request a stop on the next armed poll. */
EXPORT(slice) int slice(int code, unsigned stop_after) {
  if (cpu.continuous) {
    cpu.continuous = false;
    end = cpu.instructions + 20000000;
  }
  if (code >= -2) {
    stopping = false;
    until_stop = stop_after;
  }
  if (code == -4) stopping = true;
  if (code == -2 || code == -1) {
    writes = 0;
    last_poll = 0;
    pending = 0;
  }
  if (code == -2 && trainer) {
    trainer_reset(&cpu);
  } else if (code == -2) {
    /* X1:30 high, keyboard Reset at 0100. Retain the physical RAM. */
    static uint8_t ram[sizeof cpu.ram];
    memcpy(ram, cpu.ram, sizeof ram);
    iskra_functional_init(&cpu, trainer ? upper : board_rom, trainer ? NULL : board_valid);
    cpu.ram_size = ram_bytes;
    attach_cassette(cassette_attached);
    attach_printer(printer_attached);
    if (simulate_adc) cpu.adc = &adc;
    memcpy(cpu.ram, ram, sizeof ram);
    cpu.pc = 0x100;
    iskra_screen_init(&screen);
  } else if (code == -1) {
    daro.remaining = 0;
    if (simulate_adc) demo_adc(&adc);
    iskra_functional_init(&cpu, trainer ? upper : board_rom, trainer ? NULL : board_valid);
    cpu.ram_size = ram_bytes;
    attach_cassette(cassette_attached);
    attach_printer(printer_attached);
    if (simulate_adc) cpu.adc = &adc;
    iskra_screen_init(&screen);
  } else if (code >= 0) {
    if (!cpu.keys.armed || code > 255 || (code & 127) >= ISKRA_RESET-1) return -1;
    press(code);
  }
  /* Life computes an entire generation between display writes. */
  if (code >= -2)
    end = cpu.instructions + (ram_bytes == 65536 || stop_after ? 600000000 : 20000000);
  if (code >= -2) active = cpu.instructions;
  uint64_t limit = cpu.instructions + (paced ? 6000 : 200000);
  if (limit > end) limit = end;
  while (cpu.instructions < limit) {
    if (stopping && cpu.keys.armed) {
      press(0x4e);
      stopping = false;
    }
    if (!stopping && !until_stop && rally_idle()) return 0;
    iskra_functional_result result = (stopping || rally) ? iskra_functional_step(&cpu) :
        iskra_functional_run(&cpu, (size_t)(limit - cpu.instructions));
    if (result == ISKRA_F_LIMIT) break;
    if (result == ISKRA_F_PRINT) {
      if (pending == sizeof paper) return ISKRA_F_LIMIT;
      paper[pending++] = cpu.output;
      if (pending == sizeof paper) return 1;
    } else if (result == ISKRA_F_DISPLAY) {
      active = cpu.instructions;
      iskra_screen_write(&screen, cpu.output);
      if (until_stop && !--until_stop) stopping = true;
    } else if (result == ISKRA_F_WAIT) {
      if (trainer && trainer_continue(&cpu, &last_poll)) continue;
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

#include "lab.h"
