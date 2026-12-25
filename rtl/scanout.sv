// Candidate settled counter chain. D14/D15 on 2.051.003 and D12/D14
// on 2.050.007. Test the divider interpretation separately from Z1.
module scan_count(input [2:0] phase, group5, input [3:0] group16,
                  input [8:0] line, input [18:0] elapsed,
                  input album, output [18:0] next_time, output [8:0] next_line,
                  output [2:0] next_phase,next5, output [3:0] next16,
                  output frame);
  wire carry=&phase;
  wire block_end=carry && &group16;
  wire end_line=block_end && group5==4;
  wire [18:0] period=album ? 200000 : 180000;
  assign next_phase=phase+1'b1;
  assign next16=group16+carry;
  assign next5=end_line ? 0 : group5+block_end;
  assign frame=end_line && elapsed+1>=period;
  assign next_time=elapsed+1-(frame ? period : 0);
  assign next_line=frame ? 0 : line+end_line;
endmodule

module scan_window(input [2:0] phase, group5, input [3:0] group16,
                   input [8:0] line, input large_mode,
                   output visible,fetch,output [9:0] address,output [3:0] scan,
                   output [2:0] column);
  wire [5:0] cell_x={group5[1:0],group16};
  assign visible=!line[8] && !group5[2];
  assign fetch=visible && phase==0 && (!large_mode || !cell_x[0]);
  assign address=!visible ? 0 : large_mode ?
      {1'b0,line[7:5],1'b0,cell_x[5:1]} : {line[7:4],cell_x};
  assign scan=!visible ? 0 : large_mode ? line[4:1] : line[3:0];
  assign column=!visible ? 0 : large_mode ? {cell_x[0],phase[2:1]} : phase;
endmodule

`ifndef SCAN_PROOF
module scanout(input clk,reset,album,enlarge,cursor_enable,input [9:0] cursor,
               input [6:0] code, output [9:0] address,output [3:0] scan,
               output [2:0] column, output visible,fetch,pixel,frame);
  reg [2:0] phase,g5;
  reg [3:0] g16;
  reg [8:0] line;
  reg [18:0] elapsed;
  reg large_mode;
  wire [2:0] np,n5;
  wire [3:0] n16;
  wire [8:0] nl;
  wire [18:0] nt;
  scan_count count(phase,g5,g16,line,elapsed,album,nt,nl,np,n5,n16,frame);
  scan_window win(phase,g5,g16,line,large_mode,visible,fetch,address,scan,column);
  wire [4:0] dots;
  bosgi generator(code,scan,address,cursor,cursor_enable,dots);
  reg [4:0] serial;
  assign pixel=visible && (fetch ? dots[4] : serial[4]);
  always @(posedge clk) begin
    if(reset) begin
      phase<=0; g5<=0; g16<=0; line<=0; elapsed<=0; serial<=0;
      large_mode<=enlarge;
    end else begin
      phase<=np; g5<=n5; g16<=n16; line<=nl; elapsed<=nt;
      if(frame) large_mode<=enlarge;
      if(fetch) serial<=large_mode ? dots : {dots[3:0],1'b0};
      else if(!large_mode || phase[0]) serial<={serial[3:0],1'b0};
    end
  end
endmodule
`endif
