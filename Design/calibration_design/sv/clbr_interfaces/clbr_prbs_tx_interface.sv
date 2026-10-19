/* -------------------------------------------------------------------
 * File       : clbr_prbs_tx_interface.sv
 * Author     : Team A
 * Description: Interface for prbs tx verification
 * Contains   : - clbr_prbs_tx_interface  definition and signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_TX_INTERFACE
`define CLBR_PRBS_TX_INTERFACE

interface clbr_prbs_tx_interface(input logic pclk,prst_n);
  
  // prbs tx signals
  // -------------------------------------------------------------------
  logic                  prbs_tx_valid;
  logic[`DATA_WIDTH-1:0] prbs_tx_data; 
  // -------------------------------------------------------------------
  

  // driver clocking block
  // -------------------------------------------------------------------
  clocking dr_cb@(posedge pclk);
    default input #1 output #0;
    output prbs_tx_valid;
    output prbs_tx_data;
  endclocking:dr_cb
  // -------------------------------------------------------------------


  // monitor clocking block
  // -------------------------------------------------------------------
  clocking mr_cb @(posedge pclk);
    default input #1 output #0;
    input prbs_tx_data;
    input prbs_tx_valid;
  endclocking:mr_cb
  // -------------------------------------------------------------------
  
endinterface: clbr_prbs_tx_interface

`endif //CLBR_PRBS_TX_INTERFACE