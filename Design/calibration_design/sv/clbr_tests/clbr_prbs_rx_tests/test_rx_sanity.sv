/* -------------------------------------------------------------------
 * File       : test_rx_sanity.sv
 * Author     : Team A
 * Description: Test class for PRBS RX sanity check
 * ------------------------------------------------------------------- */

 `ifndef TEST_RX_SANITY
 `define TEST_RX_SANITY
 class test_rx_sanity extends clbr_base_test;
  `uvm_component_utils(test_rx_sanity)
  
  // * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test rx sanity new method",UVM_HIGH)
  endfunction: new

  // * CONFIGURE PHASE 
  virtual task configure_phase(uvm_phase phase);
    super.configure_phase(phase);
   `uvm_info(get_type_name(), "INSIDE TEST RX SANITY CONFIGURE PHASE",UVM_HIGH)
   phase.raise_objection(this);
   `FLD_SET_TX_PRBS_COUNT.set(0);
   `REG_SET_TX_PRBS_COUNT.update(ral_status);

   `FLD_TX_PRBS_ENABLE.set(0);
   `FLD_RX_PRBS_ENABLE.set(0);

   `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
   `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
   
   `FLD_PRBS_SEL.set('h0);
   `REG_PRBS_TYPE.update(ral_status);
   phase.drop_objection(this);
  endtask: configure_phase

  // * MAIN PHASE
  virtual task main_phase(uvm_phase phase);
    clbr_prbs_rx_seq seq;
    super.main_phase(phase);
   `uvm_info(get_type_name(), "INSIDE TEST RX SANITY MAIN PHASE",UVM_HIGH)
    phase.raise_objection(this);
    seq = clbr_prbs_rx_seq::type_id::create("seq");
    seq.prbs_type    =  0; // PRBS7
    seq.num_words    = 10;
    seq.inject_error =  0;
    seq.start(h_env.h_prbs_rx_agent.h_prbs_rx_seqr);
    phase.drop_objection(this);
  endtask: main_phase
endclass: test_rx_sanity

`endif // TEST_RX_SANITY