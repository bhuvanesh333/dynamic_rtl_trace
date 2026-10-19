//Harness get interface and assign the top signals and interface signals
`ifndef HARNESS
`define HARNESS
`include "clbr_defines.sv"
import uvm_pkg::*;

module harness;

  // * APB interface
  clbr_apb_interface       apb_intf     (`top.pclk, `top.prst_n );
  clbr_udp_interface       udp_intf     (`top.pclk, `top.prst_n );
  clbr_prbs_rx_interface   prbs_rx_intf (`top.pclk, `top.prst_n );
  clbr_prbs_tx_interface   prbs_tx_intf (`top.pclk, `top.prst_n );
  clbr_interrupt_interface intr_intf    (`top.pclk, `top.prst_n );
  clbr_reset_interface     rst_intf     (`top.pclk);
  
  // * assign reset signal
  assign `top.prst_n = rst_intf.prst_n;

  // * APB interface interconnections b/w top and interface
  assign `top.psel         =  apb_intf.psel;
  assign `top.penable      =  apb_intf.penable;
  assign `top.pwrite       =  apb_intf.pwrite;
  assign `top.paddr        =  apb_intf.paddr;
  assign `top.pwdata       =  apb_intf.pwdata;
  assign `top.pstrb        =  apb_intf.pstrb;
  assign  apb_intf.prdata  = `top.prdata;
  assign  apb_intf.pready  = `top.pready;
  assign  apb_intf.pslverr  = `top.pslverr;
  
  // * udp interface interconnections b/w top and interface
  assign  udp_intf.udp_tx_data  = `top.udp_tx_data ;
  assign  udp_intf.udp_tx_valid = `top.udp_tx_valid;

  // * prbs interface interconnections b/w top and interface
  assign  prbs_tx_intf.prbs_tx_valid = `top.prbs_tx_valid;
  assign  prbs_tx_intf.prbs_tx_data  = `top.prbs_tx_data ;
  assign `top.prbs_rx_data           = prbs_rx_intf.prbs_rx_data;
  assign `top.prbs_rx_valid          = prbs_rx_intf.prbs_rx_valid;

  // * interrupt interface interconnections b/w top and interface
  assign `top.hw_fatal_set                =  intr_intf.hw_fatal_set;
  assign `top.hw_non_fatal_set            =  intr_intf.hw_non_fatal_set;
  assign  intr_intf.sw_intr_active        = `top.sw_intr_active     ;
  assign  intr_intf.fatal_intr_active     = `top.fatal_intr_active  ;
  assign  intr_intf.non_fatal_intr_active = `top.non_fatal_intr_active;
 
  // * reset interface interconnections b/w top and interface
  //assign `top.prst_n = rst_intf.prst_n;
  

  // * config db settings for interfaces
  initial  begin
    uvm_config_db#(virtual clbr_apb_interface      ) ::set (null,"*", "apb_intf"    ,     apb_intf );
    uvm_config_db#(virtual clbr_udp_interface      ) ::set (null,"*", "udp_intf"    ,     udp_intf );
    uvm_config_db#(virtual clbr_prbs_rx_interface  ) ::set (null,"*", "prbs_rx_intf", prbs_rx_intf );
    uvm_config_db#(virtual clbr_prbs_tx_interface  ) ::set (null,"*", "prbs_tx_intf", prbs_tx_intf );
    uvm_config_db#(virtual clbr_interrupt_interface) ::set (null,"*", "intr_intf"   ,    intr_intf );
    uvm_config_db#(virtual clbr_reset_interface    ) ::set (null,"*", "rst_intf"    ,     rst_intf );
  end

endmodule: harness
`endif

//bind top harness h0();
