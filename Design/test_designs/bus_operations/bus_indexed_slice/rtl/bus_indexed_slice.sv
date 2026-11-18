module bus_indexed_slice (
    input  wire [31:0] data,
    input  wire [1:0]  lane,
    output wire [7:0]  selected_byte
);
    wire [4:0] base_index;
    assign base_index = {lane, 3'b000};
    assign selected_byte = data[base_index +: 8];
endmodule
