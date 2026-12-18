// 3.093.356 D2, D9, D14 and D8. Net levels, not instruction numbers.
module p3_data(input [5:0] pins,input [1:0] mux,input [7:0] m1,correction,rgcm,
               input w0,output [7:0] m2,output [3:0] s,output m,
               output [7:0] f,output c4_n,c8_n,eq);
    wire minus_n,plus_n,dc_n,v_n,and_n,disable_n;
    assign {disable_n,and_n,v_n,dc_n,plus_n,minus_n}=pins;
    wire p12,p5,p6;
    nand d2_2y3(p12,~disable_n,~dc_n,and_n,v_n);
    nand d2_1y2(p5,~disable_n,dc_n,and_n,~v_n);
    nand d2_1y1(p6,~disable_n,dc_n,~and_n,v_n);
    nand d14b(s[0],plus_n,p12,p5);
    nand d14c(s[1],minus_n,p5,p6);
    not d8c(s[2],s[0]);
    assign s[3]=minus_n;
    and d9b(m,minus_n,plus_n);
    assign m2=mux[1] ? (mux[0] ? 8'hxx : rgcm) : (mux[0] ? correction : m1);
    p3_alu alu(rgcm,m2,s,m,w0,f,c4_n,c8_n);
    assign eq=&f;
endmodule

module p4_condition(input [15:0] d1,input w1,w2,output transfer,skip);
    wire test_n = ~((~d1[14] & w2) | (~d1[13] & w1) | (~d1[12] & ~w1));
    nand d19(transfer,test_n,d1[15]);
    assign skip=test_n & ~(d1[12] & d1[13] & d1[14]);
endmodule

// Only the PK/TAB terms. Other source requests held inactive.
module direct_commands(input pk,tab,input [15:0] t,output [8:0] commands_n);
    wire cm_n = ~((tab & t[1]) | (pk & t[4]));
    wire no_n = ~((tab & t[2]) | (pk & t[4]));
    assign commands_n = {3'b111,no_n,2'b11,cm_n,2'b11};
endmodule

// D25 and D26 outputs after the source commands have settled.
module bus_route(input [8:0] n,input [7:0] m3,io1,io2,io3,rio,rso,
                 output [7:0] m4,m1,output [1:0] sel);
    wire a,b;
    nand d23a(sel[0],n[0],n[1]);
    nand d23b(sel[1],n[1],n[2]);
    nand d14c(a,n[5],n[6]);
    nand d22d(b,n[6],n[7]);
    wire io_a,io_b;
    nand d23c(io_a,n[3],n[4]);
    nand d23d(io_b,n[4],n[8]);
    assign m4=io_b ? (io_a ? io3 : io2) : (io_a ? io1 : m3);
    assign m1[3:0]=a ? rio[3:0] : b ? rso[3:0] : m4[3:0];
    assign m1[7:4]=b ? 4'bxxxx : a ? rio[7:4] : m4[7:4];
endmodule

// Simultaneous parallel loads at f0, IV.t2 inactive, asynchronous inputs idle.
module p3_write(input commit,load_acc,load_w,avdc,input [7:0] f,
                input c8_n,output reg [7:0] rgcm,output reg w1,w2);
    wire comparison_n,d_w1,d_w2;
    nand d6(comparison_n,&f,avdc);
    nand d11a(d_w1,comparison_n,1'b1);
    nand d3c(d_w2,~c8_n,1'b1);
    always @(posedge commit) begin
        if (load_acc) rgcm <= f;
        if (load_w) begin w1 <= d_w1; w2 <= d_w2; end
    end
endmodule
