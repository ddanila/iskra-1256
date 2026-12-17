module crb_check;
    reg clk=0, reset=1, odd,lsb,protect=0;
    reg [7:0] data;
    reg [3:0] slot;
    wire [1:0] pins;
    wire [7:0] value;
    wire valid,fault;
    reg [1:0] input_n;
    crb_tx tx(data,slot,odd,lsb,1'b1,1'b1,1'b1,protect,pins);
    crb_rx rx(clk,reset,1'b1,lsb,odd,input_n,value,valid,fault);
    reg [1:0] raw_n=3;
    wire [1:0] sampled;
    wire strobe,done,bad;
    wire [7:0] decoded;
    crb_align sync(clk,reset,1'b1,raw_n,sampled,strobe);
    crb_rx serial(clk,reset,strobe,lsb,odd,sampled,decoded,done,bad);
    integer i,j,k,f,cell_byte,t,seen,delay1,delay2;
    reg [1:0] marks;
    task tick;
      begin #1; clk=1; #1; clk=0; end
    endtask
    initial begin
        f=$fopen("build/cassette/cells.bin","rb");
        if(!f) $fatal(1,"No vectors");
        tick;
        reset=0;
        for(i=0;i<4;i=i+1) begin
            {lsb,odd}=i;
            for(j=0;j<256;j=j+1) begin
                data=j;
                for(k=0;k<10;k=k+1) begin
                    slot=k;
                    cell_byte=$fgetc(f);
                    #1;
                    if(cell_byte<1 || cell_byte>3 || pins!==~cell_byte[1:0]) $fatal(1,"TX %d %d",j,k);
                    input_n=~cell_byte[1:0];
                    tick;
                    if(fault!==0 || valid!==(k==9)) $fatal(1,"RX sync %d %d",j,k);
                end
                if(value!==data) $fatal(1,"RX byte");
            end
        end
        if($fgetc(f)!=-1) $fatal(1,"Trailing data");
        protect=1; #1;
        if(pins!==3) $fatal(1,"Protection");
        input_n=0; tick;
        input_n=3; tick;
        if(!fault || valid) $fatal(1,"Dropout");
        input_n=0; tick;
        input_n=1; repeat(9) tick;
        if(!fault || valid) $fatal(1,"Parity");
        // Recreate the low-going pulses in 3.21.2, both skew directions.
        // Vary pulse width at the documented limits. 2 kHz is P12 net 26.
        protect=0; odd=0; lsb=0;
        for(j=0;j<2;j=j+1) begin
            reset=1; tick; reset=0;
            data=8'h9d; seen=0;
            delay1=j ? 0 : 120; delay2=120-delay1;
            for(k=0;k<10;k=k+1) begin
                slot=k; #1;
                marks=~pins;
                for(t=0;t<500;t=t+1) begin
                    raw_n[0]=!(marks[0] && t>=delay1 && t<delay1+180);
                    raw_n[1]=!(marks[1] && t>=delay2 && t<delay2+240);
                    tick;
                    if(strobe && sampled!==pins) $fatal(1,"Separator skew");
                    if(bad) $fatal(1,"Lost framing");
                    if(done) begin
                        if(decoded!==data) $fatal(1,"Recovered bits");
                        seen=seen+1;
                    end
                end
            end
            if(seen!=1) $fatal(1,"Expected one byte");
        end
        $display("PASS CRB 1024 serial words, 10240 active-low cells, protection, dropout and parity");
    end
endmodule
