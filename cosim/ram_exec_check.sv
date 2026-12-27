module ram_exec_check;
  reg enabled,fetch,data_request,data_write,ram_ready;
  reg [13:0] pc;
  reg [15:0] data_address;
  reg [7:0] rom_data,ram_data;
  wire [15:0] ram_address;
  wire ram_request,ram_write,fetch_ready;
  wire [7:0] instruction;
  reg [7:0] ram[0:16383];
  integer i,file,kind,address,value,seen;
  ram_exec dut(.*);
  initial begin
    fetch=1; rom_data=8'h55; ram_data=8'haa; data_address=16'h1234;
    for(i=0;i<32;i=i+1) begin
      {enabled,pc[13],data_request,data_write,ram_ready}=i[4:0];
      pc[12:0]=13'h1fff;
      #1;
      if(data_request && (ram_address!==data_address || !ram_request || ram_write!==data_write))
        $fatal(1,"data port arbitration");
      if(!data_request && ram_write) $fatal(1,"unexpected write");
      if(enabled && pc>=8192) begin
        if(fetch_ready!==(ram_ready&&!data_request) || !ram_request ||
           instruction!==ram_data || (!data_request && ram_address!=={2'b0,pc}))
          $fatal(1,"mapped fetch");
      end else if(!fetch_ready || instruction!==rom_data) $fatal(1,"ROM fetch");
    end
    for(i=0;i<16384;i=i+1) ram[i]=0;
    file=$fopen("build/fast/bus.txt","r");
    enabled=1; ram_ready=1; seen=0;
    while($fscanf(file,"%d %d %d",kind,address,value)==3) begin
      fetch=kind<3; data_request=!fetch; data_write=kind==4;
      pc=address; data_address=address;
      #1;
      ram_data=ram[ram_address];
      #1;
      if(ram_write) ram[ram_address]=value;
      if(fetch && pc>=8192) begin
        if(!fetch_ready || instruction!==value[7:0]) $fatal(1,"fetch divergence %h",pc);
        seen=seen+1;
      end
    end
    if(seen<4) $fatal(1,"missing RAM trace");
    $display("PASS RAM arbitration and %0d upper-bank fetches",seen);
  end
endmodule
