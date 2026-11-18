module combinational_decoder (
    input  logic [1:0] select,
    input  logic       enable,
    output logic [3:0] y
);
    always_comb begin
        y = 4'b0000;
        if (enable)
            y[select] = 1'b1;
    end
endmodule
