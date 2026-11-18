module conditional_example (
    input  wire [3:0] a, b,
    input  wire       select_b,
    output wire [3:0] y
);
    assign y = select_b ? b : a;
endmodule
