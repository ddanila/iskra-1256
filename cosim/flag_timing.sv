`timescale 1ps/1ps
// Free-running literal cycle with external sources and W overrides idle.
// Use the actual P6 strobes and P4/P5 decoder rather than a testbench flag clock.
module flag_timing;
  reg clk=0, clear=0;
  reg [7:0] op,a,b;
  wire [3:0] strobes;
  wire [79:0] dec;
  wire [15:0] d1=dec[79:64], sel=dec[47:32];
  wire cyc,q1,q2;
  wire [1:0] phase,period;
  wire [15:0] t,u;
  p6_strobes p6(op,strobes);
  control p45(op,strobes,dec);
  cycle_pin d12(op,dec,cyc);
  wire [15:0] d3=~dec[63:48];
  timing phases(clk,clear,{1'bx,~(d3[6]&d3[5]),d3[9],cyc},q1,q2,phase,period,t,u);
  wire f0=q1&q2;
  wire literal=|d1[2:0];
  wire operand=literal & u[4];
  // P4 D18.3 releases on the falling edge of f0. During II.t1 the
  // separate D26/D29 accumulator path also sees the M -> CM command.
  wire wclk=~(operand & f0);
  wire accclk=~((operand | (t[1] & (|d1[15:12]))) & f0);
  reg w0;
  always @(negedge t[0]) if (!clear) w0<=0;
  wire [5:0] pins={~u[4],~sel[1],~sel[2],~sel[0],~d1[3],1'b1};
  wire [7:0] f;
  wire c4,c8,eq,w1,w2,take;
  p3_data p3(pins,2'b0,~b,8'bx,~a,w0,,,,f,c4,c8,eq);
  p3_flags flags(wclk,1'b0,literal,eq,c4,c8,2'b11,2'b11,w1,w2);
  p4_condition d5(~d1,w1,w2,take,);
  integer captures, i, j;
  time drive, sample_at, enable_at;
  always @(negedge wclk) enable_at=$time;
  // Sensitivity envelope only. NTE74181 arithmetic analogue, docs/w2.md.
  // Never infer the opposite value when a setup deadline is missed.
  function automatic bounded(input time window, input integer extra_ns, input bit value);
    bounded = (43000+19000+1000*extra_ns < window) ? value : 1'bx;
  endfunction
  integer extra;
  reg [7:0] acc;
  always @(posedge operand) drive=$time;
  always @(posedge accclk) if(!clear) acc<=~f;
  always @(posedge wclk) if(!clear && literal) begin
    captures=captures+1;
    sample_at=$time;
    if(w0!==0 || !t[4] || !u[4]) $fatal(1,"literal phase");
  end
  task tick; begin #83333; clk=~clk; #1; end endtask
  reg [7:0] expected;
  reg carry;
  initial begin
    for(i=0;i<3*256;i=i+1) begin
      clear=1;clk=0;op=8'h20+(i>>8);a=i[7:0];b=8'h80;
      captures=0;w0=1; #10; clear=0;
      case(op)
        8'h20: begin expected=a^b;carry=a[7];end
        8'h21: begin expected=a&b;carry=({1'b0,a}+{1'b0,(a&~b)})>=256;end
        default: begin expected=a|b;carry=0;end
      endcase
      for(j=0;j<24 && !captures;j=j+1) tick();
      if(captures!=1 || {acc,w1,w2}!=={expected,!expected,carry})
          $fatal(1,"literal %h A=%h ACC=%h W=%b%b captures=%d",op,a,acc,w1,w2,captures);
      if(sample_at-drive!=166668) $fatal(1,"aperture %t",sample_at-drive);
      if(sample_at-enable_at!=83334) $fatal(1,"f0 window");
      for(extra=0;extra<=200;extra=extra+1) begin
        if(bounded(sample_at-drive,extra,w2)!==(extra<=104 ? carry : 1'bx) ||
           bounded(sample_at-enable_at,extra,w2)!==(extra<=21 ? carry : 1'bx))
          $fatal(1,"delay envelope");
      end
      // Allow the rest of the operand cycle to finish before changing RgM.
      while(period!=0 && j<32) begin tick(); j=j+1; end
      if(period!=0 || captures!=1) $fatal(1,"period");
      op=8'h2e;
      repeat(6) tick();
      if (take!==carry || w2!==carry) $fatal(1,"BW2");
    end
    $display("PASS 768 timed literal/BW2 sequences, II.t1 to D10 = 166668 ps (ideal clock)");
  end
endmodule
