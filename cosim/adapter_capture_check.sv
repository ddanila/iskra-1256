module adapter_capture_check;
    reg clk=0,clear=0,call=0,ready=0,write=0,wide=0;
    reg [11:0] addr;
    reg [15:0] payload;
    reg [1:0] field;
    wire pending,answered;
    wire [15:0] response;
    p2_transaction ram(clk,clear,call,ready,addr[11:1],write,wide,addr[0],
                       payload,field,pending,answered,response);
    wire [7:0] observed;
    reg refresh=0,drop=0;
    wire [3:0] strobes=drop ? 4'hf : ram.array.wr_n;
    adapter_capture tap(clk,ram.array.cs_n,refresh ? 10'h3ff : ram.array.xy,
                        strobes,ram.array.di_n,addr,observed);

    // Bound the expansion-side hypothesis. Even granting a visible call,
    // address and byte, the connector has no established nibble qualifier.
    reg n229=1,n239=1,ac2_003=1'bx,stale=0;
    wire [7:0] imp147,imp003;
    wire [15:0] rio;
    wire load=call && !pending && write && !stale;
    p2_cells regfile(clk,1'b0,load ? 2'd1 : 2'd0,2'b0,~payload[7:0],16'hxxxx,rio);
    wire local_n,ac2;
    rio_visibility visibility(1'b1,1'b1,call,n239,n229,ac2_003,
                              rio[7:0],local_n,ac2,imp147,imp003);
    reg [7:0] x23[0:4095];
    always @(posedge clk)
        if(call && write && ready && pending && !answered)
            x23[addr]<=~imp147;
    integer i,transactions=0;
    reg [7:0] expected[0:4095];
    task pulse;
        begin #1; clk=1; #2; clk=0; #2; end
    endtask
    task transfer(input wr,input [1:0] part,input [15:0] value);
        begin
            payload=value; field=part; call=1; write=wr; ready=0; pulse();
            if(!pending || answered) $fatal(1,"call");
            refresh=1; repeat(addr[1:0]) begin
                if(ram.array.wr_n!==4'hf) $fatal(1,"refresh write");
                pulse();
            end
            refresh=0; ready=1; pulse();
            if(!answered) $fatal(1,"no reply");
            if(wr) begin
                if(!part[1]) expected[addr][3:0]=value[3:0];
                if(!part[0]) expected[addr][7:4]=value[7:4];
                if(wide) expected[addr+1]=value[15:8];
            end else if(response[7:0]!==expected[addr]) $fatal(1,"RAM read %h",addr);
            if((observed!==expected[addr])!==drop) $fatal(1,"tap %h %h %h",addr,observed,expected[addr]);
            if(ram.array.wr_n!==4'hf) $fatal(1,"duplicate write");
            pulse(); call=0; pulse();
            if(pending || answered) $fatal(1,"withdraw");
            transactions=transactions+1;
        end
    endtask
    // Compare the traced fragment under two upstream call hypotheses.
    reg [15:0] probe;
    wire raw,qualified;
    p2_003_start unfiltered(1'b0,1'b1,1'b1,raw);
    p2_003_start filtered(probe[13],1'b1,1'b1,qualified);
    initial begin
        clear=1; pulse(); clear=0;
        for(i=0;i<4096;i=i+1) begin
            addr=i;
            transfer(1,0,i^(i>>5)^(i>>8));
            if(x23[addr]!==expected[addr]) $fatal(1,"visible byte");
            transfer(0,0,0);
            transfer(1,1,16'hxxx5); transfer(0,0,0);
            if(^x23[addr]!==1'bx) $fatal(1,"invented high nibble");
            transfer(1,2,16'hxxax); transfer(0,0,0);
            if(^x23[addr]!==1'bx) $fatal(1,"invented low nibble");
        end
        addr=12'h800; wide=1; transfer(1,0,16'habcd);
        wide=0; addr=12'h801; transfer(0,0,0);
        // Reset cancels an unacknowledged request. Neither copy is erased.
        call=1; ready=0; write=1; payload=0; pulse();
        clear=1; pulse(); clear=0; call=0; transfer(0,0,0);
        stale=1; transfer(1,0,8'h44);
        if(x23[addr]===observed) $fatal(1,"stale byte missed");
        stale=0; n229=0; n239=0; transfer(1,0,8'h55);
        if(^x23[addr]!==1'bx || imp003!==8'hxx) $fatal(1,"floating port");
        n229=1; drop=1; transfer(1,0,8'h66);
        drop=0; transfer(1,0,8'h77); transfer(0,0,0);
        probe=0; #2;
        if({raw,qualified}!==2'b00) $fatal(1,"local");
        probe=16'h2000; #2;
        if({raw,qualified}!==2'b01) $fatal(1,"alias");
        $display("PASS P1 %0d transfers, X23 stale, masked and floating counterexamples, conditional alias",transactions);
    end
endmodule
