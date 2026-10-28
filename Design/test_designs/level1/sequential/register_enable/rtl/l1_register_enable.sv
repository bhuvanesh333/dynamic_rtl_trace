// Level 1: sequential / register_enable.
module l1_register_enable (input wire clk, en, input wire [3:0] d, output reg [3:0] q);
always @(posedge clk) begin
    if (en) q <= d;
end
endmodule
