module alu_check;
    reg [7:0] a,b;
    reg [5:0] mode;
    reg [9:0] expected;
    wire [9:0] actual;
    p3_alu dut(a,b,mode[3:0],mode[4],mode[5],actual[7:0],actual[8],actual[9]);
    integer file,i;
    initial begin
        file=$fopen("build/alu.txt","r");
        for (i=0;i<16384;i=i+1) begin
            if ($fscanf(file,"%h %h %h %h\n",a,b,mode,expected)!=4) $fatal(1,"missing vector");
            #1;
            if (actual!==expected) $fatal(1,"A=%h B=%h mode=%h got %h expected %h",a,b,mode,actual,expected);
        end
        $fclose(file);
        $display("PASS %0d P3 ALU vectors",i);
    end
endmodule
