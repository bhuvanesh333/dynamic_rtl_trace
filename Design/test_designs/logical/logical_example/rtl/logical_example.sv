module logical_example (
    input  wire [3:0] a, b,
    input  wire       enable,
    output wire       both_nonzero,
    output wire       either_nonzero,
    output wire       disabled
);
    assign both_nonzero   = enable && a && b;
    assign either_nonzero = a || b;
    assign disabled       = !enable;
endmodule
