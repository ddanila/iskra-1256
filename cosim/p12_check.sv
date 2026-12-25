module p12_check #(parameter bit FILL=0);
  timeunit 1ps;
  timeprecision 1ps;
  reg step=0;
  reg [4:0] action,next_action;
  reg [7:0] im_out,next_out;
  wire [9:0] reply;
  wire [1:0] write_n,status;
  wire [7:0] rg1,rg2;
  wire [3:0] count,request;
  wire [2:0] divider;
  wire marker,d6_1,d6_2;
  wire [5:0] controls;
  reg [5:0] pins;
  p12 #(.FILL(FILL)) dut(.*);
  integer file,n,index=0;
  string path, dump;
  reg [63:0] ns, previous=0;
  reg [9:0] bus;
  reg [7:0] a,b;
  reg [3:0] c,r;
  reg [2:0] d;
  reg [1:0] s,w;
  reg m,x,y;
  initial begin
    if(!$value$plusargs("file=%s",path)) $fatal(1,"need +file");
    file=$fopen(path,"r");
    if(!file) $fatal(1,"missing %s",path);
    if($value$plusargs("vcd=%s",dump)) begin
      $dumpfile(dump);
      $dumpvars(0,p12_check);
    end
    while(!$feof(file)) begin
      n=$fscanf(file,"%d %h %h %h %h %h %h %h %h %h %h %h %h %h %h\n",
                ns,next_action,next_out,bus,a,b,c,d,r,s,w,m,pins,x,y);
      if(n!=15 || ns<previous) $fatal(1,"invalid event %d",index);
      if(ns*1000>$time) #(ns*1000-$time);
      action=next_action;
      im_out=next_out;
      previous=ns;
      #1;
      if(reply!==bus) $fatal(1,"%d ns #%d action %h reply %h expected %h",ns,index,action,reply,bus);
      step=1;
      #1;
      step=0;
      if({rg1,rg2,count,divider,request,status,write_n,marker,controls,d6_1,d6_2} !== {a,b,c,d,r,s,w,m,pins,x,y})
        $fatal(1,"%d ns #%d action %h arg %h state %h expected %h",ns,index,action,im_out,
               {rg1,rg2,count,divider,request,status,write_n,marker,controls,d6_1,d6_2},{a,b,c,d,r,s,w,m,pins,x,y});
      index=index+1;
    end
    if(!index) $fatal(1,"empty trace");
    $display("P12 matched %0d events through %0d ns",index,ns);
    $finish;
  end
endmodule
