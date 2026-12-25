// 3.048.115 table 2 and 3.048.114 table 5. Logical levels.
// sample_strobe precedes a coincident call. Signed magnitude on both ports.
module analog_port(
  input wire clk, reset, call, sample_strobe,
  input wire [5:0] address, input wire [3:0] command,
  input wire [7:0] data, input wire [9:0] sample,
  output reg [7:0] result, output reg [1:0] status,
  output reg [5:0] selector, output reg held,
  output wire [43:0] outputs
);
  reg [9:0] buffered;
  reg [1:0] upper [0:3];
  reg wide [0:3];
  reg [10:0] code [0:3];
  assign outputs={code[3],code[2],code[1],code[0]};
  wire [1:0] port=address[1:0];
  wire [9:0] current=sample_strobe && !held ? sample : buffered;
  integer i;
  always @(posedge clk) begin
    if(reset) begin
      held<=0; selector<=0; buffered<=0; result<=0; status<=0;
      for(i=0;i<4;i=i+1) begin upper[i]<=0; wide[i]<=0; code[i]<=0; end
    end else begin
      buffered<=current;
      if(call) begin
        result<=0; status<=2;
        if(address==32) begin
          case(command)
            0,4: ;
            1: begin selector<=0; held<=0; buffered<=0; end
            11: selector<=data[5:0];
            12: begin held<=1; result<={current[9],6'b0,current[8]}; end
            14: begin held<=0; result<=current[7:0]; end
            default: status<=0;
          endcase
        end else if(address[5:2]==9) begin
          case(command)
            0,4: ;
            1: begin upper[port]<=0; wide[port]<=0; code[port]<=0; end
            11: wide[port]<=data[5];
            8: upper[port]<={data[7],data[0]};
            10: code[port]<={wide[port],upper[port],data};
            default: status<=0;
          endcase
        end else status<=0;
      end
    end
  end
endmodule
