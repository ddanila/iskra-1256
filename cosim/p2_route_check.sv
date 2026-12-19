// Isolate the П2 D1–D4 selectors at the machine boundary. The register
// values are physical levels. The high inputs of D3/D4 remain untraced.
module p2_route_check;
    machine dut();
    task check(input [8:0] command, input [7:0] expected);
        begin
            dut.core.commands_n=command;
            #1;
            if (dut.core.m1 !== expected)
                $fatal(1,"П2 command %h RIO %h RSO %h M1 %h expected %h",
                       command,dut.core.rio,dut.core.rso,dut.core.m1,expected);
        end
    endtask
    integer i;
    initial begin
        for (i=0;i<256;i++) begin
            dut.core.registers.stored={~i[7:0],i[7:0]};
            #1;
            check(9'h1df,dut.core.rio);
            check(9'h17f,{4'hx,dut.core.rso[3:0]});
            check(9'h1bf,{4'hx,dut.core.rio[3:0]});
        end
        $display("PASS П2 RIO, RSO and mixed routes to M1");
    end
endmodule
