// Level 1: sequential / pipeline.
module l1_pipeline (input wire clk, input wire [3:0] d, output reg [3:0] q);
reg [3:0] stage;
always @(posedge clk) begin
    stage <= d;
    q <= stage;
end
endmodule
