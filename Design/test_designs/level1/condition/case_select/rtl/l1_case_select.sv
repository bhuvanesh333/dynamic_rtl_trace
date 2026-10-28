// Level 1: condition / case_select.
module l1_case_select (input wire [3:0] a, b, c, input wire [1:0] sel, output reg [3:0] y);
always @* begin
    case (sel)
        2'd0: y = a;
        2'd1: y = b;
        default: y = c;
    endcase
end
endmodule
