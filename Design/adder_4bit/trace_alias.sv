module json_trace_test (
    input  logic a,
    input  logic b,
    input  logic sel,
    output logic y,
    output logic debug
);

    logic alias_1;
    logic alias_2;
    logic and_result;
    logic xor_result;
    logic mux_result;

    assign alias_1 = a;
    assign alias_2 = alias_1;

    assign and_result = alias_2 & b;
    assign xor_result = alias_2 ^ b;

    assign mux_result = sel ? and_result : xor_result;

    assign y = mux_result;
    assign debug = mux_result;

endmodule