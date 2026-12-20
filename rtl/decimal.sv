// §1.10 transaction hypothesis. Hold the period counter while the local
// memory serves each byte. This does not resolve the IV.t2 strobes.
// Experimental phase strobes. Freeze the clock for the three service
// commits of each access, including any external wait states.
module decimal_transfer #(parameter TIMED=0)(input commit,clear,start,subtract,input [7:0] control,
                        input pending,answered,input [7:0] response,
                        output wire busy,call,write,low,high,flag,finish,invalid,
                        output wire [4:0] address,output reg [7:0] result,
                        input [15:0] strobe,output reg service,carry225,input [1:0] trial);
    localparam IDLE=0,SOURCE=1,DEST=2,LOW=3,HIGH=4,STORE=5;
    reg [2:0] state;
    reg [4:0] src;
    reg [2:0] dst;
    reg [7:0] operand;
    reg minus,carry;
    wire [3:0] a=high ? result[7:4] : result[3:0];
    wire [3:0] b=high ? operand[7:4] : operand[3:0];
    wire [3:0] digit;
    wire outgoing;
    reg wrap;
    wire [3:0] tens=trial==2 && wrap ? digit+(minus ? 4'hf : 4'h1) : digit;
    corrected_digit slice(a,b,minus,carry,digit,outgoing);
    assign busy=state!=IDLE;
    assign low=state==LOW && (!TIMED || strobe[10]);
    assign high=state==HIGH && (!TIMED || strobe[12]);
    assign write=state==STORE;
    assign call=busy && !low && !high && !answered && (!TIMED || service);
    always @(posedge commit or posedge clear) begin
        if(clear) begin service<=0; carry225<=0; end
        else if(TIMED) begin
            if(start && !busy) carry225<=0;
            if(high) carry225<=&src[2:0];
            if(pending && answered) service<=0;
            else if((state==SOURCE && strobe[4]) || (state==DEST && strobe[8]) ||
                    (state==STORE && strobe[13])) service<=1;
        end
    end
    assign address=state==SOURCE ? src : {2'b0,dst};
    assign finish=write && answered && (&src[2:0]);
    // Subtraction from group 16 copies the low digit flag into W2.
    assign flag=minus ^ (high && minus && src[4] ? carry : outgoing);
    assign invalid=(start && (^control===1'bx)) ||
        (busy && answered && !write && ((^response===1'bx) ||
         (trial==0 && (response[7:4]>9 || response[3:0]>9))));
    always @(posedge commit or posedge clear) begin
        if(clear) state<=IDLE;
        else if(!invalid) case(state)
            IDLE: if(start) begin
                src<={~control[3],control[3],control[2:0]};
                dst<=0; minus<=subtract; carry<=control[7]; state<=SOURCE;
            end
            SOURCE: if(pending && answered) begin operand<=response; state<=DEST; end
            DEST: if(pending && answered) begin result<=response; state<=LOW; end
            LOW: if(low) begin
                wrap<=outgoing && (minus ? digit>=10 : digit<6 && (a+b+{4'b0,carry}>=26));
                result[3:0]<=digit; carry<=outgoing; state<=HIGH; end
            HIGH: if(high) begin result[7:4]<=tens; carry<=outgoing; state<=STORE; end
            STORE: if(pending && answered) begin
                if(finish) state<=IDLE;
                else begin src<=src+1; dst<=dst+1; state<=SOURCE; end
            end
            default: state<='x;
        endcase
    end
endmodule
