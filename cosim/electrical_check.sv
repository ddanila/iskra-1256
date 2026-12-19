module electrical_check;
    reg clk=0,clear=0,commit=0,key=0;
    reg [3:0] pin14;
    reg [7:0] rom[0:15];
    wire [14:0] address;
    wire [7:0] data,rgm;
    wire [3:0] sp;
    wire usp,req;
    wire [18:0] events;
    assign #1 data=rom[address];
    machine dut(clk,clear,commit,key,1'b0,data,pin14,address,rgm,sp,usp,req,events);
    reg released_high;
    reg [15:0] expected,known;
    wire [15:0] pins;
    p2_board bus(dut.core.port_n,dut.core.drive_mask,dut.core.access_set,released_high,pins);
    reg [3:0] testbits;
    wire [15:0] line_value;
    p2_pins probe({16{testbits[1] ? 1'bx : testbits[0]}},{16{testbits[1:0]!=3}},
                  {16{testbits[2]}},{16{testbits[3]}},line_value);
    wire m22_n,write;
    not d8b(m22_n,dut.core.p3_sel[1]);
    not d21(write,m22_n);
    // Local byte hypothesis. Only the RIO data port is selected.
    wire eligible=dut.core.access_set && (^pins!==1'bx) && (&pins[15:12]);
    reg allowed,wr,byte_mode;
    integer fd;
    task cold;
        begin key=0; #1; clear=1; #2; clk=0; #2; clear=0; #2; end
    endtask
    task step;
        begin clk=~clk; #2; commit=1; #3; commit=0; #2; end
    endtask
    initial begin
        fd=$fopen("build/electrical.txt","r");
        for (integer i=0;i<16;i=i+1) begin
            testbits=i; #2;
            if ($fscanf(fd,"%d %d",expected,known)!=2 ||
                known[0]!==(!$isunknown(line_value[0])) ||
                (line_value[0]&known[0])!==expected[0]) $fatal(1,"electrical case %d",i);
        end
        for (integer i=0;i<256;i=i+1) begin
            rom[0]={5'b11110,i[2:0]};
            pin14=i[6:3];
            released_high=i[7];
            cold();
            repeat (10) step();
            if ($fscanf(fd,"%h %h %d %d %d",expected,known,allowed,wr,byte_mode)!=5 ||
                !dut.core.access_set || !byte_mode || eligible!==allowed || wr!==write ||
                (pins & known)!==expected) $fatal(1,"short address %d %h/%h",i,pins,expected);
            for (integer n=0;n<16;n=n+1)
                if ((!$isunknown(pins[n]))!==known[n]) $fatal(1,"mask %d bit %d",i,n);
        end
        rom[0]=8'h21; rom[1]=0; rom[2]=8'h23; rom[4]=8'h3f; rom[5]=8'h25; rom[6]=8'h45;
        for (integer i=0;i<16;i=i+1) begin
            rom[3]=i;
            cold();
            if ({dut.core.rso,dut.core.rio}!==16'hxxxx) $fatal(1,"power retention");
            repeat (82) step();
            if (!dut.core.access_set || !write) $fatal(1,"missing store");
            key=1; #1; clear=1; #2; clk=0; #2; clear=0; #2;
            if ($fscanf(fd,"%h %h",expected,known)!=2 ||
                {dut.core.rio,dut.core.rso,address}!=={expected[7:0],known[7:0],15'h100})
                $fatal(1,"Reset %d",i);
        end
        $display("PASS strong/weak resolution, 256 short memory control cases and 16 warm Resets");
    end
endmodule
