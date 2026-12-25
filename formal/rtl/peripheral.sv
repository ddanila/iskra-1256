// Compare elapsed-time arithmetic with the factored counters.
module scan_sat(input [2:0] phase,g5,input [3:0] g16,input [8:0] line,
                input [18:0] elapsed,input album,large_mode,output bad);
  wire [2:0] np,n5,column;
  wire [3:0] n16,scan;
  wire [8:0] nl;
  wire [18:0] nt;
  wire [9:0] address;
  wire visible,fetch,frame;
  scan_count count(phase,g5,g16,line,elapsed,album,nt,nl,np,n5,n16,frame);
  scan_window win(phase,g5,g16,line,large_mode,visible,fetch,address,scan,column);
  wire [9:0] x={g5,g16,phase};
  wire [9:0] u=x>>large_mode;
  wire [8:0] v=line>>large_mode;
  wire [18:0] period=album ? 200000 : 180000;
  wire valid=g5<5 && line<313 && elapsed<period+639;
  wire end_frame=x==639 && elapsed>=period-1;
  assign bad=valid && (
    {n5,n16,np}!=(x==639 ? 0 : x+1) ||
    nl!=(end_frame ? 0 : line+(x==639)) || frame!=end_frame ||
    nt!=(end_frame ? elapsed+1-period : elapsed+1) ||
    visible!=(x<512 && line<256) ||
    fetch!=(visible && (large_mode ? x[3:0]==0 : x[2:0]==0)) ||
    (visible && (address!=(v/16)*64+u/8 || address>(large_mode ? 479 : 1023) ||
                 scan!=v%16 || column!=u%8)));
endmodule

// Unroll two logical ИР1 sections and the D31 countdown.
module tape_sat(input [7:0] data,input fill,input [1:0] fault,output bad);
  wire [7:0] q[0:10];
  wire [3:0] left[0:10];
  wire [9:0] mismatch;
  assign q[0]=data;
  assign left[0]=fault==3 ? 8 : 9;
  for(genvar i=0;i<10;i=i+1) begin: stage
    wire a,b;
    p12_steer gates(~q[i][0],left[i]!=0,1'b1,a,b);
    wire bit_out=i==8 ? fill : data[i%8];
    wire [1:0] required=i==9 ? 0 : (bit_out ? 2 : 1);
    assign mismatch[i]={b,a}!=required;
    assign left[i+1]=left[i]-1'b1;
    assign q[i+1]=fault==1 ? {q[i][6:0],fill} : {fill^(fault==2),q[i][7:1]};
  end
  assign bad=|mismatch;
endmodule
