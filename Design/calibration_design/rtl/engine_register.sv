// ============================================================
// Module      : engine_register
// Description : APB CSR block for Engine Registers.
//               Address range: 0x3000 – 0x30FF
//
//               Register map (offset from base):
//                 0x00  set_tx_prbs_count      R/W  reset 0x000ABEE5
//                 0x04  tx_and_rx_prbs_enable  R/W  reset 0xFFFF0000
//                 0x08  rx_prbs_rcv_count      R    HW-driven
//                 0x0C  rx_prbs_error_count    R    HW-driven
//                 0x10  prbs_type              R/W  reset 0x0F0F0010
//
//               rx_prbs_rcv_count and rx_prbs_error_count are
//               read-only registers driven by prbs_engine hardware
//               counters.  APB writes to these addresses assert pslverr.
//               Control register outputs feed prbs_engine.
//               Byte-strobe (pstrb) aware partial writes.
// ============================================================

module engine_register (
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
    // Hardware counter inputs (from prbs_engine)
    // --------------------------------------------------------
    input  logic [31:0] hw_rx_prbs_rcv_count,
    input  logic [31:0] hw_rx_prbs_error_count,

    // --------------------------------------------------------
    // Register value outputs (to prbs_engine)
    // --------------------------------------------------------
    output logic [31:0] set_tx_prbs_count_o,
    output logic [31:0] tx_and_rx_prbs_enable_o,
    output logic [31:0] prbs_type_o
);

    // --------------------------------------------------------
    // Register storage
    // --------------------------------------------------------
    logic [31:0] reg_set_tx_prbs_count;
    logic [31:0] reg_tx_and_rx_prbs_enable;
    logic [31:0] reg_prbs_type;

    // --------------------------------------------------------
    // APB pipeline registers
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
    // Access qualifiers
    // --------------------------------------------------------
    assign write_access = csr_psel && csr_penable &&  csr_pwrite;
    assign read_access  = csr_psel && csr_penable && !csr_pwrite;

    // --------------------------------------------------------
    // Address decode
    // --------------------------------------------------------
    logic dec_tx_count;
    logic dec_prbs_en;
    logic dec_rx_rcv;
    logic dec_rx_err;
    logic dec_prbs_type;

    assign dec_tx_count  = (csr_addr[7:0] == 8'h00);
    assign dec_prbs_en   = (csr_addr[7:0] == 8'h04);
    assign dec_rx_rcv    = (csr_addr[7:0] == 8'h08);
    assign dec_rx_err    = (csr_addr[7:0] == 8'h0C);
    assign dec_prbs_type = (csr_addr[7:0] == 8'h10);

    // --------------------------------------------------------
    // pslverr:
    //   - Asserted on any unrecognised address
    //   - Asserted on a write to read-only registers (0x08, 0x0C)
    // --------------------------------------------------------
    logic valid_addr;
    logic csr_pslverr;

    assign valid_addr  = dec_tx_count | dec_prbs_en | dec_rx_rcv |
                         dec_rx_err   | dec_prbs_type;

    assign csr_pslverr = !valid_addr |
                         (write_access && (dec_rx_rcv | dec_rx_err));

    // --------------------------------------------------------
    // Byte-strobe write data
    // --------------------------------------------------------
    logic [31:0] csr_field_pwdata;
    logic [31:0] csr_wdata;

    always_comb begin : field_mux
        case (1'b1)
            dec_tx_count:  csr_field_pwdata = reg_set_tx_prbs_count;
            dec_prbs_en:   csr_field_pwdata = reg_tx_and_rx_prbs_enable;
            dec_prbs_type: csr_field_pwdata = reg_prbs_type;
            default:       csr_field_pwdata = 32'b0;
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
            reg_set_tx_prbs_count    <= 32'h000A_BEE5;
            reg_tx_and_rx_prbs_enable<= 32'hFFFF_0000;
            reg_prbs_type            <= 32'h0F0F_0010;
        end else begin
            if (write_access && !csr_pslverr) begin
                if (dec_tx_count)  reg_set_tx_prbs_count    <= csr_wdata;
                if (dec_prbs_en)   reg_tx_and_rx_prbs_enable<= csr_wdata;
                if (dec_prbs_type) reg_prbs_type             <= csr_wdata;
            end
        end
    end

    // --------------------------------------------------------
    // Read data mux
    //   RO registers return HW-driven counter values
    // --------------------------------------------------------
    logic [31:0] csr_prdata;

    always_comb begin : read_mux
        csr_prdata = 32'b0;
        if (read_access) begin
            case (1'b1)
                dec_tx_count:  csr_prdata = reg_set_tx_prbs_count;
                dec_prbs_en:   csr_prdata = reg_tx_and_rx_prbs_enable;
                dec_rx_rcv:    csr_prdata = hw_rx_prbs_rcv_count;
                dec_rx_err:    csr_prdata = hw_rx_prbs_error_count;
                dec_prbs_type: csr_prdata = reg_prbs_type;
                default:       csr_prdata = 32'b0;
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
    // Register value outputs to prbs_engine
    // --------------------------------------------------------
    assign set_tx_prbs_count_o      = reg_set_tx_prbs_count;
    assign tx_and_rx_prbs_enable_o  = reg_tx_and_rx_prbs_enable;
    assign prbs_type_o              = reg_prbs_type;

endmodule : engine_register
