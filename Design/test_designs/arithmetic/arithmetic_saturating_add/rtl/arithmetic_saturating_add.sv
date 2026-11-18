module arithmetic_saturating_add (
    input  wire [3:0] a, b,
    output wire [3:0] y,
    output wire       overflow
);
    wire [4:0] sum;
    assign sum = {1'b0, a} + {1'b0, b};
    assign overflow = sum[4];
    assign y = overflow ? 4'hf : sum[3:0];
endmodule
