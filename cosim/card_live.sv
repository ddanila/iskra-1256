// Device 8 with a cassette of whole zones, as long as that of changer.c. Commands are carried
// out at once, and the tape winds at once.
module zone_drive #(parameter SIZE=1048576)(input commit,clear,complete,input [7:0] command,out_byte,
                  output reg [3:0] status,output reg [7:0] data,output [7:0] mask);
    reg [7:0] zones[0:SIZE-1];
    integer length=0,position=0,offset=0;
    reg reading=0,writing=0;
    reg [7:0] state=0;
    wire motion=out_byte==0 || out_byte==8 || out_byte==4 || out_byte==12 || out_byte==14 || out_byte==15;
    assign mask=(command==13 || command==15) && status==2 ? 255 : 0;
    always @* begin
        status=0; data=0;
        case(command)
            0,1: status=2;
            4: status=reading && offset==256 ? 1 : 2;
            8: status=position<SIZE ? 2 : 0;
            9: status=writing ? 2 : 0;
            11: status=motion ? 2 : 0;
            12: status=position<length ? 2 : 0;
            13: if(reading) begin status=offset<256 ? 2 : 1; data=zones[position+offset]; end
            15: begin status=2; data=state!=0 ? state : 1; end
            default: ;
        endcase
    end
    always @(posedge commit) if(complete && !clear && status!=0) case(command)
        1: begin reading<=0; writing<=0; state<=1; end
        8,9: begin
            zones[position+(command==8 ? 0 : offset)]<=out_byte;
            reading<=0; writing<=1; state<=1;
            offset<=command==8 ? 1 : offset+1;
            if(command==9 && offset==255) begin
                writing<=0; offset<=0;
                position<=position+256;
                if(length<position+256) length<=position+256;
            end
        end
        11: begin
            state<=out_byte==4 ? 9 : 1;
            if(out_byte!=4 && out_byte!=12) begin reading<=0; writing<=0; end
            if(out_byte==15) begin position<=0; offset<=0; end
            else if(out_byte==14) begin position<=length; offset<=0; end
        end
        12: begin
            offset<=0; reading<=1; writing<=0;
        end
        13: if(status==1) state<=9; else begin
            offset<=offset+1; state<=1;
            if(offset==255) position<=position+256;
        end
        default: ;
    endcase
endmodule

