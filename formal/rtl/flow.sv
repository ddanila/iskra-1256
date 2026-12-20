// Independent functional view of the defined П6 mux lanes and X1:30.
module flow_miter(input [7:0] ap,op,rom,stack,m2,input [5:0] page,
                  input usp,x30,input [2:0] sel,output mismatch);
    wire [7:0] y;
    wire [14:0] addr;
    p6_mux mux(sel,m2,~stack,~rom,ap,op,usp,6'hxx,4'hx,4'hx,y);
    reader connector(ap,page,~x30,addr);
    assign mismatch = addr!={x30,page,ap} ||
        (sel==0 && y!=m2) || (sel==1 && ~y!=stack) ||
        (sel==2 && ~y!=rom) || (sel==3 && ~y!=ap) ||
        (sel==7 && ~y[5:0]!={usp,op[4:0]});
endmodule

// A frame k calls back survives exactly while fewer than 16 newer pushes
// have occurred. Symbolic offset covers every slot and every initial SP.
module ring(input [3:0] sp,k,input [4:0] depth,input [7:0] lo,
            input [13:0] prior,input [17*14-1:0] frames,output mismatch);
    // Track an arbitrary physical slot through up to 17 pushes, then
    // pop the retained prefix. A previously live slot outside the
    // written window must retain its old contents.
    wire [13:0] saved[0:17];
    assign saved[0]=prior;
    for(genvar i=0;i<17;i++) begin
        wire [3:0] write_slot=sp+i+1;
        assign saved[i+1]=(depth>i && write_slot==k) ? frames[14*i+:14] : saved[i];
    end
    wire [3:0] top=sp+depth[3:0];
    wire [3:0] age=top-k;
    wire [4:0] latest=depth-1-age;
    wire [7:0] operand=lo+1;
    wire [3:0] restored=top-depth[3:0];
    wire [3:0] popped=top-age;
    assign mismatch=(depth<=17 && (saved[17]!=(age<depth ? frames[14*latest+:14] : prior) ||
        (depth<=16 && restored!=sp) || popped!=k)) || operand+8'd1!=lo+8'd2;
endmodule
