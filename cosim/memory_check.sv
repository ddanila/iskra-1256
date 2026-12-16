module memory_check;
    reg clk=0,call=0,ready=0,wr,wide,upper;
    reg [10:0] addr;
    reg [15:0] bus,data,known,expected,mask;
    wire [15:0] response;
    wire pending,answered;
    p2_memory dut(clk,call,ready,addr,wr,wide,upper,bus,pending,answered,response);
    task tick;
        begin #1; clk=1; #1; clk=0; #1; end
    endtask
    integer file,i,j;
    initial begin
        file=$fopen("build/memory.txt","r");
        for (i=0;i<12288;i=i+1) begin
            if ($fscanf(file,"%h %h %h %h %h %h %h %h\n",addr,wr,wide,upper,
                        data,known,expected,mask)!=8) $fatal(1,"bad vector");
            for (j=0;j<16;j=j+1) bus[j]=known[j] ? data[j] : 1'bx;
            call=1; ready=0; tick; tick;
            if ({pending,answered}!==2'b10) $fatal(1,"wait");
            ready=1; tick; tick;
            if ({pending,answered}!==2'b11) $fatal(1,"answer");
            for (j=0;j<16;j=j+1)
                if (response[j] !== (mask[j] ? expected[j] : 1'bx))
                    $fatal(1,"vector %0d lane %0d",i,j);
            call=0; tick;
            if ({pending,answered}!==2'b00) $fatal(1,"release");
        end
        $fclose(file);
        $display("PASS %0d local memory transactions",i);
    end
endmodule
