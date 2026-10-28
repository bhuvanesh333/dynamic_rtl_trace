// Level 1: condition / priority_if.
module l1_priority_if (input wire [3:0] a, b, c, input wire first, second, output reg [3:0] y);
always @* begin
    if (first) y = a;
    else if (second) y = b;
    else y = c;
end
endmodule
