/* -------------------------------------------------------------------
 * File       : clbr_tb_config.sv
 * Author     : Team A
 * Description: config class for APB protocol verification
 * Contains   : - clbr_tb_config class definition
 * ------------------------------------------------------------------- */

 `ifndef CLBR_TB_CONFIG
 `define CLBR_TB_CONFIG
 
 
 class clbr_tb_config extends uvm_object;
  `uvm_object_utils(clbr_tb_config)
  
  // * configs for all agents
  clbr_apb_config       h_apb_cfg  ;
  clbr_intrp_config     h_intrp_cfg;
  clbr_prbs_rx_config   h_prbs_rx_cfg ;
  clbr_prbs_tx_config   h_prbs_tx_cfg ;
  clbr_reset_config     h_reset_cfg;
  clbr_udp_config       h_udp_cfg  ;
  
  // * agent enable/disable flags
  bit has_apb_agent       = 1;
  bit has_prbs_rx_agent   = 1;
  bit has_prbs_tx_agent   = 1;
  bit has_udp_agent       = 1;
  bit has_reset_agent     = 1;
  bit has_intrp_agent     = 1;
  bit has_scbd            = 1;
  
  // constructor method
  function new(string name="");
    super.new(name);
    `uvm_info(get_type_name(), "tb config created", UVM_LOW)
  endfunction: new
  
  // build method to create config objects
  function void build();
    h_apb_cfg      = clbr_apb_config     ::type_id::create ("h_apb_cfg"     );
    h_intrp_cfg    = clbr_intrp_config   ::type_id::create ("h_intrp_cfg"   );
    h_prbs_rx_cfg  = clbr_prbs_rx_config ::type_id::create ("h_prbs_rx_cfg" );
    h_prbs_tx_cfg  = clbr_prbs_tx_config ::type_id::create ("h_prbs_tx_cfg" );
    h_reset_cfg    = clbr_reset_config   ::type_id::create ("h_reset_cfg"   );
    h_udp_cfg      = clbr_udp_config     ::type_id::create ("h_udp_cfg"     );
  endfunction: build
endclass: clbr_tb_config
`endif //CLBR_TB_CONFIG
