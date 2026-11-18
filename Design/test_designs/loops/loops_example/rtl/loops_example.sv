module loops_example (
    input  logic [7:0] data,
    output logic [3:0] count
);
    always_comb begin
        count = 4'd0;
        for (int i = 0; i < 8; i = i + 1)
            count = count + {3'b0, data[i]};
    end
endmodule
