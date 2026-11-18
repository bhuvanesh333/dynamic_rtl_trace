module bus_operations_example (
    input  wire [15:0] bus,
    input  wire [3:0]  bit_index,
    output wire [7:0]  upper_byte,
    output wire        selected_bit
);
    assign upper_byte   = bus[15:8];
    assign selected_bit = bus[bit_index];
endmodule
