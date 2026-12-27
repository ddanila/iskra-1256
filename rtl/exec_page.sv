// Proposed byte-only adapter on 5.282.171. Settled levels, no delay model.
// The program card replaces the selected ROM in experiment mode.
// Each *_sink bit means pull the corresponding open collector line low.
// commit is a single internal event per accepted write before data reply.
module exec_page(
  input wire enabled, commit, data_ready, program_ready,
  input wire x23_13_n, x23_14_n, x23_15_n,
  input wire [15:0] x23_32_17_n,
  input wire [7:0] x23_40_33_n,
  input wire x13_13_n, x13_15_n,
  input wire [12:0] x13_29_17_n,
  input wire [7:0] loader_byte,
  output wire x23_16_sink, x13_16_sink,
  output wire [7:0] x23_40_33_sink, x13_40_33_sink,
  output wire [7:0] loader_index
);
  wire [16:0] a = ~{x23_32_17_n,x23_15_n};
  wire [13:0] pc = ~{x13_29_17_n,x13_15_n};
  wire data_hit = enabled && !x23_13_n && a[16:8]==9'h020;
  wire code_hit = pc[13:8]==6'h20;
  wire boot_hit = pc[13:8]==0;
  reg [7:0] page[0:255];

  always @(posedge commit)
    if(data_hit && !x23_14_n) page[a[7:0]] <= ~x23_40_33_n;
  assign x23_16_sink = data_hit && data_ready;
  assign x23_40_33_sink = data_hit && x23_14_n ? page[a[7:0]] : 8'b0;
  assign loader_index = pc[7:0];
  wire program_hit = enabled && !x13_13_n && (boot_hit || code_hit);
  assign x13_16_sink = program_hit && program_ready;
  assign x13_40_33_sink = program_hit ? (boot_hit ? loader_byte : page[pc[7:0]]) : 8'b0;
endmodule
