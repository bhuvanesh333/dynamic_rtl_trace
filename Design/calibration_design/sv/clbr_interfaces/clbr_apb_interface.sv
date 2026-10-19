/* -------------------------------------------------------------------
 * File       : clbr_apb_interface.sv
 * Author     : Team A
 * Description: Interface for APB protocol verification
 * Contains   : - clbr_apb_interface  definition and signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_APB_INTERFACE
`define CLBR_APB_INTERFACE

interface clbr_apb_interface(input logic pclk,prst_n);

  // APB signals
  // -------------------------------------------------------------------
  logic                  psel;
  logic                  penable;
  logic                  pwrite;
  logic                  pslverr;
  logic                  pready;
  logic[`ADDR_WIDTH-1:0] paddr;
  logic[`DATA_WIDTH-1:0] pwdata;
  logic[`STRB_WIDTH-1:0] pstrb;
  logic[`DATA_WIDTH-1:0] prdata;
  // -------------------------------------------------------------------


  // * driver clocking block
  // -------------------------------------------------------------------
  clocking dr_cb@(posedge pclk);
    default input #1 output #0;
    output psel;
    output penable;
    output pwrite;
    output paddr;
    output pwdata;
    output pstrb;
    input  pready;
    input  prdata;
    input  pslverr;
  endclocking:dr_cb
  // -------------------------------------------------------------------
  

  //* monitor clocking block
  // -------------------------------------------------------------------
  clocking mr_cb @(posedge pclk);
    default input #1 output #0;
    input psel;
    input penable;
    input pwrite;
    input paddr;
    input pstrb;
    input pwdata;
    input pready;
    input prdata;
    input pslverr;
  endclocking : mr_cb
  // -------------------------------------------------------------------
endinterface: clbr_apb_interface
`endif //CLBR_APB_INTERFACE


  

  


