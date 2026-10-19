/* -------------------------------------------------------------------
 * File       : clbr_prbs_tx_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_prbs_tx_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_TX_CONFIG
 `define CLBR_PRBS_TX_CONFIG
 
 class clbr_prbs_tx_config extends uvm_object;
  `uvm_object_utils(clbr_prbs_tx_config)

  // constructor method
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
    `uvm_info(get_type_name(), "prbs_tx config created", UVM_LOW)
  endfunction: new
  // -------------------------------------------------------------------
  
endclass: clbr_prbs_tx_config
`endif //CLBR_PRBS_TX_CONFIG