/* -------------------------------------------------------------------
 * File       : clbr_intrp_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_intrp_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_INTRP_CONFIG
 `define CLBR_INTRP_CONFIG
 
 class clbr_intrp_config extends uvm_object;
  `uvm_object_utils(clbr_intrp_config)

  // constructor method
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
    `uvm_info(get_type_name(), "intrp config created", UVM_LOW)
  endfunction: new
  // -------------------------------------------------------------------

endclass: clbr_intrp_config
`endif // CLBR_INTRP_CONFIG