// Level 1: sequential / sync_reset.
module l1_sync_reset (input wire clk, rst, input wire [3:0] d, output reg [3:0] q);
always @(posedge clk) begin
    if (rst) q <= 4'b0;
    else q <= d;
end
endmodule
