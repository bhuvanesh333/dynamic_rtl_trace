// ============================================================
// Module      : interrupt_controller
// Description : Interrupt masking, aggregation and output
//               generation for fatal, non-fatal and software
//               interrupt groups.
//
//               Masking rule:
//                 masked_out[i] = interrupt[i] & ~mask[i]
//               A mask bit of 1 suppresses the interrupt.
//
//               Hardware sources can independently assert
//               fatal and non-fatal interrupt bits via
//               hw_fatal_set / hw_non_fatal_set.  These are
//               ORed with the stored register values to form
//               the effective interrupt before masking and are
//               also passed back to interrupt_register via
//               fatal_hw_set_o / non_fatal_hw_set_o so the
//               register storage can be updated.
// ============================================================

module interrupt_controller (
    input  logic        pclk,
    input  logic        prst,

    // --------------------------------------------------------
    // Register value inputs (from interrupt_register outputs)
    // --------------------------------------------------------
    input  logic [31:0] interrupt_mask_fatal,
    input  logic [31:0] fatal_interrupt,
    input  logic [31:0] interrupt_mask_non_fatal,
    input  logic [31:0] non_fatal_interrupt,
    input  logic [31:0] interrupt_mask_sw,
    input  logic [31:0] sw_interrupt,

    // --------------------------------------------------------
    // Hardware interrupt sources (external to the register block)
    // --------------------------------------------------------
    input  logic [31:0] hw_fatal_set,
    input  logic [31:0] hw_non_fatal_set,

    // --------------------------------------------------------
    // Masked per-bit interrupt outputs
    // --------------------------------------------------------
    output logic [31:0] fatal_intr_masked,
    output logic [31:0] non_fatal_intr_masked,
    output logic [31:0] sw_intr_masked,

    // --------------------------------------------------------
    // Aggregated single-bit active flags
    // --------------------------------------------------------
    output logic        fatal_intr_active,
    output logic        non_fatal_intr_active,
    output logic        sw_intr_active,

    // --------------------------------------------------------
    // HW set passthrough to interrupt_register
    // (fed to interrupt_register hw_fatal_set / hw_non_fatal_set
    //  inputs so the register can OR these into storage)
    // --------------------------------------------------------
    output logic [31:0] fatal_hw_set_o,
    output logic [31:0] non_fatal_hw_set_o
);

    // --------------------------------------------------------
    // Effective interrupt values: stored value OR hardware set
    // Hardware can assert bits independently of APB writes
    // --------------------------------------------------------
    logic [31:0] fatal_effective;
    logic [31:0] non_fatal_effective;

    assign fatal_effective     = fatal_interrupt     | hw_fatal_set;
    assign non_fatal_effective = non_fatal_interrupt | hw_non_fatal_set;

    // --------------------------------------------------------
    // Apply masks:
    //   A mask bit of 1 means the interrupt is MASKED (suppressed)
    //   Output = interrupt AND NOT mask
    // --------------------------------------------------------
    assign fatal_intr_masked     = fatal_effective     & ~interrupt_mask_fatal;
    assign non_fatal_intr_masked = non_fatal_effective & ~interrupt_mask_non_fatal;
    assign sw_intr_masked        = sw_interrupt        & ~interrupt_mask_sw;

    // --------------------------------------------------------
    // Aggregated active flags: any unmasked bit asserted
    // --------------------------------------------------------
    assign fatal_intr_active     = |fatal_intr_masked;
    assign non_fatal_intr_active = |non_fatal_intr_masked;
    assign sw_intr_active        = |sw_intr_masked;

    // --------------------------------------------------------
    // Pass HW set signals back to register block
    // --------------------------------------------------------
    assign fatal_hw_set_o     = hw_fatal_set;
    assign non_fatal_hw_set_o = hw_non_fatal_set;

endmodule : interrupt_controller
