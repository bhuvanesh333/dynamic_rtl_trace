module dff_example(input logic clk, input logic d, output logic q);
 logic vc = 1;
 always_ff @(posedge clk) begin
   q <= d;
   vc <= q;
 end
endmodule
