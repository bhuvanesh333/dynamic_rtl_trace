/* -------------------------------------------------------------------
 * File       : clbr_interrupt_interface.sv
 * Author     : Team A
 * Description: Interface for interrupt verification
 * Contains   : - clbr_interrupt_interface  definition and signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_INTERRUPT_INTERFACE
`define CLBR_INTERRUPT_INTERFACE

interface clbr_interrupt_interface(input logic pclk,prst_n);
  
  // interrupt signals
  // -------------------------------------------------------------------
  logic                    sw_intr_active       ;
  logic                    non_fatal_intr_active;
  logic                    fatal_intr_active    ;
  logic [`INTRP_WIDTH-1:0] hw_fatal_set         ;
  logic [`INTRP_WIDTH-1:0] hw_non_fatal_set     ;
  // -------------------------------------------------------------------
  

  
  // driver clocking block
  // -------------------------------------------------------------------
  clocking dr_cb@(posedge pclk);
    default input #1 output #0;
    output      hw_fatal_set    ;
    output      hw_non_fatal_set;
  endclocking:dr_cb
  // -------------------------------------------------------------------
  


  // monitor clocking block
  // -------------------------------------------------------------------
  clocking mr_cb @(posedge pclk);
    default input #1 output #0;
    input hw_non_fatal_set;
    input hw_fatal_set;
    input sw_intr_active;
    input non_fatal_intr_active;
    input fatal_intr_active;
  endclocking:mr_cb
  // -------------------------------------------------------------------

endinterface: clbr_interrupt_interface
`endif //CLBR_INTERRUPT_INTERFACE


