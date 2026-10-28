// Level 1: sequential / async_reset.
module l1_async_reset (input wire clk, rst, input wire [3:0] d, output reg [3:0] q);
always @(posedge clk or posedge rst) begin
    if (rst) q <= 4'b0;
    else q <= d;
end
endmodule
