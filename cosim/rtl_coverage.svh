reg [14:0] rom_sample;
// Observe only DUT signals. Keep a bounded history for first differences.
integer cov=0, head=0;
string covpath;
reg [31:0] steps[0:15];
reg [14:0] pcs[0:15];
reg [7:0] ops[0:15],accs[0:15];
reg [23:0] acts[0:15];
reg [2:0] ws[0:15];
reg [12:0] addrs[0:15];
reg [7:0] bytes_seen[0:15];
reg [16383:0] fetched=0,completed=0,operands=0,lookups=0,taken=0,skipped=0;
reg [255:0] decoded_ops=0;
// Keep every П12 reply for the byte and retry counts in peripheral_rtl.
reg [12:0] last_reply[0:255];
reg [255:0] replied=0;
reg [31:0] mem_seen=0;
reg [15:0] dec_seen=0;
task history;
    integer i,j;
    begin
        for(i=16;i>0;i=i-1) if(head>=i) begin
            j=(head-i)%16;
            $display("step %0d PC %h op %h events %h W %b ACC %h RAM %h data %h",
                steps[j],pcs[j],ops[j],acts[j],ws[j],accs[j],addrs[j],bytes_seen[j]);
        end
    end
endtask
task observe_rtl;
    integer j;
    begin
        if(ev[23] || ev[13] || ev[21] || ev[22]) begin
            j=head%16; head++;
            steps[j]=tick; pcs[j]=last_pc; ops[j]=rgm; acts[j]=ev;
            ws[j]=w; accs[j]=dut.acc; addrs[j]=ram_addr;
            bytes_seen[j]=transferred;
        end
        if(cov) begin
            if(ev[0] && !fetched[address[13:0]]) begin
                fetched[address[13:0]]=1;
                $fdisplay(cov,"fetch %04h",address);
            end
            if(ev[2] && !operands[rom_sample[13:0]]) begin
                operands[rom_sample[13:0]]=1;
                $fdisplay(cov,"operand %04h",rom_sample);
            end
            if(ev[20] && !lookups[rom_sample[13:0]]) begin
                lookups[rom_sample[13:0]]=1;
                $fdisplay(cov,"lookup %04h",rom_sample);
            end
            if(ev[23] && !completed[last_pc[13:0]]) begin
                completed[last_pc[13:0]]=1;
                $fdisplay(cov,"retire %04h",last_pc);
                if(!decoded_ops[rgm]) begin
                    decoded_ops[rgm]=1;
                    $fdisplay(cov,"opcode %02h",rgm);
                    $fdisplay(cov,"decoder %02h %020h",rgm,dut.decoded);
                end
            end
            if(ev[13]) begin
                j={|ram_addr[15:12],ram_wr,ram_part,ram_addr[0]};
                if(!mem_seen[j]) $fdisplay(cov,"ram %b %b %b %b",|ram_addr[15:12],ram_wr,ram_part,ram_addr[0]);
                mem_seen[j]=1;
            end
            if(ev[22] && (device==8 || !replied[device] || last_reply[device]!=={command,saved_status,saved_ack})) begin
                replied[device]=1;
                last_reply[device]={command,saved_status,saved_ack};
                $fdisplay(cov,"io %02h %02h %h %b",device,command,saved_status,saved_ack);
            end
        end
    end
endtask
task observe_controls;
    integer j;
    begin
        if(dut.start_ii && dut.condition && !hold_cpu) begin
            if(dut.transfer_en && !taken[last_pc[13:0]]) begin
                taken[last_pc[13:0]]=1;
                $fdisplay(cov,"branch %04h taken",last_pc);
            end
            if(!dut.transfer_en && !skipped[last_pc[13:0]]) begin
                skipped[last_pc[13:0]]=1;
                $fdisplay(cov,"branch %04h skipped",last_pc);
            end
        end
        if(dut.dec_low || dut.dec_high) begin
            j={dut.decimal_path.minus,dut.decimal_path.src[4],dut.dec_high,dut.decimal_path.outgoing};
            if(!dec_seen[j]) $fdisplay(cov,"decimal %04b",j[3:0]);
            dec_seen[j]=1;
        end
    end
endtask
