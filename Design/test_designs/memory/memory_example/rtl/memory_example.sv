module memory_example (
    input  wire       clk, write_enable,
    input  wire [1:0] write_addr, read_addr,
    input  wire [7:0] write_data,
    output wire [7:0] read_data
);
    reg [7:0] storage [0:3];

    always @(posedge clk) begin
        if (write_enable)
            storage[write_addr] <= write_data;
    end

    assign read_data = storage[read_addr];
endmodule
