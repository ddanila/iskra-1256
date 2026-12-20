# External interface

The environment supplies a request level and a response for a command. Device-specific keyboards, printers, tape transports and display logic lie outside the CPU contract.

## Exchange and poll

XCHG copies old ACC to OUT and old IN to ACC. The reconstructed adapter consumes IN by clearing it. POLL samples the request level into W2. The adapter also sets W1 and clears ACC. Its repeated idle poll can yield control to the host before another retirement.

## Command cycle

IO presents ACC as the command and OUT as the data byte. Command zero selects the device identified by OUT in the reconstruction. A source may supply a byte with a validity mask. For an answer the device provides four status bits, including the possibility of status zero.

| Response | W1 | ACC in the reconstruction | Progress |
|---|---|---|---|
| Pending | — | Held | Wait |
| Answer | 1 | Zero-extended status | Retire |
| Timeout | 0 | 00 | Retire |

An answered zero and a timeout are distinguishable by W1. The manual allows 5 µs for a reply. The discrete model takes timeout as an input rather than counting clocks. The reconstruction clears W2 on IO and accepts input data only on a valid response.

## Reproducing an interaction

Supply the same initial input latch, request level and response sequence to each machine. Compare device selection, command and outgoing data before comparing resulting state. Host scheduling decisions are separate from physical bus timing.

Rules · BUS · IO
