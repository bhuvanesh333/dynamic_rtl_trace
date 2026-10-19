
/* -------------------------------------------------------------------
 * File       : test_intr_non_fatal.sv
 * Author     : Team A
 * Description: intr test for generating scenarios to verify INTR
 * ------------------------------------------------------------------- */

`ifndef TEST_INTR_NON_FATAL
`define TEST_INTR_NON_FATAL

class test_intr_non_fatal extends clbr_base_test;
`uvm_component_utils(test_intr_non_fatal)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_intr_non_fatal new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
   clbr_intr_seq h_seq;
   h_seq = clbr_intr_seq::type_id::create("h_seq");
   h_seq.s_hw_non_fatal_set = 1'b1;

   super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_intr_non_fatal config phase",UVM_HIGH)
   phase.raise_objection(this);
    h_seq.start(h_env.h_intrp_agent.h_intrp_seqr);
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_intr_non_fatal

 `endif // TEST_INTR_NON_FATAL
