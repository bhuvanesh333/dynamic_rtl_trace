// Level 1: wiring / concatenate.
module l1_concatenate (input wire [1:0] a, b, output wire [3:0] y);
assign y = {a, b};
endmodule
