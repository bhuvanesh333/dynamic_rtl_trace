// ============================================================
// Module      : interrupt_register
// Description : APB CSR block for Interrupt Registers.
//               Address range: 0x2000 – 0x20FF
//
//               Register map (offset from base):
//                 0x00  interrupt_mask_fatal     R/W    reset 0xFFFFFFFF
//                 0x04  fatal_interrupt          R/W1C  reset 0x00000000
//                 0x08  interrupt_mask_non_fatal R/W1C  reset 0xFF0000FF
//                 0x0C  non_fatal_interrupt      R/W1C  reset 0x00000000
//                 0x10  interrupt_mask_sw        R/W    reset 0x00000000
//                 0x14  sw_interrupt             R1C/W  reset 0x00000000
//
//               W1C  : Writing 1 to a bit clears it; writing 0 has no effect.
//               R1C/W: Write sets value; read returns value then clears to 0.
//               HW set: hw_fatal_set / hw_non_fatal_set can assert bits in
//               fatal_interrupt / non_fatal_interrupt independently of APB.
// ============================================================

module interrupt_register (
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
    // Hardware interrupt set inputs (from interrupt_controller)
    // --------------------------------------------------------
    input  logic [31:0] hw_fatal_set,
    input  logic [31:0] hw_non_fatal_set,

    // --------------------------------------------------------
    // Register value outputs (to interrupt_controller)
    // --------------------------------------------------------
    output logic [31:0] interrupt_mask_fatal_o,
    output logic [31:0] fatal_interrupt_o,
    output logic [31:0] interrupt_mask_non_fatal_o,
    output logic [31:0] non_fatal_interrupt_o,
    output logic [31:0] interrupt_mask_sw_o,
    output logic [31:0] sw_interrupt_o
);

    // --------------------------------------------------------
    // Register storage
    // --------------------------------------------------------
    logic [31:0] reg_mask_fatal;
    logic [31:0] reg_fatal_intr;
    logic [31:0] reg_mask_non_fatal;
    logic [31:0] reg_non_fatal_intr;
    logic [31:0] reg_mask_sw;
    logic [31:0] reg_sw_intr;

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
    logic dec_mask_fatal;
    logic dec_fatal_intr;
    logic dec_mask_non_fatal;
    logic dec_non_fatal_intr;
    logic dec_mask_sw;
    logic dec_sw_intr;

    assign dec_mask_fatal     = (csr_addr[7:0] == 8'h00);
    assign dec_fatal_intr     = (csr_addr[7:0] == 8'h04);
    assign dec_mask_non_fatal = (csr_addr[7:0] == 8'h08);
    assign dec_non_fatal_intr = (csr_addr[7:0] == 8'h0C);
    assign dec_mask_sw        = (csr_addr[7:0] == 8'h10);
    assign dec_sw_intr        = (csr_addr[7:0] == 8'h14);

    // --------------------------------------------------------
    // pslverr: asserted on any unrecognised address
    // All six register addresses are valid for both R and W
    // --------------------------------------------------------
    logic csr_pslverr;
    assign csr_pslverr = ~(dec_mask_fatal | dec_fatal_intr |
                           dec_mask_non_fatal | dec_non_fatal_intr |
                           dec_mask_sw | dec_sw_intr);

    // --------------------------------------------------------
    // Byte-strobe write data
    // --------------------------------------------------------
    logic [31:0] csr_field_pwdata;
    logic [31:0] csr_wdata;

    always_comb begin : field_mux
        case (1'b1)
            dec_mask_fatal:     csr_field_pwdata = reg_mask_fatal;
            dec_fatal_intr:     csr_field_pwdata = reg_fatal_intr;
            dec_mask_non_fatal: csr_field_pwdata = reg_mask_non_fatal;
            dec_non_fatal_intr: csr_field_pwdata = reg_non_fatal_intr;
            dec_mask_sw:        csr_field_pwdata = reg_mask_sw;
            dec_sw_intr:        csr_field_pwdata = reg_sw_intr;
            default:            csr_field_pwdata = 32'b0;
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
    // interrupt_mask_fatal : R/W (regular write)
    //   Reset = 0xFFFFFFFF (all interrupts masked at reset)
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            reg_mask_fatal <= 32'hFFFF_FFFF;
        else if (write_access && dec_mask_fatal && !csr_pslverr)
            reg_mask_fatal <= csr_wdata;
    end

    // --------------------------------------------------------
    // fatal_interrupt : R/W1C + HW set
    //   W1C: new = old & ~write_data  (writing 1 clears)
    //   HW:  HW set ORed in, takes priority if both same cycle
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            reg_fatal_intr <= 32'h0;
        end else begin
            if (write_access && dec_fatal_intr && !csr_pslverr)
                reg_fatal_intr <= (reg_fatal_intr & ~csr_wdata) | hw_fatal_set;
            else
                reg_fatal_intr <= reg_fatal_intr | hw_fatal_set;
        end
    end

    // --------------------------------------------------------
    // interrupt_mask_non_fatal : R/W1C
    //   W1C: writing 1 clears mask bit (unmasks the interrupt)
    //   Reset = 0xFF0000FF (partial mask at reset)
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            reg_mask_non_fatal <= 32'hFF00_00FF;
        else if (write_access && dec_mask_non_fatal && !csr_pslverr)
            reg_mask_non_fatal <= reg_mask_non_fatal & ~csr_wdata;
    end

    // --------------------------------------------------------
    // non_fatal_interrupt : R/W1C + HW set
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            reg_non_fatal_intr <= 32'h0;
        end else begin
            if (write_access && dec_non_fatal_intr && !csr_pslverr)
                reg_non_fatal_intr <= (reg_non_fatal_intr & ~csr_wdata) | hw_non_fatal_set;
            else
                reg_non_fatal_intr <= reg_non_fatal_intr | hw_non_fatal_set;
        end
    end

    // --------------------------------------------------------
    // interrupt_mask_sw : R/W (regular write)
    //   Reset = 0x00000000 (no SW interrupt masking at reset)
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            reg_mask_sw <= 32'h0;
        else if (write_access && dec_mask_sw && !csr_pslverr)
            reg_mask_sw <= csr_wdata;
    end

    // --------------------------------------------------------
    // sw_interrupt : R1C/W
    //   Write: stores written value (sets interrupt)
    //   Read : returns current value and clears register to 0
    //   (clear happens at same pipeline stage as data return)
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            reg_sw_intr <= 32'h0;
        end else begin
            if (write_access && dec_sw_intr && !csr_pslverr)
                reg_sw_intr <= csr_wdata;          // W: set value
            else if (read_access && dec_sw_intr)
                reg_sw_intr <= 32'h0;              // R: clear (R1C)
        end
    end

    // --------------------------------------------------------
    // Read data mux
    // --------------------------------------------------------
    logic [31:0] csr_prdata;

    always_comb begin : read_mux
        csr_prdata = 32'b0;
        if (read_access) begin
            case (1'b1)
                dec_mask_fatal:     csr_prdata = reg_mask_fatal;
                dec_fatal_intr:     csr_prdata = reg_fatal_intr;
                dec_mask_non_fatal: csr_prdata = reg_mask_non_fatal;
                dec_non_fatal_intr: csr_prdata = reg_non_fatal_intr;
                dec_mask_sw:        csr_prdata = reg_mask_sw;
                dec_sw_intr:        csr_prdata = reg_sw_intr;
                default:            csr_prdata = 32'b0;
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
    // Register value outputs to interrupt_controller
    // --------------------------------------------------------
    assign interrupt_mask_fatal_o     = reg_mask_fatal;
    assign fatal_interrupt_o          = reg_fatal_intr;
    assign interrupt_mask_non_fatal_o = reg_mask_non_fatal;
    assign non_fatal_interrupt_o      = reg_non_fatal_intr;
    assign interrupt_mask_sw_o        = reg_mask_sw;
    assign sw_interrupt_o             = reg_sw_intr;

endmodule : interrupt_register
