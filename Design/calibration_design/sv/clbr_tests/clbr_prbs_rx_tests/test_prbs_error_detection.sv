/* -------------------------------------------------------------------
 * File       : test_prbs_error_detection.sv
 * Author     : Team A
 * Description: Test class for PRBS error detection
 * ------------------------------------------------------------------- */

 `ifndef TEST_PRBS_ERROR_DETECTION
 `define TEST_PRBS_ERROR_DETECTION

 class test_prbs_error_detection extends clbr_base_test;
`uvm_component_utils(test_prbs_error_detection)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_prbs_error_detection new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 clbr_prbs_tx_disable_seq h_tx_disable_seq;
 clbr_prbs_rx_seq seq;
 h_tx_disable_seq = clbr_prbs_tx_disable_seq::type_id::create("h_tx_disable_seq");
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_prbs_error_detection configure phase",UVM_HIGH)
    phase.raise_objection(this);
    h_tx_disable_seq.start(null);
    seq = clbr_prbs_rx_seq::type_id::create("seq");
    seq.prbs_type    =  0; // PRBS7
    seq.num_words    = 10;
    seq.inject_error =  1;
    seq.start(h_env.h_prbs_rx_agent.h_prbs_rx_seqr);
    phase.drop_objection(this);
endtask:configure_phase
endclass:test_prbs_error_detection

`endif // TEST_PRBS_ERROR_DETECTION
