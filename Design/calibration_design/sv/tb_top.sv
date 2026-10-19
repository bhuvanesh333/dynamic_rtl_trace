//tb_top contains top instace and run_test
`ifndef tb_top
`define TB_TOP
`include "uvm_macros.svh"
 import uvm_pkg::*;
`include "clbr_defines.sv"

`define  top tb_top.top_i
`include "top.sv"

module tb_top();

  // * top instance
  top top_i();
  
  initial begin
    `uvm_info("tb_top","TB Started", UVM_LOW)
    run_test("clbr_base_test");
  end
endmodule: tb_top
`endif



