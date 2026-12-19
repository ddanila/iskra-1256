module stack_check;
    reg clk=0,clear=0,commit=0,key;
    reg [7:0] rom[0:32767];
    wire [14:0] address;
    wire [7:0] data,rgm;
    wire [3:0] sp;
    wire [18:0] events;
    wire usp,request;
    integer fd,images,bank,depth,j,unwind,tick,frame,n;
    assign #1 data=rom[address];
    machine dut(clk,clear,commit,key,bank[0],data,4'hx,address,rgm,sp,usp,request,events);
    reg [14:0] ap;
    reg [1:0] period,phase;
    reg [3:0] slot;
    reg high;
    reg [5:0] page;
    reg [15:0] written;
    reg [18:0] actions;
    reg [13:0] saved;

    task compare;
        begin
            if ($fscanf(fd,"%h %h %h %h %h %h %h %h",ap,period,phase,slot,high,page,written,actions)!=8)
                $fatal(1,"missing stack snapshot");
            if ({address,dut.core.period,dut.core.phase,sp,usp,~dut.core.seq.page_n,
                 dut.core.written,events}!=={ap,period,phase,slot,high,page,written,actions})
                $fatal(1,"depth %d tick %d op %h phase %h AP %h/%h SP %h/%h events %h/%h",
                       depth,tick,rgm,phase,address,ap,sp,slot,events,actions);
            for (n=0;n<16;n++) begin
                if ($fscanf(fd,"%h",saved)!=1) $fatal(1,"missing slot");
                if (written[n] && {dut.core.seq.d18_19[n],dut.core.seq.d20_21[n]}!==saved)
                    $fatal(1,"depth %d tick %d AP %h slot %d expected %h got %h",depth,tick,address,n,
                           saved,{dut.core.seq.d18_19[n],dut.core.seq.d20_21[n]});
            end
        end
    endtask
    task reset(input warm);
        begin
            key=warm; #1; clear=1; #2; clk=0; #2; clear=0; #3;
            tick=0;
            compare();
            if ({sp,dut.core.written}!==0) $fatal(1,"Reset retained valid slots");
        end
    endtask
    task step;
        begin
            if (dut.core.missing_stack) $fatal(1,"early unwritten slot at %h",address);
            clk=~clk; #2; commit=1; #3; commit=0; #2;
            tick++;
            compare();
        end
    endtask

    // Each call saves its operand address. Return increments the low byte.
    function automatic [13:0] entry(input integer level);
        entry=level==0 ? 0 : (level+1)*256+4+7*(level-1);
    endfunction
    initial begin
        images=$fopen("build/nested/stack.bin","rb");
        fd=$fopen("build/nested/stack.txt","r");
        for (j=0;j<5;j++) begin
            depth=j<2 ? j+1 : j+13;
            if ($fread(rom,images)!=32768) $fatal(1,"missing ROM");
            for (bank=0;bank<2;bank++) for (unwind=0;unwind<2;unwind++) begin
                reset(0);
                for (frame=1;frame<=depth;frame++) begin
                    repeat(24) step();
                    if (sp!==frame[3:0] || dut.core.top!==entry(frame-1)+1 ||
                        address!=={bank[0],entry(frame)} || !dut.core.written[sp])
                        $fatal(1,"call %d AP %h slot %h saved %h",frame,address,sp,dut.core.top);
                end
                // After a wrap only the newest sixteen frames survive.
                if (unwind) for (frame=depth;frame>0 && frame>depth-16;frame--) begin
                    repeat(12) step();
                    if (sp!==((frame-1)&15) || address!=={bank[0],entry(frame-1)}+2)
                        $fatal(1,"return %d AP %h slot %h",frame,address,sp);
                end
                reset(1);
                repeat(5) step();
                if (dut.core.missing_stack!==1) $fatal(1,"accepted unwritten return");
            end
        end
        if ($fscanf(fd,"%h",saved)==1) $fatal(1,"extra snapshots");
        $display("PASS П6 stack slots, page returns, pointer wrap, overwrite and warm Reset");
    end
endmodule
