// Feed the same synthetic ROM and external pins to the circuit. No C event
// or address drives the HDL. Keep the CPU clock still during bus service.
module memory_cpu_check;
    reg clk=0,clear=0,commit=0,service=0,call=0,ready=0;
    reg [7:0] rom[0:15],amp;
    reg upper,direct;
    wire [14:0] address;
    wire [7:0] rgm;
    wire [3:0] sp;
    wire usp,req;
    wire [18:0] events;
    wire [7:0] data;
    assign #1 data=rom[address+(direct ? 0 : 5)];
    machine dut(clk,clear,commit,1'b0,1'b0,data,4'hx,address,rgm,sp,usp,req,events);
    wire pending,answered;
    wire [15:0] response,stored;
    wire wr,m22;
    not p3_d8b(m22,dut.core.p3_sel[1]);
    not direction(wr,m22);
    always @(posedge dut.core.access_set or posedge service or posedge clear)
        if (clear || answered) call <= 0;
        else if (!pending) call <= dut.core.access_set;
    wire [14:0] amp_n;
    wire lane_n;
    p2_address control(dut.core.address_latch,dut.core.rso,amp_n,lane_n);
    wire [10:0] word_addr=direct ? {4'b0,~amp_n[6:0]} : ~{amp[2:0],dut.core.ao_n};
    p2_memory ram(service,call,ready,word_addr,wr,1'b0,direct ? ~lane_n : upper,
                  {8'hxx,~dut.core.rio},pending,answered,response);
    p2_registers ports(service,(answered && call && !wr) ? 2'd2 : pending ? 2'd0 : 2'd1,2'd0,dut.core.rio,~response,stored);
    integer fd,edges,expected;
    reg [10:0] addr;
    reg write,hi;
    reg [7:0] before_data,bmask,after_data,amask;
    function automatic [7:0] mask(input [7:0] v);
        for (int i=0;i<8;i=i+1) mask[i]=v[i]===1'b1 || v[i]===1'b0;
    endfunction
    task pulse;
        begin #2; service=1; #2; service=0; #2; end
    endtask
    initial begin
        fd=$fopen("build/cpu-memory.txt","r");
        rom[0]=8'h21; rom[1]=0; rom[2]=8'h23;
        rom[7]=8'h25; rom[9]=8'h21; rom[10]=0; rom[11]=8'h25; rom[13]=8'h24;
        for (integer i=0;i<1024;i=i+1) begin
            direct=i>=512;
            if ($fscanf(fd,"%h %h %h %h %d",rom[5],rom[6],rom[8],amp,upper)!=5) $fatal(1,"fixture");
            rom[3]=(i>>5)&15; rom[4]=i[0] ? 8'h37 : 8'h3f;
            rom[12]=rom[8]^8'h80; rom[14]=rom[8];
            clear=1; #2; clk=0; #2; clear=0; #2; edges=0;
            repeat (3) begin
                if ($fscanf(fd,"%d %h %d %d %h %h %h %h",expected,addr,write,hi,
                            before_data,bmask,after_data,amask)!=8) $fatal(1,"vector");
                do begin
                    clk=~clk; #2; commit=1; #3; commit=0; #2;
                    edges=edges+1;
                    if (edges>210) $fatal(1,"missing access");
                end while (!dut.core.access_set);
                ready=0; pulse(); edges=edges+1;
                pulse();
                if (dut.core.drive_mask!==16'h00ff || (direct && dut.core.rso!==~rom[3]) || !pending || answered || edges!=expected ||
                    {ram.lanes_bus.a,ram.lanes_bus.write,ram.lanes_bus.hi}!=={addr,write,hi} ||
                    mask(dut.core.rio)!==bmask || (dut.core.rio & bmask)!==before_data)
                    $fatal(1,"call %d edge %d/%d addr %h/%h",i,edges,expected,ram.lanes_bus.a,addr);
                ready=1; pulse();
                if (!answered) $fatal(1,"no answer");
                pulse();
                if (call || !answered) $fatal(1,"call withdrawal");
                pulse(); edges=edges+3;
                if (pending || answered || mask(stored[7:0])!==amask ||
                    (stored[7:0] & amask)!==after_data)
                    $fatal(1,"release %d %h/%h",i,stored[7:0],after_data);
            end
        end
        $display("PASS 512 explicit and 512 AO/RSO CPU store/overwrite/read sequences with delayed replies across both banks and lanes");
    end
endmodule
