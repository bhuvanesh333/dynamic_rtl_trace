// Level 1: wiring / constant_tie.
module l1_constant_tie (input wire [3:0] a, output wire [3:0] y);
assign y = {2'b10, a[1:0]};
endmodule
