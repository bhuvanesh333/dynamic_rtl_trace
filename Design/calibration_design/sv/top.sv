//TOP file contains local variables ,DUT instance and  harness

`ifndef TOP
`define TOP
`include "calibration_top.sv"
`include "clbr_interfaces/clbr_udp_interface.sv"
`include "clbr_interfaces/clbr_prbs_rx_interface.sv"
`include "clbr_interfaces/clbr_prbs_tx_interface.sv"
`include "clbr_interfaces/clbr_apb_interface.sv"
`include "clbr_interfaces/clbr_interrupt_interface.sv"
`include "clbr_interfaces/clbr_reset_interface.sv"
`include "harness.sv"
`include "clbr_packages/clbr_top_pkg.sv"

// ASSERTIONS
// -------------------------------------------------------------------
`include "vcomp_calibration/calibration_assertions.sv"
`include "vcomp_calibration/calibration_bind_defs.sv"
`include "vcomp_calibration/vcomp_bindings.sv"
// -------------------------------------------------------------------

import clbr_top_pkg::*;

module top();
  // * csr interface signals
  logic        pclk   ;
  logic        prst_n ;
  logic        psel   ;
  logic        penable;
  logic        pwrite ;
  logic [15:0] paddr  ;
  logic [31:0] pwdata ;
  logic [3 :0] pstrb  ;
  logic        pslverr;
  logic [31:0] prdata ; 
  logic        pready ;
  
  // * UDP interface signals
  logic [31:0] udp_tx_data   ;
  logic        udp_tx_valid  ;

  // * PRBS interface signals
  logic [31:0] prbs_rx_data  ;
  logic        prbs_rx_valid ;
  logic        prbs_tx_valid ;
  logic [31:0] prbs_tx_data  ;

  // * Interrupt signals
  logic [31:0] hw_fatal_set     ;
  logic        sw_intr_active   ;
  logic [31:0] hw_non_fatal_set ;
  logic        fatal_intr_active;
  logic        non_fatal_intr_active;

  // * Harness instance

  harness i_harness();
  
  // * DUT instance
  calibration_top dut (
    .pclk   (pclk),
    .prst   (prst_n),
    .psel   (psel),
    .penable(penable),
    .pwrite (pwrite),
    .paddr  (paddr),
    .pwdata (pwdata),
    .pstrb  (pstrb),
    .pslverr(pslverr),
    .prdata (prdata),
    .pready (pready),

    .udp_tx_data (udp_tx_data),
    .udp_tx_valid(udp_tx_valid),

    .prbs_rx_data (prbs_rx_data),
    .prbs_rx_valid(prbs_rx_valid),
    .prbs_tx_valid(prbs_tx_valid),
    .prbs_tx_data (prbs_tx_data),

    .hw_fatal_set     (hw_fatal_set),
    .sw_intr_active   (sw_intr_active),
    .hw_non_fatal_set (hw_non_fatal_set),
    .fatal_intr_active(fatal_intr_active),
    .non_fatal_intr_active(non_fatal_intr_active)
  );

  // --------------------------------
  // * Clock generation - 50MHz  
  // --------------------------------
  initial begin
    pclk = 0;
    forever #10 pclk = ~pclk; 
  end

  // * Timeout
  initial begin
    #20000; 
    //`uvm_info(get_type_name(), "Simulation timeout reached. Ending simulation.", UVM_LOW)
    $finish;
  end
endmodule: top
`endif


















































