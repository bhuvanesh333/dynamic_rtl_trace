module loops_bit_reverse (
    input  logic [7:0] data,
    output logic [7:0] y
);
    always_comb begin
        for (int i = 0; i < 8; i++)
            y[i] = data[7-i];
    end
endmodule
