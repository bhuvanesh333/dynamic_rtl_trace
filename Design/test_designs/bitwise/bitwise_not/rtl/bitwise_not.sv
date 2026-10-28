// Operator: ~; WIDTH must be at least 1.
module bitwise_not #(
    parameter integer WIDTH = 8
) (
    input  wire [WIDTH-1:0] a,
    output wire [WIDTH-1:0] y
);
    assign y = ~a;
endmodule
