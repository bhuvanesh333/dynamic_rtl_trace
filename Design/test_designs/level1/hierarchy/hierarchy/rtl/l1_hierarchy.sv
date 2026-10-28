// Level 1: hierarchy / hierarchy.
module l1_hierarchy (input wire [3:0] a, b, output wire [3:0] y);
level1_child u_child (.a(a), .b(b), .y(y));
endmodule
