module step_check;
    reg clk=0, clear=0;
    reg [3:0] pins;
    wire q1,q2;
    wire [1:0] phase,period;
    wire [15:0] a,b;
    timing timer(clk,clear,pins,q1,q2,phase,period,a,b);

    reg init=0;
    reg [1:0] entry;
    reg [8:0] pulse=0;
    reg [2:0] sel;
    reg [7:0] m2,data;
    reg t3;
    wire [14:0] address;
    wire [7:0] rgm;
    wire [3:0] sp,strobes;
    wire usp;
    sequencer seq(init,entry[0],entry[1],pulse[0],pulse[1],pulse[2],pulse[3],
                  pulse[4],pulse[5],pulse[6],pulse[7],pulse[8],t3,sel,m2,~data,
                  address,rgm,sp,usp,strobes);

    integer f,kind,start,next_clk,op,i=0,n=0;
    reg [1:0] q,t,p,u;
    reg [15:0] lines;
    reg [14:0] addr;
    reg [7:0] byte_in;
    reg [3:0] slot,st;
    initial begin
        f = $fopen("build/steps.txt","r");
        if (!f) $fatal(1,"no steps");
        while ($fscanf(f,"%d",kind)==1) begin
            case (kind)
            0: begin
                if ($fscanf(f,"%d %d %h %h %h %h %h",start,next_clk,pins,q,t,p,lines)!=7)
                    $fatal(1,"bad timing vector");
                if (start) begin clear=1; #1; clear=0; end
                #1; clk=next_clk; #1;
                if ({q1,q2,phase,period,a,b} !== {q,t,p,lines,lines})
                    $fatal(1,"edge %d pins %h got %b%b %d %d %h expected %b %d %d %h",
                           i,pins,q1,q2,phase,period,a,q,t,p,lines);
                i=i+1;
            end
            1: begin
                if ($fscanf(f,"%h %h %h %h %h %h %h %h %h %h",op,sel,m2,t3,data,
                            addr,byte_in,slot,u,st)!=10) $fatal(1,"bad pulse vector");
                #1; pulse=1<<op; #1; pulse=0; #1;
                if ({address,rgm,sp,strobes} !== {addr,byte_in,slot,st} ||
                    (u[1] && usp !== u[0]))
                    $fatal(1,"pulse %d op %d address %h expected %h rgm %h sp %h usp %b",
                           n,op,address,addr,rgm,sp,usp);
                n=n+1;
            end
            2: begin
                if ($fscanf(f,"%h",entry)!=1) $fatal(1,"bad entry");
                #1; init=1; #1; init=0; #1;
            end
            default: $fatal(1,"bad vector type");
            endcase
        end
        if (!$feof(f) || !i || !n) $fatal(1,"incomplete vectors");
        $display("PASS %0d timing edges and %0d sequencer pulses",i,n);
        $fclose(f);
    end
endmodule
