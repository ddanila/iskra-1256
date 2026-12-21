/* Exercise the 007-30 bus and locate matching key tables in reader order.
 * This lookup is a host experiment, not a firmware execution path. */
#include "keyboard.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned read_key(iskra_keyboard *k, unsigned sw) {
  if (iskra_keyboard_command(k, 0xd, 0).status != 1 ||
      !iskra_contact(k, sw, true))
    exit(1);
  iskra_reply reply = iskra_keyboard_command(k, 4, 0);
  iskra_contact(k, sw, false);
  if (reply.status != 2 || reply.valid_mask != 0xff)
    exit(1);
  return reply.data;
}

/* 007-30 execution 1, appendix 1. Operator guide figure 5 uses the
 * arithmetic keypad and the lower legend of S44 for SQR. */
static int museum_keys(iskra_keyboard *k, const uint8_t *rom) {
  static const unsigned contacts[] = {
    81, /* ЛИСТ on an empty machine, factory tests 1.2.7 */
    4, 7, 15, 9, 11, 3, 6, 13, 4, 6, 44, 34, 59, 1, 1, 82
  };
  static const uint8_t codes[] = {
    0x50, 3, 6, 14, 8, 10, 2, 5, 12, 3, 5, 0xab, 0x21, 0x3a, 0, 0, 0x51
  };
  static const uint8_t free_memory[] = {
    0x43, 0x42, 0x4f, 0xe2, 0x4f, 0xe4, 0x48, 0x41, 0xf1,
    0x20, 0xf0, 0x41, 0x4d, 0xf1, 0x54, 0xf8, 0x3d
  };
  _Static_assert(sizeof contacts / sizeof contacts[0] == sizeof codes, "key count");
  for (size_t i = 0; i < sizeof codes; ++i) {
    if (contacts[i] == 44 && !iskra_contact(k, ISKRA_SHIFT, true))
      return 1;
    unsigned code = read_key(k, contacts[i]);
    if (contacts[i] == 44 && !iskra_contact(k, ISKRA_SHIFT, false))
      return 1;
    if (code != codes[i]) {
      fprintf(stderr, "S%u returned %02x, expected %02x\n", contacts[i], code, codes[i]);
      return 1;
    }
  }
  if (memcmp(rom + 0x512, free_memory, sizeof free_memory) ||
      memcmp(rom + 0x324, "SQR", 3)) {
    fprintf(stderr, "museum strings differ in pinned P7 image\n");
    return 1;
  }
  puts("007-30 LIST and figure 5 key codes OK, P7 strings at 0512 and 0324 OK");
  return 0;
}

/* 3.040.259 ТО appendix 1 supplies the S numbers for the API.
 * The matrix in 3.040.261 Э3 stops at S107. Exercise the special
 * lines while a character read is pending, including latched SHIFT. */
static int check_matrix(void) {
  iskra_keyboard k = {0};
  if (iskra_keyboard_command(&k, 0, 1).status != 2)
    return 1;
  for (unsigned sw = 1; sw <= 107; ++sw) {
    unsigned code = sw - 1;
    if (read_key(&k, sw) != code ||
        !iskra_contact(&k, ISKRA_SHIFT, true) ||
        read_key(&k, sw) != (code | 0x80) ||
        !iskra_contact(&k, ISKRA_SHIFT, false) ||
        !iskra_contact(&k, ISKRA_LOCK, true) ||
        !iskra_contact(&k, ISKRA_LOCK, false) ||
        read_key(&k, sw) != (code | 0x80) ||
        /* 1986 §18.11 predicts cancellation here. Characterize the
         * current set/reset model separately from that claim. */
        !iskra_contact(&k, ISKRA_LOCK, true) ||
        !iskra_contact(&k, ISKRA_LOCK, false) ||
        read_key(&k, sw) != (code | 0x80) ||
        !iskra_contact(&k, ISKRA_SHIFT, true) ||
        !iskra_contact(&k, ISKRA_SHIFT, false) ||
        read_key(&k, sw) != code) {
      fprintf(stderr, "incorrect keyboard register at S%u\n", sw);
      return 1;
    }
  }
  for (unsigned sw = ISKRA_RESET; sw <= ISKRA_LAT; ++sw) {
    if (iskra_keyboard_command(&k, 0xd, 0).status != 1)
      return 1;
    for (int down = 1; down >= 0; --down) {
      if (!iskra_contact(&k, sw, down) ||
          iskra_reset_pressed(&k) != (down && sw == ISKRA_RESET))
        return 1;
      iskra_reply lang = iskra_keyboard_command(&k, 0xf, 0);
      iskra_reply key = iskra_keyboard_command(&k, 4, 0);
      if (lang.status != 2 || lang.valid_mask != 0x80 ||
          lang.data != (down && sw == ISKRA_LAT ? 0x80 : 0) ||
          key.status != 1 || key.valid_mask != 0) {
        fprintf(stderr, "special contact S%u changed pending read\n", sw);
        return 1;
      }
    }
  }
  return 0;
}

int main(void) {
  iskra_keyboard k = {0};
  uint8_t rom[32768];
  if (fread(rom, 1, sizeof rom, stdin) != sizeof rom || getchar() != EOF)
    return 2;
  if (iskra_keyboard_command(&k, 0, 1).status != 2)
    return 1;
  const char legends[] = "0123456789.-+/* ";
  unsigned keys[sizeof legends - 1];
  for (unsigned i = 0; i < sizeof legends - 1; ++i) {
    keys[i] = read_key(&k, i + 1);
    if (keys[i] >= sizeof legends - 1)
      return 1;
  }
  unsigned count = 0;
  for (unsigned base = 0; base + sizeof legends - 1 <= sizeof rom; ++base) {
    unsigned i = 0;
    while (i < sizeof legends - 1 && rom[base + keys[i]] == legends[i])
      ++i;
    if (i != sizeof legends - 1)
      continue;
    printf("%04x  S3 S13 S4 -> %c%c%c\n", base, rom[base + keys[2]],
           rom[base + keys[12]], rom[base + keys[3]]);
    ++count;
  }
  return !count || check_matrix() || museum_keys(&k, rom);
}
