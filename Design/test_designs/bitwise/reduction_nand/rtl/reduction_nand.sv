// Operator: ~&; WIDTH must be at least 1.
module reduction_nand #(
    parameter integer WIDTH = 8
) (
    input  wire [WIDTH-1:0] a,
    output wire y
);
    assign y = ~&a;
endmodule
