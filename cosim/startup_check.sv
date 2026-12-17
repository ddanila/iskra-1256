// Instruction-boundary reference for the cold-start memory loops. Fetch and
// branch locally. No C event, address, data or condition drives this circuit.
module startup_check;
    reg [7:0] rom[0:32767];
    reg [13:0] pc=0,ref_pc;
    reg [7:0] op,acc,rso,ao,operand;
    reg w2,wr,call=0,clock=0;
    wire [15:0] response;
    wire pending,answered;
    reg [15:0] address;
    p2_memory memory(clock,call,1'b1,address[11:1],wr,1'b0,address[0],
                     {8'hxx,~acc},pending,answered,response);
    wire [7:0] k,short_addr;
    wire manual_bias=$test$plusargs("manual");
    mux1 pins(op[2:0],8'hff,k,);
    mux1 addr_pins(op[2:0],manual_bias ? 8'hef : 8'hff,,short_addr);
    reg [5:0] controls;
    reg cin;
    wire [7:0] f;
    wire carry;
    p3_data alu(controls,2'b0,operand,8'bx,acc,cin,,,,f,,carry,);
    integer fd,count=0,checks=0;
    reg [7:0] ref_op,ref_acc,ref_byte;
    reg [15:0] ref_addr;
    integer ref_w2,kind;

    task automatic compare_event(input integer actual,input [15:0] addr,input [7:0] value);
        begin
            if ($fscanf(fd,"%d %h %h\n",kind,ref_addr,ref_byte)!=3 ||
                kind!=actual || ref_addr!==addr || ref_byte!==value)
                $fatal(1,"transaction %d pc %h event %d address %h value %h expected %d %h %h",checks,pc,actual,addr,value,kind,ref_addr,ref_byte);
            checks=checks+1;
        end
    endtask
    task pulse;
        begin #2; clock=1; #2; clock=0; #2; end
    endtask
    task access(input store,input [7:0] page);
        begin
            address={page,ao};
            wr=store;
            if (|page[7:4]) begin
                compare_event(3,address,0);
                operand=8'hff;
            end else begin
                call=1; pulse(); pulse();
                if (!pending || !answered) $fatal(1,"missing answer");
                operand=~response[7:0];
                compare_event(store ? 2 : 1,address,store ? ~acc : ~operand);
                call=0; pulse();
            end
        end
    endtask
    task idle;
        begin controls=6'h3f; cin=0; #2; acc=f; #2; end
    endtask
    task add_bus;
        begin controls=6'h3d; cin=0; #2; acc=f; #2; end
    endtask
    task verify_prefix;
        begin
            idle();
            while(count<10000) begin
                op=rom[pc]; #2;
                if ($fscanf(fd,"0 %h %h %h %d\n",ref_pc,ref_op,ref_acc,ref_w2)!=4 ||
                    pc!==ref_pc || op!==ref_op || acc!==ref_acc ||
                    (ref_w2==0 ? w2!==1'bx : w2!==(ref_w2==2)))
                    $fatal(1,"capture %d pc %h op %h acc %h w2 %b",count,pc,op,acc,w2);
                count=count+1;
                // The first PV is the boundary of this circuit subset.
                if (op[7:5]==0) begin
                    $display("PASS autonomous memory loops to first PV, %d captures, %d transactions",count,checks);
                    disable verify_prefix;
                end
                pc[7:0]=pc[7:0]+1;
                casez (op)
                    8'b11110???: begin ao=~short_addr; access(1,0); idle(); end
                    8'b10110???: begin ao=~short_addr; access(0,0); add_bus(); end
                    8'b1?111???: begin
                        ao=~short_addr; access(0,0); ao=~operand;
                        access(op[6],~rso);
                        if (op[6]) idle(); else add_bus();
                    end
                    8'b1?00????: begin
                        ao={manual_bias ? 4'h2 : 4'h0,op[3:0]}; access(op[6],0);
                        if (op[6]) idle(); else add_bus();
                    end
                    8'b01011???,8'b01101???: begin
                        operand=k; cin=op[2]; controls=op[2] ? 6'h3d : 6'h3e;
                        #2; w2=carry; acc=f; #2;
                        if (!op[5]) begin access(1,0); idle(); end
                    end
                    8'h3f: begin rso=acc; idle(); end
                    8'h2e: begin idle(); pc[7:0]=w2 ? rom[pc] : pc+1; end
                    8'h2f: pc[7:0]=rom[pc];
                    // Architectural table selection only. P4 D27 remains open.
                    8'h30: begin
                        pc={rom[pc][5:0],rom[{pc[13:8],8'(pc[7:0]+1+(~acc))}]};
                        idle();
                        if ($fscanf(fd,"4 %h\n",ref_pc)!=1 || pc!==ref_pc)
                            $fatal(1,"dispatch target %h",pc);
                        $display("PASS trainer prefix %d captures %d transactions, dispatch %h",count,checks,pc);
                        disable verify_prefix;
                    end
                    8'h23: begin operand=~rom[pc]; pc[7:0]=pc[7:0]+1;
                        controls=6'h3d; cin=0; #2; w2=carry; acc=f; #2; end
                    8'h25: begin ao=rom[pc]; pc[7:0]=pc[7:0]+1; access(1,0); idle(); end
                    default: $fatal(1,"unmodeled %h",op);
                endcase
            end
            $fatal(1,"no call within budget");
        end
    endtask
    string hexfile,vecfile;
    initial begin
        if (!$value$plusargs("ROM=%s",hexfile)) hexfile="build/startup.hex";
        if (!$value$plusargs("VEC=%s",vecfile)) vecfile="build/startup.vec";
        $readmemh(hexfile,rom);
        fd=$fopen(vecfile,"r");
        verify_prefix();
        if ($fgetc(fd)!=-1) $fatal(1,"extra vectors");
    end
endmodule