// One UnHarvard machine that loads, compiles and records with one cassette.
// The RTL processor runs from power-on until a jump leads to itself or to the beginning
// of the monitor, which starts the next program as if power had just come on. The wrapper
// fills RAM, presses a key when the machine awaits one, and writes out RAM and the
// cassette.
module card_live #(parameter BOARDS=2);
    reg clk=0,clear=0,commit=0,sample=0;
    wire [14:0] pc;
    wire [7:0] dev,cmd,out_byte,rgm;
    wire hold_cpu,io_pending,armed,key_request,key_ready,answered;
    wire [23:0] ev;
    reg [7:0] boot[0:8191],code[0:8191],ram[0:4096*BOARDS-1];
    wire [12:0] index;
    wire [7:0] value;
    wire store,firmware,readback,selected;
    reg call_n=1,contact=0,down=0;
    reg [6:0] sw;
    p7_slot slot(sample,clear,call_n,~pc,index,value,store,firmware,readback,selected);
    wire terminal;
    wire [7:0] reply,mask,terminal_reply,terminal_mask;
    wire [3:0] status,terminal_status;
    wire [4:0] dots;
    wire [6:0] glyph;
    boot_devices devices(.commit(commit),.clear(clear),.contact(contact),.sw(sw),.down(down),
        .pending(io_pending),.ready(1'b1),.absent(1'b0),.device(dev),.command(cmd),.out_byte(out_byte),
        .answered(terminal),.status(terminal_status),.data(terminal_reply),.mask(terminal_mask),.armed(armed),.request(key_request),
        .key_ready(key_ready),.read_index(10'b0),.scan(4'b0),.dot_clk(1'b0),.load(1'b0),.dots(dots),.glyph(glyph));
    wire drive=dev[6:0]==8;
    wire [3:0] zone_status;
    wire [7:0] zone_reply,zone_mask;
    zone_drive tape(commit,clear,io_pending && drive,cmd,out_byte,zone_status,zone_reply,zone_mask);
    assign answered=drive || terminal;
    assign status=drive ? zone_status : terminal_status;
    assign reply=drive ? zone_reply : terminal_reply;
    assign mask=drive ? zone_mask : terminal_mask;
    reg [7:0] response;
    wire [7:0] data;
    assign #1 data=pc[13:7]==7'h0f ? response : pc[13] ? code[pc[12:0]] : boot[pc[12:0]];
    machine_core #(.SUBTRACT(1),.FIELDS(1),.READ_W(1),.ARITHMETIC_C4(1),.DECIMAL(1),
        .INDEXED_ROM(1),.PERIPHERAL(1),.WRITEBACK(1),.LOCAL_BYTE(1),.RELEASED_HIGH(1),
        .EMPTY_EXPANSION(1),.GROUP_K(1),.PIN15(6'h3f),.PIN13(4'hd),.BOARDS(BOARDS)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(data),.pin14(4'he),.address(pc),.rgm(rgm),.ready(1'b1),
        .io_ready(1'b1),.io_answer(answered),.key_request(key_request),
        .io_pending(io_pending),.io_device(dev),.io_command(cmd),.io_output(out_byte),
        .edge_events(ev),.io_status(status),.io_data(reply),.io_mask(mask),
        .rom_valid(1'b1),.carry225(1'bx),.read_mode(2'd2),.hold_cpu(hold_cpu));

    // The address lines of the RAM chips are crossed, and so are the bits.
    function [10:0] place(input [11:0] a);
        place={a[11:9],a[6],a[7],a[8],a[5:1]};
    endfunction
    reg power=0,dump=0;
    integer i,j;
    always @(posedge power) for(i=0;i<4096;i=i+1) for(j=0;j<8;j=j+1)
        dut.ram.array.words[place(i[11:0])][8*(i%2)+7-j]=ram[i][j];
    always @(posedge dump) for(i=0;i<4096;i=i+1) for(j=0;j<8;j=j+1)
        ram[i][j]=dut.ram.array.words[place(i[11:0])][8*(i%2)+7-j];
    for(genvar n=1;n<BOARDS;n++) begin: more
        integer a,b;
        always @(posedge power) for(a=0;a<4096;a=a+1) for(b=0;b<8;b=b+1)
            dut.more[n].fitted.ram.array.words[place(a[11:0])][8*(a%2)+7-b]=ram[4096*n+a][b];
        always @(posedge dump) for(a=0;a<4096;a=a+1) for(b=0;b<8;b=b+1)
            ram[4096*n+a][b]=dut.more[n].fitted.ram.array.words[place(a[11:0])][8*(a%2)+7-b];
    end
    task touch(input [6:0] number,input closed);
        begin sw=number; down=closed; #1; contact=1; #1; contact=0; #1; end
    endtask
    string stage,monitor;
    integer key,retired=0,fd;
    // A key that is given is pressed once. Any other question ends the run, as a jump to
    // itself does.
    reg pressed=0,asked=0;
    longint limit,steps=0;
    reg [14:0] last=0;
    initial begin
        if(!$value$plusargs("stage=%s",stage)) stage="build/card/0";
        if(!$value$plusargs("key=%d",key)) pressed=1;
        if(!$value$plusargs("position=%d",tape.position)) tape.position=0;
        if(!$value$plusargs("limit=%d",limit)) limit=100000000;
        if(!$value$plusargs("monitor=%s",monitor)) monitor="build/card/monitor.hex";
        $readmemh(monitor,boot);
        fd=$fopen({stage,".ram"},"rb");
        if($fread(ram,fd)!=4096*BOARDS) $fatal(1,"no RAM");
        $fclose(fd);
        fd=$fopen({stage,".tap"},"rb");
        if(fd==0) $fatal(1,"no cassette");
        tape.length=$fread(tape.zones,fd);
        $fclose(fd);
        #2; clear=1; #3; clear=0; #3;
        power=1; #1;
        while(!dump) begin
            if(steps==limit) $fatal(1,"no end at %h after %0d instructions",pc,retired);
            if(!hold_cpu) begin
                // One connector request at the t3/t1 boundary, as in slot_live.
                if(!clk && !dut.q1 && !dut.q2 && dut.phase==0) begin
                    call_n=!dut.request; #1;
                    response=readback ? code[index] : 0;
                    if(store) code[index]=value;
                    sample=1; #1; sample=0; #1; call_n=1;
                end
                clk=~clk;
            end
            #3;
            if(dut.rom_access && (pc[14] || firmware || ^data===1'bx))
                $fatal(1,"unavailable fetch %h from %h",pc,last);
            if(dut.gate) last=pc;
            if(io_pending && dev==5 && cmd==9) $display("SHOW %02h",out_byte);
            if(armed && io_pending && dev==1 && cmd==4 && pressed) asked=1;
            else if(armed && io_pending && dev==1 && cmd==4) begin
                pressed=1;
                // Codes from 128 up need the shift key.
                if(key>127) touch(109,1);
                touch(key[6:0]+7'd1,1);
                touch(key[6:0]+7'd1,0);
                if(key>127) touch(109,0);
            end
            if(!asked) begin commit=1; #2; commit=0; #3; end
            if(asked || ev[23]) begin
                if(!asked) retired=retired+1;
                if(asked || pc==last || pc==0) begin
                    dump=1; #1;
                    fd=$fopen({stage,".after.ram"},"wb");
                    for(i=0;i<4096*BOARDS;i=i+1) $fwrite(fd,"%c",ram[i]);
                    $fclose(fd);
                    fd=$fopen({stage,".after.tap"},"wb");
                    for(i=0;i<tape.length;i=i+1) $fwrite(fd,"%c",tape.zones[i]);
                    $fclose(fd);
                    $display("STOP %0d %0d",retired,tape.position);
                end
            end
            steps=steps+1;
        end
        $finish;
    end
endmodule
