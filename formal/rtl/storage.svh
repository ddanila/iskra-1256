// Included in packed p1_ram. No power-on value is assumed for storage.
(* anyconst *) reg [10:0] watch;
wire [15:0] observed=words[watch];
reg seen=0;
always @(posedge commit) begin
    seen<=1;
    if(seen && $past(addr)!=watch) begin
        other_word: assert($stable(observed));
    end
end
wire [15:0] preserve={{4{wr_n[3]}},{4{wr_n[2]}},{4{wr_n[1]}},{4{wr_n[0]}}};
always @(posedge commit) if(seen && $past(addr)==watch) begin
    preserve_lane: assert((observed & $past(preserve))==$past(observed & preserve));
    store_lane: assert((observed & ~$past(preserve))==$past(~di_n & ~preserve));
end
