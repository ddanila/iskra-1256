// Feed a recorded block through the serial projection before RECALL.
module media_check;
    reg clk=0,reset=1;
    reg [7:0] data;
    reg [3:0] slot;
    reg odd,lsb;
    wire [1:0] pins;
    wire [7:0] value;
    wire valid,fault;
    crb_tx tx(data,slot,odd,lsb,1'b1,1'b1,1'b1,1'b0,pins);
    crb_rx rx(clk,reset,1'b1,lsb,odd,pins,value,valid,fault);
    integer i,f,out,byte_in,count;
    string path,dest;
    task pulse;
        begin #1; clk=1; #1; clk=0; end
    endtask
    initial begin
        if(!$value$plusargs("source=%s",path) || !$value$plusargs("dest=%s",dest))
            $fatal(1,"block paths");
        out=$fopen(dest,"wb");
        if(!out) $fatal(1,"no playback file");
        for(i=0;i<4;i=i+1) begin
            {lsb,odd}=i[1:0];
            reset=1; pulse(); reset=0;
            f=$fopen(path,"rb");
            if(!f) $fatal(1,"no recording");
            count=0; byte_in=$fgetc(f);
            while(byte_in!=-1) begin
                data=byte_in[7:0];
                for(slot=0;slot<10;slot=slot+1) begin
                    pulse();
                    if(fault!==0 || valid!==(slot==9)) $fatal(1,"framing %d",count);
                end
                if(value!==data) $fatal(1,"serial data %d",count);
                if(!i) $fwrite(out,"%c",value);
                count++; byte_in=$fgetc(f);
            end
            if(!count) $fatal(1,"empty recording");
            $fclose(f);
        end
        $fclose(out);
        $display("PASS serial record playback %0d bytes",count);
    end
endmodule
