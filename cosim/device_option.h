#ifndef ISKRA_DEVICE_OPTION_H
#define ISKRA_DEVICE_OPTION_H

#include <stdbool.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static bool read_device_field(const char **config, unsigned *out, char delimiter) {
  const char *s = *config;
  unsigned v = 0;
  if (*s < '0' || *s > '9') return false;
  do {
    unsigned digit = *s++ - '0';
    if (v > (UINT_MAX - digit) / 10) return false;
    v = v * 10 + digit;
  } while (*s >= '0' && *s <= '9');
  if (*s != delimiter) return false;
  *out = v;
  *config = s + 1;
  return true;
}

#endif
