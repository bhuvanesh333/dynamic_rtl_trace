/* -------------------------------------------------------------------
 * File       : clbr_prbs_rx_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_prbs_rx_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_RX_CONFIG
 `define CLBR_PRBS_RX_CONFIG
 
 class clbr_prbs_rx_config extends uvm_object;
  `uvm_object_utils(clbr_prbs_rx_config)

  // constructor method
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
    `uvm_info(get_type_name(), "prbs_rx config created", UVM_LOW)
  endfunction: new
  // -------------------------------------------------------------------
endclass: clbr_prbs_rx_config
`endif //CLBR_PRBS_RX_CONFIG