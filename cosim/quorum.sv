// Component observations only. The bench supplies clock phases, memory
// fixtures and selected ports. No expected data enters the simulation.
module quorum;
    integer fd,kind;
    reg [1023:0] path;
    reg [7:0] op,arg,acc,z,c,cn,page,pc,prior,ptr,kib,ver,oldlo,oldhi;
    reg clk=0;
    task tick;
        begin #1; clk=1; #1; clk=0; #1; end
    endtask
    wire [3:0] st;
    wire [79:0] dec;
    p6_strobes strobes(op,st);
    control ctrl(op,st,dec);
    wire [15:0] d1=dec[79:64], sel=dec[47:32];
    wire [5:0] pins={1'b0,~sel[1],~sel[2],~sel[0],~d1[3],1'b1};
    wire [7:0] f;
    wire c4,c8,eq,w1,w2,take,skip;
    p3_data literal(pins,2'b00,~arg,8'h00,~acc,cn[0],,,,f,c4,c8,eq);
    p3_flags capture(clk,1'b0,|d1[2:0],eq,c4,c8,2'b11,2'b11,w1,w2);
    p4_condition branch(~d1,z[0],c[0],take,skip);
    reg [63:0] logic_row;
    reg [7:0] saved_cn;
    reg [9:0] observed;
    task logic_case;
        begin
            {op,arg,page,pc,acc,z,c,cn}=logic_row;
            saved_cn=cn;
            cn=0; tick();
            if (op<35) begin
                observed={~f,w1,w2};
                cn=saved_cn; #1;
                $display("%h",{observed[9:2],7'b0,observed[1],7'b0,observed[0],~f,7'b0,c4,7'b0,c8});
            end else $display("%h",{40'b0,7'b0,take});
        end
    endtask

    reg [247:0] decimal_row;
    reg [191:0] bank;
    reg clear=0,start=0,pending=0,answer=0;
    wire busy,call,write,low,high,flag,finish,invalid,service;
    wire [4:0] address;
    wire [7:0] result;
    wire [7:0] response=bank[191-8*address-:8];
    // Present all service strobes. Only the matching phase accepts one.
    decimal_transfer #(.TIMED(1)) transfer(clk,clear,start,dec[53],acc,
        pending,answer,response,busy,call,write,low,high,flag,finish,invalid,address,
        result,16'h3510,service,,2'b00);
    integer cycles,stores;
    reg last_lo,last_hi,done,request;
    task decimal_case;
        begin
            {ver,op,acc,pc,page,z,c,bank}=decimal_row;
            clear=1; pending=0; answer=0; tick();
            clear=0; start=1; tick(); start=0;
            last_lo=1'bx; last_hi=1'bx; done=0; stores=0;
            for(cycles=0;busy===1 && cycles<160;cycles=cycles+1) begin
                #1;
                if(invalid!==0) $fatal(1,"invalid decimal response");
                if(low) last_lo=flag;
                if(high) last_hi=flag;
                if(answer && write) begin
                    if(address!==stores[4:0]) $fatal(1,"store order");
                    bank[191-8*address-:8]=result;
                    stores=stores+1;
                    done=finish;
                end
                request=call;
                tick();
                if(answer) begin pending=0; answer=0; end
                else if(pending) answer=1;
                else if(request) pending=1;
            end
            if(busy!==0 || done!==1 || stores!=8-acc[2:0]) $fatal(1,"decimal completion");
            $display("%h",{7'b0,last_lo,7'b0,last_hi,bank[191:128]});
        end
    endtask

    // Selected-port experiment, base 4 KiB only. Use real packed RAM
    // transactions to initialize, read and read back a written byte.
    reg [103:0] memory_row;
    wire k=op[7:3]==11 || op[7:3]==13;
    wire kstore=op[7:3]==11;
    wire sub=k ? !op[2] : op[7:6]==1;
    wire store=op==37 || op[7:6]==3 || kstore;
    wire indirect=op>=64 && !k && op[5:4]!=0 && op[3];
    wire [1:0] field=op<64 || k || op[5:4]==3 ? 0 : op[5:4];
    wire [7:0] ao=k ? oldlo : op<64 ? arg : indirect ? ptr :
                  op[5:4]==0 ? {4'h2,op[3:0]} : {5'b00011,op[2:0]};
    wire [7:0] port_n;
    wire [15:0] cells;
    wire [14:0] amp_n;
    wire upper_n;
    p2_mux mux(~ao,~oldlo,1'b0,1'b0,port_n);
    p2_cells ports(clk,1'b0,2'd2,op==63 ? 2'd1 : 2'd2,~acc,
                   {indirect ? ~page : 8'hff,port_n},cells);
    p2_address addr(cells[7:0],cells[15:8],amp_n,upper_n);
    wire [15:0] target=~{amp_n,upper_n};
    reg req=0,wr=0;
    reg [7:0] datum;
    reg [1:0] lane;
    wire ack;
    wire [15:0] resp;
    p2_transaction ram(clk,1'b0,req,1'b1,target[11:1],wr,1'b0,target[0],
                       {8'b0,datum},lane,,ack,resp);
    wire [7:0] selected=field==1 ? {4'b0,resp[3:0]} :
                        field==2 ? {4'b0,resp[7:4]} : resp[7:0];
    wire [7:0] operand=k ? {6'b0,op[1:0]}+8'd1 : op==35 ? arg : selected;
    wire [7:0] sum_n;
    wire half,full,bz,bc,zero;
    p3_data alu(sub ? 6'h3e : 6'h3d,2'b00,~operand,8'b0,~acc,sub,,,,sum_n,half,full,zero);
    p3_flags flags(clk,1'b1,1'b0,zero,half,full,2'b11,2'b11,bz,bc);
    reg [7:0] mask;
    task transaction(input writing,input [1:0] part,input [7:0] value);
        begin
            req=1; wr=writing; lane=part; datum=value; tick();
            if(writing) mask=ram.hi ? {{4{~ram.wr_n[2]}},{4{~ram.wr_n[3]}}} :
                                      {{4{~ram.wr_n[0]}},{4{~ram.wr_n[1]}}};
            tick();
            if(ack!==1) $fatal(1,"no response");
            req=0; tick();
        end
    endtask
    task memory_case;
        begin
            {ver,op,arg,pc,acc,z,c,page,oldlo,oldhi,ptr,prior,kib}=memory_row;
            mask=0; tick();
            if(op!=35 && op!=63 && op[7:3]!=13 && target<4096) begin
                transaction(1,0,prior);
                if(store) transaction(1,field,kstore ? ~sum_n : field==2 ? acc<<4 : acc);
                transaction(0,0,0);
            end
            tick();
            $display("%h",{target,~sum_n,7'b0,bz,7'b0,bc,mask,resp[7:0]});
        end
    endtask
    initial begin
        if(!$value$plusargs("file=%s",path) || !$value$plusargs("kind=%d",kind)) $fatal;
        fd=$fopen(path,"rb");
        if(!fd) $fatal;
        case(kind)
            8: while($fread(logic_row,fd)==8) logic_case();
            13: while($fread(memory_row,fd)==13) memory_case();
            31: while($fread(decimal_row,fd)==31) decimal_case();
            default: $fatal;
        endcase
        $fclose(fd);
    end
endmodule
