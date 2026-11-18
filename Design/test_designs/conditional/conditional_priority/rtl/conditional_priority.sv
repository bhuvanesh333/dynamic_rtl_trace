module conditional_priority (
    input  wire [3:0] primary, secondary,
    input  wire       primary_valid, secondary_valid,
    output reg  [3:0] y
);
    always @* begin
        if (primary_valid)
            y = primary;
        else if (secondary_valid)
            y = secondary;
        else
            y = 4'd0;
    end
endmodule
