/* -------------------------------------------------------------------
 * File       : test_csr_write_one_clear.sv
 * Author     : Team A
 * Description: UVM agent class for reset protocol verification
 * Contains   : - test_csr_write_one_clear class definition
		            - constructor method
                - configure_phase:
                  - write to registers with write-one-clear behavior
                  - read back and predict expected values
                  - mirror read values for checking
 * ------------------------------------------------------------------- */

`ifndef TEST_CSR_WRITE_ONE_CLEAR
`define TEST_CSR_WRITE_ONE_CLEAR

class test_csr_write_one_clear extends clbr_base_test;
`uvm_component_utils(test_csr_write_one_clear)


  // * NEW METHOD
  // -------------------------------------------------------------------
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_write_one_clear new method",UVM_HIGH)
  endfunction: new
  // -------------------------------------------------------------------

 
 // configure_phase
 // -------------------------------------------------------------------
 task configure_phase(uvm_phase phase);
    seq_apb_w1c apb_seq;
    apb_seq = seq_apb_w1c::type_id::create("apb_seq");

    super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_csr_write_one_clear configure phase",UVM_HIGH)
   phase.raise_objection(this);
     apb_seq.start(null);
   phase.drop_objection(this);
   // -------------------------------------------------------------------

   
endtask:configure_phase
endclass:test_csr_write_one_clear
`endif // TEST_CSR_WRITE_ONE_CLEAR

