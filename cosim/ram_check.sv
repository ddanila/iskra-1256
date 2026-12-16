module ram_check;
    reg commit=0;
    reg [9:0] xy;
    reg [1:0] cs;
    reg [3:0] wr;
    reg [15:0] data,known,expected,mask,di;
    wire [15:0] dout_n;
    p1_ram dut(commit,cs,wr,xy,di,dout_n);
    integer file,i,j;
    initial begin
        file=$fopen("build/ram.txt","r");
        for (i=0;i<8192;i=i+1) begin
            if ($fscanf(file,"%h %h %h %h %h %h %h\n",xy,cs,wr,data,known,expected,mask)!=7)
                $fatal(1,"missing vector");
            for (j=0;j<16;j=j+1) di[j]=known[j] ? ~data[j] : 1'bx;
            #1; commit=1; #1; commit=0; #1;
            for (j=0;j<16;j=j+1)
                if (dout_n[j] !== (mask[j] ? ~expected[j] : wr[j/4] ? 1'bx : 1'bz))
                    $fatal(1,"RAM vector %0d lane %0d",i,j);
        end
        $fclose(file);
        $display("PASS %0d P1 accesses",i);
    end
endmodule
