module function_task_example (
    input  logic [3:0] a, b,
    input  logic       invert,
    output logic [3:0] y
);
    function automatic [3:0] mix(input [3:0] left, right);
        mix = left ^ right;
    endfunction

    task automatic apply_inversion(
        input  logic [3:0] value,
        input  logic       invert_value,
        output logic [3:0] result
    );
        result = invert_value ? ~value : value;
    endtask

    always_comb begin
        apply_inversion(mix(a, b), invert, y);
    end
endmodule
