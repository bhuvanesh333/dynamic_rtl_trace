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
    clbr_prbs_rx_disable  rx_dis_seq;
    clbr_prbs_tx_disable  tx_dis_seq;

    rx_dis_seq = clbr_prbs_rx_disable::type_id::create("rx_dis_seq", this);
    tx_dis_seq = clbr_prbs_tx_disable::type_id::create("tx_dis_seq", this);
    super.configure_phase(phase);
    `uvm_info(get_type_name(), "INSIDE clbr BASE TEST CONFIGURE PHASE",UVM_HIGH)
    phase.raise_objection(this);
    tx_dis_seq.start(null);
    assert(tx_dis_seq.ral_status == UVM_IS_OK);

    wait_for_random_dly_ns($urandom_range(10, 20));

     // Enable PRBS TX and set pattern type
   `FLD_PRBS_SEL.set(2'b00); // PRBS7
   `REG_PRBS_TYPE.update(ral_status);
    assert(ral_status == UVM_IS_OK);

    
   `FLD_TX_PRBS_ENABLE.set(32'hFFFF);
   `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
    assert(ral_status == UVM_IS_OK);

    `FLD_SET_TX_PRBS_COUNT.set(10);
    `REG_SET_TX_PRBS_COUNT.update(ral_status);
    assert(ral_status == UVM_IS_OK);

    // repeat(10) begin
    //    wait_for_random_dly_ns($urandom_range(10, 20));
    //   `FLD_TX_PRBS_ENABLE.set(32'hFFFF);  // for en toggle purpose
    //   `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
    //    assert(ral_status == UVM_IS_OK);
    // end
    #1000;
   phase.drop_objection(this);
  endtask: configure_phase

  endclass: test_clbr_prbs_tx_en


`endif // TEST_CLBR_PRBS_TX_EN