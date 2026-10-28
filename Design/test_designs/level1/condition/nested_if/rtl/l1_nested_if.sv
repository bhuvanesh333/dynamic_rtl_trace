// Level 1: condition / nested_if.
module l1_nested_if (input wire [3:0] a, b, c, input wire sel, mode, output reg [3:0] y);
always @* begin
    if (sel) begin
        if (mode) y = a;
        else y = b;
    end else y = c;
end
endmodule
