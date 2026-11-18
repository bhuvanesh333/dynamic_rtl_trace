module function_task_nibble_flags (
    input  logic [7:0] data,
    output logic       high_parity,
    output logic       low_parity,
    output logic       same_parity
);
    function automatic logic parity(input logic [3:0] nibble);
        return ^nibble;
    endfunction

    task automatic flags(
        input  logic [7:0] value,
        output logic       high_flag, low_flag, equal_flag
    );
        high_flag  = parity(value[7:4]);
        low_flag   = parity(value[3:0]);
        equal_flag = (high_flag == low_flag);
    endtask

    always_comb begin
        flags(data, high_parity, low_parity, same_parity);
    end
endmodule
