// Inputs are logical bytes. P3 pins and data are active low.
// Check combinational carry separately from the W latch enable.
module accuracy_check;
    reg [7:0] op,a,b,y;
    reg [5:0] pins;
    reg cin,w1,w2,e1,e2;
    wire [7:0] f;
    wire c4,c8,eq,take;
    integer fd,kind,n=0;
    p3_data alu(pins,2'b0,~b,8'bx,~a,cin,,,,f,c4,c8,eq);
    p4_condition branch(~(16'h1 << op[3:0]),w1,w2,take,);
    initial begin
        fd=$fopen("build/accuracy/alu.vec","r");
        while ($fscanf(fd,"%d %h %h %h %h %h %h %h %h\n",kind,op,a,b,w1,w2,y,e1,e2)==9) begin
            cin=0;
            case(kind)
                0: pins=6'h3d;
                1: begin pins=6'h3e; cin=1; end
                2: pins=op==8'h20 ? 6'h1b : op==8'h21 ? 6'h0f : 6'h17;
                3: pins=6'h3f;
                4: begin pins=op[2] ? 6'h3d : 6'h3e; cin=op[2]; end
                default: $fatal(1,"unknown test");
            endcase
            #1;
            if(kind==3 ? take!==e1 :
               (~f!==y || (kind==2 ? {eq,c8}!=={e1,e2} : {c4,c8}!=={e1,e2})))
                $fatal(1,"vector %d op %h a %h b %h expected %h %b%b got %h %b%b",n,op,a,b,y,e1,e2,~f,c4,c8);
            n=n+1;
        end
        if(!n || $fgetc(fd)!=-1) $fatal(1,"invalid stream");
        $display("PASS P3 datapath and P4 conditions %d vectors",n);
    end
endmodule
