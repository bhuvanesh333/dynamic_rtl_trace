module combinational_example (
    input  logic a, b, carry_in,
    output logic sum, carry_out
);
    logic propagate;

    always_comb begin
        propagate = a ^ b;
        sum       = propagate ^ carry_in;
        carry_out = (a & b) | (propagate & carry_in);
    end
endmodule
