/* -------------------------------------------------------------------
 * File       : clbr_udp_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_udp_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_UDP_CONFIG
 `define CLBR_UDP_CONFIG
 
 class clbr_udp_config extends uvm_object;
  `uvm_object_utils(clbr_udp_config)
  //bit [7:0] reset_delay;
  //bit [7:0] reset_duration;
  
  // constructor method
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
  endfunction: new
  // -------------------------------------------------------------------

endclass
`endif //CLBR_UDP_CONFIG
