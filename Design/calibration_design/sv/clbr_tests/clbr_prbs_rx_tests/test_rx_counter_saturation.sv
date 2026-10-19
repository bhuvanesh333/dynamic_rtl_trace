`ifndef TEST_COUNTER_SATURATION
`define TEST_COUNTER_SATURATION
class test_counter_saturation extends clbr_base_test;
`uvm_component_utils(test_counter_saturation)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_counter_saturation new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_counter_saturation configure phase",UVM_HIGH)
   phase.raise_objection(this);
    
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_counter_saturation
`endif
