/* -------------------------------------------------------------------
 * File       : clbr_prbs_rx_interface.sv
 * Author     : Team A
 * Description: Interface for prbs rx verification
 * Contains   : - clbr_prbs_rx_interface  definition and signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_RX_INTERFACE
`define CLBR_PRBS_RX_INTERFACE


interface clbr_prbs_rx_interface(input logic pclk,prst_n);
  
  // prbs rx signals
  // -------------------------------------------------------------------
  logic                  prbs_rx_valid;
  logic[`DATA_WIDTH-1:0] prbs_rx_data; 
  // -------------------------------------------------------------------
  

  // driver clocking block
  // -------------------------------------------------------------------
  clocking dr_cb@(posedge pclk);
    default input #1 output #0;
    output prbs_rx_valid;
    output prbs_rx_data;
  endclocking:dr_cb
  // -------------------------------------------------------------------
  

  
  // monitor clocking block
  // -------------------------------------------------------------------
  clocking mr_cb @(posedge pclk);
    default input #1 output #0;
    input prbs_rx_data;
    input prbs_rx_valid;
  endclocking:mr_cb
  // -------------------------------------------------------------------

endinterface: clbr_prbs_rx_interface

`endif // CLBR_PRBS_RX_INTERFACE
