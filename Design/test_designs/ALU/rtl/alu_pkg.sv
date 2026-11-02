// Synthesizable modular ALU RTL
`default_nettype none
// Opcode and flag definitions shared by the RTL and verification environment.
package alu_pkg;
    localparam logic [4:0] OP_ADD   = 5'h00;
    localparam logic [4:0] OP_SUB   = 5'h01;
    localparam logic [4:0] OP_AND   = 5'h02;
    localparam logic [4:0] OP_OR    = 5'h03;
    localparam logic [4:0] OP_XOR   = 5'h04;
    localparam logic [4:0] OP_NOT   = 5'h05;
    localparam logic [4:0] OP_SLL   = 5'h06;
    localparam logic [4:0] OP_SRL   = 5'h07;
    localparam logic [4:0] OP_SRA   = 5'h08;
    localparam logic [4:0] OP_ROL   = 5'h09;
    localparam logic [4:0] OP_ROR   = 5'h0a;
    localparam logic [4:0] OP_SLT   = 5'h0b;
    localparam logic [4:0] OP_SLTU  = 5'h0c;
    localparam logic [4:0] OP_MIN   = 5'h0d;
    localparam logic [4:0] OP_MAX   = 5'h0e;
    localparam logic [4:0] OP_MUL   = 5'h0f;
    localparam logic [4:0] OP_MULH  = 5'h10;
    localparam logic [4:0] OP_MULHU = 5'h11;
    localparam logic [4:0] OP_PASSB = 5'h12;
    localparam integer FLAG_N = 3;
    localparam integer FLAG_Z = 2;
    localparam integer FLAG_C = 1;
    localparam integer FLAG_V = 0;
endpackage

`default_nettype wire
