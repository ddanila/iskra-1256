// 3.093.357 and 3.093.358, first decoder stage only.
// Decode pin levels independently of the C mask calculation.
module id3(input enable, input a1,a2,a4,a8, output [15:0] asserted);
    for (genvar n=0; n<16; n=n+1) begin: lines
        assign asserted[n] = enable && ({a8,a4,a2,a1} == n);
    end
endmodule

module control(input [7:0] rgm, input [3:0] strobe, output [79:0] lines);
    wire [15:0] p4_d1, p5_d1, p5_d2, p5_d3;
    wire [3:0] first, second;
    id3 p4a(strobe[0], rgm[0],rgm[1],rgm[2],rgm[3],p4_d1);
    id3 p5a(strobe[0], rgm[0],rgm[1],rgm[2],rgm[3],p5_d1);
    id3 p5b(strobe[2], rgm[3],rgm[4],rgm[5],rgm[6],p5_d2);
    id3 p5c(strobe[3], rgm[2],rgm[3],rgm[4],rgm[5],p5_d3);
    for (genvar n=0; n<4; n=n+1) begin: section
        wire match = strobe[1] && rgm[1:0] == n;
        assign first[n] = match & rgm[2];
        assign second[n] = match & ~rgm[2];
    end
    wire [15:0] p4_d3 = {3'b0, second, 1'b0,
                         first[0],first[1],first[2],first[3], 4'b0};
    assign lines = {p4_d1,p4_d3,p5_d1,p5_d2,p5_d3};
endmodule

// P5 group outputs and P4 D12. d1/d3 matrices are asserted-high masks.
module cycle_pin(input [7:0] rgm, input [79:0] lines, output cycle_n);
    wire [15:0] d1,d3,a,b,c;
    assign {d1,d3,a,b,c} = ~lines;
    wire k,grp,pm,local789,local_n;
    p5_group_k constants(c,k,);
    wire na,npm;
    nand g5(na,b[12],b[10],b[14]);
    not g6(grp,na);
    nand g7(npm,b[6],b[13]);
    not g8(pm,npm);
    wire [3:0] d5;
    for (genvar n=0;n<4;n=n+1) begin: section2
        assign d5[n] = rgm[4] | rgm[5] | (rgm[7:6] != n);
    end
    wire both,grb;
    and g9(both,d5[1],d5[2]);
    and g10(grb,both,d5[3]);
    nand d17c(local789,d1[7],d1[8],d1[9]);
    not d6c(local_n,local789);
    wire y;
    nand d12(y,local_n,grp,grb,d3[10],d3[4],d3[12],pm,k);
    not inv(cycle_n,y);
endmodule

module p5_group_k(input [15:0] c,output k,k_minus);
    wire k1,k3;
    and d20b(k1,c[6],c[7]);
    nand d27b(k3,k1,c[10],c[11]);
    not d29d(k,k3);
    nand d18b(k_minus,c[6],c[10]);
endmodule
