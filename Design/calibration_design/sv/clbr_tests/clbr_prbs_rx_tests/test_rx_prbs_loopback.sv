`ifndef TEST_RX_PRBS_LOOPBACK
`define TEST_RX_PRBS_LOOPBACK
class test_rx_prbs_loopback extends clbr_base_test;
`uvm_component_utils(test_rx_prbs_loopback)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_rx_prbs_loopback new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_rx_prbs_loopback configure phase",UVM_HIGH)
   phase.raise_objection(this);
    
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_rx_prbs_loopback
`endif