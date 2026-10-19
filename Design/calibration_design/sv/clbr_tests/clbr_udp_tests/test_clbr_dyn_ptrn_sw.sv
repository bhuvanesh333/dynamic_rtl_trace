/* -------------------------------------------------------------------
 * File       : test_clbr_dyn_ptrn_sw.sv
 * Author     : Team A
 * Description: UVM agent class for reset protocol verification
 * Contains   : - test_clbr_dyn_ptrn_sw class definition
		            - constructor method
                - configure_phase:
                - write to registers to enable UDP and set pattern type and cycle time
                - code to wait for UDP pattern completion and re-trigger it multiple times
 * ------------------------------------------------------------------- */


`ifndef TEST_CLBR_DYN_PTRN_SW
`define TEST_CLBR_DYN_PTRN_SW

class test_clbr_dyn_ptrn_sw extends clbr_base_test;
  `uvm_component_utils(test_clbr_dyn_ptrn_sw)
  
  // * constructor method
  // -------------------------------------------------------------------
  function new(string name = "test_clbr_dyn_ptrn_sw", uvm_component parent = null);
    super.new(name, parent);
  endfunction
  // -------------------------------------------------------------------



  // * CONFIGURE PHASE 
  // -------------------------------------------------------------------
  virtual task configure_phase(uvm_phase phase);
    super.configure_phase(phase);
   `uvm_info(get_type_name(), "INSIDE clbr BASE TEST CONFIGURE PHASE",UVM_HIGH)
    phase.raise_objection(this);
    
    // Write to registers to enable UDP and set pattern type and cycle time
    // -------------------------------------------------------------------
   `FLD_UDP_ENABLE.set      (1'b1);
   `FLD_UDP_PATTERN_TYPE.set('h0 );
   `FLD_UDP_CYC_TIME.set    (5   );
   `FLD_NON_STOP_UDP.set    (1'b0);
   `REG_UDP_CTRL.update(ral_status);
    assert(ral_status == UVM_IS_OK);
    // -------------------------------------------------------------------
    
    // Wait for UDP pattern completion and re-trigger it multiple times
    // -------------------------------------------------------------------
    repeat(10) begin
      wait_udp_done(); // Wait for the current UDP pattern to complete
      
      // de assert UDP enable to stop the pattern
      // -------------------------------------------------------------------
      `uvm_info(get_type_name(), "UDP pattern done, re-triggering...", UVM_HIGH)
      `FLD_UDP_ENABLE.set(1'b0);
      `REG_UDP_CTRL.update(ral_status);
      assert(ral_status == UVM_IS_OK);
      // -------------------------------------------------------------------
      
      #100ns; // Small delay before re-enabling

      // re-enable UDP to start the pattern again
      // -------------------------------------------------------------------
      `FLD_UDP_ENABLE.set(1'b1);
      `FLD_UDP_PATTERN_TYPE.set($urandom_range(0, 3)); // Randomize pattern type
      `REG_UDP_CTRL.update(ral_status);
      assert(ral_status == UVM_IS_OK);
      // -------------------------------------------------------------------
    end
   phase.drop_objection(this);
  endtask: configure_phase
  

  // Task to wait for UDP pattern completion
  // -------------------------------------------------------------------
  task wait_udp_done();
    uvm_status_e status;
    do begin
      `REG_UDP_STATUS.read(status);
      assert(status == UVM_IS_OK);
      #100ns;
    end while(!`FLD_UDP_OVERFLOW.get());
  endtask: wait_udp_overflow
  // -------------------------------------------------------------------


endclass: test_clbr_udp_sanity


`endif // TEST_CLBR_DYN_PTRN_SW