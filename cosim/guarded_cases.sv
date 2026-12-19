// Independent diagnostic programs. Only ROM, reset and the device pins
// drive the CPU. Short addresses use the all-high mux fixture.
module guarded_cases;
    reg clk=0,clear=0,commit=0,ready=1,answer=1,irq=0;
    reg [7:0] rom[0:32767];
    reg [14:0] missing;
    wire [14:0] address;
    wire [7:0] data,rgm,device,command,out_byte;
    assign #1 data=rom[address];
    wire hold_cpu,hole,pending;
    wire [23:0] ev;
    machine_core #(.SUBTRACT(1),.FIELDS(1),.READ_W(1),.ARITHMETIC_C4(1),
                   .INDEXED_ROM(1),.PERIPHERAL(1),.GUARD_ROM(1),.WRITEBACK(1),
                   .LOCAL_BYTE(1),.RELEASED_HIGH(1),.EMPTY_EXPANSION(1),
                   .GROUP_K(1),.PIN15(6'h3f),.PIN13(4'hf)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(data),.pin14(4'hf),.address(address),.rgm(rgm),
        .ready(1'b1),.io_ready(ready),.io_answer(answer),.key_request(irq),
        .io_pending(pending),.io_device(device),.io_command(command),.io_output(out_byte),
        .edge_events(ev),.io_status(4'b0),.io_data(8'hb5),.io_mask(8'h0f),
        .rom_valid(address!=missing),.rom_hole(hole),.carry225(1'bx),
        .read_mode(2'd2),.hold_cpu(hold_cpu));

    integer tick,calls,i,j;
    task start;
        begin
            missing='1; clear=1; #3; clk=0; #3; clear=0; #3;
            tick=0; calls=0;
        end
    endtask
    task step;
        begin
            if (tick++>400 || dut.blocked) $fatal(1,"stuck at %h op %h",address,rgm);
            if (!hold_cpu) clk=~clk;
            #3; commit=1; #3; commit=0; #3;
            if (ev[12]) calls++;
        end
    endtask
    task retire(input [7:0] op);
        begin
            do step(); while (!(ev[23] && rgm==op));
        end
    endtask

    task arithmetic(input [7:0] op,a,b);
        reg indirect,store;
        reg [7:0] location,value,result;
        reg low,high;
        begin
            indirect=op[3] && |op[5:4];
            location=indirect ? 8'h41 : |op[5:4] ? 8+(op&7) : op&15;
            store=&op[7:6];
            rom[0]='h3f; rom[1]='h23; rom[2]='h41; rom[3]='hf0+(op&7);
            rom[4]='h23; rom[5]=b; rom[6]='h25; rom[7]=location;
            rom[8]='h23; rom[9]=a; rom[10]=op;
            rom[11]='h24; rom[12]=location;
            start();
            retire(op);
            if (calls!=3+indirect) $fatal(1,"op %h calls %d",op,calls);
            if (store) begin
                if (dut.acc!==8'hff) $fatal(1,"store failed to clear");
                retire('h24);
                result=op[4] ? {b[7:4],a[3:0]} : {a[3:0],b[3:0]};
            end else begin
                case (op[5:4])
                    1: value=b&15;
                    2: value=b>>4;
                    default: value=b;
                endcase
                result=op[7] ? a+value : a-value;
                low=op[7] ? (a&15)+(value&15)>=16 : (a&15)>=(value&15);
                high=op[7] ? a+value>=256 : a>=value;
                if ({dut.w1,dut.w2}!=={low,high})
                    $fatal(1,"op %h a %h operand %h flags %b/%b",op,a,value,{dut.w1,dut.w2},{low,high});
            end
            if (~dut.acc!==result) $fatal(1,"op %h result %h/%h",op,~dut.acc,result);
        end
    endtask

    task io_test;
        begin
            rom[0]='h23; rom[1]=5; rom[2]='h27; rom[3]='h29; rom[4]='h27; rom[5]='h28;
            for (i=0;i<2;i++) begin
                start(); answer=i; irq=i;
                do step(); while (!pending);
                if ({device,command,out_byte}!==24'h050005) $fatal(1,"device selection");
                step();
                if (!ev[22] || {dut.w1,dut.w2,dut.acc}!=={answer,1'b0,8'hff}) $fatal(1,"Ответ");
                retire('h27);
                if (~dut.acc!==(answer ? 8'h05 : 8'h00) || dut.io_input!==0) $fatal(1,"exchange");
                retire('h28);
                if ({dut.w1,dut.w2,dut.acc}!=={1'b1,irq,8'hff}) $fatal(1,"poll");
            end
            start(); ready=0;
            do step(); while (!pending);
            repeat(3) step();
            if (!pending || ev!==0) $fatal(1,"premature reply");
            start(); ready=1;
            if (pending || ev!==0) $fatal(1,"stale reply");
        end
    endtask

    task unknown_byte(input [7:0] op);
        begin
            rom[0]='h80; // read untouched RAM
            rom[1]=op;
            start();
            do step(); while (!dut.blocked);
            if (!hold_cpu || pending || rgm!==op || !$isunknown(dut.acc))
                $fatal(1,"unknown input accepted for %h",op);
        end
    endtask
    reg [7:0] ap,index;
    wire [7:0] sum_n;
    p3_data offset(6'h3d,2'b00,~ap,8'hxx,~index,1'b1,,,,sum_n,,,);
    task dispatch;
        reg [7:0] expected;
        begin
            for (i=0;i<65536;i++) begin
                {ap,index}=i; expected=ap+index+1; #1;
                if (~sum_n!==expected) $fatal(1,"index %h AP %h",index,ap);
            end
            rom[0]=2; rom[1]='hfc; rom['h2fc]='h23; rom['h2fd]='h51;
            rom['h2ff]='h3f; rom['h251]='ha5;
            for (i=0;i<2;i++) begin
                rom['h2fe]=i ? 'h30 : 'h26;
                start(); retire(rom['h2fe]);
                if ({dut.sp,dut.top,dut.usp}!=={4'h1,14'h0001,i[0]}) $fatal(1,"dispatch stack or bank");
                if (address!==(i ? 15'h3fa5 : 15'h02ff) || ~dut.acc!==(i ? 8'h00 : 8'ha5))
                    $fatal(1,"dispatch %h AP %h acc %h",rgm,address,~dut.acc);
                for (j=0;j<3+i;j++) begin
                    start();
                    case (j)
                        0: missing=0;
                        1: missing=1;
                        2: missing='h251;
                        3: missing='h2ff;
                    endcase
                    do step(); while (!hole);
                    repeat(2) step();
                    if (address!==missing || !hold_cpu || ev!==0) $fatal(1,"ROM guard %h",missing);
                end
            end
        end
    endtask
    initial begin
        #3;
        if ($test$plusargs("dispatch")) begin unknown_byte('h26); unknown_byte('h30); dispatch(); end
        else if ($test$plusargs("peripheral")) begin unknown_byte('h27); unknown_byte('h29); io_test(); end
        else begin
            rom[0]='h3f; rom[1]='h78;
            start(); do step(); while (!dut.blocked);
            if (calls!=1) $fatal(1,"unknown pointer consumed");
            for (i='h40;i<'hf0;i++)
                if (($test$plusargs("subtract") && (i<'h58 || (i>='h60 && i<'h68) || (i>='h70 && i<'h80))) ||
                    ($test$plusargs("fields") && (i>='h90 && i<'hb0 || i>='hd0))) begin
                    arithmetic(i,0,'ha5);
                    arithmetic(i,'h0f,'hf1);
                    arithmetic(i,'hff,'h19);
                    arithmetic(i,'h80,'h80);
                end
        end
        $display("PASS guarded diagnostic ROMs");
    end
endmodule
