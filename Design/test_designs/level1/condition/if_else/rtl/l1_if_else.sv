// Level 1: condition / if_else.
module l1_if_else (input wire [3:0] a, b, input wire sel, output reg [3:0] y);
always @* begin
    if (sel) y = a;
    else y = b;
end
endmodule
