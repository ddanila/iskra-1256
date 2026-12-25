module scan_check;
  reg clk=0,reset,album,enlarge;
  reg [9:0] cursor;
  wire [9:0] address;
  wire [3:0] scan;
  wire [2:0] column;
  wire visible,fetch,pixel,frame;
  wire [6:0] code=32+(address%96);
  scanout dut(clk,reset,album,enlarge,1'b1,cursor,code,address,scan,column,visible,fetch,pixel,frame);
  reg [23:0] expected;
  integer fd,i,f,cycles=0;
  initial begin
    fd=$fopen("build/scanout/dots.bin","rb");
    if(!fd) $fatal;
    for(i=0;i<2;i=i+1) begin
      album=i; enlarge=0; reset=1;
      #1 clk=1; #1 clk=0; reset=0;
      for(f=0;f<($test$plusargs("full") ? 4 : 2);f=f+1) begin
        cursor=f[1] ? 0 : f[0] ? 479 : 1023;
        // A mode request during a frame waits for the reference edge.
        do begin
          if($fread(expected,fd)!=3) $fatal(1,"truncated raster");
          #1;
          if({frame,pixel,fetch,visible,column,scan,address}!==expected[20:0])
            $fatal(1,"dot %d expected %h at line %d cell %d",cycles,expected,dut.line,address);
          if(dut.line==1) enlarge=!f[0];
          clk=1; #1 clk=0; cycles=cycles+1;
        end while(!expected[20]);
      end
    end
    if($fgetc(fd)!=-1) $fatal;
    $display("C and RTL matched %d dots",cycles);
    $finish;
  end
endmodule
