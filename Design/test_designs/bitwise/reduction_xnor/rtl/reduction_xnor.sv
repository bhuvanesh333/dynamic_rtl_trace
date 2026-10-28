// Operator: ~^; WIDTH must be at least 1.
module reduction_xnor #(
    parameter integer WIDTH = 8
) (
    input  wire [WIDTH-1:0] a,
    output wire y,
    output wire y_alternate
);
    assign y = ~^a;
    assign y_alternate = ^~a;
endmodule
