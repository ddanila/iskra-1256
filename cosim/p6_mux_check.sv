module p6_mux_check;
    reg [2:0] sel;
    reg [7:0] m2,stack,rom,ap,rgm;
    reg usp;
    reg [5:0] k;
    reg [3:0] a,b;
    wire [7:0] y;
    p6_mux dut(sel,m2,stack,rom,ap,rgm,usp,k,a,b,y);
    integer i,j,n;
    reg [7:0] expected;
    task check;
        begin
            for (n=0;n<8;n++) begin
                sel=n; #1;
                case (n)
                    0: expected=m2;
                    1: expected=stack;
                    2: expected=rom;
                    3: expected=~ap;
                    4: expected=(~rgm & 8'h03) | {k,2'b00};
                    5: expected=(~rgm & 8'h07) | {a,4'b0000};
                    6: expected=(~rgm & 8'h0f) | {b,4'b0000};
                    7: expected=(~rgm & 8'h1f) | {2'bxx,~usp,5'b0};
                endcase
                if (y!==expected)
                    $fatal(1,"П6 select %d RgM %h got %b expected %b",sel,rgm,y,expected);
            end
        end
    endtask
    initial begin
        for (i=0;i<256;i++) begin
            m2=i; stack=i^8'ha5; rom=i^8'h5a; ap=i^8'h33; rgm=i;
            for (j=0;j<64;j++) begin
                k=j; a=j; b=~j; usp=j[0]; check();
            end
            {k,a,b,usp}='x; check();
        end
        for (i=0;i<8;i++) begin
            m2=0; m2[i]=1'bx; stack=~m2; rom=m2; ap=stack; rgm=m2;
            {k,a,b,usp}=0; check();
        end
        sel=3'bx01; #1;
        if (y!==8'hxx) $fatal(1,"unknown selector");
        $display("PASS П6 D1-D8 routing, bias inputs and unknowns");
    end
endmodule
