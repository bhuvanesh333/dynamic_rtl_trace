/* -------------------------------------------------------------------
 * File       : test_clbr_udp_non_stop_mode.sv
 * Author     : Team A
 * Description: UVM agent class for reset protocol verification
 * Contains   : - test_clbr_udp_non_stop_mode class definition
		            - constructor method
                - configure_phase:
                - write to registers to enable UDP and set pattern type and cycle time
 * ------------------------------------------------------------------- */


`ifndef TEST_CLBR_UDP_NON_STOP_MODE
`define TEST_CLBR_UDP_NON_STOP_MODE

class test_clbr_udp_non_stop_mode extends clbr_base_test;
  `uvm_component_utils(test_clbr_udp_non_stop_mode)
  
  // * constructor method
  // -------------------------------------------------------------------
  function new(string name = "test_clbr_udp_non_stop_mode", uvm_component parent = null);
    super.new(name, parent);
  endfunction: new
  // -------------------------------------------------------------------


  // * CONFIGURE PHASE 
  // -------------------------------------------------------------------
  virtual task configure_phase(uvm_phase phase);
    super.configure_phase(phase);
  `uvm_info(get_type_name(), "INSIDE clbr BASE TEST CONFIGURE PHASE",UVM_HIGH)
   phase.raise_objection(this);
   
   // Write to registers to enable UDP and set pattern type and cycle time
   // -------------------------------------------------------------------
   `FLD_UDP_ENABLE.set(1'b1);
   `FLD_UDP_PATTERN_TYPE.set('h0);
   `REG_UDP_P1.write(ral_status, 'h21);
   `FLD_UDP_CYC_TIME.set(5);
   `FLD_NON_STOP_UDP.set(1'b1);
   `REG_UDP_CTRL.update(ral_status);
    assert(ral_status == UVM_IS_OK);
    // ------------------------------------------------------------------- 
   phase.drop_objection(this);
  endtask: configure_phase

 // Task to wait for UDP pattern completion
  // -------------------------------------------------------------------
  task wait_udp_overflow();
    uvm_status_e status;
    do begin
      `REG_UDP_STATUS.read(status, value);
      assert(status == UVM_IS_OK);
      #100ns;
    end while(!`FLD_UDP_OVERFLOW.get());
  endtask: wait_udp_overflow
  // -------------------------------------------------------------------

  // * MAIN PHASE
  virtual task main_phase(uvm_phase phase);
    super.main_phase(phase);
   `uvm_info(get_type_name(), "INSIDE clbr BASE TEST MAIN PHASE",UVM_HIGH)
   phase.raise_objection(this);
   wait_udp_overflow();
   phase.drop_objection(this);
  endtask: main_phase
  endclass: test_clbr_udp_non_stop_mode


`endif // TEST_CLBR_UDP_NON_STOP_MODE