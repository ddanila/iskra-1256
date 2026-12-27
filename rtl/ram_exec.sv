// Proposed instruction-bus adapter. Logical addresses and active-high requests.
// A data access owns the shared port until its acknowledgement. The fetch
// sequencer must hold its request while fetch_ready is low.
module ram_exec(
  input wire enabled, fetch, data_request, data_write, ram_ready,
  input wire [13:0] pc,
  input wire [15:0] data_address,
  input wire [7:0] rom_data, ram_data,
  output wire [15:0] ram_address,
  output wire ram_request, ram_write, fetch_ready,
  output wire [7:0] instruction
);
  wire mapped = enabled && pc[13];
  assign ram_address = data_request ? data_address : {2'b0,pc};
  assign ram_request = data_request || (mapped && fetch);
  assign ram_write = data_request && data_write;
  assign fetch_ready = fetch && (!mapped || (!data_request && ram_ready));
  assign instruction = mapped ? ram_data : rom_data;
endmodule
