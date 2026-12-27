// Reconstruct hypothetical connector levels from logical accesses.
// No CPU stall, propagation time or simultaneous same-address write assumed.
module exec_page_check;
  reg enabled, commit, data_ready, program_ready;
  reg x23_13_n, x23_14_n, x23_15_n, x13_13_n, x13_15_n;
  reg [15:0] x23_32_17_n;
  reg [12:0] x13_29_17_n;
  reg [7:0] x23_40_33_n, loader[0:255];
  wire [7:0] loader_index, x23_40_33_sink, x13_40_33_sink;
  wire [7:0] loader_byte = loader[loader_index];
  wire x23_16_sink, x13_16_sink;
  exec_page dut(.*);
  integer file, kind, a, v, reads, writes, fetches;
  initial begin
    $readmemh("build/fast/boot.hex",loader);
    enabled=1; commit=0; data_ready=1; program_ready=1;
    x23_13_n=0; x13_13_n=0; x23_14_n=1;
    // Include AMP16 aliases and all simultaneous program page selections.
    for(a=0;a<131072;a=a+1) begin
      {x23_32_17_n,x23_15_n}=~a[16:0];
      {x13_29_17_n,x13_15_n}=~a[13:0];
      #1;
      if(x23_16_sink!==(a>=8192 && a<8448)) $fatal(1,"data alias %h",a);
      if(x13_16_sink!==((a%16384)<256 || ((a%16384)>=8192 && (a%16384)<8448)))
        $fatal(1,"program alias %h",a);
    end
    file=$fopen("build/fast/bus.txt","r");
    reads=0; writes=0; fetches=0;
    while($fscanf(file,"%d %d %d",kind,a,v)==3) begin
      x23_13_n=kind<3; x13_13_n=kind>=3; x23_14_n=kind!=4;
      {x23_32_17_n,x23_15_n}=~a[16:0];
      {x13_29_17_n,x13_15_n}=~a[13:0];
      x23_40_33_n=~v[7:0];
      data_ready=0; program_ready=0; #1;
      if(x23_16_sink || x13_16_sink) $fatal(1,"early reply");
      if(kind<3 && x13_40_33_sink!==v[7:0]) $fatal(1,"late program data");
      if(kind==3 && a>=4096 && x23_40_33_sink!==v[7:0]) $fatal(1,"late read data");
      if(kind==4) begin commit=1; #1; commit=0; end
      data_ready=1; program_ready=1; #1;
      if(kind<3) begin
        if(!x13_16_sink || x13_40_33_sink!==v[7:0]) $fatal(1,"fetch %h",a);
        if(a>=8192) fetches=fetches+1;
      end else if(a>=4096) begin
        if(!x23_16_sink) $fatal(1,"missing expansion byte %h",a);
        if(kind==4) writes=writes+1;
        else begin
          if(x23_40_33_sink!==v[7:0]) $fatal(1,"read %h",a);
          reads=reads+1;
        end
      end
      if((kind<3 || a<4096) && x23_16_sink) $fatal(1,"wrong reply");
      if(kind!=3 && x23_40_33_sink!==0) $fatal(1,"driving data");
      if(kind>=3 && (x13_16_sink || x13_40_33_sink!==0)) $fatal(1,"driving ROM");
    end
    if(reads!=256 || writes!=257 || fetches!=12) $fatal(1,"unexpected trace");
    // Read the modified byte over both connectors at once, then disconnect.
    x23_13_n=0; x13_13_n=0; x23_14_n=1;
    {x23_32_17_n,x23_15_n}=~17'h0200a;
    {x13_29_17_n,x13_15_n}=~14'h200a;
    #1;
    if(x23_40_33_sink!==42 || x13_40_33_sink!==42) $fatal(1,"patched byte");
    enabled=0; #1;
    if({x23_16_sink,x13_16_sink,x23_40_33_sink,x13_40_33_sink}!==0)
      $fatal(1,"disabled adapter");
    $display("PASS one-page adapter: %0d writes, %0d reads, %0d code bytes",writes,reads,fetches);
  end
endmodule
