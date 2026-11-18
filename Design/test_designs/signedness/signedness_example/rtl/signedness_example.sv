module signedness_example (
    input  wire [3:0] a, b,
    output wire       signed_less,
    output wire       unsigned_less,
    output wire [7:0] sign_extended
);
    assign signed_less   = ($signed(a) < $signed(b));
    assign unsigned_less = (a < b);
    assign sign_extended = $signed(a);
endmodule
