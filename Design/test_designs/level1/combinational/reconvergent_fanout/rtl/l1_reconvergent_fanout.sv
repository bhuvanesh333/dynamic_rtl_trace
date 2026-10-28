// Level 1: combinational / reconvergent_fanout.
module l1_reconvergent_fanout (input wire [3:0] a, b, c, output wire [3:0] y);
wire [3:0] left, right;
assign left = a & b;
assign right = a ^ c;
assign y = left | right;
endmodule
