/* -------------------------------------------------------------------
 * File       : test_clbr_udp_sanity.sv
 * Author     : Team A
 * Description: Test class for UDP sanity check
 * Contains   : - test_clbr_udp_sanity class definition
		            - constructor method
                - configure_phase:
                - write to registers to enable UDP and set pattern type and cycle time
 * ------------------------------------------------------------------- */


`ifndef TEST_CLBR_UDP_SANITY
`define TEST_CLBR_UDP_SANITY

class test_clbr_udp_sanity extends clbr_base_test;
  `uvm_component_utils(test_clbr_udp_sanity)

  function new(string name = "test_clbr_udp_sanity", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  // * CONFIGURE PHASE 
  virtual task configure_phase(uvm_phase phase);
    clbr_prbs_tx_disable tx_dis_seq;
    clbr_prbs_rx_disable rx_dis_seq;
    
    tx_dis_seq = clbr_prbs_tx_disable::type_id::create("tx_dis_seq");
    rx_dis_seq = clbr_prbs_rx_disable::type_id::create("rx_dis_seq");

   super.configure_phase(phase);
  `uvm_info(get_type_name(), "INSIDE clbr BASE TEST CONFIGURE PHASE",UVM_HIGH)
   phase.raise_objection(this);
    // Write to registers to enable UDP and set pattern type and cycle time
    // -------------------------------------------------------------------
     tx_dis_seq.start(null);
     rx_dis_seq.start(null);
     
     #100ns; // Small delay to ensure PRBS is disabled before enabling UDP
     `REG_UDP_P1.write(ral_status, 'h11);
   `FLD_UDP_ENABLE.set(1'b1);
   `FLD_UDP_PATTERN_TYPE.set('h0);
   `FLD_UDP_CYC_TIME.set(5);
   `FLD_NON_STOP_UDP.set(1'b0);
   
   `REG_UDP_CTRL.update(ral_status);
    assert(ral_status == UVM_IS_OK);
   phase.drop_objection(this);
  endtask: configure_phase


  // * MAIN PHASE
  virtual task main_phase(uvm_phase phase);
    super.main_phase(phase);
   `uvm_info(get_type_name(), "INSIDE clbr BASE TEST MAIN PHASE",UVM_HIGH)
   phase.raise_objection(this);
   #400;
   phase.drop_objection(this);
  endtask: main_phase
  endclass: test_clbr_udp_sanity


`endif // TEST_CLBR_UDP_SANITY