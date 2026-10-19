/* -------------------------------------------------------------------
 * File       : clbr_reset_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_reset_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_RESET_CONFIG
 `define CLBR_RESET_CONFIG
 
 class clbr_reset_config extends uvm_object;
  `uvm_object_utils(clbr_reset_config)
  bit [7:0] reset_delay;
  bit [7:0] reset_duration;
  
  // constructor method
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
  endfunction: new
  // -------------------------------------------------------------------

endclass: clbr_reset_config

`endif //CLBR_RESET_CONFIG
