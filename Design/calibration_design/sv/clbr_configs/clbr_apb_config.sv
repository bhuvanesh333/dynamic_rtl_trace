/* -------------------------------------------------------------------
 * File       : clbr_apb_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_apb_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_APB_CONFIG
 `define CLBR_APB_CONFIG

class clbr_apb_config extends uvm_object;
  `uvm_object_utils(clbr_apb_config)

  // constructor method
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
    `uvm_info(get_type_name(), "APB config created", UVM_LOW)
  endfunction: new
  // -------------------------------------------------------------------

endclass: clbr_apb_config
`endif //CLBR_APB_CONFIG