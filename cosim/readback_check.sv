// Fixed synthetic setup, 21 00 yields FF and clears W0. Compare two
// hypothetical RIO consumers, followed by the real 21 01 and 2C controls.
module readback_check;
    reg [7:0] value,expect_m1,expect_m2,expect_f,expect_acc,expect_ap;
    reg add,expect_w1,clock_pin=0;
    reg [7:0] a=255;
    reg carry=0,arithmetic,tgr_n;
    wire [7:0] mux;
    p2_mux ports(value,8'ha5,arithmetic,tgr_n,mux);
    wire [7:0] m4,m1,m2,f,literal_m2,literal_f,acc;
    wire [1:0] sel;
    wire [3:0] s,ls;
    wire logic_mode,c4,c8,eq,lmode,lc4,lc8,leq,w1,w2,take,skip;
    bus_route route(9'h1df,8'hxx,8'hxx,8'hxx,8'hxx,~value,8'hxx,m4,m1,sel);
    p3_data read_path({4'hf,~add,1'b1},sel,m1,8'hxx,a,carry,m2,s,logic_mode,f,c4,c8,eq);
    p3_data literal(6'b001111,2'b00,8'hfe,8'hxx,f,1'b0,literal_m2,ls,lmode,literal_f,lc4,lc8,leq);
    p3_write writeback(clock_pin,1'b1,1'b1,1'b1,literal_f,lc8,acc,w1,w2);
    p4_condition branch(16'hefff,w1,w2,take,skip);
    integer fd,taken=0;
    initial begin
        fd=$fopen("build/readback.txt","r");
        for (integer i=0;i<512;i=i+1) begin
            if ($fscanf(fd,"%h %d %h %h %h %h %d %h",value,add,expect_m1,expect_m2,
                        expect_f,expect_acc,expect_w1,expect_ap)!=8 ||
                {value,add}!==i[8:0]) $fatal(1,"bad readback vector");
            #2; clock_pin=1; #2; clock_pin=0;
            if ({m1,m2,f,acc,w1,(take ? 8'hfd : 8'h0f)}!==
                {expect_m1,expect_m2,expect_f,expect_acc,expect_w1,expect_ap})
                $fatal(1,"readback %h add=%b F=%h acc=%h W1=%b",value,add,f,acc,w1);
            if (take) taken=taken+1;
        end
        $display("PASS 512 hypothetical read pulses through OR and W1, %0d transfers",taken);
        for (integer i=0;i<262144;i=i+1) begin
            {a,value,carry,add}=i[17:0];
            value=~value;
            if ($fscanf(fd,"%h %d",expect_f,expect_w1)!=2) $fatal(1,"ALU vector");
            #2; clock_pin=1; #2; clock_pin=0;
            if ({f,w1}!=={expect_f,expect_w1}) $fatal(1,"consumer %h",i);
        end
        for (integer i=0;i<1024;i=i+1) begin
            {value,arithmetic,tgr_n}=i[9:0];
            if ($fscanf(fd,"%h",expect_f)!=1) $fatal(1,"address vector");
            #2;
            if (mux!==expect_f) $fatal(1,"address mux %h",i);
        end
        $display("PASS 262144 candidate read combinations and 1024 address port selections");
    end
endmodule
