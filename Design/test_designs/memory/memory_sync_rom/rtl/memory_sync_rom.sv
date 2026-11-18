module memory_sync_rom (
    input  wire       clk,
    input  wire [1:0] address,
    output reg  [7:0] data
);
    reg [7:0] contents [0:3];

    initial begin
        contents[0] = 8'h13;
        contents[1] = 8'h59;
        contents[2] = 8'ha6;
        contents[3] = 8'hf2;
    end

    always @(posedge clk)
        data <= contents[address];
endmodule
