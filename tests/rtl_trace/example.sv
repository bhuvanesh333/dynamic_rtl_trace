module vector_leaf(input logic [3:0] a, b, input logic [1:0] idx, input logic sel, output logic [3:0] z);
 always_comb begin
   z = a ^ b;
   if (sel) z[idx] = b[1];
   case (idx)
     0: z[1:0] = {a[0],b[0]};
     default: z[3:2] = a[3:2];
   endcase
 end
endmodule
module trace_top(input logic clk, input logic a, input logic b, input logic sel, output logic q, output logic y);
 logic t;
 leaf u0(.a(a), .sel(sel), .y(t));
 leaf u1(.a(b), .sel(sel), .y(y));
 always_ff @(posedge clk) q <= t;
 logic [3:0] z;
 vector_leaf uv(.a({4{a}}),.b({4{b}}),.idx(2'b00),.sel(sel),.z(z));
 wire alias_t;
 assign alias_t = t;
endmodule
module leaf(input logic a, input logic sel, output logic y);
 always_comb begin
   if (sel) y = a; else y = 1'b0;
 end
endmodule
