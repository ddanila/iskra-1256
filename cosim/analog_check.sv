module analog_check;
  reg clk=0, reset=1, call=1, sample_strobe;
  reg [5:0] address,sel;
  reg [3:0] command;
  reg [7:0] data,value;
  reg [9:0] sample;
  reg [1:0] response;
  reg lock;
  reg [43:0] expected;
  wire [1:0] status;
  wire [7:0] result;
  wire [5:0] selector;
  wire held;
  wire [43:0] outputs;
  analog_port dut(.*);
  integer n=0,f,r;
  initial begin
    #1 clk=1; #1 clk=0; reset=0;
    f=$fopen("build/adoption/analog.vec","r");
    if (!f) $fatal(1);
    while (!$feof(f)) begin
      r=$fscanf(f,"%h %h %h %h %h %h %h %h %h %h\n",address,command,data,sample_strobe,sample,response,value,sel,lock,expected);
      if (r!=10) $fatal(1,"bad vector");
      #1 clk=1; #1 clk=0; n=n+1;
      if ({status,result,selector,held,outputs}!=={response,value,sel,lock,expected})
        $fatal(1,"converter mismatch at %0d",n);
    end
    if(!n) $fatal(1);
    $display("PASS %0d converter transactions",n);
  end
endmodule
