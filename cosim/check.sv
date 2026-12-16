module check;
    reg up=1, clear=0, load_n=1;
    reg [7:0] m2, stack, rom_n, expected;
    reg [2:0] sel;
    wire [7:0] low;
    wire [3:0] strobes;
    reg [3:0] expected_strobes;
    p6_strobes decode(m2, strobes);
    wire [79:0] lines;
    reg [79:0] expected_lines;
    control decoder(m2, strobes, lines);
    reg rst, ld, inc, expected_cycle;
    wire cycle_n;
    cycle_pin cycle(m2,lines,cycle_n);
    integer file, count=0, fields;
    p6 dut(up, clear, load_n, sel, m2, stack, rom_n, low);
    initial begin
        file = $fopen("build/vectors.txt", "r");
        if (!file) $fatal(1, "no vectors");
        while (!$feof(file)) begin
            fields = $fscanf(file, "%d %d %d %d %h %h %h %h %h %h %d\n",
                             rst, ld, inc, sel, m2, stack, rom_n, expected, expected_strobes, expected_lines, expected_cycle);
            if (fields != 11) $fatal(1, "malformed vector");
            #1; clear = rst; load_n = ld;
            #1; if (inc) up = 0;
            #1; up = 1;
            #1; count = count + 1;
            if (strobes !== expected_strobes)
                $fatal(1, "byte %h RTL strobes=%h C=%h", m2, strobes, expected_strobes);
            if (lines !== expected_lines)
                $fatal(1, "byte %h RTL lines=%h C=%h", m2, lines, expected_lines);
            if (cycle_n !== expected_cycle)
                $fatal(1,"byte %h P3 net 105 RTL=%b C=%b",m2,cycle_n,expected_cycle);
            if (low !== expected)
                $fatal(1, "step %d sel=%d RTL=%h C=%h", count, sel, low, expected);
            clear = 0; load_n = 1;
            #1;
        end
        if (!count) $fatal(1, "no comparisons");
        $display("PASS P6 low counter and P4/P5 decoders: %0d settled intervals", count);
    end
endmodule

module address_check;
    reg [14:0] inputs;
    wire [14:0] offset;
    reg [14:0] expected [0:32767];
    integer i;
    reader dut(inputs[7:0], inputs[13:8], inputs[14], offset);
    initial begin
        $readmemh("build/offsets.txt", expected);
        for (i=0; i<32768; i=i+1) begin
            inputs = i[14:0];
            #1;
            if (offset !== expected[i])
                $fatal(1, "X1:30, page and counter %h: RTL=%h C=%h", inputs, offset, expected[i]);
        end
        $display("PASS P6 connector projection: %0d combinations", i);
    end
endmodule
