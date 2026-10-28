// Level 1: wiring / reverse_bits.
module l1_reverse_bits (input wire [3:0] a, output wire [3:0] y);
assign y = {a[0], a[1], a[2], a[3]};
endmodule
