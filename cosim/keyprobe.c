/* Exercise the 007-30 bus and locate matching key tables in reader order.
 * This lookup is a host experiment, not a firmware execution path. */
#include "keyboard.h"
#include <stdio.h>
#include <stdlib.h>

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
  return count ? 0 : 1;
}
