// Level 1: bitwise / bitwise_xnor.
module l1_bitwise_xnor (input wire [3:0] a, b, output wire [3:0] y);
assign y = a ~^ b;
endmodule
