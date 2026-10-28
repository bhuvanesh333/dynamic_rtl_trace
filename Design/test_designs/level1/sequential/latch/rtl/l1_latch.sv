// Level 1: sequential / latch.
module l1_latch (input wire en, input wire [3:0] d, output reg [3:0] q);
always @* begin
    if (en) q = d;
end
endmodule
