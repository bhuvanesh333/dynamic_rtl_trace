// Level 1: wiring / sign_extend.
module l1_sign_extend (input wire signed [1:0] a, output wire signed [3:0] y);
assign y = a;
endmodule
