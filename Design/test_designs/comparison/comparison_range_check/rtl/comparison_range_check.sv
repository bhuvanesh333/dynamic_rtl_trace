module comparison_range_check (
    input  wire [7:0] value, lower_bound, upper_bound,
    output wire       in_range
);
    assign in_range = (value >= lower_bound) && (value <= upper_bound);
endmodule
