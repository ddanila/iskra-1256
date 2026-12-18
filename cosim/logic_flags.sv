// Literal path outside IV.t2. Active-low D10 overrides, net 232 clock.
// The NAND feedback term is high when IV.t2 is low.
module logic_flags;
    reg [10:0] vectors[0:393215];
    reg [7:0] a,b;
    reg [5:0] pins;
    reg cn, prior, clk, set_n, clear_n;
    wire [7:0] f,m2;
    wire [3:0] s;
    wire m,c4,c8,w1;
    p3_data p(pins,2'b00,~b,8'hxx,~a,cn,m2,s,m,f,c4,c8,w1);
    wire qualified,latched_w1;
    p3_flags flags(clk,1'b0,1'b1,w1,c4,c8,{set_n,1'b1},{clear_n,1'b1},latched_w1,qualified);
    wire [5:0] branches={1'bx,qualified,~c8,prior,c8,1'b0};
    integer i, j;
    initial begin
        $readmemh("build/w2/pins.hex",vectors);
        {clk,set_n,clear_n}=3'b111;
        for(i=0;i<393216;i=i+1) begin
            {a,b,cn}=i[16:0];
            case(i>>17)
            0: pins=6'h1b;
            1: pins=6'h0f;
            2: pins=6'h17;
            endcase
            for(j=0;j<2;j=j+1) begin
                prior=j[0]; clk=0;
                set_n=!prior; clear_n=prior; #1;
                set_n=1; clear_n=1; #1;
                if(qualified!==prior) $fatal(1,"hold");
                clk=1; #1;
                if ({~f,w1,c4,c8} !== vectors[i] || m!==1'b1)
                    $fatal(1,"ALU mismatch at %h",i);
                if (latched_w1!==w1 || branches !== {1'bx,vectors[i][0],~vectors[i][0],prior,vectors[i][0],1'b0})
                    $fatal(1,"W2 mismatch at %h",i);
            end
        end
        for(j=0;j<2;j=j+1) begin
            prior=j[0]; clk=0; set_n=!prior; clear_n=prior; #1; set_n=1; clear_n=1; #1;
            if(qualified!==prior) $fatal(1,"hold");
            set_n=0; #1; if(qualified!==1) $fatal(1,"set");
            clear_n=0; #1; if(qualified!==1'bx) $fatal(1,"conflict");
            set_n=1; clear_n=1; #1; clear_n=0; #1; if(qualified!==0) $fatal(1,"clear");
            clear_n=1;
        end
        a=8'hxx; b=8'h80; pins=6'h1b; cn=0; #1; clk=1; #1;
        if (qualified!==1'bx) $fatal(1,"unknown lost");
        $display("PASS 786432 logic vectors and D10 override, hold and unknown probes");
    end
endmodule
