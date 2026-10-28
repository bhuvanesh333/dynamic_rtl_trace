// Level 1: sequential / reset_enable.
module l1_reset_enable (input wire clk, rst, en, input wire [1:0] d, output reg [1:0] q);
always @(posedge clk) begin
    if (rst) q <= 2'b0;
    else if (en) q <= d;
end
endmodule
