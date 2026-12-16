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
