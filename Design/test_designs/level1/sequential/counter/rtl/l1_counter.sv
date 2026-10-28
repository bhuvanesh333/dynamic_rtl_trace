// Level 1: sequential / counter.
module l1_counter (input wire clk, rst, en, output reg [3:0] q);
always @(posedge clk) begin
    if (rst) q <= 4'b0;
    else if (en) q <= q + 4'd1;
end
endmodule
