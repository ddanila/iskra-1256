#include "machine.h"

static const char *reason(iskra_result r) {
  switch (r) {
  case ISKRA_ROM_HOLE: return "ROM_hole";
  case ISKRA_UNKNOWN_INPUT: return "unknown_input";
  case ISKRA_ALIAS_PAGE: return "invalid_dispatch_page";
  case ISKRA_ALIAS_DIGIT: return "invalid_bcd_digit";
  case ISKRA_UNLISTED: return "unlisted";
  case ISKRA_IO_WAIT: return "io_wait";
  case ISKRA_BUDGET: return "budget";
  case ISKRA_BREAK: return "break";
  case ISKRA_NEED_CONDITION: return "P4_D5_condition";
  case ISKRA_NEED_DATAPATH: return "unresolved_period_II";
  case ISKRA_MEMORY_WAIT: return "memory_wait";
  case ISKRA_NEED_READ_PATH: return "P2_read_consumer";
  case ISKRA_NEED_SHORT_ACCESS: return "P2_short_access";
  case ISKRA_NEED_MEMORY_CONTROL: return "P2_address_and_call";
  case ISKRA_NEED_BUS: return "unverified_bus_controls";
  case ISKRA_NEED_M2: return "P4_D27_M2";
  case ISKRA_NEED_ALU: return "P3_D12_D13_inputs";
  case ISKRA_NEED_PERIOD: return "P3_D30_D31_period";
  case ISKRA_NEED_STACK: return "P6_D18_D21_unwritten";
  case ISKRA_NEED_MUX: return "P6_137_139_mux";
  default: return "unexpected";
  }
}
