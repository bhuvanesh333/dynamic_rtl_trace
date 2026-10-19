// ============================================================
// Module      : initialization_register
// Description : APB CSR block for UDP Initialization Registers.
//               Address range: 0x1000 – 0x10FF
//
//               Register map (offset from base):
//                 0x00  udp_ctrl           R/W   reset 0x00000000
//                 0x04  udp_pattern_1      R/W   reset 0xF0F0F0F0
//                 0x08  udp_pattern_2      R/W   reset 0x50F050F0
//                 0x0C  udp_pattern_3      R/W   reset 0xAA55AA55
//                 0x10  udp_pattern_4      R/W   reset 0x55AA55AA
//                 0x14  udp_pattern_5      R/W   reset 0x0ABEE500
//                 0x18  udp_status         R     HW-driven
//                 0x1C  udp_transmitted_count R  HW-driven
//
//               Status registers (0x18, 0x1C) are driven by
//               hardware inputs from udp_tx_controller.
//               Control register outputs feed udp_tx_controller.
//               Byte-strobe (pstrb) aware partial writes.
// ============================================================

module initialization_register (
    input  logic        pclk,
    input  logic        prst,

    // --------------------------------------------------------
    // APB slave interface
    // --------------------------------------------------------
    input  logic        psel,
    input  logic        penable,
    input  logic        pwrite,
    input  logic [15:0] paddr,
    input  logic [31:0] pwdata,
    input  logic [3:0]  pstrb,
    output logic        pslverr,
    output logic [31:0] prdata,
    output logic        pready,

    // --------------------------------------------------------
    // Hardware status inputs (from udp_tx_controller)
    // --------------------------------------------------------
    input  logic        hw_udp_done,
    input  logic        hw_udp_overflow,
    input  logic [31:0] hw_transmitted_count,

    // --------------------------------------------------------
    // Register value outputs (to udp_tx_controller)
    // --------------------------------------------------------
    output logic        udp_enable_o,
    output logic [2:0]  udp_pattern_type_o,
    output logic [2:0]  udp_cyc_time_o,
    output logic        non_stop_udp_o,
    output logic [31:0] udp_pattern_1_o,
    output logic [31:0] udp_pattern_2_o,
    output logic [31:0] udp_pattern_3_o,
    output logic [31:0] udp_pattern_4_o,
    output logic [31:0] udp_pattern_5_o
);

    // --------------------------------------------------------
    // Register storage
    // --------------------------------------------------------
    logic [31:0] reg_udp_ctrl;
    logic [31:0] reg_udp_pattern_1;
    logic [31:0] reg_udp_pattern_2;
    logic [31:0] reg_udp_pattern_3;
    logic [31:0] reg_udp_pattern_4;
    logic [31:0] reg_udp_pattern_5;

    // --------------------------------------------------------
    // APB pipeline registers (one-cycle latency)
    // --------------------------------------------------------
    logic        csr_pwrite;
    logic [3:0]  csr_pstrb;
    logic [15:0] csr_addr;
    logic [31:0] csr_pwdata;
    logic        csr_psel;
    logic        csr_penable;
    logic        csr_pready;

    logic write_access, read_access;


    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            csr_addr    <= 16'b0;
            csr_pwrite  <= 1'b0;
            csr_pwdata  <= 32'b0;
            csr_pstrb   <= 4'b0;
            csr_psel    <= 1'b0;
            csr_penable <= 1'b0;
            csr_pready  <= 1'b0;
        end else begin
            csr_addr    <= paddr;
            csr_pwrite  <= pwrite;
            csr_pwdata  <= pwdata;
            csr_pstrb   <= pstrb;
            csr_psel    <= psel;
            csr_penable <= penable;
            csr_pready  <= write_access | read_access;
        end
    end

    // --------------------------------------------------------
    // Access qualifiers (use pipelined signals)
    // --------------------------------------------------------
    assign write_access = csr_psel && csr_penable &&  csr_pwrite;
    assign read_access  = csr_psel && csr_penable && !csr_pwrite;

    // --------------------------------------------------------
    // Address decode (offset bits [7:0])
    // --------------------------------------------------------
    logic dec_udp_ctrl;
    logic dec_pat1, dec_pat2, dec_pat3, dec_pat4, dec_pat5;
    logic dec_udp_status;
    logic dec_udp_tx_count;

    assign dec_udp_ctrl    = (csr_addr[7:0] == 8'h00);
    assign dec_pat1        = (csr_addr[7:0] == 8'h04);
    assign dec_pat2        = (csr_addr[7:0] == 8'h08);
    assign dec_pat3        = (csr_addr[7:0] == 8'h0C);
    assign dec_pat4        = (csr_addr[7:0] == 8'h10);
    assign dec_pat5        = (csr_addr[7:0] == 8'h14);
    assign dec_udp_status  = (csr_addr[7:0] == 8'h18);
    assign dec_udp_tx_count= (csr_addr[7:0] == 8'h1C);

    // --------------------------------------------------------
    // pslverr:
    //   - Asserted on any unrecognised address
    //   - Asserted on a write to read-only registers (0x18, 0x1C)
    // --------------------------------------------------------
    logic valid_write_addr;
    logic valid_read_addr;
    logic csr_pslverr;

    assign valid_write_addr = dec_udp_ctrl | dec_pat1 | dec_pat2 |
                              dec_pat3 | dec_pat4 | dec_pat5;
    assign valid_read_addr  = valid_write_addr | dec_udp_status | dec_udp_tx_count;

    assign csr_pslverr = (write_access && !valid_write_addr) |
                         ( read_access && !valid_read_addr);

    // --------------------------------------------------------
    // Byte-strobe write data:
    //   For each byte lane: use pstrb-selected byte from pwdata,
    //   otherwise retain current register value
    // --------------------------------------------------------
    logic [31:0] csr_field_pwdata;
    logic [31:0] csr_wdata;

    always_comb begin : field_mux
        case (1'b1)
            dec_udp_ctrl: csr_field_pwdata = reg_udp_ctrl;
            dec_pat1:     csr_field_pwdata = reg_udp_pattern_1;
            dec_pat2:     csr_field_pwdata = reg_udp_pattern_2;
            dec_pat3:     csr_field_pwdata = reg_udp_pattern_3;
            dec_pat4:     csr_field_pwdata = reg_udp_pattern_4;
            dec_pat5:     csr_field_pwdata = reg_udp_pattern_5;
            default:      csr_field_pwdata = 32'b0;
        endcase
    end

    genvar gi;
    generate
        for (gi = 0; gi < 4; gi = gi+1) begin : gen_strobe
            assign csr_wdata[gi*8 +: 8] = csr_pstrb[gi]
                                          ? csr_pwdata[gi*8 +: 8]
                                          : csr_field_pwdata[gi*8 +: 8];
        end
    endgenerate

    // --------------------------------------------------------
    // Register write logic
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            reg_udp_ctrl      <= 32'h0000_0000;
            reg_udp_pattern_1 <= 32'hF0F0_F0F0;
            reg_udp_pattern_2 <= 32'h50F0_50F0;
            reg_udp_pattern_3 <= 32'hAA55_AA55;
            reg_udp_pattern_4 <= 32'h55AA_55AA;
            reg_udp_pattern_5 <= 32'h0ABE_E500;
        end else begin
            if (write_access && !csr_pslverr) begin
                if (dec_udp_ctrl) reg_udp_ctrl      <= csr_wdata;
                if (dec_pat1)     reg_udp_pattern_1 <= csr_wdata;
                if (dec_pat2)     reg_udp_pattern_2 <= csr_wdata;
                if (dec_pat3)     reg_udp_pattern_3 <= csr_wdata;
                if (dec_pat4)     reg_udp_pattern_4 <= csr_wdata;
                if (dec_pat5)     reg_udp_pattern_5 <= csr_wdata;
            end
        end
    end

    // --------------------------------------------------------
    // Read data mux
    //   udp_status and udp_transmitted_count return HW-driven values
    // --------------------------------------------------------
    logic [31:0] csr_prdata;
    logic [31:0] udp_status_hw;

    assign udp_status_hw = {30'b0, hw_udp_overflow, hw_udp_done};

    always_comb begin : read_mux
        csr_prdata = 32'b0;
        if (read_access) begin
            case (1'b1)
                dec_udp_ctrl:    csr_prdata = reg_udp_ctrl;
                dec_pat1:        csr_prdata = reg_udp_pattern_1;
                dec_pat2:        csr_prdata = reg_udp_pattern_2;
                dec_pat3:        csr_prdata = reg_udp_pattern_3;
                dec_pat4:        csr_prdata = reg_udp_pattern_4;
                dec_pat5:        csr_prdata = reg_udp_pattern_5;
                dec_udp_status:  csr_prdata = udp_status_hw;
                dec_udp_tx_count:csr_prdata = hw_transmitted_count;
                default:         csr_prdata = 32'b0;
            endcase
        end
    end

    // --------------------------------------------------------
    // APB output assignments
    // --------------------------------------------------------
    assign pready  = (write_access & !csr_pready) | (read_access & !csr_pready);
    assign prdata  = pready ? csr_prdata  : 32'b0;
    assign pslverr = pready ? csr_pslverr : 1'b0;

    // --------------------------------------------------------
    // Register value outputs to udp_tx_controller
    // --------------------------------------------------------
    assign udp_enable_o       = reg_udp_ctrl[0];
    assign udp_pattern_type_o = reg_udp_ctrl[3:1];
    assign udp_cyc_time_o     = reg_udp_ctrl[6:4];
    assign non_stop_udp_o     = reg_udp_ctrl[7];
    assign udp_pattern_1_o    = reg_udp_pattern_1;
    assign udp_pattern_2_o    = reg_udp_pattern_2;
    assign udp_pattern_3_o    = reg_udp_pattern_3;
    assign udp_pattern_4_o    = reg_udp_pattern_4;
    assign udp_pattern_5_o    = reg_udp_pattern_5;

endmodule : initialization_register
