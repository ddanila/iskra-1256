module bosgi_check;
  reg [4:0] expected [0:15359];
  reg [9:0] address, cursor;
  reg [3:0] scan;
  wire [4:0] dots;
  bosgi dut(address[6:0],scan,address,cursor,1'b1,dots);
  reg clk=0, load;
  wire pixel;
  bosgi_shift shift(clk,load,dots,pixel);
  integer w, y, x, line, index, checked, column;
  initial begin
    $readmemh("build/bosgi/vectors.hex", expected);
    index=0;
    checked=0;
    for (w=32; w<=64; w=w*2) begin
      cursor=w*w/4-1;
      for (y=0; y<w/4; y=y+1)
        for (line=0; line<12; line=line+1)
          for (x=0; x<w; x=x+1) begin
            address=y*w+x;
            scan=line;
            #1;
            // 19h is a museum placeholder outside the three ROM banks.
            if (address[6:0]!=7'h19) begin
              if (dots!==expected[index])
                $fatal(1,"width %d addr %h scan %d HDL %h C %h",w,address,scan,dots,expected[index]);
              load=1;
              clk=1; #1; clk=0; #1;
              load=0;
              for (column=4; column>=0; column=column-1) begin
                clk=1; #1; clk=0; #1;
                if (pixel!==expected[index][column])
                  $fatal(1,"serial pixel addr %h scan %d bit %d",address,scan,column);
              end
              checked=checked+1;
            end
            index=index+1;
          end
      for (x=0; x<w*w/4; x=x+1) begin
        scan=10;
        cursor=x;
        address=x;
        #1;
        if (dots!==31) $fatal(1,"cursor missing at %d",x);
        address=x^1;
        #1;
        if (dots!==0) $fatal(1,"cursor leaked at %d",x);
      end
    end
    $display("PASS %0d BOSGI raster bytes and 1280 cursor addresses",checked);
    $finish;
  end
endmodule
