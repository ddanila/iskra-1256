`ifndef K_PINS
`define K_PINS 6'h3f
`endif
module k_check_integrated #(parameter PRESET=1, C4=0, parameter [5:0] PINS=`K_PINS);
    reg clk=0,clear=0,commit=0,key=0;
    reg [1:0] mode=0;
    reg [7:0] rom[0:32767];
    wire [14:0] address;
    wire [7:0] data,rgm;
    assign #1 data=rom[address];
    wire [18:0] events;
    wire hold_cpu,request;
    machine_core #(.GROUP_K(PRESET),.ARITHMETIC_C4(C4),.PIN15(PINS),
                   .LOCAL_BYTE(1),.RELEASED_HIGH(1)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(key),.x30_low(1'b0),
        .data(data),.pin14(4'hf),.address(address),.rgm(rgm),.events(events),
        .ready(1'b1),.carry225(1'bx),.read_mode(mode),.hold_cpu(hold_cpu),.request(request));

    integer fd,i,j,tick;
    string file;
    reg [14:0] ap;
    reg [7:0] op,acc,ao,rio,rso,m4,m1,m2,f;
    reg [18:0] actions;
    reg [1:0] period,phase,carry;
    reg [2:0] flags;
    reg sampled;
    reg [4:0] fn;
    wire [2:0] w={dut.w0,dut.w1,dut.w2};

    task start(input warm);
        begin
            key=0; #1; clear=1; #2; clk=0; #2; clear=0; #3;
            if (warm) begin key=1; #1; clear=1; #2; clear=0; #3; end
            tick=0;
        end
    endtask
    task step;
        begin
            if (!hold_cpu) clk=~clk;
            #3; commit=1; #3; commit=0; #3;
            tick++;
        end
    endtask
    task compare;
        begin
            if ($fscanf(fd,"%h %h %h %h %h %b %b %b %b %b %b",
                        ap,op,actions,period,phase,flags,sampled,acc,ao,rio,rso)!=11)
                $fatal(1,"missing vector at %d",tick);
            if ({address,rgm,events,dut.period,dut.phase,w,dut.sampled,dut.acc,dut.ao_n,dut.rio,dut.rso}
                !=={ap,op,actions,period,phase,flags,sampled,acc,ao,rio,rso})
                $fatal(1,"K %h input %h tick %d AP %h/%h phase %h/%h event %h/%h W %b/%b sample %b/%b ACC %b/%b AO %b/%b RIO %b/%b RSO %b/%b",
                       rgm,j[7:0],tick,address,ap,dut.phase,phase,events,actions,w,flags,dut.sampled,sampled,
                       dut.acc,acc,dut.ao_n,ao,dut.rio,rio,dut.rso,rso);
            if (events[18]) begin
                if ($fscanf(fd,"%b %b %b %b %h %b",m4,m1,m2,f,fn,carry)!=6 ||
                    {dut.sel,dut.p3_sel,dut.m3,dut.m4,dut.m1,dut.saved_m2,dut.saved_f,
                     dut.saved_mode,dut.saved_c4,dut.saved_c8} !==
                    {3'd4,2'd0,m4,m4,m1,m2,f,fn,carry})
                    $fatal(1,"K %h input %h AP %h tick %d M1 %b/%b F %b/%b carry %b/%b",rgm,
                           j[7:0],address,tick,dut.m1,m1,dut.saved_f,f,{dut.saved_c4,dut.saved_c8},carry);
            end
        end
    endtask

    task exclusions;
        begin
            for (i='h4f;i<='h70;i++) if (i<'h58 || (i>='h60 && i<'h68) || i=='h70) begin
                rom[0]=i;
                start(0);
                repeat(12) begin
                    step();
                    if (dut.group_k!==0 || events[18] || events[9] || dut.sampled)
                        $fatal(1,"non-K %h triggered K at tick %d",i,tick);
                end
            end
        end
    endtask
    task arithmetic;
        begin
            rom[0]='h21; rom[1]=0; rom[2]='h23;
            for (i='h58;i<='h6f;i++) if (i<'h60 || i>='h68) begin
                rom[4]=i;
                for (j=0;j<256;j++) if (PINS===6'h3f || j%128<=1 || j%128==15 ||
                                       j%128==16 || j%128>=126) begin
                    rom[3]=~j;
                    start(0);
                    repeat(48) step();
                    compare();
                    repeat(12) begin
                        step(); compare();
                        if (events[18] !== (tick==54) || events[9] !== (tick==55) ||
                            (tick<55 && dut.acc!==j[7:0]) || hold_cpu || events[11] ||
                            dut.group_k!==1 || dut.k_minus!==!i[2] ||
                            {dut.ao_n,dut.rio,dut.rso}!==24'hxxxxxx)
                            $fatal(1,"K %h A %h tick %d strobe or sign",rgm,j[7:0],tick);
                    end
                    if (address!==5 || !request) $fatal(1,"K boundary");
                end
            end
        end
    endtask
    initial begin
        if (!$value$plusargs("trace=%s",file)) $fatal(1,"trace required");
        fd=$fopen(file,"r");
        if (!fd) $fatal(1,"missing C vectors");
        exclusions();
        arithmetic();
        if ($fscanf(fd,"%h",ap)==1) $fatal(1,"extra vectors");
        $display("PASS integrated K preset %d C4 %d pins %b",PRESET,C4,PINS);
    end
endmodule
