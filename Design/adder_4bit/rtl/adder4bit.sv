// module alu_unit (
// input  wire       clk,
//     input  wire       en,
//     input  wire [3:0] d,
//     output reg  [3:0] q
// );
//     always @(posedge clk) begin
//         if (en)
//             q <= d;
//     end
// endmodule

module alu_unit (
    input  logic unsigned  [3:0] a,
    input  logic unsigned  [3:0] b,
    output logic unsigned  [3:0] z,
    output logic unsigned  [3:0] y
);
    assign z = a * b;

endmodule

// module alu_unit (
//     input  logic unsigned  [3:0] a,
//     input  logic unsigned  [3:0] b,
//     output logic unsigned  [3:0] z
// );
//     logic [3:0] k = 10;
//     assign z = k;

// endmodule

// module alu_unit (
//     input  logic [3:0] a,
//     input  logic [3:0] b,
//     output logic [3:0] z
// );

//     abc h_abc_1(.a1(a),.b1(b),.z1(z));
//     abc h_abc_2(.a1(a),.b1(b),.z1(z));

// endmodule

// module abc(input  logic [3:0] a1,
//     input  logic [3:0] b1,
//     output logic [3:0] z1);
//     assign z1 = a1 & b1;
// endmodule:abc

// module alu_unit (
//     input  logic a, b, c, d,
//     output wire [3:0] z1
// );
//     assign z1[0] = 1'b0;
//     assign z1[1] = 1'b0;

//     assign z1[2] = a & b;
//     assign z1[3] = c | d;
// endmodule

// module alu_unit (
//     input  logic [3:0] a,
//     input  logic [3:0] b,
//     input  logic       sel,
//     output logic [3:0] y
// );

// // assign y = sel ? b : a;

// always_comb begin
//     if (sel)
//         y = b;
//     else
//         y = a;
// end

// endmodule