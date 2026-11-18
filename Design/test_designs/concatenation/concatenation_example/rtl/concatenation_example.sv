module concatenation_example (
    input  wire [3:0] high, low,
    input  wire       fill,
    output wire [7:0] packed_bytes,
    output wire [7:0] repeated
);
    assign packed_bytes = {high, low};
    assign repeated     = {{4{fill}}, low};
endmodule
