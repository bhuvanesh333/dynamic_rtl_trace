// Level 1: hierarchy / multiple_instances.
module l1_multiple_instances (input wire [3:0] a, b, c, output wire [3:0] y);
wire [3:0] left, right;
level1_child first (.a(a), .b(b), .y(left));
level1_child second (.a(a), .b(c), .y(right));
assign y = left | right;
endmodule
