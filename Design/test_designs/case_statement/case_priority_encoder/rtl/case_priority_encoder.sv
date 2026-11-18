module case_priority_encoder (
    input  wire [3:0] request,
    output reg  [1:0] index,
    output reg        valid
);
    always @* begin
        valid = 1'b1;
        casez (request)
            4'b1???: index = 2'd3;
            4'b01??: index = 2'd2;
            4'b001?: index = 2'd1;
            4'b0001: index = 2'd0;
            default: begin
                index = 2'd0;
                valid = 1'b0;
            end
        endcase
    end
endmodule
