/* Explicit synthetic input for the 1988 two-channel demonstration.
 * Each block contains 256 positive, high-byte-first test words. */
#ifndef ISKRA_DEMO_ADC_H
#define ISKRA_DEMO_ADC_H
#include "functional.h"

static void demo_adc(iskra_adc *a) {
  a->active = false;
  for (unsigned i = 0; i < 256; ++i) {
    for (unsigned ch = 0; ch < 2; ++ch) {
      unsigned sample = 2 * (ch ? 255 - i : i);
      a->bytes[ch][2*i] = (uint8_t)(sample >> 8);
      a->bytes[ch][2*i+1] = (uint8_t)sample;
    }
  }
}
#endif
