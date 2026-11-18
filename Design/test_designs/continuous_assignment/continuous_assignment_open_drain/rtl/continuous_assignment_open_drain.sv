module continuous_assignment_open_drain (
    input  wire drive_low,
    inout  wire bus,
    output wire sampled
);
    assign bus = drive_low ? 1'b0 : 1'bz;
    assign sampled = bus;
endmodule
