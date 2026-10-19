`ifndef TEST_RX_RECEIVE_COUNTER
`define TEST_RX_RECEIVE_COUNTER
class test_rx_receive_counter extends clbr_base_test;
`uvm_component_utils(test_rx_receive_counter)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_rx_receive_counter new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_rx_receive_counter configure phase",UVM_HIGH)
   phase.raise_objection(this);
    
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_rx_receive_counter
`endif
