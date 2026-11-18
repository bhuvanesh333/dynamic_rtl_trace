module case_statement_example (
    input  wire [3:0] a, b, c,
    input  wire [1:0] select,
    output reg  [3:0] y
);
    always @* begin
        case (select)
            2'd0:    y = a;
            2'd1:    y = b;
            2'd2:    y = c;
            default: y = 4'b0;
        endcase
    end
endmodule
