/* -------------------------------------------------------------------
 * File       : test_clbr_prbs_tx_en.sv
 * Author     : Team A
 * Description: Test class for PRBS TX enable functionality verification
 * Contains   : - test_clbr_prbs_tx_en class definition
		            - constructor method
                - configure_phase:
                - write to registers to enable UDP and set pattern type and cycle time
 * ------------------------------------------------------------------- */


`ifndef TEST_CLBR_PRBS_TX_EN
`define TEST_CLBR_PRBS_TX_EN

class test_clbr_prbs_tx_en extends clbr_base_test;
  `uvm_component_utils(test_clbr_prbs_tx_en)

  function new(string name = "test_clbr_prbs_tx_en", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  // * CONFIGURE PHASE 
  virtual task configure_phase(uvm_phase phase);
    clbr_prbs_rx_disable h_seq;
    h_seq = clbr_prbs_rx_disable::type_id::create("h_seq", this);
    super.configure_phase(phase);
    `uvm_info(get_type_name(), "INSIDE clbr BASE TEST CONFIGURE PHASE",UVM_HIGH)
    phase.raise_objection(this);
    h_seq.start(null);
    assert(h_seq.ral_status == UVM_IS_OK);
   
   `FLD_PRBS_SEL.set(2'b00); // PRBS7
   `REG_PRBS_TYPE.update(ral_status);
    assert(ral_status == UVM_IS_OK);

    
   `FLD_SET_TX_PRBS_ENABLE.set(1'hFFFF);
   `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
    assert(ral_status == UVM_IS_OK);

    repeat(10) begin
       wait_for_random_dly_ns($urandom_range(10, 20));
      `FLD_SET_TX_PRBS_ENABLE.set(1'hFFFF);
      `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
       assert(ral_status == UVM_IS_OK);
    end
   phase.drop_objection(this);
  endtask: configure_phase

  endclass: test_clbr_prbs_tx_en


`endif // TEST_CLBR_PRBS_TX_EN